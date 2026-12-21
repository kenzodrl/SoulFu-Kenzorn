$ErrorActionPreference = 'Stop'
$dir = (Resolve-Path game).Path
$env:HOME = (New-Item -ItemType Directory -Path "$dir/save-fixture-profile").FullName
$env:KZ_TEST_PROFILE = $env:HOME
$env:KZ_PRIEST_SAVE = '1'
$expected = 'slot=2 class=2 level=10 int=50 mana=6 rites=63'
foreach ($phase in @('create','load')) {
    if ($phase -eq 'load') { $env:KZ_RELOAD = 'priest-fixture' }
    else { Remove-Item Env:KZ_RELOAD -ErrorAction SilentlyContinue }
    $proc = Start-Process -FilePath "$dir/probe.exe" -WorkingDirectory $dir -PassThru -RedirectStandardOutput "$dir/$phase-out.log" -RedirectStandardError "$dir/$phase-err.log"
    try {
        if (!$proc.WaitForExit(120000)) { throw "$phase timeout" }
        if ($proc.ExitCode -ne 0) { throw "$phase failed $($proc.ExitCode)" }
        $prefix = if ($phase -eq 'create') { 'PRIEST_SAVE' } else { 'PRIEST_RELOAD' }
        if (!(Select-String -Path "$dir/probe.log" -Pattern "^$prefix $expected$" -Quiet)) { throw "Missing $phase stats" }
        if ((Get-Content "$dir/probe.log" -Tail 1) -ne 'COMPLETE') { throw "Incomplete $phase" }
    } finally {
        if (!$proc.HasExited) { Stop-Process -Id $proc.Id -Force }
        if (Test-Path "$dir/probe.log") { Get-Content "$dir/probe.log" }
        if (Test-Path "$dir/$phase-err.log") { Get-Content "$dir/$phase-err.log" }
    }
}
$save = "$env:HOME/.soulfu/KZ1-2.DAT"
if ((Get-Item $save).Length -ne 508008) { throw "Incorrect save size" }
if (Test-Path "$env:HOME/.soulfu/KZ1-1.DAT") { throw "Slot 1 was unexpectedly written" }
New-Item -ItemType Directory -Path save-output | Out-Null
Copy-Item $save save-output/KZ1-2.DAT
Get-FileHash save-output/KZ1-2.DAT -Algorithm SHA256
