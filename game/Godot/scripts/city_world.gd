extends Node3D
class_name JarvisCityWorld

@export var blocks_per_side: int = 5
@export var block_spacing: float = 34.0
@export var road_width: float = 12.0
@export var generate_on_ready: bool = true
var _materials: Dictionary = {}

func _ready() -> void:
	if generate_on_ready:
		generate_city()

func generate_city() -> void:
	for child in get_children():
		child.queue_free()
	_materials.clear()
	_make_ground()
	var half := float(blocks_per_side - 1) * block_spacing * 0.5
	for i in range(blocks_per_side):
		var offset := float(i) * block_spacing - half
		_make_road(Vector3(offset, 0.015, 0), Vector3(road_width, 0.03, blocks_per_side * block_spacing + road_width))
		_make_road(Vector3(0, 0.016, offset), Vector3(blocks_per_side * block_spacing + road_width, 0.03, road_width))
	for x in range(blocks_per_side - 1):
		for z in range(blocks_per_side - 1):
			var center := Vector3((float(x) + 1.0) * block_spacing - half - block_spacing * 0.5, 0.0,
				(float(z) + 1.0) * block_spacing - half - block_spacing * 0.5)
			_make_building(center)

func _make_ground() -> void:
	var ground := StaticBody3D.new()
	ground.name = "Ground"
	add_child(ground)
	var mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(240, 240)
	mesh.mesh = plane
	mesh.material_override = _material("ground", Color("#65756d"))
	ground.add_child(mesh)
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(240, 0.5, 240)
	collision.shape = shape
	collision.position.y = -0.25
	ground.add_child(collision)

func _make_road(position: Vector3, size: Vector3) -> void:
	var road := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	road.mesh = mesh
	road.position = position
	road.material_override = _material("road", Color("#28343d"))
	add_child(road)

func _make_building(center: Vector3) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(abs(center.x * 13.0 + center.z * 37.0)) + 90210
	var width := rng.randf_range(10.0, 17.0)
	var depth := rng.randf_range(10.0, 17.0)
	var floors := rng.randi_range(2, 8)
	var height := float(floors) * 3.1
	var body := StaticBody3D.new()
	body.name = "Building_%d_%d" % [int(center.x), int(center.z)]
	body.position = center + Vector3(0, height * 0.5, 0)
	add_child(body)
	var mesh_instance := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(width, height, depth)
	mesh_instance.mesh = box
	var palette := [Color("#b9a68d"), Color("#a66f58"), Color("#778b91"), Color("#c3bda9")]
	mesh_instance.material_override = _material("building_%d" % floors, palette[rng.randi_range(0, palette.size() - 1)])
	body.add_child(mesh_instance)
	var shape := CollisionShape3D.new()
	var collision := BoxShape3D.new()
	collision.size = box.size
	shape.shape = collision
	body.add_child(shape)
	for floor in range(floors):
		var window := MeshInstance3D.new()
		var pane := BoxMesh.new()
		pane.size = Vector3(width * 0.55, 1.05, 0.08)
		window.mesh = pane
		window.position = Vector3(0, -height * 0.5 + 1.8 + floor * 3.1, -depth * 0.5 - 0.045)
		window.material_override = _material("glass", Color("#263f50"))
		body.add_child(window)

func _material(key: String, color: Color) -> StandardMaterial3D:
	if not _materials.has(key):
		var mat := StandardMaterial3D.new()
		mat.albedo_color = color
		mat.roughness = 0.82
		_materials[key] = mat
	return _materials[key]
