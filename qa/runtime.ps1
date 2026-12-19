$ErrorActionPreference = 'Stop'
$dir = (Resolve-Path game).Path
$env:HOME = (New-Item -ItemType Directory -Path "$dir/test-profile").FullName
$env:KZ_TEST_PROFILE = $env:HOME
foreach ($phase in 'new','reload') {
    if ($phase -eq 'reload') { $env:KZ_RELOAD = '1' }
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
