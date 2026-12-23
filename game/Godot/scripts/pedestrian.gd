extends CharacterBody3D
## Lightweight pedestrian that walks between authored world-space waypoints.
@export var walk_speed: float = 1.8
@export var pause_seconds: float = 0.6
var waypoints: PackedVector3Array = PackedVector3Array()
var target_index: int = 0
var pause_left: float = 0.0
var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")

func _ready() -> void:
	add_to_group("game_npcs")
	var body := MeshInstance3D.new()
	var mesh := CapsuleMesh.new()
	mesh.radius = 0.28
	mesh.height = 1.55
	body.mesh = mesh
	body.position.y = 0.78
	var material := StandardMaterial3D.new()
	material.albedo_color = Color.from_hsv(randf(), 0.38, 0.82)
	body.material_override = material
	add_child(body)
	var collision := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.28
	shape.height = 1.55
	collision.shape = shape
	collision.position.y = 0.78
	add_child(collision)

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= gravity * delta
	if waypoints.size() < 2:
		move_and_slide()
		return
	if pause_left > 0.0:
		pause_left -= delta
		velocity.x = move_toward(velocity.x, 0.0, 6.0 * delta)
		velocity.z = move_toward(velocity.z, 0.0, 6.0 * delta)
		move_and_slide()
		return
	var target := waypoints[target_index]
	var offset := target - global_position
	offset.y = 0.0
	if offset.length() < 0.7:
		target_index = (target_index + 1) % waypoints.size()
		pause_left = pause_seconds
	else:
		var direction := offset.normalized()
		velocity.x = direction.x * walk_speed
		velocity.z = direction.z * walk_speed
		look_at(global_position + direction, Vector3.UP)
	move_and_slide()
