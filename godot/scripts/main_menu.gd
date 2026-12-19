extends Control

const DESIGN_SIZE := Vector2(1640.0, 984.0)
const BACKGROUND_PARTS := [
	"res://assets/reference/menu-main-clean.webp.b64.part01",
	"res://assets/reference/menu-main-clean.webp.b64.part02",
	"res://assets/reference/menu-main-clean.webp.b64.part03",
	"res://assets/reference/menu-main-clean.webp.b64.part04",
	"res://assets/reference/menu-main-clean.webp.b64.part05",
	"res://assets/reference/menu-main-clean.webp.b64.part06",
	"res://assets/reference/menu-main-clean.webp.b64.part07",
	"res://assets/reference/menu-main-clean.webp.b64.part08",
	"res://assets/reference/menu-main-clean.webp.b64.part09",
	"res://assets/reference/menu-main-clean.webp.b64.part10",
	"res://assets/reference/menu-main-clean.webp.b64.part11",
	"res://assets/reference/menu-main-clean.webp.b64.part12",
	"res://assets/reference/menu-main-clean.webp.b64.part13",
	"res://assets/reference/menu-main-clean.webp.b64.part14",
	"res://assets/reference/menu-main-clean.webp.b64.part15",
	"res://assets/reference/menu-main-clean.webp.b64.part16",
	"res://assets/reference/menu-main-clean.webp.b64.part17",
	"res://assets/reference/menu-main-clean.webp.b64.part18",
	"res://assets/reference/menu-main-clean.webp.b64.part19",
	"res://assets/reference/menu-main-clean.webp.b64.part20",
	"res://assets/reference/menu-main-clean.webp.b64.part21",
	"res://assets/reference/menu-main-clean.webp.b64.part22",
	"res://assets/reference/menu-main-clean.webp.b64.part23",
	"res://assets/reference/menu-main-clean.webp.b64.part24",
	"res://assets/reference/menu-main-clean.webp.b64.part25",
	"res://assets/reference/menu-main-clean.webp.b64.part26",
	"res://assets/reference/menu-main-clean.webp.b64.part27",
	"res://assets/reference/menu-main-clean.webp.b64.part28",
	"res://assets/reference/menu-main-clean.webp.b64.part29",
	"res://assets/reference/menu-main-clean.webp.b64.part30",
	"res://assets/reference/menu-main-clean.webp.b64.part31",
	"res://assets/reference/menu-main-clean.webp.b64.part32",
	"res://assets/reference/menu-main-clean.webp.b64.part33",
	"res://assets/reference/menu-main-clean.webp.b64.part34",
	"res://assets/reference/menu-main-clean.webp.b64.part35",
	"res://assets/reference/menu-main-clean.webp.b64.part36",
	"res://assets/reference/menu-main-clean.webp.b64.part37",
	"res://assets/reference/menu-main-clean.webp.b64.part38",
	"res://assets/reference/menu-main-clean.webp.b64.part39",
	"res://assets/reference/menu-main-clean.webp.b64.part40",
	"res://assets/reference/menu-main-clean.webp.b64.part41",
	"res://assets/reference/menu-main-clean.webp.b64.part42",
	"res://assets/reference/menu-main-clean.webp.b64.part43",
	"res://assets/reference/menu-main-clean.webp.b64.part44",
	"res://assets/reference/menu-main-clean.webp.b64.part45",
	"res://assets/reference/menu-main-clean.webp.b64.part46",
	"res://assets/reference/menu-main-clean.webp.b64.part47",
	"res://assets/reference/menu-main-clean.webp.b64.part48",
	"res://assets/reference/menu-main-clean.webp.b64.part49",
	"res://assets/reference/menu-main-clean.webp.b64.part50",
	"res://assets/reference/menu-main-clean.webp.b64.part51",
	"res://assets/reference/menu-main-clean.webp.b64.part52",
	"res://assets/reference/menu-main-clean.webp.b64.part53",
	"res://assets/reference/menu-main-clean.webp.b64.part54",
	"res://assets/reference/menu-main-clean.webp.b64.part55",
	"res://assets/reference/menu-main-clean.webp.b64.part56",
	"res://assets/reference/menu-main-clean.webp.b64.part57",
	"res://assets/reference/menu-main-clean.webp.b64.part58",
	"res://assets/reference/menu-main-clean.webp.b64.part59",
	"res://assets/reference/menu-main-clean.webp.b64.part60",
	"res://assets/reference/menu-main-clean.webp.b64.part61",
	"res://assets/reference/menu-main-clean.webp.b64.part62",
	"res://assets/reference/menu-main-clean.webp.b64.part63",
	"res://assets/reference/menu-main-clean.webp.b64.part64",
	"res://assets/reference/menu-main-clean.webp.b64.part65",
	"res://assets/reference/menu-main-clean.webp.b64.part66"
]

const MENU_ITEMS: Array[Dictionary] = [
	{"id": "local_game", "label": "Local Game", "rect": Rect2(636, 301, 386, 45), "message": "The Local Game screen is not connected yet."},
	{"id": "load_game", "label": "Load Game", "rect": Rect2(636, 352, 386, 45), "message": "The Load Game screen is not connected yet."},
	{"id": "network_game", "label": "Network Game", "rect": Rect2(636, 403, 386, 45), "message": "The Network Game screen is not connected yet."},
	{"id": "settings", "label": "Settings", "rect": Rect2(636, 454, 386, 45), "message": "The Settings screen is not connected yet."},
	{"id": "controls", "label": "Controls", "rect": Rect2(636, 503, 386, 45), "message": "The Controls screen is not connected yet."},
	{"id": "its_free", "label": "It's Free!", "rect": Rect2(636, 553, 386, 45), "message": "The information screen is not connected yet."},
	{"id": "high_scores", "label": "High Scores", "rect": Rect2(636, 604, 386, 45), "message": "The High Scores screen is not connected yet."},
	{"id": "quit", "label": "Quit", "rect": Rect2(636, 654, 386, 45), "message": ""}
]

var _background: TextureRect
var _status_panel: PanelContainer
var _status_label: Label
var _menu_buttons: Array[Button] = []
var _modal_overlay: ColorRect
var _modal_panel: PanelContainer
var _modal_body: VBoxContainer
const SETTINGS_PATH := "user://settings.cfg"
const PLAYER_SAVE_PATH := "user://local_player.cfg"


func _ready() -> void:
	_ensure_control_actions()
	_apply_saved_settings()
	mouse_filter = Control.MOUSE_FILTER_STOP
	_build_background()
	_build_menu_buttons()
	_build_status_panel()
	_layout_menu()
	get_viewport().size_changed.connect(_layout_menu)



func _apply_saved_settings() -> void:
	var config := ConfigFile.new()
	if config.load(SETTINGS_PATH) != OK:
		return
	var percent := float(config.get_value("audio", "master_percent", 80))
	var bus := AudioServer.get_bus_index("Master")
	if bus >= 0:
		AudioServer.set_bus_volume_db(bus, -80.0 if percent <= 0.0 else linear_to_db(percent / 100.0))
	var fullscreen := bool(config.get_value("display", "fullscreen", false))
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if fullscreen else DisplayServer.WINDOW_MODE_WINDOWED)


func _build_background() -> void:
	_background = TextureRect.new()
	_background.name = "ReferenceBackground"
	_background.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_background.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_background.stretch_mode = TextureRect.STRETCH_SCALE
	_background.mouse_filter = Control.MOUSE_FILTER_IGNORE

	var reference_texture := _load_reference_texture()
	if reference_texture == null:
		push_error("Could not reconstruct the menu reference image from its source segments.")
	else:
		_background.texture = reference_texture

	add_child(_background)
	move_child(_background, 0)


func _load_reference_texture() -> Texture2D:
	var encoded_parts := PackedStringArray()
	for part_path: String in BACKGROUND_PARTS:
		var file: FileAccess = FileAccess.open(part_path, FileAccess.READ)
		if file == null:
			push_error("Could not open menu image segment: " + part_path)
			return null
		encoded_parts.append(file.get_as_text())
		file.close()

	var image_bytes: PackedByteArray = Marshalls.base64_to_raw("".join(encoded_parts))
	var image := Image.new()
	var load_error: Error = image.load_webp_from_buffer(image_bytes)
	if load_error != OK:
		push_error("Could not decode the menu WebP image. Error code: " + str(load_error))
		return null
	return ImageTexture.create_from_image(image)


func _build_menu_buttons() -> void:
	for item: Dictionary in MENU_ITEMS:
		var button := Button.new()
		button.name = "Hitbox_" + String(item["id"])
		button.text = ""
		button.tooltip_text = String(item["label"])
		button.focus_mode = Control.FOCUS_ALL
		button.mouse_filter = Control.MOUSE_FILTER_STOP
		button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		button.flat = false
		# The artwork is the neutral state; only the live mouse-over draws this warm glow.
		button.add_theme_stylebox_override("normal", _make_button_style(Color(0.0, 0.0, 0.0, 0.0), Color(0.0, 0.0, 0.0, 0.0), 0))
		button.add_theme_stylebox_override("hover", _make_button_style(Color(0.30, 0.12, 0.025, 0.10), Color(1.0, 0.78, 0.30, 0.78), 1, Color(1.0, 0.68, 0.20, 0.38), 3))
		button.add_theme_stylebox_override("pressed", _make_button_style(Color(0.38, 0.16, 0.025, 0.18), Color(1.0, 0.84, 0.42, 0.92), 2, Color(1.0, 0.68, 0.20, 0.48), 4))
		# Keep keyboard focus from looking like a permanently hovered button.
		button.add_theme_stylebox_override("focus", _make_button_style(Color(0.0, 0.0, 0.0, 0.0), Color(0.0, 0.0, 0.0, 0.0), 0))
		button.pressed.connect(_on_menu_item_pressed.bind(String(item["id"]), String(item["label"]), String(item["message"])))
		add_child(button)
		_menu_buttons.append(button)


func _make_button_style(
	fill_color: Color,
	border_color: Color,
	border_width: int,
	glow_color: Color = Color(0.0, 0.0, 0.0, 0.0),
	glow_size: int = 0
) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill_color
	style.border_color = border_color
	style.set_border_width_all(border_width)
	style.set_corner_radius_all(7)
	style.shadow_color = glow_color
	style.shadow_size = glow_size
	style.shadow_offset = Vector2.ZERO
	style.anti_aliasing = true
	return style


func _build_status_panel() -> void:
	_status_panel = PanelContainer.new()
	_status_panel.name = "ActionStatus"
	_status_panel.visible = false
	var panel_style := StyleBoxFlat.new()
	panel_style.bg_color = Color(0.055, 0.045, 0.075, 0.92)
	panel_style.border_color = Color(0.55, 0.43, 0.72, 0.85)
	panel_style.set_border_width_all(1)
	panel_style.set_corner_radius_all(5)
	panel_style.content_margin_left = 18
	panel_style.content_margin_right = 18
	panel_style.content_margin_top = 8
	panel_style.content_margin_bottom = 8
	_status_panel.add_theme_stylebox_override("panel", panel_style)

	_status_label = Label.new()
	_status_label.name = "Message"
	_status_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_status_label.add_theme_color_override("font_color", Color(0.96, 0.93, 1.0, 1.0))
	_status_label.add_theme_font_size_override("font_size", 16)
	_status_panel.add_child(_status_label)
	add_child(_status_panel)


func _layout_menu() -> void:
	if not is_node_ready():
		return
	var viewport_size := get_viewport_rect().size
	if viewport_size.x <= 0.0 or viewport_size.y <= 0.0:
		viewport_size = DESIGN_SIZE
	var scale_factor := viewport_size / DESIGN_SIZE

	for index in range(min(_menu_buttons.size(), MENU_ITEMS.size())):
		var rect: Rect2 = MENU_ITEMS[index]["rect"]
		var button := _menu_buttons[index]
		button.position = rect.position * scale_factor
		button.size = rect.size * scale_factor

	if is_instance_valid(_status_panel):
		var panel_width: float = minf(620.0, viewport_size.x - 48.0)
		_status_panel.position = Vector2((viewport_size.x - panel_width) * 0.5, viewport_size.y - 74.0)
		_status_panel.size = Vector2(panel_width, 44.0)


func _on_menu_item_pressed(action_id: String, label: String, _message: String) -> void:
	if action_id == "quit":
		get_tree().quit()
		return
	if action_id == "local_game":
		_open_local_game()
		return
	if action_id == "load_game":
		_open_load_game()
		return
	if action_id == "settings":
		_open_settings()
		return
	if action_id == "controls":
		_open_controls()
		return
	if action_id == "high_scores":
		_open_high_scores()
		return
	if action_id == "its_free":
		_open_niceware()
		return
	if action_id == "network_game":
		_open_network_game()
		return
	_show_information(label.to_upper(), "This section is being reconstructed.")


func _open_local_game() -> void:
	var error := get_tree().change_scene_to_file("res://scenes/local_game_setup.tscn")
	if error != OK:
		push_error("Could not open Local Game setup: " + error_string(error))


func _open_load_game() -> void:
	var config := ConfigFile.new()
	if config.load(PLAYER_SAVE_PATH) != OK:
		_show_information("LOAD GAME", "No saved character was found. Choose Local Game to create your first character.")
		return
	# Reopen the character setup with the saved profile loaded. The player can
	# review it and explicitly continue into the world using the setup screen.
	var error := get_tree().change_scene_to_file("res://scenes/local_game_setup.tscn")
	if error != OK:
		push_error("Could not open the saved character profile: " + error_string(error))


func _show_information(title_text: String, body_text: String) -> void:
	_build_modal(title_text, body_text)


func _open_niceware() -> void:
	_build_modal("BE NICE", "Enter the original NICEWARE phrase to unlock all eight character classes for this game session.")
	var phrase_input := LineEdit.new()
	phrase_input.placeholder_text = "Enter the phrase"
	phrase_input.max_length = 64
	phrase_input.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_modal_body.add_child(phrase_input)
	var feedback := Label.new()
	feedback.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	feedback.add_theme_color_override("font_color", Color("#e8c98e"))
	_modal_body.add_child(feedback)
	var submit := Button.new()
	submit.text = "Unlock classes"
	submit.custom_minimum_size.y = 42
	submit.pressed.connect(func() -> void:
		if SessionState.try_unlock(phrase_input.text):
			feedback.text = "NICEWARE accepted. All eight classes are now available until the game closes."
			submit.disabled = true
		else:
			feedback.text = "That phrase is not correct. Check the wording and try again."
	)
	_modal_body.add_child(submit)
	phrase_input.text_submitted.connect(func(_value: String) -> void: submit.emit_signal("pressed"))
	phrase_input.grab_focus()


func _open_controls() -> void:
	_build_modal("CONTROLS", "Select a binding, then press the new key. Press Escape to cancel. Duplicate bindings are not allowed.")
	var actions := {"Move Forward":"move_forward", "Move Backward":"move_backward", "Move Left":"move_left", "Move Right":"move_right", "Jump":"jump", "Run":"run"}
	for label_text in actions:
		var row := HBoxContainer.new()
		_modal_body.add_child(row)
		var label := Label.new()
		label.text = label_text
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(label)
		var action_name: String = actions[label_text]
		var key_button := Button.new()
		key_button.text = _get_action_key_name(action_name)
		key_button.custom_minimum_size = Vector2(130, 38)
		key_button.pressed.connect(_begin_rebind.bind(action_name, key_button))
		row.add_child(key_button)
	var reset := Button.new()
	reset.text = "Restore defaults"
	reset.pressed.connect(_reset_controls)
	_modal_body.add_child(reset)


var _waiting_action := ""
var _waiting_button: Button


func _get_action_key_name(action_name: String) -> String:
	if not InputMap.has_action(action_name):
		return "Unassigned"
	for event in InputMap.action_get_events(action_name):
		if event is InputEventKey:
			return OS.get_keycode_string(event.physical_keycode if event.physical_keycode != 0 else event.keycode)
	return "Unassigned"


func _begin_rebind(action_name: String, button: Button) -> void:
	_waiting_action = action_name
	_waiting_button = button
	button.text = "Press a key..."


func _input(event: InputEvent) -> void:
	if _waiting_action.is_empty():
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			if is_instance_valid(_waiting_button):
				_waiting_button.text = _get_action_key_name(_waiting_action)
			_waiting_action = ""
			_waiting_button = null
			get_viewport().set_input_as_handled()
			return
		var physical_code: int = event.physical_keycode if event.physical_keycode != 0 else event.keycode
		for other_action in ["move_forward", "move_backward", "move_left", "move_right", "jump", "run"]:
			if other_action == _waiting_action:
				continue
			for existing_event in InputMap.action_get_events(other_action):
				if existing_event is InputEventKey:
					var existing_code: int = existing_event.physical_keycode if existing_event.physical_keycode != 0 else existing_event.keycode
					if existing_code == physical_code:
						if is_instance_valid(_waiting_button):
							_waiting_button.text = _get_action_key_name(_waiting_action)
						_show_control_feedback("That key is already assigned to " + other_action.replace("_", " ") + ". Choose another key.")
						_waiting_action = ""
						_waiting_button = null
						get_viewport().set_input_as_handled()
						return
		var key_event := InputEventKey.new()
		key_event.physical_keycode = event.physical_keycode
		key_event.keycode = event.keycode
		InputMap.action_erase_events(_waiting_action)
		InputMap.action_add_event(_waiting_action, key_event)
		var config := ConfigFile.new()
		config.load(SETTINGS_PATH)
		config.set_value("controls", _waiting_action, physical_code)
		var save_error := config.save(SETTINGS_PATH)
		if save_error != OK:
			push_error("Could not save control binding: " + error_string(save_error))
		if is_instance_valid(_waiting_button):
			_waiting_button.text = _get_action_key_name(_waiting_action)
		_waiting_action = ""
		_waiting_button = null
		get_viewport().set_input_as_handled()


func _show_control_feedback(message: String) -> void:
	if is_instance_valid(_modal_body):
		for child in _modal_body.get_children():
			if child is Label and child.name == "ControlFeedback":
				child.text = message
				return
		var feedback := Label.new()
		feedback.name = "ControlFeedback"
		feedback.text = message
		feedback.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		feedback.add_theme_color_override("font_color", Color("#e8c98e"))
		_modal_body.add_child(feedback)


func _reset_controls() -> void:
	var defaults := {"move_forward":KEY_W, "move_backward":KEY_S, "move_left":KEY_A, "move_right":KEY_D, "jump":KEY_SPACE, "run":KEY_SHIFT}
	var config := ConfigFile.new()
	config.load("user://settings.cfg")
	for action_name in defaults:
		InputMap.action_erase_events(action_name)
		var key_event := InputEventKey.new()
		key_event.physical_keycode = defaults[action_name]
		InputMap.action_add_event(action_name, key_event)
		config.set_value("controls", action_name, defaults[action_name])
	config.save("user://settings.cfg")
	_close_modal()
	_open_controls()


func _ensure_control_actions() -> void:
	var defaults := {"move_forward":KEY_W, "move_backward":KEY_S, "move_left":KEY_A, "move_right":KEY_D, "jump":KEY_SPACE, "run":KEY_SHIFT}
	var config := ConfigFile.new()
	config.load("user://settings.cfg")
	for action_name in defaults:
		if not InputMap.has_action(action_name):
			InputMap.add_action(action_name)
		var saved_key := int(config.get_value("controls", action_name, defaults[action_name]))
		InputMap.action_erase_events(action_name)
		var key_event := InputEventKey.new()
		key_event.physical_keycode = saved_key
		InputMap.action_add_event(action_name, key_event)


func _open_high_scores() -> void:
	var config := ConfigFile.new()
	config.load("user://high_scores.cfg")
	var records: Array = config.get_value("scores", "runs", [])
	var body := "LOCAL SESSION RECORDS\\n\\n"
	if records.is_empty():
		body += "No sessions have been recorded yet. Enter the first map and choose Return to Main Menu to save a session record."
	else:
		records.sort()
		records.reverse()
		body += "Longest sessions first\\n\\n"
		for i in range(mini(records.size(), 10)):
			var total_seconds := int(records[i])
			var minutes := int(total_seconds / 60)
			var seconds := total_seconds % 60
			body += "%02d. %02d:%02d\\n" % [i + 1, minutes, seconds]
	_build_modal("HIGH SCORES", body)
	var clear_button := Button.new()
	clear_button.text = "Clear local records"
	clear_button.pressed.connect(_clear_high_scores)
	_modal_body.add_child(clear_button)


func _clear_high_scores() -> void:
	var config := ConfigFile.new()
	config.set_value("scores", "runs", [])
	var error := config.save("user://high_scores.cfg")
	if error != OK:
		push_error("Could not clear local session records: " + error_string(error))
	_close_modal()
	_open_high_scores()


func _open_network_game() -> void:
	_build_modal("NETWORK GAME", "LAN connection test using ENet. Host a session or connect to a host on your local network. This establishes a network session; gameplay synchronization is still under development.")
	var address := LineEdit.new()
	address.placeholder_text = "Host IP (for example 192.168.1.10)"
	address.text = "127.0.0.1"
	_modal_body.add_child(address)
	var port := SpinBox.new()
	port.min_value = 1024
	port.max_value = 65535
	port.value = 24567
	_modal_body.add_child(port)
	var feedback := Label.new()
	feedback.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_modal_body.add_child(feedback)
	var host_button := Button.new()
	host_button.text = "Host LAN session"
	host_button.pressed.connect(func() -> void:
		var peer := ENetMultiplayerPeer.new()
		var err := peer.create_server(int(port.value), 8)
		if err == OK:
			multiplayer.multiplayer_peer = peer
			feedback.text = "LAN session hosted on UDP port %d. Share your local IP with players." % int(port.value)
		else:
			feedback.text = "Could not host session: " + error_string(err)
	)
	_modal_body.add_child(host_button)
	var join_button := Button.new()
	join_button.text = "Join LAN session"
	join_button.pressed.connect(func() -> void:
		var peer := ENetMultiplayerPeer.new()
		var err := peer.create_client(address.text.strip_edges(), int(port.value))
		if err == OK:
			multiplayer.multiplayer_peer = peer
			feedback.text = "Connecting to %s:%d..." % [address.text, int(port.value)]
		else:
			feedback.text = "Could not start connection: " + error_string(err)
	)
	_modal_body.add_child(join_button)
	multiplayer.connected_to_server.connect(func() -> void: feedback.text = "Connected to LAN host.")
	multiplayer.connection_failed.connect(func() -> void: feedback.text = "Connection failed. Check the host IP, port and firewall.")
	multiplayer.server_disconnected.connect(func() -> void: feedback.text = "Disconnected from host.")


func _open_settings() -> void:
	_build_modal("SETTINGS", "Adjust the basic options for this test build.")
	var config := ConfigFile.new()
	config.load(SETTINGS_PATH)
	var volume_label := Label.new()
	volume_label.text = "Master volume"
	volume_label.add_theme_color_override("font_color", Color("#eadcc8"))
	_modal_body.add_child(volume_label)
	var volume := HSlider.new()
	volume.min_value = 0
	volume.max_value = 100
	volume.step = 1
	volume.value = float(config.get_value("audio", "master_percent", 80))
	volume.value_changed.connect(_save_master_volume)
	_modal_body.add_child(volume)
	var fullscreen := CheckButton.new()
	fullscreen.text = "Fullscreen"
	fullscreen.button_pressed = DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
	fullscreen.toggled.connect(_set_fullscreen)
	_modal_body.add_child(fullscreen)
	var note := Label.new()
	note.text = "Options are saved locally on this computer."
	note.add_theme_color_override("font_color", Color("#b9aa98"))
	_modal_body.add_child(note)


func _build_modal(title_text: String, body_text: String) -> void:
	_close_modal()
	_modal_overlay = ColorRect.new()
	_modal_overlay.name = "MenuModalOverlay"
	_modal_overlay.color = Color(0.015, 0.01, 0.025, 0.78)
	_modal_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_modal_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_modal_overlay)

	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_modal_overlay.add_child(center)

	_modal_panel = PanelContainer.new()
	_modal_panel.custom_minimum_size = Vector2(560, 320)
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.075, 0.045, 0.065, 0.99)
	style.border_color = Color("#c49a54")
	style.set_border_width_all(3)
	style.set_corner_radius_all(8)
	style.content_margin_left = 28
	style.content_margin_right = 28
	style.content_margin_top = 24
	style.content_margin_bottom = 24
	_modal_panel.add_theme_stylebox_override("panel", style)
	center.add_child(_modal_panel)

	_modal_body = VBoxContainer.new()
	_modal_body.add_theme_constant_override("separation", 16)
	_modal_panel.add_child(_modal_body)

	var heading := Label.new()
	heading.text = title_text
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	heading.add_theme_font_size_override("font_size", 25)
	heading.add_theme_color_override("font_color", Color("#f0c36d"))
	_modal_body.add_child(heading)

	var body := Label.new()
	body.text = body_text
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_font_size_override("font_size", 16)
	body.add_theme_color_override("font_color", Color("#eee4d8"))
	_modal_body.add_child(body)

	var close := Button.new()
	close.text = "Back"
	close.custom_minimum_size.y = 42
	close.pressed.connect(_close_modal)
	_modal_body.add_child(close)


func _close_modal() -> void:
	if is_instance_valid(_modal_overlay):
		_modal_overlay.queue_free()
	_modal_overlay = null
	_modal_panel = null
	_modal_body = null


func _save_master_volume(value: float) -> void:
	var config := ConfigFile.new()
	config.load(SETTINGS_PATH)
	config.set_value("audio", "master_percent", int(value))
	config.save(SETTINGS_PATH)
	if AudioServer.get_bus_index("Master") >= 0:
		AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Master"), -80.0 if value <= 0.0 else linear_to_db(value / 100.0))


func _set_fullscreen(enabled: bool) -> void:
	var config := ConfigFile.new()
	config.load(SETTINGS_PATH)
	config.set_value("display", "fullscreen", enabled)
	config.save(SETTINGS_PATH)
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if enabled else DisplayServer.WINDOW_MODE_WINDOWED)
