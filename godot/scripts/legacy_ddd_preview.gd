extends Node3D

const MODEL_DATA_PATH := "res://assets/legacy/player_full.ddd.b64"
const EXPECTED_MODEL_BYTES := 12766
const COORDINATE_SCALE := 1.0 / 4096.0

var _pivot: Node3D
var _model_instance: MeshInstance3D
var _camera: Camera3D
var _model_ready := false
var _pending_appearance := [6, 6, 6, 0]
var _rotation_speed := 0.32


func _ready() -> void:
	print("PREVIEW TRACE: ready begin")
	_build_stage()
	print("PREVIEW TRACE: stage built")
	var model_bytes := _load_model_bytes()
	if model_bytes.is_empty():
		push_error("Could not load the original SoulFu player model.")
		return
	print("PREVIEW TRACE: model bytes loaded ", model_bytes.size())
	var mesh := _parse_ddd_mesh(model_bytes)
	print("PREVIEW TRACE: parser returned ", mesh != null)
	if mesh == null:
		push_error("The original SoulFu player model could not be parsed.")
		return
	var parsed_surfaces := mesh.get_surface_count()
	print("PREVIEW TRACE: surface count ", parsed_surfaces)
	if parsed_surfaces == 0:
		push_error("The original SoulFu player model contains no drawable surfaces.")
		return
	_model_instance = MeshInstance3D.new()
	_model_instance.name = "OriginalSoulFuPlayerMesh"
	_model_instance.mesh = mesh
	print("PREVIEW TRACE: mesh assigned")
	_model_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_pivot.add_child(_model_instance)
	_center_model(mesh)
	print("PREVIEW TRACE: model centered")
	_model_ready = true
	_apply_appearance()


func _process(delta: float) -> void:
	if is_instance_valid(_pivot):
		_pivot.rotate_y(delta * _rotation_speed)


func _build_stage() -> void:
	var environment := WorldEnvironment.new()
	var world := Environment.new()
	world.background_mode = Environment.BG_COLOR
	world.background_color = Color(0.015, 0.012, 0.022, 0.0)
	world.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.ambient_light_color = Color(0.42, 0.34, 0.28)
	world.ambient_light_energy = 0.75
	environment.environment = world
	add_child(environment)

	var key_light := DirectionalLight3D.new()
	key_light.rotation_degrees = Vector3(-32.0, -28.0, 0.0)
	key_light.light_energy = 1.35
	key_light.shadow_enabled = false
	add_child(key_light)

	var fill_light := OmniLight3D.new()
	fill_light.position = Vector3(-3.0, 2.5, 4.0)
	fill_light.light_energy = 0.55
	fill_light.omni_range = 12.0
	fill_light.shadow_enabled = false
	add_child(fill_light)

	_camera = Camera3D.new()
	_camera.position = Vector3(0.0, 3.0, 13.0)
	_camera.fov = 32.0
	add_child(_camera)
	_camera.current = true
	_camera.look_at(Vector3(0.0, 3.0, 0.0), Vector3.UP)

	_pivot = Node3D.new()
	_pivot.name = "CharacterPivot"
	add_child(_pivot)


func _load_model_bytes() -> PackedByteArray:
	var file := FileAccess.open(MODEL_DATA_PATH, FileAccess.READ)
	if file == null:
		return PackedByteArray()
	var encoded := file.get_as_text().replace("\n", "").replace("\r", "").strip_edges()
	var decoded := Marshalls.base64_to_raw(encoded)
	if decoded.size() != EXPECTED_MODEL_BYTES:
		push_error("Original player model size mismatch: " + str(decoded.size()))
		return PackedByteArray()
	return decoded


func _read_u16(data: PackedByteArray, offset: int) -> int:
	return (int(data[offset]) << 8) | int(data[offset + 1])


func _read_i16(data: PackedByteArray, offset: int) -> int:
	var value := _read_u16(data, offset)
	return value - 65536 if value > 32767 else value


func _parse_ddd_mesh(data: PackedByteArray) -> ArrayMesh:
	if data.size() < 20:
		return null

	var offset := 0
	var _model_scale := _read_u16(data, offset)
	offset += 2
	var flags := _read_u16(data, offset)
	offset += 2
	offset += 1 # Padding
	var base_model_count := int(data[offset])
	offset += 1
	offset += 2 # Bone frame count
	offset += 4 # Shadow texture indices

	# The full-player preview model uses internal bone frames.
	if (flags & 0x4000) != 0:
		offset += 8

	if base_model_count < 1:
		return null

	var vertex_count := _read_u16(data, offset)
	var texcoord_count := _read_u16(data, offset + 2)
	var joint_count := _read_u16(data, offset + 4)
	var bone_count := _read_u16(data, offset + 6)
	offset += 8

	var positions := PackedVector3Array()
	positions.resize(vertex_count)
	for vertex_index in range(vertex_count):
		if offset + 9 > data.size():
			return null
		var x := float(_read_i16(data, offset))
		var y := float(_read_i16(data, offset + 2))
		var z := float(_read_i16(data, offset + 4))
		positions[vertex_index] = Vector3(x, z, y) * COORDINATE_SCALE
		offset += 9 # XYZ shorts, two bone bindings and one weight byte

	var texcoords := PackedVector2Array()
	texcoords.resize(texcoord_count)
	for texcoord_index in range(texcoord_count):
		if offset + 4 > data.size():
			return null
		var u := float(_read_i16(data, offset)) / 255.0
		var v := float(_read_i16(data, offset + 2)) / 255.0
		texcoords[texcoord_index] = Vector2(u, 1.0 - v)
		offset += 4

	var mesh := ArrayMesh.new()
	var channel_colors := [
		Color(0.76, 0.52, 0.36),
		Color(0.47, 0.34, 0.25),
		Color(0.63, 0.22, 0.16),
		Color(0.78, 0.63, 0.36)
	]

	for channel in range(4):
		if offset >= data.size():
			return null
		var mode := int(data[offset])
		offset += 1
		if mode == 0:
			continue
		if offset + 3 > data.size():
			return null
		var _channel_flags := int(data[offset])
		var alpha := float(data[offset + 1]) / 255.0
		var triangle_count := _read_u16(data, offset + 2)
		offset += 4

		var surface := SurfaceTool.new()
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)
		var material := StandardMaterial3D.new()
		var channel_color: Color = channel_colors[channel]
		channel_color.a = alpha
		material.albedo_color = channel_color
		material.roughness = 0.82
		material.metallic = 0.04 if channel == 1 else 0.0
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		material.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
		surface.set_material(material)

		for triangle_index in range(triangle_count):
			for point_index in range(3):
				if offset + 4 > data.size():
					return null
				var vertex_index := _read_u16(data, offset)
				var texcoord_index := _read_u16(data, offset + 2)
				offset += 4
				if vertex_index >= positions.size() or texcoord_index >= texcoords.size():
					return null
				surface.set_uv(texcoords[texcoord_index])
				surface.add_vertex(positions[vertex_index])

		if triangle_count > 0:
			surface.generate_normals()
			var committed_mesh := surface.commit(mesh)
			if committed_mesh != null:
				mesh = committed_mesh

	offset += joint_count
	offset += bone_count * 5
	if offset > data.size():
		return null
	return mesh


func set_appearance(hair_index: int, body_index: int, limb_index: int, class_index: int) -> void:
	_pending_appearance = [
		clampi(hair_index, 0, 15),
		clampi(body_index, 0, 15),
		clampi(limb_index, 0, 15),
		clampi(class_index, 0, 1)
	]
	if _model_ready:
		_apply_appearance()


func _apply_appearance() -> void:
	print("PREVIEW TRACE: apply appearance begin ready=", _model_ready)
	if not _model_ready or not is_instance_valid(_model_instance):
		return
	var player_mesh := _model_instance.mesh as ArrayMesh
	if player_mesh == null:
		return
	var hair_palette := [
		Color("#241b18"), Color("#493024"), Color("#70432b"), Color("#8c4b2b"),
		Color("#a64f32"), Color("#c36a32"), Color("#d99a3d"), Color("#e4c16d"),
		Color("#f0d99b"), Color("#eee2c5"), Color("#a9a6a0"), Color("#77716d"),
		Color("#583c55"), Color("#3c4b5b"), Color("#a64b49"), Color("#f2eee3")
	]
	var cloth_palette := [
		Color("#352b35"), Color("#64302b"), Color("#8c3328"), Color("#b34a27"),
		Color("#c17a2e"), Color("#c5a13c"), Color("#7d7938"), Color("#3f7049"),
		Color("#347b79"), Color("#3b5d91"), Color("#51417d"), Color("#79528d"),
		Color("#8b5c43"), Color("#a5a09a"), Color("#d0c5aa"), Color("#e6ddc9")
	]
	var limb_palette := [
		Color("#29272a"), Color("#51433c"), Color("#795a45"), Color("#9b6847"),
		Color("#b87b4e"), Color("#c29b61"), Color("#7d7c72"), Color("#4b625a"),
		Color("#496c80"), Color("#4b4b78"), Color("#795b83"), Color("#8b4d50"),
		Color("#9b6d35"), Color("#a9a9a9"), Color("#d1c5ae"), Color("#ece4d5")
	]
	var accent := Color("#c59b4a") if _pending_appearance[3] == 0 else Color("#8b79c4")
	var channel_colors := [
		Color("#c28d68"),
		cloth_palette[_pending_appearance[1]],
		limb_palette[_pending_appearance[2]],
		accent
	]
	# Hair tint is blended into the secondary channel until the segmented head mesh is ported.
	channel_colors[2] = channel_colors[2].lerp(hair_palette[_pending_appearance[0]], 0.28)
	for surface_index in range(mini(player_mesh.get_surface_count(), channel_colors.size())):
		var material := player_mesh.surface_get_material(surface_index) as StandardMaterial3D
		if material != null:
			material.albedo_color = channel_colors[surface_index]

func _center_model(mesh: ArrayMesh) -> void:
	print("PREVIEW TRACE: center begin")
	var bounds := AABB()
	var first := true
	for surface_index in range(mesh.get_surface_count()):
		var arrays := mesh.surface_get_arrays(surface_index)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for vertex in vertices:
			if first:
				bounds = AABB(vertex, Vector3.ZERO)
				first = false
			else:
				bounds = bounds.expand(vertex)
	if first:
		return

	var center := bounds.position + bounds.size * 0.5
	# Keep the source mesh intact and rotate its parent around the actual model center.
	_pivot.position = center
	_model_instance.position = -center
	if is_instance_valid(_camera):
		var camera_distance := maxf(bounds.size.y, maxf(bounds.size.x, bounds.size.z)) * 1.9
		_camera.position = Vector3(0.0, center.y, camera_distance)
		_camera.look_at(Vector3(0.0, center.y, 0.0), Vector3.UP)
