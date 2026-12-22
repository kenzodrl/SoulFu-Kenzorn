"""Expand item IDs from 8 to 16 bits in the engine, the VM and the scripts.

Runs last. Every replacement states how many matches it expects, so a change
in an earlier lote stops the build here instead of leaving a truncated path.
"""
from pathlib import Path
from shutil import copyfile
import re
import sys

root = Path(sys.argv[1])
src, data = root/"source", root/"datadir"
here = Path(__file__).parent


def edit(path, *pairs):
    """Replace (old, new[, count]) in a latin-1 file, keeping its newlines."""
    raw = path.read_bytes().decode("latin-1")
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    for old, new, *count in pairs:
        want = count[0] if count else 1
        assert text.count(old) == want, (path.name, old, text.count(old), want)
        text = text.replace(old, new)
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("latin-1"))


def swap(path, pattern, new, want):
    raw = path.read_bytes().decode("latin-1")
    raw, found = re.subn(pattern, new, raw)
    assert found == want, (path.name, pattern, found, want)
    path.write_bytes(raw.encode("latin-1"))


# ---------------------------------------------------------------- engine ----
copyfile(here/"items.h", src/"kz_items.h")

edit(src/"object.c",
     ("#define CHARACTER_SIZE 616 ", "#define KZ_ITEM_HIGH 616    // High bytes of the item slots follow the original record\n#define CHARACTER_SIZE 648 "),
     ("#define WINDOW_SIZE 616 ", "#define WINDOW_SIZE 648 "),
     ("                // Default to no rider/mount...\n",
      "                memset(main_character_data[i]+KZ_ITEM_HIGH, 0, CHARACTER_SIZE-KZ_ITEM_HIGH);\n\n                // Default to no rider/mount...\n"),
     ("                    // Clear out model assigns...\n",
      "                    memset(main_window_data[i]+KZ_ITEM_HIGH, 0, WINDOW_SIZE-KZ_ITEM_HIGH);\n\n                    // Clear out model assigns...\n"))

edit(src/"item.c",
     ("#define MAX_ITEM_TYPE 256\n", "#define MAX_ITEM_TYPE 4096  // IDs 0..4095. Keep ITEM_LAST in DEFINE.TXT in step.\n"),
     ("unsigned char  item_type_ammo[MAX_ITEM_TYPE];\n",
      "unsigned char  item_type_ammo[MAX_ITEM_TYPE];\nunsigned short item_type_family[MAX_ITEM_TYPE];  // First 256 IDs are their own family\n#include \"kz_items.h\"\n"),
     ("        item_type_ammo[i] = 0;\n", "        item_type_ammo[i] = 0;\n        item_type_family[i] = i < KZ_ITEM_LEGACY ? i : KZ_ITEM_NONE;\n"),
     ("    item_type = item_type%MAX_ITEM_TYPE;\n    if(item_type_script[item_type])",
      "    if(kz_item_in_range(item_type) && item_type_script[item_type])"))

edit(src/"charact.c",
     ("                    item_type = *(character_data + slot + 242);\n",
      "                    item_type = kz_item_get(character_data, slot + KZ_LEFT);\n"))
edit(src/"particle.c", ("!memchr(a+224,0,16)", "!kz_item_free_bag(a)"),
     ("(!p[74] ||", "(!kz_item_get(p,KZ_SHOT_ITEM) ||"))
for slot in range(242, 249):
    edit(src/"network.c", (f"packet_add_unsigned_char(character_data[{slot}]);", f"packet_add_unsigned_char(kz_item_net(character_data, {slot}));"))

edit(src/"kz_wheel.h",
     ("c[242+w->button]", "kz_item_get(c,KZ_LEFT+w->button)", 2),
     ("c[242+b]", "kz_item_get(c,KZ_LEFT+b)", 2),
     ("c[243]", "kz_item_get(c,KZ_RIGHT)", 3))
edit(src/"kz_priest_native.h",
     ("c[242+s->button]", "kz_item_get(c,KZ_LEFT+s->button)"),
     ("c[242+b]", "kz_item_get(c,KZ_LEFT+b)", 2))
edit(src/"kz_tame_engine.h",
     ("memset(a+224,0,6);", "kz_item_clear(a,KZ_BAG,6);"),
     ("a[242+s->button]", "kz_item_get(a,KZ_LEFT+s->button)"),
     ("a[242+b]", "kz_item_get(a,KZ_LEFT+b)"))
edit(src/"kz_druid_engine.h",
     ("    if(!c[KZ_SHAPE_SLOT])return 1;\n    for(unsigned i=224;i<240;i++)if(!c[i]){\n        c[i]=c[KZ_SHAPE_SLOT];c[KZ_SHAPE_SLOT]=0;\n        return 1;\n    }\n    return 0;\n",
      "    const KzItemId held=kz_item_get(c,KZ_SHAPE_SLOT);\n    if(!held)return 1;\n    const int free=kz_item_free_bag(c);\n    if(!free || !kz_item_set(c,free,held))return 0;\n    return kz_item_set(c,KZ_SHAPE_SLOT,KZ_ITEM_NONE);\n"),
     ("!main_character_data[id][KZ_SHAPE_SLOT]", "!kz_item_get(main_character_data[id],KZ_SHAPE_SLOT)"),
     ("a[242+b]==KZ_JUMP", "kz_item_get(a,KZ_LEFT+b)==KZ_JUMP"))
edit(src/"kz_throwkit.h",
     ("Keep the original 8-bit\n// inventory and stock", "Keep the original\n// inventory and stock"),
     ("    unsigned char item[2],active[2]", "    KzItemId item[2];\n    unsigned char active[2]"),
     ("s->item[h]!=a[242+h]", "s->item[h]!=kz_item_get(a,KZ_LEFT+h)"),
     ("s->item[h]=a[242+h]", "s->item[h]=kz_item_get(a,KZ_LEFT+h)"),
     ("item=a[242+b]", "item=kz_item_get(a,KZ_LEFT+b)", 2),
     ("item=main_character_data[id][242+b]", "item=kz_item_get(main_character_data[id],KZ_LEFT+b)"))

vm = src/"runsrc.c"
number = "#define SYS_THROWKIT               248\n"
service = "#define SYS_ITEMSLOT               232\n#define SYS_ITEMFAMILY             233\n#define SYS_ITEMVARIANT            234\n"
for path in (vm, data/"DEFINE.TXT"):
    used = re.findall(rb"(?m)^#define\s+SYS_\w+\s+(\d+)", path.read_bytes())
    assert not {b"232", b"233", b"234"} & set(used)
    edit(path, (number, service+number))
edit(src/"dcodesrc.c",
     ("#define VAR_BYTE                  'B'   // For property extensions only\n",
      "#define VAR_BYTE                  'B'   // For property extensions only\n#define VAR_ITEM                  'E'   // Item slot, 16 bits split in two bytes (kz_items.h)\n"))

# Registry. An index out of range is refused; it used to wrap around.
wrap = "                        j = (j%MAX_ITEM_TYPE);\n"
raw = vm.read_bytes().decode("latin-1")
assert raw.count(wrap) == 20
raw, n = re.subn(re.escape(wrap)+r"                        (item_type_\w+\[j\] = [^\n]+\n)",
                 r"                        if(kz_item_in_range(j)) \1                        else { kz_item_refuse(\"registry\", j); opcode = FALSE; }\n".replace('\\"', '"'), raw)
assert n == 10, n
raw, n = re.subn(re.escape(wrap)+r"                        i = ((?:\(intptr_t\) )?item_type_\w+\[j\]);\n",
                 r"                        i = kz_item_in_range(j) ? \1 : 0;\n", raw)
assert n == 10, n
vm.write_bytes(raw.encode("latin-1"))

grip = "current_object_data[(((weapon_setup_grip-MODEL_LEFT_FILE)/24)&3)+242]"
edit(vm,
     (grip, "kz_item_get(current_object_data, (((weapon_setup_grip-MODEL_LEFT_FILE)/24)&3)+KZ_LEFT)", 4),
     ("            fast_run_script(item_type_script[enchant_cursor_itemindex], FAST_FUNCTION_ENCHANTUSAGE",
      "            if(kz_item_known(enchant_cursor_itemindex) && item_type_script[enchant_cursor_itemindex])\n            fast_run_script(item_type_script[enchant_cursor_itemindex], FAST_FUNCTION_ENCHANTUSAGE"),
     ("item_type_script[m&255])\n", "kz_item_in_range(m) && item_type_script[m])\n"),
     ("item_type_script[m&255],", "item_type_script[m],"),
     ("                        global_item_index = (unsigned char) m;\n",
      "                        if(kz_item_in_range(m)) global_item_index = (unsigned short) m;\n                        else { kz_item_refuse(\"current item\", m); global_item_index = KZ_ITEM_NONE; opcode = FALSE; }\n"),
     ("                    case SYS_ITEMREGISTRYCLEAR:\n",
      "                    case SYS_ITEMSLOT:\n"
      "                        // Writes one item slot of an object...  FALSE if refused...\n"
      "                        // j is the object data (self, target, etc.), k is the slot offset, m is the item type\n"
      "                        opcode = kz_item_set((unsigned char*) j, k, m);\n"
      "                        break;\n"
      "                    case SYS_ITEMFAMILY:\n"
      "                        // Makes k new item types, from j on, behave as the old ones from m on...\n"
      "                        opcode = kz_item_join(j, k, m);\n"
      "                        if(!opcode) kz_item_refuse(\"family\", j);\n"
      "                        break;\n"
      "                    case SYS_ITEMREGISTRYCLEAR:\n"),
     ("                    case SYS_ITEMREGISTRYSCRIPT:\n                        // Returns an item's script...\n",
      "                    case SYS_ITEMSLOT:\n"
      "                        // Returns the item type in one slot of an object...\n"
      "                        // j is the object data, k is the slot offset...\n"
      "                        i = kz_item_get((unsigned char*) j, k);\n"
      "                        break;\n"
      "                    case SYS_ITEMFAMILY:\n"
      "                        // Returns the old item type that j behaves as...  ITEM_NONE for no family...\n"
      "                        i = kz_item_family(j);\n"
      "                        break;\n"
      "                    case SYS_ITEMVARIANT:\n"
      "                        // Returns item type j with the variant bits k (WEAPON_VARIANT_, ARMOR_VARIANT_)...\n"
      "                        // Returns j itself if there is no such item...\n"
      "                        i = kz_item_variant(j, k);\n"
      "                        break;\n"
      "                    case SYS_ITEMREGISTRYSCRIPT:\n                        // Returns an item's script...\n"))
# Registered as a statement on the slot itself: self.eqright, target.item04...
props = vm.read_bytes().decode("latin-1")
base = "arg_address-property_offset[opcode], property_offset[opcode]"
case = re.compile(r"( +)case VAR_BYTE:\n +// (Change|Push)[^\n]*\n( +)([^\n]+)\n +break;\n")
forms = {
    "= (unsigned char) i;": f"kz_item_set({base}, i);",
    "= (unsigned char) f;": f"kz_item_set({base}, (int) f);",
    "i = (int) ((*((unsigned char*) arg_address))++);": f"i = kz_item_get({base}); kz_item_set({base}, i+1);",
    "i = (int) ((*((unsigned char*) arg_address))--);": f"i = kz_item_get({base}); kz_item_set({base}, i-1);",
    "f = (float) ((*((unsigned char*) arg_address))++);": f"f = (float) kz_item_get({base}); kz_item_set({base}, (int) f+1);",
    "f = (float) ((*((unsigned char*) arg_address))--);": f"f = (float) kz_item_get({base}); kz_item_set({base}, (int) f-1);",
    "push_int_stack( (*((unsigned char*) arg_address)) );": f"push_int_stack( kz_item_get({base}) );",
}
seen = []
def item_case(m):
    hit = [k for k in forms if m[4].endswith(k)]
    assert len(hit) == 1, m[4]
    seen.append(hit[0])
    return m[0]+f"{m[1]}case VAR_ITEM:\n{m[3]}{forms[hit[0]]}\n{m[3]}break;\n"
props = case.sub(item_case, props)
assert sorted(seen) == sorted(forms), seen
vm.write_bytes(props.encode("latin-1"))

for path in (src/"soulfu.c", src/"soulfu.h"):
    swap(path, r"unsigned char room_metal_box_item\b", "unsigned short room_metal_box_item", 1)

# --------------------------------------------------------------- scripts ----
define = data/"DEFINE.TXT"
raw = define.read_bytes().decode("latin-1")
names = [f"item{n:02}" for n in range(16)]+["eqleft", "eqright", "eqspec1", "eqspec2", "eqhelm", "eqbody", "eqlegs"]
for name in names:
    raw, n = re.subn(rf"(?m)^(#proper {name} +)B( )", r"\1E\2", raw)
    assert n == 1, name
# Karts keep their roll and pitch in the bytes of the two hands.
raw, n = re.subn(r"(?m)^(#proper eqlegs [^\r\n]*)(\r?\n)", r"\1\2#proper kartrol    B   242  // char (Vehicle roll and pitch, plain bytes, never an item)\2#proper kartpit    B   243  // char\2", raw)
assert n == 1
raw, n = re.subn(r"(?m)^(#define ITEM_SPELL_ICE_BRAND +255[^\r\n]*)(\r?\n)", r"\1\2#define ITEM_LAST 4095\2", raw)
assert n == 1
define.write_bytes(raw.encode("latin-1"))
assert raw.count("\n#proper ")+raw.startswith("#proper ") <= 256
for name, left, right in (("CKART", 14, 32), ("CCOPTER", 0, 8), ("CMINIGON", 0, 1)):
    swap(data/f"{name}.SRC", r"\.eqleft\b", ".kartrol", left)
    swap(data/f"{name}.SRC", r"\.eqright\b", ".kartpit", right)

# Raw byte access to an inventory becomes the 16-bit slot service.
# (object, offset) patterns that are items. Plans, quests, reserves, map
# object numbers and data files keep FileReadByte on purpose.
slots = {
    "CCARRION": (2, 0), "CFLYWEP": (0, 1), "CSQUIRE": (3, 0), "GENERIC": (3, 4), "IBOW": (1, 0), "IBRAND": (6, 1),
    "IDCHANT": (2, 7), "IGONNE": (1, 0), "ILEVITAT": (1, 1), "IMORPH": (1, 1), "INONE": (2, 2),
    "IQUIVER": (1, 0), "ITINKER": (1, 1), "KZGEAR": (1, 1), "KZPRIEST": (2, 3), "KZWHEEL": (1, 0),
    "PARROW": (1, 1), "PEXPLODE": (1, 1), "PGONNE": (1, 1), "PSHOP": (0, 79), "STANDARD": (4, 16), "WSTATUS": (17, 16),
}
bases = {"self+224": ("self", "224+")}
plain = re.compile(r"^(94|95|144|159|249|25[2-5]|218|219|6\d|7\d|gun\+86|93\+merchant)$")
def convert(name):
    path = data/f"{name}.SRC"
    text = path.read_bytes().decode("latin-1")
    count = [0, 0]
    def one(m):
        kind, obj, off, rest = m[1], m[2], m[3].strip(), m[4]
        # Byte 144 is the fifth shop slot in a window, and the name in an actor.
        if obj.startswith('"') or (plain.match(off) and (obj, off) != ("wstatus_data", "144")):
            return m[0]
        if obj in bases:
            obj, prefix = bases[obj]
            off = prefix+off
        count[kind == "Write"] += 1
        return f"System{'Set' if kind == 'Write' else 'Get'}(SYS_ITEMSLOT, {obj}, {off}{rest}"
    text = re.sub(r"File(Read|Write)Byte\(([^,()]+), ?([^,()]+)([,)])", one, text)
    assert tuple(count) == slots[name], (name, tuple(count), slots[name])
    path.write_bytes(text.encode("latin-1"))
for name in slots:
    convert(name)
# Only six of the sixteen bytes cleared before stocking a shop are items.
edit(data/"PSHOP.SRC",
     ("        SystemSet(SYS_ITEMSLOT, wstatus_data, 140+i, ITEM_NONE)\n",
      "        if(i < 6)\n          SystemSet(SYS_ITEMSLOT, wstatus_data, 140+i, ITEM_NONE)\n        else\n          FileWriteByte(wstatus_data, 140+i, 0)\n"))

# A dropped item, a shot and a spell cast travel in one particle.
# The script compiler cannot expand a #define that holds a call with "self".
edit(data/"PDROP.SRC",
     ("#define item_type   self.misc6\n", ""),
     ("    child.misc6 = item\n", "    SystemSet(SYS_ITEMSLOT, child, 74, item)\n"))
swap(data/"PDROP.SRC", r"\bitem_type\b", "SystemGet(SYS_ITEMSLOT, self, 74)", 10)
# Lines about PDROP children only; PEXPLODE keeps its own wound value in misc6.
swap(data/"PEXPLODE.SRC", r"child\.misc6 (>=|<=|==) ITEM_", r"SystemGet(SYS_ITEMSLOT, child, 74) \1 ITEM_", 3)
edit(data/"PGONNE.SRC",
     ("    child.misc7 = self.eqright\n", "    SystemSet(SYS_ITEMSLOT, child, 75, self.eqright)\n"))
swap(data/"PGONNE.SRC", r"self\.misc7\b", "SystemGet(SYS_ITEMSLOT, self, 75)", 11)
edit(data/"PDELAY.SRC", ("    child.misc7 = type\n", "    SystemSet(SYS_ITEMSLOT, child, 75, type)\n"))
# Its long conditions would pass the compiler limit of 64 tokens per line.
swap(data/"PDELAY.SRC", r"self\.misc7\b", "spell", 43)
edit(data/"PDELAY.SRC",
     ("  int self, owner, charge, dex, child\n", "  int self, owner, charge, dex, child, spell\n"),
     ("  int self, owner, charge, pitch, volume\n", "  int self, owner, charge, pitch, volume, spell\n"),
     ("  self = FindSelf()\n", "  self = FindSelf()\n  spell = SystemGet(SYS_ITEMSLOT, self, 75)\n", 2))
edit(data/"KZPTHROW.SRC", ("  self.misc4 = item\n", "  SystemSet(SYS_ITEMSLOT, self, 72, item)\n"))
swap(data/"KZPTHROW.SRC", r"self\.misc4\b", "SystemGet(SYS_ITEMSLOT, self, 72)", 1)

# Families. New IDs answer with the old item they were registered to follow.
family = "SystemGet(SYS_ITEMFAMILY, {}, 0)"
masks = {"CAUDIE": 1, "CCARRION": 3, "CLIZZER": 4, "CPLAYER": 3, "CPORC": 5, "CSKULTON": 5,
         "CSQUIRE": 3, "FUNKY": 1, "IBOW": 3, "ISHIELD": 5, "KZDRUID": 1, "PMEDUSA": 1, "STANDARD": 3, "WSTATUS": 6}
operand = r"(SystemGet\(SYS_ITEMINDEX, 0, 0\)|(?:self|target)\.eq\w+|\bitem\b)"
for name, want in masks.items():
    swap(data/f"{name}.SRC", operand+r" & (248|252)\b", lambda m: family.format(m[1])+" & "+m[2], want)
ranges = {"CPLAYER": 6, "CSQUIRE": 16, "STANDARD": 10}
for name, want in ranges.items():
    swap(data/f"{name}.SRC", r"self\.eq(left|right|spec1|spec2) (>=|<=|<|>) (\(?ITEM_)", lambda m: family.format("self.eq"+m[1])+f" {m[2]} {m[3]}", want)
standard = data/"STANDARD.SRC"
edit(standard,
     ("      if(item_index > 135 && item_index < 232)\n", "      item_index = SystemGet(SYS_ITEMFAMILY, item_index, 0)\n      if(item_index > 135 && item_index < 232)\n"),
     ("int RestrictItemPressed(int item)\n  int self\n  self = FindSelf()\n", "int RestrictItemPressed(int item)\n  int self\n  self = FindSelf()\n  item = SystemGet(SYS_ITEMFAMILY, item, 0)\n"),
     ("int RestrictItemUnpressed(int item)\n  int self\n  self = FindSelf()\n", "int RestrictItemUnpressed(int item)\n  int self\n  self = FindSelf()\n  item = SystemGet(SYS_ITEMFAMILY, item, 0)\n"))
edit(data/"INONE.SRC",
     ("  int offset, item_type, i\n", "  int offset, item_type, family, i\n"),
     ("      if(item_type >= search_low && item_type <= search_high)\n",
      "      family = SystemGet(SYS_ITEMFAMILY, item_type, 0)\n      if(family >= search_low && family <= search_high)\n"))
edit(data/"GENERIC.SRC",
     ("      SystemSet(SYS_ITEMSLOT, target, slot+224, item)\n      return TRUE\n",
      "      // FALSE for an ID this build does not know.  The giver keeps it.\n      return SystemSet(SYS_ITEMSLOT, target, slot+224, item)\n"))

status = data/"WSTATUS.SRC"
edit(status,
     ("#define compare_item self.stat09l\n", ""),
     ("compare_item = item_type\n", "SystemSet(SYS_ITEMSLOT, self, 31, item_type)\n", 2),
     ("    compare_item = ITEM_NONE\n", "    SystemSet(SYS_ITEMSLOT, self, 31, ITEM_NONE)\n"),
     ("int ArmorRatings(int item)\n", "int ArmorRatings(int item)\n  item = SystemGet(SYS_ITEMFAMILY, item, 0)\n"))
swap(status, r"\bcompare_item\b", "SystemGet(SYS_ITEMSLOT, self, 31)", 6)
# "Any weapon" searches must also see new IDs that joined no family.
edit(status, ("          low = 1\n          high = 255\n", "          low = 1\n          high = ITEM_LAST\n"))
edit(data/"INONE.SRC",
     ("      if(family >= search_low && family <= search_high)\n",
      "      if(search_high == ITEM_LAST)\n        family = item_type\n      if(family >= search_low && family <= search_high)\n"))
# ------------------------------------------------- loot, rooms and orbs ----
# Random items. The 192 low bytes stay as they are; 192 high bytes follow.
table = data/"RANDITEM.DAT"
low = table.read_bytes()
assert len(low) == 192, len(low)
table.write_bytes(low+bytes(192))
# The script compiler returns only A for "return A | B" without parentheses.
# Every RollDice call stays in place: same rolls, same odds, same old items.
edit(data/"RANDOM.SRC",
     ("// Returns a random spell orb item...",
      "// Returns one entry of the random item table...  192 low bytes of the item\n"
      "// types, then their 192 high bytes...\n"
      "int TableItem(int slot)\n"
      "  slot = FileReadByte(\"FILE:RANDITEM.DAT\", slot) | (FileReadByte(\"FILE:RANDITEM.DAT\", slot+192)<<8)\n"
      "  return slot\n\n"
      "//-----------------------------------------------------------------------\n"
      "// Returns a random spell orb item..."),
     ('  return FileReadByte("FILE:RANDITEM.DAT", item)\n', "  return TableItem(item)\n"),
     ("  int type, enchant, chance\n", "  int type, enchant, chance, family\n"),
     ('  type = FileReadByte("FILE:RANDITEM.DAT", type)\n  if(type >= ITEM_DAGGER && type <= (ITEM_WAR_HAMMER+7))\n',
      "  type = TableItem(type)\n  family = SystemGet(SYS_ITEMFAMILY, type, 0)\n  if(family >= ITEM_DAGGER && family <= (ITEM_WAR_HAMMER+7))\n"),
     ("    if(type >= ITEM_SHIELD && type <= (ITEM_LEGS_5+3))\n", "    if(family >= ITEM_SHIELD && family <= (ITEM_LEGS_5+3))\n"),
     ("type = type & 248\n", "type = SystemGet(SYS_ITEMVARIANT, type, 0)\n"),
     ("type = type & 252\n", "type = SystemGet(SYS_ITEMVARIANT, type, 0)\n"),
     ("type = type | (RollDice(1, 6)+1)\n", "type = SystemGet(SYS_ITEMVARIANT, type, RollDice(1, 6)+1)\n"),
     ("type = type | (RollDice(1, 2)+1)\n", "type = SystemGet(SYS_ITEMVARIANT, type, RollDice(1, 2)+1)\n"),
     ("type = type | WEAPON_VARIANT_MAGIC\n", "type = SystemGet(SYS_ITEMVARIANT, type, WEAPON_VARIANT_MAGIC)\n"),
     ("type = type | ARMOR_VARIANT_MAGIC\n", "type = SystemGet(SYS_ITEMVARIANT, type, ARMOR_VARIANT_MAGIC)\n"))
# Only the original Long Bow becomes the Wildwood Bow in an Upper metal box.
# A new bow placed there on purpose must come out as itself.
edit(data/"CCHEST.SRC",
     ("(item & 252) == ITEM_LONG_BOW", "item >= ITEM_LONG_BOW && item < (ITEM_LONG_BOW+4)"))
# Potions and food that joined a family drop from creatures as it does, but
# keep their own ID. New quivers do not: this line turns them into Quiver 10.
swap(standard, r"  if\(item_type == (ITEM_(?:MEAT|PORC|FISH|COOKIE|HEAL|MANA|SUPER_HEAL|SUPER_MANA)(?:_ROTTEN)?)\)(\r?\n    if\(do_drop\))",
     r"  if(SystemGet(SYS_ITEMFAMILY, item_type, 0) == \1)\2", 10)

# Metal box item of a room. Byte 31 is the terminator of the room name, zero
# in every room and in anything the editor saved, so it can hold the high byte.
rooms = sorted(data.glob("*.SRF"))
assert len(rooms) == 146 and not any(p.read_bytes()[31] for p in rooms)
edit(src/"room.c",
     ("    room_metal_box_item = srf_file[35];\n", "    room_metal_box_item = srf_file[35] | (srf_file[31]<<8);  // High byte after the name\n"))
edit(vm,
     ("                        i = room_metal_box_item;\n",
      "                        // An item type this build does not know leaves the box random...\n"
      "                        i = kz_item_known(room_metal_box_item) ? room_metal_box_item : KZ_ITEM_NONE;\n"
      "                        if(i != room_metal_box_item) kz_item_refuse(\"room box\", room_metal_box_item);\n"))

# The two editors read and write both bytes. The arrows skip unknown new IDs.
edit(data/"WRAND.SRC",
     ("RowIcon(float x, float y, int offset, int openfile, int allow_copy, int allow_all)\n  int item, image, overlay, left, right, copy_left, copy_right\n",
      "// Next registered item type from here on...  The first 256 are never skipped...\n"
      "int KnownItem(int item, int step)\n"
      "  if(item < 0)\n"
      "    item = ITEM_LAST\n"
      "  while(item > 255 && item <= ITEM_LAST)\n"
      "    if(SystemGet(SYS_ITEMREGISTRYSCRIPT, item, 0))\n"
      "      return item\n"
      "    item = item + step\n"
      "  if(item > ITEM_LAST)\n"
      "    item = ITEM_NONE\n"
      "  return item\n\n"
      "//-----------------------------------------------------------------------\n"
      "// Low byte of the item type at offset, high byte at offset+high...\n"
      "RowIcon(float x, float y, int offset, int high, int openfile, int allow_copy, int allow_all)\n"
      "  int item, image, overlay, left, right, copy_left, copy_right, family, plain\n"),
     ("  item = FileReadByte(openfile, offset%192)\n", "  item = FileReadByte(openfile, offset) | (FileReadByte(openfile, offset+high)<<8)\n"),
     ("    if(!allow_all)\n      if(item == ITEM_NONE)\n        item--\n",
      "    if(!allow_all)\n      if(item == ITEM_NONE)\n        item--\n    item = KnownItem(item, 0-1)\n    if(!allow_all)\n"),
     ("    if(!allow_all)\n      if(item == ITEM_NONE)\n        item++\n",
      "    if(!allow_all)\n      if(item == ITEM_NONE)\n        item++\n    item = KnownItem(item, 1)\n    if(!allow_all)\n"),
     ("        item = (item & 248)\n", "        item = SystemGet(SYS_ITEMVARIANT, item, 0)\n"),
     ("        item = (item & 252)\n", "        item = SystemGet(SYS_ITEMVARIANT, item, 0)\n"),
     ("        item = (item & 248) + 8\n", "        plain = SystemGet(SYS_ITEMVARIANT, item, 0)\n        if(item < 256 || item != plain)\n          item = KnownItem(plain + 8, 1)\n"),
     ("        item = (item & 252) + 4\n", "        plain = SystemGet(SYS_ITEMVARIANT, item, 0)\n        if(item < 256 || item != plain)\n          item = KnownItem(plain + 4, 1)\n"),
     ("      if(item >= ITEM_DAGGER && item <= (ITEM_WAR_HAMMER+7))\n", "      family = SystemGet(SYS_ITEMFAMILY, item, 0)\n      if(family >= ITEM_DAGGER && family <= (ITEM_WAR_HAMMER+7))\n", 2),
     ("      if(item >= ITEM_SHIELD && item <= (ITEM_LEGS_5+3))\n", "      if(family >= ITEM_SHIELD && family <= (ITEM_LEGS_5+3))\n", 2),
     ("      item = FileReadByte(openfile, ((offset-1)&7) + (offset&248))\n",
      "      item = ((offset-1)&7) + (offset&248)\n      item = FileReadByte(openfile, item) | (FileReadByte(openfile, item+high)<<8)\n"),
     ("      item = FileReadByte(openfile, ((offset+1)&7) + (offset&248))\n",
      "      item = ((offset+1)&7) + (offset&248)\n      item = FileReadByte(openfile, item) | (FileReadByte(openfile, item+high)<<8)\n"),
     ("    FileWriteByte(openfile, offset%192, item)\n", "    FileWriteByte(openfile, offset, item)\n    FileWriteByte(openfile, offset+high, item>>8)\n"),
     ('offset, "FILE:RANDITEM.DAT", TRUE, FALSE)', 'offset, 192, "FILE:RANDITEM.DAT", TRUE, FALSE)'))
edit(data/"WROOMER.SRC",
     ("WRAND.RowIcon(0.0, 0.0, 35, openfile, FALSE, TRUE)\n    if(FileReadByte(openfile, 35) == ITEM_NONE)\n",
      "WRAND.RowIcon(0.0, 0.0, 35, 0-4, openfile, FALSE, TRUE)\n    if(FileReadByte(openfile, 35) == ITEM_NONE && FileReadByte(openfile, 31) == 0)\n"),
     ("WindowInput(5.0, 0.2, 32, openfile, 1)", "WindowInput(5.0, 0.2, 31, openfile, 1)"))

# Enchant, the two brands, Disenchant and Levitate. Costs, class gates and
# targeting order are untouched. Eligible means: family of weapons, shields,
# bows or armor, with the resulting variant registered.
plain = lambda low, high, bits, n: (f"target_item_type >= {low} && target_item_type <= {high} && {bits} == 0", f"Fits(target_item_type, {low}, {high})", n)
edit(data/"IBRAND.SRC",
     ("// Called when targeting cursor is finally clicked on a target character or item...\n",
      "// TRUE for a plain item of the given range of families that exists in the\n"
      "// variant this orb makes...\n"
      "int Fits(int item, int low, int high)\n"
      "  int family, orb\n"
      "  family = SystemGet(SYS_ITEMFAMILY, item, 0)\n"
      "  if(family < low || family > high || SystemGet(SYS_ITEMVARIANT, item, 0) != item)\n"
      "    return FALSE\n"
      "  orb = SystemGet(SYS_ITEMINDEX, 0, 0)\n"
      "  return (SystemGet(SYS_ITEMVARIANT, item, orb&3) != item)\n\n"
      "//-----------------------------------------------------------------------\n"
      "// Called when targeting cursor is finally clicked on a target character or item...\n"),
     plain("ITEM_DAGGER", "ITEM_WAR_HAMMER", "(target_item_type & 7)", 3),
     plain("ITEM_HELM_1", "ITEM_LEGS_5", "(target_item_type & 3)", 2),
     plain("ITEM_SHIELD", "ITEM_LONG_BOW", "(target_item_type&3)", 1),
     plain("ITEM_SHIELD", "ITEM_LEGS_5", "(target_item_type & 3)", 1),
     ("new_item_type = target_item_type | (item_type&3)\n", "new_item_type = SystemGet(SYS_ITEMVARIANT, target_item_type, item_type&3)\n", 2))
edit(data/"IDCHANT.SRC",
     ("  int item_type\n  if(target && mana_restore == 0)\n", "  int item_type, family, plain\n  if(target && mana_restore == 0)\n"),
     ("    if(item_type == ITEM_ONE_UP)\n", "    family = SystemGet(SYS_ITEMFAMILY, item_type, 0)\n    plain = SystemGet(SYS_ITEMVARIANT, item_type, 0)\n    if(item_type == ITEM_ONE_UP)\n"),
     ("if(item_type > ITEM_DAGGER && item_type < (ITEM_WAR_HAMMER+8) && (item_type&7)!=0)", "if(family > ITEM_DAGGER && family < (ITEM_WAR_HAMMER+8) && plain != item_type)"),
     ("if(item_type > ITEM_SHIELD && item_type < (ITEM_LEGS_5+4) && (item_type&3)!=0)", "if(family > ITEM_SHIELD && family < (ITEM_LEGS_5+4) && plain != item_type)"),
     ("      item_type = item_type & (255-7)\n      SystemSet(SYS_ITEMSLOT, target, item_slot, item_type)\n", "      SystemSet(SYS_ITEMSLOT, target, item_slot, plain)\n"),
     ("      item_type = item_type & (255-3)\n      SystemSet(SYS_ITEMSLOT, target, item_slot, item_type)\n", "      SystemSet(SYS_ITEMSLOT, target, item_slot, plain)\n"))
edit(data/"ILEVITAT.SRC",
     ("            if(target_item_type >= ITEM_DAGGER && target_item_type <= (ITEM_WAR_HAMMER+7))\n",
      "            index = SystemGet(SYS_ITEMFAMILY, target_item_type, 0)\n            if(index >= ITEM_DAGGER && index <= (ITEM_WAR_HAMMER+7))\n"))
print("Item IDs: 16-bit slots, registry limit 4096, families and versioned saves")
