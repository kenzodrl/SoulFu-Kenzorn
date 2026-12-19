extends Control
class_name KenzornMainMenu

signal action_requested(action_id: StringName)

const DESIGN_SIZE := Vector2(1672.0, 941.0)
const BACKGROUND_PATH := "res://assets/reference/menu-main.png"

# Click targets are calibrated against the user's supplied 1672x941 reference.
# The background artwork contains the labels; controls stay visually transparent.
const MENU_ACTIONS := [
	{"id": &"local_game", "label": "Local Game", "rect": Rect2(625, 272, 410, 45)},
	{"id": &"load_game", "label": "Load Game", "rect": Rect2(625, 319, 410, 45)},
	{"id": &"network_game", "label": "Network Game", "rect": Rect2(625, 367, 410, 39)},
	{"id": &"settings", "label": "Settings", "rect": Rect2(625, 407, 410, 48)},
	{"id": &"controls", "label": "Controls", "rect": Rect2(625, 458, 410, 40)},
	{"id": &"credits", "label": "It's Free!", "rect": Rect2(625, 501, 410, 43)},
	{"id": &"high_scores", "label": "High Scores", "rect": Rect2(625, 548, 410, 42)},
	{"id": &"quit", "label": "Quit", "rect": Rect2(625, 593, 410, 43)}
]

var _background: TextureRect
var _menu_buttons: Array[Button] = []
var _status: Label


func _ready() -> void:
	_build_background()
	_build_menu_controls()
	_build_status()
	resized.connect(_layout_controls)
	_layout_controls()


func _build_background() -> void:
	_background = TextureRect.new()
	_background.name = "ReferenceArtwork"
	_background.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_background.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_background.stretch_mode = TextureRect.STRETCH_SCALE
	_background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_background)

	if ResourceLoader.exists(BACKGROUND_PATH):
		_background.texture = load(BACKGROUND_PATH)
	else:
		# Deliberate fallback while the approved artwork is being imported.
		# It is not presented as the finished menu art.
		_background.modulate = Color(0.18, 0.13, 0.24, 1.0)


func _build_menu_controls() -> void:
	for action in MENU_ACTIONS:
		var button := Button.new()
		button.name = "Action_" + String(action.id)
		button.text = ""
		button.tooltip_text = action.label
		button.focus_mode = Control.FOCUS_ALL
		button.flat = true
		button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		button.add_theme_stylebox_override("normal", _make_button_style(Color(0, 0, 0, 0)))
		button.add_theme_stylebox_override("hover", _make_button_style(Color(1.0, 0.72, 0.22, 0.18)))
		button.add_theme_stylebox_override("pressed", _make_button_style(Color(0.55, 0.16, 0.08, 0.38)))
		button.add_theme_stylebox_override("focus", _make_button_style(Color(1.0, 0.83, 0.42, 0.25)))
		button.pressed.connect(_on_action_pressed.bind(action.id))
		add_child(button)
		_menu_buttons.append(button)


func _make_button_style(fill: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = Color(1.0, 0.82, 0.42, 0.85)
	style.set_border_width_all(2)
	style.set_corner_radius_all(5)
	return style


func _build_status() -> void:
	_status = Label.new()
	_status.name = "ActionStatus"
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_status.add_theme_color_override("font_color", Color(1.0, 0.9, 0.67))
	_status.add_theme_font_size_override("font_size", 18)
	_status.text = ""
	_status.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_status)


func _layout_controls() -> void:
	if _menu_buttons.is_empty():
		return

	var scale_factor := min(size.x / DESIGN_SIZE.x, size.y / DESIGN_SIZE.y)
	var rendered_size := DESIGN_SIZE * scale_factor
	var offset := (size - rendered_size) * 0.5

	for index in range(MENU_ACTIONS.size()):
		var design_rect: Rect2 = MENU_ACTIONS[index].rect
		var button := _menu_buttons[index]
		button.position = offset + design_rect.position * scale_factor
		button.size = design_rect.size * scale_factor

	_status.position = Vector2(offset.x + 500.0 * scale_factor, offset.y + 850.0 * scale_factor)
	_status.size = Vector2(672.0 * scale_factor, 38.0 * scale_factor)


func _on_action_pressed(action_id: StringName) -> void:
	action_requested.emit(action_id)
	_status.text = _status_for_action(action_id)


func _status_for_action(action_id: StringName) -> String:
	match action_id:
		&"local_game":
			return "Local Game — fluxo de jogo a integrar."
		&"load_game":
			return "Load Game — sistema de saves a integrar."
		&"network_game":
			return "Network Game — rede a integrar."
		&"settings":
			return "Settings — configurações a integrar."
		&"controls":
			return "Controls — mapeamento a integrar."
		&"credits":
			return "SoulFu: Kenzorn — edição comunitária."
		&"high_scores":
			return "High Scores — pontuações a integrar."
		&"quit":
			get_tree().quit()
			return ""
		_:
			return ""
