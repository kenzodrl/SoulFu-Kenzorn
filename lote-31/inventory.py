"""Add inventory guidance and transaction feedback without changing trade rules."""
import sys
from pathlib import Path


def replace_one(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Inventory anchor is not unique: {old!r}")
    return source.replace(old, new, 1)


def decorate(source):
    old = """      if(amount_owed > binding.money || (binding.money-amount_owed) > MAX_MONEY)
        // Do not discard the sale proceeds that would exceed the wallet.
        BuzzerSound()
        return FALSE"""
    new = """      if(amount_owed > binding.money)
        LocalMessage("Shop", "Not enough coins.")
        BuzzerSound()
        return FALSE
      if((binding.money-amount_owed) > MAX_MONEY)
        // Do not discard the sale proceeds that would exceed the wallet.
        LocalMessage("Shop", "Wallet full. Item kept.")
        BuzzerSound()
        return FALSE"""
    source = replace_one(source, old, new)
    source = replace_one(source, """                if(i == 240)
                  // No room left in inventory...
                  BuzzerSound()""", """                if(i == 240)
                  LocalMessage("Shop", "Bag full. Free a slot.")
                  BuzzerSound()""")
    source = replace_one(source, """  if(icon_drag == icon_index || icon_index == joy_index)
    if(SystemGet(SYS_ITEMREGISTRYNAME, item_type, 0))""", """  if(item_type != ITEM_NONE && (mouseover || icon_drag == icon_index || icon_index == joy_index))
    if(SystemGet(SYS_ITEMREGISTRYNAME, item_type, 0))""")
    source = replace_one(source, """      name_valid = TRUE""", """      AddEquipHint(binding, min_str, min_dex, min_int, min_mana)
      name_valid = TRUE""")
    source = replace_one(source, """      if(icon_index == joy_index)
        if(name_valid)
          // Draw a Mouse Text looking thing under the icon...
          MockText(x+1.5, y+4.0, NAME_STRING)
        DrawHighlight""", """      if(name_valid && (icon_index == joy_index || (mouseover && !joy_mode && !icon_drag)))
        MockText(x+1.5, y+4.0, NAME_STRING)
      if(icon_index == joy_index)
        DrawHighlight""")
    hint = """// Keep the tooltip compact in the original window. Show the first unmet stat.
int AddEquipHint(int actor, int need_str, int need_dex, int need_int, int need_mana)
  int label, amount
  label = 0
  if(actor.str < need_str)
    label = " [STR "
    amount = need_str
  else
    if(actor.dex < need_dex)
      label = " [DEX "
      amount = need_dex
    else
      if(actor.int < need_int)
        label = " [INT "
        amount = need_int
      else
        if(actor.manamax < need_mana)
          label = " [MP "
          amount = need_mana
  if(label)
    StringAppend(NAME_STRING, label, 256)
    StringAppendNumber(NAME_STRING, amount, 256)
    StringAppend(NAME_STRING, "]", 256)
  return 0

//-----------------------------------------------------------------------
"""
    return replace_one(source, "int RowIcon(int icon_index, float x, float y)\n",
                       hint + "int RowIcon(int icon_index, float x, float y)\n")


if __name__ == "__main__":
    target = Path(sys.argv[1]) / "WSTATUS.SRC"
    target.write_text(decorate(target.read_text("latin1")), "latin1")
    print("Inventory hover hints and shop rejection feedback applied")
