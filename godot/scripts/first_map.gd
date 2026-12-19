extends Node3D

const SAVE_PATH := "user://local_player.cfg"

var _player: CharacterBody3D
var _camera: Camera3D
var _camera_yaw := 0.0
var _camera_pitch := -0.22
var _mouse_captured := false
var _hud_layer: CanvasLayer
var _hud_label: Label
var _pause_panel: PanelContainer
var _player_name := "Adventurer"
var _run_started_msec := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run_started_msec = Time.get_ticks_msec()
	_ensure_control_actions()
	_load_player_profile()
	_build_world()
	_build_player()
	_build_hud()
	_update_camera()


func _load_player_profile() -> void:
	var config := ConfigFile.new()
	if config.load(SAVE_PATH) == OK:
		_player_name = str(config.get_value("character", "name", "Adventurer"))


func _build_world() -> void:
	var environment := WorldEnvironment.new()
	var world_environment := Environment.new()
	world_environment.background_mode = Environment.BG_COLOR
	world_environment.background_color = Color("#78869a")
	world_environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world_environment.ambient_light_color = Color("#c8b99c")
	world_environment.ambient_light_energy = 0.8
	world_environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.environment = world_environment
	add_child(environment)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48.0, -32.0, 0.0)
	sun.light_energy = 1.25
	sun.shadow_enabled = true
	add_child(sun)

	_add_box(Vector3(0, -0.5, 0), Vector3(64, 1, 64), Color("#596447"), true, "Ground")
	_add_box(Vector3(0, 3, -32), Vector3(64, 6, 1), Color("#5a5146"), true, "NorthWall")
	_add_box(Vector3(0, 3, 32), Vector3(64, 6, 1), Color("#5a5146"), true, "SouthWall")
	_add_box(Vector3(-32, 3, 0), Vector3(1, 6, 64), Color("#5a5146"), true, "WestWall")
	_add_box(Vector3(32, 3, 0), Vector3(1, 6, 64), Color("#5a5146"), true, "EastWall")

	# A compact first-playable test courtyard: stone path, gate, towers and props.
	_add_box(Vector3(0, 0.04, 0), Vector3(8, 0.12, 42), Color("#9a8b70"), false, "StonePath")
	_add_box(Vector3(0, 3.2, -25), Vector3(12, 6.4, 2), Color("#77614a"), true, "Gatehouse")
	_add_box(Vector3(-7, 4.2, -25), Vector3(2.8, 8.4, 4), Color("#65513f"), true, "GateTowerLeft")
	_add_box(Vector3(7, 4.2, -25), Vector3(2.8, 8.4, 4), Color("#65513f"), true, "GateTowerRight")
	_add_box(Vector3(0, 1.8, -23.8), Vector3(5.2, 3.6, 0.45), Color("#302b2a"), false, "GateOpeningDarkness")

	for x in [-20.0, -12.0, 12.0, 20.0]:
		_add_pillar(Vector3(x, 0, -10), Color("#8a7960"))
		_add_pillar(Vector3(x, 0, 10), Color("#8a7960"))
	for z in [-18.0, -6.0, 8.0, 20.0]:
		_add_crate(Vector3(-7.0, 0, z))
		_add_crate(Vector3(8.5, 0, z - 3.0))
	_add_tree(Vector3(-23, 0, -18))
	_add_tree(Vector3(23, 0, -13))
	_add_tree(Vector3(-23, 0, 17))
	_add_tree(Vector3(23, 0, 19))
	_add_box(Vector3(0, 0.15, 17), Vector3(3.2, 0.3, 2.2), Color("#7b6245"), false, "SpawnPlatform")
	_add_box(Vector3(0, 0.35, 17), Vector3(2.5, 0.12, 1.6), Color("#c49a54"), false, "SpawnInlay")


func _add_box(position: Vector3, dimensions: Vector3, color: Color, collision: bool, object_name: String) -> void:
	var body := StaticBody3D.new() if collision else Node3D.new()
	body.name = object_name
	body.position = position
	add_child(body)
	var mesh_instance := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = dimensions
	mesh_instance.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.92
	mesh_instance.material_override = material
	body.add_child(mesh_instance)
	if collision:
		var shape_node := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = dimensions
		shape_node.shape = shape
		body.add_child(shape_node)


func _add_pillar(position: Vector3, color: Color) -> void:
	var body := StaticBody3D.new()
	body.position = position
	add_child(body)
	var mesh := MeshInstance3D.new()
	var cylinder := CylinderMesh.new()
	cylinder.top_radius = 0.55
	cylinder.bottom_radius = 0.72
	cylinder.height = 3.8
	mesh.mesh = cylinder
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	mesh.material_override = material
	body.add_child(mesh)
	var collision := CollisionShape3D.new()
	var shape := CylinderShape3D.new()
	shape.radius = 0.72
	shape.height = 3.8
	collision.shape = shape
	body.add_child(collision)


func _add_crate(position: Vector3) -> void:
	_add_box(position + Vector3(0, 0.7, 0), Vector3(1.4, 1.4, 1.4), Color("#76513a"), true, "SupplyCrate")


func _add_tree(position: Vector3) -> void:
	var trunk := StaticBody3D.new()
	trunk.position = position + Vector3(0, 1.5, 0)
	add_child(trunk)
	var trunk_mesh := MeshInstance3D.new()
	var trunk_cylinder := CylinderMesh.new()
	trunk_cylinder.top_radius = 0.28
	trunk_cylinder.bottom_radius = 0.42
	trunk_cylinder.height = 3.0
	trunk_mesh.mesh = trunk_cylinder
	var trunk_material := StandardMaterial3D.new()
	trunk_material.albedo_color = Color("#59402c")
	trunk_mesh.material_override = trunk_material
	trunk.add_child(trunk_mesh)
	var crown := MeshInstance3D.new()
	var crown_mesh := SphereMesh.new()
	crown_mesh.radius = 1.8
	crown_mesh.height = 3.2
	crown.mesh = crown_mesh
	crown.position = Vector3(0, 2.0, 0)
	var crown_material := StandardMaterial3D.new()
	crown_material.albedo_color = Color("#526044")
	crown.material_override = crown_material
	trunk.add_child(crown)
	var collision := CollisionShape3D.new()
	var shape := CylinderShape3D.new()
	shape.radius = 0.42
	shape.height = 3.0
	collision.shape = shape
	trunk.add_child(collision)


func _build_player() -> void:
	_player = CharacterBody3D.new()
	_player.name = "PlayerCharacter"
	_player.position = Vector3(0, 1.2, 17)
	add_child(_player)

	var capsule := CapsuleMesh.new()
	capsule.radius = 0.42
	capsule.height = 1.9
	var visual := MeshInstance3D.new()
	visual.name = "TemporaryPlayerModel"
	visual.mesh = capsule
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("#a47b55")
	material.roughness = 0.78
	visual.material_override = material
	visual.position.y = 0.0
	_player.add_child(visual)

	var collision := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.42
	shape.height = 1.9
	collision.shape = shape
	_player.add_child(collision)

	_camera = Camera3D.new()
	_camera.current = true
	_camera.fov = 62.0
	add_child(_camera)


func _build_hud() -> void:
	_hud_layer = CanvasLayer.new()
	add_child(_hud_layer)
	var hud := Control.new()
	hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_hud_layer.add_child(hud)

	var title := Label.new()
	title.text = "SOULFU: KENZORN  /  FIRST MAP TEST"
	title.position = Vector2(24, 18)
	title.add_theme_font_size_override("font_size", 18)
	title.add_theme_color_override("font_color", Color("#f0d5a1"))
	hud.add_child(title)

	_hud_label = Label.new()
	_hud_label.text = _player_name + "  |  WASD: move   SPACE: jump   MOUSE: look   ESC: menu"
	_hud_label.position = Vector2(24, 48)
	_hud_label.add_theme_font_size_override("font_size", 14)
	_hud_label.add_theme_color_override("font_color", Color("#f4eee4"))
	hud.add_child(_hud_label)

	_pause_panel = PanelContainer.new()
	_pause_panel.visible = false
	_pause_panel.set_anchors_preset(Control.PRESET_CENTER)
	_pause_panel.position = Vector2(-180, -100)
	_pause_panel.custom_minimum_size = Vector2(360, 200)
	var panel_style := StyleBoxFlat.new()
	panel_style.bg_color = Color(0.06, 0.04, 0.055, 0.96)
	panel_style.border_color = Color("#c49a54")
	panel_style.set_border_width_all(2)
	panel_style.set_corner_radius_all(8)
	_pause_panel.add_theme_stylebox_override("panel", panel_style)
	hud.add_child(_pause_panel)

	var menu := VBoxContainer.new()
	menu.alignment = BoxContainer.ALIGNMENT_CENTER
	menu.add_theme_constant_override("separation", 12)
	_pause_panel.add_child(menu)
	var pause_title := Label.new()
	pause_title.text = "PAUSED"
	pause_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pause_title.add_theme_font_size_override("font_size", 24)
	pause_title.add_theme_color_override("font_color", Color("#f0d5a1"))
	menu.add_child(pause_title)
	var resume := Button.new()
	resume.text = "Resume"
	resume.pressed.connect(_toggle_pause_menu)
	menu.add_child(resume)
	var leave := Button.new()
	leave.text = "Return to Main Menu"
	leave.pressed.connect(_return_to_main_menu)
	menu.add_child(leave)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		_toggle_pause_menu()
		get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton and event.pressed and not _mouse_captured:
		_capture_mouse()
	elif event is InputEventMouseMotion and _mouse_captured:
		_camera_yaw -= event.relative.x * 0.003
		_camera_pitch = clampf(_camera_pitch - event.relative.y * 0.0025, -0.75, 0.18)


func _physics_process(delta: float) -> void:
	if not is_instance_valid(_player) or get_tree().paused:
		return
	var input_vector := Vector2.ZERO
	input_vector.y = Input.get_action_strength("move_backward") - Input.get_action_strength("move_forward")
	input_vector.x = Input.get_action_strength("move_right") - Input.get_action_strength("move_left")
	input_vector = input_vector.normalized()
	var forward := Vector3(0, 0, -1).rotated(Vector3.UP, _camera_yaw)
	var right := Vector3(1, 0, 0).rotated(Vector3.UP, _camera_yaw)
	var direction := (right * input_vector.x + forward * input_vector.y).normalized()
	var speed := 7.0 if Input.is_action_pressed("run") else 4.5
	_player.velocity.x = direction.x * speed
	_player.velocity.z = direction.z * speed
	if not _player.is_on_floor():
		_player.velocity.y -= 22.0 * delta
	elif Input.is_action_just_pressed("jump"):
		_player.velocity.y = 7.5
	_player.move_and_slide()
	if direction.length_squared() > 0.01:
		_player.rotation.y = atan2(-direction.x, -direction.z)
	_update_camera()


func _process(_delta: float) -> void:
	if is_instance_valid(_camera) and is_instance_valid(_player):
		_update_camera()


func _update_camera() -> void:
	if not is_instance_valid(_camera) or not is_instance_valid(_player):
		return
	var target := _player.global_position + Vector3(0, 1.0, 0)
	var offset := Vector3(0, 2.8, 7.2).rotated(Vector3.UP, _camera_yaw)
	offset = offset.rotated(Vector3.RIGHT.rotated(Vector3.UP, _camera_yaw), _camera_pitch)
	_camera.global_position = target + offset
	_camera.look_at(target, Vector3.UP)



func _ensure_control_actions() -> void:
	var defaults := {"move_forward":KEY_W, "move_backward":KEY_S, "move_left":KEY_A, "move_right":KEY_D, "jump":KEY_SPACE, "run":KEY_SHIFT}
	var config := ConfigFile.new()
	config.load("user://settings.cfg")
	for action_name in defaults:
		if not InputMap.has_action(action_name):
			InputMap.add_action(action_name)
		if InputMap.action_get_events(action_name).is_empty():
			var key_event := InputEventKey.new()
			key_event.physical_keycode = int(config.get_value("controls", action_name, defaults[action_name]))
			InputMap.action_add_event(action_name, key_event)


func _record_local_score() -> void:
	var elapsed := maxi(1, int((Time.get_ticks_msec() - _run_started_msec) / 1000))
	var config := ConfigFile.new()
	config.load("user://high_scores.cfg")
	var records: Array = config.get_value("scores", "runs", [])
	records.append(elapsed)
	records.sort()
	while records.size() > 20:
		records.pop_front()
	config.set_value("scores", "runs", records)
	config.save("user://high_scores.cfg")


func _capture_mouse() -> void:
	_mouse_captured = true
	Input.set_mouse_mode(Input.MOUSE_MODE_CAPTURED)


func _toggle_pause_menu() -> void:
	var paused := not _pause_panel.visible
	_pause_panel.visible = paused
	get_tree().paused = paused
	if paused:
		Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
		_mouse_captured = false
	else:
		_capture_mouse()


func _return_to_main_menu() -> void:
	_record_local_score()
	get_tree().paused = false
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	get_tree().change_scene_to_file("res://scenes/main_menu.tscn")
