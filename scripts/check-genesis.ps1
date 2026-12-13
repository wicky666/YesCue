#Requires -Version 7.4
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    $context = 'docs/YESCUE_SESSION_CONTEXT.md'
    $expectedHash = 'AF5AC0E9439C3C3ADB6ED94E57DE88487C498C9023704FD47A593C9EFBFC4182'
    if ((Get-FileHash $context).Hash -ne $expectedHash) {
        throw 'Founder context differs from the YesCue naming revision. Check Git line endings.'
    }
    $paths = @(
        'AGENTS.md', 'README.md', 'START-HERE.md', 'ROADMAP.md', 'TASKS.md',
        'apps/api', 'apps/mcp', 'apps/web', 'database/migrations', 'tests',
        'core/objects', 'core/identity', 'core/endorsements', 'core/profile',
        'integrations/github', 'docs/delivery/reports/PHASE_0_REPORT.md'
    )
    foreach ($path in $paths) {
        if (-not (Test-Path -LiteralPath $path)) { throw "Missing $path" }
    }

    $documents = @(Get-ChildItem -File -Filter '*.md') + @(Get-ChildItem docs -Recurse -File -Filter '*.md')
    $linkCount = 0
    foreach ($file in $documents) {
        $contents = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
        foreach ($match in [regex]::Matches($contents, '\]\(([^)]+)\)')) {
            $href = $match.Groups[1].Value
            if ($href -match '^(https?:|#|mailto:)') { continue }
            $target = Join-Path $file.DirectoryName ($href.Split('#')[0])
            if (-not (Test-Path -LiteralPath $target)) { throw "Broken link in $file to $href" }
            $linkCount++
        }
    }
    Write-Output "Context, layout and $linkCount local links OK"

    $tasks = @{}
    $hours = 0
    $gates = 'G0','G1','G1a','G2','G3','G4','G5'
    if (Select-String -LiteralPath 'docs/decisions/DECISIONS.md' -Pattern '^\| D019 \|.*已批准\s*\|$') {
        $gates += 'D019'
    }
    foreach ($plan in Get-ChildItem docs/delivery/wbs/*.md | Sort-Object Name) {
        $previousCount = $tasks.Count
        $previousHours = $hours
        foreach ($line in Get-Content $plan.FullName -Encoding UTF8) {
            if (-not $line.StartsWith('| [')) { continue }
            $cells = $line.Split('|').Trim()
            $taskId = $cells[2]
            if ($taskId -notmatch '^P\d+-\d{2}\.\d{2}$' -or $tasks.ContainsKey($taskId)) {
                throw "Invalid or duplicate task $taskId"
            }
            foreach ($dependency in $cells[3].Split(',').Trim()) {
                if ($dependency -notin $gates -and -not $tasks.ContainsKey($dependency)) {
                    throw "Unknown or forward dependency $dependency on $taskId"
                }
            }
            if ([int]$cells[4] -le 0 -or -not $cells[5] -or -not $cells[6]) { throw "Incomplete $taskId" }
            $tasks[$taskId] = $true
            $hours += [int]$cells[4]
        }
        $summary = '共 {0} 项，初估 {1} 人时' -f ($tasks.Count - $previousCount), ($hours - $previousHours)
        if (-not (Select-String -LiteralPath $plan.FullName -SimpleMatch $summary)) { throw "Check total for $plan" }
    }
    Write-Output "WBS: $($tasks.Count) unique tasks, $hours hours, dependencies OK"

    $schema = Get-Content docs/design/mcp-tools.json -Raw
    function Test-ToolSample($name, $direction, $sample, $expected) {
        $envelope = @{ $name = @{ $direction = $sample } } | ConvertTo-Json -Depth 12 -Compress
        $valid = Test-Json -Json $envelope -Schema $schema -ErrorAction SilentlyContinue
        if ($valid -ne $expected) { throw "Unexpected $name $direction validation: $envelope" }
    }

    $id = '00000000-0000-4000-8000-000000000001'
    $time = '2026-12-12T01:00:00Z'
    $inputs = @{
        yescue_endorse = @{ url = 'https://example.org/'; expected_version = 0; idempotency_key = $id }
        yescue_revoke = @{ endorsement_id = $id; expected_version = 1; idempotency_key = $id }
        yescue_get = @{ endorsement_id = $id }
        yescue_search = @{ dimension = 'worth_studying'; limit = 10 }
        yescue_get_profile = @{}
    }
    $result = @{ endorsement_id = $id; result_version = 1; status = 'active'; replayed = $false }
    $outputs = @{
        yescue_endorse = $result
        yescue_revoke = $result + @{}
        yescue_get = @{
            endorsement_id = $id
            object = @{ object_id = $id; type = 'url'; url = 'https://example.org/'; title = $null; observed_at = $null }
            source_type = 'human_direct'; dimensions = @('general'); reason = $null; visibility = 'private'
            status = 'active'; version = 1; occurred_at = $time; imported_at = $null; updated_at = $time
        }
        yescue_search = @{ items = @(); next_cursor = $null; as_of = $time }
        yescue_get_profile = @{
            algorithm_version = 'profile-v1'; as_of = $time; data_scope = 'private'; sample_count = 0
            missing_topics = 0; missing_language = 0; topics = @(); languages = @(); months = @()
        }
    }
    $outputs.yescue_revoke.status = 'revoked'
    foreach ($name in $inputs.Keys) {
        Test-ToolSample $name inputSchema $inputs[$name] $true
        Test-ToolSample $name outputSchema $outputs[$name] $true
        Test-ToolSample $name inputSchema ($inputs[$name] + @{ owner_id = $id }) $false
    }
    Test-ToolSample yescue_endorse inputSchema ($inputs.yescue_endorse + @{ object_id = $id }) $false
    Test-ToolSample yescue_endorse inputSchema ($inputs.yescue_endorse + @{ source_type = 'human_direct' }) $false
    Test-ToolSample yescue_search inputSchema @{ limit = 101 } $false
    Write-Output 'MCP: 10 valid and 8 invalid schema samples OK. Static checks only.'
}
finally {
    Pop-Location
}
