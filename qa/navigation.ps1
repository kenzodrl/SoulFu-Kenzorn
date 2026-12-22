# Menus and inventory driven by virtual pads, keyboard and mouse. One profile and one folder for each script.
# The probe injects input at SDL level: this is not evidence of a physical controller.
param([string[]]$Only, [int]$Together = 2)
$ErrorActionPreference = 'Stop'
$game = (Resolve-Path game).Path
$root = (New-Item -ItemType Directory -Force -Path nav).FullName
$scripts = Get-ChildItem "$PSScriptRoot/nav/*.txt" | Where-Object { $_.Name -notlike '_*' }
if ($Only) { $scripts = $scripts | Where-Object { $_.BaseName -in $Only } }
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
    [pscustomobject]@{ Name = $name; Dir = $dir; Process = $p; Limit = (Get-Date).AddMinutes(4) }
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
    Write-Host "== $($run.Name): $(if ($why) { "FAIL, $why" } else { 'ok' })"
    $log | Where-Object { $_ -match '^(PASS|FAIL|got)' } | ForEach-Object { Write-Host "   $_" }
    if ($why) { $script:failures += "$($run.Name): $why" }
}
function Invoke-Scripts($list) {
    $waiting = [Collections.Queue]::new(@($list))
    $running = @()
    while ($waiting.Count -or $running.Count) {
        while ($waiting.Count -and $running.Count -lt $Together) { $running += Start-Script $waiting.Dequeue() }
        Start-Sleep -Milliseconds 300
        foreach ($run in @($running | Where-Object { $_.Process.HasExited -or (Get-Date) -gt $_.Limit })) {
            Complete-Script $run
            $running = @($running | Where-Object { $_.Name -ne $run.Name })
        }
    }
}
$later = @($scripts | Where-Object { (Get-Content $_.FullName -TotalCount 1) -match 'after [\w-]+' })
Invoke-Scripts @($scripts | Where-Object { $_.Name -notin $later.Name })
if ($later.Count) { Invoke-Scripts $later }
if ($failures.Count) { throw ($failures -join '; ') }
