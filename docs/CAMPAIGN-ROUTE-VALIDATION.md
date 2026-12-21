# Campaign route from zero: first validation pass

Reference: v0.31.1 portable, commit 6776b8ec7155d4b8a3be32f4c625b43da0638987. Keep the delivered game and release version unchanged. This is a diagnostic work branch.

## What the evidence means

- The prior guided run bought seven keys with 70 supplied coins. It followed a 44-link route and paid the seven locks. The route log's `supplied_opens=0` means no direct gate-opening override; it does not mean no help with currency, movement, switch contact or combat.
- On that one world, visible hostile inventories up to the first lock held 49 coins and one key; the first three locks shared that same observed stock. Those are inventories, not collected loot. The data neither proves a shortage nor establishes natural progression.
- The new narrow check starts the diagnostic actor with zero money and keys. It attempts the purchase at zero, collects a fixture coin through the original pickup handler, buys a key using the merchant UI, checks exact debit and repeats for the route's required keys. The old door and return checks remain. Instrumented coin particles, assisted contacts, and scripted fights are still not natural gameplay.

## Natural playthrough protocol

1. Use the shipped portable executable, a new profile and a new Soldier with default equipment. Record build commit, party size, and a starting save or world seed if available. Confirm the displayed starting wallet and key balance; do not edit resources.
2. Track the first three mandatory key gates before attempting the full route. For each, record the entry and next room, previous balance, pickups from enemies/chests, keys bought, keys spent, and remaining balance. Record optional detours and backtracking to town separately. No injected keys or coins, synthetic positions, scripted combat, or map edits.
3. If the route blocks, record the room, screenshot and save if available. Check an accessible detour and then a second independent world before calling it a progression defect. Do not change prices, enemy drops or locks on the strength of one route.
4. Extend to Mines → Abyss only after the early gates pass. Record a return to town, save and reload through the normal menus. Repeat with two players and record who collected and who spent each resource. Hardware controls and a full end-to-end clear are separate sign-off items.

| Gate / room | Coins in | Coins collected | Keys found | Keys bought | Keys spent | Balance out | Detour / evidence |
|---|---:|---:|---:|---:|---:|---|---|
