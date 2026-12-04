#Requires -Version 5.1
<# Спільний бюджет публічного REST (`review-api.json`, 30 запитів за рухому годину на всі смуги): чотири читачі — Use-AutoApiBudget,
Set-AutoApiPause, Open-ReviewApiLock, Get-GitStallOptions — без звірки PR (її знято: перевірки PR окремою сесією нема). #>
param([Parameter(Mandatory=$true)][string]$SourceDir)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
$tmp = Join-Path ([IO.Path]::GetTempPath()) ('api-budget-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($tmp)
$failures = 0
function Check([string]$Name, [bool]$Ok) { if ($Ok) { "✓ $Name" } else { "✗ $Name"; $script:failures++ } }
try {
    $LaneDir = Join-Path $tmp 'lanes'; [void][IO.Directory]::CreateDirectory($LaneDir)
    $source = Join-Path $SourceDir 'queue_lanes.ps1'
    . $source
    $script:Clock = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    function Get-ReviewTime { $script:Clock }
    $script:Limits = @{poll_minutes = $script:Defaults['poll_minutes']}
    $granted = 0; for ($i = 0; $i -lt 30; $i++) { if (Use-AutoApiBudget) { $granted++ } }
    Check 'перші 30 запитів дозволено, 31-й відкладено' ($granted -eq 30 -and -not (Use-AutoApiBudget))
    $clockFile = Join-Path $tmp 'clock.txt'; [IO.File]::WriteAllText($clockFile, [string]$script:Clock)
    $child = Join-Path $tmp 'child.ps1'
    $childText = "`$LaneDir = '$($LaneDir.Replace("'","''"))'`n. '$($source.Replace("'","''"))'`n" +
        "function Get-ReviewTime { [long][IO.File]::ReadAllText('$($clockFile.Replace("'","''"))') }`n" +
        "if (Use-AutoApiBudget) { exit 1 }`nif (([IO.File]::ReadAllText((Join-Path `$LaneDir 'review-api.json')) | ConvertFrom-Json).calls.Count -ne 30) { exit 2 }"
    [IO.File]::WriteAllText($child, $childText, (New-Object Text.UTF8Encoding($true)))
    & (Get-Process -Id $PID).Path -NoProfile -ExecutionPolicy Bypass -File $child
    Check 'спільний бюджет зберігається в новому процесі' ($LASTEXITCODE -eq 0)
    $script:Clock += 3601
    Check 'після рухомої години запит знову дозволено' (Use-AutoApiBudget)
    Set-AutoApiPause
    Check 'збій ставить спільну паузу: запитів нема' (-not (Use-AutoApiBudget))
    $script:Clock += $script:ReviewApiBackoff + 1
    Check 'після паузи запит дозволено' (Use-AutoApiBudget)
    $bf = Join-Path $LaneDir 'review-api.json'
    [IO.File]::WriteAllText($bf, '{"x":1}', (New-Object Text.UTF8Encoding($false)))
    Check 'пошкоджений бюджет не дозволяє непорахованих запитів' (-not (Use-AutoApiBudget))
    Remove-Item -LiteralPath $bf
    # Замок бюджету тримає інший процес 3 с: читач чекає й проходить; не звільнився за межу — відмова без запиту.
    $ready = Join-Path $tmp 'ready.txt'; $holder = Join-Path $tmp 'holder.ps1'
    $holdText = "`$l = [IO.File]::Open('$((Join-Path $LaneDir 'review-api.lock').Replace("'","''"))','OpenOrCreate','ReadWrite','None')`n[IO.File]::WriteAllText('$($ready.Replace("'","''"))','1')`nStart-Sleep -Seconds 3`n`$l.Dispose()"
    [IO.File]::WriteAllText($holder, $holdText, (New-Object Text.UTF8Encoding($true)))
    $holdProc = Start-Process -FilePath (Get-Process -Id $PID).Path -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',$holder) -PassThru -WindowStyle Hidden
    $until = [DateTime]::UtcNow.AddSeconds(30)
    while (-not (Test-Path -LiteralPath $ready) -and [DateTime]::UtcNow -lt $until) { Start-Sleep -Milliseconds 100 }
    $waited = [Diagnostics.Stopwatch]::StartNew()
    Check 'замок зайнятий іншим процесом: читач чекає й проходить' ((Use-AutoApiBudget) -and $waited.Elapsed.TotalSeconds -ge 1)
    [void]$holdProc.WaitForExit(15000)
    $held = [IO.File]::Open((Join-Path $LaneDir 'review-api.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    $script:Bound = @{ PollMinutes = 0.02 }; $before = (Get-Content -LiteralPath $bf -Raw)
    $waited = [Diagnostics.Stopwatch]::StartNew(); $denied = -not (Use-AutoApiBudget); $waited.Stop()
    Remove-Variable -Name Bound -Scope Script; $held.Dispose()
    Check 'замок не звільнився за межу: відмова після чекання, бюджет не змінено' ($denied -and $waited.Elapsed.TotalSeconds -ge 1 -and (Get-Content -LiteralPath $bf -Raw) -ceq $before)
    # Межа застряглої передачі git: мережева команда несе lowSpeed від poll_minutes, локальна — ні.
    $net = @(Get-GitStallOptions @('fetch','-q','origin')); $loc = @(Get-GitStallOptions @('rev-parse','HEAD'))
    $expect = [string][int]($script:Defaults['poll_minutes'] * 60)
    Check "fetch: http.lowSpeedLimit=1 і http.lowSpeedTime=$expect (poll_minutes × 60); rev-parse без меж" ($net -ccontains 'http.lowSpeedLimit=1' -and $net -ccontains "http.lowSpeedTime=$expect" -and $loc.Count -eq 0)
} catch { "✗ виняток стенда: $($_.Exception.Message) $($_.ScriptStackTrace)"; $failures++ }
finally {
    if ((Split-Path -Parent $tmp) -eq [IO.Path]::GetTempPath().TrimEnd('\','/') -and (Split-Path -Leaf $tmp) -cmatch '^api-budget-[0-9a-f]{32}$') { Remove-Item -LiteralPath $tmp -Recurse -Force }
}
if ($failures) { exit 1 }
