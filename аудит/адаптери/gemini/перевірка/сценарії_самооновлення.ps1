#Requires -Version 5.1
param([string]$SourceDir = (Split-Path -Parent $PSScriptRoot), [string]$GeminiUser = 'gemini')
$ErrorActionPreference = 'Stop'
$utf = New-Object Text.UTF8Encoding($false)
$tmpRoot = Join-Path ([IO.Path]::GetTempPath()) ('e0-update-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($tmpRoot)
$failures = 0
function Check([string]$Name, [bool]$Ok) {
    <# Один результат стенда; будь-який провал робить весь запуск червоним. #>
    if ($Ok) { "✓ $Name" } else { "✗ $Name"; $script:failures++ }
}
try {
    $seed = Join-Path $tmpRoot 'seed'; $root = Join-Path $tmpRoot 'protected'
    [void][IO.Directory]::CreateDirectory($root)
    & git init -q -b main $seed
    & git -C $seed config core.autocrlf false
    & git -C $seed config user.name 'стенд'; & git -C $seed config user.email 'stend@example.invalid'
    $prefix = 'аудит/адаптери/gemini'; $src = Join-Path $seed $prefix
    [void][IO.Directory]::CreateDirectory((Join-Path $src 'm9v'))
    Copy-Item -Path (Join-Path $SourceDir '*.ps1') -Destination $src
    function Manifest {
        <# Відбитки точних кандидатів зберігаються в main разом із ними. #>
        $lines = @('@{')
        foreach ($f in @(Get-ChildItem -LiteralPath $src -Filter '*.ps1' -File)) { $lines += "'$($f.Name)' = '$((Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash)'" }
        $lines += '}'; [IO.File]::WriteAllText((Join-Path $src 'm9v/хеші.psd1'), ($lines -join "`n"), $utf)
    }
    function Commit([string]$Message) {
        <# Створює наступний стан локального main і освіжає лише його ref у клона власника. #>
        & git -C $seed add -A; & git -C $seed commit -q -m $Message
        $sha = (& git -C $seed rev-parse HEAD).Trim()
        [void](Invoke-Git @('fetch','-q','origin','+refs/heads/main:refs/remotes/origin/main'))
        $sha
    }
    Manifest
    & git -C $seed add -A; & git -C $seed commit -q -m 'початкова'
    $bare = Join-Path $tmpRoot 'repo.git'
    & git clone -q --bare $seed $bare
    . (Join-Path $SourceDir 'gemini_publish.ps1') -WorkDir "$tmpRoot/pub" -OutboxDir "$tmpRoot/out" -UpdateRoot $root -GeminiUser $GeminiUser
    foreach ($dir in @($WorkDir, "$WorkDir/seen", $OutboxDir)) { [void][IO.Directory]::CreateDirectory($dir) }
    $script:RealRootCheck = (Get-Command Test-UpdateRoot).ScriptBlock
    $script:Repo = $bare; $script:NoHooks = Join-Path $tmpRoot 'no-hooks'
    # Лише ОС/ACL підмінено; git archive, хеші, процес PowerShell, атомарний pointer — справжні.
    function Test-OwnerUser { $true }
    function Test-UpdateRoot([string]$Root) { $true }
    [void](Invoke-Git @('fetch','-q','origin','+refs/heads/main:refs/remotes/origin/main'))
    $first = Get-RefSha 'refs/remotes/origin/main'
    [void](Invoke-WrapperUpdate $root)
    Get-Content "$WorkDir/publish.log" -Encoding UTF8
    $pointer = Join-Path $root 'active.txt'
    Check 'перша перевірена версія взята з origin/main' ((Test-Path $pointer) -and [IO.File]::ReadAllText($pointer) -ceq $first)
    Check 'рядок містить SHA і секунди від коміту main' (@(Get-ChildItem "$OutboxDir/*.txt" | Where-Object { (Get-Content $_.FullName -Raw -Encoding UTF8) -match "ОНОВЛЕНО $first СЕКУНД [0-9]+" }).Count -eq 1)
    [void](Invoke-WrapperUpdate $root)
    Check 'повтор не створює нової версії' (@(Get-ChildItem "$root/versions" -Directory).Count -eq 1)
    $queue = 'refs/remotes/origin/gemini-queue/ворожа/gpt-6.1-sol-high/1'
    [void](Invoke-Git @('update-ref',$queue,$first))
    [IO.File]::AppendAllText((Join-Path $src 'gemini_watch.ps1'), "`n# нова версія`n", $utf)
    Manifest; $second = Commit 'нова версія'
    [void](Invoke-WrapperUpdate $root)
    Get-Content "$WorkDir/publish.log" -Encoding UTF8
    Check 'злиту версію увімкнено без дії власника' ([IO.File]::ReadAllText($pointer) -ceq $second)
    Check 'стару версію збережено для живих процесів' (Test-Path "$root/versions/$first/gemini_run.ps1")
    # Прохід публікатора (Main): нова версія встановлена — старий код далі не працює, прохід повертає 0 і закінчується
    # до ланцюга, а наступний прохід (версія вже стоїть) іде звичайно, з ланцюгом.
    $rootMain = Join-Path $tmpRoot 'protected-main'; [void][IO.Directory]::CreateDirectory($rootMain)
    [IO.File]::WriteAllText((Join-Path $rootMain 'selfupdate.ready'), '1', $utf)
    [IO.File]::AppendAllText((Join-Path $src 'gemini_watch.ps1'), "`n# версія проходу`n", $utf)
    Manifest; $third = Commit 'версія для проходу'
    $keep = @{ Repo = $script:Repo; NoHooks = $script:NoHooks }
    $script:Calls = @()
    foreach ($fn in @('Update-SleepEvents','Invoke-WrapperChain','Reset-ReturnedRefusals','Confirm-PendingMarkers','Remove-FinishedMarkers','Add-PoolsLine','Receive-HealthAlerts','Receive-Outbox','Merge-BlockedLines','Write-DeliveryStatus')) {
        Set-Item -Path "Function:$fn" -Value ([scriptblock]::Create("`$script:Calls += '$fn'"))
    }
    $RepoUrl = $seed; $UpdateRoot = $rootMain
    $rc = @(Main)[-1]
    Check 'прохід, що поставив нову версію, повертає 0' ($rc -eq 0)
    Check 'нову версію встановлено з origin/main' ((Test-Path "$rootMain/active.txt") -and [IO.File]::ReadAllText("$rootMain/active.txt") -ceq $third)
    Check 'після встановлення ні ланцюг, ні решта проходу не викликані' ($script:Calls.Count -eq 0)
    Check 'прохід записав, що наступний піде з нової версії' ((Get-Content "$WorkDir/publish.log" -Raw -Encoding UTF8) -match "прохід закінчено: нова версія $third")
    Check 'рядок ОНОВЛЕНО лежить у вихідних для наступного проходу' (@(Get-ChildItem "$OutboxDir/*.txt" | Where-Object { (Get-Content $_.FullName -Raw -Encoding UTF8) -match "ОНОВЛЕНО $third СЕКУНД" }).Count -eq 1)
    $rc = @(Main)[-1]
    Check 'наступний прохід (версія вже стоїть) іде звичайно, з ланцюгом, і повертає 0' ($rc -eq 0 -and $script:Calls[0] -ceq 'Update-SleepEvents' -and 'Invoke-WrapperChain' -in $script:Calls -and 'Receive-Outbox' -in $script:Calls)
    $script:Repo = $keep.Repo; $script:NoHooks = $keep.NoHooks
    $UpdateRoot = $root; $script:Calls = @()
    [IO.File]::AppendAllText((Join-Path $src 'gemini_run.ps1'), "`n# неузгоджені байти`n", $utf)
    $badHash = Commit 'хеш не збігається'
    [void](Invoke-WrapperUpdate $root)
    Check 'незбіг хешу зберігає попередню версію' ([IO.File]::ReadAllText($pointer) -ceq $second)
    Check 'відмова хешу дала тривогу' (@(Get-ChildItem "$OutboxDir/*.txt" | Where-Object { (Get-Content $_.FullName -Raw -Encoding UTF8) -match "$badHash UPDATE_HASH" }).Count -eq 1)
    [IO.File]::WriteAllText((Join-Path $src 'wrapper_probe.ps1'), 'exit 7', $utf)
    Manifest; $badProbe = Commit 'проба відмовляє'
    [void](Invoke-WrapperUpdate $root)
    Check 'проба з ненульовим кодом не перемикає pointer' ([IO.File]::ReadAllText($pointer) -ceq $second)
    Check 'відмова проби дала тривогу' (@(Get-ChildItem "$OutboxDir/*.txt" | Where-Object { (Get-Content $_.FullName -Raw -Encoding UTF8) -match "$badProbe UPDATE_PROBE" }).Count -eq 1)
    [void](Invoke-WrapperUpdate $root)
    Check 'повтор відмови не дублює тривогу' (@(Get-ChildItem "$OutboxDir/*.txt" | Where-Object { (Get-Content $_.FullName -Raw -Encoding UTF8) -match "$badProbe UPDATE_PROBE" }).Count -eq 1)
    # Перевіряємо справжній алгоритм ACL на синтетичних правилах, без Set-Acl чи зміни ОС.
    $geminiSid = [Security.Principal.SecurityIdentifier]'S-1-5-21-111111111-222222222-333333333-1988'
    $script:AclRules = @([pscustomobject]@{IdentityReference=[Security.Principal.SecurityIdentifier]'S-1-1-0';AccessControlType='Allow';FileSystemRights=[Security.AccessControl.FileSystemRights]'ReadAndExecute'})
    function Get-Acl { [pscustomobject]@{Access=$script:AclRules} }
    Check 'RX загальної групи допускається справжньою перевіркою ACL' ([bool](& $script:RealRootCheck $root $geminiSid))
    $script:AclRules[0].FileSystemRights = [Security.AccessControl.FileSystemRights]'WriteData'
    Check 'запис загальної групи відхиляється справжньою перевіркою ACL' (-not [bool](& $script:RealRootCheck $root $geminiSid))
    $script:AclRules[0].IdentityReference = [Security.Principal.SecurityIdentifier]'S-1-5-32-547'
    Check 'невідома привілейована група з записом теж відхиляється' (-not [bool](& $script:RealRootCheck $root $geminiSid))
    $script:AclRules[0].IdentityReference = $geminiSid
    Check 'запис gemini відхиляється за синтетичним SID' (-not [bool](& $script:RealRootCheck $root $geminiSid))
    $script:AclRules = @(foreach ($sid in @('S-1-5-18', 'S-1-5-32-544', [Security.Principal.WindowsIdentity]::GetCurrent().User.Value)) {
        [pscustomobject]@{IdentityReference=[Security.Principal.SecurityIdentifier]$sid;AccessControlType='Allow';FileSystemRights=[Security.AccessControl.FileSystemRights]'FullControl'}
    })
    Check 'запис SYSTEM, адміністратора й власника допускається' ([bool](& $script:RealRootCheck $root $geminiSid))
    $missingUser = 'e0-' + [guid]::NewGuid().ToString('N').Substring(0,16)
    $missingIdentity = [Security.Principal.NTAccount]"$env:COMPUTERNAME\$missingUser"
    Check 'відсутній облік gemini закриває корінь без винятку' (-not [bool](& $script:RealRootCheck $root $missingIdentity))
    $script:AclRules[0].IdentityReference = $missingIdentity
    Check 'неперекладний облік у правилі ACL закриває корінь' (-not [bool](& $script:RealRootCheck $root $geminiSid))
    function Test-UpdateRoot([string]$Root) { $false }
    [void](Invoke-WrapperUpdate $root)
    Check 'небезпечний ACL не змінює версії' ([IO.File]::ReadAllText($pointer) -ceq $second)
    Check 'небезпечний ACL дає тривогу UPDATE_ACL' (@(Get-ChildItem "$OutboxDir/*.txt" | Where-Object { (Get-Content $_.FullName -Raw -Encoding UTF8) -match "$badProbe UPDATE_ACL" }).Count -eq 1)
    # Повертаємо справжню перевірку: відсутній облік має пройти весь шлях відмови оновлення.
    Set-Item -Path Function:Test-UpdateRoot -Value $script:RealRootCheck
    $GeminiUser = $missingUser
    $script:AclRules = @()
    [IO.File]::AppendAllText((Join-Path $src 'wrapper_probe.ps1'), "`n# кандидат без обліку gemini`n", $utf)
    Manifest; $missingAccount = Commit 'оновлення без обліку gemini'
    [void](Invoke-WrapperUpdate $root)
    Check 'відсутній облік gemini не перемикає чинну версію' ([IO.File]::ReadAllText($pointer) -ceq $second)
    Check 'відсутній облік gemini дає тривогу UPDATE_ACL' (@(Get-ChildItem "$OutboxDir/*.txt" | Where-Object { (Get-Content $_.FullName -Raw -Encoding UTF8) -match "$missingAccount UPDATE_ACL" }).Count -eq 1)
    Check 'тимчасові дерева прибрано' (@(Get-ChildItem -LiteralPath $root -Directory -Filter '.stage-*').Count -eq 0)
} catch { "✗ виняток стенда: $($_.Exception.Message) $($_.ScriptStackTrace)"; $failures++ }
finally {
    if ((Split-Path -Parent $tmpRoot) -eq [IO.Path]::GetTempPath().TrimEnd('\','/') -and (Split-Path -Leaf $tmpRoot) -cmatch '^e0-update-[0-9a-f]{32}$') { Remove-Item -LiteralPath $tmpRoot -Recurse -Force }
}
if ($failures) { exit 1 }
