#Requires -Version 5.1
<#
.SYNOPSIS
Обгортка Gemini (наряди М.2, М.9-Е), сторона `gemini`: планувальник смуг Codex і `agy` — позначки черги -> прогони
водночас (до N у смузі) -> бандл гілки `gemini/<наряд>` на кожен.

.DESCRIPTION
Задача планувальника під користувачем Windows `gemini` (ізоляція ОС; входу в GitHub і Claude нема, ключів нема), раз на
5 хв, без межі часу задачі. Запуск — планувальник: живе, доки йде хоч один його наряд, і опитує чергу раз на
`poll_minutes`; без нарядів — виходить (наступний запуск — за 5 хв). Наряд — окремий процес того самого скрипта
(`-WorkerFile`) зі своїм слотом і текою запуску; копія задачі — `w\<прогін>` (git worktree клону без тек-архівів,
`TEMP` — там же) — лише після звірки голови, після бандла — геть. Спільне з `claude_run.ps1` —
`queue_lanes.ps1` (позначки, порядок, смуги, слоти, межі з `смуги.json` на `origin/main`, чекання квоти, замок GPU).
  1. перевірка ізоляції за `GEMINI.md` (whoami, `net session`, чужі профілі й диски, змінні з ключами);
  2. `git fetch` без входу: `main`, `gemini/*` і позначки черги `gemini-queue/<наряд>/<модель>/<спроба>[/<умови>]`, які
     ставить лише диспетчер; позначка має вказувати на коміт із `main`, текст наряду — лише `аудит/наряди/<наряд>.md` з нього;
  2а. смуга за назвою моделі: `gpt-<модель>[-<зусилля>]` — Codex (`codex exec`; зусилля — none|minimal|low|medium|high|
      xhigh|max|ultra, відмову `codex exec` обгортка віддає кодом EFFORT_INVALID, без підміни), інша — `agy`; квота `agy`
      як дані (`agy -p "/usage"`, 0 ходів, не частіше за `usage_minutes`): група моделі з 0 % — позначка чекає скидання
      (рядок QUOTA0 диспетчерові раз), після скидання її бере та сама смуга; відмова за квотою посеред прогону (429) —
      так само, до MaxRetakes разів; коли задано `-CodexFallbackModel`, `agy` на 0 % замінює Codex з цією моделлю;
  3. гілка `gemini/<наряд>` від свіжого `main` (чи від уже опублікованої `gemini/<наряд>` — доробка; чи від голови
     прогону, зупиненого квотою);
  4. прогін `agy` з межею часу; хід без звіту чи звіт, що не збігся з гілкою, — догонка тієї самої розмови;
     Codex межі часу прогону не має: його зупиняє лише завислість (нема нових подій `--json` довше за поріг);
  5. бандл гілки й стан (лише коди й числа) у теці обміну; публікує їх окрема задача власника `gemini_publish.ps1`;
     heartbeat.json — смуги, слоти, квота груп моделей із часом скидання в UTC (для стану ноутбука в `claude_run.ps1`).
Нічого не пушить; ізоляцію не створює й не змінює. Налаштування — `НАЛАШТУВАННЯ.md` поруч.
#>
[CmdletBinding()]
param(
    [string]$RepoDir = (Join-Path $env:USERPROFILE 'kod-shi-data'),
    [string]$RunsDir = (Join-Path $env:USERPROFILE 'gemini-runs'),
    [string]$OutDir = 'C:\Users\Public\gemini\out',
    [string]$LaneDir = 'C:\Users\Public\gemini\lanes',
    [string]$UpdateRoot = 'C:\ProgramData\gemini-wrapper',
    [string]$RepoUrl = 'https://github.com/mightyrochy/kod-shi-data',
    [string]$ExpectedUser = 'gemini',
    [string]$ProfileDir = (Join-Path 'C:\Users' $ExpectedUser),
    [string]$GitExe = 'git',
    [string]$AgyExe = 'agy',
    [string]$CodexExe = 'codex',
    [string]$CodexFallbackModel = '',
    [switch]$EnableCodex,
    [ValidateSet('stream', 'print')]
    [string]$Mode = 'stream',
    [double]$TurnMinutes = 120,
    [double]$TotalMinutes = 180,
    [double]$CodexStallMinutes = 60,
    [double]$PollMinutes = 2,
    [double]$UsageMinutes = 15,
    [double]$QuotaWaitMinutes = 60,
    [int]$MaxNudges = 4,
    [double]$QuotaMinutes = 2,
    [int]$MarkerMaxAgeDays = 7,
    [switch]$NoPrintTimeoutFlag,
    [switch]$MeasureProfile,
    [string]$WorkerFile = ''
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Явно задані параметри (задача планувальника, стенд) — процесу наряду ті самі; вони сильніші за файл даних.
$script:Bound = @{}
foreach ($k in $PSBoundParameters.Keys) {
    if ($k -eq 'WorkerFile') { continue }
    $v = $PSBoundParameters[$k]
    $script:Bound[$k] = $(if ($v -is [System.Management.Automation.SwitchParameter]) { $v.IsPresent } else { $v })
}
$script:SelfPath = $PSCommandPath
. (Join-Path $PSScriptRoot 'queue_lanes.ps1')

# Смуги цього планувальника; Claude — `claude_run.ps1` під власником.
$script:Lanes = @('codex', 'agy')
# Імена моделей для рядка ПУЛИ (9740): лише родини gemini/claude/gpt; той самий шаблон у gemini_publish.ps1.
$script:PoolModelPattern = '^(gemini|claude|gpt)-[a-z0-9.-]{1,36}$'
# `agy -p "/usage"` без ходу моделі й без витрати квоти — з v1.1.11 (changelog agy, 7.08.2026): перелік у НАЛАШТУВАННЯ.md.
$script:UsageMinVersion = [version]'1.1.11'
# Суфікс-зусилля позначки gpt-*: що `codex exec` не приймає, то відмова (EFFORT_INVALID), а не тиха підміна.
$script:CodexEfforts = 'none|minimal|low|medium|high|xhigh|max|ultra'
$script:AgyVersionDone = $false; $script:AgyVersion = $null; $script:AgyModels = $null
$script:Limits = $null

# --- дрібні помічники ---------------------------------------------------------------------------------------------

function Write-Log([string]$Text, [switch]$Required) {
    <# Рядок у wrapper.log. Пишуть водночас планувальник і процеси нарядів: зайнятий файл — кілька спроб, потім рядок
    губиться, якщо не вказано -Required. #>
    $tag = $(if ($WorkerFile) { "[$PID] " } else { '' })
    $line = '{0:yyyy-MM-dd HH:mm:ss} {1}{2}' -f (Get-Date), $tag, $Text
    for ($i = 0; $i -lt 20; $i++) {
        try { [System.IO.File]::AppendAllText((Join-Path $RunsDir 'wrapper.log'), $line + "`n", $script:Utf8); return } catch { Start-Sleep -Milliseconds 50 }
    }
    if ($Required) { throw "Не вдалося записати обов'язковий рядок журналу" }
}

# JSON-рядок лише з ASCII: stdin процесу в .NET Framework кодується кодовою сторінкою консолі.
function ConvertTo-JsonString([string]$Text) {
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.Append('"')
    foreach ($c in $Text.ToCharArray()) {
        $i = [int]$c
        if ($c -eq '"') { [void]$sb.Append('\"') }
        elseif ($c -eq '\') { [void]$sb.Append('\\') }
        elseif ($i -lt 0x20 -or $i -gt 0x7e) { [void]$sb.Append(('\u{0:x4}' -f $i)) }
        else { [void]$sb.Append($c) }
    }
    [void]$sb.Append('"')
    $sb.ToString()
}

# Запуск без межі часу (Codex): процес зупиняє лише завислість — жодного нового рядка stdout (події `--json`) довше за
# $StallMinutes. Кожен рядок одразу йде в $LogFile, а мітка часу й тип події — в $EventsFile (щоб поріг вивіряти за прогонами).
# Хід закінчено подією `turn.completed` чи `turn.failed` — далі рушій лише закривається: пише файл відповіді $DoneFile
# (`-o`, лише після turn.completed) і виходить. Процес, що на такті очікування після кінця ходу ще живий, а відповіді
# чекати вже нема (turn.failed або $DoneFile є), — зупиняється з деревом: його закриття не робота наряду, а дерево
# тримало б оренду GPU й копію задачі. Сам рушій після кінця ходу виходить за секунди; довше за такт закриття тягнеться
# лише за збою мережі.
# $QuotaCursor (New-CodexCursor; лише хід Codex) — на такті очікування цикл раз на інтервал проходу (poll_minutes, Get-PollSeconds)
# дочитує журнал сесії й оновлює quota-codex.json (Save-CodexRateLimits): хід триває годинами, а залишок квоти потрібен під час
# нього, не лише після. Такт той самий, що й у перевірці завислості; окремого таймера й власного інтервалу нема.
function Invoke-NativeUntilStall([string]$Exe, [string[]]$Arguments, [string]$WorkDir, [double]$StallMinutes, [string]$LogFile, [string]$EventsFile, [string]$DoneFile = '', $QuotaCursor = $null) {
    $psi = New-StartInfo $Exe $Arguments $WorkDir
    $p = Start-Tree $psi
    $err = $p.StandardError.ReadToEndAsync()
    $out = New-Object System.Text.StringBuilder
    $last = Get-AwakeTime
    $stalled = $false
    $turnEnd = ''
    $closing = $false
    $pending = $null
    $quotaEvery = $(if ($null -ne $QuotaCursor) { Get-PollSeconds } else { 0 })
    $quotaAt = Get-AwakeTime
    while ($true) {
        if ($null -eq $pending) { $pending = $p.StandardOutput.ReadLineAsync() }
        Wait-PowerPause
        if ($null -ne $QuotaCursor -and ((Get-AwakeTime) - $quotaAt).TotalSeconds -ge $quotaEvery) {
            $quotaAt = Get-AwakeTime
            Save-CodexRateLimits $QuotaCursor.Since $QuotaCursor
        }
        $left = ($last + [timespan]::FromMinutes($StallMinutes) - (Get-AwakeTime)).TotalMilliseconds
        if ($left -le 0) { $stalled = $true; break }
        if (-not $pending.Wait([int][Math]::Min($left, 60000))) {
            # stdout міг лишитись відкритим у нащадка завершеного процесу: це не завислість.
            if ($p.HasExited) { break }
            if ($turnEnd -eq 'turn.failed' -or ($turnEnd -and $DoneFile -and [IO.File]::Exists($DoneFile))) { $closing = $true; break }
            continue
        }
        $line = $pending.Result
        $pending = $null
        if ($null -eq $line) { break }
        $last = Get-AwakeTime
        [void]$out.Append($line).Append("`n")
        [System.IO.File]::AppendAllText($LogFile, $line + "`n", $script:Utf8)
        $type = ''
        if ($line -match '"type"\s*:\s*"([^"]{1,60})"') { $type = $Matches[1] }
        [System.IO.File]::AppendAllText($EventsFile, (Get-Date).ToString('s') + "`t" + $type + "`n", $script:Utf8)
        if ($type -in @('turn.completed', 'turn.failed')) { $turnEnd = $type }
    }
    # Зупинений на закритті процес коду виходу не має: код — за подією кінця ходу, як вийшов би сам.
    $closedCode = $(if ($turnEnd -eq 'turn.failed') { 1 } else { 0 })
    if ($closing) { Write-Log "codex: хід закінчено ($turnEnd), процес не вийшов за такт очікування — зупинено з деревом" }
    elseif (-not $stalled -and -not $p.WaitForExit([int][Math]::Min([double][int]::MaxValue, $StallMinutes * 60000))) { $stalled = $true }
    if (-not $stalled -and -not $closing) { $p.WaitForExit() }
    Stop-Tree $p
    $errText = ''
    if ($err.Wait(15000)) { $errText = $err.Result }
    $code = $(if ($stalled) { -1 } elseif ($closing) { $closedCode } else { $p.ExitCode })
    [pscustomobject]@{ Code = $code; Stalled = $stalled; Out = $out.ToString(); Err = $errText }
}

# --- ізоляція (GEMINI.md) -----------------------------------------------------------------------------------------

# Порожній рядок — ізоляція на місці; інакше код перевірки, що не пройшла.
function Test-Isolation {
    $name = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    if (($name -split '\\')[-1] -ne $ExpectedUser) { return 'WHOAMI' }
    $net = Invoke-Native 'net.exe' @('session') '' 1
    if ($net.Code -eq 0) { return 'NET_SESSION' }
    $own = [System.IO.Path]::GetFullPath($env:USERPROFILE).TrimEnd('\')
    $profiles = Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList' |
        Where-Object { $_.PSChildName -like 'S-1-5-21-*' } |
        ForEach-Object { [string](Get-ItemProperty -LiteralPath $_.PSPath).ProfileImagePath }
    foreach ($dir in $profiles) {
        if (-not $dir -or ($dir.TrimEnd('\') -eq $own)) { continue }
        try { [void][System.IO.Directory]::GetFileSystemEntries($dir); return 'PROFILES' } catch { $null = $_ <# недоступний — так і треба #> }
    }
    $sysDrive = [System.IO.Path]::GetPathRoot($env:SystemRoot)
    foreach ($d in [System.IO.DriveInfo]::GetDrives()) {
        if ($d.Name -eq $sysDrive) { continue }
        if ($d.DriveType -ne 'Fixed' -and $d.DriveType -ne 'Network') { continue }
        try { [void][System.IO.Directory]::GetFileSystemEntries($d.RootDirectory.FullName); return 'DRIVES' } catch { $null = $_ <# недоступний — так і треба #> }
    }
    $secret = Get-ChildItem env: | Where-Object { $_.Name -match 'KEY|TOKEN|SECRET|PASSWORD' }
    if ($secret) { return 'ENV' }
    ''
}

# --- рушії (М.9-В) ------------------------------------------------------------------------------------------------

# Рушій за назвою моделі з позначки: gpt-* -> Codex (зусилля — суфікс назви), інакше agy.
function Get-Engine([string]$Model) {
    if ($Model -cmatch '^gpt-(.+)$') {
        $name = $Model; $effort = ''
        if ($Model -cmatch ('^(.+)-(' + $script:CodexEfforts + ')$')) { $name = $Matches[1]; $effort = $Matches[2] }
        return [pscustomobject]@{ Name = 'codex'; Model = $name; Effort = $effort }
    }
    [pscustomobject]@{ Name = 'agy'; Model = $Model; Effort = '' }
}

# Рушій наряду, що не дійшов до вибору в Invoke-Task: той, що вибрав планувальник ($Job.sel.engine), інакше за назвою
# моделі з позначки (Get-Engine: gpt-* — Codex). Стала `agy` у стані відмови до запуску брехала про gpt-*.
function Get-StartEngine([string]$Model, [string]$Selected = '') {
    if ($Selected -cin @('codex', 'agy')) { return $Selected }
    (Get-Engine $Model).Name
}

# Codex за замовчуванням вимкнений (9738: акаунт ChatGPT для користувача gemini ще не вибрано): рушій вмикає лише явний
# -EnableCodex у задачі gemini-run; без нього Codex не кличеться ні за позначкою gpt-*, ні каскадом.
function Find-CodexExe {
    if (-not $EnableCodex) { Write-Log 'рушій: Codex вимкнено (без -EnableCodex, 9738) — не кличу'; return $null }
    Find-EngineExe $CodexExe
}

# Шлях до виконуваного рушія; нема в PATH — $null (рушій недоступний), не збій обгортки.
function Find-EngineExe([string]$Name) {
    try { Resolve-Exe $Name } catch { Add-HealthAlert 'ENGINE' $(if ($Name -match 'codex') { 'CODEX' } else { 'AGY' }); Write-Log "рушій: $($_.Exception.Message)"; $null }
}

# --- квота --------------------------------------------------------------------------------------------------------

# `agy -p "/usage"` — рядки з табами, дані без ходу моделі (agy ≥ 1.1.11). Живий вивід 1.4.7 (26.10) — без заголовка:
# «група ⇥ вікно ⇥ NN% ⇥ скидання ISO UTC», по рядку на вікно (тиждень, 5 год); давніший розбір — за рядком-заголовком
# і JSON, терпимий до назв полів. Нерозпізнане — «невідомо»: наряд іде далі (429 ловить Get-ErrorCode).
function Get-FirstValue($Obj, [string[]]$Names) {
    foreach ($n in $Names) {
        foreach ($p in $Obj.PSObject.Properties) { if ($p.Name -ieq $n -and $null -ne $p.Value) { return $p.Value } }
    }
    $null
}

function ConvertTo-Number($Value) {
    if ($Value -is [string]) {
        $d = 0.0
        if ([double]::TryParse($Value.Trim().TrimEnd('%'), [System.Globalization.NumberStyles]::Float, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$d)) { return $d }
        return $null
    }
    if ($Value -is [ValueType] -and $Value -isnot [bool] -and $Value -isnot [datetime]) { return [double]$Value }
    $null
}

# Час скидання вікна (DateTimeOffset UTC) або $null — невідомо. Відносні секунди — від часу зчитування /usage.
function Get-ResetTime($Node) {
    $sec = ConvertTo-Number (Get-FirstValue $Node @('reset_in_seconds', 'resetInSeconds', 'seconds_until_reset', 'secondsUntilReset'))
    if ($null -ne $sec) { return $script:UsageReadTime.AddSeconds([Math]::Max(0, $sec)) }
    $at = Get-FirstValue $Node @('reset_time', 'resetTime', 'resets_at', 'resetsAt', 'reset_at', 'resetAt', 'reset')
    if ($at -is [datetime]) { return [DateTimeOffset]$at.ToUniversalTime() }
    if ($at -is [string]) {
        $dt = [DateTimeOffset]::MinValue
        if ([DateTimeOffset]::TryParse($at, [System.Globalization.CultureInfo]::InvariantCulture, [System.Globalization.DateTimeStyles]::AssumeUniversal, [ref]$dt)) { return $dt.ToUniversalTime() }
        return $null
    }
    $n = ConvertTo-Number $at
    if ($null -ne $n -and $n -gt 1e9) { return [DateTimeOffset]::FromUnixTimeSeconds([long]$(if ($n -gt 1e11) { $n / 1000 } else { $n })) }
    $null
}

function Get-UsageGroups($Node, $Acc, [int]$Depth = 0) {
    if ($null -eq $Node -or $Node -is [string] -or $Node -is [ValueType] -or $Depth -gt 8) { return }
    if ($Node -is [System.Collections.IEnumerable]) { foreach ($i in $Node) { Get-UsageGroups $i $Acc ($Depth + 1) }; return }
    $name = Get-FirstValue $Node @('name', 'group', 'group_name', 'groupName', 'model_group', 'modelGroup', 'model', 'model_name', 'modelName', 'display_name', 'displayName', 'title', 'label', 'id')
    if ($name -is [string] -and $name.Trim()) {
        $left = ConvertTo-Number (Get-FirstValue $Node @('remaining_percent', 'remainingPercent', 'percent_remaining', 'percentRemaining', 'remaining_pct', 'remainingPct', 'percent_left', 'percentLeft'))
        if ($null -eq $left) {
            $frac = ConvertTo-Number (Get-FirstValue $Node @('remaining_fraction', 'remainingFraction'))
            if ($null -ne $frac) { $left = $frac * 100 }
        }
        if ($null -eq $left) {
            $used = ConvertTo-Number (Get-FirstValue $Node @('used_percent', 'usedPercent', 'percent_used', 'percentUsed', 'used_pct', 'usedPct'))
            if ($null -ne $used) { $left = 100 - $used }
        }
        if ($null -eq $left) {
            $rem = ConvertTo-Number (Get-FirstValue $Node @('remaining', 'remaining_requests', 'remainingRequests', 'remaining_tokens', 'remainingTokens'))
            $lim = ConvertTo-Number (Get-FirstValue $Node @('limit', 'total', 'quota', 'max'))
            if ($null -ne $rem -and $null -ne $lim -and $lim -gt 0) { $left = $rem / $lim * 100 }
            elseif ($null -ne $rem -and $rem -le 0) { $left = 0 }
        }
        if ($null -ne $left) {
            $win = [string](Get-FirstValue $Node @('window', 'period', 'limit_name', 'limitName'))
            [void]$Acc.Add([pscustomobject]@{ Name = $name.Trim(); Window = (ConvertTo-WindowCode $win)
                Left = [int][Math]::Max(0, [Math]::Min(100, [Math]::Round($left))); Reset = (Get-ResetTime $Node) })
        }
    }
    foreach ($p in $Node.PSObject.Properties) { Get-UsageGroups $p.Value $Acc ($Depth + 1) }
}

# Вікно квоти — закритий перелік (текст /usage від agy в стан не йде): тиждень, 5 год, доба, інше.
function ConvertTo-WindowCode([string]$Text) {
    if ($Text -match '(?i)week') { return 'WEEK' }
    if ($Text -match '(?i)five.?hour|5.?h') { return '5H' }
    if ($Text -match '(?i)\bday|daily') { return 'DAY' }
    $(if ($Text) { 'OTHER' } else { '' })
}

# Версія agy з `agy --version`; $null — не розпізнано. Одне читання на процес.
function Get-AgyVersion {
    if ($script:AgyVersionDone) { return $script:AgyVersion }
    $script:AgyVersionDone = $true
    try {
        if ($script:Agy) {
            $r = Invoke-Native $script:Agy @('--version') $RepoDir 1
            # Версія — з рядка з назвою agy («agy 1.1.11», «agy version v1.1.11 (збірка …)») або весь вивід — одна версія
            # x.y.z (живий agy 1.4.7 друкує лише «1.4.7»). Дата (рік із чотирьох цифр) чи число з іншого місця версією не
            # стає: нерозпізнане — версія невідома і /usage не кличеться (9743).
            if ($r.Code -eq 0 -and $r.Out -match '\bagy\b[^0-9\r\n]*v?([0-9]+(?:\.[0-9]+){1,3})(?![0-9.])') { $script:AgyVersion = [version]$Matches[1] }
            elseif ($r.Code -eq 0 -and $r.Out.Trim() -match '^v?([0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,4})$') { $script:AgyVersion = [version]$Matches[1] }
            else { Write-Log "agy --version не розпізнано (код $($r.Code))" }
        }
    } catch { Write-Log "agy --version: $($_.Exception.Message)" }
    $script:AgyVersion
}

# Таблиця з табами: з рядком-заголовком (без цифр) або без нього у форматі agy 1.4.7 (група, [вікно,] NN%, ISO-час). Інакше $null.
function ConvertFrom-UsageTable([string]$Text) {
    $lines = @($Text -split "`r?`n" | Where-Object { $_.Contains("`t") })
    if ($lines.Count -lt 1) { return $null }
    if ($lines[0] -match '[0-9]') {
        # Без заголовка — лише коли КОЖЕН рядок: перша колонка — назва, передостання — відсоток, остання — ISO-час.
        $rows = New-Object System.Collections.ArrayList
        foreach ($l in $lines) {
            $c = @($l -split "`t" | ForEach-Object { $_.Trim() })
            $dt = [DateTimeOffset]::MinValue
            if ($c.Count -lt 3 -or $c[0] -notmatch '[A-Za-z]' -or $c[-2] -notmatch '^[0-9]{1,3}%$' -or
                $c[-1] -notmatch '^\d{4}-\d\d-\d\dT' -or -not [DateTimeOffset]::TryParse($c[-1], [cultureinfo]::InvariantCulture, 'AssumeUniversal', [ref]$dt)) { return $null }
            $o = [ordered]@{ name = $c[0]; remaining_percent = $c[-2]; reset_time = $c[-1] }
            if ($c.Count -ge 4) { $o.window = $c[1] }
            [void]$rows.Add([pscustomobject]$o)
        }
        return ,@($rows)
    }
    if ($lines.Count -lt 2) { return $null }
    $head = @($lines[0] -split "`t" | ForEach-Object { ($_.Trim().ToLowerInvariant() -replace '[^a-z0-9]+', '_').Trim('_') })
    $rows = New-Object System.Collections.ArrayList
    foreach ($l in $lines[1..($lines.Count - 1)]) {
        $c = @($l -split "`t")
        $o = [ordered]@{}
        for ($i = 0; $i -lt [Math]::Min($c.Count, $head.Count); $i++) {
            $k = $head[$i]; $v = $c[$i].Trim()
            if (-not $k -or -not $v) { continue }
            if ($k -match '^(?:remaining|left)' -and $v.EndsWith('%')) { $k = 'remaining_percent' }
            elseif ($k -match '^(?:used|usage)' -and $v.EndsWith('%')) { $k = 'used_percent' }
            elseif ($k -match '^resets?(?:_|$)') {
                $k = 'reset_time'
                if ($v -match '^(?:([0-9]+)\s*d)?\s*(?:([0-9]+)\s*h)?\s*(?:([0-9]+)\s*m)?$') {
                    $k = 'reset_in_seconds'
                    $v = [string](86400 * [int]('0' + $Matches[1]) + 3600 * [int]('0' + $Matches[2]) + 60 * [int]('0' + $Matches[3]))
                }
            }
            $o[$k] = $v
        }
        [void]$rows.Add([pscustomobject]$o)
    }
    ,@($rows)
}

# JSON /usage (command.data.groups[].buckets[]) -> вікна квоти (Name, Window, Left, Reset); Known=$false — не розпізнано.
function ConvertFrom-UsageText([string]$Text, [long]$ReadUnix) {
    $script:UsageReadTime = [DateTimeOffset]::FromUnixTimeSeconds($ReadUnix)
    $u = [pscustomobject]@{ Known = $false; Windows = @(); Text = ''; Read = $script:UsageReadTime }
    $text = $Text.Trim()
    if (-not $text) { return $u }
    $doc = $null
    try { $json = $text | ConvertFrom-Json } catch { $json = $null }
    $command = Get-JsonProp $json 'command'
    if ((Get-JsonProp $command 'name') -eq 'usage') {
        $acc = New-Object System.Collections.ArrayList
        foreach ($g in @(Get-JsonProp (Get-JsonProp $command 'data') 'groups')) {
            foreach ($b in @(Get-JsonProp $g 'buckets')) {
                $fraction = ConvertTo-Number (Get-JsonProp $b 'remaining_fraction')
                if ($null -eq $fraction -or $fraction -lt 0 -or $fraction -gt 1) { continue }
                Get-UsageGroups ([pscustomobject]@{ name = (Get-JsonProp $g 'name'); window = (Get-JsonProp $b 'window')
                    remaining_fraction = $fraction; reset_time = (Get-JsonProp $b 'reset_time') }) $acc
            }
        }
        $u.Known = ($acc.Count -gt 0); $u.Windows = @($acc)
        return $u
    }
    $doc = ConvertFrom-UsageTable $text
    if ($null -eq $doc -and $text.Contains("`t")) {
        # Табличний вивід без розпізнаного заголовка: колонок не знаємо — квота невідома, не вгадуємо.
        Write-Log 'квота: /usage — таблиця без розпізнаного заголовка; квота НЕВІДОМА, каскад за пулом не вмикаю'
    }
    if ($null -eq $doc) {
        try { $doc = $text | ConvertFrom-Json } catch {
            $a = $text.IndexOf('{'); $b = $text.LastIndexOf('}')
            if ($a -ge 0 -and $b -gt $a) { try { $doc = $text.Substring($a, $b - $a + 1) | ConvertFrom-Json } catch { $null = $_ } }
        }
        if ($null -ne $doc -and $doc.PSObject.Properties['response'] -and $doc.response -is [string]) {
            try { $doc = $doc.response | ConvertFrom-Json } catch { $null = $_ }
        }
    }
    $acc = New-Object System.Collections.ArrayList
    if ($null -ne $doc) { Get-UsageGroups $doc $acc }
    $u.Known = ($acc.Count -gt 0); $u.Windows = @($acc); $u.Text = $text.Substring(0, [Math]::Min(400, $text.Length))
    if (-not $u.Known) { Write-Log ('квота: груп не розпізнано; вивід /usage: ' + $u.Text) }
    $u
}

# Групи з вікон: залишок — найменший серед вікон групи; скидання — того вікна, що на нулі (кількох — найпізніше), інакше
# найменшого. Ім'я групи — як у /usage.
function Merge-UsageWindows($Windows) {
    $now = [DateTimeOffset]::UtcNow
    foreach ($grp in @($Windows | Group-Object Name)) {
        $w = @($grp.Group)
        $min = ($w | Measure-Object Left -Minimum).Minimum
        $at = @($w | Where-Object { $_.Left -eq $min })
        $reset = $null
        foreach ($x in $at) { if ($null -ne $x.Reset -and ($null -eq $reset -or $x.Reset -gt $reset)) { $reset = $x.Reset } }
        $mins = $(if ($null -eq $reset) { -1 } else { [int][Math]::Ceiling([Math]::Max(0, ($reset - $now).TotalMinutes)) })
        [pscustomobject]@{ Name = $grp.Name; Left = [int]$min; ResetMin = $mins; Reset = $reset }
    }
}

# Кеш /usage і `agy models` (usage.json): agy питаємо не частіше за usage_minutes (не щопроходу) — і щоразу, коли
# позначка чекає скидання, що вже минуло. Заодно — pools.json для рядка ПУЛИ (gemini_publish.ps1).
function Update-UsageCache {
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $c = [ordered]@{ time = $now; text = ''; models = @() }
    try {
        $v = Get-AgyVersion
        if ($null -eq $v -or $v -lt $script:UsageMinVersion) {
            Write-Log "квота: agy $(if ($v) { $v } else { '?' }) < $($script:UsageMinVersion) — /usage не кличу"
        } else {
            $r = Invoke-Native $script:Agy @('-p', '/usage', '--output-format', 'json') $RepoDir $QuotaMinutes
            if ($r.TimedOut -or $r.Code -ne 0) {
                # Початок тексту помилки рушія — у журнал: код сам не каже, вихід це з акаунта чи обрив мережі (Get-ErrorCode).
                $code = Get-ErrorCode ($r.Out + $r.Err)
                Write-Log "квота: agy /usage -> $($r.Code) ($code): $(Get-FailReason (Expand-JsonEscapes ($r.Out + $r.Err)))"
            } else { $c.text = $r.Out }
        }
        $c.models = @(Get-AgyModels)
    } catch { Write-Log "квота: $($_.Exception.Message)" }
    try { Write-FileAtomic (Join-Path $RunsDir 'usage.json') ($c | ConvertTo-Json -Compress -Depth 3) } catch { Write-Log "кеш квоти: $($_.Exception.Message)" }
    $u = ConvertFrom-UsageText $c.text $now
    try { Write-Pools $v $u $c.models } catch { Write-Log "пули: $($_.Exception.Message)" }
    [pscustomobject]$c
}

# Вікна квоти з кешу; -Fresh чи кеш старший за usage_minutes чи за -After (unix) — agy питаємо знову. Знімок, зроблений до
# часу скидання нульового вікна, що вже минув, після нього не діє: кеш лишається «0 %» до кінця usage_minutes, а скидання
# настало, — тож його перечитуємо; це правило тут, у єдиному читачі, тож його мають усі виклики (Get-Quota, обидва чекання).
function Read-Usage([switch]$Fresh, [long]$After = 0) {
    $c = $null
    try { $c = (Read-FileText (Join-Path $RunsDir 'usage.json')) | ConvertFrom-Json } catch { $null = $_ }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $age = (Get-Limit $script:Limits 'UsageMinutes' 'usage_minutes') * 60
    $u = $null
    if (-not ($Fresh -or $null -eq $c -or [long]$c.time -lt $After -or ($now - [long]$c.time) -ge $age)) {
        $u = ConvertFrom-UsageText ([string]$c.text) ([long]$c.time)
        $passed = @($u.Windows | Where-Object { $_.Left -eq 0 -and $null -ne $_.Reset -and $_.Reset.ToUnixTimeSeconds() -le $now -and [long]$c.time -lt $_.Reset.ToUnixTimeSeconds() })
        if ($passed.Count -gt 0 -and $script:Agy) { $u = $null }
    }
    if ($null -eq $u) {
        if (-not $script:Agy) { return [pscustomobject]@{ Known = $false; Windows = @(); Text = ''; Read = [DateTimeOffset]::UtcNow } }
        $c = Update-UsageCache
        $u = ConvertFrom-UsageText ([string]$c.text) ([long]$c.time)
    }
    $script:AgyModels = $(if (@($c.models).Count -gt 0) { @($c.models) } else { $null })
    $u
}

# Known=$false — квоту не прочитано (наряд іде далі). Blocked — усі групи моделі на 0 %; Group — ASCII-ім'я для коду рядка.
function Get-Quota([string]$Model, [switch]$Fresh, [long]$After = 0) {
    $none = [pscustomobject]@{ Known = $false; Blocked = $false; Group = ''; ResetMin = -1; ResetAt = 0L; Left = -1 }
    $u = Read-Usage -Fresh:$Fresh -After $After
    if (-not $u.Known) { return $none }
    $hit = @(Get-ModelGroups $Model @(Merge-UsageWindows $u.Windows))
    if ($hit.Count -eq 0) {
        Write-Log ('квота: групу моделі {0} не розпізнано; вивід /usage: {1}' -f $Model, $u.Text)
        return $none
    }
    $zeros = @($hit | Where-Object { $_.Left -eq 0 })
    $ref = $(if ($zeros.Count -eq $hit.Count) { $zeros[0] } else { @($hit | Sort-Object Left -Descending)[0] })
    [pscustomobject]@{ Known = $true; Blocked = ($ref.Left -eq 0); Group = (ConvertTo-GroupCode $ref.Name); ResetMin = $ref.ResetMin
        ResetAt = $(if ($null -ne $ref.Reset) { $ref.Reset.ToUnixTimeSeconds() } else { 0L }); Left = $ref.Left }
}

# Codex у каскаді: лише з -EnableCodex і gpt-моделлю в -CodexFallbackModel (heartbeat `codex_fallback` — для claude_run.ps1).
function Test-CodexFallback { [bool]($EnableCodex -and $CodexFallbackModel -and (Get-Engine $CodexFallbackModel).Name -eq 'codex') }

# Кандидати за порядком (Get-CascadePlan, queue_lanes.ps1 — той самий порядок читає claude_run.ps1 для простою).
# Під паузою Codex (`codex_pause_until` в ланцюг.json, Test-CodexPause) запасного Codex у каскаді нема: позначка agy на 0 % чекає
# скидання пулу (QUOTA0), а не витрачає Codex. Лише каскад: позначки з явною моделлю Codex Select-Engine не каскадує.
function Get-Cascade([string]$Model) {
    $codex = $(if ((Test-CodexFallback) -and -not (Test-CodexPause)) { $CodexFallbackModel } else { '' })
    @(Get-CascadePlan $Model $codex)
}

# Рушій наряду за позначкою й квотою пулів. Model — фактична модель (каскад); Quota — пулу першого кандидата, якщо всі
# на 0 % (Blocked); Exe $null — рушія нема на ноутбуці. -After — позначка чекала скидання до цього часу (unix): квоту
# читаємо, зчитану не раніше.
function Select-Engine($M, [long]$After = 0) {
    $e = Get-Engine $M.Model
    $unknown = [pscustomobject]@{ Known = $false; Blocked = $false; Group = ''; ResetMin = -1; ResetAt = 0L; Left = -1 }
    if ($e.Name -ne 'agy') {
        # `codex exec` не має документованого способу прочитати залишок без ходу: квота невідома, 429 ловить Get-ErrorCode.
        return [pscustomobject]@{ Engine = $e; Exe = (Find-CodexExe); Quota = $unknown; Model = $M.Model }
    }
    $first = $null
    foreach ($cand in (Get-Cascade $M.Model)) {
        $ce = Get-Engine $cand
        if ($ce.Name -eq 'codex') {
            $cx = Find-CodexExe
            if ($cx) {
                Write-Log "рушій: пули agy на 0 % — Codex, модель $cand"
                return [pscustomobject]@{ Engine = $ce; Exe = $cx; Quota = $unknown; Model = $cand }
            }
            continue
        }
        $q = Get-Quota $cand -After $After
        if ($cand -ne $M.Model -and $null -ne $script:AgyModels -and @($script:AgyModels) -notcontains $cand) {
            Write-Log "каскад: $cand нема в agy models — пропущено"
            continue
        }
        if ($null -eq $first) { $first = $q }
        if ($q.Blocked) { Write-Log "каскад: $cand на 0 % (група $($q.Group))"; continue }
        if ($cand -ne $M.Model) { Write-Log "рушій: каскад $($M.Model) -> $cand" }
        return [pscustomobject]@{ Engine = $ce; Exe = $script:Agy; Quota = $q; Model = $cand }
    }
    [pscustomobject]@{ Engine = $e; Exe = $script:Agy; Quota = $(if ($first) { $first } else { $unknown }); Model = $M.Model }
}

# Скидання квоти Codex з тексту відмови (unix) або 0 — CLI його не дав. Розпізнає «try again in 2 days 3 hours 5 minutes»,
# «resets_in_seconds: N», «resets_at: <unix>» і те, що друкує сам CLI (0.167): «try again at 3:42 PM» (сьогодні) чи
# «try again at Nov 12th, 2026 3:42 PM» — місцевий час тієї ж машини, CLI форматує його за системним поясом, як і ця
# обгортка; час, що вже минув, — невідомий (0).
function Get-CodexReset([string]$Text) {
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $t = Expand-JsonEscapes $Text
    if ($t -match '(?i)resets?_in_seconds"?\s*[:=]\s*([0-9]{1,9})') { return $now + [long]$Matches[1] }
    if ($t -match '(?i)resets?_at"?\s*[:=]\s*([0-9]{10})\b') { return [long]$Matches[1] }
    if ($t -match '(?i)try again in ((?:[0-9]+\s*(?:days?|hours?|hrs?|minutes?|mins?|seconds?|secs?)[\s,and]*)+)') {
        $sec = 0L
        foreach ($p in [regex]::Matches($Matches[1], '(?i)([0-9]+)\s*(d|h|m|s)')) {
            $sec += [long]$p.Groups[1].Value * @{ d = 86400; h = 3600; m = 60; s = 1 }[$p.Groups[2].Value.ToLowerInvariant()]
        }
        if ($sec -gt 0) { return $now + $sec }
    }
    if ($t -match '(?i)try again at ((?:[A-Za-z]{3} [0-9]{1,2}(?:st|nd|rd|th), [0-9]{4} )?[0-9]{1,2}:[0-9]{2} [AP]M)') {
        $local = [regex]::Replace($Matches[1], '(?<=[0-9])(?:st|nd|rd|th)', '')
        $ci = [System.Globalization.CultureInfo]::InvariantCulture
        $dt = [datetime]::MinValue
        # Час без дати CLI друкує лише для сьогоднішнього скидання — TryParseExact бере сьогоднішню дату.
        if ([datetime]::TryParseExact($local, 'MMM d, yyyy h:mm tt', $ci, 'None', [ref]$dt) -or
            [datetime]::TryParseExact($local, 'h:mm tt', $ci, 'None', [ref]$dt)) {
            $at = ([DateTimeOffset]$dt).ToUnixTimeSeconds()
            if ($at -gt $now) { return $at }
        }
    }
    0
}

# Останній вимір Codex (`limits` у quota-codex.json): $true, коли він має вікна й у кожному залишок більший за нуль. Тоді відмова
# без часу скидання — збій рушія, а не вичерпана квота: справжню відмову Codex подає з часом скидання (Get-CodexReset). Нуль у
# вікні, невимірене чи порожнє — $false: вимір нічого не доводить, відмова лишається квотою. Ту саму перевірку веде
# Test-CodexMeasuredLeft у wrapper_chain.ps1 (публікатор не вантажить цього файлу).
function Test-CodexMeasuredLeft($Limits) {
    $any = $false
    foreach ($l in @($Limits)) {
        foreach ($w in @(Get-JsonProp $l 'windows')) {
            if ($null -eq $w) { continue }
            $left = 0.0
            if (-not [double]::TryParse([string](Get-JsonProp $w 'left'), 'Float', [cultureinfo]::InvariantCulture, [ref]$left) -or $left -le 0) { return $false }
            $any = $true
        }
    }
    $any
}

# Каталог даних Codex: `CODEX_HOME`, інакше `.codex` профілю (так його шукає сам Codex).
function Get-CodexHome {
    if ($env:CODEX_HOME) { return $env:CODEX_HOME }
    Join-Path ([Environment]::GetFolderPath('UserProfile')) '.codex'
}

# Квота Codex, записана раніше (refused/reset — відмова, read/limits — вимір): файл читає й пише лише цей планувальник.
function Read-CodexQuota {
    $q = [ordered]@{}
    try {
        $o = (Read-FileText (Join-Path $RunsDir 'quota-codex.json')) | ConvertFrom-Json
        foreach ($p in $o.PSObject.Properties) { $q[$p.Name] = ConvertTo-PlainJson $p.Value }
    } catch { $null = $_ }
    $q
}

# Залишок квоти Codex: `codex exec --json` його не друкує (події — лише turn.completed.usage), але кожен хід дописує в журнал
# сесії `<CODEX_HOME>\sessions\<рік>\<міс>\<день>\rollout-*.jsonl` рядок {"timestamp", "type":"event_msg", "payload":{"type":
# "token_count", "info", "rate_limits":{"limit_id", "primary", "secondary", "plan_type"}}}, де вікно — {"used_percent" (0-100),
# "window_minutes", "resets_at" (unix, секунди)} (codex-rs: protocol.rs RateLimitSnapshot/RateLimitWindow). Беремо найновіший
# такий рядок на `limit_id` із журналів, дописаних не раніше $Since (UTC); числа — як їх дав Codex, без підстановок.
# Курсор читання (New-CodexCursor) ділять усі виклики одного ходу: журнал сесії сягає сотень МБ, тож кожен виклик дочитує лише
# дописане після попереднього (позиція байтів, стан декодера й недочитаний хвіст рядка — на файл), а найновіший рядок на
# `limit_id` лежить у курсорі. Без курсора — одноразове читання з початку.
function New-CodexCursor([datetime]$Since) {
    @{ Since = $Since; Files = @{}; Found = @{}; Changed = $false }
}

# Один рядок журналу сесії -> {At, Id, Windows} або $null (не token_count із rate_limits, обірваний JSON, без часу чи вікон).
function ConvertFrom-RateLimitLine([string]$Line) {
    if (-not $Line.Contains('"token_count"') -or -not $Line.Contains('"rate_limits"')) { return $null }
    # Рядок — JSON будь-якого виду (serde друкує компактно, але від пробілів читач не залежить); обірваний рядок
    # дописуваного журналу пропускаємо. PowerShell 7 віддає ISO-час уже як [datetime], 5.1 — рядком.
    try { $ev = $Line | ConvertFrom-Json } catch { return $null }
    $ts = Get-JsonProp $ev 'timestamp'
    $at = [datetime]::MinValue
    if ($ts -is [datetime]) { $at = $ts.ToUniversalTime() }
    elseif (-not [datetime]::TryParse([string]$ts, [cultureinfo]::InvariantCulture, 'AssumeUniversal,AdjustToUniversal', [ref]$at)) { return $null }
    $rl = Get-JsonProp (Get-JsonProp $ev 'payload') 'rate_limits'
    if ($null -eq $rl) { return $null }
    $id = [string](Get-JsonProp $rl 'limit_id')
    if ($id -cnotmatch '^[A-Za-z0-9_.-]{1,40}$') { $id = 'codex' }
    $wins = @(foreach ($name in @('primary', 'secondary')) {
        $w = Get-JsonProp $rl $name
        # Windows PowerShell 5.1 віддає дробове число з JSON десятковим, PowerShell 7 — double: розбираємо рядок.
        $used = 0.0
        if ($null -eq $w -or -not [double]::TryParse([string](Get-JsonProp $w 'used_percent'), 'Float', [cultureinfo]::InvariantCulture, [ref]$used)) { continue }
        $min = Get-JsonProp $w 'window_minutes'; $ra = Get-JsonProp $w 'resets_at'
        [ordered]@{ m = $(if ($min -is [int] -or $min -is [long]) { [long]$min } else { 0 }); used = [Math]::Round($used, 1)
            left = [int][Math]::Max(0, [Math]::Round(100 - $used))
            reset = $(if ($ra -is [int] -or $ra -is [long]) { Get-UtcStamp ([DateTimeOffset]::FromUnixTimeSeconds([long]$ra).UtcDateTime) } else { '' }) }
    })
    if ($wins.Count -eq 0) { return $null }
    [pscustomobject]@{ At = $at; Id = $id; Windows = $wins }
}

# -Flush: недописаний хвіст журналу (рядок без переносу) теж рядок — для останнього читання ходу; між читаннями хвіст чекає
# дописування, а не рахується обірваним.
function Read-CodexRateLimits([datetime]$Since, $Cursor = $null, [switch]$Flush) {
    if ($null -eq $Cursor) { $Cursor = New-CodexCursor $Since; $Flush = $true }
    $root = Join-Path (Get-CodexHome) 'sessions'
    if (-not (Test-Path -LiteralPath $root)) { return @() }
    $buf = New-Object byte[] 1048576
    foreach ($f in @(Get-ChildItem -LiteralPath $root -Recurse -Filter 'rollout-*.jsonl' -File | Where-Object { $_.LastWriteTimeUtc -ge $Since })) {
        $st = $Cursor.Files[$f.FullName]
        if ($null -eq $st) { $st = @{ Pos = 0L; Dec = $script:Utf8.GetDecoder(); Tail = '' }; $Cursor.Files[$f.FullName] = $st }
        $fs = $null
        try {
            # Журнал може ще дописуватись іншим ходом: відкриваємо з FileShare.ReadWrite.
            $fs = New-Object System.IO.FileStream($f.FullName, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
            if ($fs.Length -lt $st.Pos) { $st.Pos = 0L; $st.Dec = $script:Utf8.GetDecoder(); $st.Tail = '' }
            [void]$fs.Seek($st.Pos, [System.IO.SeekOrigin]::Begin)
            $lines = New-Object System.Collections.Generic.List[string]
            while (($n = $fs.Read($buf, 0, $buf.Length)) -gt 0) {
                $st.Pos = $fs.Position
                $chars = New-Object char[] ($script:Utf8.GetMaxCharCount($n))
                $k = $st.Dec.GetChars($buf, 0, $n, $chars, 0)
                $parts = ($st.Tail + [string]::new($chars, 0, $k)).Split("`n")
                $st.Tail = $parts[$parts.Length - 1]
                for ($i = 0; $i -lt $parts.Length - 1; $i++) { $lines.Add($parts[$i]) }
            }
            if ($Flush -and $st.Tail) { $lines.Add($st.Tail); $st.Tail = '' }
            foreach ($line in $lines) {
                $r = ConvertFrom-RateLimitLine $line
                if ($null -eq $r) { continue }
                if ($Cursor.Found.ContainsKey($r.Id) -and $Cursor.Found[$r.Id].At -ge $r.At) { continue }
                $Cursor.Found[$r.Id] = $r
                $Cursor.Changed = $true
            }
        } catch { Write-Log "журнал Codex $($f.Name): $($_.Exception.Message)" }
        finally { if ($null -ne $fs) { $fs.Dispose() } }
    }
    @($Cursor.Found.Values | Sort-Object Id)
}

# Вимір під час і після ходу Codex (і успішного, і відмовленого): у quota-codex.json — вікна кожного `limit_id` і час запису Codex;
# відмова (refused/reset) там лишається. З курсором файл переписується лише коли в журналі з'явився новіший рядок: без нових
# рядків стан не міняється. Збій читання журналу ходу не ламає.
function Save-CodexRateLimits([datetime]$Since, $Cursor = $null, [switch]$Flush) {
    try {
        $snap = @(Read-CodexRateLimits $Since $Cursor -Flush:$Flush)
        if ($snap.Count -eq 0) { return }
        if ($null -ne $Cursor -and -not $Cursor.Changed) { return }
        $read = Get-UtcStamp (($snap | Sort-Object At -Descending | Select-Object -First 1).At)
        $limits = @(foreach ($s in $snap) { [ordered]@{ id = $s.Id; windows = $s.Windows } })
        Update-CodexQuota {
            param($q)
            # Паралельний слот міг уже записати новіший вимір: старішого поверх нього не кладемо.
            if ($q.Contains('read') -and [string]::CompareOrdinal([string]$q.read, $read) -gt 0) { return }
            $q.read = $read; $q.limits = $limits
        }
        if ($null -ne $Cursor) { $Cursor.Changed = $false }
    } catch { Write-Log "квота codex: $($_.Exception.Message)" }
}

# Зміна quota-codex.json під міжпроцесним замком: файл пишуть наряди всіх слотів Codex (вимір після ходу й відмова квоти),
# а Write-FileAtomic береже лише цілість заміни, не читання-зміну-запис. Той самий замок-файл (Open-Lock, FileShare None),
# що й інші замки обгортки; зайнятий — чекаємо, але не довше за завислість Codex (-CodexStallMinutes: власник замка, що
# мовчить стільки, завис); замок звільняє й ОС, коли власник помер.
function Update-CodexQuota([scriptblock]$Change) {
    if (-not (Test-Path -LiteralPath $RunsDir)) { throw "нема теки $RunsDir" }
    $until = [datetime]::UtcNow.AddMinutes($CodexStallMinutes)
    $lock = Open-Lock (Join-Path $RunsDir 'quota-codex.lock')
    while ($null -eq $lock) {
        if ([datetime]::UtcNow -ge $until) { throw "замок quota-codex.lock зайнятий понад $CodexStallMinutes хв" }
        Start-Sleep -Milliseconds 1
        $lock = Open-Lock (Join-Path $RunsDir 'quota-codex.lock')
    }
    try {
        $q = Read-CodexQuota
        & $Change $q
        Write-FileAtomic (Join-Path $RunsDir 'quota-codex.json') ($q | ConvertTo-Json -Compress -Depth 5)
    } finally { $lock.Dispose() }
}

# --- прогін agy ---------------------------------------------------------------------------------------------------

# Роль агента Codex — з рядка «Роль — …» наряду (перший, з першої колонки): ПЕРЕВІРКА за `аудит/ПЕРЕВІРКА.md`;
# нема чи інша — виконавець. Рядки всередині огороджених блоків (```/~~~, зокрема незакритого) — приклад, а не мета наряду;
# слово ролі не має продовжуватись літерою чи цифрою, кінець тексту без переносу рядка допустимий.
function Get-TaskRole([string]$TaskText) {
    $body = [regex]::Replace($TaskText, '(?ms)^[ \t]*(`{3,}|~{3,}).*?(?:^[ \t]*\1[ \t\r]*$|\z)', '')
    if ($body -cmatch '(?m)^Роль — (ВИКОНАВЕЦЬ|ПЕРЕВІРКА)(?![\p{L}\p{N}_-])') { return $Matches[1] }
    'ВИКОНАВЕЦЬ'
}

function Get-Prompt($M, [string]$TaskText, [string]$EngineName = 'agy', [string]$TaskDir = '', [string]$MergeStep = '') {
    $taskSource = Get-TaskSource $M
    $branch = "gemini/$($M.Slug)"
    $adapter = $(if ($EngineName -eq 'codex') { 'адаптер — лише цей текст' } else { 'адаптер середовища — `GEMINI.md`' })
    $role = $(if ($EngineName -eq 'codex') { Get-TaskRole $TaskText } else { 'ВИКОНАВЕЦЬ' })
    $roleText = $(if ($role -eq 'ПЕРЕВІРКА') { 'перевірка' } else { 'виконавець' })
    $roleFile = $(if ($role -eq 'ПЕРЕВІРКА') { 'ПЕРЕВІРКА' } else { 'ВИКОНАВЕЦЬ' })
    $commitRule = $(if ($role -eq 'ПЕРЕВІРКА') {
        "звіт перевірки (вердикт, докази, вади) — файл, який називає наряд, у цій гілці;`n  тілом останнього коміту — його підсумок: диспетчер відкриє PR саме з нього."
    } else {
        "звіт ролі (що зроблено, ДО -> ПІСЛЯ, вади поза мірилом) — тілом`n  останнього коміту: диспетчер відкриє PR саме з нього."
    })
@"
Ти — $roleText за ``AGENTS.md`` і ``аудит/$roleFile.md``; $adapter. Ізоляцію ОС уже
перевірила обгортка. Тебе запустила обгортка М.2 без людини: питань не став, відповіді не буде.

- Наряд — ``$taskSource`` з ``main`` на коміті $($M.Sha); повний текст — нижче між рисками.
- Гілку ``$branch`` уже вибрано: працюй і коміть лише в ній. Не пуш і не створюй бандла — це робить обгортка.
$(if ($TaskDir) { '- ' + ((Get-TaskDirText $TaskDir) -replace "`n", "`n  ") })
  Файлів ``.github/`` і ``аудит/адаптери/gemini/`` не змінюй: таку гілку не опублікують.$(if ($MergeStep) { "`n- " + $MergeStep })
- Кожну команду виконуй на передньому плані й чекай її завершення: фонове завдання зупиняється разом із ходом, а
  звіт без результату — кинутий прогін.
- Коміть після кожного завершеного кроку; $commitRule
- Останній рядок відповіді — рівно один із двох:
  НОУТБУК ГОТОВО $branch <повний SHA голови гілки>
  ЗАБЛОКОВАНО: <що саме й чого чекаєш> — і зроблене до того закомічене.

----- НАРЯД -----
$TaskText
----- КІНЕЦЬ НАРЯДУ -----
"@
}

function Get-Facts($M, [string]$Start, [string]$Dir = '', [switch]$RefsOnly) {
    <# Факти гілки наряду: голова, коміти поверх $Start, а в робочому дереві — чи воно на гілці й скільки в ньому незакомічених
    файлів. Дерево — $Dir (копія задачі), без нього $RepoDir: у процесі наряду це вже копія, а клон планувальника робочого
    дерева не має (`git status` у ньому падає), тож планувальник називає копію прогону (Get-RunCopyRepo). Посилання й
    об'єкти копії й клону спільні. $RefsOnly — лише голова й коміти, коли копії вже нема: OnBranch тоді $false, Dirty -1. #>
    $branchRef = "refs/heads/gemini/$($M.Slug)"
    $head = Get-RefSha $branchRef
    $cur = ''; $dirty = -1
    if (-not $RefsOnly) {
        $cur = (Invoke-Git @('symbolic-ref', '-q', 'HEAD') -AllowFail -Dir $Dir).Out.Trim()
        $st = (Invoke-Git @('status', '--porcelain', '-z', '--untracked-files=normal') -Dir $Dir).Out
        $dirty = @($st -split "`0" | Where-Object { $_ }).Count
    }
    $ahead = 0
    if ($head) { $ahead = [int](Invoke-Git @('rev-list', '--count', "$Start..$head")).Out.Trim() }
    [pscustomobject]@{ Head = $head; OnBranch = ($cur -eq $branchRef); Dirty = $dirty; Ahead = $ahead }
}

function Get-RunCopyRepo([string]$Id) {
    <# Робоче дерево копії задачі прогону (`$RunsDir/w/<id>/repo`) чи '', коли копії вже нема. #>
    if (-not $Id) { return '' }
    $repo = Join-Path (Join-Path (Join-Path $RunsDir 'w') $Id) 'repo'
    if (Test-Path -LiteralPath (Join-Path $repo '.git')) { $repo } else { '' }
}

function Get-RunStart([string]$Published, [string]$Main, [hashtable]$Resume) {
    <# Звідки йде прогін наряду: Start — голова, з якої починає агент; Base — основа доставки, від якої рахують зроблене
    (Get-Facts, бандл, звіт ГОТОВО) і яку Get-RunDelivered вважає доставленою; Attempt — Get-AttemptStart нової спроби
    ($null — повтор). Повтор після чекання — від голови попередньої спроби ($Resume.head), коли опублікована гілка
    $Published — її предок (інакше NOT_FF), з основою, яку записала перша спроба ($Resume.base); основи нема чи вона не
    предок голови (сон: голова вже опублікована; чекання давнішої обгортки) — опублікована гілка, без неї $Main.
    Від голови повтору рахувати не можна: повтор без нових комітів мав 0 комітів, бандла не робив, а чекання писало
    порожню голову — коміти попередньої спроби не публікувались і губились. #>
    $wh = [string]$Resume.head
    if ($wh -match '^[0-9a-f]{40}$' -and (Get-RefSha $wh) -and (-not $Published -or (Invoke-Git @('merge-base', '--is-ancestor', $Published, $wh) -AllowFail).Code -eq 0)) {
        $base = [string]$Resume.base
        if ($base -notmatch '^[0-9a-f]{40}$' -or -not (Get-RefSha $base) -or (Invoke-Git @('merge-base', '--is-ancestor', $base, $wh) -AllowFail).Code -ne 0) {
            $base = $(if ($Published) { $Published } else { $Main })
        }
        return [pscustomobject]@{ Start = $wh; Base = $base; Attempt = $null }
    }
    # Нова спроба, не повтор: гілка попередньої — лише коли не злита; злита чи відсутня — від свіжого main (Get-AttemptStart).
    $att = Get-AttemptStart $Published $Main
    [pscustomobject]@{ Start = $att.Start; Base = $att.Start; Attempt = $att }
}

function Get-RunDelivered([string]$Id, [string[]]$Also = @()) {
    <# Доставлене копії задачі прогону понад віддалені гілки (Remove-TaskCopy): те, що записано поза клоном, — голови бандла
    прогону (`<OutDir>\<id>.bundle`, `bundle list-heads`) і старт прогону з його результату (`<OutDir>\<id>.json`); $Also —
    те саме з пам'яті процесу наряду, поки результату нема (старт, голова чекання квоти в стані позначки).
    Старт — основа доставки (Get-RunStart): main чи опублікована гілка або злиття main обгорткою (без роботи агента).
    Голова попередньої спроби, з якої продовжив повтор, сюди не входить: вона доставлена, лише коли є в бандлі цього
    прогону чи в стані чекання. #>
    $out = @($Also | Where-Object { $_ })
    if (-not $Id) { return $out }
    $res = Join-Path $OutDir ($Id + '.json')
    if (Test-Path -LiteralPath $res -PathType Leaf) {
        try { $out += @([string](Get-JsonProp ((Read-FileText $res) | ConvertFrom-Json) 'start') | Where-Object { $_ }) }
        catch { Write-Log "доставлене ${Id}: результат не прочитано — $(ConvertTo-NoteText $_.Exception.Message)" }
    }
    $bundle = Join-Path $OutDir ($Id + '.bundle')
    if (Test-Path -LiteralPath $bundle -PathType Leaf) {
        $r = Invoke-Git @('bundle', 'list-heads', $bundle) -AllowFail
        if ($r.Code -eq 0) { $out += @([regex]::Matches($r.Out, '(?m)^([0-9a-f]{40,64}) ') | ForEach-Object { $_.Groups[1].Value }) }
        else { Write-Log "доставлене ${Id}: голови бандла не прочитано — код $($r.Code): $(ConvertTo-NoteText $r.Err)" }
    }
    $out
}

# Рядок звіту без Markdown-обрамлення (`**…**`, зворотні лапки): єдине правило приймання звіту й пошуку його
# ЗАБЛОКОВАНО в причині кінця; його повторює `рядок_звіту` у аудит/витрати/…/вивантажити.py.
function Get-ReportLine([string]$Line) { $Line.Trim().Trim('`', '*', ' ') }

# Останній рядок ЗАБЛОКОВАНО хвоста звіту (за нормалізацією приймання) чи $null.
function Get-BlockedLine([string]$Tail) {
    $line = @($Tail -split "`n" | ForEach-Object { Get-ReportLine $_ } | Where-Object { $_ -cmatch '^ЗАБЛОКОВАНО' } | Select-Object -Last 1)
    if ($line.Count) { [string]$line[0] } else { $null }
}

# Звіт агента -> DONE, BLOCKED або NONE; приймається лише те, що збіглося з гілкою.
function Test-Report($M, [string]$Start, [string]$Response) {
    $lines = @($Response -split "`r?`n" | Where-Object { $_.Trim() })
    $last = ''
    if ($lines.Count -gt 0) { $last = Get-ReportLine $lines[-1] }
    $f = Get-Facts $M $Start
    $kind = 'NONE'
    $claimed = ''
    $done = '^НОУТБУК ГОТОВО gemini/' + [regex]::Escape($M.Slug) + ' ([0-9a-f]{40})$'
    if ($last -match $done) { $kind = 'DONE'; $claimed = $Matches[1] }
    elseif ($last -match '^ЗАБЛОКОВАНО:') { $kind = 'BLOCKED' }
    # ЗАБЛОКОВАНО без комітів приймається: зробленого може не бути; ГОТОВО — лише з комітом і точним SHA.
    $ok = $f.OnBranch -and $f.Dirty -eq 0
    if ($kind -eq 'DONE') { $ok = $ok -and $f.Ahead -gt 0 -and ($claimed -eq $f.Head) }
    [pscustomobject]@{ Kind = $kind; Accepted = ($kind -ne 'NONE' -and $ok); Facts = $f; Claimed = $claimed }
}

function Get-Nudge($M, $Check, [string]$Why) {
    $branch = "gemini/$($M.Slug)"
    $f = $Check.Facts
    $facts = "Факти обгортки: поточна гілка — $(if ($f.OnBranch) { $branch } else { 'інша' }); голова $branch — " +
        "$(if ($f.Head) { $f.Head } else { 'нема' }); нових комітів — $($f.Ahead); незакомічених файлів — $($f.Dirty)."
    $head = switch ($Why) {
        'mismatch' { 'Звіт не збігся з гілкою.' }
        'timeout' { 'Хід перевищив межу часу й зупинений обгорткою.' }
        'eof' { 'Процес agy перервався; це та сама розмова.' }
        'print_timeout' { 'Хід зупинив таймер agy: ноутбук спав чи стояв без світла; процес піднято знову, це та сама розмова.' }
        'network' { 'Хід обірвав обрив мережі; мережа є знову, процес піднято знову — це та сама розмова й та сама робоча копія.' }
        default { 'Хід закінчився без звіту.' }
    }
@"
$head $facts
Якщо запускав фонове завдання — воно могло зупинитись: перевір, що зроблено, доведи роботу на передньому плані,
закоміть у $branch. Останній рядок — як у наряді: ``НОУТБУК ГОТОВО $branch <повний SHA>`` або ``ЗАБЛОКОВАНО: …``.
"@
}

# Рядки подій `--json` приходять з екрануванням JSON (`\u0027` замість апострофа, `\"`); клас відмови шукаємо в розкодованому
# тексті, а не в сирому: інакше межа слова біля `\u0027max\u0027` ламається. Розкодування не залежить від того, чи рядок
# події цілий (хвіст виводу обрізаний по символах) — тому це підстановка, а не ConvertFrom-Json.
function Expand-JsonEscapes([string]$Text) {
    $t = [regex]::Replace($Text, '\\u([0-9a-fA-F]{4})', { param($m) [string][char][Convert]::ToInt32($m.Groups[1].Value, 16) })
    $t = [regex]::Replace($t, '\\[nrt]', ' ')
    [regex]::Replace($t, '\\(["\\/])', '$1')
}

function Get-ErrorCode([string]$Text, [string]$EngineName = 'agy', [string]$Effort = '') {
    $Text = Expand-JsonEscapes $Text
    if ($Text -match 'invalid model selection|not recognized as a known model') { return 'MODEL_INVALID' }
    # Codex не приймає зусилля з позначки: помилка конфігурації `model_reasoning_effort`, відповідь API про `reasoning.effort`
    # або відповідь «Invalid/Unsupported value … Supported values are: …», де названо надіслане зусилля чи перелік зусиль
    # (сервер параметра в тексті не називає). Чужа «Unsupported value: temperature» зусиллям не вважається.
    if ($EngineName -eq 'codex') {
        $badValue = $Text -match '(?:Invalid|Unsupported) value|unknown variant'
        $namesEffort = $Effort -and ($Text -cmatch ('(?<![\p{L}\p{N}_-])' + [regex]::Escape($Effort) + '(?![\p{L}\p{N}_-])'))
        $listsEfforts = $Text -cmatch ('Supported values are:.*(?<![\p{L}\p{N}_-])(?:xhigh|minimal)(?![\p{L}\p{N}_-])')
        if ($Text -match 'reasoning[._ -]?effort' -or ($badValue -and ($namesEffort -or $listsEfforts))) { return 'EFFORT_INVALID' }
    }
    # Обрив мережі — раніше за квоту: `/usage` без мережі несе «quota summary» у власному тексті (Test-NetworkFailure, wrapper_health.ps1).
    if (Test-NetworkFailure $Text) { return 'NETWORK' }
    # 429 — код HTTP, окреме число: у ідентифікаторі, хеші чи довшому числі події (`…a4290…`, `1429`) це не відмова за лімітом.
    if ($Text -match '(?<![\p{L}\p{N}_-])(?<![0-9][.,])429(?![\p{L}\p{N}_-])(?![.,][0-9])|RESOURCE_EXHAUSTED|[Qq]uota|[Uu]sage limit|[Rr]ate limit') { return 'QUOTA' }
    # Збій оновлення токена (Go oauth2: `oauth2: cannot fetch token`, `invalid_grant`, «Token has been expired or revoked») — той самий
    # вихід з акаунта: сам по собі, у формі url.Error `<метод> "<адреса>": oauth2: …`, мережею не є (Test-NetworkFailure його не бере).
    if ($Text -match 'authentication required|[Nn]ot logged in|[Pp]lease (?:log ?in|sign in)|authentication_error|\b401\b|oauth2: cannot fetch token|invalid_grant|Token has been expired or revoked') {
        # Без вузла оновлення входу свого рушія (EngineAuthHosts: agy — oauth2.googleapis.com, codex — auth.openai.com) рушій
        # не оновить токен і друкує те саме «потрібен вхід», що за справжнього виходу з акаунта: вхід злетів, лише коли цей
        # вузол досяжний просто зараз (перевірка саме тут, а не раніше: fetch проходу міг пройти за хвилину до обриву).
        if (-not (Test-EngineReachable $EngineName)) { Write-Log "$($EngineName.ToUpperInvariant()): текст «потрібен вхід», але вузла оновлення входу рушія нема — NETWORK, тривоги AUTH нема"; return 'NETWORK' }
        Add-HealthAlert 'AUTH' $EngineName.ToUpperInvariant(); return 'AUTH'
    }
    'AGY_ERROR'
}

function Get-AgyArgs($M, [string]$Conversation, [string[]]$Head) {
    $a = $Head + @('--output-format', $(if ($Mode -eq 'stream') { 'stream-json' } else { 'json' }),
        '--model', $M.Model, '--dangerously-skip-permissions')
    if ($Mode -eq 'stream') { $a = @('--input-format', 'stream-json') + $a }
    if (-not $NoPrintTimeoutFlag) { $a += @('--print-timeout', ('{0}m' -f [int][Math]::Ceiling($TurnMinutes))) }
    if ($Conversation) { $a += @('--conversation', $Conversation) }
    $a
}

# Один хід у режимі stream: подія result, eof (процес закінчився) або timeout.
function Wait-StreamResult($Run, [timespan]$Deadline) {
    while ($true) {
        if ($null -eq $Run.Pending) { $Run.Pending = $Run.Proc.StandardOutput.ReadLineAsync() }
        Wait-PowerPause
        $left = ($Deadline - (Get-AwakeTime)).TotalMilliseconds
        if ($left -le 0) { return [pscustomobject]@{ Kind = 'timeout'; Result = $null } }
        if (-not $Run.Pending.Wait([int][Math]::Min($left, 60000))) { continue }
        $line = $Run.Pending.Result
        $Run.Pending = $null
        if ($null -eq $line) { return [pscustomobject]@{ Kind = 'eof'; Result = $null } }
        [System.IO.File]::AppendAllText($Run.Log, $line + "`n", $script:Utf8)
        try { $ev = $line | ConvertFrom-Json } catch { continue }
        if (-not $ev.PSObject.Properties['event']) { continue }
        if ($ev.event -eq 'init' -and $ev.PSObject.Properties['conversation_id']) { $Run.Conversation = [string]$ev.conversation_id }
        if ($ev.event -eq 'result') {
            if ($ev.result.PSObject.Properties['conversation_id'] -and $ev.result.conversation_id) {
                $Run.Conversation = [string]$ev.result.conversation_id
            }
            return [pscustomobject]@{ Kind = 'result'; Result = $ev.result }
        }
    }
}

function Start-StreamRun($M, $Run) {
    $psi = New-StartInfo $script:Agy (Get-AgyArgs $M $Run.Conversation @()) $RepoDir
    $psi.RedirectStandardInput = $true
    # .NET Framework створює StandardInput з AutoFlush: BOM пишеться вже під час Start.
    $Run.Proc = Invoke-WithStdinUtf8 { Start-Tree $psi }
    $Run.Stdin = New-Object System.IO.StreamWriter($Run.Proc.StandardInput.BaseStream, $script:Utf8)
    # stderr — у файл теки прогону по мірі виводу, а не з пам'яті наприкінці: зняття дерева (сторож GPU) гасить і сам
    # процес наряду, тож Close-StreamRun не настає й текст рушія пропадає. Буфер файла 1 байт — кожен шматок одразу в ОС.
    $Run.ErrFile = New-Object System.IO.FileStream($Run.ErrLog, [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::ReadWrite, 1)
    $Run.Stderr = $Run.Proc.StandardError.BaseStream.CopyToAsync($Run.ErrFile)
    $Run.Pending = $null
}

function Close-StreamRun($Run) {
    if ($null -eq $Run.Proc) { return }
    # Дерево — разом із фоновими завданнями агента: інакше вони тримають файли клону до наступного прогону.
    Stop-Tree $Run.Proc
    try { [void]$Run.Stderr.Wait() } catch { Write-Log "stderr agy: $($_.Exception.Message)" }
    finally { if ($null -ne $Run.ErrFile) { $Run.ErrFile.Dispose(); $Run.ErrFile = $null } }
    $Run.Proc = $null
}

function Test-EngineTimerOut($Result) {
    <# Хід agy закінчив його власний таймер --print-timeout (подія result з finished_reason=print_timeout).
    agy рахує цей таймер годинником стіни, а межі обгортки — неспанням (Get-AwakeTime), тож після сну чи паузи без світла
    таймер рушія спливає посеред ходу, який за неспанням ледь почався. Процес після цього ходів не приймає: догонка в
    нього дала події error_message без тексту й мовчання до межі ходу. Сама пауза ознакою не є: сон без паузи (кришка на
    мережі) розводить годинники так само, а без сну таймер рушія спливає разом із межею ходу обгортки. #>
    [string](Get-JsonProp $Result 'finished_reason') -ceq 'print_timeout'
}

# Рушій без розмови (Codex): кожен хід — окремий процес; текст ходу — у файлі, аргумент без лапок і
# метасимволів cmd. Догонка несе повний наряд, бо нової розмови рушій не пам'ятає, а стан роботи — у гілці.
# Межі часу ходу нема: зупиняє лише завислість (Invoke-NativeUntilStall, -CodexStallMinutes) — вид ходу 'stall' — чи
# процес, що після події кінця ходу не виходить (там же).
# Прапори Codex `exec` -C/-m/-c/--json/-o/--dangerously-bypass-approvals-and-sandbox
# (https://learn.chatgpt.com/docs/developer-commands?surface=cli): обхід пісочниці Codex — лише тому, що ізоляція ОС
# (користувач gemini без прав і входів) уже стоїть, як вимагає документація («only inside an isolated runner»).
function Invoke-OneShotTurn($M, $Run, [string]$Text) {
    $Run.Turn++
    $file = Join-Path $Run.Dir ('turn{0}.md' -f $Run.Turn)
    $body = $(if ($Run.Turn -gt 1) { $Run.BasePrompt + "`n`n----- ПРОДОВЖЕННЯ -----`n" + $Text } else { $Text })
    [System.IO.File]::WriteAllText($file, $body, $script:Utf8)
    $short = "Прочитай файл $file і виконай його повністю"
    $outFile = Join-Path $Run.Dir ('turn{0}.out.md' -f $Run.Turn)
    $a = @('exec', '-C', $RepoDir, '-m', $Run.Engine.Model)
    if ($Run.Engine.Effort) { $a += @('-c', "model_reasoning_effort=$($Run.Engine.Effort)") }
    $a += @('--json', '-o', $outFile, '--dangerously-bypass-approvals-and-sandbox', $short)
    $began = [datetime]::UtcNow
    $cursor = New-CodexCursor $began
    $r = Invoke-NativeUntilStall $Run.Exe $a $RepoDir $CodexStallMinutes $Run.Log (Join-Path $Run.Dir 'codex.events.tsv') $outFile $cursor
    # Час, коли процес Codex віддав відповідь: з ним claude-run порівнює відмову іншого слота (не з ended_utc наряду, що ставиться
    # після фактів, збірки й супровідних файлів).
    $answered = Get-UtcStamp (Get-Date)
    Save-CodexRateLimits $began $cursor -Flush
    [System.IO.File]::AppendAllText($Run.ErrLog, $r.Err, $script:Utf8)
    if ($r.Stalled) {
        Write-Log "codex: нових подій нема понад $CodexStallMinutes хв — завислість, зупинено"
        return [pscustomobject]@{ Kind = 'stall'; Result = $null }
    }
    $resp = ''; $err = ''
    if (Test-Path -LiteralPath $outFile) { $resp = (Read-FileText $outFile) }
    if ($r.Code -ne 0) { $err = ($r.Err + "`n" + $r.Out.Substring([Math]::Max(0, $r.Out.Length - 2000))).Trim() }
    if ($r.Code -ne 0 -and -not $err) { $err = "код виходу $($r.Code)" }
    $res = [pscustomobject]@{ status = $(if ($err) { 'ERROR' } else { 'SUCCESS' }); response = $resp; error = $err; answered = $(if ($err) { '' } else { $answered }) }
    [pscustomobject]@{ Kind = 'result'; Result = $res }
}

function Invoke-Turn($M, $Run, [string]$Text, [timespan]$Deadline) {
    if ($Run.Engine.Name -ne 'agy') { return Invoke-OneShotTurn $M $Run $Text }
    if ($Mode -eq 'stream') {
        if ($null -eq $Run.Proc) { Start-StreamRun $M $Run }
        try {
            $Run.Stdin.Write('{"event":"user","message":{"content":' + (ConvertTo-JsonString $Text) + '}}' + "`n")
            $Run.Stdin.Flush()
        } catch { return [pscustomobject]@{ Kind = 'eof'; Result = $null } }
        $r = Wait-StreamResult $Run $Deadline
        # Хід, закінчений таймером рушія, теж закриває процес: наступний хід — новим процесом з --conversation (Start-StreamRun),
        # де таймер рушія знову повний, а розмова й копія задачі ті самі.
        if ($r.Kind -ne 'result' -or (Test-EngineTimerOut $r.Result)) { Close-StreamRun $Run }
        return $r
    }
    # Режим print: кожен хід — окремий процес; текст ходу — у файлі, аргумент без лапок і метасимволів cmd.
    $Run.Turn++
    $file = Join-Path $Run.Dir ('turn{0}.md' -f $Run.Turn)
    [System.IO.File]::WriteAllText($file, $Text, $script:Utf8)
    $short = "Прочитай файл $file і виконай його повністю"
    $minutes = ($Deadline - (Get-AwakeTime)).TotalMinutes
    if ($minutes -le 0) { return [pscustomobject]@{ Kind = 'timeout'; Result = $null } }
    # Запас 2 хв: agy має встигнути сам віддати конверт із conversation_id по своїй --print-timeout.
    $r = Invoke-Native $script:Agy (Get-AgyArgs $M $Run.Conversation @('-p', $short)) $RepoDir ($minutes + 2)
    [System.IO.File]::AppendAllText($Run.Log, $r.Out + "`n", $script:Utf8)
    [System.IO.File]::AppendAllText($Run.ErrLog, $r.Err, $script:Utf8)
    if ($r.TimedOut) { return [pscustomobject]@{ Kind = 'timeout'; Result = $null } }
    $json = @($r.Out -split "`n" | Where-Object { $_.Trim().StartsWith('{') })
    if ($json.Count -eq 0) { return [pscustomobject]@{ Kind = 'eof'; Result = $null } }
    try { $res = $json[-1] | ConvertFrom-Json } catch { return [pscustomobject]@{ Kind = 'eof'; Result = $null } }
    if ($res.PSObject.Properties['conversation_id'] -and $res.conversation_id) { $Run.Conversation = [string]$res.conversation_id }
    [pscustomobject]@{ Kind = 'result'; Result = $res }
}

# Прогін до прийнятого звіту, межі часу чи межі догонок. Повертає код, вид звіту, число ходів і id розмови agy.
# $Conversation — розмова agy, яку перервав обрив мережі (Enter-RunNetworkWait): перший хід — догонка в неї, а не наряд.
function Invoke-Agent($M, [string]$Start, [string]$Prompt, [string]$Dir, $Sel, [string]$Conversation = '') {
    $run = [pscustomobject]@{ Proc = $null; Stdin = $null; Stderr = $null; ErrFile = $null; Pending = $null; Conversation = $(if ($Sel.Engine.Name -ne 'agy') { 'oneshot' } else { $Conversation })
        Engine = $Sel.Engine; Exe = $Sel.Exe; BasePrompt = $Prompt
        Dir = $Dir; Log = (Join-Path $Dir 'agy.jsonl'); ErrLog = (Join-Path $Dir 'agy.stderr.txt'); Turn = 0
        Responses = New-Object System.Collections.Generic.List[string] }
    # Codex без межі часу всього й ходу (власник 26.10): його зупиняє лише завислість; `agy` — як було.
    $unlimited = ($Sel.Engine.Name -eq 'codex')
    # Межі — за часом неспання (Get-AwakeTime): сон ноутбука посеред ходу не закриває наряд як TIMEOUT.
    $deadline = $(if ($unlimited) { [timespan]::MaxValue } else { (Get-AwakeTime) + [timespan]::FromMinutes($TotalMinutes) })
    $text = $(if ($Sel.Engine.Name -eq 'agy' -and $Conversation) { Get-Nudge $M (Test-Report $M $Start '') 'network' } else { $Prompt })
    $turns = 0
    $answered = ''
    $nudges = 0
    $why = ''
    $afterTimer = $false  # попередній хід закінчив таймер рушія, цей — у новому процесі з --conversation
    $liveCorrection = $false
    $code = ''
    $engineErr = ''
    $report = 'NONE'
    try {
        while ($true) {
            $turnDeadline = $deadline
            if (-not $unlimited) {
                $turnDeadline = (Get-AwakeTime) + [timespan]::FromMinutes($TurnMinutes)
                if ($turnDeadline -gt $deadline) { $turnDeadline = $deadline }
            }
            $turns++
            $r = Invoke-Turn $M $run $text $turnDeadline
            if ($r.Kind -eq 'stall') { $code = 'STALL'; break }
            $why = $r.Kind
            if ($r.Kind -eq 'result') {
                $status = [string]$r.Result.status
                $resp = ''
                if ($r.Result.PSObject.Properties['response']) { $resp = [string]$r.Result.response }
                $run.Responses.Add($resp)
                if ($r.Result.PSObject.Properties['answered'] -and $r.Result.answered) { $answered = [string]$r.Result.answered }
                # Прийнятий звіт сильніший за статус: наступний виклик моделі після звіту міг упасти (мережа), а робота вже зроблена.
                $failed = $status -in @('ERROR', 'INVALID', 'CANCELED')
                $check = $null
                if (-not $failed -or $resp.Trim()) { $check = Test-Report $M $Start $resp }
                if ($failed) {
                    $err = ''
                    if ($r.Result.PSObject.Properties['error']) { $err = [string]$r.Result.error }
                    if ($null -eq $check -or -not $check.Accepted) {
                        $code = Get-ErrorCode $err $run.Engine.Name $run.Engine.Effort
                        $engineErr = $err
                        Write-Log "agy: статус $status ($code)"
                        break
                    }
                    Write-Log "agy: статус $status попри прийнятий звіт ($($check.Kind)) — звіт прийнято; помилка рушія: $(ConvertTo-NoteText $err)"
                }
                if ($check.Accepted) {
                    if ($check.Facts.Ahead -gt 0) {
                        $publication = Get-HeadLivePublication $check.Facts.Head
                        if ($publication.Bad.Count) {
                            if (-not $liveCorrection) {
                                $liveCorrection = $true
                                $text = Get-LiveCorrectionPrompt $publication
                                continue
                            }
                            $code = 'BLOCKED'; $report = 'BLOCKED'
                            $run.Responses.Add('ЗАБЛОКОВАНО: LIVE_AFTER_INVALID — ' + (($publication.Bad | ForEach-Object { $_.error }) -join '; '))
                            break
                        }
                    }
                    $code = $check.Kind; $report = $check.Kind; break
                }
                $why = $(if ($check.Kind -ne 'NONE') { 'mismatch' } elseif (Test-EngineTimerOut $r.Result) { 'print_timeout' } else { 'none' })
            }
            if ($liveCorrection) {
                $code = 'BLOCKED'; $report = 'BLOCKED'
                $run.Responses.Add('ЗАБЛОКОВАНО: LIVE_AFTER_INVALID — хід виправлення не дав прийнятого звіту')
                break
            }
            # Новий процес після таймера рушія теж без result (процес упав чи мовчить до межі ходу) — розмова не продовжується;
            # кінець AGY_ERROR, а не нові догонки: прогін, що перетнув сон, публікатор один раз повертає в чергу (Request-SleepRetry).
            if ($afterTimer -and $r.Kind -ne 'result') {
                $code = 'AGY_ERROR'
                Write-Log "agy: процес з --conversation після таймера рушія закінчив хід без result ($($r.Kind)) — кінець прогону"
                break
            }
            $afterTimer = ($why -eq 'print_timeout')
            # Без id розмови догонка пішла б у нову розмову без наряду.
            if (($r.Kind -ne 'result' -or $afterTimer) -and -not $run.Conversation) {
                $code = $(if ($r.Kind -eq 'timeout') { 'TIMEOUT' } else { 'AGY_ERROR' })
                Write-Log "agy: $why без id розмови — догонки нема"
                break
            }
            if ((Get-AwakeTime) -ge $deadline) { $code = 'TIMEOUT'; break }
            if ($nudges -ge $MaxNudges) { $code = 'NO_REPORT'; break }
            $nudges++
            $text = Get-Nudge $M (Test-Report $M $Start '') $why
            if ($afterTimer) { Write-Log "agy: хід закінчив таймер рушія --print-timeout (годинник стіни; сон чи пауза живлення) — процес закрито, догонка — новим процесом з --conversation" }
            Write-Log "догонка $nudges ($why)"
        }
    } finally {
        Close-StreamRun $run
    }
    $tail = (($run.Responses -join "`n") -split "`r?`n" | Select-Object -Last 60) -join "`n"
    [pscustomobject]@{ Code = $code; Report = $report; Turns = $turns; Answer = $answered; Tail = $tail; Why = [string]$why; EngineErr = $engineErr; ErrLog = $run.ErrLog
        Conversation = $(if ($run.Engine.Name -eq 'agy') { [string]$run.Conversation } else { '' }) }
}

# Коди кінця без звіту агента, чию причину знає лише рушій: його текст помилки (stderr, остання подія `error`) інакше
# лишається в теці прогону користувача gemini, якої ніхто, крім нього, не читає.
$script:EngineErrorCodes = @('AGY_ERROR', 'TIMEOUT', 'QUOTA', 'AUTH', 'NETWORK', 'EFFORT_INVALID', 'MODEL_INVALID')

# Хвіст тексту помилки рушія для кінця без звіту: текст статусу result, а нема його (процес упав, eof, межа часу) — stderr
# з теки прогону; рядків — стільки ж, скільки в хвості відповідей агента. Для інших кодів порожньо.
function Get-EngineError($Res) {
    if ($Res.Code -notin $script:EngineErrorCodes) { return '' }
    $text = [string]$Res.EngineErr
    if (-not $text.Trim()) { try { $text = (Read-FileText $Res.ErrLog) } catch { $text = '' } }
    (($text -split "`r?`n") | Select-Object -Last 60) -join "`n"
}

# Причина помилки рушія для #1856 і результату: останній непорожній рядок тексту, пропущений крізь Get-FailReason
# (шляхи профілю, облікові дані в URL і ключі прибрано; один рядок, межа приміток). Репозиторій відкритий, тож у публічний
# запис іде лише цей рядок, а повний хвіст лежить у <id>.tail.txt теки обміну.
function Get-EngineErrorReason([string]$ErrorTail) {
    $line = @((Expand-JsonEscapes $ErrorTail) -split "`n" | Where-Object { $_.Trim() } | Select-Object -Last 1)
    if ($line.Count) { Get-FailReason $line[0] } else { '' }
}

# Доказ кінця CRASH для <id>.tail.txt: журнал `wrapper.log` і копії задач користувача gemini для інших закриті, тож без
# доказу в теці обміну причина падіння копії (прибирання чужим процесом, `git worktree prune`) лишалась невідомою.
function Get-LogSince([datetime]$Since) {
    <# Рядки wrapper.log від $Since (місцевий час) до кінця файла — усіх процесів: цього наряду (тег `[PID]`), планувальника
    (без тегу) й інших нарядів, бо причина збою може бути в чужому процесі. Рядок-продовження без мітки часу йде з
    попереднім. Файл читається без блокування записувачів. #>
    $from = $Since.ToString('yyyy-MM-dd HH:mm:ss', [Globalization.CultureInfo]::InvariantCulture)
    $rows = New-Object System.Collections.Generic.List[string]
    $fs = $null
    try {
        $fs = [IO.File]::Open((Join-Path $RunsDir 'wrapper.log'), [IO.FileMode]::Open, [IO.FileAccess]::Read, ([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
        $sr = New-Object IO.StreamReader($fs, $script:Utf8)
        $keep = $false
        while ($null -ne ($line = $sr.ReadLine())) {
            if ($line -match '^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ') { $keep = [string]::CompareOrdinal($line, 0, $from, 0, $from.Length) -ge 0 }
            if ($keep) { $rows.Add($line) }
        }
    } catch { $rows.Add("wrapper.log не прочитано: $($_.Exception.Message)") }
    finally { if ($fs) { $fs.Dispose() } }
    $rows.ToArray()
}

function Get-CopyState {
    <# Стан копії задачі на мить збою (до її прибирання): чи є `<копія>\repo\.git`, його рядок `gitdir:`, чи існує тека, на
    яку він указує, і що в ній лежить (імена верхнього рівня), службові теки клону `.git\worktrees` і
    `git worktree list --porcelain` клону. Збій читання лишається рядком у доказі: доказ не маскує падіння. #>
    $c = $script:TaskCopy
    if ($null -eq $c) { return @('копії задачі нема: збій до New-TaskCopy або копію вже закрито') }
    $out = New-Object System.Collections.Generic.List[string]
    try {
        $repo = Join-Path $c.Dir 'repo'
        $out.Add("копія $repo`: тека $(if (Test-Path -LiteralPath $repo -PathType Container) { 'є' } else { 'нема' })")
        $dotGit = Join-Path $repo '.git'
        if (Test-Path -LiteralPath $dotGit -PathType Leaf) {
            $text = (Read-FileText $dotGit).Trim()
            $out.Add(".git — файл: $text")
            $m = [regex]::Match($text, '^gitdir:\s*(.+)$')
            if ($m.Success) {
                $target = $m.Groups[1].Value.Trim()
                if (-not [IO.Path]::IsPathRooted($target)) { $target = Join-Path $repo $target }
                if (Test-Path -LiteralPath $target -PathType Container) {
                    $names = @(Get-ChildItem -LiteralPath $target -Force -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
                    $out.Add("службова тека $target`: є, вміст — $(if ($names.Count) { $names -join ', ' } else { 'порожня' })")
                } else { $out.Add("службова тека $target`: нема") }
            }
        } elseif (Test-Path -LiteralPath $dotGit -PathType Container) { $out.Add('.git — тека, не файл worktree') }
        else { $out.Add('.git: нема') }
        $wts = Join-Path (Join-Path $c.Clone '.git') 'worktrees'
        $listed = @($(if (Test-Path -LiteralPath $wts -PathType Container) { Get-ChildItem -LiteralPath $wts -Force -ErrorAction SilentlyContinue | ForEach-Object { $_.Name } }))
        $out.Add("клон $($c.Clone)\.git\worktrees`: $(if ($listed.Count) { $listed -join ', ' } else { 'порожньо чи нема' })")
    } catch { $out.Add("стан копії не прочитано: $($_.Exception.Message)") }
    # Окрема спроба: збій читання файлів не ховає git worktree list, а збій git не ховає прочитаного вище.
    try {
        $wl = Invoke-Git @('worktree', 'list', '--porcelain') -AllowFail -Dir $c.Clone
        $out.Add("git worktree list --porcelain (код $($wl.Code)):")
        $out.Add(([string]$wl.Out + [string]$wl.Err).TrimEnd())
    } catch { $out.Add("git worktree list --porcelain не виконано: $($_.Exception.Message)") }
    $out.ToArray()
}

function Get-CrashEvidence([datetime]$Since) {
    <# Доказ для `<id>.tail.txt`: журнал від старту прогону ($Since) і стан копії. Обсяг журналу — межа хвоста помилки
    рушія (Get-EngineError): остання частина, найближча до падіння. Увесь текст — крізь Hide-Private, як причина в
    #1856 (шляхи профілю — `~`, Bearer, JWT, ключі, облікові дані URL). Сам не падає. #>
    try {
        $log = @(Get-LogSince $Since) -join "`n"
        $tail = Get-EngineError ([pscustomobject]@{ Code = $script:EngineErrorCodes[0]; EngineErr = $log; ErrLog = '' })
        $text = @("----- доказ кінця CRASH: процес наряду PID $PID; журнал wrapper.log від $($Since.ToString('yyyy-MM-dd HH:mm:ss', [Globalization.CultureInfo]::InvariantCulture)), усі процеси -----",
            $tail, '----- стан копії задачі на мить збою -----', ((Get-CopyState) -join "`n")) -join "`n"
        Hide-Private $text
    } catch { Hide-Private "----- доказ кінця CRASH не зібрано: $($_.Exception.Message)" }
}

# Назви моделей з `agy models` (лише назви за шаблоном): диспетчер обере робочу без руки власника.
function Get-AgyModels {
    $r = Invoke-Native $script:Agy @('models') $RepoDir 2
    $names = foreach ($line in ($r.Out -split "`n")) {
        $w = ($line.Trim() -split '\s+')[0]
        if ($w -cmatch $script:ModelPattern) { $w }
    }
    @($names | Select-Object -Unique -First 20)
}

# Пули для диспетчера (pools.json у теці вихідних): версія agy, групи (ASCII-код, % залишку, хв до скидання, слова назви
# a-z0-9 — для Get-ModelGroups у ланцюзі), назви `agy models` за ModelPattern. Лише числа й назви за шаблоном; рядок
# із них складає gemini_publish.ps1 (слова назви в рядок не йдуть).
function Write-Pools($Version, $Usage, $Models) {
    $seen = @{}; $groups = @()
    foreach ($g in @(Merge-UsageWindows $Usage.Windows)) {
        $c = ConvertTo-GroupCode $g.Name
        if ($seen.ContainsKey($c)) { continue }
        $seen[$c] = 1
        $n = ($g.Name.ToLowerInvariant() -replace '[^a-z0-9]+', ' ').Trim()
        $groups += [ordered]@{ g = $c; left = [int]$g.Left; reset = [int]$g.ResetMin; n = $n.Substring(0, [Math]::Min(64, $n.Length)) }
    }
    $pm = @($Models | Where-Object { $_ -cmatch $script:PoolModelPattern } | Select-Object -First 6)
    $doc = [ordered]@{ v = 1; time = (Get-Date).ToString('s'); agy = $(if ($Version) { [string]$Version } else { '' }); groups = @($groups | Select-Object -First 6); models = $pm; unknown = (-not $Usage.Known) }
    Write-FileAtomic (Join-Path $OutDir 'pools.json') ($doc | ConvertTo-Json -Compress -Depth 4)
}

function Test-SleepRetryPath([string]$Path) {
    <# Доводить, що агент не може підмінити встановлений канал чи окремий дозвіл.
    Корінь має наявний ACL інсталяції; власник і писачі файла — лише писачі цього кореня.
    Відхиляємо також власність агента: власник може переписати DACL навіть без WriteData. #>
    try {
        $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
        $untrusted = @($identity.User.Value) + @($identity.Groups | ForEach-Object { $_.Value })
        $write = [Security.AccessControl.FileSystemRights]'WriteData,AppendData,WriteExtendedAttributes,WriteAttributes,Delete,ChangePermissions,TakeOwnership,DeleteSubdirectoriesAndFiles'
        $item = Get-Item -LiteralPath $UpdateRoot -ErrorAction Stop
        while ($null -ne $item) {
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { return $false }
            $item = $item.Parent
        }
        $rootAcl = Get-Acl -LiteralPath $UpdateRoot -ErrorAction Stop
        $owner = $rootAcl.GetOwner([Security.Principal.SecurityIdentifier]).Value
        if ($owner -in $untrusted) { return $false }
        $writers = @($owner)
        foreach ($rule in $rootAcl.Access) {
            if ($rule.AccessControlType -ne 'Allow' -or -not ($rule.FileSystemRights -band $write)) { continue }
            $sid = $rule.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value
            if ($sid -in $untrusted) { return $false }
            $writers += $sid
        }
        $file = Get-Item -LiteralPath $Path -ErrorAction Stop
        if ($file.Directory.FullName -cne [IO.Path]::GetFullPath($UpdateRoot) -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint)) { return $false }
        $acl = Get-Acl -LiteralPath $Path -ErrorAction Stop
        if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -notin $writers) { return $false }
        foreach ($rule in $acl.Access) {
            if ($rule.AccessControlType -ne 'Allow' -or -not ($rule.FileSystemRights -band $write)) { continue }
            if ($rule.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value -notin $writers) { return $false }
        }
        return $true
    } catch { return $false }
}

function Import-SleepRetries {
    <# Приймає запит публікатора лише після fetch опублікованої голови й кінця старого прогону. #>
    foreach ($file in @(Get-ChildItem -LiteralPath $UpdateRoot -Filter 'sleep-retry-*.json' -File -ErrorAction SilentlyContinue)) {
        try {
        if (-not (Test-SleepRetryPath $file.FullName) -or $file.Name -cnotmatch '^sleep-retry-([0-9]{8}-[0-9]{6}-[0-9a-f]{12})\.json$') { continue }
        $parent = $Matches[1]
        $request = (Read-FileText $file.FullName) | ConvertFrom-Json
        if ($request.parent -cne $parent -or $request.head -cnotmatch '^[0-9a-f]{40}$' -or $request.marker -cnotmatch '^[0-9a-f]{40}$' -or $request.sleep -cnotmatch '^[0-9a-f]{64}$') { continue }
        $matches = @(Get-Markers | Where-Object { $_.Valid -and $_.Name -ceq $request.queue -and $_.Sha -ceq $request.marker -and $script:Lanes -contains $_.Lane })
        if ($matches.Count -ne 1) { continue }
        $m = $matches[0]; $key = Get-MarkerKey $m
        $state = Get-StatePath $key
        $retry = $state + '.sleep.json'
        if (Test-Path -LiteralPath $retry) {
            $previous = (Read-FileText $retry) | ConvertFrom-Json
            # Стан WAIT міг не встигнути записатися до вимкнення.
            if ($previous.parent -cne $parent) { continue }
        }
        if (-not (Test-Path -LiteralPath $state) -or (Read-FileText $state) -cnotmatch ('^DONE ' + [regex]::Escape($parent) + ' (?:STALL|STALL_PUBLISHED|AGY_ERROR|BLOCKED|BLOCKED_PUBLISHED|INTERRUPTED)$')) { continue }
        if (Test-SlugBusy $m.Slug $script:Lanes) { continue }
        $head = Get-RefSha "refs/remotes/origin/gemini/$($m.Slug)"
        if (-not $head) { $head = Get-RefSha 'refs/remotes/origin/main' }
        if (-not $head -or (Invoke-Git @('merge-base','--is-ancestor',$request.head,$head) -AllowFail).Code -ne 0) { continue }
        Write-FileAtomic $retry ($request | ConvertTo-Json -Compress)
        # Лічильник сну незалежний від квоти: її повтори не витрачають і не скидають цей дозвіл.
        [void](Set-MarkerWait $m ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds()) @{group='SLEEP'; head=$head})
        Write-Log "сон: $($m.Name) повернено в чергу від опублікованої голови $head"
        } catch { Write-Log "запит повтору після сну $($file.Name) відкинуто: $($_.Exception.Message)" }
    }
}

function Get-SleepParent([string]$StatePath) {
    <# Дозвіл повтору переживає WAIT, STARTED і відмови за квотою. #>
    $path = $StatePath + '.sleep.json'
    if (Test-Path -LiteralPath $path) {
        $retry = (Read-FileText $path) | ConvertFrom-Json
        [string]$retry.parent
    } else { '' }
}


# --- один наряд ---------------------------------------------------------------------------------------------------

# Клас причини запуску без результату за кодом кінця — для тижневого розкладу витрат (`cause.json` теки прогону читає
# аудит/витрати/…/вивантажити.py). Класи: ноутбук і обгортка, умови наряду, модель, квота; код, що причини не визначає, — «невідомо».
$script:CauseOfCode = @{
    QUOTA = 'квота'; QUOTA_ZERO = 'квота'
    STALL = 'модель'; TIMEOUT = 'модель'; NO_REPORT = 'модель'
    BLOCKED = 'умови наряду'; STALE = 'умови наряду'; NOT_ON_MAIN = 'умови наряду'; NO_TASK_FILE = 'умови наряду'
    TASK_TOO_LONG = 'умови наряду'; PLAN_FAILED = 'умови наряду'; EMPTY_PLAN = 'умови наряду'
    MODEL_INVALID = 'умови наряду'; EFFORT_INVALID = 'умови наряду'; PLAN_WAIT = 'умови наряду'
    INTERRUPTED = 'ноутбук і обгортка'; CRASH = 'ноутбук і обгортка'; ENGINE_MISSING = 'ноутбук і обгортка'
    AUTH = 'ноутбук і обгортка'; NETWORK = 'ноутбук і обгортка'; REVIEW_API = 'ноутбук і обгортка'; COPY_FAILED = 'ноутбук і обгортка'
    RECORD_FAILED = 'ноутбук і обгортка'
}

function Get-BootUtc {
    <# Час старту ОС (UTC) чи $null: перерваний прогін, що почався до нього, обірвало перезавантаження. #>
    try { (Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).LastBootUpTime.ToUniversalTime() } catch { $null }
}

function Get-RunCause([string]$Code, [string]$Tail = '', [string]$Why = '', [string]$Started = '') {
    <# Клас і текст причини кінця. BLOCKED — рядок «ЗАБЛОКОВАНО» звіту ролі (LIVE_AFTER_INVALID пише обгортка за
    невалідний живий рядок агента — це модель); NO_REPORT після звіту, що не збігся з гілкою, — звіт не прийнято. #>
    if ($Code -eq 'DONE') { return [pscustomobject]@{ Class = ''; Text = '' } }
    $class = $(if ($script:CauseOfCode.ContainsKey($Code)) { $script:CauseOfCode[$Code] } else { 'невідомо' })
    # Порожній код дає лише зупинка конвеєра ззовні (catch не біжить, finally — так): процес наряду зупинили.
    if (-not $Code) { $class = 'ноутбук і обгортка' }
    $text = $(if ($Code) { $Code } else { 'код кінця порожній: процес наряду зупинено ззовні' })
    if ($Code -eq 'BLOCKED') {
        $line = Get-BlockedLine $Tail
        if ($null -ne $line) { $text = $line } else { $class = 'невідомо'; $text = 'BLOCKED без рядка ЗАБЛОКОВАНО' }
        if ($text -cmatch '^\s*ЗАБЛОКОВАНО: LIVE_AFTER_INVALID') { $class = 'модель' }
    }
    if ($Code -eq 'NO_REPORT') {
        if ($Why -eq 'mismatch') { $class = 'ноутбук і обгортка'; $text = 'NO_REPORT: звіт не прийнято — не збігся з гілкою' }
        else { $text = 'NO_REPORT: нема звіту за формою після догонок' }
    }
    if ($Code -eq 'INTERRUPTED') {
        $boot = Get-BootUtc
        $from = [datetime]::MinValue
        $text = $(if (-not $boot -or -not [datetime]::TryParse($Started, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind, [ref]$from)) { 'INTERRUPTED: процес наряду зник; старт ОС не прочитано' }
            elseif ($boot -gt $from.ToUniversalTime()) { "INTERRUPTED: перезавантаження ОС, старт $(Get-UtcStamp $boot)" }
            else { 'INTERRUPTED: процес наряду зник без перезавантаження ОС' })
    }
    [pscustomobject]@{ Class = $class; Text = (ConvertTo-NoteText $text) }
}

function Write-RunCause([string]$Id, [string]$Code, $Cause) {
    <# Причина в теці прогону `<id>\cause.json`; прогону без теки (відмова до старту) у вивантаженні нема. Збій запису
    лише в журнал: кінець наряду від причини не залежить. #>
    $dir = Join-Path $RunsDir $Id
    if (-not $Id -or -not (Test-Path -LiteralPath $dir -PathType Container)) { return }
    $c = [ordered]@{ code = $Code; class = $Cause.Class; text = $Cause.Text; utc = (Get-UtcStamp (Get-Date)) }
    try { Write-FileAtomic (Join-Path $dir 'cause.json') ($c | ConvertTo-Json -Compress) } catch { Write-Log "причина $Id не записана: $($_.Exception.Message)" }
}

# Кінець прогону: факти гілки, бандл (коли є нові коміти), стан у теці обміну. Спільне для звичайного кінця й
# для прогону, перерваного вимкненням чи сном ноутбука (тоді стан — `STARTED` із JSON).
# Порожній код — тіло Invoke-Task обірвано до кінця агента: вимкнення Windows зупиняє конвеєр, і виконується лише
# finally. Це той самий кінець, що й STARTED без живого процесу (Resume-Interrupted): INTERRUPTED, бандл зробленого й
# повтор після вимкнення в публікатора, а не «невідомий код» без назви наряду.
function Complete-Status($Status, [string]$StatePath, [string]$Tail, [datetime]$T0, [string]$Why = '', [string]$EngineError = '') {
    $script:BundleError = ''
    if (-not $Status.code) { $Status.code = 'INTERRUPTED' }
    try {
        if ($Status.start) {
            $slugObj = [pscustomobject]@{ Slug = $Status.slug }
            # Факти — з копії прогону (там робоче дерево); копії вже нема — лише посилання. Бандл будується з клону: гілка спільна.
            $copyRepo = Get-RunCopyRepo ([string]$Status.id)
            $f = Get-Facts $slugObj $Status.start $copyRepo -RefsOnly:(-not $copyRepo)
            $Status.head = $f.Head
            $Status.ahead = $f.Ahead
            if ($f.Ahead -gt 0) {
                $bundle = Join-Path $OutDir ($Status.id + '.bundle')
                # Позначка — опублікований коміт main, який публікатор уже отримує разом із чергою.
                # start може бути приватним злиттям, а origin/main — свіжішим за клон публікатора.
                $exclude = @("^$($Status.marker)")
                [void](Invoke-Git (@('bundle', 'create', '-q', ($bundle + '.part'), "refs/heads/gemini/$($Status.slug)") + $exclude))
                Move-Item -LiteralPath ($bundle + '.part') -Destination $bundle -Force
                $Status.bundle = $Status.id + '.bundle'
            }
        }
    } catch {
        Write-Log "бандл: $($_.Exception.Message)"
        # Збій чи непрочитані факти — зроблене лишилось лише в гілці й копії: кінець це каже, копію не прибирають
        # ($script:BundleError читають Close-StoppedRun і Resume-Interrupted).
        $script:BundleError = Get-FailReason $_
        if ($Status.code -in @('DONE', 'BLOCKED')) {
            $Status.code = 'CRASH'
            Add-CrashNote (Join-Path $OutDir 'blocked-reasons.json') "gemini/$($Status.slug)" ('бандл: ' + (Get-FailReason $_))
        } elseif ($Status.code -in @('STALL', 'CANCELLED')) {
            $copy = Join-Path (Join-Path $RunsDir 'w') ([string]$Status.id)
            $Status.reason = ConvertTo-NoteText "$($Status.code): копія $copy лишилась для відновлення — бандл не створено ($script:BundleError); $($Status.reason)"
            $Status.code = 'RECORD_FAILED'
        }
    }
    if ($T0 -ne [datetime]::MinValue) { $Status.minutes = [int][Math]::Round(((Get-Date) - $T0).TotalMinutes) }
    # Стан без started_utc (відмова до старту, старі записи) — під StrictMode крапка на відсутньому ключі падає.
    $started = $(if ($Status -is [Collections.IDictionary]) { [string]$Status['started_utc'] } else { [string](Get-JsonProp $Status 'started_utc') })
    if ($Status.code -eq 'CRASH') {
        # Кінець CRASH (збій тіла наряду, копії задачі до межі спроб, бандла): причина — у журналі й стані копії, а вони закриті
        # для інших користувачів; доказ іде в <id>.tail.txt після хвоста агента, коли він є. Проміжок — від старту прогону.
        $since = [datetime]::MinValue
        if ([datetime]::TryParse($started, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind, [ref]$since)) { $since = $since.ToLocalTime() }
        elseif ($T0 -ne [datetime]::MinValue) { $since = $T0 }
        else { $since = (Get-Process -Id $PID).StartTime }
        $Tail = (@($Tail, (Get-CrashEvidence $since)) | Where-Object { $_ }) -join "`n"
    }
    if ($Tail) { [System.IO.File]::WriteAllText((Join-Path $OutDir ($Status.id + '.tail.txt')), $Tail, $script:Utf8) }
    # Кінець без звіту агента (AGY_ERROR, TIMEOUT, QUOTA, AUTH, NETWORK, EFFORT_INVALID, MODEL_INVALID): текст помилки рушія — рядок `reason`
    # результату й, коли гілки нема, примітка в #1856 (blocked-reasons.json); повний хвіст уже в <id>.tail.txt.
    if ($EngineError -and $Status.code -in $script:EngineErrorCodes) {
        $engineReason = Get-EngineErrorReason $EngineError
        if ($engineReason) {
            $Status.reason = $engineReason
            if ([int]$Status.ahead -eq 0) {
                try { Add-Note (Join-Path $OutDir 'blocked-reasons.json') "gemini/$($Status.slug)" ($Status.code + ': ' + $engineReason) } catch { Write-Log "причина $($Status.code) не записана: $($_.Exception.Message)" }
            }
        }
    }
    # BLOCKED без гілки: причину знає лише останній рядок агента — він іде в #1856 (blocked-reasons.json), інакше диспетчер бачить код без причини.
    if ($Status.code -eq 'BLOCKED' -and [int]$Status.ahead -eq 0 -and $Tail) {
        $reason = @(Get-BlockedLine $Tail)
        if ($null -eq $reason[0]) { $reason = @($Tail -split "`n" | Where-Object { $_.Trim() } | Select-Object -Last 1) }
        try { Add-Note (Join-Path $OutDir 'blocked-reasons.json') "gemini/$($Status.slug)" ([string]$reason[0]) } catch { Write-Log "причина BLOCKED не записана: $($_.Exception.Message)" }
    }
    Write-RunCause ([string]$Status.id) ([string]$Status.code) (Get-RunCause ([string]$Status.code) $Tail $Why $started)
    $Status.ended_utc = [datetime]::UtcNow.ToString('o')
    Write-FileAtomic (Join-Path $OutDir ($Status.id + '.json')) ($Status | ConvertTo-Json -Compress)
    Write-FileAtomic $StatePath "DONE $($Status.id) $($Status.code)"
    Remove-Claim $StatePath
    Write-Log "наряд $($Status.slug) [$($Status.id)]: $($Status.code), ходів $($Status.turns), комітів $($Status.ahead)"
}

# Рядок диспетчерові «чекає скидання квоти» (QUOTA0_<група>_M<хв>, gemini_publish.ps1): стан без бандла, позначка — у
# чеканні (Set-MarkerWait), не виконана.
function Write-QuotaStatus($M, [string]$Id, [string]$Group, [long]$Until, [hashtable]$Extra) {
    $mins = [int][Math]::Ceiling([Math]::Max(0, $Until - [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()) / 60)
    $s = [ordered]@{ v = 1; id = $Id; slug = $M.Slug; model = $M.Model; n = [int]$M.N; marker = $M.Sha; cond = $M.Cond
        start = ''; head = ''; code = 'QUOTA_ZERO'; report = 'NONE'; ahead = 0; turns = 0; minutes = 0; bundle = ''; quota = 0; qgroup = $Group; qreset = $mins }
    foreach ($k in $Extra.Keys) { $s[$k] = $Extra[$k] }
    Write-FileAtomic (Join-Path $OutDir ($Id + '.json')) ($s | ConvertTo-Json -Compress)
    Write-Log "квота: $($M.Name) — група $Group на 0 %, чекає до $(Get-UtcStamp ([DateTimeOffset]::FromUnixTimeSeconds($Until).UtcDateTime))"
}

# Відмова до STARTED: лічильник повернень і межа ті самі, що в квоти; на межі — кінцевий стан CRASH і рядок диспетчерові.
# $Reason — причина цієї спроби (Get-FailReason), між спробами її несе стан чекання; на межі вона йде в blocked-reasons.json
# (рядок диспетчерові — лише код CRASH). $Engine — рушій, який вибрав планувальник; нема — за назвою моделі.
function Close-FailedStart($M, [string]$Id, [string]$StatePath, [string]$Reason = '', [string]$Engine = '') {
    $why = Get-StartFailReason $StatePath $Reason
    if ((Step-FailedStart $M $StatePath $why) -ne 'LIMIT') { return }
    $status = [ordered]@{ v = 1; id = $Id; slug = $M.Slug; model = $M.Model; n = [int]$M.N; marker = $M.Sha; cond = $M.Cond; slot = ''
        start = ''; head = ''; code = 'CRASH'; report = 'NONE'; ahead = 0; turns = 0; minutes = 0; bundle = ''; engine = (Get-StartEngine $M.Model $Engine) }
    Write-Log "позначка $($M.Name): відмов до запуску понад $script:MaxRetakes — кінець CRASH ($why)"
    Add-CrashNote (Join-Path $OutDir 'blocked-reasons.json') "gemini/$($M.Slug)" $why ($script:MaxRetakes + 1)
    Complete-Status $status $StatePath '' ([datetime]::MinValue)
}

function New-RunId([string]$Key) { '{0:yyyyMMdd-HHmmss}-{1}' -f (Get-Date), (Get-Sha256Hex ($Key + [guid]::NewGuid())).Substring(0, 12) }

# Прогони, що не йдуть: стан STARTED без живого процесу наряду (замок його слота вільний) — закрити й забандлити.
function Resume-Interrupted {
    foreach ($sf in @(Get-ChildItem -LiteralPath $script:StateDir -Filter '*.txt' -File)) {
        $text = (Read-FileText $sf.FullName)
        if (-not $text.StartsWith('STARTED {')) { continue }
        $j = $text.Substring(8) | ConvertFrom-Json
        $slot = [string](Get-JsonProp $j 'slot')
        if ((Test-SlotName $slot $script:Lanes) -and -not (Test-LockFree (Join-Path $script:SlotDir "$slot.lock"))) { continue }
        $status = [ordered]@{}
        foreach ($p in $j.PSObject.Properties) { $status[$p.Name] = $p.Value }
        $status.code = 'INTERRUPTED'
        Write-Log "прогін $($status.id) перервано — закриваю"
        Complete-Status $status $sf.FullName '' ([datetime]::MinValue)
        if ($script:BundleError) { [void](Hold-TaskCopy (Join-Path (Join-Path $RunsDir 'w') ([string]$status.id)) "бандл перерваного прогону не створено: $script:BundleError") }
    }
}

# Наряд у процесі наряду: рушій вибрав планувальник ($Job.sel); копія задачі — після звірки голови (New-TaskCopy).
function Invoke-Task($M, $Job) {
    $key = Get-MarkerKey $M
    $id = [string]$Job.id
    $statePath = Get-StatePath $key
    $status = [ordered]@{ v = 1; id = $id; slug = $M.Slug; model = $M.Model; n = [int]$M.N; marker = $M.Sha; cond = $M.Cond; slot = [string]$Job.slot
        start = ''; head = ''; code = ''; report = 'NONE'; ahead = 0; turns = 0; engine_answer_utc = ''; minutes = 0; bundle = ''
        engine = (Get-StartEngine $M.Model ([string](Get-JsonProp (Get-JsonProp $Job 'sel') 'engine')))
        retakes = (Get-Retakes $statePath); started_utc = [datetime]::UtcNow.ToString('o'); ended_utc = ''; sleep_parent = (Get-SleepParent $statePath) }
    $prev = $(if (Test-Path -LiteralPath $statePath) { (Read-FileText $statePath) } else { $null })
    Write-FileAtomic $statePath ('STARTED ' + ($status | ConvertTo-Json -Compress))
    $dir = [string]$Job.dir
    $t0 = Get-Date
    $tail = ''
    $engineError = ''
    $waiting = $false
    $waitCode = ''
    $why = ''
    $copyFailed = $false
    $reusedCopy = $false
    Write-Log "наряд $($M.Name) $($M.Sha) -> $id (слот $($Job.slot))"
    try {
        $main = Get-RefSha 'refs/remotes/origin/main'
        $anc = Invoke-Git @('merge-base', '--is-ancestor', $M.Sha, $main) -AllowFail
        $taskPath = Get-TaskSource $M
        if ($anc.Code -ne 0) { $status.code = 'NOT_ON_MAIN'; return }
        # Збій git (не вирок «нема») — відмова до старту: позначка вертається в чергу, як при збої копії.
        try { $hasTask = Test-TaskFile $M.Sha $taskPath } catch { $copyFailed = $true; throw }
        if (-not $hasTask) { $status.code = 'NO_TASK_FILE'; return }
        $taskText = (Invoke-Git @('cat-file', 'blob', "$($M.Sha):$taskPath")).Out
        $js = $Job.sel
        $eng = [pscustomobject]@{ Name = [string]$js.engine; Model = [string]$js.emodel; Effort = [string]$js.effort }
        $exe = $(if ($eng.Name -eq 'codex') { Find-CodexExe } else { Find-EngineExe $AgyExe })
        $q = [pscustomobject]@{ Known = [bool]$js.qknown; Blocked = $false; Group = [string]$js.qgroup; ResetMin = -1; Left = [int]$js.qleft }
        $sel = [pscustomobject]@{ Engine = $eng; Exe = $exe; Quota = $q; Model = [string]$js.model }
        $script:Agy = Find-EngineExe $AgyExe
        $status.engine = $sel.Engine.Name
        $status.actual = $sel.Model
        # Межа розміру наряду — для agy (як було); Codex читає наряд з файлу `turnN.md`, розмір не обмежено (власник 26.10).
        if ($sel.Engine.Name -ne 'codex' -and $taskText.Length -gt 30000) { $status.code = 'TASK_TOO_LONG'; return }
        $MA = $M | Select-Object *
        $MA.Model = $sel.Model
        if (-not $sel.Exe) { $status.code = 'ENGINE_MISSING'; return }
        # Наряд старого планувальника (до самооновлення) поля base не має.
        $resume = @{ head = [string]$Job.head; base = [string]$(if ($Job -is [Collections.IDictionary]) { $Job['base'] } else { Get-JsonProp $Job 'base' }) }
        # Повтор після обриву мережі (Enter-RunNetworkWait): `run` і `conversation` чекання — у тому самому прогоні й копії.
        foreach ($k in @('run', 'conversation')) { $v = [string]$(if ($Job -is [Collections.IDictionary]) { $Job[$k] } else { Get-JsonProp $Job $k }); if ($v) { $resume[$k] = $v } }
        $again = [bool]($resume['conversation'] -and $resume['run'] -ceq $id)
        $run = Get-RunStart (Get-RefSha "refs/remotes/origin/gemini/$($M.Slug)") $main $resume
        $start = $run.Start; $base = $run.Base; $att = $run.Attempt
        if ($att -and -not $again -and $att.Mode -in @('MERGED', 'BEHIND')) { Write-Log "старт нової спроби $($M.Name): гілка $(if ($att.Mode -eq 'MERGED') { 'злита — від main' } else { 'відстала — main буде влито' })" }
        # Звірка голови — до копії задачі: мертва позначка копії не отримує.
        $review = Get-AutoReviewState $M.Slug
        if ($review -eq 'REVIEW_API') {
            Enter-ReviewWait $M $resume
            $waiting = $true; $waitCode = 'REVIEW_API'
            return
        }
        if ($review -ne 'LIVE') { $status.code = $review; return }
        try { $taskText = Add-AutoTaskContext $M.Slug $taskText $M.Sha $M.Model }
        catch {
            # Збій контексту (план живого, вхід автоперевірки): чекання з лічильником; на межі — PLAN_FAILED, що будить диспетчера.
            if (Enter-PlanWait $M $_.Exception.Message $resume) { $waiting = $true; $waitCode = 'PLAN_WAIT' }
            else {
                $status.code = 'PLAN_FAILED'
                try { Add-Note (Join-Path $OutDir 'blocked-reasons.json') "gemini/$($M.Slug)" ('PLAN_FAILED: ' + (Get-PlanFailReason $_.Exception.Message)) } catch { Write-Log "причина PLAN_FAILED не записана: $($_.Exception.Message)" }
            }
            return
        }
        if (Test-AutoPlanEmpty $M.Slug $taskText) { $status.code = 'EMPTY_PLAN'; return }
        $taskDir = Join-Path (Join-Path $RunsDir 'w') $id
        $mergeStep = ''
        $conversation = ''
        if ($again -and (Use-TaskCopy $taskDir $resume.base)) {
            # Та сама копія з незакоміченою роботою й та сама розмова; основа доставки — першої спроби. Голову копії
            # чекання відв'язало від гілки (Hold-TaskCopy): гілка наряду знову на ній, незакомічене лишається. Каскад
            # віддав позначку Codex — копія та сама, а розмови agy він не має: наряд цілим.
            $conversation = $(if ($sel.Engine.Name -eq 'agy') { $resume['conversation'] } else { '' }); $base = $resume.base
            $reusedCopy = $true
            Restore-CopyBranch "gemini/$($M.Slug)"
            Write-Log "наряд $($M.Name): повтор після обриву мережі у копії $taskDir — $(if ($conversation) { "розмова $conversation" } else { "рушій $($sel.Engine.Name), наряд цілим" })"
        } else {
            if ($again) {
                # Копії чи її основи нема — повтор новою копією від закоміченого (голова чекання вже в $start).
                Write-Log "наряд $($M.Name): копії $taskDir для повтору після обриву мережі нема — нова копія від $start, розмова нова"
                if (Test-Path -LiteralPath $taskDir) { [void](Remove-TaskCopy $taskDir @($resume.head, $resume.base)) }
            }
            try { [void](New-TaskCopy $taskDir $start $taskText) } catch { $copyFailed = $true; throw }
            [void](Invoke-CopyGit @('checkout', '-q', '-f', '--ignore-other-worktrees', '-B', "gemini/$($M.Slug)", $start))
            if ($att -and $att.Mode -eq 'BEHIND') {
                # Основа — після злиття: його коміт не рахується за роботу агента (Get-Facts: основа..голова).
                $merged = Merge-MainIntoCopy $main "gemini/$($M.Slug)"
                if ($merged) { $base = $merged } else { $mergeStep = Get-MergeStepText "gemini/$($M.Slug)" }
            }
        }
        # `start` результату й стану — основа доставки (Get-RunStart), а не голова, з якої почав повтор.
        $status.start = $base
        # Стан із початком гілки: перерваний прогін наступний запуск закриє й забандлить (Resume-Interrupted).
        Write-FileAtomic $statePath ('STARTED ' + ($status | ConvertTo-Json -Compress))
        $prompt = Get-Prompt $MA $taskText $sel.Engine.Name $taskDir $mergeStep
        [IO.File]::WriteAllText((Join-Path $dir 'prompt.md'), $prompt, $script:Utf8)
        $res = Invoke-Agent $MA $base $prompt $dir $sel $conversation
        $reusedCopy = $false
        # Рушій повертається лише після Stop-Tree: факти, бандл, прибирання копії моделі не кличуть. Виняток посеред
        # прогону дерево не зупиняє — тоді оренду відпускає кінець процесу наряду, як раніше.
        Exit-GpuAfterAgent $Job
        $tail = $res.Tail
        $engineError = Get-EngineError $res
        if ($engineError) { $tail = (@($tail, "----- помилка рушія ($($sel.Engine.Name)) -----", $engineError) | Where-Object { $_ }) -join "`n" }
        $why = $res.Why
        $status.code = $res.Code
        $status.report = $res.Report
        $status.turns = $res.Turns
        $status.engine_answer_utc = [string](Get-JsonProp $res 'Answer')
        if ($res.Code -eq 'MODEL_INVALID') { $status.models = @(Get-AgyModels) }
        if ($res.Code -eq 'QUOTA') { $waiting = Enter-RunQuotaWait $M $sel $status $res $dir }
        if ($res.Code -eq 'NETWORK') { $waiting = Enter-RunNetworkWait $M $status $res }
        # Залишок квоти після прогону — для рядка кінця наряду.
        $qa = $(if ($sel.Engine.Name -eq 'agy' -and -not $waiting) { Get-Quota $sel.Model -Fresh } else { $q })
        if ($qa.Known) { $status.quota = $qa.Left; $status.qgroup = $qa.Group }
    } catch {
        if ($copyFailed) {
            # Відмова до старту, як колись робочої копії (10162): стан — як до STARTED, позначку повертає Close-FailedStart.
            Write-Log "копія задачі: $($_.Exception.Message)"
            # Доказ збою копії — зараз, поки її не прибрано: повтор іде новим прогоном, а кінцевий CRASH (межа спроб) допише свій.
            try { [IO.File]::WriteAllText((Join-Path $OutDir ($id + '.tail.txt')), (Get-CrashEvidence $t0), $script:Utf8) } catch { Write-Log "доказ COPY_FAILED не записано: $($_.Exception.Message)" }
            if ($null -eq $prev) { Remove-Item -LiteralPath $statePath -Force } else { Write-FileAtomic $statePath $prev }
            $waiting = $true
            Close-FailedStart $M $id $statePath (Get-FailReason $_) $status.engine
        } else {
            $status.code = 'CRASH'
            Write-Log "збій: $($_.Exception.Message)"
            Add-CrashNote (Join-Path $OutDir 'blocked-reasons.json') "gemini/$($M.Slug)" (Get-FailReason $_)
        }
    } finally {
        if (-not $waiting) { Complete-Status $status $statePath $tail $t0 $why $engineError }
        else {
            # Позначка чекає в черзі (квота, стан PR, план, копія): цей прогін без кінця в теці обміну — причина лише в теці прогону.
            $waitCode = $(if ($copyFailed) { 'COPY_FAILED' } elseif ($status.code) { [string]$status.code } else { $waitCode })
            Write-RunCause $id $waitCode (Get-RunCause $waitCode)
        }
        # Зроблене — у бандлі (кінець) чи в стані чекання квоти: копія задачі геть, лишається з комітами поза доставленим.
        # Чекання мережі, що назвало цей прогін (`run`), — копія лишається повторові з незакоміченим.
        $also = @($status.start); $hold = ''
        if ($waiting -and $script:TaskCopy) {
            $ws = Get-MarkerState $M
            if ($ws.Kind -eq 'WAIT') {
                $also += [string](Get-JsonProp $ws.Wait 'head')
                if ([string](Get-JsonProp $ws.Wait 'run') -ceq $id) { $hold = "чекає мережі: повтор продовжить розмову $(Get-JsonProp $ws.Wait 'conversation') тут" }
            }
        }
        # Копію чекання повтор узяв, а агента не запущено (збій до Invoke-Agent): стану WAIT уже нема, і прибирання стерло б
        # незакомічене, коли голова без недоставлених комітів, — копія лишається з kept.txt.
        $keep = $reusedCopy -and -not $waiting -and $script:TaskCopy
        if ($keep) { $hold = 'повтор після обриву мережі не дійшов до агента: у копії незакомічене' }
        $kept = Close-TaskCopy (Get-RunDelivered $id $also) $hold -Keep:([bool]$keep)
        if ($kept -and -not $hold) { Write-Log "наряд $($M.Name): копія $kept лишається — коміти поза доставленим" }
    }
}

# Відмова за квотою посеред прогону (429): позначка повертається в чергу до скидання (agy — з /usage, Codex — з тексту
# відмови, нема — quota_wait_minutes), зроблене лишається в гілці, повтор почне з її голови. Понад MaxRetakes — кінець
# із кодом QUOTA, як до смуг. $true — позначка чекає.
# Відмова Codex без часу скидання при вимірі із залишком у кожному вікні (Test-CodexMeasuredLeft) — збій рушія: відмови й
# рядка QUOTA0 нема (їх читають ланцюг і диспетчер як вичерпану квоту), код — AGY_ERROR, повтор — тією самою смугою.
function Enter-RunQuotaWait($M, $Sel, $Status, $Res, [string]$Dir) {
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $until = 0L; $group = 'CODEX'; $engineFailure = $false
    if ($Sel.Engine.Name -eq 'agy') {
        $q = Get-Quota $Sel.Model -Fresh
        $group = $(if ($q.Group) { $q.Group } else { 'AGY' })
        if ($q.Known -and $q.ResetAt -gt $now) { $until = [long]$q.ResetAt }
    } else {
        $err = ''
        try { $err = (Read-FileText (Join-Path $Dir 'agy.stderr.txt')) } catch { $null = $_ }
        # `codex exec --json` друкує відмову подією `error` у stdout (agy.jsonl), не в stderr: остання подія про ліміт чи скидання.
        $ev = ''
        try {
            $ev = (@([System.IO.File]::ReadAllLines((Join-Path $Dir 'agy.jsonl'), $script:Utf8) |
                Where-Object { $_ -match '(?i)usage[ _]limit|try again|resets?_(?:at|in_seconds)' } | Select-Object -Last 1) -join '')
        } catch { $null = $_ }
        $until = Get-CodexReset ($Res.Tail + "`n" + $err + "`n" + $ev)
        $engineFailure = ($until -le 0 -and (Test-CodexMeasuredLeft ((Read-CodexQuota)['limits'])))
        if ($engineFailure) {
            $Status.code = 'AGY_ERROR'
            Write-Log "codex: відмова без часу скидання, а вимір показує залишок у кожному вікні — збій рушія, не квота"
        } else {
            $refused = Get-UtcStamp (Get-Date)
            $reset = $(if ($until -gt 0) { Get-UtcStamp ([DateTimeOffset]::FromUnixTimeSeconds($until).UtcDateTime) } else { '' })
            try { Update-CodexQuota { param($cq) $cq.refused = $refused; $cq.reset = $reset } } catch { Write-Log "квота codex: $($_.Exception.Message)" }
        }
    }
    $known = $until -gt 0
    if (-not $known) { $until = $now + [long](60 * (Get-Limit $script:Limits 'QuotaWaitMinutes' 'quota_wait_minutes')) }
    # Продовження: зроблене від основи доставки (і попередніми спробами теж) — голова й ця основа; нічого — нова спроба.
    $f = Get-Facts $M $Status.start
    $resume = $(if ($f.Ahead -gt 0) { @{ head = $f.Head; base = [string]$Status.start } } else { @{ head = ''; base = '' } })
    $n = Set-MarkerWait $M $until (@{ retake = $true; group = $group } + $resume)
    if ($null -eq $n) { Write-Log "квота: $($M.Name) — повернень у чергу понад $script:MaxRetakes, кінець $($Status.code)"; return $false }
    if ($engineFailure) { return $true }
    Write-QuotaStatus $M (New-RunId (Get-MarkerKey $M)) $group $until @{ engine = $Sel.Engine.Name; turns = $Status.turns; retake = $n }
    $true
}

# Обрив мережі посеред прогону (NETWORK): позначка чекає мережі (Set-NetworkWait — те саме чекання, що в claude_run.ps1).
# agy не пушить, тож незакомічене є лише в копії задачі, а хід думки — у розмові рушія: з id розмови стан WAIT несе `run` і
# `conversation`, копія лишається (Close-TaskCopy -Hold), повтор — той самий прогін у тій самій копії з догонкою в ту саму
# розмову (--conversation). Без id розмови (рушій його не віддав; Codex розмови не має) — продовження від закоміченої
# голови, як після квоти. Понад MaxRetakes — $false: кінець NETWORK. $true — позначка чекає.
function Enter-RunNetworkWait($M, $Status, $Res) {
    $f = Get-Facts $M $Status.start
    $resume = $(if ($f.Ahead -gt 0) { @{ head = $f.Head; base = [string]$Status.start } } else { @{ head = ''; base = '' } })
    if ($Res.Conversation -and $script:TaskCopy) { $resume['base'] = [string]$Status.start; $resume['run'] = [string]$Status.id; $resume['conversation'] = $Res.Conversation }
    $n = Set-NetworkWait $M $resume
    if ($null -eq $n) { Write-Log "мережа: $($M.Name) — повернень у чергу понад $script:MaxRetakes, кінець NETWORK"; return $false }
    Write-Log "позначка $($M.Name): обрив мережі, повтор у черзі (повернення $n) — $(if ($resume.ContainsKey('run')) { "копія й розмова $($resume['conversation']) лишаються" } else { 'від закоміченої голови' })"
    $true
}

function Write-IsolationStatus([string]$Check) {
    Add-HealthAlert 'ISOLATION' $Check
    $key = 'isolation ' + $Check + ' ' + (Get-Date -Format 'yyyyMMdd')
    $state = Get-StatePath $key
    if (Test-Path -LiteralPath $state) { return }
    $id = '{0:yyyyMMdd-HHmmss}-{1}' -f (Get-Date), (Get-Sha256Hex $key).Substring(0, 12)
    $status = [ordered]@{ v = 1; id = $id; code = 'ISOLATION'; check = $Check }
    Write-FileAtomic (Join-Path $OutDir ($id + '.json')) ($status | ConvertTo-Json -Compress)
    Write-FileAtomic $state "DONE $id ISOLATION"
}

# Шлях до виконуваного: .NET із UseShellExecute=false дописує лише .exe, а CLI з npm — це .cmd.
function Resolve-Exe([string]$Name) {
    if (Test-Path -LiteralPath $Name -PathType Leaf) { return $Name }
    $cmds = @(Get-Command $Name -All -CommandType Application -ErrorAction SilentlyContinue)
    foreach ($ext in @('\.exe$', '\.cmd$', '')) {
        $hit = @($cmds | Where-Object { $_.Source -match $ext })
        if ($hit.Count -gt 0) { return $hit[0].Source }
    }
    throw "$Name не знайдено в PATH"
}

# --- планувальник --------------------------------------------------------------------------------------------------

# Позначка agy на нульовій квоті до старту: чекає скидання (спроба не спалена); рядок диспетчерові — раз, коли позначка
# входить у чекання вперше.
function Enter-StartQuotaWait($M, $Q, $State) {
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    # Скидання — час із /usage; минув, а група ще на нулі, чи невідомий — quota_wait_minutes.
    $until = $(if ($Q.ResetAt -gt $now) { [long]$Q.ResetAt } else { $now + [long](60 * (Get-Limit $script:Limits 'QuotaWaitMinutes' 'quota_wait_minutes')) })
    [void](Set-MarkerWait $M $until (@{ group = $Q.Group } + (Get-WaitResume $(if ($State.Kind -eq 'WAIT') { $State.Wait } else { $null }))))
    if ($State.Kind -eq 'NEW') { Write-QuotaStatus $M (New-RunId (Get-MarkerKey $M)) $Q.Group $until @{} }
}

# Позначку знято комітом «ЗНЯТО…» (ConvertTo-Marker): її прогін, що вже йде, зупиняється, а сама позначка закривається
# кінцевим CANCELLED з причиною (тема коміту) у результаті; публікатор дає рядок і знімає гілку позначки з черги.
# Прогін GPU-наряду, що вже почав гілку, несе цей кінець сам — із записаним (Close-StoppedRun): 18.11 зняття автоживого
# 04911e68 дало CANCELLED без бандла, і ~42 записані сцени пропали разом із копією задачі.
function Close-CancelledMarker($M, $Workers) {
    $stopped = @(Stop-CancelledRuns $M $Workers)
    if ($M.Gpu) {
        foreach ($r in $stopped) {
            if (Close-StoppedRun $r 'CANCELLED' $M.Reason $M.Sha (Get-StatePath (Get-MarkerKey $M))) {
                Write-Log "позначка $($M.Name): ЗНЯТО — CANCELLED із записаним прогону $($r.Id)"
                return
            }
        }
    }
    $status = [ordered]@{ v = 1; id = (New-RunId (Get-MarkerKey $M)); slug = $M.Slug; model = $M.Model; n = [int]$M.N; marker = $M.Sha; cond = $M.Cond; slot = ''
        start = ''; head = ''; code = 'CANCELLED'; report = 'NONE'; ahead = 0; turns = 0; minutes = 0; bundle = ''; engine = $M.Lane; reason = (ConvertTo-NoteText $M.Reason) }
    Write-Log "позначка $($M.Name): ЗНЯТО — CANCELLED"
    Complete-Status $status (Get-StatePath (Get-MarkerKey $M)) '' ([datetime]::MinValue)
}

function Save-RunRecord([string]$Repo, [string]$Slug, [string]$Code) {
    <# Записане зупиненим прогоном у `аудит/проби/<наряд>/`, ще не закомічене (запускач плану автоживого комітить лише після
    всіх сцен), — один коміт обгортки на гілці наряду, щоб кінець ніс його бандлом. Лише ця тека й лише коли копія стоїть на
    гілці наряду. Повертає Files (закомічено файлів) і Error: '' — збережено чи зберігати нічого (теки чи змін нема); інакше
    причина, з якою незакомічене лишилось лише в копії — її тоді не прибирають. #>
    $dir = "аудит/проби/$Slug"
    $res = { param([int]$N, [string]$E) if ($E) { Write-Log "записане ${Slug}: $E" }; [pscustomobject]@{ Files = $N; Error = $E } }
    if (-not (Test-Path -LiteralPath (Join-Path $Repo '.git')) -or -not (Test-Path -LiteralPath (Join-Path $Repo $dir))) { return (& $res 0 '') }
    # Git, зупинений разом із деревом наряду, лишає замок індексу; живих процесів наряду вже нема.
    $gitDir = (Invoke-Git @('rev-parse', '--absolute-git-dir') -AllowFail -Dir $Repo).Out.Trim()
    if ($gitDir) { Remove-Item -LiteralPath (Join-Path $gitDir 'index.lock') -Force -ErrorAction SilentlyContinue }
    $stat = Invoke-Git @('status', '--porcelain', '-z', '--untracked-files=all', '--', $dir) -AllowFail -Dir $Repo
    if ($stat.Code -ne 0) { return (& $res 0 "git status -> $($stat.Code): $($stat.Err.Trim())") }
    if (-not $stat.Out.Trim([char[]]@([char]0, ' ', "`r", "`n"))) { return (& $res 0 '') }
    $head = (Invoke-Git @('symbolic-ref', '-q', 'HEAD') -AllowFail -Dir $Repo).Out.Trim()
    if ($head -cne "refs/heads/gemini/$Slug") { return (& $res 0 "копія не на гілці наряду ($head)") }
    $add = Invoke-Git @('add', '-A', '--sparse', '--', $dir) -AllowFail -Dir $Repo
    if ($add.Code -ne 0) { $add = Invoke-Git @('add', '-A', '--', $dir) -AllowFail -Dir $Repo }
    if ($add.Code -ne 0) { return (& $res 0 "git add -> $($add.Code): $($add.Err.Trim())") }
    $n = @(((Invoke-Git @('diff', '--cached', '--name-only', '-z', '--', $dir) -AllowFail -Dir $Repo).Out -split "`0") | Where-Object { $_ }).Count
    if ($n -eq 0) { return (& $res 0 '') }
    $c = Invoke-Git @('commit', '-q', '-m', "ЗУПИНЕНО ${Code}: записане до зупинки прогону (обгортка)", '--', $dir) -AllowFail -Dir $Repo
    if ($c.Code -ne 0) { return (& $res 0 "git commit -> $($c.Code): $($c.Err.Trim())") }
    Write-Log "записане ${Slug}: закомічено файлів $n ($Code)"
    & $res $n ''
}

function Close-StoppedRun($Run, [string]$Code, [string]$Reason, [string]$MarkerSha = '', [string]$StatePath = '') {
    <# Прогін GPU-наряду, який зупинив планувальник (ЗНЯТО чи вирок сторожа GPU), закривається кінцем із бандлом, як
    перерваний (Complete-Status): незакомічене в `аудит/проби/<наряд>/` копії — комітом обгортки (Save-RunRecord), гілка
    наряду — бандлом, і публікатор дає `<код>_PUBLISHED`. $MarkerSha і $StatePath — позначка й стан, які кінець закриває
    (ЗНЯТО — голова «ЗНЯТО…»: публікатор звіряє результат із позначкою на origin). Записане не закомічено — кінець
    RECORD_FAILED (причина й шлях копії — у результаті), а копія лишається для відновлення (Hold-TaskCopy: відв'язана від
    гілки, з `kept.txt`). Так само, коли бандл не вдався чи факти гілки не прочитано (Complete-Status): зроблене тоді лише в гілці й
    копії. Прогін без початку гілки — $false. #>
    $j = $Run.Json
    if (-not [string](Get-JsonProp $j 'start')) { return $false }
    $status = [ordered]@{}
    foreach ($p in $j.PSObject.Properties) { $status[$p.Name] = $p.Value }
    $status.code = $Code
    $status.reason = ConvertTo-NoteText $Reason
    if ($MarkerSha) { $status.marker = $MarkerSha }
    $copy = Join-Path (Join-Path $RunsDir 'w') ([string]$Run.Id)
    $rec = Save-RunRecord (Join-Path $copy 'repo') ([string]$status.slug) $Code
    if ($rec.Error) {
        $status.code = 'RECORD_FAILED'
        # Шлях копії й збій — першими: примітка до 240 знаків, причина зупинки — у рядку журналу й у коді позначки.
        $status.reason = ConvertTo-NoteText "${Code}: копія $copy лишилась для відновлення — записане не закомічено ($($rec.Error)); $Reason"
    }
    $t0 = [datetime]::MinValue
    $s = Get-JsonProp $j 'started_utc'
    if ($s -is [datetime]) { $t0 = $s.ToLocalTime() }
    else {
        $parsed = [datetime]::MinValue
        if ([datetime]::TryParse([string]$s, [cultureinfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind, [ref]$parsed)) { $t0 = $parsed.ToLocalTime() }
    }
    Complete-Status $status $(if ($StatePath) { $StatePath } else { [string]$Run.StatePath }) '' $t0
    $hold = ''
    if ($rec.Error) { $hold = "записане ${Code} не закомічено: $($rec.Error)" }
    elseif ($script:BundleError) { $hold = "бандл ${Code} не створено: $script:BundleError" }
    if ($hold) { [void](Hold-TaskCopy $copy $hold) } else { [void](Remove-TaskCopy $copy (Get-RunDelivered ([string]$Run.Id))) }
    $true
}

function Stop-GpuStalledRuns($Workers) {
    <# Вирок сторожа GPU (Get-GpuStallVerdict): GPU-наряд цього планувальника, чий стенд не звертався до моделі довше за
    gpu_stall_minutes неспання, зупиняється й закривається кінцем STALL із записаним (Close-StoppedRun), а не тримає замок
    до «ЗНЯТО» диспетчера. Звіряються позначка й початок замка (`since` слота): повтор тієї самої позначки вирок попереднього
    прогону не зупиняє. Нічого не повертає. #>
    $v = Get-GpuStallVerdict
    if ($null -eq $v) { return }
    $own = @(foreach ($ln in $script:Lanes) { foreach ($s in @(Read-SlotInfo $ln)) { if ([string]$s.marker -ceq $v.Marker -and [string]$s.since -ceq $v.Since -and [bool]$s.gpu) { $s } } })
    if ($own.Count -eq 0) { return }
    $why = "GPU_IDLE: стенд без chat-запитів до моделі $($v.NoCall) хв неспання (gpu_stall_minutes)"
    Write-Log "позначка $($v.Marker): $why — закриваю STALL"
    foreach ($r in @(Stop-CancelledRuns ([pscustomobject]@{ Name = $v.Marker }) $Workers 'STALL')) {
        if (Close-StoppedRun $r 'STALL' $why) { continue }
        # Прогін до початку гілки: кінець без бандла, але з результатом — інакше позначка мовчки стояла б DONE.
        $st = [ordered]@{}
        foreach ($p in $r.Json.PSObject.Properties) { $st[$p.Name] = $p.Value }
        $st.code = 'STALL'; $st.reason = ConvertTo-NoteText $why
        Complete-Status $st ([string]$r.StatePath) '' ([datetime]::MinValue)
    }
}

# Один прохід: позначки смуг codex і agy за порядком черги — у вільні слоти, кожна окремим процесом. Повертає число
# запущених.
function Start-Markers($Workers) {
    $script:Held = @{}
    [void](Repair-GpuModels)
    $started = 0
    [void](Remove-OrphanWaits)
    $null = Stop-GpuStalledRuns $Workers
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $all = @(Get-Markers)
    # Позначка з назвою не за форматом — рядок диспетчерові раз на позначку: 31.10 `ВИМКНИ-НОУТБУК/cc-off/31102` (спроба з
    # п'яти цифр) стояла мовчки, у #1856 — лише «? наряд». Стан INVALID_NAME — до рядка FORMAT: такий отримує рядок раз.
    foreach ($m in @($all | Where-Object { -not $_.Valid })) {
        $state = Get-StatePath (Get-MarkerKey $m)
        if ((Test-Path -LiteralPath $state) -and (Read-FileText $state).Trim() -cne 'INVALID_NAME') { continue }
        Write-Log "позначка $($m.Name): назва не за форматом gemini-queue/<наряд>/<модель>/<спроба>[/<умови>] — пропущено"
        $name = ([string]$m.Name -replace '[^\p{L}\p{Nd}._/-]', '_')
        if ($name.Length -gt 173) { $name = $name.Substring(0, 173) }
        if (-not (Add-HoldLine "GEMINI ОБГОРТКА: ЗАБЛОКОВАНО $name FORMAT")) { Write-Log "позначка $($m.Name): рядок FORMAT не записано" }
        Write-FileAtomic $state 'INVALID_FORMAT'
    }
    $mine = @($all | Where-Object { $_.Valid -and $script:Lanes -contains $_.Lane })
    $skipFile = Join-Path $OutDir 'skipped.json'
    $script:Held = @{}
    if ($mine.Count -eq 0) { Save-Skips $skipFile; return 0 }
    $gpuWhy = $null
    $ordered = @(Get-OrderedMarkers $mine)
    foreach ($m in $ordered) {
        $st = Get-MarkerState $m
        if (-not (Test-MarkerReady $st)) { continue }
        if (Test-MarkerCancelled $m) { Close-CancelledMarker $m $Workers; continue }
        if (($now - $m.Time) -gt $MarkerMaxAgeDays * 86400) {
            Write-Log "позначка $($m.Name): коміт старший за $MarkerMaxAgeDays діб — пропущено"
            Write-FileAtomic (Get-StatePath (Get-MarkerKey $m)) 'STALE'
            continue
        }
        if (Test-OldChainMarker $m) { Add-Skip $m 'давня позначка ланцюга: перевірки ставить диспетчер, умова не p2'; continue }
        if ((@($Workers | Where-Object { $_.Slug -ceq $m.Slug -and -not $_.Proc.HasExited }).Count -gt 0) -or (Test-SlugBusy $m.Slug $script:Lanes)) { Add-Skip $m 'той самий наряд уже йде в слоті'; continue }
        if ($m.Gpu) {
            if ($null -eq $gpuWhy) { $gpuWhy = Get-GpuBusyReason }
            if ($gpuWhy) { Add-Skip $m $gpuWhy; Add-Hold $script:Held 'GPU' $script:GpuHoldReason $m.Name; continue }
        }
        $after = $(if ($st.Kind -eq 'WAIT') { [long]$st.Wait.until } else { 0L })
        $sel = Select-Engine $m $after
        if ($sel.Quota.Blocked) { Enter-StartQuotaWait $m $sel.Quota $st; continue }
        # Слот і смуга — за фактичним рушієм після вибору (каскад agy -> Codex займає слот Codex і не перевищує його N).
        $lane = $(if ($sel.Engine.Name -eq 'codex') { 'codex' } else { 'agy' })
        $slot = Get-FreeSlot $lane ([int]$script:Limits.slots[$lane]) $Workers
        if (-not $slot) { Add-Skip $m "нема вільного слота смуги $lane"; Add-Hold $script:Held 'SLOTS' 'слоти зайняті' $m.Name; continue }
        $wait = Get-WaitResume $(if ($st.Kind -eq 'WAIT') { $st.Wait } else { $null })
        # Повтор після обриву мережі (Enter-RunNetworkWait) — той самий прогін: його тека, копія задачі й розмова.
        $id = $(if ($wait.ContainsKey('conversation') -and [string]$wait['run'] -cmatch '^[0-9]{8}-[0-9]{6}-[0-9a-f]{12}$') { [string]$wait['run'] } else { New-RunId (Get-MarkerKey $m) })
        if (-not (New-Claim $m $id)) { continue }
        # Усе між claim і STARTED — під одним обліком відмов (retakes, MaxRetakes, CRASH на межі), 10162/10182.
        try {
            $dir = Join-Path $RunsDir $id
            [void](New-Item -ItemType Directory -Force -Path $dir)
            # Продовження попередньої спроби (голова й основа доставки) — поля head і base наряду.
            $job = $wait + @{ id = $id; dir = $dir; slot = $slot; lane = $lane; ref = $m.Ref; sha = $m.Sha; time = $m.Time; name = $m.Name
                slug = $m.Slug; model = $m.Model; n = $m.N; cond = $m.Cond; prio = $m.Prio; deadline = $m.Deadline; gpu = $m.Gpu
                sel = @{ engine = $sel.Engine.Name; emodel = $sel.Engine.Model; effort = $sel.Engine.Effort; model = $sel.Model
                    qknown = $sel.Quota.Known; qleft = $sel.Quota.Left; qgroup = $sel.Quota.Group }
                limits = $script:Limits }
            $worker = Start-Worker $job $dir
            [void]$Workers.Add($worker)
        } catch {
            Write-Log "позначка $($m.Name): процес наряду не запущено — $($_.Exception.Message)"
            Close-FailedStart $m $id (Get-StatePath (Get-MarkerKey $m)) (Get-FailReason $_) $sel.Engine.Name
            continue
        }
        Write-Log "позначка $($m.Name): слот $slot, пріоритет $($m.Prio)$(if ($m.Deadline) { ", строк $($m.Deadline)" })$(if ($m.Gpu) { ', GPU' }) -> $id"
        $started++
        if ($m.Gpu) {
            $gpuWhy = 'GPU: її щойно взяв наряд цього проходу'
            $script:GpuHoldReason = 'замок GPU іншого наряду'  # як у Get-GpuBusyReason: без неї сигнал утримання — «GPU: , позначок N»
            # Наряд, що пішов у чекання (REVIEW_API, PLAN_WAIT) за секунди, GPU не тримає: наступна GPU-позначка проходу її бере.
            if (Test-LaterGpuMarker $ordered $m) {
                if ((Wait-GpuWorkerOutcome $worker (Get-StatePath (Get-MarkerKey $m))) -eq 'EXITED') { $gpuWhy = $null }
            }
        }
    }
    Save-Skips $skipFile
    $started
}

# Розмір профілю gemini (-ProfileDir) міряє окремий процес цього скрипта (-MeasureProfile): обхід ~245 ГБ ішов ~15 хв,
# і всередині heartbeat тримав головний цикл. Кеш health.json, замок health.lock й запуск — Get-MeasureCache.
function Invoke-ProfileMeasure {
    Save-MeasureCache $RunsDir 'health' {
        # Куди йде місце: найбільші теки першого рівня профілю й найбільші копії задач (діти `w`) — тим самим обходом;
        # `w` поза профілем міряється окремо.
        $copies = Join-Path $RunsDir 'w'
        $r = Measure-DirBytes $ProfileDir $copies -Breakdown
        $cp = @($(if ($null -ne $r) { $r.Under }))
        if ($cp.Count -eq 0) { $w = Measure-DirBytes $copies -Breakdown; if ($null -ne $w) { $cp = @($w.Top) } }
        [ordered]@{ profile = $(if ($null -ne $r) { [string]$r.Bytes } else { '' }); skipped = $(if ($null -ne $r) { [string]$r.Skipped } else { '' })
            top = $(if ($null -ne $r) { ConvertTo-SizeList $r.Top } else { '' }); copies = (ConvertTo-SizeList $cp) }
    }
}

# Здоров'я для стану ноутбука (10971; лише показ): розмір профілю gemini з розбивкою з кешу health.json (застарів за usage_minutes —
# запускає Invoke-ProfileMeasure окремим процесом і не чекає його), і скільки позначок agy стоїть на групі квоти з 0 %
# (усі групи моделі — 0 %, як Get-Quota).
function Get-GeminiHealth {
    $c = Get-MeasureCache $RunsDir 'health' @('-MeasureProfile', '-RunsDir', $RunsDir, '-ProfileDir', $ProfileDir) (60 * (Get-Limit $script:Limits 'UsageMinutes' 'usage_minutes')) 'copies'
    if ($null -eq $c) { $c = [pscustomobject]@{ profile = ''; skipped = ''; read = ''; top = ''; copies = '' } }
    # Кеш /usage, як у квоті heartbeat: сам вимір agy не запускає; нема кешу — «?» у стані.
    $zero = ''
    try {
        $uc = (Read-FileText (Join-Path $RunsDir 'usage.json')) | ConvertFrom-Json
        $u = ConvertFrom-UsageText ([string]$uc.text) ([long]$uc.time)
        if ($u.Known) {
            $groups = @(Merge-UsageWindows $u.Windows)
            $zero = [string]@(Get-Markers | Where-Object { $_.Valid -and $_.Lane -eq 'agy' } | Where-Object {
                    $hit = @(Get-ModelGroups $_.Model $groups); $hit.Count -gt 0 -and @($hit | Where-Object { $_.Left -eq 0 }).Count -eq $hit.Count }).Count
        }
    } catch { $null = $_ }
    [ordered]@{ profile = [string]$c.profile; skipped = [string]$c.skipped; read = [string]$c.read; zero = $zero; top = [string](Get-JsonProp $c 'top'); copies = [string](Get-JsonProp $c 'copies') }
}

# heartbeat.json для стану ноутбука (claude_run.ps1 читає, перевіряючи кожне поле): смуги й слоти, квота груп моделей
# (вікна, % залишку, скидання UTC, коли зчитано), остання відмова Codex, позначки в чеканні квоти. Лише назви й числа.
function Write-Heartbeat([string]$Iso) {
    # До Get-Limits смуг не знаємо: неповний heartbeat (без lanes) затер би повний попереднього проходу, а claude-run
    # прочитав би «смуги вільні». Ізоляцію пишемо завжди — вона й без меж каже, що нових прогонів нема.
    if (-not $Iso -and $null -eq $script:Limits) { return }
    $hb = [ordered]@{ read_utc = (Get-UtcStamp (Get-Date)); time = (Get-Date).ToString('s'); isolation = $(if ($Iso) { $Iso } else { 'OK' }) }
    if (-not $Iso -and $null -ne $script:Limits) {
        $lanes = @(); $first = $null
        foreach ($ln in $script:Lanes) {
            $busy = @(foreach ($s in @(Read-SlotInfo $ln)) {
                $b = [ordered]@{ slot = [string]$s.slot; marker = [string]$s.marker; model = [string]$s.model; since = [string]$s.since; gpu = [bool]$s.gpu }
                # Остання подія Codex прогону: поріг завислості (codex_stall_minutes) лічить саме їх, а тека прогону закрита
                # для інших користувачів — без цього поля не видно, чи рушій пише події, поки йде довга команда.
                $rid = [string](Get-JsonProp $s 'id')
                if ($rid -cmatch '^[0-9]{8}-[0-9]{6}-[0-9a-f]{12}$') {
                    $e = Get-LastCodexEvent (Join-Path (Join-Path $RunsDir $rid) 'codex.events.tsv')
                    if ($null -ne $e) { $b.ev_utc = $e.Utc; $b.ev = $e.Type }
                }
                $b
            })
            if ($null -eq $first -and $busy.Count -gt 0) { $first = $busy[0] }
            $lanes += [ordered]@{ lane = $ln; n = [int]$script:Limits.slots[$ln]; busy = $busy }
        }
        $hb.lanes = $lanes
        $hb.limits = $script:Limits.source
        $hb.unsourced = @(Get-Unsourced $script:Limits)
        # Старі копії claude_run.ps1 читають одну узяту позначку: перша зайнята.
        if ($null -ne $first) {
            $hb.marker = $first.marker; $hb.engine = $(if ($first.slot -like 'codex-*') { 'codex' } else { 'agy' }); $hb.model = $first.model
            try { $hb.since = ([datetime]::ParseExact($first.since, "yyyy-MM-dd'T'HH:mm:ss'Z'", [cultureinfo]::InvariantCulture, 'AssumeUniversal,AdjustToUniversal')).ToLocalTime().ToString('s') } catch { $null = $_ }
        }
        try {
            $c = (Read-FileText (Join-Path $RunsDir 'usage.json')) | ConvertFrom-Json
            $u = ConvertFrom-UsageText ([string]$c.text) ([long]$c.time)
            $hb.quota = [ordered]@{ read = (Get-UtcStamp $u.Read.UtcDateTime); known = $u.Known
                windows = @(foreach ($w in @($u.Windows | Select-Object -First 12)) {
                    [ordered]@{ g = (ConvertTo-GroupCode $w.Name); w = $w.Window; left = $w.Left; reset = $(if ($null -ne $w.Reset) { Get-UtcStamp $w.Reset.UtcDateTime } else { '' }) }
                }) }
        } catch { $null = $_ }
        try { $hb.codex = ConvertTo-PlainJson ((Read-FileText (Join-Path $RunsDir 'quota-codex.json')) | ConvertFrom-Json) } catch { $null = $_ }
        $hb.codex_fallback = (Test-CodexFallback)
        $hb.wait = @(foreach ($w in @(Get-WaitingMarkers | Select-Object -First 12)) { [ordered]@{ marker = $w.Marker; until = $w.Until; g = $w.Group } })
        try { $hb.health = Get-GeminiHealth } catch { Write-Log "здоров'я: $($_.Exception.Message)" }
    }
    # Такт, потужність, причини обмеження, джерело живлення й режим — як їх бачить обліковий запис gemini; нечитане — `?`.
    try { $hb.gpu = Get-GpuPowerInfo (Get-GpuTelemetry) } catch { Write-Log "GPU: такт і живлення: $($_.Exception.Message)" }
    try { Write-FileAtomic (Join-Path $OutDir 'heartbeat.json') ($hb | ConvertTo-Json -Compress -Depth 6) } catch { Write-Log "heartbeat: $($_.Exception.Message)" }
}

# Процес наряду: слот (замок на весь прогін), GPU (оренда, ворота спільні з claude-run), прогін (копію задачі дає Invoke-Task).
function Invoke-Worker {
    $job = $script:Job
    $lim = @{ slots = @{} }
    foreach ($p in $job.limits.PSObject.Properties) { $lim[$p.Name] = $p.Value }
    $script:Limits = $lim
    if (-not $script:Bound.ContainsKey('TurnMinutes')) { $script:TurnMinutes = [double]$lim['agy_turn_minutes'] }
    if (-not $script:Bound.ContainsKey('TotalMinutes')) { $script:TotalMinutes = [double]$lim['agy_total_minutes'] }
    if (-not $script:Bound.ContainsKey('CodexStallMinutes')) { $script:CodexStallMinutes = [double]$lim['codex_stall_minutes'] }
    $statePath = Get-StatePath (Get-MarkerKey @{ Name = $job.name; Sha = $job.sha })
    $slotLock = Open-Lock (Join-Path $script:SlotDir "$($job.slot).lock")
    if ($null -eq $slotLock) { Remove-Claim $statePath; Write-Log "слот $($job.slot) зайнятий — позначку не взято"; return $script:WorkerSlotBusy }
    $gpu = $false
    $failReason = ''
    $info = Join-Path $script:SlotDir "$($job.slot).json"
    try {
        if ($job.gpu) {
            $why = Enter-GpuLease $job
            if ($why) { Remove-Claim $statePath; Write-Log "GPU зайнята ($why) — $($job.name) лишається в черзі"; return $script:WorkerGpuBusy }
            $gpu = $true
        }
        Write-FileAtomic $info (([ordered]@{ slot = $job.slot; lane = $job.lane; marker = $job.name; slug = $job.slug; model = $job.model
                    since = (Get-UtcStamp (Get-Date)); gpu = [bool]$job.gpu; prio = $job.prio; pid = $PID; id = [string]$job.id
                    copy = (Join-Path (Join-Path $RunsDir 'w') ([string]$job.id)) }) | ConvertTo-Json -Compress)
        $M = [pscustomobject]@{ Ref = $job.ref; Name = $job.name; Sha = $job.sha; Time = [long]$job.time; Slug = $job.slug; Model = $job.model
            N = [string]$job.n; Cond = [string]$job.cond; Prio = $job.prio; Deadline = $job.deadline; Gpu = [bool]$job.gpu; Lane = $job.lane }
        Set-BrowserGpuPolicy (Join-Path $script:SlotDir ($job.slot + '-browser'))
        Invoke-Task $M $job
        0
    } catch {
        Add-HealthException $_.Exception; Write-Log "процес наряду $($job.name): $($_.Exception.Message)"
        $failReason = Get-FailReason $_
        1
    } finally {
        if ($gpu) { Exit-GpuLease $job }
        Remove-Item -LiteralPath $info -Force -ErrorAction SilentlyContinue
        # Помилка до STARTED (робоча копія тощо) не лишає claim: позначка повертається в чергу (10162).
        Close-FailedStart ([pscustomobject]@{ Ref = $job.ref; Name = $job.name; Sha = $job.sha; Slug = $job.slug; Model = $job.model
                N = [string]$job.n; Cond = [string]$job.cond }) ([string]$job.id) $statePath $failReason ([string](Get-JsonProp (Get-JsonProp $job 'sel') 'engine'))
        $slotLock.Dispose()
    }
}

function Initialize-SharedMarkerState {
    <# Переносить стан у наявну теку обміну під замком планувальника, дочекавшись старих процесів.

    Переписування байтів створює файли з ACL теки обміну; Copy/Move перенесли б приватну ACL.
    До ready читач не має права трактувати відсутність стану як NEW. Стару історію лишаємо на місці. #>
    $target = Join-Path $OutDir 'marker-state'
    $ready = Join-Path $target 'ready'
    if (Test-Path -LiteralPath $ready) { return $target }
    $locks = New-Object Collections.ArrayList
    try {
        # Штатна перевірка живого слота має бачити його справжнього власника, а не наш замок перенесення.
        Clear-OrphanClaims $RunsDir
        foreach ($file in @(Get-ChildItem -LiteralPath $script:SlotDir -Filter '*.lock' -File)) {
            $lock = Open-Lock $file.FullName
            if ($null -eq $lock) { Write-Log 'перенесення стану: старий процес ще тримає слот'; return '' }
            [void]$locks.Add($lock)
        }
        # Свіжий claim може ще не дійти до замка слота; його теж не обганяємо.
        $pending = @(foreach ($claim in @(Get-ChildItem -LiteralPath $script:StateDir -Filter '*.claim' -File)) {
            $state = $claim.FullName -replace '\.claim$', '.txt'
            # STARTED без зайнятого слота відновить штатний Resume-Interrupted вже після перенесення.
            if (-not (Test-Path -LiteralPath $state) -or -not ((Read-FileText $state)).StartsWith('STARTED ')) { $claim }
        })
        if ($pending.Count) {
            Write-Log 'перенесення стану: чекаю завершення старих узятих позначок'
            return ''
        }
        [void][IO.Directory]::CreateDirectory($target)
        foreach ($file in @(Get-ChildItem -LiteralPath $script:StateDir -File)) {
            # part не є завершеним записом; усі кінцеві стани й бічні файли зберігаємо.
            if ($file.Extension -ceq '.part') { continue }
            Write-FileAtomic (Join-Path $target $file.Name) ((Read-FileText $file.FullName))
        }
        Write-FileAtomic $ready '1'
        Write-Log "стан позначок: $target"
        return $target
    } finally { foreach ($lock in $locks) { $lock.Dispose() } }
}


function Restore-FinishedMarkerState([string]$Target) {
    <# Один раз повертає в спільну теку завершені стани, яких там нема: «ready» міг з'явитися раніше за перенесення чи без
    нього (порожнє або інше джерело), і тоді виконані позначки ставали NEW та йшли вдруге (повтор 01–04.11 після 13:26).

    Джерела: (1) завершені файли старого приватного `gemini-runs/state`; (2) результати прогонів `<OutDir>\<id>.json`
    (slug, модель, спроба, умови, sha позначки, код) — ключ відновлюється так само, як читає смуга. Існуючий стан не
    чіпаємо (Move без перезапису); QUOTA_ZERO чи ISOLATION — не кінець позначки. Прапор `restored` — разовість, щоб
    свідомо знятий стан не воскресав. #>
    $flag = Join-Path $Target 'restored'
    if (Test-Path -LiteralPath $flag) { return }
    $added = 0
    $put = {
        param([string]$Path, [string]$Text)
        if ([IO.File]::Exists($Path) -or [IO.File]::Exists(($Path -replace '\.txt$', '.claim'))) { return 0 }
        $tmp = $Path + '.' + [guid]::NewGuid().ToString('N') + '.part'
        [IO.File]::WriteAllText($tmp, $Text, $script:Utf8)
        try { [IO.File]::Move($tmp, $Path); 1 } catch { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue; 0 }
    }
    $old = Join-Path $RunsDir 'state'
    $results = @(Get-ChildItem -LiteralPath $OutDir -Filter '*.json' -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -cmatch '^[0-9]{8}-[0-9]{6}-[0-9a-f]{12}\.json$' } | Sort-Object Name -Descending)
    foreach ($file in $results) {
        try {
            $r = (Read-FileText $file.FullName) | ConvertFrom-Json
            $code = [string](Get-JsonProp $r 'code'); $slug = [string](Get-JsonProp $r 'slug'); $model = [string](Get-JsonProp $r 'model')
            $n = [string](Get-JsonProp $r 'n'); $cond = [string](Get-JsonProp $r 'cond'); $sha = [string](Get-JsonProp $r 'marker')
            if (-not $code -or $code -cin @('QUOTA_ZERO', 'ISOLATION') -or $sha -cnotmatch '^[0-9a-f]{40}$' -or -not $slug -or -not $model -or $n -cnotmatch '^[1-9][0-9]*$') { continue }
            $ref = "refs/remotes/origin/gemini-queue/$slug/$model/$n" + $(if ($cond) { "/$cond" } else { '' })
            # Завершений результат важливіший за старий WAIT, крім WAIT, записаного після нього (повтор після сну чи квоти).
            $prev = Get-StatePath "$ref $sha" $old
            if ([IO.File]::Exists($prev) -and (Read-FileText $prev).StartsWith('WAIT ') -and
                (Get-Item -LiteralPath $prev).LastWriteTimeUtc -gt $file.LastWriteTimeUtc) { continue }
            $added += & $put (Get-StatePath "$ref $sha" $Target) ('DONE ' + $file.BaseName + ' ' + $code)
        } catch { Write-Log "відновлення стану: $($file.Name): $($_.Exception.Message)" }
    }
    foreach ($file in @(Get-ChildItem -LiteralPath $old -Filter '*.txt' -File -ErrorAction SilentlyContinue)) {
        try {
            $text = (Read-FileText $file.FullName)
            if ($file.Extension -ceq '.txt' -and -not $text.StartsWith('STARTED ')) { $added += & $put (Join-Path $Target $file.Name) $text }
        } catch { Write-Log "відновлення стану: $($file.Name): $($_.Exception.Message)" }
    }
    Write-FileAtomic $flag ([string]$added)
    Write-Log "стан позначок: відновлено завершених $added"
}


function Main {
    if ($MeasureProfile) { return (Invoke-ProfileMeasure) }
    if ($WorkerFile) { $script:Job = Read-WorkerJob $WorkerFile }
    $script:StateDir = Join-Path $RunsDir 'state'
    $script:SlotDir = Join-Path $RunsDir 'slots'
    foreach ($d in @($RunsDir, $script:StateDir, $script:SlotDir, $OutDir, $LaneDir)) { [void](New-Item -ItemType Directory -Force -Path $d) }
    $script:NoHooks = Join-Path ([System.IO.Path]::GetTempPath()) ('no-hooks-' + [guid]::NewGuid().ToString('N'))
    $script:HealthAlertDir = Join-Path $OutDir 'alerts'
    if ($WorkerFile) {
        $script:StateDir = Join-Path $OutDir 'marker-state'
        if (-not (Test-Path -LiteralPath (Join-Path $script:StateDir 'ready'))) { throw 'STATE_NOT_READY' }
        return (Invoke-Worker)
    }
    $script:CurrentIsolation = ''
    $script:HeartbeatAction = { Write-Heartbeat $script:CurrentIsolation }
    $lockFile = Open-Lock (Join-Path $RunsDir 'lock')
    if ($null -eq $lockFile) { return 0 }
    try {
        $shared = Initialize-SharedMarkerState
        if (-not $shared) { return 0 }
        $script:StateDir = $shared
        Restore-FinishedMarkerState $shared
        $workers = New-Object System.Collections.ArrayList
        $first = $true; $clean = $true
        while ($true) {
            $ver = Get-VersionSwitch
            if ($ver) { Write-VersionSwitch $ver; break }
            $iso = Test-Isolation
            $script:CurrentIsolation = $iso
            if ($iso) {
                Write-Log "ізоляція: $iso — нових прогонів нема"; Write-IsolationStatus $iso; Write-Heartbeat $iso
                if (@($workers | Where-Object { -not $_.Proc.HasExited }).Count -eq 0) { return 0 }
                Wait-Workers $workers 1; continue
            }
            if ($first) {
                $origin = (Invoke-Git @('remote', 'get-url', 'origin')).Out.Trim()
                if (($origin.TrimEnd('/') -replace '\.git$', '') -ne ($RepoUrl.TrimEnd('/') -replace '\.git$', '')) {
                    Write-Log "origin клону ($origin) не $RepoUrl — прогонів нема"
                    return 1
                }
            }
            $started = 0
            try {
                [void](Repair-GpuModels)
                Invoke-PassFetch @('fetch', '-q', '--prune', '--no-tags', 'origin',
                        '+refs/heads/main:refs/remotes/origin/main',
                        '+refs/heads/gemini/*:refs/remotes/origin/gemini/*',
                        '+refs/heads/gemini-queue/*:refs/remotes/origin/gemini-queue/*')
                $script:Limits = Get-Limits
                # Перервані й накопичене — після першого успішного fetch: прохід, що впав на fetch, їх не знімає.
                if ($clean) { Resume-Interrupted; Clear-TaskCopies (Join-Path $RunsDir 'w') { param($Id) Get-RunDelivered $Id }; $clean = $false }
                Import-SleepRetries
                Clear-OrphanClaims $RunsDir
                $script:Agy = Find-EngineExe $AgyExe
                if ($script:Agy) { [void](Read-Usage) }
                Wait-PowerPause  # без світла нові позначки не стартують
                $started = Start-Markers $workers
                Update-HoldSignals $script:Held { param($l) Add-HoldLine $l }
            } catch { Add-HealthException $_.Exception; Write-Log "прохід: $($_.Exception.Message)" }
            $first = $false
            foreach ($w in @($workers | Where-Object { $_.Proc.HasExited })) { $workers.Remove($w) }
            Write-Heartbeat ''
            if ($workers.Count -eq 0 -and $started -eq 0) { break }
            Wait-Workers $workers (Get-Limit $script:Limits 'PollMinutes' 'poll_minutes')
        }
        0
    } catch {
        Add-HealthException $_.Exception; Write-Log "збій обгортки: $($_.Exception.Message)"
        1
    } finally {
        [void](Repair-GpuModels)
        $lockFile.Dispose()
    }
}

if ($MyInvocation.InvocationName -ne '.') { exit (Main) }
