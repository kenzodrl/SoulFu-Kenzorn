param([switch]$EndgameOnly, [switch]$MotionOnly, [switch]$ProgressionOnly, [switch]$ClassFocusOnly, [switch]$GnomeFocusOnly, [switch]$PriestFocusOnly, [switch]$PriestBalanceOnly, [switch]$DruidFocusOnly, [switch]$ItemFocusOnly)
$ErrorActionPreference = 'Stop'
$dir = (Resolve-Path game).Path
if (@($EndgameOnly.IsPresent, $MotionOnly.IsPresent, $ProgressionOnly.IsPresent, $ClassFocusOnly.IsPresent, $GnomeFocusOnly.IsPresent, $PriestFocusOnly.IsPresent, $PriestBalanceOnly.IsPresent, $DruidFocusOnly.IsPresent, $ItemFocusOnly.IsPresent).Where({$_}).Count -gt 1) { throw "Choose only one QA mode" }
if ($EndgameOnly -or $MotionOnly -or $ProgressionOnly -or $ClassFocusOnly -or $GnomeFocusOnly -or $PriestFocusOnly -or $PriestBalanceOnly -or $DruidFocusOnly -or $ItemFocusOnly) {
    $destination = Join-Path $PWD $(if ($EndgameOnly) { 'endgame' } elseif ($ItemFocusOnly) { 'item-focus' } elseif ($DruidFocusOnly) { 'druid' } elseif ($PriestBalanceOnly) { 'priest-balance' } elseif ($PriestFocusOnly) { 'priest-focus' } elseif ($MotionOnly) { 'combat' } elseif ($ProgressionOnly) { 'progression' } elseif ($ClassFocusOnly) { 'class-focus' } else { 'gnome-focus' })
    Copy-Item -Path $dir -Destination $destination -Recurse
    $dir = $destination
}
$env:HOME = (New-Item -ItemType Directory -Path "$dir/test-profile").FullName
$env:KZ_TEST_PROFILE = $env:HOME
$slot = "$dir/test-profile/.soulfu/KZ1-1.DAT"
$phases = @('new','abyss','retreat','rematch','cleared','field','travel','wheel','workshop','gallery','reload','resume','shop','wizard-mana','merchant','elf-tame','priest','gnome','recover','damaged','camera','profile','mixer')
if ($EndgameOnly) { $phases = @('new','endgame0','endgame1','endgame2','endgame3','endgame4','endgame5') }
if ($MotionOnly) { $phases = @('new','utility','motion') }
if ($ProgressionOnly) { $phases = @('new','progress1','progress5','progress10') }
if ($ClassFocusOnly) { $phases = @('new','progress10','lategear','duoroles','wheel') }
if ($PriestFocusOnly) { $phases = @('new','priest') }
if ($PriestBalanceOnly) { $phases = @('new','priest-bal1','priest-bal10') }
if ($GnomeFocusOnly) { $phases = @('new','gnomearmor','gnomepack','gnome35armor','gnome35pack','workshop','wheel') }
if ($DruidFocusOnly) { $phases = @('new-druid','load-druid') }
if ($ItemFocusOnly) {
    # QA items above ID 255 live in their own data file. The last phase opens
    # the same save with the shipped data, which must refuse it.
    $phases = @('new','items','items-load','items-unknown')
    Copy-Item "$dir/datafile.sdf" "$dir/shipped.sdf"
    Copy-Item "$dir/qa-items.sdf" "$dir/datafile.sdf" -Force
}
$independentFailures = @()
foreach ($phase in $phases) {
    if ($phase -eq 'mixer') { $env:SDL_AUDIODRIVER = 'dummy' }
    if ($phase -ne 'new') { $env:KZ_RELOAD = $phase }
    if ($phase -eq 'recover') {
        if ((Get-Item $slot).Length -ne 511208) { throw 'Bad initial save size' }
        [IO.File]::WriteAllBytes($slot, [byte[]](1,2,3))
    }
    if ($phase -eq 'damaged') {
        $backup = [IO.File]::ReadAllBytes("$slot.bak")
        $backup[200] = $backup[200] -bxor 1
        [IO.File]::WriteAllBytes("$slot.bak", $backup)
    }
    if ($phase -eq 'items-unknown') { Copy-Item "$dir/shipped.sdf" "$dir/datafile.sdf" -Force }
    $p = Start-Process -FilePath "$dir/probe.exe" -WorkingDirectory $dir -PassThru -RedirectStandardOutput "$dir/$phase-out.log" -RedirectStandardError "$dir/$phase-err.log"
    try {
        if (!$p.WaitForExit($(if ($EndgameOnly) {240000} else {150000}))) { throw "$phase timeout" }
        if ($p.ExitCode -ne 0) { throw "$phase failed with exit code $($p.ExitCode)" }
        if ((Get-Content "$dir/probe.log" -Tail 1) -ne 'COMPLETE') { throw "$phase incomplete" }
    } catch {
        if ($phase -notin @('wizard-mana','merchant') -or $MotionOnly -or $ProgressionOnly -or $ClassFocusOnly -or $GnomeFocusOnly) { throw }
        $independentFailures += $_.Exception.Message
    } finally {
        if (!$p.HasExited) { Stop-Process -Id $p.Id -Force }
        if (Test-Path "$dir/probe.log") {
            Get-Content "$dir/probe.log"
            Move-Item "$dir/probe.log" "$dir/$phase.log"
        }
        if (Test-Path "$dir/LOGFILE.TXT") { Move-Item "$dir/LOGFILE.TXT" "$dir/$phase-engine.log" }
    }
    if ($phase -eq 'merchant' -and $independentFailures.Count) {
        throw ($independentFailures -join '; ')
    }
}
if ($EndgameOnly) {
    foreach ($i in 0..5) {
        $log = "$dir/endgame$i.log"
        if (@(Select-String -Path $log -Pattern '^ENDGAME ').Count -ne 10) { throw "Wrong trial count endgame$i" }
        if (!(Select-String -Path $log -Pattern '^PASS endgame layout=.* trials=10' -Quiet)) { throw "Missing endgame run $i" }
        if ((Get-Item "$dir/endgame$i-err.log").Length) { throw "Endgame wrote stderr $i" }
    }
    return
}
if ($ItemFocusOnly) {
    $evidence = @{
        'items' = @('item registry: IDs 0-255 unchanged','item properties: assign','high items equip, swap and return','high armor and shield: comparator','bag full of 256 and 4094','high items run their own use','high items buy and sell','high items drop, wait on the floor','high items survive leaving town','random loot: all 4096 seeds at every level','random loot above 255: families keep the odds','random items above 255 come out of a real chest','orbs on new equipment: Enchant, Flame and Ice Brand','disenchant returns twin mana','orbs on items 0-255 match v0\.36\.0','Levitate flies new family weapons','random item editor steps','room box items: 146 shipped rooms unchanged','v0\.36\.0 save opens with items 0-255 intact','high items save and load in slot 6')
        'items-load' = @('after a restart both heroes keep every high item')
        'items-unknown' = @('save with unregistered items refused')
    }
    foreach ($phase in $evidence.Keys) {
        foreach ($pattern in $evidence[$phase]) {
            if (!(Select-String -Path "$dir/$phase.log" -Pattern "^PASS $pattern" -Quiet)) { throw "Missing item evidence: $pattern" }
        }
        if ((Get-Item "$dir/$phase-err.log").Length) { throw "$phase wrote to stderr" }
    }
    return
}
if ($DruidFocusOnly) {
    if (!(Select-String -Path "$dir/new-druid.log" -Pattern '^PASS ninth class started' -Quiet)) { throw 'Missing ninth-class spawn' }
    if (!(Select-String -Path "$dir/new-druid.log" -Pattern '^PASS Wildshape Wuff and Tranch rigs' -Quiet)) { throw 'Missing Wildshape evidence' }
    if (!(Select-String -Path "$dir/new-druid.log" -Pattern '^PASS Wildshape motion:' -Quiet)) { throw 'Missing new Wildshape movement evidence' }
    if (!(Select-String -Path "$dir/new-druid.log" -Pattern '^PASS Wildshape web' -Quiet)) { throw 'Missing new Wildshape web evidence' }
    foreach ($form in @(3,1,2,4,5)) {
        if (!(Select-String -Path "$dir/new-druid.log" -Pattern "^PASS Wildshape live landing form=${form}:" -Quiet)) { throw "Missing live landing evidence for form $form" }
    }
    foreach ($form in @(4,5)) {
        if (!(Select-String -Path "$dir/new-druid.log" -Pattern "^PASS Wildshape late form=$form requires" -Quiet)) { throw "Missing late form gate $form" }
        if (!(Select-String -Path "$dir/new-druid.log" -Pattern "^PASS Wildshape late form=$form attack" -Quiet)) { throw "Missing late form attack $form" }
        if (!(Select-String -Path "$dir/new-druid.log" -Pattern "^PASS Wildshape flight form=$form hover" -Quiet)) { throw "Missing controlled flight evidence $form" }
    }
    if (!(Select-String -Path "$dir/new-druid.log" -Pattern '^PASS Wildshape high armor:' -Quiet)) { throw 'Missing high armor Druid evidence' }
    if (!(Select-String -Path "$dir/new-druid.log" -Pattern '^PASS Wildshape direct transitions' -Quiet)) { throw 'Missing direct transformation evidence' }
    if (!(Select-String -Path "$dir/load-druid.log" -Pattern '^PASS ninth class survived' -Quiet)) { throw 'Missing Druid reload' }
    return
}
if ($PriestBalanceOnly) {
    foreach ($tier in @(1,10)) {
        $phase = "priest-bal$tier"
        if (!(Select-String -Path "$dir/$phase.log" -Pattern "^PASS measured Priest tier=$tier trials=30 casts=" -Quiet)) { throw "Missing matched Priest results for $tier" }
        if ((Get-Item "$dir/$phase-err.log").Length) { throw "$phase wrote to stderr" }
    }
    return
}
if ($PriestFocusOnly) {
    foreach ($pattern in '^PASS Priest self Bless boosts physical attacks','^PASS Priest wheel frame, focus, six glyphs','^PASS Priest Ward blue and Bless gold orbit markers','^PASS Priest spherical billboards','^PASS Bow native impacts','^PASS Priest wheel uses original Pray pose','^PASS Priest Rites native inventory glyph','^PASS Priest legacy Kiss removed','^PASS Priest simultaneous remapped wheels','^PASS Priest Holy Bolt hostile-only and Sanctuary shared heal','^PASS Priest holy damage defeats undead bash immunity','^PASS Priest support gestures, Ward absorption, Cleanse and late-game Consecration','^PASS Wizard and Mystic legacy Fireball unchanged') {
        if (!(Select-String -Path "$dir/priest.log" -Pattern $pattern -Quiet)) { throw "Missing priest evidence $pattern" }
    }
    if ((Get-Item "$dir/priest-err.log").Length) { throw 'Priest wrote to stderr' }
    return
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
    if (!(Select-String -Path "$dir/utility.log" -Pattern '^PASS STR weapons:' -Quiet)) { throw "Missing STR gesture evidence" }
    if (!(Select-String -Path "$dir/utility.log" -Pattern '^PASS throw feedback:' -Quiet)) { throw "Missing throw feedback evidence" }
    if (!(Select-String -Path "$dir/utility.log" -Pattern '^PASS throw trajectory:' -Quiet)) { throw "Missing throw trajectory evidence" }
    if (!(Select-String -Path "$dir/motion.log" -Pattern '^PASS 40 live strength ranged trials' -Quiet)) { throw "Missing STR live combat evidence" }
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
Assert-GameEvidence new '^PASS highscore all 100 insert/delete positions, duplicate ranking, invalid indices, short config and untouched guards'
Assert-GameEvidence new '^PASS eight authored town residents, neutral and protected, bounded routines [2-5]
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
Assert-GameEvidence merchant '^PASS weapon comparison through bag and shop'
Assert-GameEvidence merchant '^PASS ranged comparison:'
Assert-GameEvidence merchant '^PASS Wildwood preview:'
Assert-GameEvidence elf-tame '^PASS Elf Tame live:'
Assert-GameEvidence elf-tame '^PASS Elf cursor:'
Assert-GameEvidence elf-tame '^PASS Elf Tame party:'
Assert-GameEvidence elf-tame '^PASS Elf bows:'
Assert-GameEvidence elf-tame '^PASS Elf Tame targets:'
Assert-GameEvidence wizard-mana '^PASS Wizard mana timer:'
Assert-GameEvidence wizard-mana '^PASS town respawn restores full mana'
Assert-GameEvidence priest '^PASS Priest wheel frame, focus, six glyphs'
Assert-GameEvidence priest '^PASS Priest cursor:'
Assert-GameEvidence priest '^PASS Priest independent aim cursors'
Assert-GameEvidence priest '^PASS Priest Ward blue and Bless gold orbit markers'
Assert-GameEvidence priest '^PASS Priest spherical billboards'
Assert-GameEvidence priest '^PASS Bow native impacts'
Assert-GameEvidence priest '^PASS Priest spawns with support attributes'
Assert-GameEvidence priest '^PASS Wizard and Mystic legacy Fireball unchanged'
Assert-GameEvidence priest '^PASS Priest simultaneous remapped wheels'
Assert-GameEvidence priest '^PASS Priest Holy Bolt hostile-only and Sanctuary shared heal'
Assert-GameEvidence priest '^PASS Priest holy damage defeats undead bash immunity'
Assert-GameEvidence priest '^PASS Priest support gestures, Ward absorption, Cleanse and late-game Consecration'
foreach ($frame in 'armor-bag','armor-shop','armor-empty','weapon-bag','weapon-shop') {
    if ((Get-Item "$dir/$frame.bmp").Length -lt 1024) { throw "Missing $frame" }
}
Assert-GameEvidence merchant '^PASS WSTATUS full bag'
Assert-GameEvidence merchant '^PASS shop explains full bag, low funds and wallet limit'
Assert-GameEvidence merchant '^PASS (Mira request|Bram level gate|town request state after reload)' 3
Assert-GameEvidence merchant "^PASS ground-level recruit board," 1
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
    Assert-GameEvidence $phase '^KEYSHOP .*refused_at_zero=1'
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

foreach ($resident in 'CNKGRDN','CNKSMTH','CNKMARK','CNKELF','CNKELDR','CNKFARM','CNKTRAV','CNKGRDS') {
    Assert-GameEvidence new "^RESIDENT $resident x="
}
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
Assert-GameEvidence merchant '^PASS weapon comparison through bag and shop'
Assert-GameEvidence merchant '^PASS ranged comparison:'
Assert-GameEvidence merchant '^PASS Wildwood preview:'
Assert-GameEvidence elf-tame '^PASS Elf Tame live:'
Assert-GameEvidence elf-tame '^PASS Elf cursor:'
Assert-GameEvidence elf-tame '^PASS Elf Tame party:'
Assert-GameEvidence elf-tame '^PASS Elf bows:'
Assert-GameEvidence elf-tame '^PASS Elf Tame targets:'
Assert-GameEvidence wizard-mana '^PASS Wizard mana timer:'
Assert-GameEvidence wizard-mana '^PASS town respawn restores full mana'
Assert-GameEvidence priest '^PASS Priest wheel frame, focus, six glyphs'
Assert-GameEvidence priest '^PASS Priest cursor:'
Assert-GameEvidence priest '^PASS Priest independent aim cursors'
Assert-GameEvidence priest '^PASS Priest Ward blue and Bless gold orbit markers'
Assert-GameEvidence priest '^PASS Priest spherical billboards'
Assert-GameEvidence priest '^PASS Bow native impacts'
Assert-GameEvidence priest '^PASS Priest spawns with support attributes'
Assert-GameEvidence priest '^PASS Wizard and Mystic legacy Fireball unchanged'
Assert-GameEvidence priest '^PASS Priest simultaneous remapped wheels'
Assert-GameEvidence priest '^PASS Priest Holy Bolt hostile-only and Sanctuary shared heal'
Assert-GameEvidence priest '^PASS Priest holy damage defeats undead bash immunity'
Assert-GameEvidence priest '^PASS Priest support gestures, Ward absorption, Cleanse and late-game Consecration'
foreach ($frame in 'armor-bag','armor-shop','armor-empty','weapon-bag','weapon-shop') {
    if ((Get-Item "$dir/$frame.bmp").Length -lt 1024) { throw "Missing $frame" }
}
Assert-GameEvidence merchant '^PASS WSTATUS full bag'
Assert-GameEvidence merchant '^PASS shop explains full bag, low funds and wallet limit'
Assert-GameEvidence merchant '^PASS (Mira request|Bram level gate|town request state after reload)' 3
Assert-GameEvidence merchant "^PASS ground-level recruit board," 1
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
    Assert-GameEvidence $phase '^KEYSHOP .*refused_at_zero=1'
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
