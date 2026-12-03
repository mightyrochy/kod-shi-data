#Requires -Version 5.1
function New-ChainFailure([string]$Code, $Result) {
    <# Виняток ланцюга після збою зовнішньої команди: Message — точно код (за ним розбирають `^CHAIN_[A-Z_]+$`
    у Write-ChainFailure), код виходу й stderr команди — в Data (адреса без входу): без них збій не розрізнити —
    HTTP 5xx, мережа чи межа часу (їх розрізняє Get-ChainCause). Кидається на місці виклику: `throw (New-ChainFailure 'CHAIN_API' $r)`. #>
    $e = New-Object System.Exception $Code
    $e.Data['ExitCode'] = [int](Get-Prop $Result 'Code')
    $e.Data['Stderr'] = (([string](Get-Prop $Result 'Err')) -replace '://[^/@\s]*@','://')
    $e
}

function Get-ChainCause($Failure) {
    <# Безпечна ознака причини для рядка диспетчерові, у порядку перевірок: `межа часу` (так Invoke-Native позначає вбитий
    за межею часу процес), `HTTP <код>` зі stderr, `мережа` (Test-NetworkFailure, wrapper_health.ps1: те саме поняття, що
    в рушіїв); решта stderr — лише в state-failures.jsonl: рядок іде в відкритий репозиторій. #>
    $data = $Failure.Exception.Data
    if ($null -eq $data -or -not $data.Contains('Stderr')) { return '' }
    $text = [string]$data['Stderr']
    if ($text.Trim() -ceq 'межа часу') { return 'межа часу' }
    if ($text -cmatch '(?<![0-9A-Za-z])HTTP ([0-9]{3})(?![0-9])') { return "HTTP $($Matches[1])" }
    if (Test-NetworkFailure $text) { return 'мережа' }
    ''
}

function Invoke-ChainApi([string]$Path) {
    <# Читає JSON GitHub; збій не стає порожнім успішним списком. #>
    $r = Invoke-Native (Resolve-Exe $GhExe) @('api', $Path) $WorkDir 2
    if ($r.Code -ne 0) { throw (New-ChainFailure 'CHAIN_API' $r) }
    $data = ConvertFrom-Json $r.Out
    $data
}

function Get-ChainPulls {
    <# Усі відкриті PR, включно з чернетками: рівно 100 на сторінку, до порожньої сторінки. #>
    for ($page = 1; $page -le 100; $page++) {
        $items = @(Invoke-ChainApi "repos/$GitHubRepo/pulls?state=open&per_page=100&page=$page")
        foreach ($item in $items) { $item }
        if ($items.Count -lt 100) { return }
    }
    throw 'CHAIN_PAGES'
}

# Функції, які ланцюг бере з queue_lanes.ps1 через AST (Get-HeadLivePublication), читають $script:RemoteRoot, а його
# задає лише верхній код queue_lanes.ps1, якого публікатор не вантажить.
# Клон публікатора — origin, тож корінь той самий, що за замовчуванням у queue_lanes.ps1 (Set-RemoteRoot).
$script:RemoteRoot = 'refs/remotes/origin'

function Get-EngineLivePublication([string]$Head, [string]$ExistingBody = '') {
    <# Бере лише функції читання з довіреної копії queue_lanes, без побічних дій планувальника. #>
    $errors = $null
    $ast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $PSScriptRoot 'queue_lanes.ps1'), [ref]$null, [ref]$errors)
    if ($errors.Count) { throw 'LIVE_AFTER_PARSER' }
    $names = @('Get-LiveSceneRegistry','Get-LiveAfterLines','ConvertTo-LivePublicationBody','Merge-LivePublicationBody','Get-HeadLivePublication')
    $functions = @($ast.FindAll({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $names -ccontains $n.Name }, $true))
    if ($functions.Count -ne $names.Count) { throw 'LIVE_AFTER_PARSER' }
    foreach ($function in $functions) { . ([scriptblock]::Create($function.Extent.Text)) }
    Get-HeadLivePublication $Head $ExistingBody
}

function Save-DraftRequest([string]$Branch, [string]$Head, [string]$Model = '') {
    <# Підтверджена публікація лишає завдання записати тіло PR; збій API не губить його. #>
    if ($DryRun -or $Branch -cnotmatch '^gemini/[\p{L}\p{Nd}][\p{L}\p{Nd}._-]{0,79}$' -or $Head -cnotmatch $script:ShaPattern) { return }
    if ($Model -cmatch $script:ModelPattern) {
        $models = Join-Path $WorkDir 'engine-models'; [void][IO.Directory]::CreateDirectory($models)
        Write-FileAtomic (Join-Path $models ((Get-Sha256Hex "$Branch $Head") + '.txt')) $Model
    }
    $dir = Join-Path $WorkDir 'drafts'; [void][IO.Directory]::CreateDirectory($dir)
    Write-FileAtomic (Join-Path $dir ((Get-Sha256Hex "$Branch $Head") + '.json')) ((@{branch=$Branch;head=$Head} | ConvertTo-Json -Compress))
}

function Test-ChainHeadEmpty([string]$Head) {
    <# Голова без власних змін відносно main: diff від merge-base порожній. Недоведено (нема об'єкта, нема бази) — $false. #>
    if ((Invoke-Git @('cat-file','-e',"$Head^{commit}") -AllowFail).Code -ne 0) { [void](Invoke-Git @('fetch','-q','origin',$Head) -AllowFail) }
    $diff = Invoke-Git @('diff','--name-only',"refs/remotes/origin/main...$Head") -AllowFail
    $diff.Code -eq 0 -and -not $diff.Out.Trim()
}

function Get-ChainRemoteHost {
    <# Вузол віддаленого репозиторію за http(s)-адресою `origin`; локальний шлях чи збій читання — порожньо (мережі чекати нема чого). #>
    $r = Invoke-Git @('remote','get-url','origin') -AllowFail
    if ($r.Code -eq 0 -and ([string]$r.Out).Trim() -cmatch '^https?://(?:[^/@]*@)?([^/:@]+)') { return $Matches[1] }
    ''
}

function Test-ChainNetwork([string]$HostName) {
    <# Мережа встала, коли ім'я вузла розв'язується: після сну чи обриву DNS з'являється останнім. #>
    try { [void][System.Net.Dns]::GetHostAddresses($HostName); $true } catch { $false }
}

function Wait-ChainNetwork {
    <# Після виходу зі сну чи обриву мережа встає за секунди (журнал: ls-remote упав о 22:41:09, за секунду після пробудження),
    тож ls-remote не питає в неї, доки ім'я вузла не розв'язується. Межа очікування — межа публікатора для мережевої відправки:
    до $SendRetries перевірок із паузою $SendRetryDelaySeconds між ними. Не встала й тоді — далі йде ls-remote зі своїм збоєм
    і текстом у журналі. #>
    $remoteHost = Get-ChainRemoteHost
    if (-not $remoteHost) { return }
    for ($n = 1; -not (Test-ChainNetwork $remoteHost); $n++) {
        if ($n -ge $SendRetries) { Write-WrapperLog "ланцюг: мережа до $remoteHost не встала за $n перевірок"; return }
        Write-WrapperLog "ланцюг: мережі до $remoteHost ще нема (перевірка $n з $SendRetries) — чекаю"
        if ($SendRetryDelaySeconds -gt 0) { Start-Sleep -Seconds $SendRetryDelaySeconds }
    }
    if ($n -gt 1) { Write-WrapperLog "ланцюг: мережа до $remoteHost встала на перевірці $n" }
}

function Get-ChainRemoteHeads([string]$Pattern) {
    <# Єдине читання гілок `origin` для ланцюга: чекає мережу, а збій ls-remote лишає в журналі з кодом і текстом git
    (адреса без входу) — сам код CHAIN_REMOTE причини не несе. #>
    Wait-ChainNetwork
    $r = Invoke-Git @('ls-remote','--heads','origin',$Pattern) -AllowFail
    if ($r.Code -ne 0) {
        $text = (([string](Get-Prop $r 'Err')).Trim() -replace '://[^/@\s]*@','://' -replace '\s*\r?\n\s*',' | ')
        Write-WrapperLog "ланцюг: ls-remote $Pattern -> код $($r.Code): $text"
        throw (New-ChainFailure 'CHAIN_REMOTE' $r)
    }
    $r
}

function Complete-EngineDrafts {
    <# Із перевірених результатів публікатора створює PR-чернетки; повтор звіряє наявний PR. #>
    $files = @(Get-ChildItem -LiteralPath (Join-Path $WorkDir 'drafts') -Filter '*.json' -File -ErrorAction SilentlyContinue)
    # Запитів до GitHub без запитів на чернетки нема: проходу без роботи API не потрібне.
    if (-not $files.Count) { return }
    $pulls = @(Get-ChainPulls)
    foreach ($file in $files) {
        # Кожна гілка — окремо: збій однієї чернетки лишає її завдання на повтор і не зупиняє решти.
        try {
        $job = ConvertFrom-Json ((Read-ChainStateText $file.FullName))
        $branch = [string]$job.branch; $head = [string]$job.head
        if ($branch -cnotmatch '^gemini/[\p{L}\p{Nd}][\p{L}\p{Nd}._-]{0,79}$' -or $branch.Contains('..') -or $branch.EndsWith('.lock') -or $head -cnotmatch $script:ShaPattern) { throw 'CHAIN_DRAFT' }
        # Голова вже пройшла захист Publish-Bundle; повтор перевіряє поточний ref GitHub.
        $r = Get-ChainRemoteHeads "refs/heads/$branch"
        if (-not $r.Out.StartsWith($head + "`t")) { continue }
        $existing = @($pulls | Where-Object {
            $_.user.login -ceq 'mightyrochy' -and $_.head.ref -ceq $branch -and $_.head.repo.full_name -ceq $GitHubRepo -and
            $_.base.repo.full_name -ceq $GitHubRepo -and $_.base.ref -ceq 'main'
        })
        # Звіт перевірки без рядків дошки лишається гілкою: PR несе повний CI і злиття без користі, а рядки дошки оцінка дає лише з «ні» чи сцени без образу (`аудит/ПЕРЕВІРКА.md`, «Оцінка прогону — сесія-перевірка»).
        if (-not $existing.Count -and (Test-ReviewBranch $branch)) {
            $rows = (Invoke-Git @('diff','--name-only',"refs/remotes/origin/main...$head",'--','аудит/дошка') -AllowFail)
            if ($rows.Code -eq 0 -and -not $rows.Out.Trim()) {
                Write-WrapperLog "ланцюг: звіт $branch без рядків дошки — гілка без PR-чернетки"
                Remove-Item -LiteralPath $file.FullName; continue
            }
        }
        # Гілка прогону без власних змін відносно main (сесія лише злила main): PR-чернетка порожня, нічого перевіряти.
        if (-not $existing.Count -and (Test-ChainHeadEmpty $head)) {
            Write-WrapperLog "ланцюг: $branch $head — власних змін відносно main нема, PR-чернетку не відкрито"
            if (-not (Test-Seen "empty-draft $branch $head")) {
                Add-ChainLine "empty-draft $branch $head" "GEMINI ОБГОРТКА: ЗАБЛОКОВАНО $branch EMPTY"
            }
            Remove-Item -LiteralPath $file.FullName; continue
        }
        # Список PR міг передувати допису перевірки: читаємо чинне тіло безпосередньо перед PATCH.
        $currentBody = ''
        if ($existing.Count) {
            $current = Invoke-ChainApi "repos/$GitHubRepo/pulls/$($existing[0].number)"
            $currentBody = [string]$current.body
        }
        $publication = Get-EngineLivePublication $head $currentBody
        $message = $publication.Body
        # Спецзгадка не має запускати легасі-рушій із тексту звіту.
        $message = [regex]::Replace($message, '(?i)@' + 'codex\b', 'Codex')
        $method = 'POST'; $endpoint = "repos/$GitHubRepo/pulls"
        $payload = @{title=('Звіт ' + $branch.Substring(7));head=$branch;base='main';draft=$true;body=$message}
        if ($existing.Count) {
            $method = 'PATCH'; $endpoint += '/' + $existing[0].number
            $payload = @{body=$message}
        }
        $body = $payload | ConvertTo-Json -Compress
        $r = Invoke-Native (Resolve-Exe $GhExe) @('api','--method',$method,$endpoint,'--input','-') $WorkDir 2 $body
        if ($r.Code -ne 0) { throw (New-ChainFailure 'CHAIN_DRAFT' $r) }
        $pr = ConvertFrom-Json $r.Out
        if ([string]$pr.number -cnotmatch '^[1-9][0-9]{0,8}$') { throw 'CHAIN_DRAFT' }
        Write-WrapperLog "ланцюг: $method PR-чернетки #$($pr.number) $branch $head"
        Remove-Item -LiteralPath $file.FullName
        } catch { Write-WrapperLog "ланцюг: чернетка $($file.Name) — $([string]$_.Exception.Message); завдання лишається на повтор"; Write-ChainFailure $_ }
    }
}

function Set-QueueTracking([string]$Queue) {
    <# Після зняття позначки видаляє її локальне посилання. Клон repo.git не має remote.origin.fetch;
    якщо update-ref не вдався, наступний fetch --prune вирівняє посилання. #>
    if ($Queue -cnotmatch '^gemini-queue/\S+$' -or $Queue.Contains('..')) { throw 'CHAIN_FORMAT' }
    $ref = "refs/remotes/origin/$Queue"
    $r = Invoke-Git @('update-ref','-d',$ref) -AllowFail
    if ($r.Code -ne 0) { Write-WrapperLog "ланцюг: локальне посилання $Queue не оновлено ($(([string](Get-Prop $r 'Err')).Trim())) — вирівняє наступний fetch" }
}

function Get-ChainTaskResults {
    <# Назва наряду береться з позначки смуги, а рядок — лише з прийнятого стану чи результату Claude після публікації. #>
    $accepted = @()
    foreach ($file in @(Get-ChildItem -LiteralPath (Join-Path $WorkDir 'state') -Filter '*.json' -File -ErrorAction SilentlyContinue)) {
        $state = ConvertFrom-Json ((Read-ChainStateText $file.FullName))
        $line = [string](Get-Prop $state 'line')
        if ($line -cnotmatch '^GEMINI ОБГОРТКА: (ГОТОВО|ЗАБЛОКОВАНО) ') { continue }
        $kind = $Matches[1]; $slug = [string](Get-Prop $state 'slug')
        $accepted += [pscustomobject]@{ Line=$line; Utc=$file.CreationTimeUtc.ToString('o') }
        # Старий стан публікатора: id зберігає зв'язок із перевіреним результатом Codex/agy у теці обміну.
        if (-not $slug -and $file.BaseName -cmatch ('^(?:o-)?(' + ($script:IdPattern -replace '^\^|\$$','') + ')$')) {
            $path = Join-Path $OutDir ($Matches[1] + '.json')
            if (Test-Path -LiteralPath $path) {
                $run = ConvertFrom-Json ((Read-ChainStateText $path))
                $candidate = [string](Get-Prop $run 'slug')
                if ($candidate -cmatch $script:SlugPattern -and $line.StartsWith("GEMINI ОБГОРТКА: $kind gemini/$candidate ", [StringComparison]::Ordinal)) { $slug = $candidate }
            }
        }
        if ($slug -cnotmatch $script:SlugPattern) { continue }
        [pscustomobject]@{ Slug=$slug; Kind=$kind; Line=$line; Utc=$file.CreationTimeUtc.ToString('o') }
    }
    # Результат Claude вже має повну позначку, навіть коли виконавець скоротив назву гілки.
    $runs = Join-Path (Join-Path (Split-Path -Parent $WorkDir) 'claude-run') 'runs'
    foreach ($dir in @(Get-ChildItem -LiteralPath $runs -Directory -ErrorAction SilentlyContinue)) {
        $path = Join-Path $dir.FullName 'result.json'
        if (-not (Test-Path -LiteralPath $path)) { continue }
        $run = ConvertFrom-Json ((Read-ChainStateText $path))
        $marker = [string](Get-Prop $run 'marker'); $code = [string](Get-Prop $run 'code')
        if ($marker -cnotmatch '^gemini-queue/([^/]+)/[a-z0-9][a-z0-9.-]{1,63}/[1-9][0-9]*(?:/[^/]+)?$') { continue }
        $slug = $Matches[1]
        if ($slug -cnotmatch $script:SlugPattern -or $code -cnotmatch '^[A-Z][A-Z0-9_]{1,39}$' -or $code -ceq 'LINE_REJECTED') { continue }
        if ($code -ceq 'NETWORK_WAIT') { continue }  # наряд повернувся в чергу, кінця ще нема
        if ($code -ceq 'QUOTA_WAIT') {
            # Саме чекання не є кінцем; прийнятий ЗАБЛОКОВАНО за його позначкою — є.
            foreach ($notice in $accepted) {
                if ($notice.Line -cmatch ('^GEMINI ОБГОРТКА: ЗАБЛОКОВАНО claude/' + [regex]::Escape($slug) + ' QUOTA0_CLAUDE(?:_M[0-9]{1,6})?$')) {
                    [pscustomobject]@{ Slug=$slug; Kind='ЗАБЛОКОВАНО'; Line=$notice.Line; Utc=$notice.Utc }
                }
            }
            continue
        }
        if ($code -ceq 'DONE') {
            $branch = [string](Get-Prop $run 'branch'); $head = [string](Get-Prop $run 'head')
            if ($branch -cnotmatch '^claude/[^/ ]+$' -or $head -cnotmatch $script:ShaPattern) { continue }
            $kind = 'ГОТОВО'; $line = "GEMINI ОБГОРТКА: ГОТОВО $branch $head"
        } else { $kind = 'ЗАБЛОКОВАНО'; $line = "GEMINI ОБГОРТКА: ЗАБЛОКОВАНО claude/$slug $code" }
        [pscustomobject]@{ Slug=$slug; Kind=$kind; Line=$line; Utc=(Get-Item -LiteralPath $path).LastWriteTimeUtc.ToString('o') }
    }
}

function Get-StateFailurePath($Failure) {
    <# Бере шлях із контексту читача або цільового об'єкта помилки, не з довільного повідомлення. #>
    if ($null -eq $Failure) { return '' }
    for ($e = $Failure.Exception; $null -ne $e; $e = $e.InnerException) {
        if ($e.Data.Contains('StatePath')) { return [string]$e.Data['StatePath'] }
    }
    $target = $Failure.TargetObject
    if ($target -is [IO.FileSystemInfo]) { return $target.FullName }
    if ($target -is [string]) {
        try { if ([IO.Path]::IsPathRooted($target)) { return $target } } catch { return '' }
    }
    ''
}

function Read-ChainStateText([string]$Path) {
    <# Зберігає точний шлях невдалого читання, лишаючи початковий виняток і стек. #>
    try { (Read-FileText $Path) }
    catch { $_.Exception.Data['StatePath'] = [IO.Path]::GetFullPath($Path); throw }
}

function Write-StateFailureDiagnostic([string]$Code, $Failure, [string]$Path = '', [string]$Why = '') {
    <# Дописує кожен збій окремим JSON-рядком у наявну теку обміну, доступну gemini.

    Відмова читання метаданих записується окремо; вона не підміняє початковий виняток. #>
    if (-not $Path) { $Path = Get-StateFailurePath $Failure }
    $record = [ordered]@{
        utc = [datetime]::UtcNow.ToString('o'); code = $Code; reason = $Why
        path = $Path; object_type = 'unavailable'; owner = $null; acl = $null; last_write_utc = $null
        exception = ''; script_stack = ''; position = ''; metadata_errors = @()
        exit_code = $null; stderr = ''
    }
    if ($null -ne $Failure) {
        $record.exception = $Failure.Exception.ToString()
        $record.script_stack = [string]$Failure.ScriptStackTrace
        $record.position = [string]$Failure.InvocationInfo.PositionMessage
        $data = $Failure.Exception.Data
        if ($null -ne $data -and $data.Contains('ExitCode')) { $record.exit_code = $data['ExitCode']; $record.stderr = [string]$data['Stderr'] }
    }
    if ($Path) {
        try {
            $Path = [IO.Path]::GetFullPath($Path); $record.path = $Path
            $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
            $record.object_type = $(if ($item.PSIsContainer) { 'directory' } else { 'file' })
            $record.last_write_utc = $item.LastWriteTimeUtc.ToString('o')
        } catch { $record.metadata_errors += 'item: ' + $_.Exception.ToString() }
        try {
            $acl = Get-Acl -LiteralPath $Path -ErrorAction Stop
            $record.owner = $acl.Owner; $record.acl = $acl.Sddl
        } catch { $record.metadata_errors += 'acl: ' + $_.Exception.ToString() }
    }
    try {
        [void][IO.Directory]::CreateDirectory($OutDir)
        [IO.File]::AppendAllText((Join-Path $OutDir 'state-failures.jsonl'), (($record | ConvertTo-Json -Compress -Depth 6) + "`n"), $script:Utf8)
    } catch { Write-WrapperLog ("діагностику $Code не записано: " + $_.Exception.Message) }
    $Path
}


function Add-ChainLine([string]$Seed, [string]$Text) {
    <# Рядок диспетчерові: ім’я файлу — час і 12 знаків хешу $Seed. #>
    Add-OutboxLine ((Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + (Get-Sha256Hex $Seed).Substring(0,12) + '.txt') $Text
}

function Write-ChainFailure($Failure) {
    <# Пише тип, місце й JSON-шлях об’єкта в рядок; повний виняток і метадані — у журнали. #>
    $code = [string]$Failure.Exception.Message
    $diagnosticCode = $(if ($code -cmatch '^CHAIN_[A-Z_]+$') { $code } else { 'CHAIN_FAILED' })
    $path = Write-StateFailureDiagnostic $diagnosticCode $Failure
    $cause = $(if ($code -cmatch '^CHAIN_[A-Z_]+$') { Get-ChainCause $Failure } else { '' })
    $detail = $(if ($cause) { " $cause" } else { '' })
    $at = $Failure.InvocationInfo
    $where = $(if ($null -ne $at -and $at.ScriptName) { (Split-Path -Leaf $at.ScriptName) + ':' + $at.ScriptLineNumber } else { '' })
    if (-not $where -and ([string]$Failure.ScriptStackTrace -split "`r?`n")[0] -cmatch '^at ([A-Za-z][A-Za-z0-9-]{0,79}),') { $where = $Matches[1] }
    if ($code -cnotmatch '^CHAIN_[A-Z_]+$') {
        # Причина збою: тип винятку й рядок скрипту — у рядку; повний текст і позиція — лише в журналі (він може нести шляхи й дані).
        $kind = [string]$Failure.Exception.GetType().Name
        Write-WrapperLog ("ланцюг: CHAIN_FAILED {0}: {1}`n{2}" -f $Failure.Exception.GetType().FullName, $Failure.Exception.Message, $Failure.ScriptStackTrace)
        $code = 'CHAIN_FAILED'
        if ($kind -cmatch '^[A-Za-z0-9]{1,40}$' -and ($where -cmatch '^[a-z_]{1,40}\.ps1:[0-9]{1,5}$' -or $where -cmatch '^[A-Za-z][A-Za-z0-9-]{0,79}$')) { $detail = " $kind $where" }
        if ($path -and $detail) { $detail += ' ШЛЯХ ' + (ConvertTo-Json -InputObject $path -Compress) }
    }
    Write-WrapperLog "ланцюг: $code$detail; наступний прохід повторить незавершене"
    if (-not (Test-Seen ("chain-failed $code $where " + [datetime]::UtcNow.ToString('yyyyMMddHH')))) {
        Add-ChainLine "chain $code $where" "GEMINI ОБГОРТКА: ЛАНЦЮГ $code$detail"
    }
}

function Invoke-WrapperChain {
    <# Лишився один обов'язок ланцюга: довести до кінця публікацію PR-чернеток рушіїв. Автоперевірки PR ланцюг не веде, позначок
    не ставить і не знімає: перевірки PR окремою сесією до злиття нема (слово власника 28.11, `AGENTS.md`, «Перевірка»), а
    звіт перевірки прогону приймають за `аудит/ПЕРЕВІРКА.md`. #>
    if ($DryRun) { return }
    # Без ланцюг.json на origin/main (копія без конфігу, стенди публікатора) ланцюг вимкнено: чернетки не публікуються.
    $main = Get-RefSha 'refs/remotes/origin/main'
    if ((Invoke-Git @('cat-file','-e',"${main}:аудит/адаптери/gemini/ланцюг.json") -AllowFail).Code -ne 0) { return }
    try { Complete-EngineDrafts }
    catch { Write-ChainFailure $_ }
}
