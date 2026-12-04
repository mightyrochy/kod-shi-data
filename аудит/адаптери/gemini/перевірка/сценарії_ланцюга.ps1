#Requires -Version 5.1
param([string]$SourceDir = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$utf = New-Object Text.UTF8Encoding($false)
$tmpRoot = Join-Path ([IO.Path]::GetTempPath()) ('e0-chain-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($tmpRoot)
$failures = 0
function Check([string]$Name, [bool]$Ok) {
    <# Один результат стенда, без прихованих відмов. #>
    if ($Ok) { "✓ $Name" } else { "✗ $Name"; $script:failures++ }
}
try {
    $seed = Join-Path $tmpRoot 'seed'; $remote = Join-Path $tmpRoot 'origin.git'
    & git init -q --bare $remote; & git init -q -b main $seed
    & git -C $seed config user.name 'стенд'; & git -C $seed config user.email 'stend@example.invalid'
    & git -C $seed remote add origin $remote
    foreach ($dir in @('аудит/наряди','аудит/адаптери/gemini','джерела')) { [void][IO.Directory]::CreateDirectory((Join-Path $seed $dir)) }
    Copy-Item -LiteralPath (Join-Path $SourceDir 'ланцюг.json') -Destination "$seed/аудит/адаптери/gemini/ланцюг.json"
    [IO.File]::WriteAllText("$seed/аудит/наряди/автоживий.md", 'автоживий', $utf)
    [IO.File]::WriteAllText("$seed/джерела/a.py", '1', $utf)
    & git -C $seed add -A; & git -C $seed commit -q -m 'початкова'; & git -C $seed push -q origin main
    $bare = Join-Path $tmpRoot 'repo.git'; & git clone -q --bare $remote $bare
    . (Join-Path $SourceDir 'gemini_publish.ps1') -WorkDir "$tmpRoot/pub" -OutDir "$tmpRoot/gem-out" -OutboxDir "$tmpRoot/out" -UpdateRoot "$tmpRoot/update"
    [void][IO.Directory]::CreateDirectory("$OutDir/marker-state")
    Write-FileAtomic "$OutDir/marker-state/ready" '1'
    $GeminiRunsDir = "$tmpRoot/gemini-runs"
    foreach ($d in @($WorkDir, (Join-Path $WorkDir 'seen'), $OutboxDir)) { [void][IO.Directory]::CreateDirectory($d) }
    $script:Repo = $bare; $script:NoHooks = Join-Path $tmpRoot 'no-hooks'
    [void](Invoke-Git @('fetch','-q','origin','+refs/heads/main:refs/remotes/origin/main'))
    $first = Get-RefSha 'refs/remotes/origin/main'
    $script:OriginalGetPulls = (Get-Command Get-ChainPulls).ScriptBlock
    $script:OriginalChainApi = (Get-Command Invoke-ChainApi).ScriptBlock
    $script:NativeOriginal = (Get-Command Invoke-Native).ScriptBlock
    $script:Pulls = @()
    function Get-ChainPulls { $script:Pulls }
    function Invoke-ChainApi([string]$Path) {
        if ($Path -match '/files\?') { return [pscustomobject]@{filename='джерела/a.py'} }
        $sha = ($Path -split '/')[-1]
        [pscustomobject]@{sha=$sha;commit=@{committer=@{date=[datetimeoffset]::UtcNow.AddMinutes(-1).ToString('o')}}}
    }
    function Pull([int]$Number, [string]$Branch, [string]$Sha, [string]$Owner = 'mightyrochy', [string]$Repository = 'mightyrochy/kod-shi-data') {
        <# Дані API; довільного тексту в позначки не передаємо. #>
        [pscustomobject]@{ created_at=[datetimeoffset]::UtcNow.ToString('o'); number=$Number;title='Код'; user=@{login=$Owner}; head=@{ref=$Branch;sha=$Sha;repo=@{full_name=$Repository}}; base=@{ref='main';repo=@{full_name='mightyrochy/kod-shi-data'}} }
    }
    $script:Pulls = @((Pull 12 'claude/наряд' $first), (Pull 13 'codex/наряд' $first), (Pull 14 'gemini/наряд' $first), (Pull 15 'claude/чужий' $first 'чужий'), (Pull 16 'claude/форк' $first 'mightyrochy' 'чужий/форк'))
    Invoke-WrapperChain
    function Markers { @(& git -C $remote for-each-ref '--format=%(refname)' refs/heads/gemini-queue/) }
    # Слово власника 08.11 15:47: пачку й позначки перевірок ставить диспетчер; 28.11 перевірки PR окремою сесією до злиття нема.
    # Ланцюг лише доводить до кінця PR-чернетки рушіїв: за будь-яких відкритих PR він не ставить і не знімає позначок черги.
    Check 'ланцюг не ставить позначок черги: PR трьох рушіїв, чужого й форка' (@(Markers).Count -eq 0)
    Invoke-WrapperChain
    Check 'повтор після перезапуску теж не ставить' (@(Markers).Count -eq 0)
    function Merge([string]$Path, [string]$Text) {
        <# Злитий стан main і наступний справжній fetch публікатора. #>
        [IO.File]::WriteAllText((Join-Path $seed $Path), $Text, $utf)
        & git -C $seed add -A; & git -C $seed commit -q -m 'злиття'; & git -C $seed push -q origin main
        [void](Invoke-Git @('fetch','-q','origin','+refs/heads/main:refs/remotes/origin/main'))
        Get-RefSha 'refs/remotes/origin/main'
    }
    $newer = Merge 'джерела/a.py' '2'
    $built = Merge 'build.txt' $newer
    # Позначка диспетчера на живій голові лишається недоторканою: ланцюг її не знімає й не переносить.
    $dispatcherMark = "gemini-queue/автоживий-$newer/gpt-6.1-sol-high/1/p2-gpu"
    [void](Invoke-Git @('push','-q','origin',"${built}:refs/heads/$dispatcherMark"))
    $script:Pulls = @((Pull 12 'claude/наряд' $newer)); Invoke-WrapperChain
    Check 'позначку диспетчера ланцюг не чіпає, нових не ставить' (@(Markers).Count -eq 1 -and @(Markers)[0] -ceq "refs/heads/$dispatcherMark")
    $script:Pulls = @()
    # Збій не з кодом CHAIN_*: у рядку тип і рядок скрипту, без шляхів і тексту.
    Get-ChildItem -LiteralPath $OutboxDir -File | Remove-Item
    # Справжні Get-ChainPulls і Invoke-ChainApi: відповідь gh не є JSON, виняток виникає всередині wrapper_chain.ps1.
    function Get-ChainPulls { & $script:OriginalGetPulls }
    function Invoke-ChainApi([string]$Path) { & $script:OriginalChainApi $Path }
    function Resolve-Exe([string]$Name) { $Name }
    function Invoke-Native { [pscustomobject]@{Code=0;Out='не json /секрет/шлях';Err=''} }
    # Без запитів на чернетки прохід до GitHub не йде: збій дає лише прохід із чернеткою.
    Save-DraftRequest 'gemini/збій' $newer
    Invoke-WrapperChain
    Remove-Item -LiteralPath (Join-Path $WorkDir 'drafts') -Recurse -Force
    function Get-ChainPulls { $script:Pulls }
    function Invoke-ChainApi([string]$Path) {
        if ($Path -match '/files\?') { return [pscustomobject]@{filename='джерела/a.py'} }
        $sha = ($Path -split '/')[-1]
        [pscustomobject]@{sha=$sha;commit=@{committer=@{date=[datetimeoffset]::UtcNow.AddMinutes(-1).ToString('o')}}}
    }
    $lines = @(Get-ChildItem -LiteralPath $OutboxDir -File | ForEach-Object { [IO.File]::ReadAllText($_.FullName, $utf).Trim() })
    Check 'збій проходу: тип і рядок скрипту в рядку ЛАНЦЮГ' ($lines.Count -eq 1 -and $lines[0] -cmatch '^GEMINI ОБГОРТКА: ЛАНЦЮГ CHAIN_FAILED [A-Za-z0-9]+ wrapper_chain\.ps1:[0-9]+$')
    Check 'у рядку нема шляхів і тексту з даних' ($lines[0] -notmatch '[/\\]секрет')
    Check 'повний текст винятку — у журналі обгортки' ((Get-Content -Raw (Join-Path $WorkDir 'publish.log')) -match 'CHAIN_FAILED [A-Za-z.]+: ')
    # Справжня постановка PR-завдання та POST із підміною лише gh.
    $draftBranch = 'gemini/готовий'
    function Own-Branch([string]$Name, [string]$File) {
        <# Гілка з однією власною зміною поверх чинного main: голова, що має що показати у PR. #>
        & git -C $seed checkout -q -b "own-$File" main
        [IO.File]::WriteAllText((Join-Path $seed "$File.txt"), '1', $utf)
        & git -C $seed add -A; & git -C $seed commit -q -m "власна зміна $File"
        $sha = (& git -C $seed rev-parse HEAD).Trim()
        & git -C $seed push -q origin "${sha}:refs/heads/$Name"
        & git -C $seed checkout -q main
        [void](Invoke-Git @('fetch','-q','origin',$sha))
        $sha
    }
    $own = Own-Branch $draftBranch 'готовий'
    $script:DraftPosts = 0; $script:GhExe = 'fake-gh'
    function Resolve-Exe([string]$Name) { $Name }
    function Invoke-Native([string]$Exe, [string[]]$Arguments, [string]$WorkDirectory = '', [double]$TimeoutMinutes = 10, [string]$StdIn = $null) {
        if ($Exe -eq 'fake-gh') {
            $body = ConvertFrom-Json $StdIn
            if ($body.draft -ne $true -or $body.base -ne 'main' -or $body.head -cnotin @('gemini/готовий','gemini/другий')) { throw 'невірне тіло PR' }
            $script:DraftPosts++
            return [pscustomobject]@{Code=0;Out='{"number":101}';Err=''}
        }
        & $script:NativeOriginal $Exe $Arguments $WorkDirectory $TimeoutMinutes $StdIn
    }
    Save-DraftRequest $draftBranch $own
    Complete-EngineDrafts
    Complete-EngineDrafts
    Check 'DONE створює PR-чернетку сам, повтор POST відсутній' ($script:DraftPosts -eq 1 -and @(Get-ChildItem "$WorkDir/drafts/*.json").Count -eq 0)
    # Наряд ланцюг-порожній-pr: сесія лише злила main у гілку (10.11, #3478) — власних змін нема, PR-чернетка порожня.
    $emptyBranch = 'gemini/порожній'
    & git -C $seed checkout -q -b g-порожній $first
    & git -C $seed merge -q --no-ff -m 'злив main' main
    $emptyHead = (& git -C $seed rev-parse HEAD).Trim()
    & git -C $seed push -q origin "${emptyHead}:refs/heads/$emptyBranch"
    & git -C $seed checkout -q main
    [void](Invoke-Git @('fetch','-q','origin',$emptyHead))
    Get-ChildItem -LiteralPath $OutboxDir -File | Remove-Item
    Save-DraftRequest $emptyBranch $emptyHead
    Complete-EngineDrafts
    Complete-EngineDrafts
    Check 'гілка без власних змін (лише злито main): PR-чернетку не відкрито, завдання знято' ($script:DraftPosts -eq 1 -and @(Get-ChildItem "$WorkDir/drafts/*.json" -ErrorAction SilentlyContinue).Count -eq 0)
    $emptyLines = @(Get-ChildItem -LiteralPath $OutboxDir -File | ForEach-Object { [IO.File]::ReadAllText($_.FullName, $utf).Trim() })
    Check 'замість PR — рядок ЗАБЛОКОВАНО <гілка> EMPTY, раз, за шаблоном публікатора' ($emptyLines.Count -eq 1 -and $emptyLines[0] -ceq "GEMINI ОБГОРТКА: ЗАБЛОКОВАНО $emptyBranch EMPTY" -and (Test-OutboxLine $emptyLines[0]) -ceq '')
    # Збій однієї гілки не зупиняє решти: хибне завдання (назва гілки не за форматом) іде першим за іменем.
    $second = Own-Branch 'gemini/другий' 'другий'
    Save-DraftRequest 'gemini/другий' $second
    [IO.File]::WriteAllText("$WorkDir/drafts/00-збій.json", '{"branch":"gemini/..хибна","head":"не-sha"}', $utf)
    Complete-EngineDrafts
    Check 'хибне завдання не зупиняє наступного: друга чернетка відкрита, хибне лишилось на повтор' ($script:DraftPosts -eq 2 -and @(Get-ChildItem "$WorkDir/drafts/*.json").Count -eq 1 -and (Test-Path "$WorkDir/drafts/00-збій.json"))
    Remove-Item -LiteralPath "$WorkDir/drafts/00-збій.json"
    $reportBranch = 'gemini/перевірка-3110-2'
    [void](Invoke-Git @('push','-q','origin',"${newer}:refs/heads/$reportBranch"))
    Save-DraftRequest $reportBranch $newer
    Complete-EngineDrafts
    Check 'звіт перевірки без рядків дошки лишається гілкою без PR-чернетки' ($script:DraftPosts -eq 2 -and @(Get-ChildItem "$WorkDir/drafts/*.json" -ErrorAction SilentlyContinue).Count -eq 0)
    Check 'звіти перевірки кирилицею, латинкою й новою формою виключені' ((Test-ReviewBranch 'claude/avtoperevirka-3110') -and (Test-ReviewBranch 'codex/perevirka-3110-1') -and (Test-ReviewBranch 'claude/перевірка-3110-1') -and -not (Test-ReviewBranch 'claude/наряд'))
    # Сторінки API розгортаються без втрати після першої сотні.
    $script:ApiPages = 0
    function Invoke-ChainApi([string]$Path) { $script:ApiPages++; if ($script:ApiPages -eq 1) { 1..100 } else { 101 } }
    Check 'відкриті PR читаються з усіх сторінок API' (@(& $script:OriginalGetPulls).Count -eq 101 -and $script:ApiPages -eq 2)
    # Шаблон автонаряду: повний SHA, ніякого вільного тексту з API; інший slug лишається звичайним нарядом.
    . (Join-Path $SourceDir 'queue_lanes.ps1')
    function Get-AutoLivePlan { '{}' }
    Check 'планувальники беруть шаблон автоживого, а довільний slug — звичайний наряд' ((Get-AutoTaskPath "автоживий-$newer") -ceq 'аудит/наряди/автоживий.md' -and (Get-AutoTaskPath "наряд-$newer") -cne 'аудит/наряди/автоживий.md' -and (Add-AutoTaskContext "автоживий-$newer" 'текст' $built) -match $newer)
    $emptyText = "наряд`nПЛАН ЖИВОГО — ДАНІ (JSON):`n" + '{"since_sha":"","scenes":{}}' + "`n"
    $fullText = "наряд`nПЛАН ЖИВОГО — ДАНІ (JSON):`n" + '{"since_sha":"","scenes":{"ж1_сцена":[{"pr":1,"question":"q"}]}}' + "`n"
    Check 'автоживий на порожньому плані: ні прогону, ні PR' (Test-AutoPlanEmpty "автоживий-$newer" $emptyText)
    Check 'автоживий із рядками ЖИВИЙ ПІСЛЯ іде на прогін' (-not (Test-AutoPlanEmpty "автоживий-$newer" $fullText))
    $script:DryRun = $true; $script:Pulls = @((Pull 99 'claude/наряд' $newer)); Invoke-WrapperChain
    Check 'DryRun нічого не ставить' (@(Markers).Count -eq 1)
} catch { "✗ виняток стенда: $($_.Exception.Message) $($_.ScriptStackTrace)"; $failures++ }
finally {
    if ((Split-Path -Parent $tmpRoot) -eq [IO.Path]::GetTempPath().TrimEnd('\','/') -and (Split-Path -Leaf $tmpRoot) -cmatch '^e0-chain-[0-9a-f]{32}$') { Remove-Item -LiteralPath $tmpRoot -Recurse -Force }
}
if ($failures) { exit 1 }
