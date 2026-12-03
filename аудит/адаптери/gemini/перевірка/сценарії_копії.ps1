#Requires -Version 5.1
# Мірило наряду обгортка-ресурс-слотів: місце теки задачі під час задачі й після доставки на справжньому дереві
# репозиторію (CI — його checkout), а також давні копії, що лишаються чи прибираються першим проходом.
param([Parameter(Mandatory=$true)][string]$SourceDir)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
$utf = New-Object Text.UTF8Encoding($false)
$tmp = Join-Path ([IO.Path]::GetTempPath()) ('kopiia-test-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($tmp)
$bad = 0
function Check([string]$Name, [bool]$Ok) {
    <# Кожен провал мірила лишається червоним і впливає на код завершення. #>
    if ($Ok) { "✓ $Name" } else { "✗ $Name"; $script:bad++ }
}
function Scenario([string]$Name, [scriptblock]$Body) {
    try { & $Body } catch { Check "$Name — $($_.Exception.Message) $($_.ScriptStackTrace)" $false }
}
function Get-DirBytes([string]$Dir) {
    <# Байти файлів теки (без .git-файлу worktree); нема теки — 0. #>
    if (-not (Test-Path -LiteralPath $Dir)) { return 0L }
    $sum = 0L
    foreach ($f in [IO.Directory]::EnumerateFiles($Dir, '*', [IO.SearchOption]::AllDirectories)) { $sum += (New-Object IO.FileInfo $f).Length }
    $sum
}
function MB([long]$Bytes) { [Math]::Round($Bytes / 1MB, 1) }
$realRepo = ''
try {
    $GitExe = (Get-Command git).Source
    $RepoDir = (Resolve-Path (Join-Path $SourceDir '../../..')).Path; $realRepo = $RepoDir
    $LaneDir = Join-Path $tmp 'lanes'
    . (Join-Path $SourceDir 'queue_lanes.ps1')
    $script:NoHooks = Join-Path $tmp 'no-hooks'; $script:SlotDir = Join-Path $tmp 'slots'
    foreach ($d in @($script:NoHooks, $script:SlotDir)) { [void][IO.Directory]::CreateDirectory($d) }
    $script:Log = New-Object System.Collections.Generic.List[string]
    function Write-Log([string]$Text) { $script:Log.Add($Text) }

    Scenario 'копія задачі на дереві репозиторію' {
        $commit = (Invoke-Git @('rev-parse', 'HEAD')).Out.Trim()
        $sizes = @{}; $full = 0L
        foreach ($e in (Invoke-Git @('ls-tree', '-r', '-l', '-z', $commit)).Out.Split([char]0)) {
            if ($e -match '^[0-7]{6} blob [0-9a-f]{40,64} +([0-9]+)\t(.+)$') { $sizes[$Matches[2]] = [long]$Matches[1]; $full += [long]$Matches[1] }
        }
        $skip = @((Get-ArchiveDirs $commit '').Dirs)
        $skipBytes = 0L
        foreach ($p in $sizes.Keys) { foreach ($d in $skip) { if ($p.StartsWith($d + '/', [StringComparison]::Ordinal)) { $skipBytes += $sizes[$p]; break } } }
        $dir = Join-Path (Join-Path $tmp 'w') 'run-1'
        $temp0 = $env:TEMP; $clone = $script:RepoDir
        $repo = New-TaskCopy $dir $commit ''
        $during = Get-DirBytes $repo
        "  ДО: повна копія слота $(MB $full) МБ (усі відстежувані файли), лишалась після задачі"
        "  ПІСЛЯ під час задачі: $(MB $during) МБ ($($skip.Count) тек-архівів не викладено, $(MB $skipBytes) МБ)"
        Check 'git і TEMP/TMP — у теці задачі' ($script:RepoDir -ceq $repo -and $env:TEMP -ceq (Join-Path $dir 'tmp') -and $env:TMP -ceq $env:TEMP)
        Check 'копія чиста й на коміті задачі' ((Invoke-Git @('status', '--porcelain')).Out.Trim() -eq '' -and (Invoke-Git @('rev-parse', 'HEAD')).Out.Trim() -ceq $commit)
        Check 'теки-архіви не викладено' ($skip.Count -gt 0 -and -not (Test-Path -LiteralPath (Join-Path $repo $skip[0])))
        Check 'решта дерева на місці' ((Test-Path -LiteralPath (Join-Path $repo 'AGENTS.md')) -and (Test-Path -LiteralPath (Join-Path $repo 'аудит/адаптери/gemini/queue_lanes.ps1')))
        Check 'копія менша за половину повної' ($during -gt 0 -and $during -lt $full / 2)
        $small = $skip[-1]
        [void](Invoke-Git @('sparse-checkout', 'add', "/$small/"))
        Check "сесія додає потрібну теку сама ($small)" ((Test-Path -LiteralPath (Join-Path $repo $small)) -and (Invoke-Git @('status', '--porcelain')).Out.Trim() -eq '')
        Check 'тека, названа в наряді, лишається у копії' (-not (@((Get-ArchiveDirs $commit "Дивись ``$($skip[0])/звіт.md``.").Dirs) -ccontains $skip[0]))
        Check 'промпт називає теку задачі й sparse-checkout' ((Get-TaskDirText $dir).Contains($dir) -and (Get-TaskDirText $dir).Contains('git sparse-checkout add'))
        $kept = Close-TaskCopy @($commit)
        $after = Get-DirBytes $dir
        "  ПІСЛЯ доставки: $(MB $after) МБ"
        Check 'після доставки теки задачі нема, клон і TEMP — як були' ($kept -eq '' -and $after -eq 0 -and $script:RepoDir -ceq $clone -and $env:TEMP -ceq $temp0)
        Check 'worktree копії знято з клону' (-not ((Invoke-Git @('worktree', 'list', '--porcelain')).Out.Contains($repo.Replace('\', '/'))) -and -not ((Invoke-Git @('worktree', 'list', '--porcelain')).Out.Contains($repo)))
    }

    Scenario 'недоставлене лишається, накопичене прибирається' {
        $origin = Join-Path $tmp 'origin.git'; $clone = Join-Path $tmp 'clone'
        & git init -q --bare $origin; & git init -q -b main $clone
        & git -C $clone config user.name 'стенд'; & git -C $clone config user.email 'stend@example.invalid'
        & git -C $clone remote add origin $origin
        [void][IO.Directory]::CreateDirectory("$clone/аудит/проби/архів")
        [IO.File]::WriteAllText("$clone/a.txt", '1', $utf); [IO.File]::WriteAllText("$clone/аудит/проби/архів/x.txt", 'x', $utf)
        & git -C $clone add -A; & git -C $clone commit -q -m 'початкова'; & git -C $clone push -q origin main
        & git -C $clone fetch -q origin
        $script:RepoDir = $clone; $root = Join-Path $tmp 'w2'
        $dir = Join-Path $root 'run-kept'
        $repo = New-TaskCopy $dir 'refs/remotes/origin/main' ''
        & git -C $repo -c user.name=стенд -c user.email=stend@example.invalid commit -q --allow-empty -m 'незапушене'
        $kept = Close-TaskCopy @()
        Check 'тека з незапушеним комітом лишається з kept.txt' ($kept -ceq $dir -and (Test-Path -LiteralPath (Join-Path $dir 'kept.txt')) -and $script:RepoDir -ceq $clone)
        $busy = Join-Path $root 'run-busy'
        [void](New-TaskCopy $busy 'refs/remotes/origin/main' ''); $script:TaskCopy = $null; $script:RepoDir = $clone
        $lock = Open-Lock (Join-Path $script:SlotDir 'claude-1.lock')
        [IO.File]::WriteAllText((Join-Path $script:SlotDir 'claude-1.json'), (@{ slot = 'claude-1'; copy = $busy } | ConvertTo-Json -Compress), $utf)
        & git -C $clone worktree add -q --detach (Join-Path $root 'agy-1') 'refs/remotes/origin/main'
        $before = @(Get-ChildItem -LiteralPath $root -Directory).Count
        Clear-TaskCopies $root { @() }
        $lock.Dispose()
        Check 'перший прохід прибрав давню копію слота' (-not (Test-Path -LiteralPath (Join-Path $root 'agy-1')) -and $before -eq 3)
        Check 'копію зайнятого слота й недоставлене не чіпає' ((Test-Path -LiteralPath (Join-Path $busy 'repo/a.txt')) -and (Test-Path -LiteralPath (Join-Path $dir 'kept.txt')))
        Clear-TaskCopies $root { @() }
        Check 'звільнений слот: копію прибрано наступним проходом' (-not (Test-Path -LiteralPath $busy) -and (Test-Path -LiteralPath $dir))
    }
    Scenario 'утримана копія відв''язана від гілки наряду, локальна гілка клону — не доставлене' {
        # ДО: процес наряду й прибирання накопиченого рахували доставленим `--branches`, тож коміт агента лише в локальній
        # гілці клону (бандл не вдався) копію не утримував; утримана копія лишалась на гілці (`checkout --detach` падав під
        # замком індексу), і `checkout -B` наступної спроби тієї самої позначки відкочував її HEAD на старт.
        $origin = Join-Path $tmp 'o-hold.git'; $clone = Join-Path $tmp 'c-hold'
        & git init -q --bare $origin; & git init -q -b main $clone
        & git -C $clone config user.name 'стенд'; & git -C $clone config user.email 'stend@example.invalid'
        & git -C $clone remote add origin $origin
        [IO.File]::WriteAllText("$clone/a.txt", '1', $utf)
        & git -C $clone add -A; & git -C $clone commit -q -m 'початкова'; & git -C $clone push -q origin main
        & git -C $clone fetch -q origin
        $script:RepoDir = $clone; $root = Join-Path $tmp 'w-hold'
        $base = (Invoke-Git @('rev-parse', 'refs/remotes/origin/main')).Out.Trim()
        # Спроба позначки, як у Invoke-Task: копія на старті й гілка наряду `checkout -f --ignore-other-worktrees -B`.
        $attempt = {
            param([string]$Name)
            $r = New-TaskCopy (Join-Path $root $Name) $base ''
            [void](Invoke-CopyGit @('checkout', '-q', '-f', '--ignore-other-worktrees', '-B', 'gemini/x', $base))
            $r
        }
        $repo1 = & $attempt 'run-1'
        & git -C $repo1 -c user.name=стенд -c user.email=stend@example.invalid commit -q --allow-empty -m 'агент'
        [IO.File]::WriteAllText("$repo1/незакомічене.txt", 'x', $utf)
        $agent = (Invoke-Git @('rev-parse', 'HEAD') -Dir $repo1).Out.Trim()
        $old = [int](Invoke-Git @('rev-list', '--count', 'HEAD', '--not', '--branches', '--remotes') -Dir $repo1).Out.Trim()
        $ilock = Join-Path (Invoke-Git @('rev-parse', '--absolute-git-dir') -Dir $repo1).Out.Trim() 'index.lock'
        [IO.File]::WriteAllText($ilock, '', $utf)
        $kept = Close-TaskCopy @()
        Remove-Item -LiteralPath $ilock -Force
        Check "16918 ДО: поза --branches --remotes недоставлених $old — копію прибирали; ПІСЛЯ: лишається з kept.txt" ($old -eq 0 -and $kept -ceq (Join-Path $root 'run-1') -and (Test-Path -LiteralPath (Join-Path $kept 'kept.txt')))
        Check '16917 утримана під замком індексу копія відв''язана від гілки, HEAD — коміт агента' ((Invoke-Git @('symbolic-ref', '-q', 'HEAD') -AllowFail -Dir $repo1).Code -eq 1 -and (Invoke-Git @('rev-parse', 'HEAD') -Dir $repo1).Out.Trim() -ceq $agent)
        [void](& $attempt 'run-2')
        Check '16917 повтор позначки: гілка — на старті, утримана копія — на коміті агента з незакоміченим' ((Invoke-Git @('rev-parse', 'refs/heads/gemini/x') -Dir $clone).Out.Trim() -ceq $base -and (Invoke-Git @('rev-parse', 'HEAD') -Dir $repo1).Out.Trim() -ceq $agent -and (Test-Path -LiteralPath "$repo1/незакомічене.txt"))
        Check 'копію повтору без комітів поза origin прибрано' ((Close-TaskCopy @()) -eq '' -and -not (Test-Path -LiteralPath (Join-Path $root 'run-2')) -and $script:RepoDir -ceq $clone)
    }
    Scenario 'копія чекання мережі: лишається з незакоміченим, повтор бере її ж' {
        # ДО (01.12): обрив мережі — кінець AGY_ERROR, копію прибрано разом із 26 хв незакоміченої роботи. ПІСЛЯ: копію,
        # на яку вказує стан WAIT (`run`), не прибирає ні кінець прогону, ні перший прохід; повтор робить її знову робочою.
        $origin = Join-Path $tmp 'o-net.git'; $clone = Join-Path $tmp 'c-net'
        & git init -q --bare $origin; & git init -q -b main $clone
        & git -C $clone config user.name 'стенд'; & git -C $clone config user.email 'stend@example.invalid'
        & git -C $clone remote add origin $origin
        [IO.File]::WriteAllText("$clone/a.txt", '1', $utf)
        & git -C $clone add -A; & git -C $clone commit -q -m 'початкова'; & git -C $clone push -q origin main
        & git -C $clone fetch -q origin
        $script:RepoDir = $clone; $root = Join-Path $tmp 'w-net'
        $script:StateDir = Join-Path $tmp 'state-net'; [void][IO.Directory]::CreateDirectory($script:StateDir)
        $base = (Invoke-Git @('rev-parse', 'refs/remotes/origin/main')).Out.Trim()
        $id = '20261201-193255-8a69cf48ad8b'; $dir = Join-Path $root $id; $temp0 = $env:TEMP
        $repo = New-TaskCopy $dir $base ''
        [void](Invoke-CopyGit @('checkout', '-q', '-f', '--ignore-other-worktrees', '-B', 'gemini/x', $base))
        [IO.File]::WriteAllText("$repo/незакомічене.txt", 'x', $utf)
        $m = [pscustomobject]@{ Name = 'gemini-queue/x/gemini-4-neon-high/1'; Sha = $base }
        [void](Set-NetworkWait $m @{ head = ''; base = $base; run = $id; conversation = 'c-1' })
        $kept = Close-TaskCopy @() 'чекає мережі'
        Check 'кінець прогону в чеканні: копія з незакоміченим лишається без kept.txt, голова відв''язана, клон і TEMP — як були' ($kept -ceq $dir -and (Test-Path -LiteralPath "$repo/незакомічене.txt") -and -not (Test-Path -LiteralPath (Join-Path $dir 'kept.txt')) -and (Invoke-Git @('symbolic-ref', '-q', 'HEAD') -AllowFail -Dir $repo).Code -eq 1 -and $script:RepoDir -ceq $clone -and $env:TEMP -ceq $temp0)
        Clear-TaskCopies $root { @() }
        Check 'перший прохід: копію, на яку вказує стан WAIT, не прибрано' (Test-Path -LiteralPath "$repo/незакомічене.txt")
        Check 'основа не предок голови — копію не взято' ((Use-TaskCopy $dir ('0' * 40)) -eq '' -and $script:RepoDir -ceq $clone)
        $again = Use-TaskCopy $dir $base
        [void](Invoke-CopyGit @('checkout', '-q', '--ignore-other-worktrees', '-B', 'gemini/x'))
        Check 'повтор: та сама копія робоча, гілка наряду на ній, незакомічене на місці' ($again -ceq $repo -and $script:RepoDir -ceq $repo -and $env:TEMP -ceq (Join-Path $dir 'tmp') -and (Invoke-Git @('symbolic-ref', '-q', 'HEAD') -Dir $repo).Out.Trim() -ceq 'refs/heads/gemini/x' -and (Test-Path -LiteralPath "$repo/незакомічене.txt"))
        Check 'після повтору копію прибрано як звичайну' ((Close-TaskCopy @()) -eq '' -and -not (Test-Path -LiteralPath $dir) -and $script:RepoDir -ceq $clone)
        Remove-Item -LiteralPath $script:StateDir -Recurse -Force
    }
    Scenario 'копія чекання з незлитим індексом: повтор прив''язує гілку без перемикання дерева' {
        # Агент доставив коміт у origin (гілка наряду там), main пішов уперед, злиття main у гілку — конфлікт.
        # ДО: повтор прив'язував гілку `checkout -B` — на копії, яку обрив мережі застав посеред розв'язання конфліктів злиття,
        # він падав «you need to resolve your current index first» (кінцевий CRASH до запуску агента), а прибирання стирало
        # розв'язання, коли голова без недоставлених комітів. ПІСЛЯ: Restore-CopyBranch (update-ref + symbolic-ref) індекс,
        # дерево й MERGE_HEAD не чіпає; збій до агента лишає копію з kept.txt (Close-TaskCopy -Keep).
        $origin = Join-Path $tmp 'o-conf.git'; $clone = Join-Path $tmp 'c-conf'
        & git init -q --bare $origin; & git init -q -b main $clone
        & git -C $clone config user.name 'стенд'; & git -C $clone config user.email 'stend@example.invalid'
        & git -C $clone remote add origin $origin
        [IO.File]::WriteAllText("$clone/a.txt", "1`n", $utf)
        & git -C $clone add -A; & git -C $clone commit -q -m 'початкова'; & git -C $clone push -q origin main
        $base = (& git -C $clone rev-parse HEAD).Trim()
        [IO.File]::WriteAllText("$clone/a.txt", "main`n", $utf)
        & git -C $clone commit -q -a -m 'main'; & git -C $clone push -q origin main
        & git -C $clone reset -q --hard $base; & git -C $clone fetch -q origin
        $script:RepoDir = $clone; $root = Join-Path $tmp 'w-conf'
        $dir = Join-Path $root 'run-conf'; $temp0 = $env:TEMP
        $repo = New-TaskCopy $dir $base ''
        [void](Invoke-CopyGit @('checkout', '-q', '-f', '--ignore-other-worktrees', '-B', 'gemini/x', $base))
        [IO.File]::WriteAllText("$repo/a.txt", "agent`n", $utf)
        & git -C $repo -c user.name=стенд -c user.email=stend@example.invalid commit -q -a -m 'агент'
        & git -C $repo push -q origin HEAD:refs/heads/gemini/x
        [void](Invoke-Git @('-c', 'user.name=стенд', '-c', 'user.email=stend@example.invalid', 'merge', '-q', 'origin/main') -AllowFail -Dir $repo)
        $snap = { @((Invoke-Git @('ls-files', '-u') -Dir $repo).Out, (Invoke-Git @('status', '--porcelain') -Dir $repo).Out, [IO.File]::ReadAllText("$repo/a.txt"), (Invoke-Git @('rev-parse', '-q', '--verify', 'MERGE_HEAD') -AllowFail -Dir $repo).Out) -join '|' }
        $before = & $snap
        Check 'злиття main у гілку агента — конфлікт: незлиті записи індексу й MERGE_HEAD' ((Invoke-Git @('ls-files', '-u') -Dir $repo).Out.Trim() -ne '' -and (Invoke-Git @('rev-parse', '-q', '--verify', 'MERGE_HEAD') -AllowFail -Dir $repo).Code -eq 0)
        $kept = Close-TaskCopy @() 'чекає мережі'
        Check 'утримана копія: голова відв''язана, індекс і конфлікт ті самі' ($kept -ceq $dir -and (Invoke-Git @('symbolic-ref', '-q', 'HEAD') -AllowFail -Dir $repo).Code -eq 1 -and (& $snap) -ceq $before)
        $agent = (Invoke-Git @('rev-parse', 'HEAD') -Dir $repo).Out.Trim()
        [void](Use-TaskCopy $dir $base)
        $old = Invoke-Git @('checkout', '-q', '--ignore-other-worktrees', '-B', 'gemini/x') -AllowFail
        "  ДО: checkout -B на копії з незлитим індексом — код $($old.Code): $(@($old.Err.Trim() -split '\r?\n')[0])"
        Check 'ДО: checkout -B падає на незлитому індексі' ($old.Code -ne 0 -and $old.Err -match 'resolve your current index')
        Restore-CopyBranch 'gemini/x'
        Check 'ПІСЛЯ: гілка наряду на голові копії, HEAD — на гілці' ((Invoke-Git @('symbolic-ref', '-q', 'HEAD') -Dir $repo).Out.Trim() -ceq 'refs/heads/gemini/x' -and (Invoke-Git @('rev-parse', 'refs/heads/gemini/x') -Dir $repo).Out.Trim() -ceq $agent)
        Check 'ПІСЛЯ: незлиті записи індексу, робоче дерево, MERGE_HEAD — без змін' ((& $snap) -ceq $before)
        $kept = Close-TaskCopy @() 'повтор не дійшов до агента' -Keep
        Check 'збій до агента (-Keep): копія лишається з kept.txt і конфліктом, клон і TEMP — як були' ($kept -ceq $dir -and (Test-Path -LiteralPath (Join-Path $dir 'kept.txt')) -and (& $snap) -ceq $before -and $script:RepoDir -ceq $clone -and $env:TEMP -ceq $temp0)
        Clear-TaskCopies $root { @() }
        Check 'прибирання накопиченого копію з kept.txt не чіпає' (Test-Path -LiteralPath "$repo/a.txt")
        [void](Use-TaskCopy $dir $base)
        [void](Close-TaskCopy @())
        Check 'ДО: без -Keep голова без недоставлених комітів — копію з розв''язанням стерто' (-not (Test-Path -LiteralPath $dir) -and $script:RepoDir -ceq $clone)
    }
    Scenario 'спільний конфіг клону: зміни нарядом — у журнал, власні зміни обгортки — ні' {
        # ДО: наряд у копії виконав `git fetch --unshallow --filter=blob:none` — клон став частковим для всіх копій, ніхто
        # цього не бачив (`remote.origin.promisor` лежить у спільному конфігу клону). ПІСЛЯ: Close-TaskCopy пише ключі.
        $origin = Join-Path $tmp 'o-cfg.git'; $clone = Join-Path $tmp 'c-cfg'
        & git init -q --bare $origin; & git init -q -b main $clone
        & git -C $clone config user.name 'стенд'; & git -C $clone config user.email 'stend@example.invalid'
        & git -C $clone remote add origin $origin
        [IO.File]::WriteAllText("$clone/a.txt", '1', $utf)
        & git -C $clone add -A; & git -C $clone commit -q -m 'початкова'; & git -C $clone push -q origin main
        & git -C $clone fetch -q origin
        & git -C $clone config stend.staryj 1; & git -C $clone config stend.zminnyj 1
        $script:RepoDir = $clone; $root = Join-Path $tmp 'w-cfg'
        $n0 = $script:Log.Count
        $repo = New-TaskCopy (Join-Path $root 'run-1') 'refs/remotes/origin/main' ''
        & git -C $repo checkout -q -B gemini/stend 'refs/remotes/origin/main'
        $ext = (& git -C $clone config --local --get extensions.worktreeConfig)
        [void](Close-TaskCopy @('--remotes'))
        $l = @($script:Log | Select-Object -Skip $n0 | Where-Object { $_.Contains('спільний конфіг клону') })
        "  власні зміни обгортки: extensions.worktreeConfig у конфігу клону = '$ext'; гілка наряду пише branch.*"
        Check "копія без змін наряду (sparse-checkout, checkout -B — власні зміни обгортки): рядка нема — $($l -join ' | ')" ($l.Count -eq 0 -and $script:RepoDir -ceq $clone)
        $n0 = $script:Log.Count
        $repo = New-TaskCopy (Join-Path $root 'run-2') 'refs/remotes/origin/main' ''
        & git -C $repo config remote.origin.promisor true
        & git -C $repo config remote.origin.partialclonefilter blob:none
        & git -C $repo config stend.novyj 1
        & git -C $repo config stend.tajne 'tok-SEKRET-123'
        & git -C $repo config stend.zminnyj 2
        & git -C $repo config --unset stend.staryj
        [void](Close-TaskCopy @('--remotes'))
        $l = @($script:Log | Select-Object -Skip $n0 | Where-Object { $_.Contains('спільний конфіг клону') })
        $want = 'копія задачі: наряд змінив спільний конфіг клону — додано: remote.origin.partialclonefilter=blob:none, remote.origin.promisor=true, stend.novyj, stend.tajne; змінено: stend.zminnyj; прибрано: stend.staryj'
        Check "наряд змінив спільний конфіг: один рядок із ключами — $($l -join ' | ')" ($l.Count -eq 1 -and $l[0] -ceq $want)
        Check 'значення ключів, окрім promisor і partialclonefilter, у журнал не йдуть' ($l.Count -eq 1 -and -not $l[0].Contains('SEKRET'))
        Check 'нічого не повернуто назад: promisor лишився в клоні' ((& git -C $clone config --local --get remote.origin.promisor) -ceq 'true' -and $script:RepoDir -ceq $clone)
    }
    function Put([string]$Dir, [string]$Name, [string]$Text, [string]$Msg) {
        [IO.File]::WriteAllText((Join-Path $Dir $Name), $Text, $utf)
        & git -C $Dir add -A; & git -C $Dir commit -q -m $Msg
    }
    function Rev([string]$Dir, [string]$Ref) { (& git -C $Dir rev-parse $Ref).Trim() }
    function Get-FnText([string]$File, [string]$Name) {
        <# Справжня функція з джерела (AST) — для промптів обох смуг без запуску самих планувальників. #>
        $tokens = $null; $errors = $null
        $ast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $SourceDir $File), [ref]$tokens, [ref]$errors)
        $ast.Find({ param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq $Name }, $false).Extent.Text
    }

    Scenario 'старт нової спроби: від свіжого main, коли гілка злита чи відстала' {
        $origin = Join-Path $tmp 'o3.git'; $clone = Join-Path $tmp 'c3'
        & git init -q --bare $origin; & git init -q -b main $clone
        & git -C $clone config user.name 'стенд'; & git -C $clone config user.email 'stend@example.invalid'; & git -C $clone config core.autocrlf false
        & git -C $clone remote add origin $origin
        Put $clone 'a.txt' "1`n" 'початкова'
        & git -C $clone push -q origin main
        $script:RepoDir = $clone; $root = Join-Path $tmp 'w3'
        $base = Rev $clone 'HEAD'
        # Гілки попередніх спроб: злита в main; відстала без конфлікту; відстала з конфліктом; вже з main.
        foreach ($b in @('zlyta', 'vidstala', 'konflikt')) {
            & git -C $clone checkout -q -b "gemini/$b" $base
            Put $clone $(if ($b -eq 'konflikt') { 'a.txt' } else { "$b.txt" }) "гілка`n" "робота $b"
            & git -C $clone push -q origin "gemini/$b"
        }
        & git -C $clone checkout -q main
        & git -C $clone merge -q --no-ff -m 'злито zlyta' 'gemini/zlyta'
        Put $clone 'a.txt' "main`n" 'main правит a.txt'
        Put $clone 'g.txt' "g`n" 'свіжий main'
        & git -C $clone push -q origin main
        & git -C $clone checkout -q -b 'gemini/z-main' main
        Put $clone 'z.txt' "z`n" 'гілка вже з main'
        & git -C $clone push -q origin 'gemini/z-main'
        & git -C $clone checkout -q main
        & git -C $clone fetch -q origin '+refs/heads/*:refs/remotes/origin/*'
        $main = Rev $clone 'refs/remotes/origin/main'
        $tip = @{}; foreach ($b in @('zlyta', 'vidstala', 'konflikt', 'z-main')) { $tip[$b] = Rev $clone "refs/remotes/origin/gemini/$b" }

        $n = Get-AttemptStart '' $main
        Check 'гілки нема — від main' ($n.Mode -ceq 'NEW' -and $n.Start -ceq $main)
        $z = Get-AttemptStart $tip['zlyta'] $main
        Check 'гілка злита — від main, а не від її голови' ($z.Mode -ceq 'MERGED' -and $z.Start -ceq $main -and $z.Start -cne $tip['zlyta'])
        $c = Get-AttemptStart $tip['z-main'] $main
        Check 'гілка вже містить main — гілка як є, злиття не треба' ($c.Mode -ceq 'CURRENT' -and $c.Start -ceq $tip['z-main'])
        $v = Get-AttemptStart $tip['vidstala'] $main
        Check 'гілка не злита й відстала — від гілки, main буде влито' ($v.Mode -ceq 'BEHIND' -and $v.Start -ceq $tip['vidstala'])

        # Злита: нова спроба від main, пуш звичайний (без force) проходить, бо нова голова — нащадок старої.
        $repo = New-TaskCopy (Join-Path $root 'zlyta') $z.Start ''
        [void](Invoke-Git @('checkout', '-q', '-f', '--ignore-other-worktrees', '-B', 'gemini/zlyta', $z.Start))
        Put $repo 'nova.txt' "нова`n" 'нова спроба'
        & git -C $repo push -q --no-thin origin 'HEAD:refs/heads/gemini/zlyta'
        Check 'злита гілка: пуш нової спроби без force проходить, голова на origin — нова' ($LASTEXITCODE -eq 0 -and (Rev $origin 'refs/heads/gemini/zlyta') -ceq (Rev $repo 'HEAD') -and (Test-Path -LiteralPath (Join-Path $repo 'g.txt')))
        [void](Close-TaskCopy @('--branches', '--remotes'))

        # Відстала без конфлікту: гілка + злиття main до агента; роботу агента рахують від злиття.
        $repo = New-TaskCopy (Join-Path $root 'vidstala') $v.Start ''
        [void](Invoke-Git @('checkout', '-q', '-f', '--ignore-other-worktrees', '-B', 'gemini/vidstala', $v.Start))
        $h = Merge-MainIntoCopy $main 'gemini/vidstala'
        $parents = @((& git -C $repo log -1 --format=%P $h).Trim() -split ' ')
        Check 'відстала без конфлікту: копія — голова гілки з влитим main (злиття двома батьками)' ($h -and $h -cne $v.Start -and $parents.Count -eq 2 -and $parents -ccontains $v.Start -and $parents -ccontains $main -and (Test-Path -LiteralPath (Join-Path $repo 'g.txt')) -and (Test-Path -LiteralPath (Join-Path $repo 'vidstala.txt')))
        Check 'коміт злиття — з повідомленням обгортки, дерево чисте' ((& git -C $repo log -1 --format=%s $h) -cmatch '^Обгортка: влито origin/main у gemini/vidstala' -and (Invoke-Git @('status', '--porcelain')).Out.Trim() -eq '')
        Put $repo 'agent.txt' "агент`n" 'робота агента'
        Check 'роботу агента рахують від злиття (1 коміт), а не від старої голови' ((Invoke-Git @('rev-list', '--count', "$h..HEAD")).Out.Trim() -eq '1')
        & git -C $repo push -q --no-thin origin 'HEAD:refs/heads/gemini/vidstala'
        Check 'відстала гілка: пуш після злиття — без force, швидкий вперед' ($LASTEXITCODE -eq 0 -and (Rev $origin 'refs/heads/gemini/vidstala') -ceq (Rev $repo 'HEAD'))
        [void](Close-TaskCopy @('--branches', '--remotes'))

        # Відстала з конфліктом: копія — голова гілки без напівзлиття, агентові першим кроком «влий main».
        $k = Get-AttemptStart $tip['konflikt'] $main
        $repo = New-TaskCopy (Join-Path $root 'konflikt') $k.Start ''
        [void](Invoke-Git @('checkout', '-q', '-f', '--ignore-other-worktrees', '-B', 'gemini/konflikt', $k.Start))
        $h = Merge-MainIntoCopy $main 'gemini/konflikt'
        $mid = (& git -C $repo rev-parse -q --verify MERGE_HEAD 2>$null)
        Check 'конфлікт: злиття скасовано, копія — голова гілки, дерево чисте' ($k.Mode -ceq 'BEHIND' -and $h -ceq '' -and (Rev $repo 'HEAD') -ceq $tip['konflikt'] -and -not $mid -and (Invoke-Git @('status', '--porcelain')).Out.Trim() -eq '')
        $step = Get-MergeStepText 'gemini/konflikt'
        . ([scriptblock]::Create((Get-FnText 'gemini_run.ps1' 'Get-TaskRole'))); function Get-TaskSource { 'аудит/наряди/стенд.md' }
        $gem = & ([scriptblock]::Create((Get-FnText 'gemini_run.ps1' 'Get-Prompt') + "`nGet-Prompt @args")) ([pscustomobject]@{ Slug = 'konflikt'; Sha = 'a' * 40 }) 'НАРЯД' 'codex' '' $step
        $gemPlain = & ([scriptblock]::Create((Get-FnText 'gemini_run.ps1' 'Get-Prompt') + "`nGet-Prompt @args")) ([pscustomobject]@{ Slug = 'konflikt'; Sha = 'a' * 40 }) 'НАРЯД' 'codex' '' ''
        Check 'gemini: turn1 несе крок «влий origin/main, за змістом main» лише при конфлікті' ($step -cmatch 'origin/main' -and $step -cmatch 'за змістом' -and $gem.Contains($step) -and -not $gemPlain.Contains('Перший крок'))
        $cl = & ([scriptblock]::Create((Get-FnText 'claude_run.ps1' 'Get-Prompt') + "`nGet-Prompt @args")) ([pscustomobject]@{ Slug = 'konflikt'; Sha = 'a' * 40 }) 'НАРЯД' 'claude/konflikt' '' $main
        $clPlain = & ([scriptblock]::Create((Get-FnText 'claude_run.ps1' 'Get-Prompt') + "`nGet-Prompt @args")) ([pscustomobject]@{ Slug = 'konflikt'; Sha = 'a' * 40 }) 'НАРЯД' 'claude/konflikt' '' ''
        Check 'claude: відстала гілка — у промпті крок влити отриманий SHA main (не origin/main спільного клону); без цього — як було' ($cl.Contains((Get-MergeStepText 'claude/konflikt' $main)) -and $cl.Contains("git merge $main") -and -not $cl.Contains('origin/main') -and $cl.Contains('Продовжуй з гілки') -and -not $clPlain.Contains('Перший крок'))
        [void](Close-TaskCopy @('--branches', '--remotes'))
        Check 'обидві смуги обирають старт спільним Get-AttemptStart, без власної копії правила' ((Get-FnText 'gemini_run.ps1' 'Get-RunStart').Contains('Get-AttemptStart') -and (Get-FnText 'gemini_run.ps1' 'Invoke-Task').Contains('Get-RunStart') -and (Get-FnText 'claude_run.ps1' 'Invoke-Task').Contains('Get-AttemptStart') -and (Get-FnText 'gemini_run.ps1' 'Invoke-Task').Contains('Merge-MainIntoCopy'))
    }

    function New-DeniedCopy([string]$Dir) {
        <# Копія з вкладеною `.git`, вміст якої власнику заборонено читати, — як лишає її обірваний стенд кінця роботи
        (With-DeniedRead): tmp\end-test-x\access-copy\repo\.git. Повертає суму байтів файлів копії. #>
        $git = Join-Path $Dir 'tmp/end-test-x/access-copy/repo/.git'
        [void][IO.Directory]::CreateDirectory((Join-Path $git 'objects')); [void][IO.Directory]::CreateDirectory((Join-Path $Dir 'repo'))
        [IO.File]::WriteAllBytes((Join-Path $git 'objects/pack.bin'), (New-Object byte[] 1048576))
        [IO.File]::WriteAllText((Join-Path $git 'HEAD'), 'ref: refs/heads/x', $utf)
        [IO.File]::WriteAllText((Join-Path $Dir 'repo/a.txt'), 'абв', $utf)
        if ($env:OS -eq 'Windows_NT') {
            $acl = Get-Acl -LiteralPath $git
            $acl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule([Security.Principal.WindowsIdentity]::GetCurrent().User, 'ListDirectory,ReadData', 'ContainerInherit,ObjectInherit', 'None', 'Deny')))
            Set-Acl -LiteralPath $git -AclObject $acl
        } else { & chmod 000 -- $git }
        1048576L + 17 + $utf.GetByteCount('абв')
    }

    Scenario 'копія із забороною читання вкладеної .git: прибирається, а не лишається назавжди' {
        $root = Join-Path $tmp 'w4'
        # ДО: Remove-Item лишав таку копію щоразу (у журналі обгортки — «не прибрана … .git … is denied»).
        $before = Join-Path $root 'run-before'; [void](New-DeniedCopy $before)
        $msg = ''
        try { Remove-Item -LiteralPath $before -Recurse -Force -ErrorAction Stop } catch { $msg = $_.Exception.Message }
        # Піднятий токен (раннер CI) видаляє й таку копію сам: тоді ДО не відтворюється — це видно в назві, а не червоніє.
        $effective = (Test-Path -LiteralPath $before) -and $msg -match 'denied|Permission|доступ'
        if ($effective) { Check "ДО: Remove-Item не прибирає копію, лишається в журналі «не прибрана»: $msg" $true }
        else { "- ДО не відтворено: Remove-Item з цим токеном прибрав копію з забороною сам (піднятий токен)" }
        if (Test-Path -LiteralPath $before) { [void](Reset-TreeAcl $before); Remove-Item -LiteralPath $before -Recurse -Force }
        # ПІСЛЯ: Remove-TaskCopy скидає ACL і прибирає; журнал каже, скільки звільнено.
        $dir = Join-Path $root 'run-after'; $size = New-DeniedCopy $dir
        $script:Log.Clear()
        $kept = Remove-TaskCopy $dir @()
        Check "ПІСЛЯ: копію прибрано ($($dir)), не лишилась" ($kept -eq '' -and -not (Test-Path -LiteralPath $dir))
        $line = @($script:Log | Where-Object { $_ -like "копія задачі $dir *" })
        Check "журнал: звільнено $size байт, ACL скинуто, «не прибрана» нема" ($line.Count -eq 1 -and ($line[0] -ceq "копія задачі $dir прибрана: звільнено $size байт (ACL скинуто)" -or (-not $effective -and $line[0] -ceq "копія задачі $dir прибрана: звільнено $size байт")))
        # Те саме через накопичене: давня копія слота з забороною.
        $old = Join-Path $root 'run-old'; [void](New-DeniedCopy $old)
        Clear-TaskCopies $root { @() }
        Check 'накопичене: давня копія з забороною прибирається першим проходом' (-not (Test-Path -LiteralPath $old))
        if ($env:OS -eq 'Windows_NT') {
            # Зайнятий іншим процесом файл — тимчасовий стан: копія лишається до наступного прибирання.
            $busy = Join-Path $root 'run-busy'; [void][IO.Directory]::CreateDirectory("$busy/repo")
            $h = [IO.File]::Open((Join-Path $busy 'repo/open.bin'), 'Create', 'ReadWrite', 'None')
            try {
                $kept = Remove-TaskCopy $busy @()
                Check 'зайнятий файл: копія лишається до наступного прибирання, журнал каже «не прибрана»' ($kept -eq '' -and (Test-Path -LiteralPath $busy) -and @($script:Log | Where-Object { $_ -like "копія задачі $busy не прибрана*" }).Count -eq 1)
            } finally { $h.Dispose() }
            [void](Remove-TaskCopy $busy @())
            Check 'зайнятий файл звільнено: наступне прибирання знімає копію' (-not (Test-Path -LiteralPath $busy))
            # Лишок наряду, що вийшов за задачу процесів, а робоча тека його — у копії: тримає її, доки живий.
            $held = Join-Path $root 'run-held'; [void][IO.Directory]::CreateDirectory("$held/repo/sub")
            $psi = New-Object Diagnostics.ProcessStartInfo ((Get-Process -Id $PID).Path), '-NoProfile -Command Start-Sleep -Seconds 600'
            $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true; $psi.WorkingDirectory = "$held\repo\sub"
            $holder = [Diagnostics.Process]::Start($psi)
            try {
                Start-Sleep -Seconds 2
                $script:Log.Clear()
                $kept = Remove-TaskCopy $held @()
                $line = @($script:Log | Where-Object { $_ -like "копія задачі ${held}: процеси поза задачею*" })
                Check "робоча тека процесу $($holder.Id) у копії: його зупинено, копію прибрано — $($script:Log -join ' | ')" ($kept -eq '' -and -not (Test-Path -LiteralPath $held) -and $holder.HasExited -and $line.Count -eq 1 -and $line[0].EndsWith("зупинено: powershell $($holder.Id)"))
            } finally { if (-not $holder.HasExited) { $holder.Kill() } }
        }
    }

    Scenario 'агент у копії пише файли з CRLF — у коміті LF, як у репозиторії' {
        # Прогін 03d38720: агент на Windows переписав паспорти текстовим записом (`\n` → `\r\n`), клон ноутбука тримає
        # core.autocrlf=false — git add поклав CRLF у блоби: +5421/−5351 замість +70. Агент-підставка — окремий процес за
        # тим самим New-StartInfo, що й справжній рушій: пише файли з CRLF і сам кличе git add/commit (PowerShell і Git Bash).
        $origin = Join-Path $tmp 'o6.git'; $clone = Join-Path $tmp 'c6'
        & git init -q --bare $origin; & git init -q -b main $clone
        & git -C $clone config user.name 'стенд'; & git -C $clone config user.email 'stend@example.invalid'
        & git -C $clone config core.autocrlf false; & git -C $clone config core.safecrlf false
        & git -C $clone remote add origin $origin
        [IO.File]::WriteAllText("$clone/p.md", "a`nb`nc`n", $utf)
        [IO.File]::WriteAllText("$clone/q.md", "a`nb`nc`n", $utf)
        [IO.File]::WriteAllText("$clone/k.csv", "x;y`r`n1;2`r`n", $utf)
        [IO.File]::WriteAllBytes("$clone/b.dat", [byte[]](0, 1, 13, 10, 0, 2))
        & git -C $clone add -A; & git -C $clone commit -q -m 'початкова'; & git -C $clone push -q origin main
        & git -C $clone fetch -q origin
        $script:RepoDir = $clone
        $repo = New-TaskCopy (Join-Path (Join-Path $tmp 'w6') 'run-1') 'refs/remotes/origin/main' ''
        $ps = (Get-Process -Id $PID).Path
        $agent = Join-Path $tmp 'agent.ps1'
        [IO.File]::WriteAllText($agent, @'
param([string]$Repo)
$u = New-Object Text.UTF8Encoding($false)
[IO.File]::WriteAllText("$Repo/p.md", "a`r`nb`r`nc`r`nd`r`n", $u)
[IO.File]::WriteAllText("$Repo/k.csv", "x;y`r`n1;2`r`n3;4`r`n", $u)
[IO.File]::WriteAllText("$Repo/new.md", "n1`r`nn2`r`n", $u)
& git -C $Repo add -A
& git -C $Repo commit -q -m 'agent: PowerShell'
'@, $utf)
        $r = Invoke-Native $ps @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $agent, $repo) $repo
        $r1 = (Invoke-Git @('rev-parse', 'HEAD')).Out.Trim()
        $blob = { param($Rev, $Path) (Invoke-Git @('show', "${Rev}:$Path")).Out }
        Check "PowerShell-агент: p.md і new.md у коміті без CR (код $($r.Code))" ($r.Code -eq 0 -and -not (& $blob 'HEAD' 'p.md').Contains("`r") -and -not (& $blob 'HEAD' 'new.md').Contains("`r"))
        Check 'PowerShell-агент: дифф p.md — один доданий рядок, а не весь файл' ((Invoke-Git @('diff', '--numstat', 'HEAD~1', 'HEAD', '--', 'p.md')).Out.Trim() -match '^1\s+0\s+p\.md$')
        Check 'навмисний CRLF у репозиторії (k.csv) лишається CRLF' ((& $blob 'HEAD' 'k.csv').Contains("`r"))
        # Git Bash — оболонка, якою агент кличе git; шукаємо bash.exe вгору від git.exe (cmd\, bin\ чи mingw64\bin\ Git for Windows).
        $git = (Get-Command git).Source; $bash = $null
        for ($d = Split-Path -Parent $git; $d -and -not $bash; $d = Split-Path -Parent $d) {
            $bash = @('bin/bash.exe', 'usr/bin/bash.exe') | ForEach-Object { Join-Path $d $_ } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        }
        if ($bash) {
            $script = "printf 'a\r\nb\r\nc\r\nd\r\ne\r\n' > p.md; printf 'a\r\nb\r\nc\r\nd\r\n' > q.md; printf '\000\001\r\n\000\002' > b.dat; git add -A; git commit -q -m 'agent: Git Bash'"
            $r = Invoke-Native $bash @('-c', $script) $repo
            Check "Git Bash-агент: p.md і q.md у коміті без CR (код $($r.Code))" ($r.Code -eq 0 -and -not (& $blob 'HEAD' 'p.md').Contains("`r") -and -not (& $blob 'HEAD' 'q.md').Contains("`r"))
            Check 'Git Bash-агент: бінарний файл не чіпано (6 байтів)' ((Invoke-Git @('cat-file', '-s', 'HEAD:b.dat')).Out.Trim() -ceq '6')
        } else { "  Git Bash не знайдено — Git Bash-агента не перевірено" }
        $head = (Invoke-Git @('rev-parse', 'HEAD')).Out.Trim()
        [void](Close-TaskCopy @('--remotes', $head))
        Check 'середовище обгортки не забруднене налаштуванням git' (-not [Environment]::GetEnvironmentVariable('GIT_CONFIG_COUNT'))
        $keep = @{}; foreach ($k in 'GIT_CONFIG_COUNT', 'GIT_CONFIG_KEY_0', 'GIT_CONFIG_VALUE_0') { $keep[$k] = [Environment]::GetEnvironmentVariable($k) }
        try {
            $env:GIT_CONFIG_COUNT = '1'; $env:GIT_CONFIG_KEY_0 = 'a.b'; $env:GIT_CONFIG_VALUE_0 = 'c'
            $psi = New-StartInfo $git @('--version') ''
            Check 'чуже GIT_CONFIG_* середовища лишається, наше дописується після нього' ($psi.EnvironmentVariables['GIT_CONFIG_KEY_0'] -ceq 'a.b' -and $psi.EnvironmentVariables['GIT_CONFIG_COUNT'] -ceq '3' -and $psi.EnvironmentVariables['GIT_CONFIG_KEY_1'] -ceq 'core.autocrlf')
        } finally { foreach ($k in $keep.Keys) { [Environment]::SetEnvironmentVariable($k, $keep[$k]) } }
    }

    Scenario 'спільний конфіг клону не робить копію голою чи чужою' {
        # Агент у копії пише `git config` без `--worktree` — у спільний конфіг клону; worktreeConfig увімкнув sparse-checkout.
        $origin = Join-Path $tmp 'o5.git'; $clone = Join-Path $tmp 'c5'
        & git init -q --bare $origin; & git init -q -b main $clone
        & git -C $clone config user.name 'стенд'; & git -C $clone config user.email 'stend@example.invalid'
        & git -C $clone remote add origin $origin
        [IO.File]::WriteAllText("$clone/a.txt", '1', $utf)
        & git -C $clone add -A; & git -C $clone commit -q -m 'початкова'; & git -C $clone push -q origin main
        & git -C $clone fetch -q origin
        $script:RepoDir = $clone; $root = Join-Path $tmp 'w5'
        $first = New-TaskCopy (Join-Path $root 'run-1') 'refs/remotes/origin/main' ''
        & git -C $first config core.bare true
        [void](Close-TaskCopy @('--remotes'))
        $cfg = Join-Path $clone '.git/config'
        "  спільний конфіг клону: extensions.worktreeConfig=$(& git config --file $cfg --get extensions.worktreeConfig), core.bare=$(& git config --file $cfg --get core.bare)"
        $repo = New-TaskCopy (Join-Path $root 'run-2') 'refs/remotes/origin/main' ''
        Check 'core.bare=true у спільному конфігу: копія — робоче дерево, викладена й чиста' ((& git -C $repo rev-parse --is-inside-work-tree) -ceq 'true' -and (Test-Path -LiteralPath (Join-Path $repo 'a.txt')) -and (Invoke-Git @('status', '--porcelain')).Out.Trim() -eq '')
        [void](Close-TaskCopy @('--remotes'))
        & git config --file $cfg core.worktree $clone
        [IO.File]::WriteAllText("$clone/a.txt", 'клон', $utf)
        $repo = New-TaskCopy (Join-Path $root 'run-3') 'refs/remotes/origin/main' ''
        Check 'core.worktree клону у спільному конфігу: копія викладена у своїй теці, клон не скинуто' ((Test-Path -LiteralPath (Join-Path $repo 'a.txt')) -and [IO.File]::ReadAllText("$clone/a.txt") -ceq 'клон')
        [void](Close-TaskCopy @('--remotes'))
    }

    Scenario 'id службової теки копії не повторюється: prune посеред чужого remove не губить нову копію' {
        # Живий збій: remove копії A знімає `.git` першим, а свою службову теку `.git/worktrees/<id>` стирає наприкінці; prune
        # копії B у цей час її вже стер, а `add` B узяв те саме id (`repo`) — кінець remove A стирає службову теку B.
        $origin = Join-Path $tmp 'o7.git'; $clone = Join-Path $tmp 'c7'
        & git init -q --bare $origin; & git init -q -b main $clone
        & git -C $clone config user.name 'стенд'; & git -C $clone config user.email 'stend@example.invalid'
        & git -C $clone remote add origin $origin
        [IO.File]::WriteAllText("$clone/a.txt", '1', $utf)
        & git -C $clone add -A; & git -C $clone commit -q -m 'початкова'; & git -C $clone push -q origin main
        & git -C $clone fetch -q origin
        $script:RepoDir = $clone; $root = Join-Path $tmp 'w7'; $main = 'refs/remotes/origin/main'
        $head = (& git -C $clone rev-parse $main).Trim()
        $adminA = Join-Path $clone '.git/worktrees/repo'
        function Start-OldCopyRemove([string]$Name) {
            <# Копія A за старою схемою (id `repo`) і середина її remove: `.git` знято, службова теку ще є, prune її стирає. #>
            $a = Join-Path (Join-Path $root $Name) 'repo'
            & git -C $clone worktree add -q -f --no-checkout --detach $a $main
            Remove-Item -LiteralPath (Join-Path $a '.git') -Force
            & git -C $clone worktree prune
        }
        # ДО: нова копія за старою схемою бере вільне id `repo`, кінець remove A стирає її службову теку.
        Start-OldCopyRemove 'run-a0'
        $b0 = Join-Path (Join-Path $root 'run-b0') 'repo'
        & git -C $clone worktree add -q -f --no-checkout --detach $b0 $main
        $idOld = ([IO.File]::ReadAllText((Join-Path $b0 '.git')).Trim() -split '[\/]')[-1]
        Remove-Item -LiteralPath $adminA -Recurse -Force
        $r0 = Invoke-Git @('rev-parse', 'HEAD') -AllowFail -Dir $b0
        Check "ДО: копія B під id «$idOld» (як у A) втрачає службову теку, rev-parse — код $($r0.Code)" ($idOld -ceq 'repo' -and $r0.Code -ne 0)
        Remove-Item -LiteralPath (Split-Path -Parent $b0) -Recurse -Force; & git -C $clone worktree prune
        # ПІСЛЯ: New-TaskCopy дає копії id з імені її теки, кінець remove A її не зачіпає.
        Start-OldCopyRemove 'run-a1'
        $repoB = New-TaskCopy (Join-Path $root 'run-b1') $main ''
        Remove-Item -LiteralPath $adminA -Recurse -Force -ErrorAction SilentlyContinue
        $idNew = ([IO.File]::ReadAllText((Join-Path $repoB '.git')).Trim() -split '[\/]')[-1]
        $r1 = Invoke-Git @('rev-parse', 'HEAD') -AllowFail -Dir $repoB
        Check "ПІСЛЯ: копія B під id «$idNew», rev-parse HEAD працює (код $($r1.Code))" ($idNew -ceq 'repo-run-b1' -and $r1.Code -eq 0 -and $r1.Out.Trim() -ceq $head)
        Check 'копія B лежить у <тека задачі>\repo, чиста; проміжної теки під id нема' ((Split-Path -Leaf $repoB) -ceq 'repo' -and (Invoke-Git @('status', '--porcelain')).Out.Trim() -eq '' -and -not (Test-Path -LiteralPath (Join-Path (Join-Path $root 'run-b1') 'repo-run-b1')))
        [void](Invoke-CopyGit @('checkout', '-q', '-f', '--ignore-other-worktrees', '-B', 'gemini/stend', $main))
        $lines = @($script:Log | Where-Object { $_ -cmatch "^копія задачі $([regex]::Escape($repoB)): git (reset -q --hard|checkout -q -f .* -B gemini/stend .*) — [0-9]+\.[0-9] с$" })
        Check "журнал: тривалість reset і checkout -B копії в секундах ($($lines.Count) рядки)" ($lines.Count -eq 2)
        Check "reset і checkout копії — під межею $script:CopyGitHangMinutes хв (типова Invoke-Git — 10); checkout обгортки йде тим самим викликом" ($script:CopyGitHangMinutes -eq 30 -and (Get-FnText 'queue_lanes.ps1' 'Invoke-CopyGit').Contains('$script:CopyGitHangMinutes') -and (Get-FnText 'queue_lanes.ps1' 'New-TaskCopy').Contains('Invoke-CopyGit @(''reset''') -and (Get-FnText 'gemini_run.ps1' 'Invoke-Task').Contains('Invoke-CopyGit @(''checkout'''))
        [void](Close-TaskCopy @('--remotes'))
        Check 'після доставки службова тека копії знята' (-not (Test-Path -LiteralPath (Join-Path $clone '.git/worktrees/repo-run-b1')))
    }

    Scenario 'розбивка розміру: діти першого рівня й діти теки копій — тим самим обходом' {
        $p = Join-Path $tmp 'prof'
        foreach ($f in @(@('a/x.bin', 3000), @('b/x.bin', 500), @('runs/w/c1/x.bin', 7000), @('runs/w/c1/sub/y.bin', 100), @('runs/w/c2/x.bin', 200), @('root.bin', 10))) {
            $full = Join-Path $p $f[0]; [void][IO.Directory]::CreateDirectory((Split-Path -Parent $full))
            [IO.File]::WriteAllBytes($full, (New-Object byte[] $f[1]))
        }
        $r = Measure-DirBytes $p (Join-Path $p 'runs/w') -Breakdown
        Check "сума профілю $($r.Bytes) (10810), недоступних 0" ($r.Bytes -eq 10810 -and $r.Skipped -eq 0)
        Check "першого рівня за спаданням, усе з вагою (файли в корені — _файли_): $(ConvertTo-SizeList $r.Top)" ((ConvertTo-SizeList $r.Top) -ceq 'runs=7300;a=3000;b=500;_файли_=10')
        Check "копії за спаданням: $(ConvertTo-SizeList $r.Under)" ((ConvertTo-SizeList $r.Under) -ceq 'c1=7100;c2=200')
        Check 'без -Breakdown обхід не збирає розбивки (Bytes/Skipped, як було)' ((Measure-DirBytes $p).Bytes -eq 10810 -and @((Measure-DirBytes $p).Top).Count -eq 0)
        $back = @(ConvertFrom-SizeList (ConvertTo-SizeList @([pscustomobject]@{ Name = 'a|b`<c>'; Bytes = 5 }, [pscustomobject]@{ Name = 'Дані'; Bytes = 7 })))
        Check 'назви без службових знаків, кирилиця лишається; чужий рядок відкидається' ($back.Count -eq 2 -and $back[0].Name -ceq 'a_b__c_' -and $back[1].Name -ceq 'Дані' -and @(ConvertFrom-SizeList 'x|y=1;ok=2;bad=-1;z=').Count -eq 1)
    }

    Scenario 'частковий клон: теки-архіви міряно з наявних blob-об''єктів, без довантаження' {
        # Межу теки-архіву зменшено на час сценарію: архіви — по 4 КіБ, а не по 8 МіБ.
        $saved = $script:ArchiveDirBytes; $script:ArchiveDirBytes = 4KB
        try {
            $src = Join-Path $tmp 'pc-src'; $bare = Join-Path $tmp 'pc.git'; $pc = Join-Path $tmp 'pc'; $pc0 = Join-Path $tmp 'pc0'
            function PutBlob([string]$Rel, [byte]$Tag) {
                $b = New-Object byte[] ([int]$script:ArchiveDirBytes); $b[0] = $Tag
                $full = Join-Path $src $Rel; [void][IO.Directory]::CreateDirectory((Split-Path -Parent $full))
                [IO.File]::WriteAllBytes($full, $b)
            }
            function Missing([string]$Repo, [string]$Ref) { @(& git -C $Repo rev-list --objects --missing=print $Ref | Where-Object { $_.StartsWith('?') }) }
            & git init -q -b main $src
            & git -C $src config user.name 'стенд'; & git -C $src config user.email 'stend@example.invalid'; & git -C $src config core.autocrlf false
            [IO.File]::WriteAllText("$src/a.txt", '1', $utf)
            [void][IO.Directory]::CreateDirectory("$src/аудит/адаптери/код"); [IO.File]::WriteAllText("$src/аудит/адаптери/код/x.ps1", 'x', $utf)
            PutBlob 'аудит/проби/архів-1/дані.bin' 1; PutBlob 'аудит/проби/архів-2/дані.bin' 2
            & git -C $src add -A; & git -C $src commit -q -m 'архіви 1 і 2'
            & git init -q --bare -b main $bare; & git -C $bare config uploadpack.allowFilter true
            & git -C $src push -q $bare main
            $url = 'file:///' + ($bare -replace '\\', '/')
            & git clone -q --filter=blob:none $url $pc
            # Після клону main росте: архів-1 — новим файлом, архів-3 — новою текою; їхніх blob-об'єктів у клоні нема.
            PutBlob 'аудит/проби/архів-1/новий.bin' 3; PutBlob 'аудит/проби/архів-3/дані.bin' 4
            & git -C $src add -A; & git -C $src commit -q -m 'архів-1 росте, архів-3 новий'
            & git -C $src push -q $bare main
            & git -C $pc fetch -q origin
            $c2 = Rev $pc 'refs/remotes/origin/main'
            $script:RepoDir = $pc
            $m0 = @(Missing $pc $c2)
            $a = Get-ArchiveDirs $c2 ''
            $m1 = @(Missing $pc $c2)
            Check "ls-tree у частковому клоні не довантажує: відсутніх blob-об'єктів $($m0.Count) → $($m1.Count)" ($m0.Count -eq 2 -and $m1.Count -eq 2)
            Check "теки з наявними blob-об'єктами виключено: $(@($a.Dirs) -join ', ')" ((@($a.Dirs) -join '|') -ceq 'аудит/проби/архів-1|аудит/проби/архів-2')
            Check "причину неповноти сказано: $($a.Why)" ($a.Why.Contains('частковий клон') -and $a.Why.Contains('2 з 5'))
            $n0 = $script:Log.Count
            $repo = New-TaskCopy (Join-Path (Join-Path $tmp 'w-pc') 'run-1') $c2 ''
            $line = @($script:Log | Select-Object -Skip $n0 | Where-Object { $_.Contains('тек-архівів не викладено') })
            $m2 = @(Missing $pc $c2)
            Check "рядок журналу копії — з числом і причиною: $($line -join ' | ')" ($line.Count -eq 1 -and $line[0].Contains('— 2 (частковий клон: розмір невідомий для 2 з 5'))
            Check 'копія без виключених тек; тека з невідомим розміром і решта — на місці' (-not (Test-Path -LiteralPath (Join-Path $repo 'аудит/проби/архів-1')) -and -not (Test-Path -LiteralPath (Join-Path $repo 'аудит/проби/архів-2')) -and (Test-Path -LiteralPath (Join-Path $repo 'аудит/проби/архів-3/дані.bin')) -and (Test-Path -LiteralPath (Join-Path $repo 'a.txt')))
            Check "новий blob виключеної теки копія не довантажила (відсутніх $($m2.Count))" ($m2.Count -eq 1 -and $m2[0].Substring(1) -ceq (Rev $pc "${c2}:аудит/проби/архів-1/новий.bin"))
            [void](Close-TaskCopy @($c2))
            $f = Get-ArchiveDirs ('0' * 40) ''
            Check "ls-tree упав — код і stderr у причині: $($f.Why)" (@($f.Dirs).Count -eq 0 -and $f.Why.Contains('ls-tree') -and $f.Why.Contains('код 128') -and $f.Why.Contains('частковий клон'))
            & git clone -q --no-checkout --filter=blob:none $url $pc0
            $script:RepoDir = $pc0
            $e = Get-ArchiveDirs $c2 ''
            Check "клон без жодного blob-об'єкта: порожньо, з причиною й без довантаження: $($e.Why)" (@($e.Dirs).Count -eq 0 -and $e.Why.Contains('5 з 5') -and $e.Why.Contains('жодна тека') -and @(Missing $pc0 $c2).Count -eq 6)
        } finally { $script:ArchiveDirBytes = $saved }
    }
} catch { "✗ виняток стенда: $($_.Exception.Message) $($_.ScriptStackTrace)"; $bad++ }
finally {
    if ((Split-Path -Parent $tmp) -eq [IO.Path]::GetTempPath().TrimEnd('\','/') -and (Split-Path -Leaf $tmp) -cmatch '^kopiia-test-[0-9a-f]{32}$') {
        $w = Join-Path $tmp 'w/run-1/repo'
        if ($realRepo -and (Test-Path -LiteralPath $w)) { try { [void](Invoke-Native $GitExe @('-C', $realRepo, 'worktree', 'remove', '-f', '-f', $w) '' 2) } catch { $null = $_ } }
        Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
        if (Test-Path -LiteralPath $tmp) { [void](Reset-TreeAcl $tmp); Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue }
    }
}
exit [int]($bad -gt 0)
