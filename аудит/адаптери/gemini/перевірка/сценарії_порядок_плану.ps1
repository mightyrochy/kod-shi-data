#Requires -Version 5.1
<# Стенд наряду «Обгортка-автоживий-обрив-не-губить» (18.11): справжній `Get-AutoLivePlan` обгортки на п'яти злитих PR
і мережа GitHub (`Get-AutoPublicItems`) — підміною. Мірила: сцена найновішого PR — перша (ДО — порядок злиття від
найдавнішого); хмарна тека `Тестовий-прогін-хмара-*` у дереві збірки лічить пару прогнаною (ДО — план повторював сцену);
умова `s1` дає план лише з першої сцени, а наступна спроба того самого наряду без `s1` — решту без першої (ДО — усі сцени
одразу, а `ПЕРЕВІРЕНО ЗБІРКУ` плану з однієї сцени закривала збірку для решти). #>
param([Parameter(Mandatory = $true)][string]$SourceDir)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
$utf = New-Object Text.UTF8Encoding($false)
$tmp = Join-Path ([IO.Path]::GetTempPath()) ('poriadok-planu-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($tmp)
$bad = 0
function Check([string]$Name, [bool]$Ok) {
    <# Кожен провал мірила лишається червоним і впливає на код завершення. #>
    if ($Ok) { "✓ $Name" } else { "✗ $Name"; $script:bad++ }
}
function Write-Log([string]$Text) {
    <# queue_lanes.ps1 вимагає від хазяїна функцію журналу. #>
    Write-Host "  журнал обгортки: $Text"
}
function Scenario([string]$Name, [scriptblock]$Body) {
    try { & $Body } catch { Check "$Name — $($_.Exception.Message) $($_.ScriptStackTrace)" $false }
}
try {
    . (Join-Path $SourceDir 'gemini_publish.ps1') -WorkDir "$tmp/pub" -OutDir "$tmp/gem-out" -OutboxDir "$tmp/out"
    $GeminiRunsDir = "$tmp/gemini-runs"
    foreach ($dir in @($WorkDir, "$WorkDir/state", "$WorkDir/seen", $OutboxDir)) { [void][IO.Directory]::CreateDirectory($dir) }
    $LaneDir = Join-Path $tmp 'lanes'; [void][IO.Directory]::CreateDirectory($LaneDir)
    . (Join-Path $SourceDir 'queue_lanes.ps1')
    $repo = Join-Path $tmp 'repo'
    & git init -q -b main $repo
    & git -C $repo config user.name 'Стенд'; & git -C $repo config user.email 'stand@local'; & git -C $repo config core.autocrlf false
    $script:RepoDir = $repo; $script:Repo = $repo; $script:NoHooks = Join-Path $tmp 'no-hooks'
    [void][IO.Directory]::CreateDirectory("$repo/аудит/проби")
    [IO.File]::WriteAllText("$repo/аудит/проби/живі_сцени.txt", [IO.File]::ReadAllText((Join-Path $SourceDir '../../проби/живі_сцени.txt'), $utf), $utf)
    function Repo-Commit([string]$Date, [string]$Name) {
        $author = $env:GIT_AUTHOR_DATE; $committer = $env:GIT_COMMITTER_DATE
        try {
            $env:GIT_AUTHOR_DATE = $Date; $env:GIT_COMMITTER_DATE = $Date
            & git -C $repo add -A
            & git -C $repo commit -q --allow-empty -m $Name
            if ($LASTEXITCODE) { throw 'Не створено коміт' }
            (& git -C $repo rev-parse HEAD).Trim()
        } finally { $env:GIT_AUTHOR_DATE = $author; $env:GIT_COMMITTER_DATE = $committer }
    }
    $null = Repo-Commit '2026-11-01T00:00:00Z' 'Реєстр'
    # П'ять злитих PR на чотири сцени; PR 105 — найновіший, другим питанням до сцени PR 102.
    $ids = @('ж1_робота', 'ж2_побачення_вечір', 'ж2_похорон', 'ж3_свято_др')
    $scenesOf = @{101 = $ids[0]; 102 = $ids[1]; 103 = $ids[2]; 104 = $ids[3]; 105 = $ids[1]}
    $merges = @{}
    $script:Merged = @()
    foreach ($n in 101..105) {
        $date = '2026-11-01T0' + ($n - 100) + ':00:00Z'
        $merges[$n] = Repo-Commit $date "Злиття $n"
        $script:Merged += [pscustomobject]@{number = $n; user = @{login = 'mightyrochy'}; head = @{ref = "claude/код-$n"; repo = @{full_name = 'mightyrochy/kod-shi-data'}}
            base = @{ref = 'main'; repo = @{full_name = 'mightyrochy/kod-shi-data'}}; merge_commit_sha = $merges[$n]; merged_at = $date; created_at = $date; updated_at = $date
            body = "ЖИВИЙ ПІСЛЯ: $($scenesOf[$n]) — питання $n"}
    }
    $build = $merges[105]
    $script:PlanPulls = @($script:Merged)
    function Get-AutoPublicItems { $script:PlanPulls }
    function Plan-Scenes([string]$Main) { @((ConvertFrom-Json (Get-AutoLivePlan $Main)).scenes.PSObject.Properties | ForEach-Object { $_.Name }) }
    $plan1 = Get-AutoLivePlan $build
    $order1 = @(Plan-Scenes $build)
    $M = $order1.Count

    Scenario '1 порядок' {
        Check '1 план: чотири сцени на п''ять питань' ($M -eq 4 -and @((ConvertFrom-Json $plan1).scenes.($ids[1])).Count -eq 2)
        "ДАНІ порядок: $($order1 -join ', ') (за злиттям — $($ids -join ', '))"
        Check '1 сцена найновішого PR (105) — перша, далі від новішого злиття до давнішого' (($order1 -join ',') -ceq (@($ids[1], $ids[3], $ids[2], $ids[0]) -join ','))
    }
    Scenario '2 хмарна тека' {
        $cloudDir = "$repo/аудит/проби/Тестовий-прогін-хмара-стенд"
        $record = "$cloudDir/$($ids[0])"
        foreach ($sub in @('знімки', 'VIDPOVIDI/обмін')) { [void][IO.Directory]::CreateDirectory("$record/$sub") }
        [IO.File]::WriteAllText("$cloudDir/ПЛАН.json", (ConvertTo-Json -Compress -Depth 5 @{build = $build; scenes = @{$ids[0] = @(@{pr = 101; question = 'питання 101'})}}), $utf)
        [IO.File]::WriteAllText("$cloudDir/done.txt", ('{"сцена": "' + $ids[0] + '", "rc": 0, "секунд": 300}' + "`n"), $utf)
        [IO.File]::WriteAllText("$record/результат.json", ('{"rc": 0, "sha": "' + $build + '"}'), $utf)
        foreach ($file in @('повтор.json', 'лог.txt', 'знімки/доказ.json', 'VIDPOVIDI/обмін/1.json')) { [IO.File]::WriteAllText("$record/$file", '{}', $utf) }
        $withCloud = Repo-Commit '2026-11-02T00:00:00Z' 'Хмарний прогін'
        $without = (Get-AutoRanPairs @() ([datetimeoffset]::MinValue)).Count
        $pairs = Get-AutoRanPairs @() ([datetimeoffset]::MinValue) $withCloud
        Check '2 без дерева збірки хмарних пар нема (ДО)' ($without -eq 0)
        Check '2 пара хмарного прогону — прогнана' ($pairs.ContainsKey("101|$($ids[0])") -and $pairs.Count -eq 1)
        $cloudPlan = @(Plan-Scenes $withCloud)
        "ДАНІ хмара: сцен у плані збірки з хмарною текою — $($cloudPlan.Count) (без неї — $M)"
        Check '2 план не повторює сцену, яку прогнала хмара' ($cloudPlan.Count -eq $M - 1 -and $ids[0] -cnotin $cloudPlan)
    }
    Scenario '3 перша сцена окремо' {
        # `аудит/ПЕРЕВІРКА.md`, розділ 3: першу сцену плану — окремою позначкою (`s1`), решту — наступною спробою того
        # самого наряду без `s1`, без повтору першої. ДО: умови `s1` не було, план ішов усіма сценами одразу.
        $slug = 'автоживий-' + $build
        $marker = { param($Cond) ConvertTo-Marker ("refs/remotes/origin/gemini-queue/$slug/cc-claude-sonnet-5-5-medium/1/$Cond`t$build`t1") }
        Check '3 позначка gpu-p1-s1 — за форматом, gpu-s2 і s1-s1 — ні' ((& $marker 'gpu-p1-s1').Valid -and (& $marker 'gpu-p1-s1').Gpu -and
            -not (& $marker 'gpu-s2').Valid -and -not (& $marker 's1-s1').Valid)
        $json = { param($Text) ConvertFrom-Json ([regex]::Match($Text, '(?m)^ПЛАН ЖИВОГО — ДАНІ \(JSON\):\r?\n(\{.*\})\r?$').Groups[1].Value) }
        $whole = & $json (Add-AutoTaskContext $slug 'наряд' $build 'gpu-p1')
        $firstText = [regex]::Match((Add-AutoTaskContext $slug 'наряд' $build 'gpu-p1-s1'), '(?m)^ПЛАН ЖИВОГО — ДАНІ \(JSON\):\r?\n(\{.*\})\r?$').Groups[1].Value
        $first = ConvertFrom-Json $firstText
        $restIds = @($first.rest.PSObject.Properties.Name)
        "ДАНІ s1: сцен $(@($first.scenes.PSObject.Properties).Count), решта $($restIds -join ', ') (без s1 — сцен $(@($whole.scenes.PSObject.Properties).Count))"
        Check '3 без s1 — усі сцени, решти нема (ДО)' (@($whole.scenes.PSObject.Properties).Count -eq $M -and @($whole.rest.PSObject.Properties).Count -eq 0)
        Check '3 s1 — лише перша сцена плану з усіма її питаннями, решта — у rest' ((@($first.scenes.PSObject.Properties.Name) -join ',') -ceq $order1[0] -and
            @($first.scenes.($order1[0])).Count -eq 2 -and ($restIds -join ',') -ceq (@($order1 | Select-Object -Skip 1) -join ','))
        # Звіт першої сцени: ПЛАН.json з rest, завершений запис першої, рядок ПЕРЕВІРЕНО ЗБІРКУ (його агент міг поставити).
        $dir = "$repo/аудит/проби/$slug"
        $record = "$dir/$($order1[0])"
        foreach ($sub in @('знімки', 'VIDPOVIDI/обмін')) { [void][IO.Directory]::CreateDirectory("$record/$sub") }
        [IO.File]::WriteAllText("$dir/done.txt", ('{"сцена": "' + $order1[0] + '", "rc": 0, "секунд": 400}' + "`n"), $utf)
        [IO.File]::WriteAllText("$record/результат.json", ('{"rc": 0, "sha": "' + $build + '"}'), $utf)
        foreach ($file in @('повтор.json', 'лог.txt', 'знімки/доказ.json', 'VIDPOVIDI/обмін/1.json')) { [IO.File]::WriteAllText("$record/$file", '{}', $utf) }
        $report = { param($Number, $Head) [pscustomobject]@{number = $Number; user = @{login = 'mightyrochy'}; head = @{ref = "claude/$slug"; sha = $Head; repo = @{full_name = 'mightyrochy/kod-shi-data'}}
            base = @{ref = 'main'; repo = @{full_name = 'mightyrochy/kod-shi-data'}}; merged_at = $null; created_at = '2026-11-01T07:00:00Z'; updated_at = '2026-11-01T07:00:00Z'
            body = "Звіт`nПЕРЕВІРЕНО ЗБІРКУ: $build"} }
        $planNoRest = $first | Select-Object * -ExcludeProperty rest
        [IO.File]::WriteAllText("$dir/ПЛАН.json", (ConvertTo-Json -InputObject $planNoRest -Depth 8 -Compress), $utf)
        $headNoRest = Repo-Commit '2026-11-01T07:00:00Z' 'Звіт першої сцени без rest'
        [IO.File]::WriteAllText("$dir/ПЛАН.json", $firstText, $utf)
        $headFirst = Repo-Commit '2026-11-01T07:00:00Z' 'Звіт першої сцени'
        $script:PlanPulls = @($script:Merged) + @(& $report 200 $headNoRest)
        $lost = @((ConvertFrom-Json (Get-AutoLivePlan $build $slug)).scenes.PSObject.Properties).Count
        $script:PlanPulls = @($script:Merged) + @(& $report 200 $headFirst)
        $restPlanText = Get-AutoLivePlan $build $slug
        $restPlan = ConvertFrom-Json $restPlanText
        $script:PlanPulls = @($script:Merged)
        "ДАНІ решта: сцен $(@($restPlan.scenes.PSObject.Properties.Name) -join ', '); done $(@($restPlan.done.PSObject.Properties.Name) -join ', '); межа «$($restPlan.since_sha)»; план без rest з тією ж межею — сцен $lost"
        Check '3 межа плану без rest губить решту (ДО: ПЕРЕВІРЕНО ЗБІРКУ першої сцени закривала збірку)' ($lost -eq 0)
        Check '3 межею неповний план не стає' (-not [string]$restPlan.since_sha)
        Check '3 наступна спроба без s1 — решта сцен, без першої' ((@($restPlan.scenes.PSObject.Properties.Name) -join ',') -ceq ($restIds -join ',') -and $order1[0] -cnotin @($restPlan.scenes.PSObject.Properties.Name))
        Check '3 перша сцена — у done (записала спроба цього наряду), не в held' ((@($restPlan.done.PSObject.Properties.Name) -join ',') -ceq $order1[0] -and
            @($restPlan.done.($order1[0])).Count -eq 2 -and -not @($restPlan.held.PSObject.Properties).Count)
        # Спроба решти переписує ПЛАН.json своїм планом: запис першої лишається прогнаним через `done`.
        [IO.File]::WriteAllText("$dir/ПЛАН.json", $restPlanText, $utf)
        $headRest = Repo-Commit '2026-11-01T08:00:00Z' 'Звіт решти (без записів решти)'
        $pairs = Get-AutoRanPairs @(& $report 200 $headRest) ([datetimeoffset]::MinValue)
        Check '3 після ПЛАН.json решти пари першої сцени — прогнані, решти без записів — ні' ($pairs.ContainsKey("102|$($order1[0])") -and $pairs.ContainsKey("105|$($order1[0])") -and $pairs.Count -eq 2)
    }
} finally {
    if ((Split-Path -Parent $tmp) -eq [IO.Path]::GetTempPath().TrimEnd('\', '/') -and (Split-Path -Leaf $tmp) -cmatch '^poriadok-planu-[0-9a-f]{32}$') { Remove-Item -LiteralPath $tmp -Recurse -Force }
}
if ($bad) { exit 1 }
