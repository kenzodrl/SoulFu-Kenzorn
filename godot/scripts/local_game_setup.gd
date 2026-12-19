extends Control

const MAIN_MENU_SCENE := "res://scenes/main_menu.tscn"
const SAVE_PATH := "user://local_player.cfg"

const CLASS_NAMES := ["Soldier", "Wizard", "Healer", "Gnome", "Elf", "Mystic", "Dwarf", "Hubbin"]
const SOLDIER_PREFIXES := ["Ad", "Ar", "Ban", "Bed", "Bor", "Brad", "Broad", "Brom", "Cab", "Cad", "Car", "Cor", "Crom", "Dor", "Dun", "Er", "Gar", "Grad", "Gun", "Jam", "Ken", "Man", "Mar", "Pen", "Star", "Ster", "Thur", "Tred"]
const SOLDIER_SUFFIXES := ["agon", "-agorn", "-agrim", "-ar", "-ard", "can", "dred", "en", "-en", "eous", "greth", "gus", "-igarne", "in", "-in", "ival", "lar", "lock", "mire", "mon", "-ock", "omir", "omire", "on", "-on", "reth", "samide", "-us", "us", "wyn"]
const WIZARD_PREFIXES := ["Bim", "Flam", "Gam", "Gan", "Kal", "Kem", "Mag", "Ram", "Ran", "Rub", "Ved", "Zim", "Zam", "Zol"]
const WIZARD_SUFFIXES := ["-azan", "bini", "binari", "dini", "-engari", "gari", "goni", "inari", "ini", "nanni", "tini", "zad", "zanari", "zani", "zoni", "zoo", "zoozoo"]
const WIZARD1_PREFIXES := ["Muggle", "Mazzle", "Bruggle", "Crandle", "Criggle", "Crinkle", "Friggle", "Fruzzle", "Knobble", "Oggle", "Ribble", "Ruzzle", "Snivel", "Zammle"]
const WIZARD1_SUFFIXES := ["taps", "flaps", "pups", "statz", "smitz", "pips", "puffs", "frotz", "ghast", "mumps", "tips", "spratz", "brats", "wort", "root"]
const HEALER_PREFIXES := ["Add", "Ann", "Bonn", "Car", "Cor", "Donn", "Dor", "Emm", "Eliz", "Ev", "Jan", "Jenn", "Jos", "Kath", "Kitt", "Laur", "Lor", "Madr", "Mon", "Med", "Nan", "Nor", "Ros", "Penn", "Wend", "Rhiann"]
const GNOME_PREFIXES := ["Bug", "Dib", "Dig", "Hug", "Ig", "Mib", "Mig", "Mug", "Nib", "Nub", "Pap", "Pip", "Pub", "Pup", "Snag", "Snig", "Snip", "Sniz", "Snub", "Stib", "Stub", "Stug", "Squig", "Tab", "Tib", "Tub", "Tug", "Twad", "Twig", "Ug", "Wag", "Wib", "Wob", "Wub", "Wug", "Zug"]
const ELF_PREFIXES := ["Eil", "El", "Il", "Laed", "Led", "Lel", "Lin", "Lyl", "Qual", "Quel", "Quen", "Riv", "Rin", "Syl"]
const MYSTIC_NAMES := ["Ali", "Abdul-Aziz", "Abdul-Bari", "Abdul-Jabbar", "Abdul-Majid", "Abdul-Qadir", "Abdul-Wahid", "Abdullah", "Anwar", "Bassim", "Fadil", "Farran", "Gadiel", "Ghazi", "Hamza", "Haroun", "Hassan", "Idris", "Isa", "Luqman", "Muhammad", "Nasser", "Qasim", "Rahman", "Rashad", "Sabir", "Sahir", "Sulaiman", "Tahir", "Yusuf"]
const DWARF_PREFIXES := ["Dims", "Duns", "Dars", "Gars", "Gims", "Gros", "Hars", "Huffs", "Kals", "Kurs", "Trums", "Thars"]
const HUBBIN_PREFIXES := ["Bal", "Bel", "Ber", "Bul", "Cul", "Dol", "Dul", "Fid", "Fil", "For", "Gil", "Gor", "Hil", "Jil", "Jim", "Pip", "Pul", "Rel", "Ril", "Til", "Tol", "Wil"]
const LEGACY_RANDOM_TABLE_PATH := "res://assets/legacy/random.dat.b64"
const LEGACY_RANDOM_TABLE_BYTES := 4096

var class_option: OptionButton
var name_input: LineEdit
var name_lock: CheckButton
var class_lock: CheckButton
var appearance_sliders: Array[HSlider] = []
var appearance_values: Array[Label] = []
var status_label: Label
var stat_value_labels: Dictionary = {}
var character_preview: Node3D
var _stat_seed: int = 0
var _random_table := PackedByteArray()
var _random_cursor: int = 0
var _saved_profile := false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	randomize()
	_load_legacy_random_table()
	_stat_seed = randi_range(0, 255)
	_add_menu_backdrop()
	_build_interface()
	_load_profile()
	_update_preview_stats()
	_update_character_preview()


func _add_menu_backdrop() -> void:
	var menu_scene := load(MAIN_MENU_SCENE) as PackedScene
	if menu_scene == null:
		push_error("Could not load the main menu backdrop.")
		return
	var backdrop := menu_scene.instantiate()
	backdrop.name = "MainMenuBackdrop"
	add_child(backdrop)
	move_child(backdrop, 0)
	var shade := ColorRect.new()
	shade.name = "SetupShade"
	shade.color = Color(0.025, 0.018, 0.045, 0.86)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(shade)
	move_child(shade, 1)


func _build_interface() -> void:
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)

	var panel := PanelContainer.new()
	panel.name = "LocalGamePanel"
	panel.custom_minimum_size = Vector2(800, 710)
	panel.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	panel.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var panel_style := StyleBoxFlat.new()
	panel_style.bg_color = Color(0.075, 0.045, 0.065, 0.98)
	panel_style.border_color = Color(0.78, 0.52, 0.18, 1.0)
	panel_style.set_border_width_all(3)
	panel_style.set_corner_radius_all(8)
	panel_style.shadow_color = Color(0.0, 0.0, 0.0, 0.75)
	panel_style.shadow_size = 18
	panel_style.content_margin_left = 26
	panel_style.content_margin_right = 26
	panel_style.content_margin_top = 22
	panel_style.content_margin_bottom = 22
	panel.add_theme_stylebox_override("panel", panel_style)
	center.add_child(panel)

	var layout := VBoxContainer.new()
	layout.add_theme_constant_override("separation", 12)
	panel.add_child(layout)

	var heading := Label.new()
	heading.text = "LOCAL GAME — PLAYER 1"
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	heading.add_theme_color_override("font_color", Color(1.0, 0.78, 0.32))
	heading.add_theme_font_size_override("font_size", 26)
	layout.add_child(heading)

	var subtitle := Label.new()
	subtitle.text = "Create your adventurer"
	subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	subtitle.add_theme_color_override("font_color", Color(0.91, 0.84, 0.78))
	subtitle.add_theme_font_size_override("font_size", 16)
	layout.add_child(subtitle)

	var separator := HSeparator.new()
	layout.add_child(separator)

	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation", 24)
	layout.add_child(columns)

	var editor := VBoxContainer.new()
	editor.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	editor.add_theme_constant_override("separation", 9)
	columns.add_child(editor)

	var preview := PanelContainer.new()
	preview.custom_minimum_size = Vector2(230, 340)
	var preview_style := StyleBoxFlat.new()
	preview_style.bg_color = Color(0.035, 0.025, 0.045, 0.9)
	preview_style.border_color = Color(0.48, 0.31, 0.14, 0.9)
	preview_style.set_border_width_all(1)
	preview_style.set_corner_radius_all(5)
	preview.add_theme_stylebox_override("panel", preview_style)
	columns.add_child(preview)

	var preview_content := VBoxContainer.new()
	preview_content.alignment = BoxContainer.ALIGNMENT_CENTER
	preview_content.add_theme_constant_override("separation", 12)
	preview.add_child(preview_content)
	var preview_title := Label.new()
	preview_title.text = "CHARACTER PREVIEW"
	preview_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	preview_title.add_theme_color_override("font_color", Color(1.0, 0.78, 0.32))
	preview_content.add_child(preview_title)
	# Do not display the incomplete DDD mesh. The original player is assembled
	# from a shared animated skeleton and multiple independently textured parts.
	# A fragmentary preview is worse than an honest reconstruction notice.
	var preview_notice := Label.new()
	preview_notice.text = "The original character preview is being rebuilt.\n\nSoulFu assembles the player from a shared skeleton, body parts and original textures. The previous mesh-only preview did not reproduce that system, so it has been disabled until the faithful assembly is ready."
	preview_notice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	preview_notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	preview_notice.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	preview_notice.size_flags_vertical = Control.SIZE_EXPAND_FILL
	preview_notice.add_theme_color_override("font_color", Color(0.82, 0.77, 0.72))
	preview_notice.add_theme_font_size_override("font_size", 13)
	preview_content.add_child(preview_notice)

	_add_section_label(editor, "CHARACTER NAME")
	var name_row := HBoxContainer.new()
	name_row.add_theme_constant_override("separation", 8)
	editor.add_child(name_row)
	name_input = LineEdit.new()
	name_input.max_length = 15
	name_input.placeholder_text = "Enter a name"
	name_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_row.add_child(name_input)
	var random_name_button := _make_button("Random")
	random_name_button.pressed.connect(_randomize_name)
	name_row.add_child(random_name_button)
	name_lock = CheckButton.new()
	name_lock.text = "Lock name"
	name_lock.toggled.connect(_on_name_lock_toggled)
	editor.add_child(name_lock)

	_add_section_label(editor, "CHARACTER CLASS")
	class_option = OptionButton.new()
	var available_classes := CLASS_NAMES.size() if SessionState.niceware_unlocked else 2
	for class_id in range(available_classes):
		class_option.add_item(CLASS_NAMES[class_id], class_id)
	class_option.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	class_option.item_selected.connect(_on_class_selected)
	editor.add_child(class_option)
	class_lock = CheckButton.new()
	class_lock.text = "Lock class"
	class_lock.toggled.connect(_on_class_lock_toggled)
	editor.add_child(class_lock)

	_add_section_label(editor, "APPEARANCE")
	var slider_names := ["Appearance variation", "Hair color", "Body color", "Limb color"]
	for i in range(slider_names.size()):
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 8)
		editor.add_child(row)
		var name_label := Label.new()
		name_label.text = slider_names[i]
		name_label.custom_minimum_size.x = 150
		name_label.add_theme_color_override("font_color", Color(0.91, 0.84, 0.78))
		row.add_child(name_label)
		var slider := HSlider.new()
		slider.min_value = 0
		slider.max_value = 15
		slider.step = 1
		slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		slider.value = randi_range(0, 15)
		row.add_child(slider)
		var value_label := Label.new()
		value_label.custom_minimum_size.x = 22
		value_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		value_label.add_theme_color_override("font_color", Color(1.0, 0.78, 0.32))
		value_label.text = str(int(slider.value))
		row.add_child(value_label)
		slider.value_changed.connect(_on_appearance_changed.bind(value_label))
		appearance_sliders.append(slider)
		appearance_values.append(value_label)

	var random_appearance := _make_button("Randomize appearance")
	random_appearance.pressed.connect(_randomize_appearance)
	editor.add_child(random_appearance)

	# Stats are a separate editor section, never placed in the 3D preview panel.
	var stats_separator := HSeparator.new()
	editor.add_child(stats_separator)
	_add_section_label(editor, "CHARACTER STATS")
	var stats_grid := GridContainer.new()
	stats_grid.columns = 5
	stats_grid.add_theme_constant_override("h_separation", 12)
	stats_grid.add_theme_constant_override("v_separation", 4)
	editor.add_child(stats_grid)
	var stat_definitions := [
		["Hits", "hits"],
		["Mana", "mana"],
		["Strength", "strength"],
		["Dexterity", "dexterity"],
		["Intelligence", "intelligence"]
	]
	for definition in stat_definitions:
		var stat_cell := VBoxContainer.new()
		stat_cell.add_theme_constant_override("separation", 2)
		stats_grid.add_child(stat_cell)
		var stat_name := Label.new()
		stat_name.text = definition[0]
		stat_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		stat_name.add_theme_color_override("font_color", Color(0.91, 0.84, 0.78))
		stat_name.add_theme_font_size_override("font_size", 12)
		stat_cell.add_child(stat_name)
		var stat_value := Label.new()
		stat_value.text = "—"
		stat_value.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		stat_value.add_theme_color_override("font_color", Color(1.0, 0.78, 0.32))
		stat_value.add_theme_font_size_override("font_size", 18)
		stat_cell.add_child(stat_value)
		stat_value_labels[definition[1]] = stat_value

	var reroll_stats_button := _make_button("Reroll stats")
	reroll_stats_button.custom_minimum_size.y = 32
	reroll_stats_button.pressed.connect(_reroll_stats)
	reroll_stats_button.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	editor.add_child(reroll_stats_button)

	status_label = Label.new()
	status_label.text = "Choose a name, class and appearance."
	status_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	status_label.add_theme_color_override("font_color", Color(0.87, 0.78, 0.62))
	layout.add_child(status_label)

	var footer := HBoxContainer.new()
	footer.alignment = BoxContainer.ALIGNMENT_CENTER
	footer.add_theme_constant_override("separation", 18)
	layout.add_child(footer)
	var back_button := _make_button("Back to Main Menu")
	back_button.pressed.connect(_return_to_menu)
	footer.add_child(back_button)
	var save_button := _make_button("Save Character")
	save_button.pressed.connect(_save_profile.bind(false))
	footer.add_child(save_button)
	var enter_button := _make_button("Create & Enter World")
	enter_button.pressed.connect(_save_profile.bind(true))
	footer.add_child(enter_button)


func _add_section_label(parent: VBoxContainer, text_value: String) -> void:
	var label := Label.new()
	label.text = text_value
	label.add_theme_color_override("font_color", Color(1.0, 0.72, 0.24))
	label.add_theme_font_size_override("font_size", 14)
	parent.add_child(label)


func _make_button(text_value: String) -> Button:
	var button := Button.new()
	button.text = text_value
	button.custom_minimum_size = Vector2(0, 38)
	button.add_theme_color_override("font_color", Color(1.0, 0.94, 0.82))
	button.add_theme_color_override("font_hover_color", Color(1.0, 0.98, 0.88))
	var normal := StyleBoxFlat.new()
	normal.bg_color = Color(0.20, 0.045, 0.035, 1.0)
	normal.border_color = Color(0.75, 0.46, 0.14, 1.0)
	normal.set_border_width_all(2)
	normal.set_corner_radius_all(5)
	button.add_theme_stylebox_override("normal", normal)
	var hover := normal.duplicate() as StyleBoxFlat
	hover.bg_color = Color(0.28, 0.085, 0.045, 1.0)
	hover.border_color = Color(1.0, 0.78, 0.34, 1.0)
	button.add_theme_stylebox_override("hover", hover)
	var pressed := normal.duplicate() as StyleBoxFlat
	pressed.bg_color = Color(0.13, 0.035, 0.03, 1.0)
	button.add_theme_stylebox_override("pressed", pressed)
	return button


func _on_name_lock_toggled(locked: bool) -> void:
	name_input.editable = not locked


func _on_class_lock_toggled(locked: bool) -> void:
	class_option.disabled = locked


func _on_appearance_changed(value: float, value_label: Label) -> void:
	value_label.text = str(int(value))
	_update_character_preview()


func _on_class_selected(_index: int) -> void:
	if is_instance_valid(name_input) and not name_lock.button_pressed:
		_randomize_name()
	_update_preview_stats()
	_update_character_preview()


func _reroll_stats() -> void:
	_stat_seed = randi_range(0, 255)
	_update_preview_stats()


func _load_legacy_random_table() -> void:
	var file := FileAccess.open(LEGACY_RANDOM_TABLE_PATH, FileAccess.READ)
	if file == null:
		push_warning("Original SoulFu random table is unavailable; using fallback random generation.")
		return
	var encoded := file.get_as_text().replace("\n", "").replace("\r", "").strip_edges()
	_random_table = Marshalls.base64_to_raw(encoded)
	if _random_table.size() != LEGACY_RANDOM_TABLE_BYTES:
		push_warning("Original SoulFu random table has an unexpected size.")
		_random_table.clear()


func _legacy_random_byte() -> int:
	if _random_table.is_empty():
		return randi_range(0, 255)
	var value := int(_random_table[_random_cursor & (_random_table.size() - 1)])
	_random_cursor += 1
	return value


func _legacy_roll_dice(number: int, sides: int) -> int:
	var total := 0
	if sides <= 0:
		return total
	for _die in range(number):
		total += (_legacy_random_byte() % sides) + 1
	return total


func _update_preview_stats() -> void:
	if stat_value_labels.is_empty():
		return

	# Exact random-table sequence and class bonuses from CPLAYER.SRC.
	_random_cursor = _stat_seed
	var hits := _legacy_roll_dice(1, 5) - 1
	var mana := _legacy_roll_dice(1, 5) - 1
	var strength := _legacy_roll_dice(1, 5) - 1
	var dexterity := _legacy_roll_dice(1, 5) - 1
	var intelligence := _legacy_roll_dice(1, 5) - 1

	match class_option.get_selected_id():
		0:
			hits += mana + 5
			strength += 10
			dexterity += 10
			intelligence += 5
			mana = 0
		1:
			hits += 3
			strength += 2
			dexterity += 3
			intelligence += 15
			mana += 7
		2:
			hits += mana + 8
			strength += 10
			dexterity += 6
			intelligence += 6
			mana = 0
		3:
			hits += 7
			strength += mana + 3
			dexterity += 5
			intelligence += 15
			mana = 0
		4:
			hits += mana + 2
			strength += 5
			dexterity += 15
			intelligence += 8
			mana = 0
		5:
			hits += 4
			strength += 5
			dexterity += 10
			intelligence += 10
			mana += 1
		6:
			hits += mana + 10
			strength += 15
			dexterity += 5
			intelligence += 5
			mana = 0
		7:
			hits += 5
			strength += 4
			dexterity += 15
			intelligence += mana + 6
			mana = 0

	stat_value_labels["hits"].text = str(hits)
	stat_value_labels["mana"].text = str(mana)
	stat_value_labels["strength"].text = str(strength)
	stat_value_labels["dexterity"].text = str(dexterity)
	stat_value_labels["intelligence"].text = str(intelligence)


func _randomize_name() -> void:
	if name_lock.button_pressed:
		return
	_random_cursor = randi_range(0, 255)
	var class_id := class_option.get_selected_id()
	var prefixes: Array = []
	var suffixes: Array = []
	match class_id:
		0:
			prefixes = SOLDIER_PREFIXES
			suffixes = SOLDIER_SUFFIXES
		1:
			prefixes = WIZARD_PREFIXES
			suffixes = WIZARD_SUFFIXES
		2:
			prefixes = HEALER_PREFIXES
			suffixes = ["a", "abeth", "abelle", "olyn", "ica", "igal", "ily", "ie", "y", "essa"]
		3:
			prefixes = GNOME_PREFIXES
			suffixes = ["-ly", "-le", "-les", "-y", "-ums"]
		4:
			prefixes = ELF_PREFIXES
			suffixes = ["as", "-as", "el", "-el", "elin", "om", "-om", "inyr", "-inyr", "-ivias", "-ivas", "anarin", "il", "-il", "-oril", "ris", "las", "lys", "vanarin", "venil"]
		5:
			name_input.text = MYSTIC_NAMES[_legacy_random_byte() % MYSTIC_NAMES.size()]
			return
		6:
			prefixes = DWARF_PREFIXES
			suffixes = ["ban", "darumm", "darook", "dareen", "dan", "dully", "dum", "keen", "ket", "tag", "tone", "tun", "tugs", "uldun", "ulkart", "ulket", "ulkeen"]
		7:
			prefixes = HUBBIN_PREFIXES
			suffixes = ["bin", "bo", "bun", "din", "do", "dun", "pin", "po", "pun", "-in", "ko", "kun", "-ow", "-ot", "-un", "ry"]
	var prefix: String = prefixes[_legacy_random_byte() % prefixes.size()]
	var suffix: String = suffixes[_legacy_random_byte() % suffixes.size()]
	if suffix.begins_with("-") and not prefix.is_empty():
		suffix = prefix.right(1) + suffix.substr(1)
	name_input.text = _normalize_legacy_name(prefix + suffix)

func _randomize_appearance() -> void:
	for i in range(appearance_sliders.size()):
		appearance_sliders[i].value = randi_range(0, 15)
	_update_character_preview()


func _update_character_preview() -> void:
	if not is_instance_valid(character_preview) or appearance_sliders.size() < 4:
		return
	character_preview.call(
		"set_appearance",
		int(appearance_sliders[1].value),
		int(appearance_sliders[2].value),
		int(appearance_sliders[3].value),
		class_option.selected
	)


func _load_profile() -> void:
	var config := ConfigFile.new()
	if config.load(SAVE_PATH) != OK:
		_randomize_name()
		return
	name_input.text = str(config.get_value("character", "name", ""))
	var saved_class := clampi(int(config.get_value("character", "class", 0)), 0, CLASS_NAMES.size() - 1)
	if saved_class >= class_option.item_count:
		saved_class = 0
		status_label.text = "This saved character uses a locked class. Enter the NICEWARE phrase from It's Free! to access it."
	class_option.select(saved_class)
	_stat_seed = clampi(int(config.get_value("character", "stat_seed", _stat_seed)), 0, 255)
	name_lock.button_pressed = bool(config.get_value("character", "name_locked", false))
	class_lock.button_pressed = bool(config.get_value("character", "class_locked", false))
	var saved_values: Array = config.get_value("character", "appearance", [0, 0, 0, 0])
	for i in range(min(appearance_sliders.size(), saved_values.size())):
		appearance_sliders[i].value = clampi(int(saved_values[i]), 0, 15)


func _normalize_legacy_name(value: String) -> String:
	var cleaned := ""
	var capitalize_next := true
	for i in range(value.length()):
		var code := value.unicode_at(i)
		var allowed := (code >= 65 and code <= 90) or (code >= 97 and code <= 122) or code == 39 or code == 45 or code == 32
		if not allowed:
			continue
		var character := value.substr(i, 1)
		if capitalize_next and code >= 97 and code <= 122:
			character = character.to_upper()
		elif not capitalize_next and code >= 65 and code <= 90:
			character = character.to_lower()
		cleaned += character
		capitalize_next = code == 32
	return cleaned.strip_edges().substr(0, 15)


func _save_profile(enter_world: bool = false) -> void:
	var character_name := _normalize_legacy_name(name_input.text.strip_edges())
	if character_name.is_empty():
		status_label.text = "Enter a valid character name before saving."
		return
	name_input.text = character_name
	var config := ConfigFile.new()
	config.set_value("character", "profile_version", 2)
	config.set_value("character", "name", character_name)
	config.set_value("character", "class", class_option.get_selected_id())
	config.set_value("character", "stat_seed", _stat_seed)
	config.set_value("character", "eqcol01", (int(appearance_sliders[0].value) << 4) | int(appearance_sliders[1].value))
	config.set_value("character", "eqcol23", (int(appearance_sliders[2].value) << 4) | int(appearance_sliders[3].value))
	config.set_value("character", "name_locked", name_lock.button_pressed)
	config.set_value("character", "class_locked", class_lock.button_pressed)
	var appearance: Array[int] = []
	for slider in appearance_sliders:
		appearance.append(int(slider.value))
	config.set_value("character", "appearance", appearance)
	var error := config.save(SAVE_PATH)
	if error != OK:
		status_label.text = "Could not save the character profile. Error: " + error_string(error)
		return
	_saved_profile = true
	if enter_world:
		status_label.text = "Character saved. Entering the first map..."
		var scene_error := get_tree().change_scene_to_file("res://scenes/first_map.tscn")
		if scene_error != OK:
			status_label.text = "Character saved, but the first map could not be opened: " + error_string(scene_error)
		return
	status_label.text = "Character profile saved. Use Create & Enter World when you are ready to test the first map."


func _return_to_menu() -> void:
	var error := get_tree().change_scene_to_file(MAIN_MENU_SCENE)
	if error != OK:
		push_error("Could not return to the main menu: " + error_string(error))
