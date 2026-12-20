$ErrorActionPreference = 'Stop'
$dir = (Resolve-Path game).Path
$env:HOME = (New-Item -ItemType Directory -Path "$dir/test-profile").FullName
$env:KZ_TEST_PROFILE = $env:HOME
$slot = "$dir/test-profile/.soulfu/KZ1-1.DAT"
foreach ($phase in 'new','reload','travel','resume','shop','merchant','gnome','recover','damaged','camera','profile','mixer') {
    if ($phase -eq 'mixer') { $env:SDL_AUDIODRIVER = 'dummy' }
    if ($phase -ne 'new') { $env:KZ_RELOAD = $phase }
    if ($phase -eq 'recover') {
        if ((Get-Item $slot).Length -ne 508008) { throw 'Bad initial save size' }
        [IO.File]::WriteAllBytes($slot, [byte[]](1,2,3))
    }
    if ($phase -eq 'damaged') {
        $backup = [IO.File]::ReadAllBytes("$slot.bak")
        $backup[200] = $backup[200] -bxor 1
        [IO.File]::WriteAllBytes("$slot.bak", $backup)
    }
    $p = Start-Process -FilePath "$dir/probe.exe" -WorkingDirectory $dir -PassThru -RedirectStandardOutput "$dir/$phase-out.log" -RedirectStandardError "$dir/$phase-err.log"
    try {
        if (!$p.WaitForExit(150000)) { throw "$phase timeout" }
        if ($p.ExitCode -ne 0) { throw "$phase failed with exit code $($p.ExitCode)" }
        if ((Get-Content "$dir/probe.log" -Tail 1) -ne 'COMPLETE') { throw "$phase incomplete" }
    } finally {
        if (!$p.HasExited) { Stop-Process -Id $p.Id -Force }
        if (Test-Path "$dir/probe.log") {
            Get-Content "$dir/probe.log"
            Move-Item "$dir/probe.log" "$dir/$phase.log"
        }
        if (Test-Path "$dir/LOGFILE.TXT") { Move-Item "$dir/LOGFILE.TXT" "$dir/$phase-engine.log" }
    }
}
$config = [IO.File]::ReadAllBytes("$dir/test-profile/.soulfu/CONFIG.DAT")
foreach ($player in 0..3) {
    $offset = 280 + 32*$player
    if ($player -gt 0 -and $config[($offset-6)] -ne 0) { throw "Unbound action changed at $player" }
    $want = if ($player -eq 1) { '25,28,22,27' } else { '25,28,24,27' }
    if (($config[$offset..($offset+3)] -join ',') -ne $want) { throw "Saved camera mismatch at $player" }
}
Write-Host "PASS saved custom P2 camera and independent P1, P3, P4 defaults on disk"
$reference = (Get-FileHash "$dir/reference.bmp").Hash
$pilot = (Get-FileHash "$dir/pilot.bmp").Hash
if ($reference -eq $pilot) { throw 'No pixel change detected in town pilot' }
Write-Host "PASS distinct reference and pilot captures"
