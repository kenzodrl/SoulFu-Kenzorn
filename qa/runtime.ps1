param([switch]$MotionOnly, [switch]$ProgressionOnly, [switch]$ClassFocusOnly, [switch]$GnomeFocusOnly)
$ErrorActionPreference = 'Stop'
$dir = (Resolve-Path game).Path
if (@($MotionOnly.IsPresent, $ProgressionOnly.IsPresent, $ClassFocusOnly.IsPresent, $GnomeFocusOnly.IsPresent).Where({$_}).Count -gt 1) { throw "Choose only one QA mode" }
if ($MotionOnly -or $ProgressionOnly -or $ClassFocusOnly -or $GnomeFocusOnly) {
    $destination = Join-Path $PWD $(if ($MotionOnly) { 'combat' } elseif ($ProgressionOnly) { 'progression' } elseif ($ClassFocusOnly) { 'class-focus' } else { 'gnome-focus' })
    Copy-Item -Path $dir -Destination $destination -Recurse
    $dir = $destination
}
$env:HOME = (New-Item -ItemType Directory -Path "$dir/test-profile").FullName
$env:KZ_TEST_PROFILE = $env:HOME
$slot = "$dir/test-profile/.soulfu/KZ1-1.DAT"
$phases = @('new','abyss','retreat','rematch','cleared','field','travel','wheel','workshop','gallery','reload','resume','shop','merchant','gnome','recover','damaged','camera','profile','mixer')
if ($MotionOnly) { $phases = @('new','utility','motion') }
if ($ProgressionOnly) { $phases = @('new','progress1','progress5','progress10') }
if ($ClassFocusOnly) { $phases = @('new','progress10','lategear','duoroles','wheel') }
if ($GnomeFocusOnly) { $phases = @('new','gnomearmor','gnomepack','gnome35armor','gnome35pack','workshop','wheel') }
foreach ($phase in $phases) {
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
if ($GnomeFocusOnly) {
    foreach ($phase in 'gnomearmor','gnomepack','gnome35armor','gnome35pack') {
        if ((Get-Item "$dir/$phase-err.log").Length) { throw "$phase wrote to stderr" }
        $mode = if ($phase -match '35') { 4 } else { 3 }
        if (!(Select-String -Path "$dir/$phase.log" -Pattern "^PASS focused mode=$mode trials=9 " -Quiet)) { throw "Missing $phase evidence" }
    }
    if (!(Select-String -Path "$dir/workshop.log" -Pattern '^PASS Sniper single target, Bazooka splash, owner and ally safety, cost and dry fire' -Quiet)) { throw 'Workshop damage and safety proof missing' }
    if (!(Select-String -Path "$dir/wheel.log" -Pattern '^PASS one press wheel-quick-refill closed on release rig=2 ammo=7/0' -Quiet)) { throw 'Quick-refill proof missing' }
    return
}
if ($ClassFocusOnly) {
    foreach ($phase in $phases) {
        if ((Get-Item "$dir/$phase-err.log").Length) { throw "$phase wrote to stderr" }
    }
    if (!(Select-String -Path "$dir/wheel.log" -Pattern '^PASS one press wheel-quick-refill closed on release rig=2 ammo=7/0' -Quiet)) {
        throw 'Gnome quick-refill evidence missing'
    }
    return
}
if ($ProgressionOnly) {
    foreach ($tier in 1,5,10) {
        $phase = "progress$tier"
        if (!(Select-String -Path "$dir/$phase.log" -Pattern "^PASS progression level=$tier trials=48 " -Quiet)) {
            throw "Missing progression evidence for level $tier"
        }
        if ((Get-Item "$dir/$phase-err.log").Length) { throw "$phase wrote to stderr" }
    }
    return
}
if ($MotionOnly) {
    foreach ($pattern in '^PASS pickup limits','^COLLECTOR coins=10 hp=20/20 potion=1 ammo=1','^PASS Guardian edge bash fire') {
        if (!(Select-String -Path "$dir/utility.log" -Pattern $pattern -Quiet)) { throw "Missing $pattern" }
    }
    if ((Get-Item "$dir/utility-err.log").Length) { throw "Utility test wrote to stderr" }
    $rows = @(Select-String -Path "$dir/motion.log" -Pattern '^MOTION ')
    if ($rows.Count -ne 195) { throw "Incorrect motion sample count" }
    foreach ($layout in 'solo','group','dragon') {
        if (@($rows | Where-Object { $_.Line -match "^MOTION layout=$layout " }).Count -ne 65) { throw "Bad $layout sample" }
    }
    if ((Get-Item "$dir/motion-err.log").Length) { throw "Motion wrote to stderr" }
    Write-Host "PASS movement, company and retaliation"
    return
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

# Cross-check the evidence from this exact run before accepting the package.
$proof = [ordered]@{
    version = (Get-Content "$dir/VERSION" -Raw).Trim()
    commit = (Get-Content "$dir/BUILD-COMMIT.txt" -Raw).Trim()
    execution = 'Windows Server 2022, instrumented executable, scripted input and SDL dummy audio'
    checks = [ordered]@{}
    pending = @('Physical controls and co-op', 'Listening test', 'Campaign and class playtests', 'Manual Windows 11 coverage')
}
function Assert-GameEvidence([string]$phase, [string]$pattern, [int]$count = 1) {
    $found = @(Select-String -Path "$dir/$phase.log" -Pattern $pattern)
    if ($found.Count -ne $count) { throw "Expected $count in $phase for $pattern, found $($found.Count)" }
    $proof.checks["$phase $pattern"] = $found.Count
}
Assert-GameEvidence new '^PASS verified previous save in backup'
Assert-GameEvidence reload '^PASS 5 books'
Assert-GameEvidence reload '^PASS rendered (GUIDE|SPELLS) late chapter' 2
Assert-GameEvidence travel '^PASS 40 Gonne reload'
Assert-GameEvidence travel '^PASS wooden door key check'
Assert-GameEvidence travel '^PASS town round trip'
Assert-GameEvidence travel '^PASS return spawned on town side'
Assert-GameEvidence travel '^PASS level 5 exploration'
Assert-GameEvidence travel '^PASS chest XP paid once'
Assert-GameEvidence merchant '^PASS request XP once'
foreach ($class in 'Soldier','Wizard','Healer','Gnome','Elf','Mystic','Dwarf','Hubbin') {
    Assert-GameEvidence travel "^HIT $class actual="
    Assert-GameEvidence travel "^PASS $class damage, progression 1-10, zero required badges, 45 points and cap"
}
Assert-GameEvidence resume '^PASS area save restored room'
Assert-GameEvidence shop '^PASS both pet shop rows'
Assert-GameEvidence merchant '^PASS armor comparison from bag and shop'
foreach ($frame in 'armor-bag','armor-shop') {
    if ((Get-Item "$dir/$frame.bmp").Length -lt 1024) { throw "Missing $frame" }
}
Assert-GameEvidence merchant '^PASS WSTATUS full bag'
Assert-GameEvidence merchant '^PASS shop explains full bag, low funds and wallet limit'
Assert-GameEvidence merchant '^PASS (Mira request|Bram level gate|town request state after reload)' 3
Assert-GameEvidence gallery '^PASS capture ' 10
Assert-GameEvidence gallery '^PASS reverse ' 10
Assert-GameEvidence gnome '^PASS boarding by collision with correct saddle'
foreach ($view in 'collector','dowser','sights','smith','guardian','crown','siege','recon','skiff','boar') {
    foreach ($suffix in '', '-alt') {
        if ((Get-Item "$dir/forge-${view}${suffix}.bmp").Length -lt 1024) { throw "Missing $view$suffix" }
    }
}
Assert-GameEvidence gallery '^PASS gallery attachments'
Assert-GameEvidence field '^FIELD target=' 78
Assert-GameEvidence field '^PASS field sample'
Assert-GameEvidence field '^PASS two SDL wheels'
foreach ($frame in 'coop-both','coop-one','coop-done') {
    if ((Get-Item "$dir/$frame.bmp").Length -lt 1024) { throw "Missing $frame" }
}
Assert-GameEvidence abyss '^PASS door contacts keys=[1-9][0-9]* switches=[0-9]+ shutters=[1-9][0-9]* bypasses=0$'
Assert-GameEvidence abyss '^PASS route edges=[0-9]+ supplied_opens=0 levels=ff '
foreach ($phase in 'retreat','rematch') {
    Assert-GameEvidence $phase '^PASS route edges=[0-9]+ supplied_opens=0 levels=ff ' 2
    Assert-GameEvidence $phase '^PASS door contacts .* bypasses=0$' 2
}
Assert-GameEvidence retreat '^PASS town save phase=retreat mask=1 '
Assert-GameEvidence rematch '^PASS town reload from slot two'
Assert-GameEvidence rematch '^PASS surviving dragon in slot 8'
Assert-GameEvidence rematch '^PASS town save phase=rematch mask=3 '
Assert-GameEvidence cleared '^PASS town reload from slot two'
Assert-GameEvidence cleared '^PASS route edges=[0-9]+ supplied_opens=0 levels=ff '
Assert-GameEvidence cleared '^PASS both defeats survived a second town reload, gate open'
foreach ($image in 'partial-town','rematch','victory-town','cleared') {
    if ((Get-Item "$dir/$image.bmp").Length -lt 1024) { throw "Missing $image" }
}
foreach ($phase in 'abyss','retreat') {
    Assert-GameEvidence $phase '^KEYSHOP start=0 plan=[1-9][0-9]* fixture_coins_collected=[1-9][0-9]* bought=[1-9][0-9]* refused_at_zero=1
    Assert-GameEvidence $phase '^PASS paid for route keys before departure'
    Assert-GameEvidence $phase '^PASS walked out of shop with HUD clear and keys retained'
}
Assert-GameEvidence damaged '^KEYPATH seed=' 33
if ((Get-FileHash "$dir/stone-before.bmp").Hash -eq (Get-FileHash "$dir/stone-after.bmp").Hash) {
    throw "Abyss lighting did not affect the room"
}
Assert-GameEvidence abyss '^PASS two native dragons'
Assert-GameEvidence abyss '^PASS Abyss route complete'
foreach ($frame in 'abyss-entry','abyss-duel','abyss-one','abyss-victory','abyss-return') {
    if ((Get-Item "$dir/$frame.bmp").Length -lt 1024) { throw "Missing $frame" }
}
Assert-GameEvidence wheel '^PASS one press ' 10
Assert-GameEvidence wheel '^PASS one press wheel-quick-refill closed on release rig=2 ammo=7/0'
Assert-GameEvidence wheel '^PASS one press wheel-half closed on release rig=0'
Assert-GameEvidence wheel '^PASS one press wheel-tap(-neutral)? closed on release rig=2' 2
Assert-GameEvidence wheel '^PASS wheel movement restored'
foreach ($frame in 'wheel-neutral','wheel-locked','workshop','wheel-sniper','wheel-mouse','wheel-keys','wheel-half','wheel-quick-refill','wheel-exit') {
    if ((Get-Item "$dir/$frame.bmp").Length -lt 1024) { throw "Missing $frame" }
}
Assert-GameEvidence workshop '^PASS workshop gates'
Assert-GameEvidence workshop '^PASS rig effects'
Assert-GameEvidence workshop '^PASS separate reserves'
Assert-GameEvidence workshop '^MODEL KZ(SNIPER|BAZOOK) equipped=1' 2
Assert-GameEvidence workshop '^PASS scanner chest'
Assert-GameEvidence workshop '^PASS Sniper single target'
Assert-GameEvidence workshop '^ARMOR edge=' 4
Assert-GameEvidence gnome '^GNOME level=[0-9]+ int=30 .*d20=7'
Assert-GameEvidence gnome '^PASS mounted Copter gained altitude'
Assert-GameEvidence recover '^PASS Tinker Copter threshold'
Assert-GameEvidence recover '^PASS restored name, class, HP and HUD'
Assert-GameEvidence damaged '^PASS invalid save cannot enter game'
Assert-GameEvidence damaged '^PASS single twin arena'
Assert-GameEvidence damaged '^PASS 32 generated maps'
Assert-GameEvidence damaged '^PALETTE mask=ff' 33
foreach ($index in 1..4) { Assert-GameEvidence camera "^PASS P$index SDL right stick" }
Assert-GameEvidence camera '^PASS manual remaps'
Assert-GameEvidence profile '^PASS saved custom P2 controls'
Assert-GameEvidence mixer '^MIX .* nonzero=[1-9]' 17
Assert-GameEvidence mixer '^PASS smooth limiter'
Assert-GameEvidence mixer '^PASS 17 score starts'
foreach ($name in 'sniper','bazooka','workshop','collector','scanner','gnome-guide','spell-costs','general','merchant','flight','controls','remap') {
    if ((Get-Item "$dir/$name.bmp").Length -lt 1024) { throw "Missing capture $name" }
}
if ($proof.commit -ne $env:GITHUB_SHA) { throw 'Regression package commit mismatch' }
$proof | ConvertTo-Json -Depth 4 | Set-Content "$dir/integrated.json" -Encoding utf8
Write-Host "PASS integrated evidence checks $($proof.checks.Count)"

    Assert-GameEvidence $phase '^PASS collect then buy: started at zero; native coin pickups=[1-9][0-9]*; keys=[1-9][0-9]*; wallet=0
    Assert-GameEvidence $phase '^PASS paid for route keys before departure'
    Assert-GameEvidence $phase '^PASS walked out of shop with HUD clear and keys retained'
}
Assert-GameEvidence damaged '^KEYPATH seed=' 33
if ((Get-FileHash "$dir/stone-before.bmp").Hash -eq (Get-FileHash "$dir/stone-after.bmp").Hash) {
    throw "Abyss lighting did not affect the room"
}
Assert-GameEvidence abyss '^PASS two native dragons'
Assert-GameEvidence abyss '^PASS Abyss route complete'
foreach ($frame in 'abyss-entry','abyss-duel','abyss-one','abyss-victory','abyss-return') {
    if ((Get-Item "$dir/$frame.bmp").Length -lt 1024) { throw "Missing $frame" }
}
Assert-GameEvidence wheel '^PASS one press ' 10
Assert-GameEvidence wheel '^PASS one press wheel-quick-refill closed on release rig=2 ammo=7/0'
Assert-GameEvidence wheel '^PASS one press wheel-half closed on release rig=0'
Assert-GameEvidence wheel '^PASS one press wheel-tap(-neutral)? closed on release rig=2' 2
Assert-GameEvidence wheel '^PASS wheel movement restored'
foreach ($frame in 'wheel-neutral','wheel-locked','workshop','wheel-sniper','wheel-mouse','wheel-keys','wheel-half','wheel-quick-refill','wheel-exit') {
    if ((Get-Item "$dir/$frame.bmp").Length -lt 1024) { throw "Missing $frame" }
}
Assert-GameEvidence workshop '^PASS workshop gates'
Assert-GameEvidence workshop '^PASS rig effects'
Assert-GameEvidence workshop '^PASS separate reserves'
Assert-GameEvidence workshop '^MODEL KZ(SNIPER|BAZOOK) equipped=1' 2
Assert-GameEvidence workshop '^PASS scanner chest'
Assert-GameEvidence workshop '^PASS Sniper single target'
Assert-GameEvidence workshop '^ARMOR edge=' 4
Assert-GameEvidence gnome '^GNOME level=[0-9]+ int=30 .*d20=7'
Assert-GameEvidence gnome '^PASS mounted Copter gained altitude'
Assert-GameEvidence recover '^PASS Tinker Copter threshold'
Assert-GameEvidence recover '^PASS restored name, class, HP and HUD'
Assert-GameEvidence damaged '^PASS invalid save cannot enter game'
Assert-GameEvidence damaged '^PASS single twin arena'
Assert-GameEvidence damaged '^PASS 32 generated maps'
Assert-GameEvidence damaged '^PALETTE mask=ff' 33
foreach ($index in 1..4) { Assert-GameEvidence camera "^PASS P$index SDL right stick" }
Assert-GameEvidence camera '^PASS manual remaps'
Assert-GameEvidence profile '^PASS saved custom P2 controls'
Assert-GameEvidence mixer '^MIX .* nonzero=[1-9]' 17
Assert-GameEvidence mixer '^PASS smooth limiter'
Assert-GameEvidence mixer '^PASS 17 score starts'
foreach ($name in 'sniper','bazooka','workshop','collector','scanner','gnome-guide','spell-costs','general','merchant','flight','controls','remap') {
    if ((Get-Item "$dir/$name.bmp").Length -lt 1024) { throw "Missing capture $name" }
}
if ($proof.commit -ne $env:GITHUB_SHA) { throw 'Regression package commit mismatch' }
$proof | ConvertTo-Json -Depth 4 | Set-Content "$dir/integrated.json" -Encoding utf8
Write-Host "PASS integrated evidence checks $($proof.checks.Count)"

    Assert-GameEvidence $phase '^PASS paid for route keys before departure'
    Assert-GameEvidence $phase '^PASS walked out of shop with HUD clear and keys retained'
}
Assert-GameEvidence damaged '^KEYPATH seed=' 33
if ((Get-FileHash "$dir/stone-before.bmp").Hash -eq (Get-FileHash "$dir/stone-after.bmp").Hash) {
    throw "Abyss lighting did not affect the room"
}
Assert-GameEvidence abyss '^PASS two native dragons'
Assert-GameEvidence abyss '^PASS Abyss route complete'
foreach ($frame in 'abyss-entry','abyss-duel','abyss-one','abyss-victory','abyss-return') {
    if ((Get-Item "$dir/$frame.bmp").Length -lt 1024) { throw "Missing $frame" }
}
Assert-GameEvidence wheel '^PASS one press ' 10
Assert-GameEvidence wheel '^PASS one press wheel-quick-refill closed on release rig=2 ammo=7/0'
Assert-GameEvidence wheel '^PASS one press wheel-half closed on release rig=0'
Assert-GameEvidence wheel '^PASS one press wheel-tap(-neutral)? closed on release rig=2' 2
Assert-GameEvidence wheel '^PASS wheel movement restored'
foreach ($frame in 'wheel-neutral','wheel-locked','workshop','wheel-sniper','wheel-mouse','wheel-keys','wheel-half','wheel-quick-refill','wheel-exit') {
    if ((Get-Item "$dir/$frame.bmp").Length -lt 1024) { throw "Missing $frame" }
}
Assert-GameEvidence workshop '^PASS workshop gates'
Assert-GameEvidence workshop '^PASS rig effects'
Assert-GameEvidence workshop '^PASS separate reserves'
Assert-GameEvidence workshop '^MODEL KZ(SNIPER|BAZOOK) equipped=1' 2
Assert-GameEvidence workshop '^PASS scanner chest'
Assert-GameEvidence workshop '^PASS Sniper single target'
Assert-GameEvidence workshop '^ARMOR edge=' 4
Assert-GameEvidence gnome '^GNOME level=[0-9]+ int=30 .*d20=7'
Assert-GameEvidence gnome '^PASS mounted Copter gained altitude'
Assert-GameEvidence recover '^PASS Tinker Copter threshold'
Assert-GameEvidence recover '^PASS restored name, class, HP and HUD'
Assert-GameEvidence damaged '^PASS invalid save cannot enter game'
Assert-GameEvidence damaged '^PASS single twin arena'
Assert-GameEvidence damaged '^PASS 32 generated maps'
Assert-GameEvidence damaged '^PALETTE mask=ff' 33
foreach ($index in 1..4) { Assert-GameEvidence camera "^PASS P$index SDL right stick" }
Assert-GameEvidence camera '^PASS manual remaps'
Assert-GameEvidence profile '^PASS saved custom P2 controls'
Assert-GameEvidence mixer '^MIX .* nonzero=[1-9]' 17
Assert-GameEvidence mixer '^PASS smooth limiter'
Assert-GameEvidence mixer '^PASS 17 score starts'
foreach ($name in 'sniper','bazooka','workshop','collector','scanner','gnome-guide','spell-costs','general','merchant','flight','controls','remap') {
    if ((Get-Item "$dir/$name.bmp").Length -lt 1024) { throw "Missing capture $name" }
}
if ($proof.commit -ne $env:GITHUB_SHA) { throw 'Regression package commit mismatch' }
$proof | ConvertTo-Json -Depth 4 | Set-Content "$dir/integrated.json" -Encoding utf8
Write-Host "PASS integrated evidence checks $($proof.checks.Count)"
