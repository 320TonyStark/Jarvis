extends Node3D
## Simple low-cost traffic actor following a closed road loop.
@export var speed: float = 7.0
var route: PackedVector3Array = PackedVector3Array()
var target_index: int = 0

func _ready() -> void:
	add_to_group("game_vehicles")
	var body := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(1.9, 0.85, 3.8)
	body.mesh = mesh
	body.position.y = 0.65
	var material := StandardMaterial3D.new()
	material.albedo_color = [Color("#c45b43"), Color("#477b9d"), Color("#d0b56b"), Color("#71816c")].pick_random()
	body.material_override = material
	add_child(body)
	var roof := MeshInstance3D.new()
	var roof_mesh := BoxMesh.new()
	roof_mesh.size = Vector3(1.55, 0.5, 1.8)
	roof.mesh = roof_mesh
	roof.position = Vector3(0, 1.28, -0.1)
	roof.material_override = material
	add_child(roof)

func _physics_process(delta: float) -> void:
	if route.size() < 2:
		return
	var target := route[target_index]
	var offset := target - global_position
	offset.y = 0.0
	if offset.length() < 1.8:
		target_index = (target_index + 1) % route.size()
		return
	var direction := offset.normalized()
	global_position += direction * speed * delta
	look_at(global_position + direction, Vector3.UP)
