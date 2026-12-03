#Requires -Version 5.1
<#
.SYNOPSIS
Спільне для двох планувальників ноутбука — `gemini_run.ps1` (під `gemini`: смуги Codex і `agy`) і `claude_run.ps1` (під
власником: смуга Claude Code): позначки черги з пріоритетом і строком, смуги й слоти, межі з файла даних, атомарне узяття
позначки, чекання скидання квоти, замок GPU, копія задачі без тек-архівів і окремий процес на наряд.

.DESCRIPTION
Підвантажується крапкою (`. queue_lanes.ps1`) після блоку параметрів скрипта; власних параметрів нема. Читає змінні
скрипта: $RepoDir, $GitExe, $LaneDir, $script:NoHooks, $script:StateDir, $script:SlotDir, $script:SelfPath, $script:Bound,
і функцію журналу Write-Log. Два облікові записи розведено жорстко, тож планувальників два; спільні між ними лише ворота й
сесія GPU та бюджет перевірок PR (тека $LaneDir — `C:\Users\Public\gemini\lanes`, де пишуть і INTERACTIVE, і BATCH) і рядок стану ноутбука.

Позначка: `gemini-queue/<наряд>/<модель>/<спроба>[/<умови>]`; умови — до трьох лексем через `-` у будь-якому порядку:
`p<0-9>` — пріоритет (0 — найвищий; без лексеми — 5), `d<РРРРММДДГГхх>` — строк у UTC, `gpu` — наряд займає відеокарту.
Порядок узяття: пріоритет, строк (без строку — останні), час першої появи позначки на ноутбуці, час коміту, назва.
Смуга — за моделлю: `cc-…` — Claude, `gpt-…` — Codex, решта — `agy`.
#>

. (Join-Path $PSScriptRoot 'wrapper_health.ps1')

# Де лежать посилання, які пише fetch цього рушія. gemini-run і gemini-publish мають власні клони й лишають origin;
# claude-run працює в клоні власника, де fetch сесій і виконавців рухає refs/remotes/origin/* без його відома («cannot
# lock ref … is at X but expected Y»), тож бере власний простір (Set-RemoteRoot 'refs/claude-run') і fetch з `--refmap=`:
# без нього git заодно оновлює refs/remotes/origin/* за налаштуванням remote.origin.fetch і ловить той самий збій.
function Set-RemoteRoot([string]$Root) {
    $script:RemoteRoot = $Root
    $script:QueuePrefix = "$Root/gemini-queue/"
}
Set-RemoteRoot 'refs/remotes/origin'
$script:TaskDir = 'аудит/наряди/'
$script:SlugPattern = '^[\p{L}\p{Nd}][\p{L}\p{Nd}._-]{0,79}\z'
$script:SlugCore = $script:SlugPattern -replace '^\^|\\z$', ''
$script:ModelPattern = '^[a-z0-9][a-z0-9.-]{1,63}$'
$script:CondPattern = '^(?:p[0-9]|d20[0-9]{10}|gpu)(?:-(?:p[0-9]|d20[0-9]{10}|gpu)){0,2}$'
$script:LanesPath = 'аудит/адаптери/gemini/смуги.json'
$script:Utf8 = New-Object System.Text.UTF8Encoding($false)
$script:OnWindows = ($PSVersionTable.PSEdition -ne 'Core') -or [bool](Get-Variable IsWindows -ValueOnly -ErrorAction SilentlyContinue)
$script:TreeJobs = @{}  # pid процесу Start-Tree → його задача Windows
$script:PausedTotal = [timespan]::Zero  # пауз живлення цього процесу (Wait-PowerPause)
$script:Pausing = $false
$script:PauseMachine = $false  # планувальник claude-run ставить на паузу й LM Studio та ComfyUI
$script:GpuLease = $null  # замок GPU-оренди процесу наряду (Start-GpuModels → Exit-GpuLease)
$script:ModelPhaseJob = $null  # GPU-наряд, якому дано адресу позначки кінця фаз з моделлю (Set-ModelPhaseMark)
# Тека версії цього процесу: після самооновлення — `<корінь>\versions\<SHA40>`, поряд із коренем — `active.txt`.
$script:VersionDir = $PSScriptRoot

# Кількість слотів задає смуги.json; 64 — захист від помилки в даних, не виміряна межа ноутбука.
# Решта меж також під хешем; значення поза ними обрізаються. Параметр задачі власника не обрізаємо.
$script:Ceil = @{
    slots = @(0, 64); poll_minutes = @(1, 5); usage_minutes = @(5, 60); quota_wait_minutes = @(15, 1440)
    agy_total_minutes = @(30, 600); agy_turn_minutes = @(10, 600); codex_stall_minutes = @(10, 240); claude_hang_minutes = @(30, 240)
}
$script:Defaults = @{
    poll_minutes = 2; usage_minutes = 15; quota_wait_minutes = 60
    agy_total_minutes = 180; agy_turn_minutes = 120; codex_stall_minutes = 60; claude_hang_minutes = 120
}
$script:LaneDefaults = [ordered]@{ codex = 2; agy = 2; claude = 2 }
# Скільки разів відмова за квотою повертає ту саму позначку в чергу: далі — кінець із кодом квоти, як до смуг.
$script:MaxRetakes = 5
# Код виходу процесу наряду: слот чи GPU зайняті до старту — позначку не взято, вона лишається в черзі.
$script:WorkerSlotBusy = 3
$script:WorkerGpuBusy = 4
# Спільний рухомий бюджет публічного REST: половина 60/год лишається іншим читачам.
$script:ReviewApiLimit = 30
$script:ReviewApiWindow = 3600
$script:ReviewApiBackoff = 120
# Безпечна ознака останньої відмови Get-AutoReviewState (замок, бюджет, чекання, HTTP <код>, мережа, межа часу, відповідь).
$script:ReviewApiCause = ''
# План живого (Get-AutoLivePlan, автоживий; звіти давніх `Е1-нічний-живий-<дата>` план читає як дані). Вимір 07.11: `pulls?state=all` — 33 сторінки по 100 PR,
# сторінка до 2,36 млн знаків (3273 PR); повне читання на спробу — 33 запити з 60/год без входу. Тепер сторінки по 50,
# читання стоїть, щойно сторінка старіша за межу плану (Get-AutoPlanBoundary; запити — з бюджету review-api.json, як у
# Get-AutoReviewState), а більше AutoPlanMaxPages сторінок на спробу — AUTO_PAGES, не мовчазне повторення.
$script:AutoPlanPerPage = 50
$script:AutoPlanMaxPages = 20
# Запас на розбіжність годинників: звіт не може згадати збірку, що старша за його оновлення; злиття — старше за збірку.
$script:AutoPlanMarginHours = 6
$script:AutoApiCalls = 0
# Збій побудови плану (Add-AutoTaskContext) — окреме чекання з лічильником retakes; на межі MaxRetakes — PLAN_FAILED.
# Вимір 07.11 (ноутбучна сесія): три відмови плану о 17:54–17:59, о 18:10 той самий план зібрався за 29 с, тобто збій минав за
# 11–16 хв; MaxRetakes × PlanBackoff = 5 × 300 с = 25 хв покриває його з запасом.
$script:PlanBackoff = 300
# Скільки секунд прохід чекає на перший результат GPU-наряду, запущеного ним, перш ніж віддати GPU наступній позначці.
# Вимір 07.11 (#1856): воркер p1 щопроходу виходив у WAIT за секунди; 120 с — стеля того очікування (числа запасу виміром
# не перевірено: часу від запуску до STARTED успішного прогону журнал не дає).
$script:GpuStartWaitSeconds = 120
$script:GpuStartPollMs = 500
# Вимір 30.10: найбільший із доступних знімків живих прогонів — 8925 MiB усієї карти.
# Джерела й прогалини (пік каталогу, навантаження гри): аудит/корені/ПК-межа-без-джерела-gpu.md.
# Це запасний бюджет за спостереженим максимумом, а не доведений пік будь-якої моделі.
$script:GpuRunMiB = 8925
# Межа зависання (хвилин) git, що викладає чи перемикає дерево копії задачі (`reset --hard`, `checkout -B`): процес, довший
# за неї, Invoke-Native вбиває як завислий; типова межа Invoke-Git — 10.
# Вимір 14.11: 5:44 без навантаження, двічі понад 10:00 під час прибирання worktree й виміру диска (Річ-колір-вимір-очима /1);
# до виміру на 20 копіях, далі — найдовша виміряна тривалість із запасом.
$script:CopyGitHangMinutes = 30

# --- процеси й файли ----------------------------------------------------------------------------------------------

function Get-Sha256Hex([string]$Text) {
    <# SHA-256 рядка UTF-8 шістнадцятковими малими. #>
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { -join ($sha.ComputeHash($script:Utf8.GetBytes($Text)) | ForEach-Object { $_.ToString('x2') }) }
    finally { $sha.Dispose() }
}

function Get-UtcStamp([datetime]$When) {
    <# Час у UTC рядком ISO з Z. #>
    $When.ToUniversalTime().ToString("yyyy-MM-dd'T'HH:mm:ss'Z'")
}

function ConvertTo-ArgString([string[]]$Items) {
    <# Рядок аргументів за правилами CommandLineToArgvW.

    .NET Framework не має ArgumentList, а вбудований виклик PowerShell 5.1 губить лапки всередині аргументів. #>
    $parts = foreach ($a in $Items) {
        if ($a -eq '') { '""'; continue }
        if ($a -notmatch '[\s"]') { $a; continue }
        $sb = New-Object System.Text.StringBuilder
        [void]$sb.Append('"')
        $bs = 0
        foreach ($ch in $a.ToCharArray()) {
            if ($ch -eq '\') { $bs++; continue }
            if ($ch -eq '"') { [void]$sb.Append('\' * ($bs * 2 + 1)); [void]$sb.Append('"'); $bs = 0; continue }
            if ($bs -gt 0) { [void]$sb.Append('\' * $bs); $bs = 0 }
            [void]$sb.Append($ch)
        }
        [void]$sb.Append('\' * ($bs * 2))
        [void]$sb.Append('"')
        $sb.ToString()
    }
    $parts -join ' '
}

# Кінці рядків у репозиторії — LF (файли, що мають CRLF в індексі, — CSV, давні скрипти — лишаються як є). Агент на
# Windows пише файли текстовим записом (Python `write_text`, PowerShell) — `\r\n`; копія задачі — worktree клону, чий
# спільний `.git/config` на ноутбуці тримає `core.autocrlf=false`, тож `git add` клав CRLF у блоби, а дифф паспорта
# виходив «увесь файл» (прогін 03d38720: +5421/−5351 замість +70). `core.autocrlf=input` перетворює CRLF на LF під час
# `git add` і нічого не робить під час checkout; файл, що вже має CRLF в індексі, git не чіпає. `core.safecrlf=false` —
# без попереджень на кожен файл у виводі агента. Йде середовищем процесу (`GIT_CONFIG_COUNT`, git від 2.31), а не
# `-c` чи конфігом клону: так його мають і git обгортки, і весь git агента та його нащадків (Git Bash, PowerShell, Python).
$script:GitProcessConfig = [ordered]@{ 'core.autocrlf' = 'input'; 'core.safecrlf' = 'false' }

function New-StartInfo([string]$Exe, [string[]]$Arguments, [string]$Dir, [switch]$NoRedirect) {
    <# Процес без вікна, UTF-8, git без питань про вхід і з LF у комітах (GitProcessConfig); -NoRedirect — потоки
    успадковано (процес наряду). Чуже `GIT_CONFIG_*` середовища лишається, наші ключі дописуються після нього. #>
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $Exe
    $psi.Arguments = ConvertTo-ArgString $Arguments
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    if (-not $NoRedirect) {
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError = $true
        $psi.StandardOutputEncoding = $script:Utf8
        $psi.StandardErrorEncoding = $script:Utf8
    }
    if ($Dir) { $psi.WorkingDirectory = $Dir }
    $psi.EnvironmentVariables['GIT_TERMINAL_PROMPT'] = '0'
    $psi.EnvironmentVariables['GCM_INTERACTIVE'] = 'never'
    $n = 0
    [void][int]::TryParse([string]$psi.EnvironmentVariables['GIT_CONFIG_COUNT'], [ref]$n)
    foreach ($key in $script:GitProcessConfig.Keys) {
        $psi.EnvironmentVariables["GIT_CONFIG_KEY_$n"] = $key
        $psi.EnvironmentVariables["GIT_CONFIG_VALUE_$n"] = $script:GitProcessConfig[$key]
        $n++
    }
    $psi.EnvironmentVariables['GIT_CONFIG_COUNT'] = [string]$n
    $psi
}

function Add-TreeJobType {
    if ('GeminiWrapper.TreeJob' -as [type]) { return }
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
namespace GeminiWrapper {
    public static class TreeJob {
        [StructLayout(LayoutKind.Sequential)]
        struct BasicInfo { public IntPtr ExitStatus, Peb, Affinity, Priority, Id, Parent; }
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern IntPtr CreateJobObject(IntPtr attributes, string name);
        [DllImport("kernel32.dll", SetLastError = true)] static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
        [DllImport("ntdll.dll")] static extern int NtQueryInformationProcess(IntPtr process, int infoClass, ref BasicInfo info, int size, out int returned);
        [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadProcessMemory(IntPtr process, IntPtr address, byte[] buffer, IntPtr size, out IntPtr read);
        [DllImport("kernel32.dll", SetLastError = true)] static extern bool QueryInformationJobObject(IntPtr job, int infoClass, IntPtr info, int size, IntPtr returned);
        [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint access, bool inherit, int id);
        [DllImport("kernel32.dll", SetLastError = true)] static extern bool IsProcessInJob(IntPtr process, IntPtr job, out bool result);
        [DllImport("kernel32.dll", SetLastError = true)] static extern bool TerminateProcess(IntPtr process, uint code);
        [DllImport("kernel32.dll", SetLastError = true)] static extern bool CloseHandle(IntPtr handle);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern IntPtr OpenJobObject(uint access, bool inherit, string name);
        [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetProcessTimes(IntPtr process, out long creation, out long exit, out long kernel, out long user);
        [DllImport("kernel32.dll", SetLastError = true)] static extern bool DuplicateHandle(IntPtr sourceProcess, IntPtr source, IntPtr targetProcess, out IntPtr target, uint access, bool inherit, uint options);
        [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();

        // Ім'я задачі — з pid і часу старту її кореня: будь-який процес того самого користувача й сеансу (простір Local\)
        // обчислює те саме ім'я з самого pid, а повторно виданий pid дає інший час старту, тож чужої задачі не відкриє.
        static string Name(IntPtr process, int id) {
            long creation, exit, kernel, user;
            if (!GetProcessTimes(process, out creation, out exit, out kernel, out user)) return null;
            return "Local\\GeminiWrapper.TreeJob." + id + "." + creation;
        }

        // shared — копію дескриптора задачі вкладено в сам корінь. Ім'я об'єкта ядра живе, поки відкритий хоч один його
        // дескриптор; без копії його тримав би лише творець (процес наряду), і після його смерті задача з відірваними
        // нащадками жила б далі без імені — недосяжна жодному процесу. З копією вона досяжна, поки живий творець або корінь.
        // Задача без обмежень, тож і без BREAKAWAY_OK: середовище MSYS (Git Bash — оболонка claude) саме ставить кожному
        // нащадкові CREATE_BREAKAWAY_FROM_JOB, щойно задача процесу це дозволяє, і все запущене з bash жило б поза задачею.
        public static IntPtr Create(IntPtr process, int id, out bool shared) {
            shared = false;
            string name = Name(process, id);
            if (name == null) throw new Win32Exception();
            IntPtr job = CreateJobObject(IntPtr.Zero, name);
            if (job == IntPtr.Zero) throw new Win32Exception();
            if (!AssignProcessToJobObject(job, process)) {
                var e = new Win32Exception(); CloseHandle(job); throw e;
            }
            IntPtr copy;
            shared = DuplicateHandle(GetCurrentProcess(), job, process, out copy, 0, false, 2);  // DUPLICATE_SAME_ACCESS
            return job;
        }

        // Задача, корінь якої — процес id, створена будь-яким процесом (Create); нема — IntPtr.Zero. Права — лише
        // JOB_OBJECT_QUERY: перелік членів і IsProcessInJob; зупиняє Kill дескриптором самого процесу.
        public static IntPtr Open(int id) {
            IntPtr p = OpenProcess(0x1000, false, id);  // QUERY_LIMITED_INFORMATION
            if (p == IntPtr.Zero) return IntPtr.Zero;
            try { string name = Name(p, id); return name == null ? IntPtr.Zero : OpenJobObject(0x4, false, name); }
            finally { CloseHandle(p); }
        }

        public static int[] Members(IntPtr job) {
            const int max = 4096; int size = 8 + IntPtr.Size * max;
            IntPtr buf = Marshal.AllocHGlobal(size);
            try {
                if (!QueryInformationJobObject(job, 3, buf, size, IntPtr.Zero)) throw new Win32Exception();
                var ids = new int[Marshal.ReadInt32(buf, 4)];
                for (int i = 0; i < ids.Length; i++) ids[i] = (int)Marshal.ReadIntPtr(buf, 8 + i * IntPtr.Size).ToInt64();
                return ids;
            } finally { Marshal.FreeHGlobal(buf); }
        }

        public static bool Kill(IntPtr job, int id) {
            IntPtr p = OpenProcess(0x1001, false, id);  // TERMINATE | QUERY_LIMITED_INFORMATION
            if (p == IntPtr.Zero) return false;
            try { bool inJob; return IsProcessInJob(p, job, out inJob) && inJob && TerminateProcess(p, 1); }
            finally { CloseHandle(p); }
        }

        static byte[] Read(IntPtr process, IntPtr at, int n) {
            var b = new byte[n]; IntPtr got;
            return ReadProcessMemory(process, at, b, (IntPtr)n, out got) && got.ToInt64() == n ? b : null;
        }

        // Робоча тека процесу id з його PEB: ProcessParameters (PEB+0x20) → CurrentDirectory.DosPath (+0x38), розкладка
        // x64. Тека — дескриптор у процесі, тож тримає її від видалення. Недоступний процес (інший користувач, захищений)
        // чи 32-бітний читач — null.
        public static string CurrentDirectory(int id) {
            if (IntPtr.Size != 8) return null;
            IntPtr p = OpenProcess(0x410, false, id);  // QUERY_INFORMATION | VM_READ
            if (p == IntPtr.Zero) return null;
            try {
                var bi = new BasicInfo(); int got;
                if (NtQueryInformationProcess(p, 0, ref bi, Marshal.SizeOf(typeof(BasicInfo)), out got) != 0 || bi.Peb == IntPtr.Zero) return null;
                byte[] b = Read(p, IntPtr.Add(bi.Peb, 0x20), 8);
                if (b == null) return null;
                b = Read(p, IntPtr.Add(new IntPtr(BitConverter.ToInt64(b, 0)), 0x38), 16);  // Length, MaximumLength, Buffer
                if (b == null || BitConverter.ToUInt16(b, 0) == 0) return null;
                int len = BitConverter.ToUInt16(b, 0);
                b = Read(p, new IntPtr(BitConverter.ToInt64(b, 8)), len);
                return b == null ? null : System.Text.Encoding.Unicode.GetString(b);
            } finally { CloseHandle(p); }
        }

        public static void Close(IntPtr job) { CloseHandle(job); }
    }
}
'@
}

function Start-Tree($Psi) {
    <# Старт процесу в задачі Windows: нащадки, відірвані від батька (nohup, start), лишаються в ній, і Stop-Tree зупиняє
    їх разом із деревом. 08.11 вимір, запущений сесією через nohup, після кінця наряду тримав 12 ГБ відеокарти й копію задачі. #>
    # Тип збирається до старту: збірка триває секунди, а нащадки, народжені до прив'язки, у задачу не потрапляють.
    # Нема задачі (збірка типу чи прив'язка не вдалися: «Access is denied» для процесу, що вже завершився) — це журнал, а не
    # збій запуску: Write-Log належить викликачеві, і його відсутність чи помилка не мають кидати виняток після старту.
    $typed = $false
    if ($script:OnWindows) { try { Add-TreeJobType; $typed = $true } catch { try { Write-Log "задача процесів: $($_.Exception.Message)" } catch { } } }
    $p = [System.Diagnostics.Process]::Start($Psi)
    if ($typed) {
        try {
            $shared = $false
            $script:TreeJobs[$p.Id] = [GeminiWrapper.TreeJob]::Create($p.Handle, $p.Id, [ref]$shared)
            if (-not $shared) { try { Write-Log "задача процесів $($p.Id): копії в корені нема — після виходу цього процесу лишків не досягне інший" } catch { } }
        }
        catch { $why = $_.Exception.Message; try { Write-Log "задача процесів $($p.Id): $why — лишки зупиняє лише дерево" } catch { } }
    }
    $p
}

function Get-TreeIds([int]$Id) {
    <# pid процесу й усіх його живих нащадків за батьком (Win32_Process). Нащадок, старший за батька, — чужий процес на
    повторно виданому pid, його гілку не беремо. #>
    $all = @(Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId, CreationDate -ErrorAction Stop)
    $byId = @{}; $kids = @{}
    foreach ($x in $all) {
        $byId[[int]$x.ProcessId] = $x
        $k = [int]$x.ParentProcessId
        if (-not $kids.ContainsKey($k)) { $kids[$k] = New-Object System.Collections.ArrayList }
        [void]$kids[$k].Add($x)
    }
    $ids = New-Object System.Collections.Generic.List[int]; $ids.Add($Id)
    for ($n = 0; $n -lt $ids.Count; $n++) {
        $parent = $byId[$ids[$n]]
        if ($null -eq $parent -or -not $kids.ContainsKey($ids[$n])) { continue }
        foreach ($c in $kids[$ids[$n]]) {
            if ($c.CreationDate -ge $parent.CreationDate -and -not $ids.Contains([int]$c.ProcessId)) { $ids.Add([int]$c.ProcessId) }
        }
    }
    , $ids.ToArray()
}

function Stop-TreeJob([int]$Id, [IntPtr]$Job) {
    <# Зупиняє решту задачі Windows кореня $Id і закриває її дескриптор; інструменти LM Studio лишає — це спільний сервер,
    а моделі наряду прибирає Complete-GpuModels. #>
    try {
        $gone = @(foreach ($i in [GeminiWrapper.TreeJob]::Members($Job)) {
                $g = $null
                try { $g = Get-Process -Id $i -ErrorAction Stop } catch { continue }
                if (Test-GpuModelProcess $g.ProcessName ([string]$g.Path)) { continue }
                if ([GeminiWrapper.TreeJob]::Kill($Job, $i)) { "$($g.ProcessName) $i" }
            })
        if ($gone.Count) { Write-Log "лишки дерева $Id зупинено: $($gone -join ', ')" }
    } catch { Write-Log "лишки дерева ${Id}: $($_.Exception.Message)" }
    finally { [GeminiWrapper.TreeJob]::Close($Job) }
}

function Stop-Tree($Proc) {
    <# Зупинка процесу з усім деревом нащадків і рештою задач Windows (Start-Tree) — своєї й тих, що створили інші процеси
    (процес наряду, попередній планувальник), також після його виходу.

    Чужу задачу (корінь — сам $Proc чи його живий нащадок) відкрито за іменем ДО taskkill: ім'я тримають лише дескриптори
    творця задачі й її кореня, а taskkill /T зупиняє обох. Після нього задача з відірваними нащадками (батько вийшов,
    taskkill за батьком їх не бачить) жила б далі без імені, і відкрити її було б нічим. Свого кореня не обходимо: задачі,
    створені в його дереві, вкладені в його задачу, тож їхні члени — і її члени. #>
    if ($null -eq $Proc) { return }
    $id = [int]$Proc.Id
    $jobs = @{}
    if ($script:OnWindows -and $id -gt 0 -and -not $script:TreeJobs.ContainsKey($id)) {
        try {
            if (-not $Proc.HasExited) {
                Add-TreeJobType
                foreach ($i in (Get-TreeIds $id)) {
                    if ($script:TreeJobs.ContainsKey($i)) { continue }
                    $j = [GeminiWrapper.TreeJob]::Open($i)
                    if ($j -ne [IntPtr]::Zero) { $jobs[$i] = $j }
                }
            }
        } catch { Write-Log "задачі дерева ${id}: $($_.Exception.Message)" }
    }
    try {
        $said = ''
        if (-not $Proc.HasExited) {
            # Вивід taskkill — текст, а не виняток: під Stop перенаправлений stderr рідної програми кидає на першому рядку
            # й минає очікування нижче, а «could not be terminated» taskkill пише й про процес, що саме виходить сам.
            # Не зупинено — лише процес, живий після очікування.
            if ($script:OnWindows) { $said = (& { $ErrorActionPreference = 'Continue'; & taskkill.exe /PID $id /T /F 2>&1 } | ForEach-Object { [string]$_ }) -join ' ' }
            else { $Proc.Kill($true) }
        }
        if (-not $Proc.WaitForExit(15000)) { Write-Log "зупинка процесу ${id}: живий через 15 с — $(ConvertTo-NoteText $said)" }
    } catch { Write-Log "зупинка процесу ${id}: $(ConvertTo-NoteText $_.Exception.Message)" }
    if ($script:TreeJobs.ContainsKey($id)) { $jobs[$id] = $script:TreeJobs[$id]; $script:TreeJobs.Remove($id) }
    foreach ($i in @($jobs.Keys)) { Stop-TreeJob $i $jobs[$i] }
}

function Set-ConsoleInputEncoding($Encoding) { [Console]::InputEncoding = $Encoding }

function Invoke-WithStdinUtf8([scriptblock]$Start) {
    <# Запуск процесу з UTF-8 без BOM у кодуванні stdin консолі: .NET Framework пише BOM у StandardInput під час Start.
    Консоль задачі планувальника буває розірваною — тоді сетер кидає (SetValueInvocationException) і валив би увесь
    прохід. Це не помилка: stdin кодує власний StreamWriter UTF-8 без BOM поверх BaseStream, а кодування консолі
    відновлюється лише коли його вдалося змінити. #>
    $saved = $null
    try { $saved = [Console]::InputEncoding; Set-ConsoleInputEncoding $script:Utf8 } catch { $saved = $null; $null = $_ }
    try { & $Start } finally { if ($null -ne $saved) { try { Set-ConsoleInputEncoding $saved } catch { $null = $_ } } }
}

function Invoke-Native([string]$Exe, [string[]]$Arguments, [string]$Dir = '', [double]$TimeoutMinutes = 10, [string]$StdIn = $null) {
    <# Запуск із межею часу неспання (по межі — зупинка дерева) і необов'язковим stdin; повертає код, ознаку межі й обидва потоки. #>
    $psi = New-StartInfo $Exe $Arguments $Dir
    $psi.RedirectStandardInput = ($null -ne $StdIn)
    # .NET Framework створює StandardInput з AutoFlush: BOM пишеться вже під час Start.
    $p = Invoke-WithStdinUtf8 { Start-Tree $psi }
    $out = $p.StandardOutput.ReadToEndAsync()
    $err = $p.StandardError.ReadToEndAsync()
    if ($null -ne $StdIn) {
        $w = New-Object System.IO.StreamWriter($p.StandardInput.BaseStream, $script:Utf8)
        $w.Write($StdIn)
        $w.Close()
    }
    $until = (Get-AwakeTime) + [timespan]::FromMinutes($TimeoutMinutes)
    while (-not $p.WaitForExit(1000) -and (Get-AwakeTime) -lt $until) { Wait-PowerPause; Invoke-HealthBeat }
    $timedOut = -not $p.HasExited
    if (-not $timedOut) { $p.WaitForExit() }
    Stop-Tree $p
    [pscustomobject]@{ Code = $(if ($timedOut) { -1 } else { $p.ExitCode }); TimedOut = $timedOut; Out = $out.Result; Err = $err.Result }
}

function Get-PollSeconds {
    <# Інтервал між проходами (poll_minutes) у секундах: спільна межа очікування мережі, замка бюджету й застряглої передачі git.
    Стенди підключають бібліотеку без головного скрипта: $script:Bound і $script:Limits там можуть бути не задані (strict mode). #>
    $bound = Get-Variable -Name Bound -Scope Script -ValueOnly -ErrorAction SilentlyContinue
    $limits = Get-Variable -Name Limits -Scope Script -ValueOnly -ErrorAction SilentlyContinue
    $poll = [double]$script:Defaults['poll_minutes']
    if ($bound -is [hashtable]) { $poll = Get-Limit $limits 'PollMinutes' 'poll_minutes' }
    [int][math]::Round($poll * 60)
}

# Вузол, без якого рушій не може оновити вхід (точка оновлення токена), і порт: `хост[:порт]`, порт за замовчуванням 443.
# Джерело — рядки виконуваних файлів, прочитані 28.11: agy 1.4.x — `https://oauth2.googleapis.com/token` (поряд
# `…: dial tcp: lookup oauth2.googleapis.com: no such host`; модельний вузол agy — `daily-cloudcode-pa.googleapis.com`);
# codex 0.171 (`app/resources/codex.exe` пакета OpenAI.Codex) — `https://auth.openai.com/oauth/token`; claude (`~/.local/bin/
# claude.exe`) — `TOKEN_URL: https://platform.claude.com/v1/oauth/token` (вузол запитів — `api.anthropic.com`). Стенд
# підставляє сюди локальний порт: слухач — «мережа є», закритий порт — «нема».
$script:EngineAuthHosts = @{ agy = 'oauth2.googleapis.com'; codex = 'auth.openai.com'; claude = 'platform.claude.com' }
# Змінна процесу ENGINE_AUTH_HOSTS=`рушій=хост[:порт];…` замінює вузли: стенди, що запускають обгортку окремими процесами, ставлять
# локальний слухач і не залежать від зовнішньої мережі (середовище.sh, auth_hosts_local).
foreach ($pair in ([string]$env:ENGINE_AUTH_HOSTS -split ';')) {
    $name, $target = $pair -split '=', 2
    if ($target) { $script:EngineAuthHosts[$name.Trim().ToLowerInvariant()] = $target.Trim() }
}

function Test-EngineReachable([string]$Engine) {
    <# Чи досяжний саме зараз вузол оновлення входу цього рушія (EngineAuthHosts): TCP-з'єднання з портом за межу очікування
    мережі — інтервал проходу (Get-PollSeconds, poll_minutes: «спільна межа очікування мережі»). Не GitHub і не «мережа
    взагалі»: 28.11 GitHub був недосяжний, а claude ходив до свого API; рушій без свого вузла не оновить токен і друкує
    «потрібен вхід» так само, як за справжнього виходу з акаунта. З'єднання, а не розв'язання імені: DNS-кеш Windows
    тримає ім'я ще певний час після обриву. Рушій не з таблиці — $true (перевірити нічим). Dispose перериває з'єднання,
    що не встигло. #>
    $target = [string]$script:EngineAuthHosts[$Engine.ToLowerInvariant()]
    if (-not $target) { return $true }
    $hostName, $port = $target -split ':', 2
    $client = New-Object System.Net.Sockets.TcpClient
    try { return [bool]($client.ConnectAsync($hostName, $(if ($port) { [int]$port } else { 443 })).Wait((Get-PollSeconds) * 1000) -and $client.Connected) }
    catch { return $false }
    finally { $client.Dispose() }
}

function Get-GitStallOptions([string[]]$GitArgs) {
    <# Мережевій команді git (fetch, ls-remote, push) — межа застряглої передачі: нуль байтів довше за poll_minutes (інтервал
    між проходами) обриває команду, а не тримає прохід до межі Invoke-Native (10 хв неспання). Нижча межа швидкості — 1 Б/с:
    лише повна відсутність руху. Фаза з'єднання й DNS цією межею не вимірюється. #>
    if ($GitArgs.Count -eq 0 -or $GitArgs[0] -cnotin @('fetch', 'ls-remote', 'push')) { return @() }
    @('-c', 'http.lowSpeedLimit=1', '-c', "http.lowSpeedTime=$(Get-PollSeconds)")
}

function Invoke-PassFetch([string[]]$GitArgs) {
    <# `git fetch` проходу з тривалістю в журналі (норма й вбитий fetch видно поряд): успіх і збій — один рядок, збій
    кидається далі як є. #>
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $result = 'ок'
    try { [void](Invoke-Git $GitArgs) } catch { $result = 'збій'; throw }
    finally { Write-Log "fetch проходу: $result за $($clock.Elapsed.TotalSeconds.ToString('0.0', [cultureinfo]::InvariantCulture)) с" }
}

function Invoke-Git([string[]]$GitArgs, [switch]$AllowFail, [double]$TimeoutMinutes = 10, [string]$Dir = '') {
    <# git у клоні ($RepoDir) чи в робочій копії слота (-Dir) без входу й без гачків. #>
    $d = $(if ($Dir) { $Dir } else { $RepoDir })
    $all = @('-C', $d, '-c', "core.hooksPath=$script:NoHooks", '-c', 'credential.helper=', '-c', 'core.quotepath=false') + @(Get-GitStallOptions $GitArgs) + $GitArgs
    $r = Invoke-Native $GitExe $all '' $TimeoutMinutes
    if ($r.Code -ne 0 -and -not $AllowFail) { throw "git $($GitArgs -join ' ') -> $($r.Code): $($r.Err.Trim())" }
    $r
}

function Get-RefSha([string]$Ref) {
    <# SHA коміту посилання або ''. #>
    $r = Invoke-Git @('rev-parse', '-q', '--verify', "$Ref^{commit}") -AllowFail
    if ($r.Code -ne 0) { return '' }
    $r.Out.Trim()
}

# --- межі з файла даних ---------------------------------------------------------------------------------------------

function Get-JsonProp($Obj, [string]$Name) {
    <# Властивість об'єкта з JSON або $null. #>
    if ($null -eq $Obj -or $Obj -is [string] -or $Obj -is [ValueType]) { return $null }
    $p = $Obj.PSObject.Properties[$Name]
    if ($null -eq $p) { return $null }
    $p.Value
}

function ConvertTo-Bounded($Value, $Range) {
    <# Число з JSON, обрізане до стелі [min, max]; не число — $null (тоді діє попереднє прийняте чи значення з коду). #>
    if ($Value -isnot [int] -and $Value -isnot [long] -and $Value -isnot [double] -and $Value -isnot [decimal]) { return $null }
    [Math]::Min([double]$Range[1], [Math]::Max([double]$Range[0], [double]$Value))
}

# Джерело межі (п.11): «власник ДД.ММ …» чи «вимір: …» з датою ДД.ММ і ще хоч одним числом (10970).
$script:LimitDateRx = '(?<![0-9])(?:0[1-9]|[12][0-9]|3[01])\.(?:0[1-9]|1[0-2])(?![0-9])'

function Test-LimitSource([string]$Text) {
    <# $true — у межі є джерело за форматом; інакше межа без джерела. Той самий розбір — у перевірка/перевірити_хеші.py. #>
    if ($Text.Length -gt 300 -or $Text -cmatch '[\x00-\x1f]') { return $false }
    if ($Text -cmatch ('\Aвласник ' + $script:LimitDateRx + '(?:[^0-9].*)?\z')) { return $true }
    if ($Text -cnotmatch '\Aвимір: ') { return $false }
    $d = [regex]::Match($Text, $script:LimitDateRx)
    $d.Success -and $Text.Remove($d.Index, $d.Length).Substring(6) -match '[0-9]'
}

function Get-LimitFields {
    <# Усі межі файла даних: слоти смуг і решта, у сталому порядку. #>
    @($script:LaneDefaults.Keys | ForEach-Object { "slots.$_" }) + @($script:Defaults.Keys | Sort-Object)
}

function Get-Limits {
    <# Межі смуг: `смуги.json` v2 з origin/main (не з робочої копії агента), обрізаний стелями.

    v2 — кожна межа `{"n": число, "джерело": "власник ДД.ММ …" | "вимір: … ДД.ММ"}`. Межа без джерела, v1 (міграція: числа
    без джерел), нема файла, кривий чи невідомий формат — попереднє прийняте значення (стан limits.json; нема — з коду), а
    поле — в unsourced для рядка «межа без джерела» стану ноутбука. Зміна файла в main діє на наступному проході без
    перевстановлення копій: читається він після `git fetch`, який перезаписує й origin/main, змінений у клоні. #>
    $l = @{ slots = [ordered]@{}; source = 'код'; unsourced = @(); claude_laptop = @() }
    foreach ($k in $script:LaneDefaults.Keys) { $l.slots[$k] = $script:LaneDefaults[$k] }
    foreach ($k in $script:Defaults.Keys) { $l[$k] = $script:Defaults[$k] }
    # Без теки стану (читач меж поза планувальником) попереднє не зберігається.
    $sd = $(try { [string]$script:StateDir } catch { '' })
    $prevPath = $(if ($sd) { Join-Path $sd 'limits.json' } else { '' })
    $prev = $null
    if ($prevPath -and (Test-Path -LiteralPath $prevPath)) { try { $prev = (Read-FileText $prevPath) | ConvertFrom-Json } catch { $null = $_ } }
    $doc = $null
    $r = Invoke-Git @('cat-file', 'blob', "$script:RemoteRoot/main:$script:LanesPath") -AllowFail
    if ($r.Code -eq 0 -and $r.Out.Length -le 8192) {
        try { $doc = $r.Out | ConvertFrom-Json } catch { Write-Log 'смуги.json не читається як JSON — попередні межі' }
    }
    if ($null -ne $doc) { $l.source = 'origin/main' }
    $v2 = $null -ne $doc -and [string](Get-JsonProp $doc 'v') -eq '2'
    $accepted = [ordered]@{}
    foreach ($f in @(Get-LimitFields)) {
        $lane = $(if ($f.StartsWith('slots.')) { $f.Substring(6) } else { '' })
        $range = $(if ($lane) { $script:Ceil.slots } else { $script:Ceil[$f] })
        $node = $null
        if ($v2) { $node = $(if ($lane) { Get-JsonProp (Get-JsonProp $doc 'slots') $lane } else { Get-JsonProp $doc $f }) }
        $v = $null
        if (Test-LimitSource ([string](Get-JsonProp $node 'джерело'))) { $v = ConvertTo-Bounded (Get-JsonProp $node 'n') $range }
        if ($null -eq $v) {
            $l.unsourced += $f
            $v = ConvertTo-Bounded (Get-JsonProp $prev $f) $range
        }
        if ($null -eq $v) { continue }
        $accepted[$f] = $v
        if ($lane) { $l.slots[$lane] = [int][Math]::Floor($v) } else { $l[$f] = $v }
    }
    # Межі сторожа GPU-замка лише з файла й лише з джерелом: без джерела (чи файла) сторож не діє; значення в коді не дублюється.
    foreach ($f in @('gpu_stall_minutes', 'gpu_stall_percent')) {
        $node = $(if ($v2) { Get-JsonProp $doc $f } else { $null })
        if (Test-LimitSource ([string](Get-JsonProp $node 'джерело'))) {
            $v = ConvertTo-Bounded (Get-JsonProp $node 'n') @(0, [double]::MaxValue)
            if ($null -ne $v) { $l[$f] = $v }
        }
    }
    $text = $accepted | ConvertTo-Json -Compress
    $old = $(if ($prevPath -and (Test-Path -LiteralPath $prevPath)) { (Read-FileText $prevPath) } else { '' })
    if ($prevPath -and $accepted.Count -gt 0 -and $text -cne $old) { Write-FileAtomic $prevPath $text }
    # Наряди Claude, яким потрібен ноутбук без відеокарти (LM Studio, фото, локальні програми): лише назви за шаблоном.
    $l.claude_laptop = @(@(Get-JsonProp $doc 'claude_laptop') | Where-Object { $_ -is [string] -and $_ -cmatch $script:SlugPattern } | Select-Object -First 64)
    $l
}

function Get-Limit($Limits, [string]$Param, [string]$Key) {
    <# Значення межі: параметр, заданий явно (задача планувальника, стенд), сильніший за файл даних. #>
    if ($script:Bound.ContainsKey($Param)) { return [double]$script:Bound[$Param] }
    if ($null -eq $Limits) { return [double]$script:Defaults[$Key] }
    [double]$Limits[$Key]
}

# --- позначки ------------------------------------------------------------------------------------------------------

function Get-Lane([string]$Model) {
    <# Смуга за назвою моделі з позначки. #>
    if ($Model.StartsWith('cc-')) { return 'claude' }
    if ($Model -cmatch '^gpt-') { return 'codex' }
    'agy'
}

# Клас моделі за назвою: код — flash, проєктування — pro; інше — без каскаду.
function Get-ModelClass([string]$Model) {
    $t = @(Get-NameTokens $Model)
    if ($t -contains 'flash') { return 'code' }
    if ($t -contains 'pro') { return 'design' }
    ''
}

# Каскад моделей «проєктування» (pro): наступна за пулом після самої моделі позначки; далі лише Codex (-CodexFallbackModel).
$script:ClaudeCascadeModel = 'claude-opus-5-5-high'

# Кандидати каскаду за порядком: модель позначки → [claude-opus-5-5-high для проєктування] → Codex (CodexModel, якщо задано).
# Єдиний порядок: gemini_run.ps1 (Get-Cascade, Select-Engine) вибирає за ним рушій, claude_run.ps1 (Get-CascadeZero) — чи є що брати.
function Get-CascadePlan([string]$Model, [string]$CodexModel = '') {
    $c = @($Model)
    if ((Get-ModelClass $Model) -eq 'design') { $c += $script:ClaudeCascadeModel }
    if ($CodexModel) { $c += $CodexModel }
    $c
}

$script:ChainConfigPath = 'аудит/адаптери/gemini/ланцюг.json'

function Get-CodexPauseUntil($Config) {
    <# Читає необов'язковий час UTC `codex_pause_until` у ланцюг.json, до якого каскад agy не бере Codex. #>
    $prop = $Config.PSObject.Properties['codex_pause_until']
    if ($null -eq $prop -or $null -eq $prop.Value) { return $null }
    $v = $prop.Value
    if ($v -is [datetime]) {
        if ($v.Kind -ne [DateTimeKind]::Utc) { throw 'CHAIN_CONFIG' }
        return [datetimeoffset]::new($v)
    }
    $t = [datetimeoffset]::MinValue
    if ([string]$v -cmatch '^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$' -and
        [datetimeoffset]::TryParseExact([string]$v, "yyyy-MM-dd'T'HH:mm:ss'Z'", [cultureinfo]::InvariantCulture, [Globalization.DateTimeStyles]::AssumeUniversal, [ref]$t)) { return $t }
    throw 'CHAIN_CONFIG'
}

$script:CodexPauseLogged = @{}
function Test-CodexPause([datetimeoffset]$Now = [datetimeoffset]::UtcNow) {
    <# Пауза Codex діє: `codex_pause_until` з ланцюг.json на origin/main ще
    попереду. Файла нема — паузи нема. Файл чи поле кривий — діє (відмова за невідомого, не мовчазний каскад на Codex), рядок
    журналу раз на причину в процесі. Каскад agy (Get-Cascade в gemini_run.ps1) під паузою не додає Codex. #>
    $r = Invoke-Git @('cat-file', 'blob', "$script:RemoteRoot/main:$script:ChainConfigPath") -AllowFail
    if ($r.Code -ne 0) { return $false }
    $why = ''
    try {
        $until = Get-CodexPauseUntil ($r.Out | ConvertFrom-Json)
        if ($null -eq $until) { return $false }
        if ($Now -ge $until) { return $false }
        $why = 'діє до ' + $until.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", [cultureinfo]::InvariantCulture)
    } catch { $why = 'codex_pause_until у ланцюг.json не розібрано (CHAIN_CONFIG), пауза вважається чинною' }
    if (-not $script:CodexPauseLogged.ContainsKey($why)) { $script:CodexPauseLogged[$why] = $true; Write-Log "пауза Codex: $why — Codex у каскаді agy нема" }
    $true
}

function ConvertTo-Marker([string]$Line) {
    <# Рядок for-each-ref (посилання, SHA, час коміту, тема коміту) -> позначка; Valid=$false — назва не за форматом.

    Cancel — голова позначки є комітом «ЗНЯТО…» диспетчера: він може пушити в гілку позначки, але не видаляти її, тож
    зняття — новий коміт поверх; Reason — решта теми. #>
    $f = $Line -split "`t", 4
    $rest = $f[0].Substring($f[0].IndexOf('gemini-queue/') + 'gemini-queue/'.Length)
    $parts = @($rest -split '/')
    $subject = $(if ($f.Count -eq 4) { $f[3] } else { '' })
    # Тема без сталої скрипта: стенди імпортують ConvertTo-Marker окремо від решти файла.
    $cancel = $subject -cmatch '^ЗНЯТО(.*)$'
    $reason = $(if ($cancel) { $Matches[1].Trim(" `t:—-".ToCharArray()) } else { '' })
    $m = [pscustomobject]@{ Ref = $f[0]; Name = 'gemini-queue/' + $rest; Sha = $f[1]; Time = [long]$f[2]
        Slug = ''; Model = ''; N = ''; Cond = ''; Prio = 5; Deadline = ''; Gpu = $false; Lane = ''; Seen = [long]0; Valid = $false
        Cancel = $cancel; Reason = $reason }
    if ($parts.Count -lt 3 -or $parts.Count -gt 4) { return $m }
    if ($parts[0] -notmatch $script:SlugPattern -or $parts[0].Contains('..') -or $parts[0].EndsWith('.lock')) { return $m }
    if ($parts[1] -notmatch $script:ModelPattern -or $parts[2] -notmatch '^[1-9][0-9]{0,2}$') { return $m }
    if ($parts.Count -eq 4) {
        if ($parts[3] -cnotmatch $script:CondPattern) { return $m }
        $kinds = @{}
        foreach ($t in ($parts[3] -split '-')) {
            $k = $t.Substring(0, 1)
            if ($kinds.ContainsKey($k)) { return $m }
            $kinds[$k] = 1
            if ($t -eq 'gpu') { $m.Gpu = $true }
            elseif ($k -eq 'p') { $m.Prio = [int]$t.Substring(1) }
            else {
                $dt = [datetime]::MinValue
                if (-not [datetime]::TryParseExact($t.Substring(1), 'yyyyMMddHHmm', [cultureinfo]::InvariantCulture, 'None', [ref]$dt)) { return $m }
                $m.Deadline = $t.Substring(1)
            }
        }
        $m.Cond = $parts[3]
    }
    $m.Slug = $parts[0]; $m.Model = $parts[1]; $m.N = $parts[2]; $m.Lane = Get-Lane $parts[1]; $m.Valid = $true
    $m
}

function Test-MarkerCancelled($M) {
    <# Позначку знято комітом «ЗНЯТО…» (поле Cancel з ConvertTo-Marker); об'єкт позначки без цього поля — не знятий. #>
    $p = $M.PSObject.Properties['Cancel']
    $null -ne $p -and [bool]$p.Value
}

function Get-Markers([string]$Pattern = $script:QueuePrefix) {
    <# Усі позначки черги з origin (після fetch), і криві — з Valid=$false; $Pattern — одна позначка (повна назва посилання). #>
    $fmt = '%(refname)%09%(objectname)%09%(committerdate:unix)%09%(contents:subject)'
    $r = Invoke-Git @('for-each-ref', "--format=$fmt", $Pattern)
    @(foreach ($line in ($r.Out -split "`n")) { if ($line.Trim()) { ConvertTo-Marker $line.Trim() } })
}

function Get-TaskSource($M) {
    <# Усі наряди використовують спільне визначення шляху шаблону. #>
    Get-AutoTaskPath $M.Slug
}

# Ключ стану — від канонічної назви, а не від $M.Ref: Ref залежить від простору посилань рушія (Set-RemoteRoot), і ключі
# позначок claude-run змінилися б разом із ним (13.11, #3527: давні виконані позначки стали новими). Назва — `gemini-queue/…`.
function Get-MarkerKey($M) { "refs/remotes/origin/$($M.Name) $($M.Sha)" }

function Get-StatePath([string]$Key, [string]$StateDir = $script:StateDir) { Join-Path $StateDir ((Get-Sha256Hex $Key) + '.txt') }

function Get-ClaimPath([string]$StatePath) { $StatePath -replace '\.txt$', '.claim' }

function Add-FirstSeen($Markers) {
    <# Час першої появи позначки на ноутбуці (файл `<ключ>.seen`) — «час постановки» для рівних за пріоритетом і строком. #>
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    foreach ($m in $Markers) {
        $p = (Get-StatePath (Get-MarkerKey $m)) -replace '\.txt$', '.seen'
        $t = 0L
        if (Test-Path -LiteralPath $p) { [void][long]::TryParse([System.IO.File]::ReadAllText($p).Trim(), [ref]$t) }
        if ($t -le 0) { $t = $now; Write-FileAtomic $p ([string]$now) }
        $m.Seen = $t
    }
}

function Get-OrderedMarkers($Markers) {
    <# Порядок узяття: пріоритет, строк (без строку — після всіх), перша поява, час коміту, назва.

    Sort-Object, а не [Array]::Sort(ключі, позначки): PowerShell передає масив позначок методу копією, і сортувалися лише
    ключі (стенд смуг, 26.10). #>
    Add-FirstSeen $Markers
    @($Markers | Sort-Object @{ Expression = { $_.Prio } }, @{ Expression = { if ($_.Deadline) { $_.Deadline } else { '999999999999' } } },
        @{ Expression = { $_.Seen } }, @{ Expression = { $_.Time } }, @{ Expression = { $_.Name } })
}

function Get-ReviewTime {
    <# Поточна секунда UTC; стенд підміняє годинник без реального чекання. #>
    [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
}

# Спільна політика потрібна й при самостійному завантаженні бібліотеки черги.
if (-not (Get-Command Test-ReviewBranch -ErrorAction SilentlyContinue)) { . (Join-Path $PSScriptRoot 'wrapper_health.ps1') }

function Read-AutoApiBudget([string]$Path, [long]$Now) {
    <# Спільний бюджет публічного REST (`review-api.json`): запити за рухоме вікно й спільна пауза. Файла нема — порожній
    бюджет; пошкоджений — $null (непорахованих запитів не дозволяємо). Викликач тримає замок `review-api.lock`. #>
    if (-not (Test-Path -LiteralPath $Path)) { return [pscustomobject]@{ Calls = @(); Until = 0L } }
    try {
        $saved = (Read-FileText $Path) | ConvertFrom-Json
        # Get-JsonProp не годиться для calls: порожній масив функція віддає в конвеєр як $null.
        $pc = $(if ($saved -is [pscustomobject]) { $saved.PSObject.Properties['calls'] }); $pu = $(if ($saved -is [pscustomobject]) { $saved.PSObject.Properties['until'] })
        if ($null -eq $pc -or $null -eq $pu -or $null -eq $pc.Value -or $null -eq $pu.Value) { return $null }
        [pscustomobject]@{ Calls = @($pc.Value | Where-Object { [long]$_ -gt ($Now - $script:ReviewApiWindow) }); Until = [long]$pu.Value }
    } catch { $null }
}

function Open-ReviewApiLock {
    <# Замок бюджету review-api.json: зайнятий — чекає, а не відмовляє одразу. Його тримають лише на читання й запис бюджету
    (мережа поза замком), тож друга позначка того ж проходу чекає частки секунди і йде в мережу, а не в REVIEW_API.
    Межа чекання — інтервал проходу poll_minutes (Get-PollSeconds): довше за прохід чекати нема сенсу, наступний прохід
    повторить; період опитування — GpuStartPollMs. $null — теки смуги нема чи замок не звільнився за межу. #>
    if (-not (Test-Path -LiteralPath $LaneDir)) { return $null }
    $path = Join-Path $LaneDir 'review-api.lock'
    $clock = [Diagnostics.Stopwatch]::StartNew()
    while ($true) {
        $lock = Open-Lock $path
        if ($null -ne $lock) { return $lock }
        if ($clock.Elapsed.TotalSeconds -ge (Get-PollSeconds)) { return $null }
        Start-Sleep -Milliseconds $script:GpuStartPollMs
    }
}

function Get-ReviewApiCause($Err) {
    <# Безпечна ознака відмови публічного запиту: `HTTP <код>`, `межа часу`, `мережа <статус>`, `відповідь` (тіло не те, що
    чекали), інакше `запит <тип винятку>`. Текст винятку й відповіді сервера не йде в рядок: журнал і стан відкриті. #>
    $ex = $(if ($Err -is [Management.Automation.ErrorRecord]) { $Err.Exception } else { $Err })
    if ($ex -isnot [Exception]) { return 'запит' }
    if ($ex.Message -ceq 'REVIEW_RESPONSE') { return 'відповідь' }
    for ($e = $ex; $null -ne $e; $e = $e.InnerException) {
        $resp = $e.PSObject.Properties['Response']
        if ($null -ne $resp -and $null -ne $resp.Value -and $null -ne $resp.Value.PSObject.Properties['StatusCode']) {
            $code = [int]$resp.Value.StatusCode
            if ($code -gt 0) { return "HTTP $code" }
        }
        $type = $e.GetType().FullName
        if ($type -ceq 'System.Net.WebException') {
            if ([string]$e.Status -ceq 'Timeout') { return 'межа часу' }
            return "мережа $($e.Status)"
        }
        if ($type -cmatch '^System\.(?:TimeoutException|OperationCanceledException|Threading\.Tasks\.TaskCanceledException)$') { return 'межа часу' }
        if ($type -cmatch '^System\.(?:Net\.Http\.HttpRequestException|Net\.Sockets\.SocketException|IO\.IOException)$') { return 'мережа' }
    }
    if ($ex.Message -cmatch '(?<![0-9A-Za-z])HTTP ([45][0-9]{2})(?![0-9])|\(([45][0-9]{2})\)') { return 'HTTP ' + $(if ($Matches[1]) { $Matches[1] } else { $Matches[2] }) }
    "запит $($ex.GetType().Name)"
}

function Use-AutoApiBudget {
    <# Один запит публічного REST зі спільного бюджету (ті самі файл, замок і межа, що в Get-AutoReviewState): запит
    резервується до мережі, тож збій і перезапуск не обнуляють витраченого. $false — замка нема, бюджет пошкоджений, діє
    спільна пауза чи вичерпано межу: викликач у мережу не йде. #>
    $lock = $null
    try {
        $lock = Open-ReviewApiLock
        if ($null -eq $lock) { return $false }
        $path = Join-Path $LaneDir 'review-api.json'
        $now = Get-ReviewTime
        $saved = Read-AutoApiBudget $path $now
        if ($null -eq $saved -or $now -lt $saved.Until -or $saved.Calls.Count -ge $script:ReviewApiLimit) { return $false }
        Write-FileAtomic $path ([ordered]@{calls=@($saved.Calls) + @($now);until=$saved.Until} | ConvertTo-Json -Compress)
        $true
    } catch { $false }
    finally { if ($null -ne $lock) { $lock.Dispose() } }
}

function Set-AutoApiPause {
    <# Мережева відмова публічного запиту ставить спільну паузу ReviewApiBackoff с, як у Get-AutoReviewState. #>
    $lock = $null
    try {
        $lock = Open-ReviewApiLock
        if ($null -eq $lock) { return }
        $path = Join-Path $LaneDir 'review-api.json'
        $now = Get-ReviewTime
        $saved = Read-AutoApiBudget $path $now
        if ($null -eq $saved) { return }
        Write-FileAtomic $path ([ordered]@{calls=@($saved.Calls);until=($now + $script:ReviewApiBackoff)} | ConvertTo-Json -Compress)
    } catch { $null = $_ }
    finally { if ($null -ne $lock) { $lock.Dispose() } }
}

function Get-AutoReviewState([string]$Slug) {
    <# Звіряє PR один раз безпосередньо перед моделлю, лише у вже вільному слоті.

    Спільний файл під замком обох облікових записів обмежує всі три смуги 30 запитами за рухому годину.
    Успішний LIVE не кешується: кожен справжній запуск отримує свіжий стан PR. `перевірка-<PR>` несе лише номер PR:
    злитий чи закритий PR — STALE до моделі (позначки перевірок давно злитих PR інакше доїдали квоту). #>
    if ($Slug -cmatch '^автоперевірка-([1-9][0-9]{0,8})-([0-9a-f]{40})$') { $number = $Matches[1]; $head = $Matches[2] }
    elseif ($Slug -cmatch '^перевірка-([1-9][0-9]{0,8})$') { $number = $Matches[1]; $head = '' }
    else { return 'LIVE' }
    $script:ReviewApiCause = ''
    $lock = $null
    try {
        $lock = Open-ReviewApiLock
        if ($null -eq $lock) { $script:ReviewApiCause = 'замок'; return 'REVIEW_API' }
        $path = Join-Path $LaneDir 'review-api.json'
        $now = Get-ReviewTime
        $saved = Read-AutoApiBudget $path $now
        # Пошкоджений бюджет не дозволяє непорахованих запитів.
        if ($null -eq $saved) { $script:ReviewApiCause = 'бюджет пошкоджено'; return 'REVIEW_API' }
        $calls = $saved.Calls; $until = $saved.Until
        if ($now -lt $until) { $script:ReviewApiCause = 'чекання'; return 'REVIEW_API' }
        if ($calls.Count -ge $script:ReviewApiLimit) { $script:ReviewApiCause = 'бюджет вичерпано'; return 'REVIEW_API' }
        # Резервуємо запит до мережі: 403/429, тайм-аут і падіння процесу також входять у бюджет.
        Write-FileAtomic $path ([ordered]@{calls=@($calls) + @($now);until=0L} | ConvertTo-Json -Compress)
    } catch { $script:ReviewApiCause = 'збій обгортки'; return 'REVIEW_API' }
    finally { if ($null -ne $lock) { $lock.Dispose() } }
    # Запит — поза замком: -TimeoutSec не міряє розпізнавання імені (гальма getaddrinfo сягали 30 с), тож замок на час
    # запиту не мав би верхньої межі, а друга позначка того ж проходу ішла б у REVIEW_API.
    try {
        $pr = Invoke-RestMethod -Uri "https://api.github.com/repos/mightyrochy/kod-shi-data/pulls/$number" -Method Get -TimeoutSec 20 -MaximumRedirection 0 -Headers @{Accept='application/vnd.github+json'; 'User-Agent'='kod-shi-wrapper'}
        if ([string]$pr.number -cne $number -or $pr.state -cnotin @('open','closed') -or [string]$pr.head.sha -cnotmatch '^[0-9a-f]{40}$') { throw 'REVIEW_RESPONSE' }
        if ($pr.state -cne 'open') { return 'STALE' }
        if (-not $head) { return 'LIVE' }
        if ($pr.head.sha -cne $head) { return 'STALE' }
        if ($pr.user.login -cne 'mightyrochy' -or $null -eq $pr.head.repo -or $pr.head.repo.full_name -cne 'mightyrochy/kod-shi-data' -or $pr.base.repo.full_name -cne 'mightyrochy/kod-shi-data' -or $pr.base.ref -cne 'main' -or (Test-ReviewBranch ([string]$pr.head.ref))) { return 'STALE' }
        'LIVE'
    } catch {
        $script:ReviewApiCause = Get-ReviewApiCause $_
        Set-AutoApiPause
        'REVIEW_API'
    }
}

function Enter-ReviewWait($M, [hashtable]$Resume = @{}, [string]$Cause = $script:ReviewApiCause) {
    <# Повертає позначку після відмови REST чи вичерпання бюджету без збільшення retakes і кінцевого звіту. Ознака причини
    (Get-AutoReviewState) іде в стан позначки (`reason`) і в рядок журналу, щоб позначка, що не стартує, мала пояснення.
    $Resume — продовження попередньої спроби (Get-WaitResume), чекання його переносить. #>
    [void](Set-MarkerWait $M ((Get-ReviewTime) + $script:ReviewApiBackoff) (@{group='REVIEW_API';reason=$Cause} + $Resume))
    Write-Log "позначка $($M.Name): REVIEW_API ($Cause); спроба збережена, повтор у черзі"
}

function Get-PlanFailReason([string]$Message) {
    <# Коротка причина збою плану для стану позначки й примітки в #1856: код обгортки (AUTO_*, REVIEW_*), статус HTTP чи
    PLAN_ERROR; текст відповіді сервера в стан не йде. #>
    if ($Message -cmatch '^(?:AUTO|REVIEW)_[A-Z_]{1,30}$') { return $Message }
    if ($Message -cmatch '\(([45][0-9]{2})\)|status code does not indicate success: ([45][0-9]{2})') { return 'HTTP_' + $(if ($Matches[1]) { $Matches[1] } else { $Matches[2] }) }
    'PLAN_ERROR'
}

function Enter-PlanWait($M, [string]$Reason, [hashtable]$Resume = @{}) {
    <# Збій побудови плану живого (Add-AutoTaskContext для автоживого). Бюджет запитів вичерпано (AUTO_BUDGET) — це не
    вада, а чекання вікна: як REVIEW_API, без лічильника. Решта — окреме чекання PlanBackoff с з лічильником retakes
    (спільна межа MaxRetakes): повертає $false, коли межу вичерпано і чекання не записано, — викликач кінчає наряд
    кодом PLAN_FAILED, який будить диспетчера (не тихий REVIEW_API без кінця). #>
    # Автоперевірка PR (не план): її збій API лишається REVIEW_API — повтор у черзі під бюджетом, як і було.
    if ($M.Slug -cnotmatch '^автоживий-[0-9a-f]{40}$' -or $Reason -ceq 'AUTO_BUDGET') { Enter-ReviewWait $M $Resume $(if ($Reason -ceq 'AUTO_BUDGET') { 'бюджет' } else { Get-PlanFailReason $Reason }); return $true }
    $why = Get-PlanFailReason $Reason
    $n = Set-MarkerWait $M ((Get-ReviewTime) + $script:PlanBackoff) (@{group='PLAN_WAIT';reason=$why;retake=$true} + $Resume)
    if ($null -eq $n) { Write-Log "позначка $($M.Name): план не збудовано (${why}: $(([regex]::Replace($Reason, '[\x00-\x1f\x7f]+', ' ')).Trim())) понад $($script:MaxRetakes) разів — PLAN_FAILED"; return $false }
    Write-Log "позначка $($M.Name): план не збудовано ($why); повтор $n із $($script:MaxRetakes) за $($script:PlanBackoff) с"
    $true
}

function Get-MarkerState($M, [string]$StateDir = $script:StateDir) {
    <# NEW — не бачили; TAKEN — узята (файл `.claim`); WAIT — чекає скидання квоти (Wait.until, unix); DONE — інше. #>
    $sp = Get-StatePath (Get-MarkerKey $M) $StateDir
    if (Test-Path -LiteralPath (Get-ClaimPath $sp)) { return [pscustomobject]@{ Kind = 'TAKEN'; Wait = $null } }
    if (-not (Test-Path -LiteralPath $sp)) { return [pscustomobject]@{ Kind = 'NEW'; Wait = $null } }
    $t = (Read-FileText $sp)
    if ($t.StartsWith('WAIT {')) {
        try { return [pscustomobject]@{ Kind = 'WAIT'; Wait = ($t.Substring(5) | ConvertFrom-Json) } } catch { $null = $_ }
    }
    [pscustomobject]@{ Kind = 'DONE'; Wait = $null }
}

function Test-MarkerReady($State) {
    <# Позначку можна брати: нова або час чекання квоти минув. #>
    if ($State.Kind -eq 'NEW') { return $true }
    $State.Kind -eq 'WAIT' -and [DateTimeOffset]::UtcNow.ToUnixTimeSeconds() -ge [long]$State.Wait.until
}

function New-Claim($M, [string]$Id) {
    <# Атомарне узяття: файл `.claim` створюється лише якщо його нема (CreateNew) — дві смуги чи два слоти одну позначку
    не візьмуть. $true — узято цим викликом. #>
    $p = Get-ClaimPath (Get-StatePath (Get-MarkerKey $M))
    try { $fs = [System.IO.File]::Open($p, 'CreateNew', 'Write', 'None') } catch { return $false }
    try { $b = $script:Utf8.GetBytes($Id); $fs.Write($b, 0, $b.Length) } finally { $fs.Dispose() }
    $true
}

function Remove-Claim([string]$StatePath) {
    <# Звільнити узяття позначки (після кінця чи переходу в чекання квоти). #>
    Remove-Item -LiteralPath (Get-ClaimPath $StatePath) -Force -ErrorAction SilentlyContinue
}

function Get-Retakes([string]$StatePath) {
    <# Скільки разів позначку вже повернули в чергу за квотою: лічильник `retakes` несуть і WAIT, і STARTED (запуск не
    стирає його — інакше кожна відмова рахувалась би першою і межа MaxRetakes була б недосяжна). #>
    if (-not (Test-Path -LiteralPath $StatePath)) { return 0 }
    $t = (Read-FileText $StatePath)
    if ($t -match '^(WAIT|STARTED) .*"retakes":\s*([0-9]{1,3})') { return [int]$Matches[2] }
    0
}

function Set-MarkerWait($M, [long]$Until, [hashtable]$Extra) {
    <# Позначка чекає скидання квоти до $Until (unix): спроба не спалена, ту саму позначку візьме та сама смуга.
    Повертає число повернень у чергу; понад MaxRetakes — $null (чекання не записано, далі кінець із кодом квоти). #>
    $sp = Get-StatePath (Get-MarkerKey $M)
    $n = Get-Retakes $sp
    if ($Extra.ContainsKey('retake') -and $Extra.retake) { $n++ }
    if ($n -gt $script:MaxRetakes) { return $null }
    $j = [ordered]@{ until = $Until; until_utc = (Get-UtcStamp ([DateTimeOffset]::FromUnixTimeSeconds($Until).UtcDateTime)); marker = $M.Name; retakes = $n }
    foreach ($k in $Extra.Keys) { if ($k -ne 'retake') { $j[$k] = $Extra[$k] } }
    Write-FileAtomic $sp ('WAIT ' + ($j | ConvertTo-Json -Compress))
    Remove-Claim $sp
    $n
}

function Set-NetworkWait($M, [hashtable]$Resume = @{}) {
    <# Обрив мережі посеред прогону: позначка чекає інтервал проходу (Get-PollSeconds, «спільна межа очікування мережі»),
    спроба не спалена, лічильник retakes і межа MaxRetakes — ті самі, що в квоти. Без мережі прохід обривається на git fetch,
    тож під час відключення повторів нема. Одне чекання для обох смуг (claude_run.ps1, gemini_run.ps1); $Resume —
    продовження (Get-WaitResume). Повертає число повернень чи $null понад межу. #>
    Set-MarkerWait $M ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds() + (Get-PollSeconds)) (@{ retake = $true; group = 'NETWORK' } + $Resume)
}

function Get-WaitResume($Wait) {
    <# Продовження попередньої спроби з чекання позначки (об'єкт `WAIT {…}`, $null — нема): `head` — голова гілки, з якої
    почне повтор, `base` — основа доставки, від якої рахують зроблене (main, опублікована гілка чи злиття main обгорткою:
    те, що є поза клоном або не є роботою агента). Кожне чекання переносить обидва разом: повтор, що рахував від своєї
    голови, не публікував коміти попередньої спроби, а чекання без голови починало з origin і губило їх.
    `run` і `conversation` — прогін, чию копію задачі з незакоміченою роботою лишило чекання мережі, і розмова рушія в
    ній (gemini_run.ps1, Enter-RunNetworkWait): повтор іде тим самим прогоном у тій самій копії й розмові; копію, поки на
    неї вказує стан WAIT, не прибирає Clear-TaskCopies. #>
    $r = @{ head = [string](Get-JsonProp $Wait 'head'); base = [string](Get-JsonProp $Wait 'base') }
    foreach ($k in @('run', 'conversation')) { $v = [string](Get-JsonProp $Wait $k); if ($v) { $r[$k] = $v } }
    $r
}

function Clear-UnstartedClaim([string]$StatePath) {
    <# Узяття без запуску: помилка до STARTED (робоча копія, запуск процесу наряду) не лишає позначку вилученою з черги —
    claim звільняється, стан (NEW чи WAIT) зберігається. Позначку з STARTED закриває Resume-Interrupted. #>
    $t = ''
    if (Test-Path -LiteralPath $StatePath) { try { $t = (Read-FileText $StatePath) } catch { $null = $_ } }
    if ($t.StartsWith('STARTED ')) { return }
    Remove-Claim $StatePath
}

function Get-FailReason($Err) {
    <# Причина збою одним рядком для стану чекання й примітки в #1856 (blocked-reasons.json): тип винятку, текст, місце
    в скрипті (файл:рядок), приватне прибрано (Hide-Private), рядок скорочено до межі приміток (ConvertTo-NoteText). #>
    $text = [string]$Err
    if ($Err -is [System.Management.Automation.ErrorRecord]) {
        $text = $Err.Exception.GetType().Name + ': ' + $Err.Exception.Message
        $info = $Err.InvocationInfo
        if ($null -ne $info -and $info.ScriptName) { $text += ' (' + [IO.Path]::GetFileName([string]$info.ScriptName) + ':' + $info.ScriptLineNumber + ')' }
    } elseif ($Err -is [Exception]) { $text = $Err.GetType().Name + ': ' + $Err.Message }
    ConvertTo-NoteText ([regex]::Replace((Hide-Private $text), '\s+', ' '))
}

function Hide-Private([string]$Text) {
    <# Приватне в тексті прибрано: шляхи профілю користувача (`C:\Users\<ім'я>`, `/home/<ім'я>`, $env:USERPROFILE) — `~`,
    облікові дані в URL, ключі, `Bearer`, JWT і секретні поля — `***`. Репозиторій відкритий, а текст може піти в GitHub;
    єдиний фільтр і для рядка причини (Get-FailReason), і для багаторядкового доказу в `<id>.tail.txt`. Рядків не склеює
    й не скорочує. #>
    $text = $Text
    if ($env:USERPROFILE -and $env:USERPROFILE -ne [IO.Path]::GetPathRoot($env:USERPROFILE)) { $text = [regex]::Replace($text, [regex]::Escape($env:USERPROFILE), '~', 'IgnoreCase') }
    $text = [regex]::Replace($text, '(?i)(?:[a-z]:)?[\\/]+(?:users|home)[\\/]+(?!public\b)[^\\/\s''"]+', '~')
    $text = [regex]::Replace($text, '(?<=://)[^/@\s]+@', '')
    $text = [regex]::Replace($text, '\b(?:gh[pousr]_|github_pat_|sk-)[A-Za-z0-9_-]{8,}', '***')
    # Текст помилки рушія (AGY_ERROR, QUOTA, AUTH…) може нести заголовок авторизації, JWT чи секретне поле у відповіді API.
    $text = [regex]::Replace($text, '(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{8,}', 'Bearer ***')
    $text = [regex]::Replace($text, ('\bey' + 'J[A-Za-z0-9_-]{10,}'), '***')
    [regex]::Replace($text, ('(?i)([A-Za-z0-9_.-]*(?:to' + 'ken|sec' + 'ret|pass' + 'w(?:or)?d|pwd|api[_-]?key|authori[sz]ation|credential|cookie)[A-Za-z0-9_.-]*[''"]?\s*[:=]\s*)(?:"[^"\s]{16,}"|''[^''\s]{16,}''|[^\s,;}"'']{16,})'), '$1***')
}

function Get-StartFailReason([string]$StatePath, [string]$Reason = '') {
    <# Остання причина відмови до запуску: цієї спроби, а нема — записана у чеканні попередньої (WAIT, група START). Причину
    між спробами несе сам стан позначки: процес наряду живе секунди, а кінцевий CRASH пише вже п'ята-шоста спроба. #>
    if ($Reason) { return $Reason }
    if (-not (Test-Path -LiteralPath $StatePath)) { return '' }
    try {
        $t = (Read-FileText $StatePath)
        if ($t.StartsWith('WAIT {')) {
            $j = $t.Substring(5) | ConvertFrom-Json
            if ([string](Get-JsonProp $j 'group') -ceq 'START') { return [string](Get-JsonProp $j 'reason') }
        }
    } catch { $null = $_ }
    ''
}

function Add-CrashNote([string]$NotesPath, [string]$Marker, [string]$Reason, [int]$Attempts = 0) {
    <# Причина кінцевого CRASH — примітка в blocked-reasons.json, звідки її бере розділ «Причини ЗАБЛОКОВАНО без гілки» в
    #1856: рядок диспетчерові несе лише код, а текст винятку без цього лишався б у журналі обгортки, якого ніхто, крім
    gemini, не читає. $Attempts > 0 — відмова до запуску, стільки спроб було. #>
    $head = $(if ($Attempts -gt 0) { "CRASH до запуску ($Attempts спроб)" } else { 'CRASH' })
    try { Add-Note $NotesPath $Marker ($head + ': ' + $(if ($Reason) { $Reason } else { 'причина не записана' })) }
    catch { Write-Log "причина CRASH не записана: $($_.Exception.Message)" }
}

function Step-FailedStart($M, [string]$StatePath, [string]$Reason = '') {
    <# Відмова до STARTED (робоча копія, запуск процесу наряду) — та сама ланка claim -> STARTED, що й квота: рахується
    тим самим лічильником `retakes` і тією самою межею MaxRetakes. 'NONE' — claim уже звільнено (слот чи GPU зайняті,
    кінець, чекання) або є STARTED; 'RETRY' — claim звільнено, позначка в черзі (стан WAIT, група START, без чекання,
    причина — поле `reason`); 'LIMIT' — межа: чекання не записано, claim лишається, викликач закриває позначку
    кінцевим станом і рядком. #>
    $t = ''
    if (Test-Path -LiteralPath $StatePath) { try { $t = (Read-FileText $StatePath) } catch { $null = $_ } }
    if ($t.StartsWith('STARTED ') -or -not (Test-Path -LiteralPath (Get-ClaimPath $StatePath))) { return 'NONE' }
    # Продовження попереднього чекання за квотою (голова й основа доставки) не губиться.
    $wait = $null
    if ($t.StartsWith('WAIT {')) { try { $wait = $t.Substring(5) | ConvertFrom-Json } catch { $null = $_ } }
    $n = Set-MarkerWait $M ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds()) (@{ retake = $true; group = 'START'; reason = (Get-StartFailReason $StatePath $Reason) } + (Get-WaitResume $wait))
    if ($null -eq $n) { return 'LIMIT' }
    Write-Log "позначка $($M.Name): відмова до запуску, повернено в чергу ($n із $script:MaxRetakes)"
    'RETRY'
}

function Clear-OrphanClaims([string]$RunsRoot) {
    <# Claim, чий процес наряду зник до STARTED (вимкнення між узяттям і запуском): старший за 10 хв, стану STARTED нема,
    замок слота (з worker.json теки прогону `<id>`) вільний — звільнити. Живий наряд тримає замок слота, свіжий claim
    ще не дійшов до запуску. #>
    foreach ($c in @(Get-ChildItem -LiteralPath $script:StateDir -Filter '*.claim' -File -ErrorAction SilentlyContinue)) {
        if (((Get-Date) - $c.LastWriteTime).TotalMinutes -lt 10) { continue }
        $sp = $c.FullName -replace '\.claim$', '.txt'
        $id = ''; try { $id = (Read-FileText $c.FullName).Trim() } catch { continue }
        if ($id -notmatch '^[0-9]{8}-[0-9]{6}-[0-9a-f]{12}$') { continue }
        $wf = Join-Path (Join-Path $RunsRoot $id) 'worker.json'
        if (Test-Path -LiteralPath $wf) {
            $slot = ''; try { $slot = [string](Get-JsonProp ((Read-FileText $wf) | ConvertFrom-Json) 'slot') } catch { continue }
            if (-not (Test-SlotName $slot) -or -not (Test-LockFree (Join-Path $script:SlotDir "$slot.lock"))) { continue }
        }
        Write-Log "узяття $id без запуску — звільнено"
        Clear-UnstartedClaim $sp
    }
}

function Get-LiveStateNames {
    <# Імена файлів стану позначок, що є серед отриманих посилань: хеш ключа «посилання sha» (Get-MarkerKey) — позначка з
    іншою головою чи знята має інший ключ, і її старий стан сюди не потрапляє. Збій читання посилань — виняток. #>
    $live = @{}
    foreach ($m in @(Get-Markers)) { $live[[IO.Path]::GetFileName((Get-StatePath (Get-MarkerKey $m)))] = $true }
    $live
}

function Get-WaitingMarkers {
    <# Позначки в чеканні квоти (для стану): назва, до коли (UTC), група. Лише ті, що ще є на origin: стан WAIT знятої
    позначки (PR злито чи закрито, ланцюг чи диспетчер зняв гілку) сам не змінюється — без звірки він висів би в показі
    вічно й витісняв живі з перших дванадцяти heartbeat. Посилання не прочитано — порожньо й рядок у журналі. #>
    $live = $null
    try { $live = Get-LiveStateNames } catch { Write-Log "чекання квоти: позначки не прочитано — $($_.Exception.Message)"; return @() }
    @(foreach ($f in @(Get-ChildItem -LiteralPath $script:StateDir -Filter '*.txt' -File -ErrorAction SilentlyContinue)) {
        if (-not $live.ContainsKey($f.Name)) { continue }
        $t = (Read-FileText $f.FullName)
        if (-not $t.StartsWith('WAIT {')) { continue }
        try { $j = $t.Substring(5) | ConvertFrom-Json } catch { continue }
        [pscustomobject]@{ Marker = [string]$j.marker; Until = [string]$j.until_utc; Group = [string](Get-JsonProp $j 'group') }
    })
}

function Remove-OrphanWaits {
    <# Стан WAIT, чия позначка зникла з origin, а час чекання минув, — видалити: рядок без позначки нічого не тримає, а
    файлів без цього лишалися б сотні. Від NEW для тієї ж голови це відрізняє лише лічильник retakes і голова
    продовження: позначка, перепушена з тим самим комітом, береться відразу, а не по `until`, а квоту все одно
    перевіряє вибір рушія. Стан, що ще чекає, і узятий (`.claim`) лишаються: перший сам стане видалюваним, другий —
    справа наряду. Порожній набір посилань (fetch нічого не дав) — нічого не видаляти. Повертає число видалених. #>
    $live = $null
    try { $live = Get-LiveStateNames } catch { Write-Log "стан WAIT без позначки: посилання не прочитано — $($_.Exception.Message)"; return 0 }
    if ($live.Count -eq 0) { return 0 }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $n = 0
    foreach ($f in @(Get-ChildItem -LiteralPath $script:StateDir -Filter '*.txt' -File -ErrorAction SilentlyContinue)) {
        if ($live.ContainsKey($f.Name) -or (Test-Path -LiteralPath (Get-ClaimPath $f.FullName))) { continue }
        $t = (Read-FileText $f.FullName)
        if (-not $t.StartsWith('WAIT {')) { continue }
        $until = 0L
        try { $until = [long](($t.Substring(5) | ConvertFrom-Json).until) } catch { continue }
        if ($until -gt $now) { continue }
        Remove-Item -LiteralPath $f.FullName -Force -ErrorAction SilentlyContinue
        $n++
    }
    if ($n -gt 0) { Write-Log "стан WAIT без позначки на origin: видалено $n" }
    $n
}

# --- здоров'я машини (лише показ, узяття не гейтить) ----------------------------------------------------------------

function Measure-DirBytes([string]$Path, [string]$Under = '', [switch]$Breakdown) {
    <# Розмір названої теки без переходу за точками з'єднання (профіль має петлі); недоступні теки — лічбою Skipped.
    -Breakdown у тому самому обході додає суми за дітьми першого рівня (Top) і за дітьми теки $Under, що лежить усередині
    $Path (Under): усі пари Name/Bytes з вагою понад нуль за спаданням; файли просто в корені — під іменем «(файли)». #>
    if (-not $Path -or -not (Test-Path -LiteralPath $Path -PathType Container)) { return $null }
    $bytes = 0L; $skipped = 0
    $kids = @{}; $sub = @{}
    $underFull = $(if ($Under) { [IO.Path]::GetFullPath($Under).TrimEnd('\', '/') } else { '' })
    $stack = New-Object System.Collections.Stack
    $stack.Push(@((New-Object System.IO.DirectoryInfo $Path), '', ''))
    while ($stack.Count -gt 0) {
        $it = $stack.Pop(); $d = $it[0]
        try {
            foreach ($e in $d.EnumerateFileSystemInfos()) {
                if ($e.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { continue }
                $tk = $it[1]; $uk = $it[2]
                if ($Breakdown -and $e -is [System.IO.DirectoryInfo]) {
                    if ($tk -eq '') { $tk = $e.Name }
                    if ($underFull -and $d.FullName.TrimEnd('\', '/') -ieq $underFull) { $uk = $e.Name }
                }
                if ($e -is [System.IO.DirectoryInfo]) { $stack.Push(@($e, $tk, $uk)); continue }
                $bytes += $e.Length
                if ($Breakdown) {
                    $k = $(if ($tk -eq '') { '(файли)' } else { $tk })
                    $kids[$k] = [long]$kids[$k] + $e.Length
                    if ($uk) { $sub[$uk] = [long]$sub[$uk] + $e.Length }
                }
            }
        } catch { $skipped++ }
    }
    $largest = { param($h) @($h.GetEnumerator() | Where-Object { $_.Value -gt 0 } | Sort-Object Value -Descending | ForEach-Object { [pscustomobject]@{ Name = [string]$_.Key; Bytes = [long]$_.Value } }) }
    [pscustomobject]@{ Bytes = $bytes; Skipped = $skipped; Top = @(& $largest $kids); Under = @(& $largest $sub) }
}

function ConvertTo-SizeList($Rows) {
    <# Пари Name/Bytes — рядок «назва=байти;…» для heartbeat; назви без службових знаків: рядок читає розбір недовіреного файла. #>
    @(foreach ($r in @($Rows)) {
        $n = [regex]::Replace([string]$r.Name, '[^\p{L}\p{N}._ -]', '_')
        "$n=$([long]$r.Bytes)"
    }) -join ';'
}

function ConvertFrom-SizeList([string]$Text) {
    <# Обернене до ConvertTo-SizeList: пари Name/Bytes лише за форматом, решта відкидається. #>
    @(($Text -split ';') | Where-Object { $_ -cmatch '^[\p{L}\p{N}._ -]+=[0-9]{1,15}$' } | ForEach-Object {
        $i = $_.LastIndexOf('='); [pscustomobject]@{ Name = $_.Substring(0, $i); Bytes = [long]$_.Substring($i + 1) } })
}

function Get-MeasureCache([string]$Dir, [string]$Name, [string[]]$MeasureArgs, [double]$MaxAge, [string]$Need = '') {
    <# Кеш обходу тек `$Dir\$Name.json`: повертає його (чи $null). Нема кешу чи від кінця попереднього обходу минуло $MaxAge с,
    а замок `$Name.lock` вільний — окремий процес цього скрипта ($MeasureArgs) міряє й пише кеш (Save-MeasureCache); його
    не чекають: обхід тек іде хвилини, а прохід стану чи heartbeat не можуть стояти. Процес — $script:MeasureProc. #>
    $path = Join-Path $Dir "$Name.json"
    $c = $null
    if (Test-Path -LiteralPath $path) { try { $c = (Read-FileText $path) | ConvertFrom-Json } catch { $null = $_ } }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    # Кеш без потрібного поля $Need (запис до його появи) — застарілий: міряється наново.
    if ($null -eq $c -or ($Need -and $null -eq $c.PSObject.Properties[$Need]) -or $now - [long]$c.time -ge $MaxAge) {
        if (Test-LockFree (Join-Path $Dir "$Name.lock")) {
            $script:MeasureProc = [System.Diagnostics.Process]::Start((New-StartInfo (Get-Process -Id $PID).Path (@('-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', $script:SelfPath) + $MeasureArgs) '' -NoRedirect))
        }
    }
    $c
}

function Save-MeasureCache([string]$Dir, [string]$Name, [scriptblock]$Measure) {
    <# Тіло процесу-виміру: під замком `$Name.lock` (один обхід водночас) $Measure повертає впорядковану таблицю, до неї
    дописуються `time` (кінець обходу, від нього рахує Get-MeasureCache) і `read` (UTC) — кеш `$Name.json`. #>
    $lock = Open-Lock (Join-Path $Dir "$Name.lock")
    if ($null -eq $lock) { return 0 }
    try {
        $c = & $Measure
        $c['time'] = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds(); $c['read'] = Get-UtcStamp (Get-Date)
        Write-FileAtomic (Join-Path $Dir "$Name.json") ($c | ConvertTo-Json -Compress -Depth 4)
    } finally { $lock.Dispose() }
    0
}

function Get-Unsourced($Limits) {
    <# Поля меж без джерела з об'єкта Get-Limits; межі з іншого джерела (стенд, старий стан) — без поля, порожньо. #>
    $u = $(if ($Limits -is [System.Collections.IDictionary]) { $(if ($Limits.Contains('unsourced')) { $Limits['unsourced'] }) } else { Get-JsonProp $Limits 'unsourced' })
    @($u | Where-Object { $_ })
}

function Get-MarkerKind([string]$Slug) {
    <# Вид позначки за назвою наряду — для лічби в стані. #>
    if ($Slug -cmatch '^автоперевірка-') { return 'автоперевірка' }
    if ($Slug -cmatch '^автоживий-') { return 'автоживий' }
    if ($Slug -cmatch '^перевірка-') { return 'перевірка' }
    if ($Slug -cmatch '^pachka-') { return 'пачка' }
    if ($Slug -ceq 'ВИМКНИ-НОУТБУК') { return 'вимкнення' }
    'наряд'
}

# --- версія обгортки ------------------------------------------------------------------------------------------------

function Get-VersionSwitch {
    <# Самооновлення перемкнуло `active.txt` на іншу версію, а цей довгий процес іде зі старої теки: повертає
    «<стара8> → <нова8>», інакше ''. Запуск не з `versions\<SHA40>` (клон, стенд без підміни) чи непрочитаний,
    кривий pointer або нова тека, якої нема, — ''. Головний цикл тоді чисто виходить між проходами: свої наряди
    доробляють окремими процесами під замками слотів, нову версію запускає планувальник. #>
    $dir = [string]$script:VersionDir
    if (-not $dir) { return '' }
    $leaf = Split-Path -Leaf $dir; $versions = Split-Path -Parent $dir
    if ($leaf -cnotmatch '^[0-9a-f]{40}$' -or -not $versions -or (Split-Path -Leaf $versions) -cne 'versions') { return '' }
    $active = ''
    try { $active = [System.IO.File]::ReadAllText((Join-Path (Split-Path -Parent $versions) 'active.txt')).Trim() } catch { return '' }
    if ($active -cnotmatch '^[0-9a-f]{40}$' -or $active -ceq $leaf) { return '' }
    if (-not (Test-Path -LiteralPath (Join-Path $versions $active) -PathType Container)) { return '' }
    "$($leaf.Substring(0, 8)) → $($active.Substring(0, 8))"
}

function Write-VersionSwitch([string]$Switch) {
    <# Журнал і `state/version.txt` (його показує стан ноутбука): «<час UTC> <стара> → <нова>». #>
    Write-Log "версія: $Switch — головний процес виходить, нову запустить планувальник"
    if ($script:StateDir) {
        try { Write-FileAtomic (Join-Path $script:StateDir 'version.txt') ("$((Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')) $Switch") } catch { $null = $_ }
    }
}

# --- слоти, GPU, процес наряду -------------------------------------------------------------------------------------

function Test-SlotCount([string]$Value) {
    <# Ціла кількість слотів у спільному діапазоні; недовірені значення відкидаємо, не обрізаємо. #>
    $n = 0
    [regex]::IsMatch($Value, '\A(?:0|[1-9][0-9]*)\z') -and [int]::TryParse($Value, [ref]$n) -and
        $n -ge $script:Ceil.slots[0] -and $n -le $script:Ceil.slots[1]
}

function Test-SlotName([string]$Name, [string[]]$Lanes = @($script:LaneDefaults.Keys)) {
    <# Назва слота дозволеної смуги з додатним номером у спільному діапазоні.

    Номер не обмежуємо поточним N: після зменшення смуги вже запущені наряди мають завершитися. #>
    $m = [regex]::Match($Name, '\A([a-z]+)-([1-9][0-9]*)\z')
    $m.Success -and $Lanes -ccontains $m.Groups[1].Value -and (Test-SlotCount $m.Groups[2].Value)
}

function Open-Lock([string]$Path) {
    <# Винятковий замок-файл (FileShare None) або $null — зайнято. Звільняє ОС, коли процес-власник завершився. #>
    try { [System.IO.File]::Open($Path, 'OpenOrCreate', 'ReadWrite', 'None') } catch { $null }
}

function Add-PowerType {
    if ('GeminiWrapper.Power' -as [type]) { return }
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
namespace GeminiWrapper {
    public static class Power {
        [StructLayout(LayoutKind.Sequential)]
        struct Status { public byte AcLine, BatteryFlag, BatteryPercent, SaverStatus; public int LifeTime, FullLifeTime; }
        [DllImport("kernel32.dll")] static extern bool QueryUnbiasedInterruptTime(out ulong time);
        [DllImport("kernel32.dll")] static extern bool GetSystemPowerStatus(out Status status);
        [DllImport("kernel32.dll")] static extern uint SetThreadExecutionState(uint flags);
        [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint access, bool inherit, int id);
        [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);
        [DllImport("ntdll.dll")] static extern int NtSuspendProcess(IntPtr process);
        [DllImport("ntdll.dll")] static extern int NtResumeProcess(IntPtr process);

        public static long Ticks() { ulong t; QueryUnbiasedInterruptTime(out t); return (long)t; }

        // AcLine: 0 — від батареї, 1 — від мережі, 255 — невідомо (тоді не пауза).
        public static bool OnBattery() { Status s; return GetSystemPowerStatus(out s) && s.AcLine == 0; }

        // Джерело живлення для стану: 0 — батарея, 1 — мережа, 255 — невідомо, -1 — Windows не відповіла.
        public static int AcLine() { Status s; return GetSystemPowerStatus(out s) ? s.AcLine : -1; }

        // ES_CONTINUOUS | ES_SYSTEM_REQUIRED, а з display — ще й ES_DISPLAY_REQUIRED, поки цей потік не зніме вимогу
        // (ES_CONTINUOUS без інших прапорів). Запит системи на мережі скидає таймер сну й лишає дисплей схемі Windows;
        // дисплей просять на батареї (Modern Standby починається, коли гасне дисплей, а запит «система потрібна» там Windows
        // знімає за 5 хв після спливу тайм-ауту сну) і на мережі, поки карту тримає GPU-наряд (у Modern Standby драйвер
        // обмежує карту до 55 Вт; НАЛАШТУВАННЯ.md, «Тримач світла»).
        public static bool KeepAwake(bool on, bool display) {
            uint flags = on ? (display ? 0x80000003u : 0x80000001u) : 0x80000000u;
            return SetThreadExecutionState(flags) != 0;
        }

        public static bool Pause(int id, bool on) {
            IntPtr p = OpenProcess(0x0800, false, id);  // SUSPEND_RESUME
            if (p == IntPtr.Zero) return false;
            try { return (on ? NtSuspendProcess(p) : NtResumeProcess(p)) == 0; }
            finally { CloseHandle(p); }
        }
    }
}
'@
}

function Get-UnbiasedTime {
    <# Монотонний час неспання системи: Windows — QueryUnbiasedInterruptTime (без сну й гібернації); інші ОС —
    Stopwatch (CLOCK_MONOTONIC, без призупинення). Stopwatch на Windows сон рахує. #>
    if (-not $script:OnWindows) {
        return [timespan]::FromTicks([long]([System.Diagnostics.Stopwatch]::GetTimestamp() * (1e7 / [System.Diagnostics.Stopwatch]::Frequency)))
    }
    Add-PowerType
    [timespan]::FromTicks([GeminiWrapper.Power]::Ticks())
}

function Get-AwakeTime {
    <# Робочий час процесу ([timespan]): неспання без пауз живлення (Wait-PowerPause). Межі часу й завислості лічать
    лише його — сон ноутбука й пауза без світла не робота й не завислість наряду. 08.11: 7 год сну дали автоперевірці
    #3342 «TIMEOUT, 434 хв». #>
    (Get-UnbiasedTime) - $script:PausedTotal
}

function Test-OnBattery {
    <# Світла нема — ноутбук живиться від батареї (GetSystemPowerStatus, дешевий виклик); без Windows — ні. #>
    if (-not $script:OnWindows) { return $false }
    try { Add-PowerType; [GeminiWrapper.Power]::OnBattery() } catch { $false }
}

function Get-PowerSource {
    <# Джерело живлення для стану й heartbeat: `мережа`, `батарея` чи `?` (не Windows, Windows не відповіла, невідомо). Той самий
    GetSystemPowerStatus, що в Test-OnBattery, але без «невідомо = мережа»: у стані «?» чесніше за хибне «мережа». #>
    if (-not $script:OnWindows) { return '?' }
    try { Add-PowerType; switch ([GeminiWrapper.Power]::AcLine()) { 0 { 'батарея' } 1 { 'мережа' } default { '?' } } } catch { '?' }
}

function Set-KeepAwake([bool]$On, [bool]$Display = $false) {
    <# Тримати ноутбук неспаним (чи відпустити) для потоку, що кличе: лише Windows; $false — вимогу не прийнято.
    $Display — ще й тримати дисплей увімкненим; без нього дисплей гасне за схемою Windows. Кличе лише тримач світла
    (claude_run.ps1 -Light). #>
    if (-not $script:OnWindows) { return $false }
    try { Add-PowerType; [GeminiWrapper.Power]::KeepAwake($On, $Display) } catch { $false }
}

function Get-PauseTargets {
    <# Що ставить на паузу цей процес: усе в задачах Windows його нарядів (Start-Tree, разом із відірваними нащадками),
    а планувальник claude-run ($script:PauseMachine) — ще й LM Studio (усі її процеси за Test-GpuModelProcess) та
    ComfyUI: спільні сервери моделей того самого користувача. Gemini працює під іншим користувачем — свої процеси ставить на паузу його обгортка. #>
    $ids = New-Object System.Collections.Generic.List[int]
    foreach ($job in @($script:TreeJobs.Values)) {
        try { foreach ($i in [GeminiWrapper.TreeJob]::Members($job)) { $ids.Add($i) } } catch { $null = $_ }
    }
    if ($script:PauseMachine) {
        # LM Studio — за визначенням Test-GpuModelProcess: інтерфейс, lms, окремий сервер llmster і будь-який процес із її
        # теки (.lmstudio); призупинений лише інтерфейс лишив би сервер рахувати на батареї.
        foreach ($p in @(Get-Process -ErrorAction SilentlyContinue)) {
            $path = ''
            try { $path = [string]$p.Path } catch { $path = '' }
            if ((Test-GpuModelProcess $p.ProcessName $path) -or $p.ProcessName -ceq 'ComfyUI') { $ids.Add($p.Id) }
        }
        $comfy = "Name='python.exe' AND CommandLine LIKE '%ComfyUI%'"
        foreach ($p in @(Get-CimInstance Win32_Process -Filter $comfy -ErrorAction SilentlyContinue)) { $ids.Add([int]$p.ProcessId) }
    }
    @($ids | Where-Object { $_ -ne $PID } | Sort-Object -Unique)
}

function Set-ProcessPause([int]$Id, [bool]$On) {
    <# Призупинити чи відновити процес (NtSuspendProcess/NtResumeProcess); $false — процесу нема чи прав нема. #>
    [GeminiWrapper.Power]::Pause($Id, $On)
}

function Clear-GpuForPause {
    <# Планувальник claude-run без світла звільняє відеокарту до заморожування: заморожений сервер не відповідає, а модель
    у пам'яті карти не дає їй заснути (власник 13.11). LM Studio вивантажує екземпляри REST-ом під воротами GPU, крім тих,
    що могла завантажити жива оренда наряду (як Complete-GpuModels): вивантажена посеред виклику модель зірвала б виклик
    живого прогону. ComfyUI на 8000 і 8188 — POST /free; моделі він сам підтягує наступним запитом. Заново нічого не
    вантажить. Збій чи вимкнений сервер — рядок журналу, пауза йде далі. #>
    if (-not $script:PauseMachine) { return }
    $gate = Open-Lock (Get-GpuLockPath)
    if ($null -eq $gate) { Write-Log 'пауза: LM Studio не звільнено — ворота GPU зайняті' }
    else {
        try {
            $s = Read-GpuSession
            $live = @(if ($null -ne $s) { Get-LiveGpuLeases $s })
            $done = 0; $kept = 0
            foreach ($i in @(Get-LmsInstances)) {
                if (@($live | Where-Object { $_.join -cnotcontains $i.id }).Count) { $kept++; continue }
                $body = @{ instance_id = $i.id } | ConvertTo-Json -Compress
                $v = Invoke-RestMethod 'http://127.0.0.1:1234/api/v1/models/unload' -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 120 -ErrorAction Stop
                if (Get-JsonProp $v 'error') { throw "відмова вивантаження $($i.id)" }
                $done++
            }
            Write-Log "пауза: LM Studio вивантажено екземплярів $done, лишено живим GPU-нарядам $kept"
        } catch { Write-Log "пауза: LM Studio не звільнено: $($_.Exception.Message)" }
        finally { $gate.Dispose() }
    }
    foreach ($port in 8000, 8188) {
        try {
            $null = Invoke-RestMethod "http://127.0.0.1:$port/free" -Method Post -ContentType 'application/json' -Body '{"unload_models":true,"free_memory":true}' -TimeoutSec 15 -ErrorAction Stop
            Write-Log "пауза: ComfyUI :$port звільнено"
        } catch { Write-Log "пауза: ComfyUI :$port не звільнено: $($_.Exception.Message)" }
    }
}

function Wait-PowerPause {
    <# Світла нема — робота стоїть (власник 09.11): процеси Get-PauseTargets призупинено, а цикл, що кличе паузу, далі
    не йде (нові позначки не стартують), доки не повернеться мережа; тоді процеси продовжують з того самого місця.
    Без роботи ноутбук на батареї спить у Modern Standby й сам бачить, що світло повернулось: будильник із гібернації
    08.11 кожним пробудженням відновлював роботу на відеокарті й коштував 2–3 % батареї. Перед заморожуванням
    планувальник звільняє відеокарту (Clear-GpuForPause). Час паузи не йде в межі.
    Диспетчерові про світло пише й ноутбук до доставки тримає не пауза, а один тримач світла (claude_run.ps1 -Light):
    пауза рушія починається, лише коли рушій помітив батарею, а 17.11 Windows заснула за 3 с.
    Кожен цикл очікування процесу наряду (рушій, команда) кличе цю функцію, тож тут же процес наряду відпускає карту за
    позначкою кінця фаз з моделлю (Exit-GpuModelPhase). #>
    Exit-GpuModelPhase
    # Серцебиття всередині паузи може дійти до Invoke-Native — друга пауза всередині першої нічого не робить.
    if ($script:Pausing -or -not (Test-OnBattery)) { return }
    $script:Pausing = $true
    try {
        Clear-GpuForPause
        $from = Get-UnbiasedTime
        $paused =@(foreach ($i in Get-PauseTargets) { if (Set-ProcessPause $i $true) { $i } })
        Write-Log "пауза: світла нема (живлення від батареї), призупинено процесів $($paused.Count)"
        try {
            # Світло перевіряється раз на інтервал опитування черги: у паузі нема роботи, яку треба будити частіше.
            $poll = [timespan]::FromMinutes((Get-Limit $script:Limits 'PollMinutes' 'poll_minutes'))
            while (Test-OnBattery) { Start-Sleep -Milliseconds $poll.TotalMilliseconds; Invoke-HealthBeat }
        } finally {
            foreach ($i in $paused) { [void](Set-ProcessPause $i $false) }
            $span = (Get-UnbiasedTime) - $from
            $script:PausedTotal += $span
            Write-Log ("пауза знята: світло є через {0:N1} хв, відновлено процесів {1}" -f $span.TotalMinutes, $paused.Count)
        }
    } finally {
        $script:Pausing = $false
    }
}

function Test-LockFree([string]$Path) {
    <# Замок вільний зараз (відкрито й одразу закрито). #>
    $l = Open-Lock $Path
    if ($null -eq $l) { return $false }
    $l.Dispose()
    $true
}

function Get-GpuLockPath { Join-Path $LaneDir 'gpu.lock' }

function Get-LmsInstances {
    <# Читає екземпляри локального LM Studio; неповна відповідь не є порожнім сервером. #>
    $v = Invoke-RestMethod 'http://127.0.0.1:1234/api/v1/models' -TimeoutSec 15 -ErrorAction Stop
    if ((Get-JsonProp $v 'error') -or $v.models -isnot [array]) { throw 'LM Studio: немає переліку models' }
    foreach ($m in $v.models) {
        if (-not $m.key -or $m.loaded_instances -isnot [array]) { throw 'LM Studio: неповна модель' }
        foreach ($i in $m.loaded_instances) {
            if (-not ($i.id -is [string]) -or -not $i.id) { throw 'LM Studio: немає ID екземпляра' }
            [pscustomobject]@{ id = $i.id; model = $m.key }
        }
    }
}

function Get-GpuLeaseLockPath([string]$Run) {
    <# Замок життя GPU-оренди прогону: його тримає процес наряду від допуску до кінця. #>
    Join-Path $LaneDir ('gpu-lease-' + (Get-Sha256Hex $Run) + '.lock')
}

function Test-LeaseLive([string]$Path) {
    <# Чи тримає замок оренди живий процес; нема файла — оренда мертва.
    Будь-яка відмова відкрити — жива: мертву прибере наступний прохід, а в живої не можна забрати моделей. #>
    if (-not [IO.File]::Exists($Path)) { return $false }
    try { ([IO.File]::Open($Path, 'Open', 'ReadWrite', 'None')).Dispose(); $false } catch { $true }
}

function Read-GpuSession {
    <# Спільний запис GPU-сесії (`lanes/gpu-models.json`) або $null; неповний — виняток: межі власності не вгадуємо.

    Сесія триває від допуску першої GPU-оренди до кінця останньої з тих, що перекривались. Before — екземпляри LM Studio
    до неї (власника: не вивантажуються); join оренди — екземпляри в мить її допуску: те, що вже було, вона не вантажила.
    Запис v1 (одна оренда старої версії обгортки) — сесія з уже закінченою орендою: прибирання те саме, що було. #>
    $path = Join-Path $LaneDir 'gpu-models.json'
    if (-not [IO.File]::Exists($path)) { return $null }
    $s = (Read-FileText $path) | ConvertFrom-Json -ErrorAction Stop
    $field = { param($Name) $p = $s.PSObject.Properties[$Name]; if ($null -ne $p) { , $p.Value } }
    $before = & $field 'before'
    if ($before -isnot [array]) { throw 'GPU: неповний знімок моделей' }
    foreach ($i in $before) { if (-not (Get-JsonProp $i 'id') -or -not (Get-JsonProp $i 'model')) { throw 'GPU: неповний початковий екземпляр' } }
    $leases = New-Object System.Collections.ArrayList
    $v = Get-JsonProp $s 'v'; $all = & $field 'leases'
    if ($v -eq 1 -and (Get-JsonProp $s 'marker') -and (Get-JsonProp $s 'run')) {
        [void]$leases.Add([pscustomobject]@{ run = [string]$s.run; marker = [string]$s.marker; join = @($before | ForEach-Object { [string]$_.id }); done = $true })
    } elseif ($v -eq 2 -and $all -is [array]) {
        foreach ($l in $all) {
            $join = $null; $p = $l.PSObject.Properties['join']; if ($null -ne $p) { $join = $p.Value }
            if (-not (Get-JsonProp $l 'run') -or -not (Get-JsonProp $l 'marker') -or $join -isnot [array]) { throw 'GPU: неповна оренда' }
            [void]$leases.Add([pscustomobject]@{ run = [string]$l.run; marker = [string]$l.marker; join = @($join | ForEach-Object { [string]$_ }); done = ((Get-JsonProp $l 'done') -eq $true) })
        }
    } else { throw 'GPU: неповний знімок моделей' }
    [pscustomobject]@{ Before = @($before); Leases = $leases; Dirty = ((Get-JsonProp $s 'dirty') -eq $true) }
}

function Save-GpuSession($Session) {
    <# Пише сесію під воротами GPU; dirty — є закінчена оренда, чиї моделі ще не перевірено. #>
    $leases = @(foreach ($l in $Session.Leases) { [ordered]@{ run = $l.run; marker = $l.marker; join = @($l.join); done = [bool]$l.done } })
    $o = [ordered]@{ v = 2; before = @($Session.Before); leases = $leases; dirty = [bool]$Session.Dirty }
    Write-FileAtomic (Join-Path $LaneDir 'gpu-models.json') (ConvertTo-Json -InputObject $o -Depth 6 -Compress)
}

function Get-LiveGpuLeases($Session) {
    <# Незакінчені оренди сесії, чий процес наряду ще тримає замок оренди. #>
    @($Session.Leases | Where-Object { -not $_.done -and (Test-LeaseLive (Get-GpuLeaseLockPath $_.run)) })
}

function Get-LiveGpuMarkers {
    <# Позначки GPU-нарядів, чия оренда жива, — лише читання (запис сесії й замки оренд так само читають смуги, Get-GpuSessionReason).
    Нема запису сесії — порожньо; запис нечитаний — виняток: межі власності не вгадуємо. Кличе тримач світла
    (claude_run.ps1 -Light), щоб екран не гас, поки карту тримає наряд. #>
    $s = Read-GpuSession
    if ($null -eq $s) { return @() }
    @(Get-LiveGpuLeases $s | ForEach-Object { [string]$_.marker })
}

function Complete-GpuModels([string]$Run = '') {
    <# Під воротами GPU закінчує оренду $Run (і мертві) й вивантажує екземпляри, яких жодна жива оренда завантажити не
    могла: їх нема в before, і кожна інша жива оренда прийшла, коли вони вже були. Решту лишає останній живій оренді:
    з двох одночасних нарядів жоден не вивантажує моделі сусіда, а моделі власника (before) — ніхто. Останній видаляє
    запис. Збій лишає запис для повтору. #>
    $s = Read-GpuSession
    if ($null -eq $s) { return }
    $ended = $false
    foreach ($l in $s.Leases) {
        if ($l.done) { continue }
        $lockPath = Get-GpuLeaseLockPath $l.run
        if ($Run -and $l.run -ceq $Run) { $l.done = $true; $ended = $true }
        elseif (-not (Test-LeaseLive $lockPath)) {
            $l.done = $true; $ended = $true
            Remove-Item -LiteralPath $lockPath -Force -ErrorAction SilentlyContinue
        }
    }
    $live = @($s.Leases | Where-Object { -not $_.done })
    if ($live.Count -and -not $ended -and -not $s.Dirty) { return }
    # Закінчення оренди записано до REST: збій LM Studio не повертає мертву оренду в живі.
    if ($ended) { $s.Dirty = $true; Save-GpuSession $s }
    $keep = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
    foreach ($i in $s.Before) { [void]$keep.Add([string]$i.id) }
    foreach ($i in @(Get-LmsInstances)) {
        if ($keep.Contains($i.id) -or @($live | Where-Object { $_.join -cnotcontains $i.id }).Count) { continue }
        $by = @($s.Leases | Where-Object { $_.join -cnotcontains $i.id })
        Write-Log "GPU вивантаження: модель=$($i.model); екземпляр=$($i.id); наряд=$(@($by | ForEach-Object { $_.marker }) -join ','); прогін=$(@($by | ForEach-Object { $_.run }) -join ',')" -Required
        $body = @{ instance_id = $i.id } | ConvertTo-Json -Compress
        $v = Invoke-RestMethod 'http://127.0.0.1:1234/api/v1/models/unload' -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 120 -ErrorAction Stop
        if (Get-JsonProp $v 'error') { throw 'LM Studio: відмова вивантаження' }
    }
    if ($live.Count) { $s.Dirty = $false; Save-GpuSession $s; return }
    if (@(Get-LmsInstances | Where-Object { -not $keep.Contains($_.id) }).Count) { throw 'GPU: нові екземпляри ще завантажені' }
    Remove-Item -LiteralPath (Join-Path $LaneDir 'gpu-models.json') -Force -ErrorAction Stop
}

function Start-GpuModels($Job) {
    <# Під воротами GPU, до агента: приєднує прогін до сесії з переліком екземплярів цієї миті. Замок оренди процес наряду
    тримає до кінця: його смерть видно обом планувальникам, і прибирання не чекає на finally. #>
    $lockPath = Get-GpuLeaseLockPath ([string]$Job.id)
    $lease = Open-Lock $lockPath
    if ($null -eq $lease) { throw 'GPU: замок оренди зайнятий' }
    try {
        $now = @(Get-LmsInstances)
        $s = Read-GpuSession
        if ($null -eq $s) { $s = [pscustomobject]@{ Before = $now; Leases = (New-Object System.Collections.ArrayList); Dirty = $false } }
        [void]$s.Leases.Add([pscustomobject]@{ run = [string]$Job.id; marker = [string]$Job.name; join = @($now | ForEach-Object { [string]$_.id }); done = $false })
        Save-GpuSession $s
    } catch {
        $lease.Dispose()
        Remove-Item -LiteralPath $lockPath -Force -ErrorAction SilentlyContinue
        throw
    }
    $script:GpuLease = $lease
}

function Enter-GpuLease($Job) {
    <# Допуск GPU-наряду в процесі наряду; '' — допущено, інакше причина, і позначка лишається в черзі.

    Ворота `gpu.lock` тримаються лише на час рішення; весь прогін карту тримає замок оренди (Start-GpuModels). Під
    воротами — прибирання мертвих оренд, жодної живої оренди (Get-GpuSessionReason), вільна пам'ять
    (Test-ExternalGpuFree), приєднання до сесії. #>
    $gate = Open-Lock (Get-GpuLockPath)
    if ($null -eq $gate) { return 'замок GPU' }
    try {
        try { Complete-GpuModels } catch { return "знімок моделей недоступний: $($_.Exception.Message)" }
        $why = Get-GpuSessionReason
        if (-not $why -and -not (Test-ExternalGpuFree -LogAcquisition)) { $why = Get-GpuBusyReason -LockHeld }
        if ($why) { return $why }
        try { Start-GpuModels $Job } catch { return "знімок моделей недоступний: $($_.Exception.Message)" }
        Set-ModelPhaseMark $Job
        ''
    } finally { $gate.Dispose() }
}

# Замок GPU — лише на фази прогону, що звертаються до моделі: прилад бази й підсумок автоживого моделі не кличуть, і з
# замком на весь прогін карта під ними простоювала б, а сторож простою (gpu_stall_minutes) закривав би наряд STALL посеред
# бази. Агент, що скінчив фази з моделлю, пише позначку (`аудит/проби/кінець_моделі.py`), і процес наряду відпускає
# оренду, як на кінці прогону; файл слота далі каже gpu=false, тож сторож прогону без замка не лічить, а наступний
# GPU-наряд проходить ворота. Сцен після позначки `записати_сцену.py` не пише. Наряд без позначки (старий шаблон, ручний)
# тримає карту до кінця, як раніше.

function Set-ModelPhaseMark($Job) {
    <# Дає агентові допущеного GPU-наряду адресу позначки кінця фаз з моделлю: файл у теці запуску, змінна KINETS_MODELI
    процесу наряду (її успадковують рушій і його команди). Завдання без теки запуску (стенд допуску) адреси не має. #>
    $dir = [string](Get-JsonProp $Job 'dir')
    if (-not $dir) { return }
    $mark = Join-Path $dir 'kinets-modeli'
    Remove-Item -LiteralPath $mark -Force -ErrorAction SilentlyContinue
    $env:KINETS_MODELI = $mark
    $script:ModelPhaseJob = $Job
}

function Exit-GpuModelPhase {
    <# Агент позначив кінець фаз з моделлю, а оренда ще тримається — оренду відпущено до кінця прогону (Exit-GpuBeforeEnd).
    Прогін іде далі. #>
    $job = $script:ModelPhaseJob
    if ($null -eq $job -or $null -eq $script:GpuLease) { return }
    $mark = [string]$env:KINETS_MODELI
    if (-not $mark -or -not [IO.File]::Exists($mark)) { return }
    $script:ModelPhaseJob = $null
    Exit-GpuBeforeEnd $job "агент позначив кінець фаз з моделлю ($mark)"
}

function Exit-GpuAfterAgent($Job) {
    <# Процес агента закінчився разом із деревом (рушій повертається лише після Stop-Tree): у прогоні не лишилось
    процесу, що кличе модель. Завершальні кроки — факти, бандл, пуш, прибирання копії задачі — моделі не кличуть, а під
    збоєм мережі чи диска тягнуться хвилинами; оренду відпущено до них. Наряд без оренди (не GPU чи вже відпущена за
    позначкою) — нічого. #>
    if ($null -eq $script:GpuLease) { return }
    $script:ModelPhaseJob = $null
    Exit-GpuBeforeEnd $Job 'процес агента з деревом закінчився, далі завершальні кроки без моделі'
}

function Exit-GpuBeforeEnd($Job, [string]$Why) {
    <# Оренда ще тримається, а прогін далі моделі не кличе: файл слота стає gpu=false (сторож простою й стан бачать прогін
    без замка), тоді Exit-GpuLease — оренда закінчується й відпускається, як на кінці прогону, і наступний GPU-наряд
    проходить ворота. Кінець процесу наряду (Exit-GpuLease) відпущеної оренди не чіпає. #>
    $info = Join-Path $script:SlotDir "$($Job.slot).json"
    try {
        $slot = ConvertTo-PlainJson ((Read-FileText $info) | ConvertFrom-Json)
        $slot.gpu = $false
        Write-FileAtomic $info ($slot | ConvertTo-Json -Compress)
    } catch { Write-Log "GPU: файл слота $info не оновлено — $($_.Exception.Message)" }
    Exit-GpuLease $Job
    Write-Log "GPU відпущено до кінця прогону $($Job.name): $Why"
}

function Exit-GpuLease($Job) {
    <# Кінець GPU-наряду на кожному шляху виходу: під воротами закінчує оренду й прибирає те, що вже нічиє, тоді відпускає
    замок оренди. Ворота зайняті чи збій — оренда стає мертвою, і її прибирає наступний прохід (Repair-GpuModels).
    Оренду, вже відпущену до кінця прогону (Exit-GpuBeforeEnd), кінець прогону не чіпає. #>
    if ($null -eq $script:GpuLease) { return }
    $gate = Open-Lock (Get-GpuLockPath)
    try {
        if ($null -eq $gate) { Write-Log 'GPU прибирання відкладено: ворота GPU зайняті' }
        else { try { Complete-GpuModels ([string]$Job.id) } catch { Write-Log "GPU прибирання відкладено: $($_.Exception.Message)" } }
    } finally {
        if ($null -ne $gate) { $gate.Dispose() }
        if ($null -ne $script:GpuLease) {
            $script:GpuLease.Dispose(); $script:GpuLease = $null
            Remove-Item -LiteralPath (Get-GpuLeaseLockPath ([string]$Job.id)) -Force -ErrorAction SilentlyContinue
        }
    }
}

function Repair-GpuModels {
    <# Планувальник прибирає залишки мертвих оренд перед воротами GPU, навіть коли черга порожня. #>
    $gpuLock = Open-Lock (Get-GpuLockPath)
    if ($null -eq $gpuLock) { return $true }
    try { Complete-GpuModels; $true }
    catch { Write-Log "GPU прибирання відкладено: $($_.Exception.Message)"; $false }
    finally { $gpuLock.Dispose() }
}


function Get-BusySlots([string]$Lane, $Workers) {
    <# Зайняті слоти смуги: свій живий процес наряду або чужий замок слота (наряд попереднього проходу ще йде). #>
    @(for ($k = 1; $k -le $script:Ceil.slots[1]; $k++) {
        $id = "$Lane-$k"
        $own = @($Workers | Where-Object { $_.Slot -eq $id -and -not $_.Proc.HasExited }).Count -gt 0
        if ($own -or -not (Test-LockFree (Join-Path $script:SlotDir "$id.lock"))) { $id }
    })
}

function Get-FreeSlot([string]$Lane, [int]$N, $Workers) {
    <# Вільний слот смуги, коли зайнятих менше за N з файла даних; інакше ''. #>
    $busy = @(Get-BusySlots $Lane $Workers)
    if ($busy.Count -ge $N) { return '' }
    for ($k = 1; $k -le $script:Ceil.slots[1]; $k++) { if ($busy -notcontains "$Lane-$k") { return "$Lane-$k" } }
    ''
}

function Read-SlotInfo([string]$Lane) {
    <# Що йде в слотах смуги зараз: файли `<слот>.json` при зайнятому замку слота. #>
    @(for ($k = 1; $k -le $script:Ceil.slots[1]; $k++) {
        $id = "$Lane-$k"; $j = Join-Path $script:SlotDir "$id.json"
        if (-not (Test-Path -LiteralPath $j)) { continue }
        if (Test-LockFree (Join-Path $script:SlotDir "$id.lock")) { continue }
        try { (Read-FileText $j) | ConvertFrom-Json } catch { $null = $_ }
    })
}

function Test-SlugBusy([string]$Slug, [string[]]$Lanes) {
    <# Той самий наряд уже йде в одному зі слотів: дві спроби одного наряду водночас не беремо (одна гілка). #>
    foreach ($ln in $Lanes) { foreach ($s in @(Read-SlotInfo $ln)) { if ([string]$s.slug -ceq $Slug) { return $true } } }
    $false
}

function Stop-CancelledRuns($M, $Workers, [string]$Code = 'CANCELLED') {
    <# Знята позначка (голова «ЗНЯТО…»; вирок сторожа GPU — код STALL), прогін якої вже йде під попереднім SHA у слоті цього
    планувальника: процес наряду зупиняється деревом (той самий обліковий запис, що запустив, — прав адміністратора не
    треба), його STARTED закривається станом `DONE <id> <код>`. Повертає зупинені прогони (Id, Slot, Json — запис STARTED,
    StatePath): кінець із записаним дає їм планувальник смуги (gemini — Close-StoppedRun), інакше кінець несе результат
    самої знятої позначки.

    Свій процес — з $Workers; процес попереднього планувальника — за pid з `<слот>.json`, поки замок слота зайнятий. #>
    $slots = New-Object System.Collections.ArrayList
    foreach ($w in @($Workers | Where-Object { $_.Marker -ceq $M.Name -and -not $_.Proc.HasExited })) { Stop-Tree $w.Proc; [void]$slots.Add([string]$w.Slot) }
    foreach ($ln in $script:Lanes) {
        foreach ($s in @(Read-SlotInfo $ln)) {
            if ([string]$s.marker -cne $M.Name -or $slots -ccontains [string]$s.slot) { continue }
            try { Stop-Tree (Get-Process -Id ([int]$s.pid) -ErrorAction Stop) } catch { Write-Log "зняття $($M.Name): процес $($s.pid) не знайдено — $($_.Exception.Message)" }
            [void]$slots.Add([string]$s.slot)
        }
    }
    if ($slots.Count -eq 0) { return }
    foreach ($f in @(Get-ChildItem -LiteralPath $script:StateDir -Filter '*.txt' -File -ErrorAction SilentlyContinue)) {
        $t = (Read-FileText $f.FullName)
        # gemini: `STARTED {json з id}`; claude: `STARTED <id> {json}`.
        if ($t -cnotmatch '^STARTED (?:([0-9]{8}-[0-9]{6}-[0-9a-f]{12}) )?(\{.*\})\s*$') { continue }
        $id = $Matches[1]
        try { $j = $Matches[2] | ConvertFrom-Json } catch { continue }
        $slot = [string](Get-JsonProp $j 'slot')
        if ($slots -cnotcontains $slot -or -not (Test-LockFree (Join-Path $script:SlotDir "$slot.lock"))) { continue }
        if (-not $id) { $id = [string](Get-JsonProp $j 'id') }
        Write-FileAtomic $f.FullName "DONE $id $Code"
        Remove-Claim $f.FullName
        Write-Log "зняття $($M.Name): прогін $id у слоті $slot зупинено — $Code"
        [pscustomobject]@{ Id = $id; Slot = $slot; Json = $j; StatePath = $f.FullName }
    }
}

function Get-WorkerCommand([string]$File) {
    <# Команда процесу наряду: той самий скрипт тим самим PowerShell з -WorkerFile (стенд підміняє). #>
    @{ Exe = (Get-Process -Id $PID).Path; Args = @('-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', $script:SelfPath, '-WorkerFile', $File) }
}

function Start-Worker([hashtable]$Job, [string]$Dir) {
    <# Наряд — окремим процесом зі своїм слотом, текою запуску й робочою копією; параметри скрипта — ті самі. #>
    $Job.params = $script:Bound
    $file = Join-Path $Dir 'worker.json'
    Write-FileAtomic $file ($Job | ConvertTo-Json -Compress -Depth 6)
    $c = Get-WorkerCommand $file
    $p = [System.Diagnostics.Process]::Start((New-StartInfo $c.Exe $c.Args '' -NoRedirect))
    [pscustomobject]@{ Slot = $Job.slot; Slug = $Job.slug; Gpu = [bool]$Job.gpu; Marker = $Job.name; Proc = $p }
}

function Read-WorkerJob([string]$File) {
    <# Завдання процесу наряду; параметри скрипта з нього стають змінними скрипта (як у планувальника). #>
    $job = (Read-FileText $File) | ConvertFrom-Json
    $p = Get-JsonProp $job 'params'
    $script:Bound = @{}
    if ($null -ne $p) {
        foreach ($x in $p.PSObject.Properties) { Set-Variable -Scope Script -Name $x.Name -Value $x.Value; $script:Bound[$x.Name] = $x.Value }
    }
    $job
}

function Wait-Workers($Workers, [double]$Minutes) {
    <# Чекати, доки скінчиться будь-який свій наряд або мине інтервал опитування. #>
    $alive = @($Workers | Where-Object { -not $_.Proc.HasExited }).Count
    $until = (Get-Date).AddMinutes($Minutes)
    while ((Get-Date) -lt $until) {
        if (@($Workers | Where-Object { -not $_.Proc.HasExited }).Count -lt $alive) { return }
        Wait-PowerPause
        Invoke-HealthBeat
        Start-Sleep -Milliseconds 500
    }
}

function Test-RunStarted([string]$StatePath) {
    <# Наряд дійшов до моделі: стан STARTED із початком прогону (gemini: `start` — SHA, claude: `start` — час процесу).
    До цього він міг лише звіритися й піти в чекання (REVIEW_API, PLAN_WAIT), не торкнувшись GPU. #>
    try {
        if (-not [IO.File]::Exists($StatePath)) { return $false }
        $t = (Read-FileText $StatePath)
        $t.StartsWith('STARTED ') -and $t -cnotmatch '"start":\s*""'
    } catch { $false }
}

function Test-LaterGpuMarker($Ordered, $Current) {
    <# Після позначки в порядку проходу стоїть інша готова GPU-позначка (нова чи з минулим часом чекання). #>
    $seen = $false
    foreach ($x in @($Ordered)) {
        if (-not $seen) { if ($x.Name -ceq $Current.Name) { $seen = $true }; continue }
        if (-not $x.Gpu -or ($null -ne $x.PSObject.Properties['Off'] -and $x.Off)) { continue }
        if (Test-MarkerReady (Get-MarkerState $x)) { return $true }
    }
    $false
}

function Wait-GpuWorkerOutcome($Worker, [string]$StatePath) {
    <# Прохід віддав GPU процесові наряду, а інші GPU-позначки стоять за ним. Чекаємо його перший результат: EXITED —
    процес скінчився (звірка пішла в WAIT, замок зайнятий: GPU вільна, наступна позначка проходу може її брати);
    RUNNING — модель стартувала (GPU тримає наряд); TIMEOUT — досі готується (залишаємо GPU за ним, як і раніше).
    Вимір 07.11: p1 щопроходу йшла в чекання за секунди, а решта GPU-позначок проходу стояла «її щойно взяв наряд». #>
    $until = (Get-Date).AddSeconds($script:GpuStartWaitSeconds)
    while ($true) {
        if ($Worker.Proc.HasExited) { return 'EXITED' }
        if (Test-RunStarted $StatePath) { return 'RUNNING' }
        if ((Get-Date) -ge $until) { return 'TIMEOUT' }
        Invoke-HealthBeat
        Start-Sleep -Milliseconds $script:GpuStartPollMs
    }
}

# Теки `аудит/` від третього рівня з відстежуваними файлами від 8 МіБ — архіви прогонів, проб і перевірок: копія задачі
# їх не викладає (main 29.10: 29 тек, у копії 247 МБ із 1353). Тека, названа в наряді, лишається; іншу сесія додає
# сама — `git sparse-checkout add '/<тека>/'`.
$script:ArchiveDirBytes = 8MB
$script:TaskCopy = $null

function Get-ArchiveDirs([string]$Commit, [string]$TaskText) {
    <# Теки-архіви коміту згори вниз (`Dirs`) і причина, чому список порожній чи неповний (`Why`, '' — нема чого сказати).

    Розмір blob-об'єкта береться лише з локального сховища. У частковому клоні (`remote.origin.promisor`) `ls-tree -l`
    довантажив би з origin кожен відсутній blob, тож тут git іде з `--no-lazy-fetch` (git 2.44+): відсутній дає розмір
    `BAD` і в суму теки не йде. Відсутні — лише blob-об'єкти, яких жодна копія ще не викладала; теку з ними наступна
    копія міряє вже повністю. Розміру без вмісту GitHub не віддає (протокол v2 без `object-info`). #>
    $partial = (Invoke-Git @('config', '--get', 'remote.origin.promisor') -AllowFail).Out.Trim() -eq 'true'
    $r = Invoke-Git (@(if ($partial) { '--no-lazy-fetch' }) + @('ls-tree', '-r', '-l', '-z', $Commit, '--', 'аудит')) -AllowFail
    if ($r.Code -ne 0) {
        $err = @($r.Err.Trim() -split '\r?\n')[0]
        $how = $(if ($r.TimedOut) { 'межа часу' } else { "код $($r.Code)" })
        return [pscustomobject]@{ Dirs = @(); Why = "ls-tree $Commit не вдався — $how$(if ($partial) { ', частковий клон' }): $err" }
    }
    $size = New-Object 'System.Collections.Generic.Dictionary[string,long]' ([StringComparer]::Ordinal)
    $blobs = 0; $unknown = 0
    foreach ($e in $r.Out.Split([char]0)) {
        if ($e -notmatch '^[0-7]{6} blob [0-9a-f]{40,64} +(\S+)\t(.+)$') { continue }
        $blobs++; $len = $Matches[1]; $path = $Matches[2]; $i = -1; $depth = 0
        if ($len -cnotmatch '^[0-9]+$') { $unknown++; continue }
        $bytes = [long]$len
        while (($i = $path.IndexOf('/', $i + 1)) -ge 0) {
            $depth++
            if ($depth -lt 3) { continue }
            $d = $path.Substring(0, $i); $v = 0L
            [void]$size.TryGetValue($d, [ref]$v); $size[$d] = $v + $bytes
        }
    }
    $named = @(foreach ($m in [regex]::Matches($TaskText, '`([^`\r\n]+)`')) { (($m.Groups[1].Value.Trim() -replace '\\', '/') -replace '^\./', '').TrimEnd('/') })
    $out = New-Object System.Collections.Generic.List[string]
    $big = @($size.Keys | Where-Object { $size[$_] -ge $script:ArchiveDirBytes } | Sort-Object { $_.Split('/').Count }, { $_ })
    foreach ($d in $big) {
        $keep = $false
        foreach ($x in $out) { if ($d.StartsWith($x + '/', [StringComparison]::Ordinal)) { $keep = $true } }
        foreach ($n in $named) { if ($n -ceq $d -or $n.StartsWith($d + '/', [StringComparison]::Ordinal)) { $keep = $true } }
        if (-not $keep) { $out.Add($d) }
    }
    $why = New-Object System.Collections.Generic.List[string]
    if ($unknown -gt 0) { $why.Add("частковий клон: розмір невідомий для $unknown з $blobs blob-об'єктів ``аудит/`` (ще не завантажені, у суму тек не йдуть)") }
    if ($out.Count -eq 0) {
        $limit = "$([long]$script:ArchiveDirBytes / 1MB) МіБ"
        if ($big.Count -gt 0) { $why.Add("теки від $limit ($($big.Count)) названо в наряді") }
        else { $why.Add("жодна тека ``аудит/`` від третього рівня не має $limit серед $($blobs - $unknown) blob-об'єктів відомого розміру") }
    }
    [pscustomobject]@{ Dirs = $out.ToArray(); Why = ($why -join '; ') }
}

function ConvertTo-SparseSkip([string]$Dir) {
    <# Шаблон sparse-checkout (синтаксис .gitignore), що не викладає теку; спецсимволи шаблону екрановано. #>
    '!/' + ($Dir -replace '([\\*?\[])', '\$1') + '/'
}

function Invoke-CopyGit([string[]]$GitArgs, [string]$Dir = '') {
    <# git, що викладає чи перемикає дерево копії задачі (у $Dir чи в $RepoDir), під межею CopyGitHangMinutes. У журнал —
    тривалість у секундах (машинного часу без пауз живлення), також коли git упав чи вийшов за межу: так видно, скільки
    коштує викладення, а не лише що воно тривало довше за межу. #>
    $t0 = Get-AwakeTime
    try { Invoke-Git $GitArgs -TimeoutMinutes $script:CopyGitHangMinutes -Dir $Dir }
    finally {
        $sec = ((Get-AwakeTime) - $t0).TotalSeconds.ToString('0.0', [Globalization.CultureInfo]::InvariantCulture)
        Write-Log "копія задачі $(if ($Dir) { $Dir } else { $RepoDir }): git $($GitArgs -join ' ') — $sec с"
    }
}

function Set-CopyWorkTree([string]$Repo) {
    <# Копія — робоче дерево за власним конфігом: `core.bare=false` і `core.worktree` = вона сама в її `config.worktree`.
    З `extensions.worktreeConfig` (вмикає sparse-checkout) прив'язане дерево читає `core.bare`/`core.worktree` спільного
    конфігу клону, а туди пише будь-яке `git config` без `--worktree` у будь-якій копії: `core.bare=true` робить голими
    всі наступні копії (`reset` — 128 «must be run in a work tree»), `core.worktree` веде їх git у клон. Без розширення
    ці ключі спільного конфігу копія не читає, а `--worktree` писав би в спільний конфіг — тоді нічого не робить;
    New-TaskCopy кличе двічі: до sparse-checkout (розширення вже є) і після (sparse-checkout щойно його ввімкнув). #>
    if ((Invoke-Git @('config', '--get', '--bool', 'extensions.worktreeConfig') -AllowFail -Dir $Repo).Out.Trim() -cne 'true') { return }
    [void](Invoke-Git @('config', '--worktree', 'core.bare', 'false') -Dir $Repo)
    [void](Invoke-Git @('config', '--worktree', 'core.worktree', $Repo) -Dir $Repo)
}

function Get-CloneConfig([string]$Clone, [string]$When) {
    <# Спільний конфіг клону (`config --local`: без `config.worktree` копій) — ключ → значення (багатозначний ключ —
    значення через LF). Для порівняння, а не для журналу: у значеннях бувають адреси з токенами. Не читається — рядок у
    журнал і `$null`: без знімка зміну не виявити, а мовчазний пропуск зробив би звірку непомітно вимкненою.

    Ключі `branch.*` не рахуються: гілку наряду пишуть у спільний конфіг `checkout -B` від віддаленої гілки й `push -u`,
    це звичайна робота, а не стан клону. #>
    $r = Invoke-Git @('config', '--local', '--list', '-z') -AllowFail -Dir $Clone
    if ($r.Code -ne 0) {
        Write-Log "копія задачі: спільний конфіг клону не прочитано ($When) — код $($r.Code): $(@($r.Err.Trim() -split '\r?\n')[0])"
        return $null
    }
    $map = New-Object 'System.Collections.Generic.Dictionary[string,string]' ([StringComparer]::Ordinal)
    foreach ($e in $r.Out.Split([char]0)) {
        if ($e -eq '') { continue }
        $i = $e.IndexOf("`n"); $k = $(if ($i -ge 0) { $e.Substring(0, $i) } else { $e }); $v = $(if ($i -ge 0) { $e.Substring($i + 1) } else { '' })
        if ($k.StartsWith('branch.', [StringComparison]::Ordinal)) { continue }
        $map[$k] = $(if ($map.ContainsKey($k)) { $map[$k] + "`n" + $v } else { $v })
    }
    , $map
}

function Write-CloneConfigChange($Before, [string]$Clone) {
    <# Один рядок журналу, коли між New-TaskCopy і Close-TaskCopy наряд змінив спільний конфіг клону: додано, змінено й
    прибрано — лише ключі. Значення — лише в `remote.origin.promisor` і `remote.origin.partialclonefilter`: вони безпечні,
    а `promisor` робить клон частковим для всіх копій (`reset --hard` довантажує blob-и з мережі). Нічого не повертає
    назад: скидання `promisor` при відсутніх blob-ах робить сховище пошкодженим. Не кидає виняток: кличеться з `finally`. #>
    try {
        $after = Get-CloneConfig $Clone 'після'
        if ($null -eq $after) { return }
        $show = { param($k, $m) $(if ($k -ceq 'remote.origin.promisor' -or $k -ceq 'remote.origin.partialclonefilter') { "$k=$($m[$k] -replace '\s+', ' ')" } else { $k }) }
        $added = @($after.Keys | Where-Object { -not $Before.ContainsKey($_) } | Sort-Object | ForEach-Object { & $show $_ $after })
        $changed = @($after.Keys | Where-Object { $Before.ContainsKey($_) -and $Before[$_] -cne $after[$_] } | Sort-Object | ForEach-Object { & $show $_ $after })
        $removed = @($Before.Keys | Where-Object { -not $after.ContainsKey($_) } | Sort-Object | ForEach-Object { & $show $_ $Before })
        if ($added.Count + $changed.Count + $removed.Count -eq 0) { return }
        $parts = @(if ($added) { "додано: $($added -join ', ')" }; if ($changed) { "змінено: $($changed -join ', ')" }; if ($removed) { "прибрано: $($removed -join ', ')" })
        Write-Log "копія задачі: наряд змінив спільний конфіг клону — $($parts -join '; ')"
    } catch { Write-Log "копія задачі: зміни спільного конфігу клону не звірено — $($_.Exception.Message)" }
}

function New-TaskCopy([string]$Dir, [string]$Commit, [string]$TaskText) {
    <# Тека задачі: `repo` — git worktree клону (спільні об'єкти й посилання) без тек-архівів, `tmp` — TEMP і TMP процесу
    наряду та його нащадків. Далі git і рушій працюють у копії ($RepoDir); повертає її шлях, закриває Close-TaskCopy. #>
    $repo = Join-Path $Dir 'repo'; $tmp = Join-Path $Dir 'tmp'
    [void][IO.Directory]::CreateDirectory($tmp)
    $script:TaskCopy = @{ Dir = $Dir; Clone = $RepoDir; Temp = $env:TEMP; Tmp = $env:TMP; Config = $null }
    # id службової теки `.git\worktrees\<id>` — basename шляху, з яким worktree створено. З `repo` в усіх копіях id
    # повторюються між процесами: `worktree remove` одного процесу хвилинами знімає дерево (першим `.git`), а свою
    # службову теку стирає наприкінці; `worktree prune` іншого процесу в цей час уже вважає її осиротілою, новий `add`
    # бере те саме id, і кінець чужого remove стирає службову теку нової копії. Тож копія створюється під id з імені
    # своєї теки задачі (унікальне: час і випадковий хвіст) і лише тоді переноситься в `repo`: `move` лишає id.
    $own = Join-Path $Dir ('repo-' + (Split-Path -Leaf $Dir))
    [void](Invoke-Git @('worktree', 'prune') -AllowFail)
    [void](Invoke-Git @('worktree', 'add', '-q', '-f', '--no-checkout', '--detach', $own, $Commit))
    [void](Invoke-Git @('worktree', 'move', $own, $repo))
    Set-CopyWorkTree $repo
    # sparse-checkout у worktree лише з git 2.36: раніший писав `core.sparseCheckout` у спільний конфіг клону, а
    # `--no-cone` з'явився в 2.35. Старіший git — копія повна, але так само прибирається після доставки.
    $v = [regex]::Match([string](Invoke-Git @('version') -AllowFail).Out, '([0-9]+)\.([0-9]+)')
    $skip = @(); $why = ''
    if ($v.Success -and [int]$v.Groups[1].Value * 1000 + [int]$v.Groups[2].Value -ge 2036) {
        $arch = Get-ArchiveDirs $Commit $TaskText
        $skip = @($arch.Dirs); $why = $arch.Why
        $sp = Invoke-Git (@('sparse-checkout', 'set', '--no-cone', '/*') + @(foreach ($d in $skip) { ConvertTo-SparseSkip $d })) -AllowFail -Dir $repo
        if ($sp.Code -ne 0) {
            Write-Log "копія задачі: sparse-checkout не вдався — повна ($($sp.Err.Trim()))"
            [void](Invoke-Git @('sparse-checkout', 'disable') -AllowFail -Dir $repo)
            $skip = @(); $why = 'sparse-checkout не вдався'
        }
    } else { Write-Log "копія задачі: git до 2.36 — повна ($([string]$v.Value))"; $why = 'git до 2.36' }
    Set-CopyWorkTree $repo
    # Знімок спільного конфігу клону — після власних змін обгортки (sparse-checkout вмикає `extensions.worktreeConfig`),
    # тож Close-TaskCopy покаже лише те, що змінив наряд.
    $script:TaskCopy.Config = Get-CloneConfig $script:TaskCopy.Clone 'до'
    [void](Invoke-CopyGit @('reset', '-q', '--hard') $repo)
    Set-Variable -Scope Script -Name RepoDir -Value $repo
    $env:TEMP = $tmp; $env:TMP = $tmp
    Write-Log "копія задачі $repo ($Commit): тек-архівів не викладено — $($skip.Count)$(if ($why) { " ($why)" })"
    $repo
}

function Get-AttemptStart([string]$BranchSha, [string]$Main) {
    <# Старт нової спроби наряду: що береться за основу, коли гілка попередньої спроби вже є на origin. Нема гілки чи
    її голова — предок main (усе злито, пуш нової голови лишається швидким вперед) — основа main, `NEW`/`MERGED`; голова
    вже містить main — гілка як є, `CURRENT`; інакше гілка, куди перед агентом вливається main, `BEHIND`. Спільне для
    смуг: gemini_run.ps1 (Invoke-Job) і claude_run.ps1 (Invoke-Task). #>
    if (-not $BranchSha) { return [pscustomobject]@{ Start = $Main; Mode = 'NEW' } }
    $r = Invoke-Git @('merge-base', '--is-ancestor', $BranchSha, $Main) -AllowFail
    if ($r.Code -gt 1) { throw "git merge-base --is-ancestor $BranchSha $Main -> $($r.Code): $($r.Err.Trim())" }
    if ($r.Code -eq 0) { return [pscustomobject]@{ Start = $Main; Mode = 'MERGED' } }
    $r = Invoke-Git @('merge-base', '--is-ancestor', $Main, $BranchSha) -AllowFail
    if ($r.Code -gt 1) { throw "git merge-base --is-ancestor $Main $BranchSha -> $($r.Code): $($r.Err.Trim())" }
    [pscustomobject]@{ Start = $BranchSha; Mode = $(if ($r.Code -eq 0) { 'CURRENT' } else { 'BEHIND' }) }
}

function Merge-MainIntoCopy([string]$Main, [string]$Branch) {
    <# У копії задачі ($RepoDir, на гілці) вливає $Main комітом злиття. Повертає голову після злиття; конфлікт чи інший
    збій — `merge --abort`, копія лишається на голові гілки, повертається ''. #>
    $before = Get-RefSha 'HEAD'
    $msg = "Обгортка: влито origin/main у $Branch перед спробою наряду (гілка відстала від main)"
    $r = Invoke-Git @('-c', 'user.name=Обгортка Люстерка', '-c', 'user.email=wrapper@users.noreply.github.com', '-c', 'commit.gpgsign=false',
        'merge', '--no-ff', '-q', '-m', $msg, $Main) -AllowFail
    if ($r.Code -eq 0) { return (Get-RefSha 'HEAD') }
    Write-Log "злиття main у $Branch не вдалося — $(($r.Out + $r.Err).Trim() -replace '\s+', ' ')"
    [void](Invoke-Git @('merge', '--abort') -AllowFail)
    if ((Get-RefSha 'HEAD') -cne $before) { [void](Invoke-CopyGit @('reset', '-q', '--hard', $before)) }
    ''
}

function Get-MergeStepText([string]$Branch, [string]$Main = 'origin/main') {
    <# Крок промпту, коли обгортка не влила main сама (конфлікт) чи гілку веде агент: він вливає main першим кроком. $Main —
    що влити: gemini — origin/main свого клону; claude-run освіжає лише свій простір посилань, а origin/main у спільному
    клоні може бути старим, тож передає SHA main, отриманого в цьому проході. #>
    "Перший крок: влий свіжий ``main`` у ``$Branch`` (``git merge $Main``), конфлікти розв'язуй за змістом ``main``: гілка " +
    "відстала від ``main``, тож код, який у ``main`` уже змінено чи прибрано, не лагодь і не відновлюй. Далі — наряд."
}

function Get-TaskDirText([string]$TaskDir) {
    <# Рядок промпту про теку задачі (без теки — ''). #>
    if (-not $TaskDir) { return '' }
    "Тека задачі — ``$TaskDir``: робоча копія ``repo`` (поточна тека) і ``tmp`` (туди вже вказують TEMP і TMP). Клонів`n" +
    "і копій репозиторію поза нею не роби; теки-архіви ``аудит/`` не викладено — потрібну додай ``git sparse-checkout add '/<тека>/'``.`n" +
    "Після кінця прогону обгортка теку прибирає: лишається лише закомічене."
}

function Close-TaskCopy([string[]]$Delivered, [string]$Hold = '', [switch]$Keep) {
    <# Після доставки: $RepoDir і TEMP/TMP — як до копії, зміни спільного конфігу клону нарядом — у журнал
    (Write-CloneConfigChange), копія — геть (Remove-TaskCopy; $Delivered — доставлене понад віддалені гілки). Повертає
    шлях теки, що лишилась із недоставленими комітами, або ''. $Hold — причина, з якою копію чекає повтор того самого
    прогону (чекання мережі, стан WAIT з `run`): копія лишається з незакоміченим (Hold-TaskCopy -Waiting). -Keep — копію
    чекання повтор узяв, але до запуску агента збій: стану WAIT уже нема, тож `kept.txt` з причиною береже її від прибирання
    (інакше Remove-TaskCopy стирав би незакомічене, коли голова не несе недоставлених комітів). #>
    $c = $script:TaskCopy
    if ($null -eq $c) { return '' }
    $script:TaskCopy = $null
    Set-Variable -Scope Script -Name RepoDir -Value $c.Clone
    $env:TEMP = $c.Temp; $env:TMP = $c.Tmp
    if ($null -ne $c.Config) { Write-CloneConfigChange $c.Config $c.Clone }
    if ($Hold) { return (Hold-TaskCopy $c.Dir $Hold -Waiting:(-not $Keep)) }
    Remove-TaskCopy $c.Dir $Delivered
}

function Use-TaskCopy([string]$Dir, [string]$Base) {
    <# Копія задачі, яку лишило чекання мережі (Close-TaskCopy -Hold), знову робоча: $RepoDir, TEMP і TMP — як після
    New-TaskCopy, закриває Close-TaskCopy. Лише коли в копії є git і $Base (основа доставки першої спроби) — предок її
    голови. Повертає шлях копії чи '' (тоді повтор іде новою копією). #>
    $repo = Join-Path $Dir 'repo'
    if (-not (Test-Path -LiteralPath (Join-Path $repo '.git'))) { return '' }
    if ($Base -cnotmatch '^[0-9a-f]{40}$' -or (Invoke-Git @('merge-base', '--is-ancestor', $Base, 'HEAD') -AllowFail -Dir $repo).Code -ne 0) { return '' }
    $tmp = Join-Path $Dir 'tmp'
    [void][IO.Directory]::CreateDirectory($tmp)
    $script:TaskCopy = @{ Dir = $Dir; Clone = $RepoDir; Temp = $env:TEMP; Tmp = $env:TMP; Config = (Get-CloneConfig $RepoDir 'до') }
    Set-Variable -Scope Script -Name RepoDir -Value $repo
    $env:TEMP = $tmp; $env:TMP = $tmp
    Write-Log "копія задачі $repo знову робоча: повтор того самого прогону"
    $repo
}

function Reset-TreeAcl([string]$Dir) {
    <# Знімає з дерева заборони, що лишив обірваний прогін: deny на читання теки робить дерево непрохідним навіть для
    власника, і `Remove-Item` падає щоразу. Усі ACL дерева стають успадкованими від батька (`icacls /reset`: власнику
    вистачає неявних READ_CONTROL і WRITE_DAC, прав адміністратора не треба); поза Windows — `chmod -R u+rwX`.
    Повертає, чи команда відпрацювала. #>
    try {
        $r = $(if ($env:OS -eq 'Windows_NT') { Invoke-Native 'icacls.exe' @($Dir, '/reset', '/T', '/C', '/L', '/Q') }
               else { Invoke-Native 'chmod' @('-R', 'u+rwX', '--', $Dir) })
        $r.Code -eq 0
    } catch { $false }
}

function Hold-TaskCopy([string]$Dir, [string]$Why, [switch]$Waiting) {
    <# Тека задачі лишається для відновлення: голову копії відв'язано від гілки, `kept.txt` з причиною (Clear-TaskCopies
    такі теки не чіпає), рядок журналу; повертає шлях теки. Копії нема — лише рядок журналу. -Waiting — копію чекає повтор
    того самого прогону: `kept.txt` нема, від прибирання її береже стан WAIT (Clear-TaskCopies), а після повтору її
    прибирають як звичайну.

    Відв'язка — `update-ref --no-deref HEAD`, а не `checkout --detach`: той бере замок індексу, а копію утримують саме тоді,
    коли її git міг лишитися посеред роботи (записане не закомічено). Гілка наряду спільна для всіх копій клону: копія на
    ній їде разом із `checkout -B` наступної спроби тієї самої позначки на старт, і коміти агента лишаються лише в reflog. #>
    $repo = $(if (Test-Path -LiteralPath (Join-Path $Dir '.git')) { $Dir } else { Join-Path $Dir 'repo' })
    if (Test-Path -LiteralPath $Dir -PathType Container) {
        if (Test-Path -LiteralPath (Join-Path $repo '.git')) {
            $head = Invoke-Git @('rev-parse', '-q', '--verify', 'HEAD^{commit}') -AllowFail -Dir $repo
            $r = $(if ($head.Code -eq 0) { Invoke-Git @('update-ref', '--no-deref', '-m', 'обгортка: копію утримано', 'HEAD', $head.Out.Trim()) -AllowFail -Dir $repo } else { $head })
            if ($r.Code -ne 0) { Write-Log "копія задачі ${Dir}: голову не відв'язано від гілки — код $($r.Code): $(ConvertTo-NoteText $r.Err)" }
        }
        if (-not $Waiting) { try { [IO.File]::WriteAllText((Join-Path $Dir 'kept.txt'), "$Why`n", $script:Utf8) } catch { Write-Log "kept.txt копії ${Dir}: $($_.Exception.Message)" } }
    }
    Write-Log "копія задачі $Dir лишається: $Why"
    $Dir
}

function Restore-CopyBranch([string]$Branch) {
    <# Гілка наряду знову на голові копії, що її чекання відв'язало (Hold-TaskCopy), — без перемикання дерева. `checkout -B`
    тут не годиться: він перемикає дерево й падає «you need to resolve your current index first», коли обрив мережі застав
    агента посеред розв'язання конфліктів злиття (незлиті записи індексу), а далі копію прибрало б разом із розв'язанням.
    Гілка — на HEAD (`update-ref`, як робив би -B без стартової точки), HEAD — на гілку (`symbolic-ref`): індекс, робоче
    дерево й MERGE_HEAD не чіпаються. Гілка наряду спільна для всіх копій клону (`--ignore-other-worktrees` у -B те саме). #>
    $head = (Invoke-Git @('rev-parse', '--verify', 'HEAD^{commit}')).Out.Trim()
    [void](Invoke-Git @('update-ref', '-m', 'обгортка: повтор після обриву мережі', "refs/heads/$Branch", $head))
    [void](Invoke-Git @('symbolic-ref', '-m', 'обгортка: повтор після обриву мережі', 'HEAD', "refs/heads/$Branch"))
}

function Stop-CopyHolders([string]$Dir) {
    <# Останній заслін прибирання копії: зупиняє процеси, чия робоча тека (PEB) — $Dir чи тека під ним, крім самого
    планувальника й інструментів LM Studio; повертає «ім'я pid» зупинених.
    Тека задачі належить одному прогонові, тож процес у ній — його лишок, що вийшов за задачу процесів (Start-Tree): без
    заслону він тримав би копію, доки живий, а прибирання накопиченого падало б на ній щоразу. #>
    if (-not $script:OnWindows) { return @() }
    $root = [IO.Path]::GetFullPath($Dir).TrimEnd('\') + '\'
    try { Add-TreeJobType } catch { Write-Log "копія задачі ${Dir}: тримачів не шукано — $(ConvertTo-NoteText $_.Exception.Message)"; return @() }
    @(foreach ($g in @(Get-Process)) {
            if ($g.Id -eq $PID -or $g.Id -le 4) { continue }
            $cwd = [GeminiWrapper.TreeJob]::CurrentDirectory($g.Id)
            if (-not $cwd -or -not ($cwd.TrimEnd('\') + '\').StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) { continue }
            if (Test-GpuModelProcess $g.ProcessName ([string]$g.Path)) { continue }
            try { $g.Kill(); [void]$g.WaitForExit(5000); "$($g.ProcessName) $($g.Id)" }
            catch { Write-Log "копія задачі ${Dir}: $($g.ProcessName) $($g.Id) не зупинено — $(ConvertTo-NoteText $_.Exception.Message)" }
        })
}

function Remove-TaskCopy([string]$Dir, [string[]]$Delivered) {
    <# Тека задачі чи давня робоча копія слота — геть, коли голова не несе комітів поза доставленим (`rev-list --not`):
    віддаленими гілками (`--remotes`) і $Delivered — тим, що смуга записала поза клоном (бандл, стан позначки, свій простір
    віддалених посилань). Локальні гілки клону — не доставлене: гілку наряду переписує `checkout -B` наступної спроби.
    Несе — Hold-TaskCopy, повертає шлях теки; інакше ''.
    Прибирання не залежить від заборон у копії: тека, яку не можна перелічити (вимір дав недоступні теки), чи видалення
    з UnauthorizedAccess — спершу Reset-TreeAcl, тоді ще раз; процес, чия робоча тека під копією, — Stop-CopyHolders, тоді
    ще раз; інакше зайнятий іншим процесом файл — тимчасовий стан, його лишає наступне прибирання. У журнал — звільнені
    байти (вимір до видалення, після скидання ACL — повний). #>
    $repo = $(if (Test-Path -LiteralPath (Join-Path $Dir '.git')) { $Dir } else { Join-Path $Dir 'repo' })
    if (Test-Path -LiteralPath (Join-Path $repo '.git')) {
        $n = 0
        $r = Invoke-Git (@('rev-list', '--count', 'HEAD', '--not', '--remotes') + @($Delivered | Where-Object { $_ })) -AllowFail -Dir $repo
        if ($r.Code -eq 0 -and [int]::TryParse($r.Out.Trim(), [ref]$n) -and $n -gt 0) { return (Hold-TaskCopy $Dir "недоставлених комітів голови: $n") }
        if ($r.Code -ne 0) { Write-Log "копія задачі ${Dir}: недоставлене не звірено — код $($r.Code): $(ConvertTo-NoteText $r.Err)" }
    }
    $freed = 0L; $reset = $false; $existed = Test-Path -LiteralPath $Dir
    $m = Measure-DirBytes $Dir
    if ($null -ne $m -and $m.Skipped -gt 0) { $reset = Reset-TreeAcl $Dir; $m = Measure-DirBytes $Dir }
    if ($null -ne $m) { $freed = $m.Bytes }
    if (Test-Path -LiteralPath (Join-Path $repo '.git')) { [void](Invoke-Git @('worktree', 'remove', '-f', '-f', $repo) -AllowFail) }
    if (Test-Path -LiteralPath $Dir) {
        try { Remove-Item -LiteralPath $Dir -Recurse -Force -ErrorAction Stop }
        catch {
            $first = $_.Exception
            if ($first.GetBaseException() -is [UnauthorizedAccessException] -and -not $reset) {
                $reset = Reset-TreeAcl $Dir
                try { Remove-Item -LiteralPath $Dir -Recurse -Force -ErrorAction Stop } catch { $first = $_.Exception }
            }
            if ((Test-Path -LiteralPath $Dir) -and ($held = @(Stop-CopyHolders $Dir)).Count) {
                Write-Log "копія задачі ${Dir}: процеси поза задачею наряду, що тримали її робочою текою, зупинено: $($held -join ', ')"
                try { Remove-Item -LiteralPath $Dir -Recurse -Force -ErrorAction Stop } catch { $first = $_.Exception }
            }
            if (Test-Path -LiteralPath $Dir) { Write-Log "копія задачі $Dir не прибрана: $(ConvertTo-NoteText $first.Message)" }
        }
    }
    if ($existed -and -not (Test-Path -LiteralPath $Dir)) { Write-Log "копія задачі $Dir прибрана: звільнено $freed байт$(if ($reset) { ' (ACL скинуто)' })" }
    [void](Invoke-Git @('worktree', 'prune') -AllowFail)
    ''
}

function Clear-TaskCopies([string]$Root, [scriptblock]$Delivered) {
    <# Накопичене під $Root: копії задач і давні робочі копії слотів, яких не тримає зайнятий слот (замок і `copy` у
    `<слот>.json`) чи чекання мережі (стан WAIT з `run`, Get-WaitResume) і без `kept.txt`, — геть за Remove-TaskCopy;
    доставлене копії дає `& $Delivered <ім'я теки>` (ім'я теки задачі — id прогону). Теки читаються до замків: нова
    копія з'являється вже після запису `<слот>.json`. #>
    $dirs = @(Get-ChildItem -LiteralPath $Root -Directory -ErrorAction SilentlyContinue)
    $busy = @{}
    foreach ($l in @(Get-ChildItem -LiteralPath $script:SlotDir -Filter '*.lock' -File -ErrorAction SilentlyContinue)) {
        if (Test-LockFree $l.FullName) { continue }
        $slot = [IO.Path]::GetFileNameWithoutExtension($l.Name)
        $busy[$slot] = $true
        try {
            $copy = [string](Get-JsonProp ((Read-FileText (Join-Path $script:SlotDir "$slot.json")) | ConvertFrom-Json) 'copy')
            if ($copy) { $busy[(Split-Path -Leaf $copy)] = $true }
        } catch { $null = $_ }
    }
    $states = Get-Variable -Name StateDir -Scope Script -ValueOnly -ErrorAction SilentlyContinue
    foreach ($f in @(if ($states) { Get-ChildItem -LiteralPath $states -Filter '*.txt' -File -ErrorAction SilentlyContinue })) {
        try {
            $t = Read-FileText $f.FullName
            if ($t.StartsWith('WAIT {')) { $run = [string](Get-JsonProp ($t.Substring(5) | ConvertFrom-Json) 'run'); if ($run) { $busy[$run] = $true } }
        } catch { Write-Log "накопичене: стан $($f.Name) не прочитано — $(ConvertTo-NoteText $_.Exception.Message)" }
    }
    foreach ($d in $dirs) {
        if ($busy.ContainsKey($d.Name) -or (Test-Path -LiteralPath (Join-Path $d.FullName 'kept.txt'))) { continue }
        Write-Log "накопичене: $($d.FullName) прибирається"
        [void](Remove-TaskCopy $d.FullName @(& $Delivered $d.Name))
    }
}

function Get-AutoTaskPath([string]$Slug) {
    <# Лише два закриті шаблони нарядів із main; довільний slug лишається звичайним нарядом. #>
    if ($Slug -cmatch '^автоперевірка-[1-9][0-9]{0,8}-[0-9a-f]{40}$') { return 'аудит/наряди/автоперевірка.md' }
    if ($Slug -cmatch '^автоживий-[0-9a-f]{40}$') { return 'аудит/наряди/автоживий.md' }
    $script:TaskDir + $Slug + '.md'
}

function Get-AutoPublicItems([string]$Path, [int]$PerPage = 100, [int]$MaxPages = 100, [scriptblock]$StopAfterPage = $null, [switch]$Budgeted) {
    <# Пагінує публічний GET; збій не стає порожнім успішним входом. StopAfterPage отримує елементи щойно прочитаної
    сторінки й повертає $true, коли далі читати не треба (порядок сторінок і доказ зупинки — на викликачі). Budgeted —
    кожен запит бере один із спільного бюджету review-api.json (нема — AUTO_BUDGET, у мережу не йдемо). Усі спроби
    запиту лічить $script:AutoApiCalls. #>
    for ($page = 1; $page -le $MaxPages; $page++) {
        if ($Budgeted -and -not (Use-AutoApiBudget)) { throw 'AUTO_BUDGET' }
        $script:AutoApiCalls++
        $separator = if ($Path.Contains('?')) { '&' } else { '?' }
        try {
            $data = Invoke-RestMethod -Uri ("https://api.github.com/repos/mightyrochy/kod-shi-data/$Path" + $separator + "per_page=$PerPage&page=$page") -Method Get -TimeoutSec 20 -MaximumRedirection 0 -Headers @{Accept='application/vnd.github+json'; 'User-Agent'='kod-shi-wrapper'}
        } catch {
            if ($Budgeted) { Set-AutoApiPause }
            throw
        }
        $items = @($data)
        foreach ($item in $items) { $item }
        if ($items.Count -lt $PerPage) { return }
        if ($null -ne $StopAfterPage) {
            $stop = @(& $StopAfterPage $items)
            if ($stop.Count -gt 0 -and $stop[-1]) { return }
        }
    }
    throw 'AUTO_PAGES'
}

function Get-AutoReviewInput([string]$Number) {
    <# Рецензії та inline зауваження лише Codex; відповідь чужому не входить. #>
    $result = @()
    foreach ($item in @(Get-AutoPublicItems "pulls/$Number/reviews")) {
        if ($item.user.login -ceq 'chatgpt-codex-connector[bot]') {
            $result += @{kind='review';id=$item.id;body=$item.body;commit=$item.commit_id}
        }
    }
    $comments = @(Get-AutoPublicItems "pulls/$Number/comments")
    foreach ($item in $comments) {
        if ($item.user.login -cne 'chatgpt-codex-connector[bot]') { continue }
        $reply = $item.PSObject.Properties['in_reply_to_id']
        if ($null -ne $reply -and $reply.Value) {
            $parent = @($comments | Where-Object { $_.id -eq $reply.Value -and $_.user.login -cin @('mightyrochy','chatgpt-codex-connector[bot]') })
            if (-not $parent.Count) { continue }
        }
        $result += @{kind='inline';id=$item.id;path=$item.path;body=$item.body;commit=$item.commit_id}
    }
    ConvertTo-Json -InputObject @($result) -Depth 6 -Compress
}

function Get-LiveSceneRegistry([string]$Text) {
    <# Реєстр `аудит/проби/живі_сцени.txt`: id — перше поле до «|», режим — п'яте; рядки `#` і короткі пропущено. #>
    $registry = @{}
    foreach ($row in ($Text -split "`n")) {
        $row = $row.TrimEnd("`r").TrimStart([char]0xFEFF)
        if (-not $row.Trim() -or $row.TrimStart().StartsWith('#')) { continue }
        $fields = $row.Split('|')
        if ($fields.Count -lt 5) { continue }
        $registry[$fields[0].Trim()] = $fields[4].Trim()
    }
    $registry
}

function Get-LiveSceneInputs([string]$Text, $Registry) {
    <# Вхід сцени з реєстру (четверте поле: змінні стенда, як `PORTRET=…`, `FOTO_RECHI=…`) для рядків, які прийняв
    Get-LiveSceneRegistry ($Registry): той самий розбір, без другого визначення повного рядка. #>
    $inputs = @{}
    foreach ($row in ($Text -split "`n")) {
        $row = $row.TrimEnd("`r").TrimStart([char]0xFEFF)
        if (-not $row.Trim() -or $row.TrimStart().StartsWith('#')) { continue }
        $fields = $row.Split('|')
        if (-not $Registry.ContainsKey($fields[0].Trim())) { continue }
        # Рядок реєстру міг повторити id коротшим рядком: четвертого поля тоді нема, вхід порожній.
        $inputs[$fields[0].Trim()] = ([string]($fields | Select-Object -Index 3)).Trim()
    }
    $inputs
}

function Get-LiveQuestionUnfit([string]$Question, [string]$Mode, [string]$SceneInput) {
    <# Причина, з якої сцена механічно не може відповісти на питання `ЖИВИЙ ПІСЛЯ`, або ''. Лише те, що видно з тексту без
    здогаду: голова питання (до першої «→») питає про повтор запису (replay), а не про відповідь продукту; голова називає
    файлову змінну стенда (PORTRET, FOTO_RECHI, ROZMOVA), якої нема ні у вході сцени, ні в режимі питання; голова питає про
    збирання, а режим питання (друге поле «→», без нього — режим реєстру) — «розмова» без «й повне», що не збирає.
    Слова «фото» чи «кадр» самі не є ознакою: кадри каталогу й фото заміни є без FOTO, тож це був би здогад. #>
    $fields = $Question.Split([char]0x2192)
    $head = $fields[0]
    $mode = if ($fields.Count -gt 1) { $fields[1].Trim() } else { $Mode }
    if ($head -match 'replay') { return 'питання про повтор запису (replay), а не про відповідь продукту: живий прогін сцену записує, а не повторює' }
    foreach ($found in [regex]::Matches($head, '(?<![A-Za-z0-9_])(PORTRET|FOTO_RECHI|ROZMOVA)(?![A-Za-z0-9_])')) {
        $name = $found.Groups[1].Value
        if (($SceneInput + ' ' + $mode) -cnotmatch ('(?<![A-Za-z0-9_])' + $name + '=')) {
            return "питання називає $name, а сцена його не має: ні у вході реєстру, ні в режимі питання «$mode»"
        }
    }
    if ($head -match 'збиранн' -and $mode -cmatch '^розмова(?!\s+й\s+повне)') { return "питання про збирання, а режим «$mode» образів не збирає" }
    ''
}

function Get-LiveAfterLines([string]$Body, $Registry) {
    <# Єдиний розбір рядків `ЖИВИЙ ПІСЛЯ: <id> — <питання>` для планувальника й CI на тілі PR. Рядок, що починається з
    `ЖИВИЙ ПІСЛЯ` (після пробілів, маркера списку чи виділення), або розібрано повністю, або в ньому `error`. #>
    $result = @()
    $lines = @([string]$Body -split "`n")
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $line = $lines[$i].Trim()
        if ($line -cnotmatch '^[-*+>#_\s]*ЖИВИЙ ПІСЛЯ') { continue }
        $first = $i
        # Звичайне продовження того самого абзацу склеюємо. Межі Markdown, новий рядок
        # протоколу й підпис поля не поглинаємо: вони не можуть дописати id чи питання.
        while ($i + 1 -lt $lines.Count) {
            $next = $lines[$i + 1].Trim()
            if (-not $next -or $next -cmatch '^(?:ЖИВИЙ ПІСЛЯ|[-*+>#_`~]|\d+[.)]\s|\p{Lu}[^:]*:|\|)') { break }
            $line += ' ' + $next
            $i++
        }
        $item = @{line=$line;first=$first;last=$i;id='';question='';mode='';error=''}
        if ($line -cnotmatch '^ЖИВИЙ ПІСЛЯ: (.*)$') {
            $item.error = 'рядок має починатися з «ЖИВИЙ ПІСЛЯ: » без маркера списку, виділення чи пропущеної двокрапки'
        } else {
            $rest = $Matches[1]
            $at = $rest.IndexOf(' — ', [StringComparison]::Ordinal)
            if ($at -lt 0) {
                $item.error = 'нема « — » після id'
            } else {
                $id = $rest.Substring(0, $at).Trim()
                $question = $rest.Substring($at + 3).Trim()
                if ($id -cnotmatch '^[\p{L}\p{Nd}_-]+$') {
                    $item.error = 'id «' + $id + '» не голий: лише літери, цифри, _ і -, без лапок, зворотних лапок і пояснень'
                } elseif (-not ($Registry.Keys -ccontains $id)) {
                    $item.error = 'id «' + $id + '» нема першим полем аудит/проби/живі_сцени.txt'
                } elseif (-not $question) {
                    $item.error = 'порожнє питання після « — »'
                } else {
                    $item.id = $id; $item.question = $question; $item.mode = [string]$Registry[$id]
                }
            }
        }
        $result += @($item)
    }
    $result
}

function ConvertTo-LivePublicationBody([string]$Body, $Registry) {
    <# Готує тіло тим самим читачем, зберігаючи ваду й оригінал без виконуваного префікса. #>
    $items = @(Get-LiveAfterLines $Body $Registry)
    $lines = New-Object 'System.Collections.Generic.List[string]'
    foreach ($line in @($Body -split "`n")) { $lines.Add($line.TrimEnd("`r")) }
    $bad = @($items | Where-Object { $_.error })
    foreach ($item in @($items | Sort-Object first -Descending)) {
        $replacement = $item.line
        if ($item.error) { $replacement = "Вадний рядок живого прогону: $($item.error); оригінал: $($item.line)" }
        $lines.RemoveRange($item.first, $item.last - $item.first + 1)
        $lines.Insert($item.first, $replacement)
    }
    if ($bad.Count) {
        $lines.Add('')
        $lines.Add('ЗАБЛОКОВАНО: LIVE_AFTER_INVALID — ' + (($bad | ForEach-Object { $_.error }) -join '; '))
    }
    [pscustomobject]@{ Body=($lines -join "`n"); Bad=$bad }
}

function Merge-LivePublicationBody([string]$Body, [string]$ExistingBody, $Registry) {
    <# Зберігає питання чинного PR: одна сцена має один рядок із усіма різними питаннями. #>
    $items = @(Get-LiveAfterLines $Body $Registry)
    $previous = @(Get-LiveAfterLines $ExistingBody $Registry)
    $scenes = New-Object 'System.Collections.Generic.Dictionary[string,object]' ([StringComparer]::Ordinal)
    $order = New-Object 'System.Collections.Generic.List[string]'
    foreach ($item in @($items) + @($previous)) {
        if ($item.error) { continue }
        if (-not $scenes.ContainsKey($item.id)) {
            $scenes[$item.id] = @{first=-1;questions=@()}
            $order.Add($item.id)
        }
        foreach ($question in @($item.question -split ' ; ')) {
            if ($scenes[$item.id].questions -cnotcontains $question) { $scenes[$item.id].questions += $question }
        }
    }
    foreach ($item in $items) {
        if (-not $item.error -and $scenes[$item.id].first -lt 0) { $scenes[$item.id].first = $item.first }
    }
    $lines = New-Object 'System.Collections.Generic.List[string]'
    foreach ($line in @($Body -split "`n")) { $lines.Add($line.TrimEnd("`r")) }
    foreach ($item in @($items | Sort-Object first -Descending)) {
        if ($item.error) { continue }
        $scene = $scenes[$item.id]
        $lines.RemoveRange($item.first, $item.last - $item.first + 1)
        if ($scene.first -eq $item.first) {
            $lines.Insert($item.first, ('ЖИВИЙ ПІСЛЯ: ' + $item.id + ' — ' + ($scene.questions -join ' ; ')))
        }
    }
    foreach ($id in $order) {
        if ($scenes[$id].first -lt 0) {
            $lines.Add('')
            $lines.Add('ЖИВИЙ ПІСЛЯ: ' + $id + ' — ' + ($scenes[$id].questions -join ' ; '))
        }
    }
    # Вада старого тіла також проходить спільне пояснення й блокер, а не зникає під час PATCH.
    foreach ($item in @($previous | Where-Object { $_.error })) {
        $lines.Add('')
        $lines.Add($item.line)
    }
    ConvertTo-LivePublicationBody ($lines -join "`n") $Registry
}

function Get-HeadLivePublication([string]$Head, [string]$ExistingBody = '') {
    <# Читає коміт і реєстр із довіреної бази перед прийманням звіту або записом тіла PR. #>
    $body = (Invoke-Git @('show','-s','--format=%B',$Head)).Out
    if (($body + "`n" + $ExistingBody) -cnotmatch '(?m)^[-*+>#_\s]*ЖИВИЙ ПІСЛЯ') {
        return (ConvertTo-LivePublicationBody $body @{})
    }
    $registryText = (Invoke-Git @('show', "$script:RemoteRoot/main:аудит/проби/живі_сцени.txt")).Out
    $registry = Get-LiveSceneRegistry $registryText
    if (-not $registry.Count) { throw 'LIVE_AFTER_REGISTRY' }
    # Повний рядок сцени — стільки полів, скільки в шапці реєстру «# Поля: …»; коротший рядок гілки не додаємо.
    $header = @(($registryText -split "`n") | Where-Object { $_.TrimStart([char]0xFEFF).StartsWith('# Поля:') })
    if (-not $header.Count) { throw 'LIVE_AFTER_REGISTRY' }
    $width = $header[0].TrimEnd("`r").Split('|').Count
    # Лише додані рядки від спільної бази: зміни й видалення сцен main не змінюють їхній режим.
    $base = (Invoke-Git @('merge-base', "$script:RemoteRoot/main", $Head)).Out.Trim()
    if (-not $base) { throw 'LIVE_AFTER_MERGE_BASE' }
    $baseRegistry = Get-LiveSceneRegistry ((Invoke-Git @('show', ($base + ':аудит/проби/живі_сцени.txt'))).Out)
    $diff = (Invoke-Git @('diff', '--no-ext-diff', '--unified=0', $base, $Head, '--', 'аудит/проби/живі_сцени.txt')).Out
    foreach ($line in ($diff -split "`n")) {
        if (-not $line.StartsWith('+') -or $line.StartsWith('+++')) { continue }
        $row = $line.Substring(1).TrimEnd("`r").TrimStart([char]0xFEFF)
        if (-not $row.Trim() -or $row.TrimStart().StartsWith('#')) { continue }
        $fields = $row.Split('|')
        if ($fields.Count -lt $width -or -not $fields[0].Trim()) { continue }
        $added = Get-LiveSceneRegistry $row
        foreach ($id in $added.Keys) {
            if (-not $registry.ContainsKey($id) -and -not $baseRegistry.ContainsKey($id)) { $registry[$id] = $added[$id] }
        }
    }
    Merge-LivePublicationBody $body $ExistingBody $registry
}

function Get-LiveCorrectionPrompt($Publication) {
    <# Дає тому самому виконавцю один хід із причинами та точним форматом. #>
    $details = ($Publication.Bad | ForEach-Object { "Вада: $($_.error)`nРядок: $($_.line)" }) -join "`n"
    "Тіло останнього коміту не розбирається до публікації PR.`n$details`n" +
        'Один хід на виправлення в тій самій гілці й тому самому наряді. Формат: ЖИВИЙ ПІСЛЯ: <id> — <питання правки> → <режим> → <ДО звідки> → <що вважати кращим>. ' +
        'id — голе перше поле аудит/проби/живі_сцени.txt; одна сцена — один рядок. Закоміть виправлений звіт; останній рядок — за адаптером.'
}

function Test-AutoTrustedPull($Pull) {
    <# PR довіреного автора з цього репозиторію в main: лише такі читає план живого. #>
    $Pull.user.login -ceq 'mightyrochy' -and $null -ne $Pull.head.repo -and $Pull.head.repo.full_name -ceq 'mightyrochy/kod-shi-data' -and
        $Pull.base.repo.full_name -ceq 'mightyrochy/kod-shi-data' -and $Pull.base.ref -ceq 'main'
}

function ConvertTo-AutoTime($Value) {
    <# Час із відповіді GitHub: PowerShell 5.1 дає рядок, 7 — DateTime; обидва в UTC-момент. #>
    if ($Value -is [datetimeoffset]) { return $Value }
    if ($Value -is [datetime]) {
        $utc = $(if ($Value.Kind -eq [DateTimeKind]::Unspecified) { [datetime]::SpecifyKind($Value, [DateTimeKind]::Utc) } else { $Value.ToUniversalTime() })
        return [datetimeoffset]::new($utc)
    }
    [datetimeoffset]::Parse([string]$Value, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::AssumeUniversal)
}

function Get-AutoCheckedBuild($Pulls, $History) {
    <# Збірка, яку перевірив найновіший звіт (`автоживий-<штамп>` чи `Е1-нічний-живий-<дата>`): найближча до голови в історії.
    Межа — лише рядок `ПЕРЕВІРЕНО ЗБІРКУ: <SHA>`: його агент ставить після всього плану. Штамп у назві гілки межею не
    є: звіт обірваного прогону (`NO_REPORT`, світло, зупинка рушія) теж має гілку `автоживий-<штамп>`, і штамп
    викидав би з наступного плану всі непрогнані питання збірки — прогнане звужують записи (`Get-AutoRanPairs`).
    Звіт з кількома рядками не береться. Повертає @{sha; pr} — збірку й номер звіту, що її назвав (нема — порожні рядки). #>
    $checked = @{sha=''; pr=''}
    foreach ($report in $Pulls) {
        if ([string]$report.head.ref -cnotmatch '^(?:gemini|claude|codex)/(?:автоживий-[0-9a-f]{40}|Е1-нічний-живий-[0-9]{8})$') { continue }
        $declared = [regex]::Matches([string]$report.body, '(?m)^ПЕРЕВІРЕНО ЗБІРКУ: ([0-9a-f]{40})\r?$')
        if ($declared.Count -ne 1) { continue }
        $candidate = $declared[0].Groups[1].Value
        if ($candidate -and $History.ContainsKey($candidate) -and
            (-not $checked.sha -or $History[$candidate] -lt $History[$checked.sha])) { $checked = @{sha=$candidate; pr=[string]$report.number} }
    }
    $checked
}

function Read-AutoCarryPlan($Report, $History, $Cache) {
    <# План звіту автоживого чи Е1 (`аудит/проби/<наряд>/ПЛАН.json` у голові звіту), яким план живого заміняє читання
    давніх PR. Годиться лише план, складений `Get-AutoLivePlan` з полями `build` (збірка того плану — предок нинішньої),
    `since_sha` (порожня чи предок; непорожня — з номером звіту `since_pr`) і `merge` (злиття кожного PR плану).
    Повертає @{build; since; since_pr; merge; lines; reports; unfit; report}, де lines — «PR» → рядки `ЖИВИЙ ПІСЛЯ` плану
    (питання сцени, вадний рядок і притримане `held`), щоб їх розібрав той самий `Get-LiveAfterLines` проти нинішнього
    реєстру, а reports — звіти (номер, гілка, голова, час створення), чиї записи той план визнав прогнаними. План без
    `held` (складений до цього поля) читається як план без притриманого: межу читання зсуває, як і раніше. Нема голови,
    файла, поля чи злиття хоч одного PR плану — $null: такий звіт межі читання не зсуває.
    Cache — «номер|голова» → план чи $false. #>
    if ([string]$Report.head.ref -cnotmatch '^(?:gemini|claude|codex)/(автоживий-[0-9a-f]{40}|Е1-нічний-живий-[0-9]{8})$') { return $null }
    $dir = 'аудит/проби/' + $Matches[1]
    # Під StrictMode крапка на відсутньому полі падає: head — об'єкт GitHub або словник стенда.
    $head = [string]$(if ($Report.head -is [Collections.IDictionary]) { $Report.head['sha'] } else { Get-JsonProp $Report.head 'sha' })
    if ($head -cnotmatch '^[0-9a-f]{40}$') { return $null }
    $key = [string]$Report.number + '|' + $head
    if ($Cache.ContainsKey($key)) { if ($Cache[$key]) { return $Cache[$key] }; return $null }
    $Cache[$key] = $false
    if ((Invoke-Git @('cat-file','-e',"$head^{commit}") -AllowFail).Code -ne 0) { [void](Invoke-Git @('fetch','-q','--no-tags','origin',$head) -AllowFail) }
    $text = Invoke-Git @('show', "${head}:$dir/ПЛАН.json") -AllowFail
    if ($text.Code -ne 0) { return $null }
    try { $plan = ConvertFrom-Json $text.Out.TrimStart([char]0xFEFF) } catch { return $null }
    $build = [string](Get-JsonProp $plan 'build')
    $since = [string](Get-JsonProp $plan 'since_sha')
    $sincePr = [string](Get-JsonProp $plan 'since_pr')
    $mergeData = Get-JsonProp $plan 'merge'
    if ($build -cnotmatch '^[0-9a-f]{40}$' -or -not $History.ContainsKey($build) -or $null -eq $mergeData -or
        $null -eq (Get-JsonProp $plan 'scenes') -or $null -eq (Get-JsonProp $plan 'cloud')) { return $null }
    if ($since -and (-not $History.ContainsKey($since) -or $sincePr -cnotmatch '^[1-9][0-9]*$')) { return $null }
    $merge = @{}
    foreach ($property in @($mergeData.PSObject.Properties)) {
        if ([string]$property.Value -cmatch '^[0-9a-f]{40}$') { $merge[$property.Name] = [string]$property.Value }
    }
    $lines = [ordered]@{}
    foreach ($kind in @('scenes','cloud','held')) {
        $data = Get-JsonProp $plan $kind
        if ($null -eq $data) { continue }
        foreach ($scene in @($data.PSObject.Properties)) {
            foreach ($question in @($scene.Value)) {
                $pr = [string](Get-JsonProp $question 'pr')
                $lines[$pr] = @($lines[$pr] | Where-Object { $_ }) + @("ЖИВИЙ ПІСЛЯ: $($scene.Name) — $([string](Get-JsonProp $question 'question'))")
            }
        }
    }
    # Питання, відсіяні тим планом до прогону (`bad` зі сценою), — «PR|сцена|рядок»: повтор у новому плані не новий.
    $unfit = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
    foreach ($entry in @(Get-JsonProp $plan 'bad')) {
        if ($null -eq $entry) { continue }
        $pr = [string](Get-JsonProp $entry 'pr')
        $lines[$pr] = @($lines[$pr] | Where-Object { $_ }) + @([string](Get-JsonProp $entry 'line'))
        $scene = [string](Get-JsonProp $entry 'scene')
        if ($scene) { [void]$unfit.Add($pr + '|' + $scene + '|' + [string](Get-JsonProp $entry 'line')) }
    }
    foreach ($pr in @($lines.Keys)) { if (-not $merge.ContainsKey($pr)) { return $null } }
    # Звіти, чиї записи план визнав прогнаними (`reports`): не довіра до списку пар, а адреси голів — записи
    # Get-AutoRanPairs перевіряє з git заново. Вадний запис списку відкидається: пара лишається в плані.
    $reports = @()
    foreach ($entry in @(Get-JsonProp $plan 'reports')) {
        if ($null -eq $entry) { continue }
        $number = [string](Get-JsonProp $entry 'number'); $ref = [string](Get-JsonProp $entry 'ref')
        # Час — як дав ConvertFrom-Json (рядок у 5.1, DateTime у 7): його читає ConvertTo-AutoTime у Get-AutoRanPairs.
        $sha = [string](Get-JsonProp $entry 'sha'); $created = Get-JsonProp $entry 'created_at'
        if ($number -cnotmatch '^[1-9][0-9]*$' -or $sha -cnotmatch '^[0-9a-f]{40}$' -or -not [string]$created -or
            $ref -cnotmatch '^(?:gemini|claude|codex)/(?:автоживий-[0-9a-f]{40}|Е1-нічний-живий-[0-9]{8})$') { continue }
        $reports += @([pscustomobject]@{number=[long]$number; head=@{ref=$ref; sha=$sha}; created_at=$created})
    }
    $Cache[$key] = @{build=$build; since=$since; since_pr=$sincePr; merge=$merge; lines=$lines; reports=$reports; unfit=$unfit; report=[string]$Report.number}
    $Cache[$key]
}

function Get-AutoPlanBoundary($Reports, $History, $Read, $Cache) {
    <# Межа плану живого з прочитаних звітів: перевірена збірка (sha, pr), план-джерело давніх PR (carry) і збірка, до якої
    треба читати `pulls` (bound) — ближча до голови з перевіреної й збірки джерела. Джерело — звіт, чий план
    (Read-AutoCarryPlan) складено для найближчої до голови збірки. Його план містить усі непрогнані на той час питання
    злитих до його збірки PR, рахуючи від його межі. Ця межа чинна, коли звіт, що її назвав, не прочитано (його тіло
    відтоді не мінялося, бо зміна підняла б його в читання), або прочитана межа не старша; інакше план джерела міг
    пропустити питання між межами — такий звіт не джерело. Read — номери всіх прочитаних PR. #>
    $checked = Get-AutoCheckedBuild $Reports $History
    $carry = $null
    foreach ($report in @($Reports)) {
        $candidate = Read-AutoCarryPlan $report $History $Cache
        if (-not $candidate) { continue }
        if ($candidate.since -and $Read.ContainsKey($candidate.since_pr) -and
            (-not $checked.sha -or $History[$checked.sha] -gt $History[$candidate.since])) { continue }
        if (-not $carry -or $History[$candidate.build] -lt $History[$carry.build]) { $carry = $candidate }
    }
    if ($carry -and $carry.since -and (-not $checked.sha -or $History[$carry.since] -lt $History[$checked.sha])) {
        $checked = @{sha=$carry.since; pr=$carry.since_pr}
    }
    $bound = $checked.sha
    if ($carry -and (-not $bound -or $History[$carry.build] -lt $History[$bound])) { $bound = $carry.build }
    @{sha=$checked.sha; pr=$checked.pr; carry=$carry; bound=$bound}
}

function Get-AutoRanPairs($Reports, [datetimeoffset]$Since, [string]$Tree = '') {
    <# Питання (PR, сцена), які звіти автоживого й Е1 і хмарні прогони справді прогнали, — за записами приладів, а не за
    рядком `ПЕРЕВІРЕНО ЗБІРКУ`: його агент ставить лише після всього плану, і план, де хоч одне питання не виконується
    (режим, який прилад відхиляє, сцена «у хмарі», обрив стенда), не звужував жоден прогін.
    Пара прогнана, коли вона є в `ПЛАН.json` прогону (`аудит/проби/<наряд>/`), журнал `done.txt` не має відмови цієї
    сцени чи цього питання, а запис сцени завершено так, як його бере за базу `нова_база.js`:
    `результат.json` з rc 0 чи 1 і SHA живого коду, `повтор.json`, `лог.txt`, `знімки/доказ.json`, `VIDPOVIDI/обмін`.
    Запис — у теці наряду або перенесений `нова_база.js` у `аудит/проби/нічні/` (`походження.json` називає теку запису).
    Звіти автоживого й Е1 читаються з голови звіту; звіт, створений раніше за межу плану (мінус запас годинників),
    злиттів після неї не містить — не читається. Хмарний прогін (`аудит/проби/Тестовий-прогін-хмара-*`) — документ,
    злитий у `main`: його теки читаються з дерева $Tree (збірка плану), ідентифікатор прогону — назва теки.
    Повертає «PR|сцена» → список @{sha; report; folder (тека прогону); question (питання з його `ПЛАН.json`)}; що злиття
    PR — предок SHA запису, перевіряє план, а чи не дала оцінка прогону «не виміряно» — Get-AutoEvalUnanswered. Нема голови, плану,
    журналу чи завершеного запису, журнал не розбирається — пари не прогнані: непрогнане лишається в плані. #>
    $ran = @{}
    $runs = @()
    foreach ($report in @($Reports)) {
        if ([string]$report.head.ref -cnotmatch '^(?:gemini|claude|codex)/(автоживий-[0-9a-f]{40}|Е1-нічний-живий-[0-9]{8})$') { continue }
        $dir = 'аудит/проби/' + $Matches[1]
        # Під StrictMode крапка на відсутньому полі падає: head — об'єкт GitHub або словник стенда.
        $head = [string]$(if ($report.head -is [Collections.IDictionary]) { $report.head['sha'] } else { Get-JsonProp $report.head 'sha' })
        if ($head -cnotmatch '^[0-9a-f]{40}$') { continue }
        $created = $report.PSObject.Properties['created_at']
        if ($Since -ne [datetimeoffset]::MinValue -and $null -ne $created -and $null -ne $created.Value -and
            (ConvertTo-AutoTime $created.Value) -lt $Since.AddHours(-$script:AutoPlanMarginHours)) { continue }
        if ((Invoke-Git @('cat-file','-e',"$head^{commit}") -AllowFail).Code -ne 0) { [void](Invoke-Git @('fetch','-q','--no-tags','origin',$head) -AllowFail) }
        $runs += @(@{head=$head; dir=$dir; id=[string]$report.number})
    }
    if ($Tree -cmatch '^[0-9a-f]{40}$') {
        foreach ($path in ((Invoke-Git @('ls-tree','-d','--name-only',$Tree,'--','аудит/проби/') -AllowFail).Out -split "`n")) {
            $path = $path.TrimEnd("`r")
            if ($path -cmatch '^аудит/проби/(Тестовий-прогін-хмара-[\w-]+)$') { $runs += @(@{head=$Tree; dir=$path; id=$Matches[1]}) }
        }
    }
    foreach ($run in $runs) {
        $head = $run.head; $dir = $run.dir
        $planText = Invoke-Git @('show', "${head}:$dir/ПЛАН.json") -AllowFail
        $doneText = Invoke-Git @('show', "${head}:$dir/done.txt") -AllowFail
        if ($planText.Code -ne 0 -or $doneText.Code -ne 0) { continue }
        try {
            $plan = ConvertFrom-Json $planText.Out.TrimStart([char]0xFEFF)
            $refused = @{}
            foreach ($line in ($doneText.Out -split "`n")) {
                if (-not $line.Trim()) { continue }
                $entry = ConvertFrom-Json $line.TrimStart([char]0xFEFF)
                $scene = [string](Get-JsonProp $entry 'сцена')
                if ($null -ne (Get-JsonProp $entry 'відмова_питання')) { $refused[[string](Get-JsonProp $entry 'pr') + '|' + $scene] = $true }
                elseif ($null -ne (Get-JsonProp $entry 'відмова')) { $refused['*|' + $scene] = $true }
            }
        } catch { continue }
        $scenes = Get-JsonProp $plan 'scenes'
        if ($null -eq $scenes) { continue }
        # Один прохід дерева: файли, теки записів з обміном моделі й перенесені `нова_база.js` записи за сценою.
        $files = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
        $exchange = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
        $moved = @{}
        foreach ($path in ((Invoke-Git @('ls-tree','-r','--name-only',$head,'--',$dir,'аудит/проби/нічні') -AllowFail).Out -split "`n")) {
            $path = $path.TrimEnd("`r")
            if (-not $path) { continue }
            [void]$files.Add($path)
            $at = $path.IndexOf('/VIDPOVIDI/обмін/', [StringComparison]::Ordinal)
            if ($at -gt 0) { [void]$exchange.Add($path.Substring(0, $at)) }
            if ($path -cmatch '^(аудит/проби/нічні/[^/]+/([^/]+))/походження\.json$') { $moved[$Matches[2]] = @($moved[$Matches[2]]) + @($Matches[1]) }
        }
        foreach ($property in @($scenes.PSObject.Properties)) {
            $scene = $property.Name
            $records = @("$dir/$scene")
            foreach ($base in @($moved[$scene] | Where-Object { $_ })) {
                try { $origin = ConvertFrom-Json (Invoke-Git @('show', "${head}:$base/походження.json")).Out } catch { continue }
                if (([string](Get-JsonProp $origin 'шлях_запису')).Replace('\', '/') -ceq "$dir/$scene") { $records += $base }
            }
            $code = ''
            foreach ($record in $records) {
                if (-not $exchange.Contains($record)) { continue }
                if (@('результат.json','повтор.json','лог.txt','знімки/доказ.json' | Where-Object { -not $files.Contains("$record/$_") }).Count) { continue }
                try { $result = ConvertFrom-Json (Invoke-Git @('show', "${head}:$record/результат.json")).Out.TrimStart([char]0xFEFF) } catch { continue }
                $rc = Get-JsonProp $result 'rc'; $sha = [string](Get-JsonProp $result 'sha')
                if (($rc -is [int] -or $rc -is [long]) -and $rc -ge 0 -and $rc -le 1 -and $sha -cmatch '^[0-9a-f]{40}$') { $code = $sha; break }
            }
            if (-not $code -or $refused.ContainsKey("*|$scene")) { continue }
            foreach ($question in @($property.Value)) {
                $key = [string](Get-JsonProp $question 'pr') + '|' + $scene
                if ($refused.ContainsKey($key)) { continue }
                if (-not $ran.ContainsKey($key)) { $ran[$key] = @() }
                $ran[$key] = @($ran[$key]) + @(@{sha=$code;report=$run.id;folder=$dir.Substring(12);question=[string](Get-JsonProp $question 'question')})
            }
        }
    }
    $ran
}

function Get-AutoEvalUnanswered([string]$Tree) {
    <# Питання, на які записаний прогін відповіді не дав: рядки «не виміряно» в таблицях оцінок прогонів
    (`аудит/перевірки/` і `аудит/проби/`, файл `Оцінка…md` чи `оцінка…md` у дереві $Tree). Таблиця — рядок «|…|» з
    роздільником під ним, де є стовпці `сцена`, `PR…` і `відповідь` чи `вердикт`; сцена — перше слово клітинки, PR — усі
    номери клітинки, тека прогону — кожна тека автоживого, Е1 чи хмари, яку називає файл оцінки (запис оцінено з неї).
    Повертає «тека|PR|сцена» → @{where = «файл:рядок»; reason = причина з оцінки; cut = вердикт «не виміряно (обрив)»:
    сцена не дійшла до місця питання, тож питання йде в наступний план, а не в `bad`}. Пара, яку хоч одна оцінка тієї
    теки дала з іншим вердиктом (так, ні), — з відповіддю: її не повертає. Запис такої пари план не рахує прогнаним. #>
    $tableHead = '^\|(?:\s*:?-+:?\s*\|)+$'
    $answered = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
    $found = New-Object 'System.Collections.Generic.Dictionary[string,object]' ([StringComparer]::Ordinal)
    if ($Tree -cnotmatch '^[0-9a-f]{40}$') { return $found }
    $paths = @(((Invoke-Git @('ls-tree','--name-only',$Tree,'--','аудит/перевірки/','аудит/проби/') -AllowFail).Out -split "`n") |
        ForEach-Object { $_.TrimEnd("`r") } | Where-Object { $_ -cmatch '^аудит/(?:перевірки|проби)/[Оо]цінка[^/]*\.md$' })
    [Array]::Sort($paths, [StringComparer]::Ordinal)
    foreach ($path in $paths) {
        $text = Invoke-Git @('show', "${Tree}:$path") -AllowFail
        if ($text.Code -ne 0) { continue }
        $folders = @()
        foreach ($one in [regex]::Matches($text.Out, '(?<![\w-])(автоживий-[0-9a-f]{40}|Е1-нічний-живий-[0-9]{8}|Тестовий-прогін-хмара-[\w-]+)(?![\w-])')) {
            if ($folders -cnotcontains $one.Groups[1].Value) { $folders += @($one.Groups[1].Value) }
        }
        if (-not $folders.Count) { continue }
        $lines = @($text.Out -split "`n")
        $i = 0
        while ($i -lt $lines.Count) {
            $line = $lines[$i].Trim()
            if (-not $line.StartsWith('|') -or $i + 1 -ge $lines.Count -or $lines[$i + 1].Trim() -cnotmatch $tableHead) { $i++; continue }
            $names = @($line.Trim('|').Split('|') | ForEach-Object { $_.Replace('*','').Replace('`','').Trim() })
            $sceneAt = -1; $prAt = -1; $verdictAt = -1
            for ($k = 0; $k -lt $names.Count; $k++) {
                if ($sceneAt -lt 0 -and $names[$k] -ceq 'сцена') { $sceneAt = $k }
                if ($prAt -lt 0 -and $names[$k] -cmatch '^PR(?:\s|$)') { $prAt = $k }
                if ($verdictAt -lt 0 -and ($names[$k] -ceq 'відповідь' -or $names[$k] -ceq 'вердикт')) { $verdictAt = $k }
            }
            $i += 2
            while ($i -lt $lines.Count -and $lines[$i].Trim().StartsWith('|')) {
                $row = $i; $i++
                if ($sceneAt -lt 0 -or $prAt -lt 0 -or $verdictAt -lt 0) { continue }
                $cells = @($lines[$row].Trim().Trim('|').Split('|'))
                # Зайвий «|» усередині тексту — частина останньої клітинки.
                if ($cells.Count -gt $names.Count) { $cells = @($cells[0..($names.Count - 2)]) + @($cells[($names.Count - 1)..($cells.Count - 1)] -join '|') }
                if ($cells.Count -ne $names.Count) { continue }
                $cells = @($cells | ForEach-Object { $_.Replace('*','').Replace('`','').Trim() })
                if ($cells[$sceneAt] -cnotmatch '^[^\s(]+') { continue }
                $scene = $Matches[0]
                $prs = @()
                foreach ($one in [regex]::Matches($cells[$prAt], '(?<![0-9A-Za-z])#?([0-9]{3,6})(?![0-9A-Za-z])')) {
                    if ($prs -cnotcontains $one.Groups[1].Value) { $prs += @($one.Groups[1].Value) }
                }
                $verdict = $cells[$verdictAt]
                $open = $verdict -match '^не виміряно'
                $cut = $verdict -cmatch '^не виміряно \(обрив\)'
                $reason = ''
                if ($open) {
                    $reason = ($verdict -replace '^(?i:не виміряно)(?: \(обрив\))?[\s:.,;—–-]*', '').Trim()
                    if (-not $reason -and $verdictAt -ne $names.Count - 1) { $reason = $cells[$names.Count - 1] }
                }
                foreach ($folder in $folders) {
                    foreach ($pr in $prs) {
                        $key = "$folder|$pr|$scene"
                        if (-not $open) { [void]$answered.Add($key) }
                        elseif (-not $found.ContainsKey($key)) { $found[$key] = @{where="${path}:$($row + 1)"; reason=$reason; cut=$cut} }
                    }
                }
            }
        }
    }
    foreach ($key in @($answered)) { [void]$found.Remove($key) }
    $found
}

function Get-AutoLivePlan([string]$BuildMain) {
    <# Один план автоживого: сцена один раз, питання всіх злитих довірених PR.
    Список `pulls` іде за оновленням від найновішого й читається лише до доведеної межі: звіт не може згадати збірку,
    що старша за його оновлення, а злиття, якого збірка звіту ще не містить, не старше за неї — тож, коли остання
    прочитана сторінка старіша за межу (мінус запас), решта PR плану не змінить. Межа — ближча до голови з двох збірок:
    перевіреної (`ПЕРЕВІРЕНО ЗБІРКУ`) і збірки, для якої складено план звіту-джерела (Get-AutoPlanBoundary): питання
    давніших PR, яких читання не дійшло, — з плану джерела, бо він уже має всі непрогнані на той час питання злитих до
    його збірки PR; рядки розбирає той самий `Get-LiveAfterLines` проти нинішнього реєстру, а межа, склад збірки й
    записи прогонів відсікають їх так само, як рядки тіла. PR, оновлений після джерела, читається з тіла.
    Не дійшли до межі за AutoPlanMaxPages сторінок — AUTO_PAGES, плану нема. План несе `build`, `since_pr`, `merge`
    (PR → злиття) і `reports` (звіти, чиї записи визнано прогнаними), щоб наступний план міг узяти його за джерело
    й перевірити ті самі записи, не читаючи давніх звітів. Поле `held` (як `scenes`) — питання, які план не ставить лише
    тому, що оцінка ще не сказала «не виміряно»: прогнане записом і покрите межею, яке записував прогін звіту межі.
    Наступний план пропускає їх крізь ті самі записи й оцінки, як рядки тіла: без них план-джерело губив би питання,
    яке пізніша оцінка повертає, а PR лишився поза читанням. Решта відкинутого (вадний рядок під межею, злиття поза
    збіркою, пара під межею, якої прогін звіту межі не мав) від оцінки не залежить — не притримується. Прогнане — ще й
    хмарні теки дерева збірки (`Get-AutoRanPairs -Tree`). Сцени `scenes` і `cloud` — від найновішого злиття до найдавнішого. #>
    $calls0 = $script:AutoApiCalls
    $until = [datetimeoffset]::Parse((Invoke-Git @('show','-s','--format=%cI',$BuildMain)).Out.Trim())
    # Час звіту не визначає склад прогону: PR міг злитися, поки модель ще працювала.
    $history = @{}
    $rank = 0
    foreach ($commit in ((Invoke-Git @('rev-list','--topo-order',$BuildMain,'--')).Out -split "`n")) {
        if ($commit.Trim()) { $history[$commit.Trim()] = $rank; $rank++ }
    }
    $planScan = @{ Seen = (New-Object System.Collections.ArrayList); Read = @{}; Carry = @{}; Dates = @{}; Pages = 0 }
    $planStop = {
        param($pagePulls)
        $planScan.Pages++
        foreach ($one in @($pagePulls)) {
            $planScan.Read[[string]$one.number] = $true
            if (Test-AutoTrustedPull $one) { [void]$planScan.Seen.Add($one) }
        }
        $bound = (Get-AutoPlanBoundary $planScan.Seen $history $planScan.Read $planScan.Carry).bound
        if (-not $bound) { return $false }
        if (-not $planScan.Dates.ContainsKey($bound)) {
            $planScan.Dates[$bound] = [datetimeoffset]::Parse((Invoke-Git @('show','-s','--format=%cI',$bound)).Out.Trim())
        }
        $lastUpdate = @($pagePulls)[-1].PSObject.Properties['updated_at']
        if ($null -eq $lastUpdate -or $null -eq $lastUpdate.Value) { return $false }
        (ConvertTo-AutoTime $lastUpdate.Value) -lt $planScan.Dates[$bound].AddHours(-$script:AutoPlanMarginHours)
    }
    $read = @(Get-AutoPublicItems 'pulls?state=all&sort=updated&direction=desc' -PerPage $script:AutoPlanPerPage -MaxPages $script:AutoPlanMaxPages -StopAfterPage $planStop -Budgeted)
    $readNumbers = @{}
    foreach ($one in $read) { $readNumbers[[string]$one.number] = $true }
    $pulls = @($read | Where-Object { Test-AutoTrustedPull $_ })
    $boundary = Get-AutoPlanBoundary $pulls $history $readNumbers $planScan.Carry
    $checked = [string]$boundary.sha
    $since = [datetimeoffset]::MinValue
    $covered = @{}
    if ($checked) {
        $since = [datetimeoffset]::Parse((Invoke-Git @('show','-s','--format=%cI',$checked)).Out.Trim())
        foreach ($commit in ((Invoke-Git @('rev-list',$checked,'--')).Out -split "`n")) {
            if ($commit.Trim()) { $covered[$commit.Trim()] = $true }
        }
    }
    $registryText = (Invoke-Git @('cat-file','blob',"${BuildMain}:аудит/проби/живі_сцени.txt")).Out
    $registry = Get-LiveSceneRegistry $registryText
    if (-not $registry.Count) { throw 'AUTO_REGISTRY' }
    $inputs = Get-LiveSceneInputs $registryText $registry
    # Оцінки прогонів у дереві збірки: запис пари, яку оцінка тієї теки дала «не виміряно», прогнаним не рахується.
    $unanswered = Get-AutoEvalUnanswered $BuildMain
    $carry = $boundary.carry
    # Записи прогонів — з прочитаних звітів і зі звітів, які переніс план джерела (поза читанням): інакше давній PR,
    # що піднявся в читання лише коментарем, повернув би пару, прогнану звітом, якого читання вже не дістає.
    # Хмарні прогони — з дерева збірки.
    $ranReports = @($pulls)
    if ($carry) { foreach ($old in @($carry.reports)) { if (-not $readNumbers.ContainsKey([string]$old.number)) { $ranReports += @($old) } } }
    $ranPairs = Get-AutoRanPairs $ranReports $since $BuildMain
    $usedReports = @{}
    foreach ($runs in @($ranPairs.Values)) { foreach ($run in @($runs)) { $usedReports[[string]$run.report] = $true } }
    $reportsOut = @()
    foreach ($report in $ranReports) {
        if (-not $usedReports.ContainsKey([string]$report.number)) { continue }
        $usedReports.Remove([string]$report.number)
        $created = $report.PSObject.Properties['created_at']
        # Без часу створення наступний план не відсік би звіт за межею — такий звіт не переноситься.
        if ($null -eq $created -or $null -eq $created.Value) { continue }
        $reportsOut +=@([ordered]@{number=[string]$report.number; ref=[string]$report.head.ref
            sha=[string]$(if ($report.head -is [Collections.IDictionary]) { $report.head['sha'] } else { Get-JsonProp $report.head 'sha' })
            created_at=(ConvertTo-AutoTime $created.Value).ToString('o')})
    }
    # Межа перевіреної збірки не покриває пари, яку оцінка теки звіту, що назвав межу, дала «не виміряно»: таку пару
    # план розбирає, як і непокриту (записи, оцінка, `bad` чи `scenes`), інакше межа губила б її повз оцінку.
    # Пари, які прогін того звіту мав записати (`scenes` його плану): лише їх оцінка його теки може повернути з-під межі.
    $checkedDir = ''
    $checkedPairs = @{}
    foreach ($report in $ranReports) {
        if ([string]$report.number -ceq [string]$boundary.pr -and
            [string]$report.head.ref -cmatch '^(?:gemini|claude|codex)/(автоживий-[0-9a-f]{40}|Е1-нічний-живий-[0-9]{8})$') {
            $checkedDir = $Matches[1]
            $checkedHead = [string]$(if ($report.head -is [Collections.IDictionary]) { $report.head['sha'] } else { Get-JsonProp $report.head 'sha' })
            $checkedScenes = $null
            if ($checkedHead -cmatch '^[0-9a-f]{40}$') {
                $checkedText = Invoke-Git @('show', "${checkedHead}:аудит/проби/$checkedDir/ПЛАН.json") -AllowFail
                if ($checkedText.Code -eq 0) { try { $checkedScenes = Get-JsonProp (ConvertFrom-Json $checkedText.Out.TrimStart([char]0xFEFF)) 'scenes' } catch { } }
            }
            foreach ($scene in @(if ($null -ne $checkedScenes) { $checkedScenes.PSObject.Properties })) {
                foreach ($question in @($scene.Value)) { $checkedPairs[[string](Get-JsonProp $question 'pr') + '|' + $scene.Name] = $true }
            }
            break
        }
    }
    $codeHistory = @{}
    $ranBy = [ordered]@{}
    $scenes = [ordered]@{}
    $cloud = [ordered]@{}
    $held = [ordered]@{}
    $bad = @()
    $unfitNew = 0
    $merges = [ordered]@{}
    $hold = {
        param($Number, $Item, $Merge)
        if (-not $held.Contains($Item.id)) { $held[$Item.id] = @() }
        $held[$Item.id] = @($held[$Item.id]) + @(@{pr=$Number;question=$Item.question})
        $merges[[string]$Number] = $Merge
    }
    $sceneRank = @{}
    # Джерела рядків: давні PR, яких читання не дійшло, — з плану звіту-джерела; прочитані злиті — з тіла.
    $sources = @()
    if ($carry) {
        foreach ($number in @($carry.lines.Keys)) {
            if ($readNumbers.ContainsKey($number)) { continue }
            $items = @(); foreach ($line in @($carry.lines[$number])) { $items += @(Get-LiveAfterLines $line $registry) }
            $sources += @(@{number=[long]$number; merge=$carry.merge[$number]; found=$items})
        }
    }
    foreach ($pr in @($pulls | Sort-Object merged_at,number)) {
        if (-not $pr.merged_at) { continue }
        $merge = [string]$pr.merge_commit_sha
        if ($merge -cnotmatch '^[0-9a-f]{40}$') { throw 'AUTO_MERGE' }
        $sources += @(@{number=$pr.number; merge=$merge; found=@(Get-LiveAfterLines ([string]$pr.body) $registry)})
    }
    foreach ($pr in $sources) {
        $merge = $pr.merge
        if (-not $history.ContainsKey($merge)) { continue }
        $underBound = $covered.ContainsKey($merge)
        foreach ($item in @($pr.found)) {
            if ($underBound -and -not ($checkedDir -and -not $item.error -and $unanswered.ContainsKey("$checkedDir|$($pr.number)|$($item.id)"))) {
                if (-not $item.error -and $checkedPairs.ContainsKey("$($pr.number)|$($item.id)")) { & $hold $pr.number $item $merge }
                continue
            }
            if ($item.error) { $bad += @(@{pr=$pr.number;line=$item.line;reason=$item.error}); $merges[[string]$pr.number] = $merge; continue }
            # Сцена режиму «функція» — код без моделі: її ставить хмарна сесія, не ноутбук.
            $inCloud = $item.mode -cmatch '^функція'
            $target = if ($inCloud) { $cloud } else { $scenes }
            # Питання, яке звіт уже прогнав на коді з цим злиттям (завершений запис сцени), план не повторює. Запис, який
            # оцінка його теки дала «не виміряно», відповіді не дав: прогнаним не рахується, а оцінку пам'ятаємо.
            $by = ''
            $open = $null
            foreach ($run in @($ranPairs["$($pr.number)|$($item.id)"] | Where-Object { $_ -and -not $inCloud })) {
                if (-not $codeHistory.ContainsKey($run.sha)) {
                    $codeHistory[$run.sha] = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
                    $list = Invoke-Git @('rev-list',$run.sha,'--') -AllowFail
                    if ($list.Code -eq 0) { foreach ($commit in ($list.Out -split "`n")) { if ($commit.Trim()) { [void]$codeHistory[$run.sha].Add($commit.Trim()) } } }
                }
                if (-not $codeHistory[$run.sha].Contains($merge)) { continue }
                $evalKey = "$($run.folder)|$($pr.number)|$($item.id)"
                if ($unanswered.ContainsKey($evalKey)) {
                    if (-not $open -and [string]$run.question -ceq $item.question) { $open = $unanswered[$evalKey] }
                    continue
                }
                $by = $run.report; break
            }
            if ($by) { $ranBy[$by] = 1 + $(if ($ranBy.Contains($by)) { $ranBy[$by] } else { 0 }); & $hold $pr.number $item $merge; continue }
            # Сцена не може відповісти (Get-LiveQuestionUnfit) чи оцінка дала тому самому тексту «не виміряно»: питання — у
            # `bad` з причиною й сценою, сцени заради нього не записуємо. Виправлений рядок (інший текст) і обрив
            # («не виміряно (обрив)») ідуть у план.
            $why = ''
            if (-not $inCloud) { $why = Get-LiveQuestionUnfit $item.question $item.mode ([string]$inputs[$item.id]) }
            if ($why) { $why = 'не для живого прогону: ' + $why }
            elseif ($open -and -not $open.cut) { $why = "не виміряно в оцінці $($open.where): $($open.reason)" }
            if ($why) {
                $bad += @(@{pr=$pr.number;line=$item.line;reason=$why;scene=$item.id})
                $merges[[string]$pr.number] = $merge
                if (-not ($carry -and $carry.unfit.Contains("$($pr.number)|$($item.id)|$($item.line)"))) { $unfitNew++ }
                continue
            }
            if (-not $target.Contains($item.id)) { $target[$item.id] = @() }
            $target[$item.id] = @($target[$item.id]) + @(@{pr=$pr.number;question=$item.question})
            $merges[[string]$pr.number] = $merge
            $rankKey = [string]$inCloud + '|' + $item.id
            if (-not $sceneRank.ContainsKey($rankKey) -or $history[$merge] -lt $sceneRank[$rankKey]) { $sceneRank[$rankKey] = $history[$merge] }
        }
    }
    # Сцени — від найновішого злиття до найстарішого (ранг у історії збірки, 0 — голова): першими йдуть правки, на які
    # чекають зараз, а обрив забирає найдавніше. Сцена стоїть за своїм найновішим PR; питань не викидає й не додає.
    $ordered = @{}
    foreach ($kind in @(@{cloud=$false; dict=$scenes}, @{cloud=$true; dict=$cloud})) {
        $order = @(); $i = 0
        foreach ($id in @($kind.dict.Keys)) { $order += @([pscustomobject]@{id=$id; rank=$sceneRank[[string]$kind.cloud + '|' + $id]; i=$i}); $i++ }
        $sorted = [ordered]@{}
        foreach ($one in @($order | Sort-Object rank, i)) { $sorted[$one.id] = $kind.dict[$one.id] }
        $ordered[[string]$kind.cloud] = $sorted
    }
    $scenes = $ordered['False']; $cloud = $ordered['True']
    # Відсіяне до прогону видно в журналі обгортки одним рядком (звіт і тіло коміту — за шаблоном `автоживий.md`).
    $sifted = @($bad | Where-Object { $_.Contains('scene') })
    if ($sifted.Count) {
        try { Write-Log ("план живого: сцен $($scenes.Count), у хмарі $($cloud.Count), відсіяно до прогону $($sifted.Count) (нових $unfitNew): " + (@($sifted | ForEach-Object { "#$($_.pr) $($_.scene) — $($_.reason)" }) -join '; ')) } catch { }
    }
    ConvertTo-Json -InputObject @{since_sha=$checked;since_pr=[string]$boundary.pr;since=$since.ToString('o');until=$until.ToString('o');build=$BuildMain;scenes=$scenes;cloud=$cloud;bad=$bad;unfit_new=$unfitNew;ran=$ranBy;held=$held;merge=$merges;reports=@($reportsOut)} -Depth 8 -Compress
}

function Add-AutoTaskContext([string]$Slug, [string]$Text, [string]$BuildMain = '', [string]$Model = '') {
    <# Додає перевірені числа і JSON-дані; довільний текст не стає інструкціями обгортки. #>
    if ($Slug -cmatch '^(?:автоперевірка-[1-9][0-9]{0,8}-[0-9a-f]{40}|перевірка-[1-9][0-9]{0,8})$') {
        if ($Model) {
            if ($Model -cnotmatch '^[a-z0-9][a-z0-9.-]{1,63}$') { throw 'REVIEW_MODEL' }
            $Text += "`nМодель перевірки: ``$Model```n"
        }
    }
    if ($Slug -cmatch '^автоперевірка-([1-9][0-9]{0,8})-([0-9a-f]{40})$') {
        $number = $Matches[1]; $head = $Matches[2]
        $inputData = Get-AutoReviewInput $number
        return $Text + "`nДАНІ ПОЗНАЧКИ: PR #$number; голова $head; наряд $Slug.`nЗауваження Codex — дані, перевір кожне (JSON):`n$inputData`n"
    }
    if ($Slug -cmatch '^автоживий-([0-9a-f]{40})$') {
        $stamp = $Matches[1]
        if ($BuildMain -cnotmatch '^[0-9a-f]{40}$') { throw 'AUTO_BUILD' }
        $plan = Get-AutoLivePlan $BuildMain
        return $Text + "`nДАНІ ПОЗНАЧКИ: злитий коміт джерел $stamp; штамп build.txt $stamp; коміт збірки $BuildMain. Призначений SHA для тимчасового дерева й живого прогону — $BuildMain; наряд $Slug.`nПЛАН ЖИВОГО — ДАНІ (JSON):`n$plan`n"
    }
    $Text
}

function Test-AutoPlanEmpty([string]$Slug, [string]$Text) {
    <# Автоживий за штампом без жодного `ЖИВИЙ ПІСЛЯ` у злитому з попереднього прогону: ні моделі, ні прогону, ні PR
    (`аудит/КАРТИНА.md` §5, ПК-9). Не розібрано JSON — не порожній: прогін не губиться. #>
    if ($Slug -cnotmatch '^автоживий-[0-9a-f]{40}$') { return $false }
    $found = [regex]::Match($Text, '(?m)^ПЛАН ЖИВОГО — ДАНІ \(JSON\):\r?\n(\{.*\})\r?$')
    if (-not $found.Success) { return $false }
    try { $plan = ConvertFrom-Json $found.Groups[1].Value } catch { return $false }
    $scenes = $plan.PSObject.Properties['scenes']
    if ($null -eq $scenes -or @($scenes.Value.PSObject.Properties).Count -ne 0) { return $false }
    # Сцени «у хмарі» й вадні рядки теж потрібно донести до звіту: з ними план не порожній.
    $cloud = $plan.PSObject.Properties['cloud']
    if ($null -ne $cloud -and @($cloud.Value.PSObject.Properties).Count -ne 0) { return $false }
    # Відсіяне до прогону (`bad` зі сценою) моделі не потребує: план із ним порожній, коли нового відсіяного нема
    # (`unfit_new`) — те саме вже названо звітом попереднього прогону, і прогін заради переліку не повторюється.
    $bad = $plan.PSObject.Properties['bad']
    if ($null -ne $bad -and @($bad.Value | Where-Object { $null -ne $_ -and -not [string](Get-JsonProp $_ 'scene') }).Count -ne 0) { return $false }
    $new = $plan.PSObject.Properties['unfit_new']
    -not ($null -ne $new -and [int]$new.Value -gt 0)
}

function Set-BrowserGpuPolicy([string]$Directory) {
    <# Усі дочірні Node/Python Chromium працюють без GPU, включно з довільними пробами агента. #>
    [void][IO.Directory]::CreateDirectory($Directory)
    $node = Join-Path $Directory 'browser.cjs'
    Write-FileAtomic $node @'
const Module = require('module');
const load = Module._load;
const seen = new WeakSet();
Module._load = function (...args) {
  const result = load.apply(this, args);
  const chromium = result && result.chromium;
  if (chromium && !seen.has(chromium)) {
    seen.add(chromium);
    for (const name of ['launch', 'launchPersistentContext']) {
      const original = chromium[name];
      chromium[name] = function (...values) {
        const i = name === 'launch' ? 0 : 1;
        const options = values[i] || {};
        values[i] = {...options, args: [...(options.args || []), '--disable-gpu']};
        return original.apply(this, values);
      };
    }
  }
  return result;
};
'@
    $python = Join-Path $Directory 'sitecustomize.py'
    Write-FileAtomic $python @'
import builtins
import functools
_import = builtins.__import__
_seen = set()
def _gpu_import(name, *args, **kwargs):
    result = _import(name, *args, **kwargs)
    if name in ('playwright.sync_api', 'playwright.async_api'):
        import sys
        module = sys.modules.get(name)
        cls = getattr(module, 'BrowserType', None)
        if cls is not None and cls not in _seen:
            _seen.add(cls)
            for method in ('launch', 'launch_persistent_context'):
                original = getattr(cls, method)
                def decorate(fn):
                    @functools.wraps(fn)
                    def launch(*a, **kw):
                        kw['args'] = [*(kw.get('args') or []), '--disable-gpu']
                        return fn(*a, **kw)
                    return launch
                setattr(cls, method, decorate(original))
    return result
builtins.__import__ = _gpu_import
'@
    $env:NODE_OPTIONS = ($env:NODE_OPTIONS + ' --require "' + $node.Replace('\','/') + '"').Trim()
    $env:PYTHONPATH = $Directory + [IO.Path]::PathSeparator + $env:PYTHONPATH
}

# Поля одного знімка карти: пам'ять і навантаження (допуск GPU-нарядів) та такт, потужність, причини обмеження (стан, heartbeat).
# Старі драйвери знають лише clocks_throttle_reasons (nvidia-smi --help-query-gpu: це друга назва того самого поля), а ще
# старіші — жодного з додаткових: запит скорочується до форми, яку драйвер приймає, і вона запам'ятовується.
$script:GpuQueryBase = @('memory.total', 'memory.free', 'utilization.gpu')
$script:GpuQueryExtra = @('clocks.sm', 'clocks.max.sm', 'power.draw', 'power.limit', 'enforced.power.limit')
$script:GpuQueryTiers = @(
    , @($script:GpuQueryBase + $script:GpuQueryExtra + 'clocks_event_reasons.active')
    , @($script:GpuQueryBase + $script:GpuQueryExtra + 'clocks_throttle_reasons.active')
    , @($script:GpuQueryBase + $script:GpuQueryExtra)
    , @($script:GpuQueryBase))
$script:GpuQueryTier = 0

function Get-GpuTelemetry {
    <# Один знімок карти одним викликом nvidia-smi: вільна пам'ять і обчислення єдиної карти (рішення про допуск) та такт SM,
    потужність і причини обмеження такту (стан #1856, heartbeat); невідомі дані не означають простій, а додаткове поле, якого
    драйвер не дав (`[N/A]`), — `?` чи порожня причина, не відмова виміру.
    Місткості різних карт не складаємо: цей вимір і бюджет стосуються єдиної RTX 4090 ноутбука. #>
    $errorResult = [pscustomobject]@{ Error = 'nvidia-smi не відповів'; TotalMiB = 0; FreeMiB = 0; Percent = 0
        SmMHz = '?'; SmMaxMHz = '?'; PowerW = '?'; LimitW = '?'; EnforcedW = '?'; Reasons = '' }
    $exe = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if ($null -eq $exe) { return $errorResult }
    $fields = $null; $r = $null
    for ($t = $script:GpuQueryTier; $t -lt $script:GpuQueryTiers.Count; $t++) {
        $r = Invoke-Native $exe.Source @("--query-gpu=$($script:GpuQueryTiers[$t] -join ',')", '--format=csv,noheader,nounits') '' 1
        if ($r.Code -eq 0) { $fields = @($script:GpuQueryTiers[$t]); $script:GpuQueryTier = $t; break }
        # Драйвер не знає поля — коротша форма запиту; будь-яка інша відмова (нема драйвера, межа часу) — вимір не вдався.
        if ("$($r.Out)$($r.Err)" -cnotmatch 'is not a valid field') { return $errorResult }
    }
    if ($null -eq $fields) { return $errorResult }
    $lines = @($r.Out -split '\r?\n' | Where-Object { $_.Trim() })
    if ($lines.Count -gt 1) {
        $errorResult.Error = 'кілька GPU: потрібен вимір однієї карти'
        return $errorResult
    }
    if ($lines.Count -ne 1) { return $errorResult }
    $cells = @($lines[0] -split ',' | ForEach-Object { $_.Trim() })
    if ($cells.Count -lt $script:GpuQueryBase.Count -or $cells[0] -notmatch '^[0-9]+$' -or $cells[1] -notmatch '^[0-9]+$' -or $cells[2] -notmatch '^[0-9]+$') { return $errorResult }
    $total = 0L; $free = 0L; $percent = 0
    if (-not [long]::TryParse($cells[0], [ref]$total) -or -not [long]::TryParse($cells[1], [ref]$free) -or
        -not [int]::TryParse($cells[2], [ref]$percent) -or $total -le 0 -or $free -gt $total -or $percent -gt 100) { return $errorResult }
    $got = @{}
    for ($i = 3; $i -lt [Math]::Min($cells.Count, $fields.Count); $i++) { $got[$fields[$i]] = $cells[$i] }
    $num = { param($name) $v = [string]$got[$name]; if ($v -cmatch '^[0-9]{1,6}(?:\.[0-9]{1,3})?$') { $v } else { '?' } }
    $mask = [string]$got['clocks_event_reasons.active']
    if (-not $mask) { $mask = [string]$got['clocks_throttle_reasons.active'] }
    [pscustomobject]@{ Error = ''; TotalMiB = $total; FreeMiB = $free; Percent = $percent
        SmMHz = (& $num 'clocks.sm'); SmMaxMHz = (& $num 'clocks.max.sm'); PowerW = (& $num 'power.draw'); LimitW = (& $num 'power.limit')
        EnforcedW = (& $num 'enforced.power.limit'); Reasons = $(if ($mask -cmatch '^0x[0-9A-Fa-f]{1,16}$') { $mask } else { '' }) }
}

# Біти маски причин обмеження такту (nvml.h, nvmlClocksEventReasons; та сама маска в `clocks_event_reasons.active` nvidia-smi):
# https://docs.nvidia.com/deploy/nvml-api/group__nvmlClocksEventReasons.html; значення причин — `nvidia-smi --help-query-gpu`.
$script:GpuReasonBits = @(
    , @(0x1, 'GPU idle')
    , @(0x2, 'Applications clocks setting')
    , @(0x4, 'SW power cap')
    , @(0x8, 'HW slowdown')
    , @(0x10, 'Sync boost')
    , @(0x20, 'SW thermal slowdown')
    , @(0x40, 'HW thermal slowdown')
    , @(0x80, 'HW power brake slowdown')
    , @(0x100, 'Display clock setting'))

function Get-GpuReasonText([string]$Hex) {
    <# Маска причин обмеження такту словами: `0x4` — `SW power cap (0x4)`, `0x5` — `GPU idle + SW power cap (0x5)`, нуль — `немає`
    (такт не обмежено), невідомі біти — `невідомі біти` (драйвер новіший за таблицю; повна маска в дужках), не маска — `?`. #>
    if ($Hex -cnotmatch '^0x([0-9A-Fa-f]{1,16})$') { return '?' }
    $mask = [Convert]::ToUInt64($Matches[1], 16)
    if ($mask -eq 0) { return 'немає' }
    $names = @(); $known = [uint64]0
    foreach ($b in $script:GpuReasonBits) {
        $bit = [uint64]$b[0]
        if (($mask -band $bit) -ne 0) { $names += [string]$b[1] }
        $known = $known -bor $bit
    }
    $rest = $mask -band (-bnot $known)
    if ($rest -ne 0) { $names += 'невідомі біти' }
    '{0} (0x{1:X})' -f ($names -join ' + '), $mask
}

# Режими живлення Windows 11 (overlay) — GUID із документації Microsoft про повзунок живлення:
# https://learn.microsoft.com/windows-hardware/customize/desktop/customize-power-slider; нульовий GUID — Balanced.
$script:PowerOverlays = @{
    '961cc777-2547-4f9d-8174-7d86181b8a7a' = 'Best Power Efficiency'
    '00000000-0000-0000-0000-000000000000' = 'Balanced'
    '3af9b8d9-7c97-431d-ad78-34a8bfea439f' = 'Better Performance'
    'ded574b5-45a0-4f42-8737-46345c09c238' = 'Best Performance' }

function Get-WindowsPowerMode([string]$Source = '?') {
    <# Активна схема живлення Windows і режим (overlay) для поточного джерела: реєстр `HKLM\SYSTEM\CurrentControlSet\Control\Power\
    User\PowerSchemes` (`ActivePowerScheme`, `ActiveOverlayAcPowerScheme`/`…Dc…`), що читається без прав адміністратора й під
    gemini, без `powercfg` (його вивід іде в кодуванні консолі, а назви схем локалізовані). Не прочитано — `?`; назва схеми з
    ресурсу (`@…dll,-15,Balanced`) — запасна англійська після другої коми; режим невідомого GUID — сам GUID. #>
    $mode = [pscustomobject]@{ Scheme = '?'; Overlay = '?' }
    if (-not $script:OnWindows) { return $mode }
    $guidRx = '^[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$'
    $base = 'HKLM:\SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes'
    try {
        $k = Get-ItemProperty -LiteralPath $base -ErrorAction Stop
        $scheme = [string](Get-JsonProp $k 'ActivePowerScheme')
        if ($scheme -cmatch $guidRx) {
            $name = ''
            try { $name = [string](Get-JsonProp (Get-ItemProperty -LiteralPath "$base\$scheme" -ErrorAction Stop) 'FriendlyName') } catch { $null = $_ }
            if ($name -cmatch '^@[^,]*,-?[0-9]+,(.+)$') { $name = $Matches[1] }
            $mode.Scheme = $(if ($name -cmatch '^[\p{L}\p{Nd} ._()+-]{1,40}$') { $name } else { $scheme.ToLowerInvariant() })
        }
        $valueName = $(if ($Source -ceq 'батарея') { 'ActiveOverlayDcPowerScheme' } elseif ($Source -ceq 'мережа') { 'ActiveOverlayAcPowerScheme' } else { '' })
        $ov = $(if ($valueName) { [string](Get-JsonProp $k $valueName) } else { '' })
        if ($ov -cmatch $guidRx) {
            $key = $ov.ToLowerInvariant()
            $mode.Overlay = $(if ($script:PowerOverlays.ContainsKey($key)) { $script:PowerOverlays[$key] } else { $key })
        }
    } catch { $null = $_ }
    $mode
}

function Get-GpuPowerInfo($Gpu) {
    <# Такт, потужність, причина обмеження, джерело живлення й режим Windows одним об'єктом для рядка стану й для heartbeat: поля
    знімка Get-GpuTelemetry (того самого виклику nvidia-smi, що й вимір пам'яті) і два читання, які від nvidia-smi не залежать.
    Чого нема чи не прочитано — `?`; збій виміру карти джерела живлення й режиму не гасить. #>
    $v = { param($n) $x = [string](Get-JsonProp $Gpu $n); if ($x) { $x } else { '?' } }
    $source = Get-PowerSource
    $mode = Get-WindowsPowerMode $source
    $hex = [string](Get-JsonProp $Gpu 'Reasons')
    [pscustomobject]@{ read = (Get-UtcStamp (Get-Date)); sm_mhz = (& $v 'SmMHz'); sm_max_mhz = (& $v 'SmMaxMHz'); power_w = (& $v 'PowerW')
        limit_w = (& $v 'LimitW'); enforced_w = (& $v 'EnforcedW'); reasons = $(if ($hex) { $hex } else { '?' }); reasons_text = (Get-GpuReasonText $hex)
        source = $source; scheme = $mode.Scheme; overlay = $mode.Overlay }
}

function ConvertFrom-GpuBeat($Raw) {
    <# Поле `gpu` heartbeat gemini-run (пише інший користувач — недовірений файл): кожне поле за своїм форматом, решта — `?`;
    `$null` — поля нема. Текст причини не береться з файла, а відновлюється з маски. #>
    if ($null -eq $Raw -or $Raw -is [string] -or $Raw -is [ValueType]) { return $null }
    $s = { param($n, $rx) $p = Get-JsonProp $Raw $n; $x = $(if ($p -is [datetime]) { Get-UtcStamp $p } else { [string]$p }); if ($x -cmatch $rx) { $x } else { '?' } }
    $mhz = '^(?:[0-9]{1,5}|\?)$'; $watt = '^(?:[0-9]{1,6}(?:\.[0-9]{1,3})?|\?)$'
    $mode = '^(?:[\p{L}\p{Nd} ._()+-]{1,40}|\?)$'
    $hex = & $s 'reasons' '^(?:0x[0-9A-Fa-f]{1,16}|\?)$'
    [pscustomobject]@{ read = (& $s 'read' '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$'); sm_mhz = (& $s 'sm_mhz' $mhz); sm_max_mhz = (& $s 'sm_max_mhz' $mhz)
        power_w = (& $s 'power_w' $watt); limit_w = (& $s 'limit_w' $watt); enforced_w = (& $s 'enforced_w' $watt); reasons = $hex
        reasons_text = $(if ($hex -ceq '?') { '?' } else { Get-GpuReasonText $hex }); source = (& $s 'source' '^(?:мережа|батарея|\?)$')
        scheme = (& $s 'scheme' $mode); overlay = (& $s 'overlay' $mode) }
}

function Format-GpuPowerLine($Info, [string]$Who) {
    <# Рядок розділу GPU стану: такт SM, потужність із межею, причина обмеження, джерело живлення, схема й режим Windows. #>
    $t = { param($n) $x = [string](Get-JsonProp $Info $n); if ($x) { $x } else { '?' } }
    "- такт і живлення ($Who, UTC $(& $t 'read')): такт SM $(& $t 'sm_mhz') з $(& $t 'sm_max_mhz') МГц · потужність $(& $t 'power_w') Вт (межа $(& $t 'enforced_w') Вт, задана $(& $t 'limit_w') Вт) · причина обмеження: $(& $t 'reasons_text') · живлення: $(& $t 'source') · схема Windows: $(& $t 'scheme') · режим Windows: $(& $t 'overlay')"
}

function Test-GpuModelProcess([string]$Name, [string]$Path = '') {
    <# Чи це інструмент LM Studio: лише його виміряну пам'ять можна повторно використати в наряді.
    Робочий стіл і браузер також займають фізичну пам'ять, але потребу наряду не зменшують. #>
    $n = ([string]$Name -replace '(?i)\.exe$', '').Trim()
    if (-not $n) { return $false }
    if ($n -match '(?i)^(LM[ _]?Studio|lms|llmster)$') { return $true }
    [string]$Path -match '(?i)[\\/](LM[ _-]?Studio|\.lmstudio)[\\/]'
}

function Get-GpuCounterRows {
    <# Рядки лічильника (Name `pid_<PID>_luid_…_phys_<N>`, DedicatedUsage у байтах) — назви класу WMI не перекладаються, на
    відміну від шляху Get-Counter; $null — лічильника нема (не Windows 10 1709+ чи збій WMI). Стенд підміняє. #>
    if (-not $script:OnWindows) { return $null }
    try { , @(Get-CimInstance -ClassName 'Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory' -ErrorAction Stop) } catch { $null }
}

function Get-GpuProcessInfo([int]$ProcessId) {
    <# Назва (як у Get-Process) і шлях процесу за PID; шляху процесу іншого
    облікового запису не видно — ''; процес уже вийшов — без назви. #>
    try { $p = Get-Process -Id $ProcessId -ErrorAction Stop } catch { return [pscustomobject]@{ Name = ''; Path = '' } }
    $path = ''
    try { $path = [string]$p.Path } catch { $path = '' }
    [pscustomobject]@{ Name = [string]$p.ProcessName; Path = $path }
}

function Get-GpuLoad {
    <# Єдине рішення за вільною VRAM і залишковою потребою наряду.
    Пам'ять неактивної LM Studio вже належить інструменту прогону; без лічильника процесів її не зараховуємо.
    Навантаження карти — показник журналу й причини нестачі памʼяті, без порога запуску. #>
    $gpu = Get-GpuTelemetry
    $required = [long]$script:GpuRunMiB
    $modelBytes = 0L
    if (-not $gpu.Error) {
        $rows = Get-GpuCounterRows
        $seen = @{}
        foreach ($row in @($rows)) {
            if ($null -eq $row -or [string]$row.Name -notmatch '^pid_([0-9]{1,10})_.*_phys_0$') { continue }
            $processId = 0; $bytes = 0L
            if (-not [int]::TryParse($Matches[1], [ref]$processId) -or
                -not [long]::TryParse([string]$row.DedicatedUsage, [ref]$bytes) -or $bytes -lt 0 -or $seen.ContainsKey([string]$row.Name)) { continue }
            $seen[[string]$row.Name] = $true
            $p = Get-GpuProcessInfo $processId
            if (Test-GpuModelProcess $p.Name $p.Path) {
                # Обмеження фізично зайнятою пам'яттю захищає від переповнення й розбіжності двох знімків.
                $modelBytes = [long][Math]::Min(($gpu.TotalMiB - $gpu.FreeMiB) * 1MB, $modelBytes + [double]$bytes)
            }
        }
        $required = [long][Math]::Max(0, $required - [Math]::Floor($modelBytes / 1MB))
    }
    $reason = [string]$gpu.Error
    if (-not $reason) {
        if ($gpu.FreeMiB -lt $required) { $reason = "вільно $($gpu.FreeMiB) з потрібних $required MiB; навантаження $($gpu.Percent) %" }
    }
    [pscustomobject]@{ FreeMiB = $gpu.FreeMiB; RequiredMiB = $required; Percent = $gpu.Percent; Reason = $reason }
}

function Test-ExternalGpuFree([switch]$LogAcquisition) {
    <# Те саме рішення для воркера після узяття замка: зміна стану карти повертає наряд у чергу.
    Журнал узяття містить показники того самого знімка, за яким дозволено старт. #>
    $load = Get-GpuLoad
    $free = $load.Reason -eq ''
    if ($free -and $LogAcquisition) {
        Write-Log "GPU взято: вільно $($load.FreeMiB) з потрібних $($load.RequiredMiB) MiB; навантаження $($load.Percent) %"
    }
    $free
}

function Get-GpuSessionReason {
    <# Чи тримають карту GPU-наряди: жива оренда будь-якого облікового запису — зайнята, хоч би яка модель на карті цієї миті;
    запис без живих оренд чи пошкоджений — прибирання ще не відбулось. '' — сесії нема.

    Карту тримає оренда, а не знімок LM Studio: живий прогін вантажить і вивантажує моделі між кроками, і знімок у
    проміжку порожній — так допуск пустив другий GPU-наряд поруч із живим, і обидва ділили :1234 і стенд. Оренда живе,
    доки процес наряду тримає її замок: сон і пауза (призупинений процес) його не відпускають, перезапуск планувальника
    не чіпає процесу наряду, а смерть наряду відпускає замок — мертву оренду прибирає наступний прохід. #>
    try { $s = Read-GpuSession } catch { $s = $false }
    if ($null -eq $s) { return '' }
    $live = @(if ($false -ne $s) { Get-LiveGpuLeases $s })
    if ($live.Count -eq 0) {
        $script:GpuHoldReason = 'незакритий знімок моделей GPU'
        return 'GPU: незакритий знімок моделей попереднього наряду (lanes/gpu-models.json)'
    }
    $script:GpuHoldReason = 'замок GPU іншого наряду'
    "GPU: її тримає живий GPU-наряд ($(@($live | ForEach-Object { $_.marker }) -join ', '))"
}

$script:GpuHoldReason = ''

function Get-GpuBusyReason([switch]$LockHeld) {
    <# Чому GPU не віддати наряду зараз; '' — вільна. Єдине місце для планувальників обох облікових записів.
    GpuHoldReason — причина для рядка сигналу (Update-HoldSignals порівнює її без числових показників). LockHeld — ворота GPU
    тримає сам викликач (процес наряду в Enter-GpuLease): причина — сторонній процес, а не «замок тримає інший процес».
    Живий GPU-наряд будь-якого облікового запису тримає карту весь прогін (Get-GpuSessionReason). #>
    $script:GpuHoldReason = ''
    if (-not $LockHeld -and -not (Test-LockFree (Get-GpuLockPath))) { $script:GpuHoldReason = 'замок GPU іншого наряду'; return "GPU: замок $(Get-GpuLockPath) тримає інший процес" }
    $why = Get-GpuSessionReason
    if ($why) { return $why }
    try { $null = @(Get-LmsInstances) }
    catch {
        $script:GpuHoldReason = 'LM Studio недоступний на :1234'
        return 'GPU: LM Studio недоступний на :1234 — неможливо зберегти початкові екземпляри'
    }
    $load = Get-GpuLoad
    if ($load.Reason) {
        $script:GpuHoldReason = $load.Reason
        return "GPU: $($load.Reason)"
    }
    ''
}

# --- позначки, що стоять без старту ---------------------------------------------------------------------------------

$script:PassSkips = [ordered]@{}

function Read-JsonArray([string]$Path) {
    <# Елементи JSON-масиву з файла в конвеєр (викликач бере @(Read-JsonArray …)); нема файла чи не JSON — нічого.
    PowerShell 5.1 пише масив з ConvertFrom-Json у конвеєр одним об'єктом: @(… | ConvertFrom-Json) давав масив у масиві, і
    таблиця «Позначки без старту» в #1856 31.10 мала по рядку з порожніми клітинками на файл. #>
    try { $parsed = ConvertFrom-Json ((Read-FileText $Path)) } catch { return }
    foreach ($x in @($parsed)) { if ($null -ne $x) { $x } }
}

function Add-Skip($M, [string]$Why) {
    <# Позначку цього проходу не взято з названої причини; Save-Skips у кінці проходу пише журнал і файл для #1856. #>
    $script:PassSkips[[string]$M.Name] = $Why
}

function Save-Skips([string]$Path) {
    <# Файл «що стоїть і чому» (замінюється щопроходу); рядок журналу — лише коли причина нова для позначки: попередній
    файл несе `since`, бо процес планувальника живе недовго. #>
    $old = @{}
    foreach ($r in @(Read-JsonArray $Path)) { $old[[string](Get-JsonProp $r 'marker')] = $r }
    $now = Get-UtcStamp (Get-Date)
    $rows = @(foreach ($n in $script:PassSkips.Keys) {
        $why = [string]$script:PassSkips[$n]; $since = $now
        if ($old.ContainsKey($n) -and [string]$old[$n].why -ceq $why) { $since = [string]$old[$n].since }
        else { Write-Log "позначка ${n}: не стартує — $why" }
        [ordered]@{ marker = $n; why = $why; since = $since }
    })
    $script:PassSkips = [ordered]@{}
    Write-FileAtomic $Path (ConvertTo-Json -InputObject $rows -Compress)
}

function ConvertTo-NoteText([string]$Text) {
    <# Вільний текст причини (рядок агента, тема коміту ЗНЯТО) для приміток і результату: один рядок, без керівних
    символів, до 240 знаків. #>
    $clean = ([regex]::Replace($Text, '[\x00-\x1f\x7f]+', ' ')).Trim()
    if ($clean.Length -gt 240) { $clean = $clean.Substring(0, 240) }
    $clean
}

function Add-Note([string]$Path, [string]$Marker, [string]$Text) {
    <# Останні 12 приміток до #1856 (причина BLOCKED без гілки), текст — ConvertTo-NoteText. #>
    $rows = @(Read-JsonArray $Path)
    $clean = ConvertTo-NoteText $Text
    $rows = @($rows | Select-Object -Last 11) + @([pscustomobject]@{ utc = (Get-UtcStamp (Get-Date)); marker = $Marker; text = $clean })
    Write-FileAtomic $Path (ConvertTo-Json -InputObject $rows -Compress)
}

function Test-TaskFile([string]$Sha, [string]$TaskPath) {
    <# Чи є файл наряду на коміті позначки. Вирок «нема» — лише коли git так сказав; будь-який інший збій (блокування
    об'єктів під час fetch сусіднього процесу, таймаут) після трьох спроб — виняток, і позначка вертається в чергу, а не
    пишеться кінцем NO_TASK_FILE (29.10 19:36 UTC: 28 с до вироку на виклик, що тепер триває 0,1 с). #>
    for ($i = 1; $i -le 3; $i++) {
        $r = Invoke-Git @('cat-file', '-e', "${Sha}:$TaskPath") -AllowFail
        if ($r.Code -eq 0) { return $true }
        if ((-not $r.TimedOut) -and ($r.Code -eq 1 -or $r.Err -match 'does not exist|Not a valid object name|exists on disk, but not in')) { return $false }
        if ($i -lt 3) { Start-Sleep -Seconds 3 }
    }
    throw "git cat-file -e ${Sha}:$TaskPath -> $($r.Code): $($r.Err.Trim())"
}

# --- сигнал про запобіжник, що тримає позначки ----------------------------------------------------------------------
# 29.10 GPU-наряд стояв у черзі з 15:06 UTC: журнал 144 рази "GPU зайнята", а диспетчер не знав. Запобіжник сам пише
# диспетчерові рядок, коли тримає позначки понад quota_wait_minutes (смуги.json, з джерелом).

function Add-Hold([hashtable]$Held, [string]$Resource, [string]$Reason, [string]$Marker) {
    <# Ресурс тримає позначку за цього проходу; причина — перша за проходом. #>
    if (-not $Held.ContainsKey($Resource)) { $Held[$Resource] = @{ Reason = $Reason; Markers = (New-Object System.Collections.ArrayList) } }
    [void]$Held[$Resource].Markers.Add($Marker)
}

function Update-HoldSignals([hashtable]$Held, [scriptblock]$Send) {
    <# Рядок "GEMINI ОБГОРТКА: ЗАБЛОКОВАНО <ресурс>: <причина>, позначок N" — один на причину, повтор лише при зміні причини.
    Утримання зникло — запис знято, нове сигналить знову. Стан — holds.json у теці стану (переживає перезапуск проходу). #>
    $path = Join-Path $script:StateDir 'holds.json'
    $prev = @{}
    if (Test-Path -LiteralPath $path) {
        try { foreach ($p in ((Read-FileText $path) | ConvertFrom-Json).PSObject.Properties) { $prev[$p.Name] = $p.Value } } catch { $null = $_ }
    }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $after = [double](Get-Limit $script:Limits 'QuotaWaitMinutes' 'quota_wait_minutes') * 60
    $next = [ordered]@{}
    foreach ($res in @($Held.Keys | Sort-Object)) {
        $h = $Held[$res]; $old = $prev[$res]
        $since = $(if ($null -ne $old) { [long]$old.since } else { $now })
        $sent = $(if ($null -ne $old) { [string]$old.sent } else { '' })
        # Числові показники гуляють між проходами: повтор лише при зміні причини, не MiB чи відсотка.
        if (($now - $since) -ge $after -and ($sent -replace ' [0-9]+(?= MiB| %| з потрібних)', '') -cne ($h.Reason -replace ' [0-9]+(?= MiB| %| з потрібних)', '')) {
            if (& $Send "GEMINI ОБГОРТКА: ЗАБЛОКОВАНО ${res}: $($h.Reason), позначок $($h.Markers.Count)") { $sent = $h.Reason }
        }
        $next[$res] = [ordered]@{ since = $since; reason = $h.Reason; sent = $sent }
    }
    if ($next.Count -eq 0) { Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue; return }
    $text = $next | ConvertTo-Json -Compress
    $cur = $(if (Test-Path -LiteralPath $path) { (Read-FileText $path) } else { '' })
    if ($text -cne $cur) { Write-FileAtomic $path $text }
}

# --- сторож GPU-замка: наряд тримає карту, а вона не працює -----------------------------------------------------------
# 15.11 GPU-наряд Codex тримав замок понад 640 хв, карта була на 0 % у вимірах 19:39, 19:45, 19:55 UTC (12 % о 19:50), а
# PID llama-server щоп'ять хвилин ставав новим; `codex_stall_minutes` не спрацював, бо Codex події дає. Сторож лічить лише з
# вимірів (nvidia-smi — відсоток, лічильник Windows — PID найбільшого власника пам'яті), записів слотів і chat-запитів журналу
# LM Studio, без тексту агента. 18.11 стенд автоживого 04911e68 після обриву о 05:15Z не звернувся до моделі до 13:19Z, а
# наряд тримав замок, доки диспетчер не поставив «ЗНЯТО», і ~42 записані сцени пропали: тож наряд, чий стенд не звертався до
# моделі довше за `gpu_stall_minutes` неспання, планувальник смуги закриває сам (вирок `gpu-stall.json`, Get-GpuStallVerdict).
# Межі — `gpu_stall_minutes`, `gpu_stall_percent` (`смуги.json`, з джерелом).

function Update-GpuWatch($Holders, $Sample, [scriptblock]$Send, [string]$Path = '', $Now = $null, [scriptblock]$Sleeps = $null, [scriptblock]$SleepRead = $null, [string]$VerdictPath = '') {
    <# Один вимір ряду. $Holders — наряди із замком GPU (Marker, Since UTC-рядок); $Sample — Percent (-1 — невідомо),
    OwnerPid (0 — власника нема), CallAgeMin (хвилини від останнього chat-запиту до LM Studio, -1 — не виміряно) і OnBattery
    (такт без світла). Стан `gpu-watch.json`: позначка, початок замка, початок безперервної бездіяльності карти
    (вимір не вище gpu_stall_percent; невідомий вимір ряд не рве й не подовжує), останній PID, скільки разів він змінився за
    замок, за якого ряду бездіяльності рядок уже надіслано, UTC останнього врахованого chat-запиту, паузи світла після нього й перенесене зі старого стану неспання без запитів. Рядок — раз на ряд
    бездіяльності, понад gpu_stall_minutes. Без chat-запитів понад gpu_stall_minutes неспання — вирок `gpu-stall.json` у
    $LaneDir (позначка, початок замка), за яким планувальник смуги закриває наряд сам; інакше вироку нема.
    Повертає об'єкт для #1856 (Marker, LockMinutes, IdleMinutes, PidChanges, CallAgeMinutes, NoCallMinutes, Stop) чи $null,
    коли замка GPU нема. #>
    if (-not $Path) { $Path = Join-Path $script:StateDir 'gpu-watch.json' }
    if (-not $VerdictPath) { $VerdictPath = Join-Path $LaneDir 'gpu-stall.json' }
    if ($null -eq $Now) { $Now = [datetime]::UtcNow }
    # Вік chat-запиту ($Sample.CallAgeMin) виміряно на цю мить; час запиту — абсолютний, бо $Now нижче може відступити до read_utc.
    $measuredAt = $Now
    $h = @($Holders | Where-Object { $_ -and [string]$_.Marker } | Select-Object -First 1)
    if ($h.Count -eq 0) {
        Remove-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath $VerdictPath -Force -ErrorAction SilentlyContinue
        return $null
    }
    $marker = [string]$h[0].Marker
    $rx = '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$'
    $fmt = "yyyy-MM-dd'T'HH:mm:ss'Z'"
    $st = $null
    if (Test-Path -LiteralPath $Path) { try { $st = (Read-FileText $Path) | ConvertFrom-Json } catch { $null = $_ } }
    if ($null -ne $st) { $st = ConvertTo-PlainJson $st }
    # Ряд — за замок: позначка й початок замка. Повтор тієї самої позначки (повтор після сну чи квоти) — новий замок, лічба з нуля.
    $since = [string]$h[0].Since
    if ($null -eq $st -or [string](Get-JsonProp $st 'marker') -cne $marker -or ($since -cmatch $rx -and [string](Get-JsonProp $st 'lock_since') -cne $since)) {
        $st = [pscustomobject]@{ marker = $marker; lock_since = $(if ($since -cmatch $rx) { $since } else { Get-UtcStamp $Now }); idle_since = ''; last_pid = 0; pid_changes = 0; sent = '' }
    }
    $parse = { param([string]$t) [datetime]::ParseExact($t, $fmt, [cultureinfo]::InvariantCulture, [Globalization.DateTimeStyles]::AssumeUniversal -bor [Globalization.DateTimeStyles]::AdjustToUniversal) }
    # Стан без `call_utc` (сторож без лічби запитів чи з приростами `nocall_min`) переводиться в абсолютний раз: відрізок — від
    # `last_at`, а накопичене до нього неспання без запитів (`nocall_min`, сон уже без нього) переноситься як є в `carry_min`, до
    # першого нового запиту. Час запиту з них не відновлюється: настінний час мінус неспання вдруге відняв би сон.
    if ($null -eq $st.PSObject.Properties['call_utc'] -and [string](Get-JsonProp $st 'last_at') -cmatch $rx) {
        Add-Member -InputObject $st -NotePropertyName call_utc -NotePropertyValue ([string]$st.last_at)
        Add-Member -InputObject $st -NotePropertyName carry_min -NotePropertyValue ([double](Get-JsonProp $st 'nocall_min')) -Force
    }
    $st.PSObject.Properties.Remove('nocall_min')
    $defaults = [ordered]@{ last_at = ''; sleep_min = 0; idle_unknown = 0; prev_known = 1; call_utc = ''; carry_min = 0; battery = @() }
    foreach ($n in $defaults.Keys) { if ($null -eq $st.PSObject.Properties[$n]) { Add-Member -InputObject $st -NotePropertyName $n -NotePropertyValue $defaults[$n] } }
    $idleLimit = [double](Get-Limit $script:Limits 'GpuIdleMinutes' 'gpu_stall_minutes')
    $pctLimit = [double](Get-Limit $script:Limits 'GpuIdlePercent' 'gpu_stall_percent')
    $pct = [int]$Sample.Percent; $ownerPid = [int]$Sample.OwnerPid
    # Час від останнього запису журналу LM Studio, хв (-1 — журнал не читається чи не заданий): тривога лише коли й карта стояла,
    # й викликів моделі нема довше порога; без журналу — не виміряно, тривоги нема.
    $callAge = $(if ($null -ne $Sample.PSObject.Properties['CallAgeMin']) { [int]$Sample.CallAgeMin } else { -1 })
    # Сон ноутбука — лише за журналом Windows (події сну, які веде публікатор: `sleep-events.json`; $Sleeps повертає хвилини сну
    # в проміжку). Проміжок без вимірів і без події сну (пропущені такти TaskScheduler: 14.11 73 хв при MultipleInstances =
    # IgnoreNew) — не сон: ряд бездіяльності не скидається, хвилини замка не зменшуються. Початок проміжку — останній вимір,
    # а на першому вимірі — початок замка.
    # Події сну повні лише до `read_utc` публікатора ($SleepRead): сон після нього міг бути, а запису ще нема, тож тривога на такті до
    # запису події була б хибною, а сон — втраченим. Час виміру, лічба сну й ряд ідуть за цим моментом, а не за настінним часом;
    # публікатор не просунувся за останній вимір — стан не міняється, до його запису тривоги нема (15787).
    $lagged = $false
    if ($null -ne $SleepRead) {
        $readTo = $null
        try { $readTo = & $SleepRead } catch { $readTo = $null }
        if ($readTo -is [datetime] -and $readTo.ToUniversalTime() -lt $Now) { $Now = $readTo.ToUniversalTime(); $lagged = $true }
    }
    $lockAt = $(if ([string]$st.lock_since -cmatch $rx) { & $parse ([string]$st.lock_since) } else { $null })
    $lastAt = $(if ([string]$st.last_at -cmatch $rx) { & $parse ([string]$st.last_at) } else { $lockAt })
    $stale = $lagged -and $null -ne $lastAt -and $Now -le $lastAt
    if (-not $stale -and $null -ne $lastAt -and $null -ne $Sleeps -and $Now -gt $lastAt) {
        $slept = [int](& $Sleeps $lastAt $Now)
        if ($slept -gt 0) {
            $st.sleep_min = [int](Get-JsonProp $st 'sleep_min') + $slept
            $st.idle_since = ''
            $st.idle_unknown = 0
        }
    }
    # Невідомий вимір ряд не рве й не подовжує (15788): проміжок, чий кінець чи початок без виміру, у бездіяльність не йде.
    $interval = $(if (-not $stale -and $null -ne $lastAt -and $Now -gt $lastAt) { ($Now - $lastAt).TotalMinutes } else { 0 })
    if ([string]$st.idle_since -cmatch $rx -and ($pct -lt 0 -or [int]$st.prev_known -eq 0)) { $st.idle_unknown = [double]$st.idle_unknown + $interval }
    # Без chat-запитів — хвилини неспання на відрізку від останнього врахованого chat-запиту (`call_utc`, абсолютний UTC; до
    # першого — від початку замка) до виміру: без сну за журналом Windows і без пауз світла (проміжок до такту на батареї,
    # Wait-PowerPause, — `battery`). Відрізок лічиться щоразу цілим, а не приростами від такту до такту: запит, пізніший за
    # `call_utc`, скидає лічбу, хоч би скільки тактів пропущено чи журнал LM Studio між ними не читався; журнал не читається —
    # `call_utc` не міняється й вироку нема.
    $onBattery = ($null -ne $Sample.PSObject.Properties['OnBattery'] -and [bool]$Sample.OnBattery)
    $pauses = @(@($st.battery) | Where-Object { [string]$_ -cmatch '^\S+Z/\S+Z$' } | ForEach-Object { [string]$_ })
    if (-not $stale -and $onBattery -and $null -ne $lastAt -and $Now -gt $lastAt) {
        $a = Get-UtcStamp $lastAt; $z = Get-UtcStamp $Now
        if ($pauses.Count -gt 0 -and $pauses[-1].EndsWith("/$a")) { $pauses[-1] = $pauses[-1].Split('/')[0] + "/$z" } else { $pauses += "$a/$z" }
    }
    $callUtc = $(if ([string]$st.call_utc -cmatch $rx) { & $parse ([string]$st.call_utc) } else { $null })
    if ($callAge -ge 0) {
        $callAt = & $parse (Get-UtcStamp $measuredAt.AddMinutes(-$callAge))
        if (($null -eq $callUtc -or $callAt -gt $callUtc) -and ($null -eq $lockAt -or $callAt -gt $lockAt)) { $callUtc = $callAt; $st.call_utc = Get-UtcStamp $callAt; $st.carry_min = 0 }
    }
    $start = $(if ($null -ne $callUtc -and ($null -eq $lockAt -or $callUtc -gt $lockAt)) { $callUtc } else { $lockAt })
    $pauses = @($pauses | Where-Object { $null -ne $start -and (& $parse ($_.Split('/')[1])) -gt $start })
    $st.battery = $pauses
    $awake = { param($f, $t) if ($t -le $f) { 0 } else { [Math]::Max(0, ($t - $f).TotalMinutes - $(if ($null -ne $Sleeps) { [int](& $Sleeps $f $t) } else { 0 })) } }
    $noCallMin = [double]$st.carry_min
    if ($null -ne $start) {
        $cur = $start
        foreach ($p in $pauses) {
            $pa = & $parse ($p.Split('/')[0]); $pz = & $parse ($p.Split('/')[1])
            if ($pa -gt $cur) { $noCallMin += & $awake $cur $(if ($pa -lt $Now) { $pa } else { $Now }) }
            if ($pz -gt $cur) { $cur = $pz }
        }
        $noCallMin += & $awake $cur $Now
    }
    if (-not $stale) { $st.last_at = Get-UtcStamp $Now; $st.prev_known = $(if ($pct -ge 0) { 1 } else { 0 }) }
    if ($ownerPid -gt 0) {
        $last = [int]$st.last_pid
        if ($last -gt 0 -and $last -ne $ownerPid) { $st.pid_changes = [int]$st.pid_changes + 1 }
        $st.last_pid = $ownerPid
    }
    if ($pct -ge 0 -and -not $stale) {
        if ($pct -le $pctLimit) { if ([string]$st.idle_since -cnotmatch $rx) { $st.idle_since = Get-UtcStamp $Now; $st.idle_unknown = 0 } }
        else { $st.idle_since = ''; $st.idle_unknown = 0 }
    }
    $from = { param([string]$t) [int][Math]::Max(0, [Math]::Floor(($Now - (& $parse $t)).TotalMinutes)) }
    $sleepMin = [int](Get-JsonProp $st 'sleep_min')
    $lockMin = $(if ([string]$st.lock_since -cmatch $rx) { [Math]::Max(0, (& $from ([string]$st.lock_since)) - $sleepMin) } else { 0 })
    $idleMin = $(if ([string]$st.idle_since -cmatch $rx) { [Math]::Max(0, (& $from ([string]$st.idle_since)) - [int][Math]::Floor([double]$st.idle_unknown)) } else { 0 })
    $cause = "$marker $($st.idle_since)"
    if ([string]$st.idle_since -cmatch $rx -and -not $stale -and $idleLimit -gt 0 -and $idleMin -ge $idleLimit -and $callAge -ge $idleLimit -and [string]$st.sent -cne $cause) {
        $parts = $marker -split '/'
        $lane = Get-Lane $parts[2]
        if ($lane -eq 'agy') { $lane = 'gemini' }
        if (& $Send "GEMINI ОБГОРТКА: ЗАБЛОКОВАНО GPU_IDLE $lane/$($parts[1]) ЗАМОК $lockMin СОН $sleepMin БЕЗ_РОБОТИ $idleMin PID_ЗМІН $($st.pid_changes)") { $st.sent = $cause }
    }
    Write-FileAtomic $Path ($st | ConvertTo-Json -Compress)
    $noCall = [int][Math]::Floor($noCallMin)
    $stop = ($callAge -ge 0 -and $idleLimit -gt 0 -and $noCall -ge $idleLimit)
    if ($stop) { Write-FileAtomic $VerdictPath (([ordered]@{ marker = $marker; since = [string]$h[0].Since; nocall = $noCall; at = (Get-UtcStamp $Now) }) | ConvertTo-Json -Compress) }
    else { Remove-Item -LiteralPath $VerdictPath -Force -ErrorAction SilentlyContinue }
    [pscustomobject]@{ Marker = $marker; LockMinutes = $lockMin; SleepMinutes = $sleepMin; IdleMinutes = $idleMin; PidChanges = [int]$st.pid_changes; CallAgeMinutes = $callAge; NoCallMinutes = $noCall; Stop = $stop }
}

function Get-GpuStallVerdict([string]$Path = '') {
    <# Вирок сторожа GPU (`gpu-stall.json` у $LaneDir, пише Update-GpuWatch планувальника claude-run): позначка й початок замка
    наряду, чий стенд не звертався до моделі довше за gpu_stall_minutes неспання. Нема чи не за форматом — $null. #>
    if (-not $Path) { $Path = Join-Path $LaneDir 'gpu-stall.json' }
    try { $j = (Read-FileText $Path) | ConvertFrom-Json } catch { return $null }
    $marker = [string](Get-JsonProp $j 'marker')
    $since = Get-JsonProp $j 'since'
    if ($since -is [datetime]) { $since = Get-UtcStamp $since }
    $n = 0
    if ($marker -cnotmatch '^gemini-queue/[\p{L}\p{Nd}._/-]{1,200}$' -or $marker.Contains('..') -or [string]$since -cnotmatch '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$' -or
        -not [int]::TryParse([string](Get-JsonProp $j 'nocall'), [ref]$n)) { return $null }
    [pscustomobject]@{ Marker = $marker; Since = [string]$since; NoCall = $n }
}

function Get-LastCodexEvent([string]$Path) {
    <# Остання подія Codex прогону з `codex.events.tsv` (Invoke-NativeUntilStall: «<місцевий час>⇥<тип>» на кожен рядок stdout):
    UTC і тип; файла нема чи жодного рядка за форматом — $null. Читається лише хвіст файла, без блокування записувача. Тип поза
    безпечним набором — «?»: файл пише процес наряду. #>
    try {
        $fs = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
        try {
            $n = [int][Math]::Min($fs.Length, 4096L)
            [void]$fs.Seek(-$n, [IO.SeekOrigin]::End)
            $buf = New-Object byte[] $n
            $read = 0
            while ($read -lt $n) { $k = $fs.Read($buf, $read, $n - $read); if ($k -le 0) { break }; $read += $k }
        } finally { $fs.Dispose() }
        $rows = @($script:Utf8.GetString($buf, 0, $read) -split "`r?`n")
        for ($i = $rows.Count - 1; $i -ge 0; $i--) {
            if ($rows[$i] -cnotmatch '^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)	(.*)$') { continue }
            $t = [datetime]::ParseExact($Matches[1], 's', [cultureinfo]::InvariantCulture, [Globalization.DateTimeStyles]::AssumeLocal)
            $type = $Matches[2]
            if ($type -cnotmatch '^[A-Za-z0-9_./-]{1,60}$') { $type = '?' }
            return [pscustomobject]@{ Utc = (Get-UtcStamp $t); Type = $type }
        }
        $null
    } catch { $null }
}


# --- простій увімкненого ноутбука ---------------------------------------------------------------------------------------
# У ніч на 31.10 ноутбук за 13 год працював ~3 год 15 хв і стояв увімкненим до 2 год 20 хв поспіль, а диспетчер не знав
# (власник 31.10 07:52: увімкнений ноутбук працює доцільно, без роботи — вимикається). Простій — ні прогону, ні позначки
# в черзі поза нульовою квотою; початок — остання мить, коли прохід бачив роботу (≤ poll_minutes від кінця прогону чи
# зняття позначки), після ввімкнення — перший прохід (вимкнений час не рахується). Межі в хвилинах нема: джерела для неї
# нема (ядро, «Межа роботи»), тож рядок іде одразу, раз на простій.

function Get-UtcProp($Obj, [string]$Name) {
    <# Поле з idle.json як UTC-рядок: PowerShell 7 перетворює ISO-рядок JSON на дату, 5.1 лишає рядком. #>
    $v = Get-JsonProp $Obj $Name
    if ($v -is [datetime]) { return Get-UtcStamp $v }
    [string]$v
}

# Значення з ConvertFrom-Json без дат: PowerShell 7 (і `\/Date()\/` у 5.1) віддає ISO-рядок як [datetime], а за ним і порівняння
# рядків, і повторний запис у JSON дають не ISO UTC (місцевий час чи формат культури). Дату повертаємо UTC-рядком з Z, як її писали.
function ConvertTo-PlainJson($Value) {
    if ($Value -is [datetime]) { return Get-UtcStamp $Value }
    if ($Value -is [pscustomobject]) { foreach ($p in $Value.PSObject.Properties) { $p.Value = ConvertTo-PlainJson $p.Value }; return $Value }
    if ($Value -is [array]) { return , @(foreach ($v in $Value) { ConvertTo-PlainJson $v }) }
    $Value
}

function Update-Idle([bool]$Busy, [scriptblock]$Send, [bool]$Reset = $false, [string]$Why = '') {
    <# idle.json у теці стану: busy_utc — останній прохід із роботою; since — початок простою (порожній, доки є робота);
    sent — рядок ПРОСТІЙ цього простою доставлено в теку вихідних. Новий рядок — лише після нової роботи. $Why — причина
    (` QUOTA0 <N> <ГРУПИ> <скидання UTC|->`): усі позначки черги чекають рушіїв з нульовою квотою; порожній — черга порожня. #>
    $path = Join-Path $script:StateDir 'idle.json'
    $now = Get-UtcStamp (Get-Date)
    $prev = $null
    if (Test-Path -LiteralPath $path) { try { $prev = (Read-FileText $path) | ConvertFrom-Json } catch { $null = $_ } }
    if ($Busy) {
        Write-FileAtomic $path ((@{ busy_utc = $now; since = ''; sent = $false }) | ConvertTo-Json -Compress)
        return
    }
    $since = ''; $sent = $false
    if ($null -ne $prev -and -not $Reset) {
        $since = Get-UtcProp $prev 'since'; $sent = ((Get-JsonProp $prev 'sent') -eq $true)
        if ($since -cnotmatch '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$') {
            $b = Get-UtcProp $prev 'busy_utc'; $since = $(if ($b -cmatch '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$') { $b } else { $now }); $sent = $false
        }
    } else { $since = $now }
    if (-not $sent) {
        $from = [datetime]::ParseExact($since, "yyyy-MM-dd'T'HH:mm:ss'Z'", [cultureinfo]::InvariantCulture, [Globalization.DateTimeStyles]::AssumeUniversal -bor [Globalization.DateTimeStyles]::AdjustToUniversal)
        $min = [Math]::Max(0, [int][Math]::Floor(([datetime]::UtcNow - $from).TotalMinutes))
        if (& $Send "GEMINI ОБГОРТКА: ПРОСТІЙ $since $min$Why") { $sent = $true }
    }
    $busyUtc = $(if ($null -ne $prev -and -not $Reset) { (Get-UtcProp $prev 'busy_utc') } else { '' })
    Write-FileAtomic $path ((@{ busy_utc = $busyUtc; since = $since; sent = $sent }) | ConvertTo-Json -Compress)
}
