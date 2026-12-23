# Menus and inventory driven by virtual pads, keyboard and mouse. One profile and one folder for each script.
# The probe injects input at SDL level: this is not evidence of a physical controller.
# -Only and -Except take names or patterns: -Only split-* runs the Split Screen scripts alone.
param([string[]]$Only, [string[]]$Except, [int]$Together = 2)
$ErrorActionPreference = 'Stop'
$game = (Resolve-Path game).Path
$root = (New-Item -ItemType Directory -Force -Path nav).FullName
$scripts = Get-ChildItem "$PSScriptRoot/nav/*.txt" | Where-Object { $_.Name -notlike '_*' }
function Test-Name($name, $patterns) { foreach ($pattern in $patterns) { if ($name -like $pattern) { return $true } }; $false }
if ($Only) { $scripts = $scripts | Where-Object { Test-Name $_.BaseName $Only } }
if ($Except) { $scripts = $scripts | Where-Object { !(Test-Name $_.BaseName $Except) } }
if (!$scripts) { throw 'No script to run' }
$play = Get-Content "$PSScriptRoot/nav/_play.txt" -Raw
$two = Get-Content "$PSScriptRoot/nav/_two.txt" -Raw
$three = Get-Content "$PSScriptRoot/nav/_three.txt" -Raw
$four = Get-Content "$PSScriptRoot/nav/_four.txt" -Raw
$failures = @()

function Start-Script($file) {
    $name = $file.BaseName
    $dir = (New-Item -ItemType Directory -Path "$root/$name").FullName
    foreach ($part in 'probe.exe','SDL2.dll','SDL2_net.dll','datafile.sdf','BUILD-COMMIT.txt') { Copy-Item "$game/$part" $dir }
    if ($name -like '*-ids') { Copy-Item "$game/qa-items.sdf" "$dir/datafile.sdf" -Force }
    $text = Get-Content $file.FullName -Raw
    $first = ($text -split "`n")[0]
    if ($first -match 'two players') { $text = $two + "`n" + $text }
    elseif ($first -match 'three players') { $text = $three + "`n" + $text }
    elseif ($first -match 'four players') { $text = $four + "`n" + $text }
    elseif ($first -notmatch 'from boot') { $text = $play + "`n" + $text }
    [IO.File]::WriteAllText("$dir/script.txt", $text.Replace("`r", ''))
    $home_dir = (New-Item -ItemType Directory -Path "$dir/profile").FullName
    if ($first -match 'after ([\w-]+)') { Copy-Item "$root/$($Matches[1])/profile/*" $home_dir -Recurse -Force }
    $env:HOME = $home_dir
    $env:KZ_TEST_PROFILE = $home_dir
    $env:KZ_NAV_SCRIPT = 'script.txt'
    # The same game twice: fixed seed, one tick for each frame.
    $env:KZ_NAV_SEED = if ($first -match 'lockstep') { '1' } else { $null }
    $p = Start-Process -FilePath "$dir/probe.exe" -WorkingDirectory $dir -PassThru -RedirectStandardOutput "$dir/out.log" -RedirectStandardError "$dir/err.log"
    $null = $p.Handle
    [pscustomobject]@{ Name = $name; Dir = $dir; Process = $p; Limit = (Get-Date).AddMinutes($(if ($name -eq 'classes1') { 8 } else { 4 })); Peak = 0 }
}
function Complete-Script($run) {
    $p = $run.Process
    $why = $null
    if (!$p.HasExited) { Stop-Process -Id $p.Id -Force; $why = 'timeout' }
    $p.WaitForExit()
    $log = @(Get-Content "$($run.Dir)/probe.log" -ErrorAction SilentlyContinue)
    if (!$why -and $p.ExitCode -ne 0) { $why = "exit code $($p.ExitCode)" }
    if (!$why -and ($log.Count -eq 0 -or $log[-1] -ne 'COMPLETE')) { $why = 'incomplete' }
    if (!$why -and (Get-Item "$($run.Dir)/err.log").Length) { $why = 'wrote to stderr' }
    # The high item script asks for ids that the registry must refuse, and the game logs each refusal.
    if (!$why -and $run.Name -notlike '*-ids' -and (Select-String -Path "$($run.Dir)/LOGFILE.TXT" -Pattern 'ERROR' -Quiet)) { $why = 'script error in LOGFILE.TXT' }
    Write-Host "== $($run.Name): $(if ($why) { "FAIL, $why" } else { 'ok' }), peak memory $([int]($run.Peak / 1MB)) MB"
    $log | Where-Object { $_ -match '^(PASS|FAIL|got|view \d|window \d)' } | ForEach-Object { Write-Host "   $_" }
    if ($why) {
        $log | Select-Object -Last 15 | ForEach-Object { Write-Host "   | $_" }
        Select-String -Path "$($run.Dir)/LOGFILE.TXT" -Pattern 'ERROR' -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "   | $($_.Line)" }
        $script:failures += "$($run.Name): $why"
    }
}
function Invoke-Scripts($list) {
    $waiting = [Collections.Queue]::new(@($list))
    $running = @()
    while ($waiting.Count -or $running.Count) {
        while ($waiting.Count -and $running.Count -lt $Together) { $running += Start-Script $waiting.Dequeue() }
        Start-Sleep -Milliseconds 300
        foreach ($run in $running) { try { $run.Process.Refresh(); $run.Peak = [Math]::Max($run.Peak, $run.Process.PeakWorkingSet64) } catch { } }
        foreach ($run in @($running | Where-Object { $_.Process.HasExited -or (Get-Date) -gt $_.Limit })) {
            Complete-Script $run
            $running = @($running | Where-Object { $_.Name -ne $run.Name })
        }
    }
}
$later = @($scripts | Where-Object { (Get-Content $_.FullName -TotalCount 1) -match 'after [\w-]+' })
Invoke-Scripts @($scripts | Where-Object { $_.Name -notin $later.Name })
if ($later.Count) { Invoke-Scripts $later }

# One simulation: the same game with one camera and with several must be the same, tick by tick.
function Compare-Game($name, $other, [bool]$same) {
    $a, $b = foreach ($n in $name, $other) { ,@(Get-Content "$root/$n/trace.log" -ErrorAction SilentlyContinue) }
    $limit = [Math]::Min($a.Count, $b.Count)
    $first = 0
    while ($first -lt $limit -and $a[$first] -ceq $b[$first]) { $first++ }
    $equal = $a.Count -eq $b.Count -and $first -eq $limit
    # A trace in which nothing happens would prove nothing.
    $states = @($a | ForEach-Object { ($_ -split ' ', 2)[1] } | Select-Object -Unique).Count
    $why = if ($a.Count -lt 300) { "only $($a.Count) ticks" } elseif ($states -lt 200) { "only $states different states" } elseif ($equal -ne $same) { "equal=$equal" }
    Write-Host "== $name / ${other}: $($a.Count) ticks, $states states, equal=$equal, first difference at line $first : $(if ($why) { "FAIL, $why" } else { 'ok' })"
    if ($why) { $script:failures += "$name / ${other}: $why" }
}
$done = @($scripts.BaseName)
foreach ($heroes in 2, 3, 4) {
    if ("split-same$heroes-shared" -in $done -and "split-same$heroes-split" -in $done) { Compare-Game "split-same$heroes-shared" "split-same$heroes-split" $true }
}
if ('split-same4-extra' -in $done -and 'split-same4-shared' -in $done) { Compare-Game 'split-same4-shared' 'split-same4-extra' $false }
if ($failures.Count) { throw ($failures -join '; ') }
