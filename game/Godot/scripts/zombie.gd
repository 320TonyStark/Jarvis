extends CharacterBody3D
class_name JarvisZombie
## Slow, wandering infected that only transmit infection through a bite.

@export var wander_speed: float = 0.75
@export var chase_speed: float = 1.45
@export var detection_range: float = 13.0
@export var bite_range: float = 1.35
@export var health_points: float = 100.0
var _player: Node3D
var _home: Vector3
var _wander_target: Vector3
var _wander_timer: float = 0.0
var _bite_cooldown: float = 0.0
var _groan_timer: float = 2.0
var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var _groan_player: AudioStreamPlayer3D

func _ready() -> void:
	add_to_group("zombies")
	_home = global_position
	_wander_target = _home
	_player = get_tree().get_first_node_in_group("player") as Node3D
	_build_body()
	_build_groan_audio()

func _physics_process(delta: float) -> void:
	if not is_instance_valid(_player):
		_player = get_tree().get_first_node_in_group("player") as Node3D
	var direction := Vector3.ZERO
	var speed := wander_speed
	if is_instance_valid(_player):
		var to_player := _player.global_position - global_position
		to_player.y = 0.0
		if to_player.length() <= detection_range:
			direction = to_player.normalized()
			speed = chase_speed
			if to_player.length() <= bite_range and _bite_cooldown <= 0.0:
				_bite_cooldown = 2.8
				GameState.receive_zombie_bite()
				_groan()
	if direction == Vector3.ZERO:
		_wander_timer -= delta
		var offset := _wander_target - global_position
		offset.y = 0.0
		if _wander_timer <= 0.0 or offset.length() < 1.2:
			_wander_timer = randf_range(3.0, 7.0)
			_wander_target = _home + Vector3(randf_range(-9.0, 9.0), 0.0, randf_range(-9.0, 9.0))
			offset = _wander_target - global_position
		direction = offset.normalized() if offset.length() > 0.1 else Vector3.ZERO
	if not is_on_floor():
		velocity.y -= _gravity * delta
	else:
		velocity.y = 0.0
	velocity.x = move_toward(velocity.x, direction.x * speed, 2.0 * delta)
	velocity.z = move_toward(velocity.z, direction.z * speed, 2.0 * delta)
	if direction.length() > 0.1:
		var target_rotation := atan2(-direction.x, -direction.z)
		rotation.y = lerp_angle(rotation.y, target_rotation, delta * 2.0)
	move_and_slide()
	_bite_cooldown = maxf(0.0, _bite_cooldown - delta)
	_groan_timer -= delta
	if _groan_timer <= 0.0:
		_groan_timer = randf_range(5.0, 11.0)
		_groan()

func take_hit(amount: float) -> void:
	health_points -= amount
	if health_points <= 0.0:
		queue_free()

func _build_body() -> void:
	var collision := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.34
	shape.height = 1.8
	collision.shape = shape
	collision.position.y = 0.9
	add_child(collision)
	_add_capsule("Torso", 0.38, 0.9, Vector3(0, 0.92, 0), Color("#596052"))
	_add_capsule("Head", 0.25, 0.48, Vector3(0, 1.62, -0.02), Color("#8b927e"))
	_add_capsule("LeftArm", 0.12, 0.78, Vector3(-0.42, 0.94, 0), Color("#747b68"))
	_add_capsule("RightArm", 0.12, 0.78, Vector3(0.42, 0.94, 0), Color("#747b68"))
	_add_capsule("LeftLeg", 0.14, 0.78, Vector3(-0.17, 0.36, 0.02), Color("#353d39"))
	_add_capsule("RightLeg", 0.14, 0.78, Vector3(0.17, 0.36, 0.02), Color("#353d39"))

func _add_capsule(label: String, radius: float, height: float, offset: Vector3, tint: Color) -> void:
	var mesh_node := MeshInstance3D.new()
	mesh_node.name = label
	var mesh := CapsuleMesh.new()
	mesh.radius = radius
	mesh.height = height
	mesh_node.mesh = mesh
	mesh_node.position = offset
	var material := StandardMaterial3D.new()
	material.albedo_color = tint
	material.roughness = 0.95
	mesh_node.material_override = material
	add_child(mesh_node)

func _build_groan_audio() -> void:
	var sample_rate := 22050
	var sample_count := int(sample_rate * 0.72)
	var bytes := PackedByteArray()
	bytes.resize(sample_count * 2)
	for i in range(sample_count):
		var t := float(i) / float(sample_rate)
		var envelope := minf(1.0, t * 8.0) * (1.0 - t / 0.72)
		var wobble := sin(t * 2.0 * PI * 3.1) * 5.0
		var sample := int(sin(t * 2.0 * PI * (82.0 + wobble)) * envelope * 3600.0)
		bytes.encode_s16(i * 2, sample)
	var stream := AudioStreamWAV.new()
	stream.format = AudioStreamWAV.FORMAT_16_BITS
	stream.mix_rate = sample_rate
	stream.stereo = false
	stream.data = bytes
	_groan_player = AudioStreamPlayer3D.new()
	_groan_player.stream = stream
	_groan_player.volume_db = -7.0
	_groan_player.max_distance = 28.0
	_groan_player.unit_size = 5.0
	add_child(_groan_player)

func _groan() -> void:
	if is_instance_valid(_groan_player) and not _groan_player.playing:
		_groan_player.play()
