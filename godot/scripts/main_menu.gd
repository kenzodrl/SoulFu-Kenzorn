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


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	_build_background()
	_build_menu_buttons()
	_build_status_panel()
	_layout_menu()
	get_viewport().size_changed.connect(_layout_menu)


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


func _on_menu_item_pressed(action_id: String, label: String, message: String) -> void:
	if action_id == "quit":
		get_tree().quit()
		return
	if action_id == "local_game":
		var error := get_tree().change_scene_to_file("res://scenes/local_game_setup.tscn")
		if error != OK:
			push_error("Could not open Local Game setup: " + error_string(error))
		return
	_status_label.text = message if not message.is_empty() else label
	_status_panel.visible = true
