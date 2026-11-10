[CmdletBinding()]
param(
    [ValidateRange(1, 3600)]
    [int]$TimeoutSeconds = 180,
    [switch]$IncludeFullUiSuite
)

$ErrorActionPreference = 'Stop'

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$appRoot = Join-Path $repoRoot 'lms-dlu-demo'
if (-not (Test-Path -LiteralPath $appRoot -PathType Container)) {
    throw "Application directory was not found: $appRoot"
}
$python = Join-Path $repoRoot 'lms-dlu-demo\venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Project interpreter was not found: $python"
}

$reportRoot = Join-Path $repoRoot 'benchmark\reports\ui-polish-phase-3c-2026-10-29'
$runId = 'local-run-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + ([guid]::NewGuid().ToString('N').Substring(0, 8))
$runRoot = Join-Path $reportRoot 'local-test-runs'
$runDirectory = Join-Path $runRoot $runId
$logsDirectory = Join-Path $runDirectory 'logs'
$tempDirectory = Join-Path $runDirectory 'pytest-temp'
New-Item -ItemType Directory -Force -Path $logsDirectory, $tempDirectory | Out-Null

function Read-PytestJUnitResult([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    try { [xml]$document = Get-Content -LiteralPath $Path -Raw -ErrorAction Stop } catch { return $null }
    $root = $document.DocumentElement
    $suites = if ($root.Name -eq 'testsuite') { @($root) } else { @($root.SelectNodes('./testsuite')) }
    if ($suites.Count -eq 0) { return $null }
    $sum = { param($Name) [int](($suites | ForEach-Object { [int]$_.GetAttribute($Name) } | Measure-Object -Sum).Sum) }
    [pscustomobject]@{
        total = & $sum 'tests'
        failures = & $sum 'failures'
        errors = & $sum 'errors'
        skipped = & $sum 'skipped'
    }
}

$cases = @(
    [pscustomobject]@{ Name = 'authenticated-streamlit'; NodeId = 'tests/test_verified_learning_ui.py::test_authenticated_streamlit_chat_quiz_grade_progress_and_logout' },
    [pscustomobject]@{ Name = 'quiz-flashcard-counts'; NodeId = 'tests/test_verified_learning_ui.py::test_quiz_and_flashcard_number_inputs_stay_within_limits' },
    [pscustomobject]@{ Name = 'invalid-login-streamlit'; NodeId = 'tests/test_verified_learning_ui.py::test_invalid_login_has_no_course_or_authenticated_session' },
    [pscustomobject]@{ Name = 'active-chapter-quiz'; NodeId = 'tests/test_verified_learning_integration.py::test_generation_can_select_only_an_active_chapter[quizzes]' },
    [pscustomobject]@{ Name = 'active-chapter-flashcards'; NodeId = 'tests/test_verified_learning_integration.py::test_generation_can_select_only_an_active_chapter[flashcards]' }
)
if ($IncludeFullUiSuite) {
    $cases += [pscustomobject]@{ Name = 'full-verified-learning-ui'; NodeId = 'tests/test_verified_learning_ui.py' }
}

$results = @()
$previousPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = if ($previousPythonPath) { "$repoRoot;$previousPythonPath" } else { $repoRoot }
for ($index = 0; $index -lt $cases.Count; $index++) {
    $case = $cases[$index]
    $startedAt = Get-Date
    $stdout = Join-Path $logsDirectory ($case.Name + '.stdout.log')
    $stderr = Join-Path $logsDirectory ($case.Name + '.stderr.log')
    $caseTemp = Join-Path $tempDirectory ('case-' + ($index + 1))
    $junitXml = Join-Path $logsDirectory ($case.Name + '.junit.xml')
    $nodeParts = $case.NodeId -split '::', 2
    $testPath = Join-Path $repoRoot $nodeParts[0]
    if (-not (Test-Path -LiteralPath $testPath -PathType Leaf)) {
        throw "Test file was not found for node ID $($case.NodeId): $testPath"
    }
    $pytestTarget = if ($nodeParts.Count -eq 2) { $testPath + '::' + $nodeParts[1] } else { $testPath }
    $arguments = @('-B', '-m', 'pytest', $pytestTarget, '--basetemp', $caseTemp, '--junitxml', $junitXml, '-vv')
    $exitCode = $null
    $junit = $null
    $status = 'BLOCKED'
    $reason = $null

    try {
        $process = Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $appRoot `
            -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
        $deadline = $startedAt.AddSeconds($TimeoutSeconds)
        do {
            Start-Sleep -Milliseconds 250
            $process.Refresh()
        } while (-not $process.HasExited -and (Get-Date) -lt $deadline)

        if (-not $process.HasExited) {
            & "$env:SystemRoot\System32\taskkill.exe" /PID $process.Id /T /F | Out-Null
            if ($process.WaitForExit(5000)) {
                $reason = "Timed out after $TimeoutSeconds seconds; only the pytest process tree launched by this script was terminated."
            } else {
                $reason = "Timed out after $TimeoutSeconds seconds; taskkill was issued for the pytest process tree, but cleanup could not be confirmed after 5 seconds."
            }
        } else {
            $process.WaitForExit()
            $process.Refresh()
            $exitCode = if ($process.HasExited) { [int]$process.ExitCode } else { $null }
            $junit = Read-PytestJUnitResult $junitXml
            if ($null -eq $exitCode) {
                $reason = "pytest exited, but its exit code was unavailable after process completion."
            } elseif ($null -eq $junit) {
                if ($exitCode -ne 0) {
                    $status = 'FAIL'
                    $reason = "pytest exited with code $exitCode and JUnit results were missing or unreadable."
                } else {
                    $reason = "pytest exited with code 0, but JUnit results were missing or unreadable."
                }
            } elseif ($junit.total -le 0) {
                $status = 'FAIL'
                $reason = "pytest collected zero tests according to JUnit results."
            } elseif (($junit.total - $junit.skipped) -le 0) {
                $reason = "pytest JUnit results contain no executed tests (total=$($junit.total), skipped=$($junit.skipped))."
            } elseif ($junit.failures -gt 0 -or $junit.errors -gt 0) {
                $status = 'FAIL'
                $reason = "pytest JUnit results report failures=$($junit.failures), errors=$($junit.errors), skipped=$($junit.skipped) with exit code $exitCode."
            } elseif ($exitCode -eq 0) {
                $status = 'PASS'
            } else {
                $status = 'FAIL'
                $reason = "pytest exited with code $exitCode although JUnit results report no failures or errors."
            }
        }
    } catch {
        $reason = $_.Exception.Message
    }

    $finishedAt = Get-Date
    $results += [pscustomobject]@{
        name = $case.Name
        node_id = $case.NodeId
        status = $status
        exit_code = $exitCode
        started_at = $startedAt.ToString('o')
        finished_at = $finishedAt.ToString('o')
        duration_seconds = [math]::Round(($finishedAt - $startedAt).TotalSeconds, 3)
        timeout_seconds = $TimeoutSeconds
        stdout_log = $stdout
        stderr_log = $stderr
        pytest_temp = $caseTemp
        junit_xml = $junitXml
        junit_total = if ($null -eq $junit) { $null } else { $junit.total }
        junit_failures = if ($null -eq $junit) { $null } else { $junit.failures }
        junit_errors = if ($null -eq $junit) { $null } else { $junit.errors }
        junit_skipped = if ($null -eq $junit) { $null } else { $junit.skipped }
        pytest_target = $pytestTarget
        reason = $reason
    }
}

$summaryJson = Join-Path $runDirectory 'summary.json'
$summaryMarkdown = Join-Path $runDirectory 'summary.md'
[pscustomobject]@{
    run_id = $runId
    repository = $repoRoot
    interpreter = $python
    timeout_seconds = $TimeoutSeconds
    completed_at = (Get-Date).ToString('o')
    results = $results
} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $summaryJson -Encoding utf8

$lines = @(
    '# Phase 3C local test summary',
    '',
    "- Run ID: $runId",
    "- Interpreter: $python",
    "- Per-test timeout: $TimeoutSeconds seconds",
    '',
    '| Test | Status | Exit code | JUnit (total/fail/error/skip) | Duration | Logs |',
    '|---|---|---:|---|---:|---|'
)
foreach ($result in $results) {
    $exit = if ($null -eq $result.exit_code) { 'n/a' } else { [string]$result.exit_code }
    $junit = if ($null -eq $result.junit_total) { 'n/a' } else { "$($result.junit_total)/$($result.junit_failures)/$($result.junit_errors)/$($result.junit_skipped)" }
    $lines += "| $($result.node_id) | $($result.status) | $exit | $junit | $($result.duration_seconds)s | $($result.stdout_log) / $($result.stderr_log) / $($result.junit_xml) |"
    if ($result.reason) { $lines += "| Reason | $($result.reason) |  |  |  |  |" }
}
$lines | Set-Content -LiteralPath $summaryMarkdown -Encoding utf8
} finally {
    $env:PYTHONPATH = $previousPythonPath
}

Write-Host "JSON summary: $summaryJson"
Write-Host "Markdown summary: $summaryMarkdown"
if ($results.status -contains 'FAIL' -or $results.status -contains 'BLOCKED') { exit 1 }
