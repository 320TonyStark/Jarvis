extends CharacterBody3D
class_name JarvisZombie

@export var wander_radius: float = 9.0
@export var walk_speed: float = 1.15
@export var chase_speed: float = 2.35
@export var detection_range: float = 14.0
@export var bite_range: float = 1.35
var health: float = 100.0
var _target: Vector3
var _wander_clock := 0.0
var _bite_cooldown := 0.0
var _groan_clock := 2.0
var _player: Node3D
var _visual_body: MeshInstance3D
var _stumble_phase := 0.0

func _ready() -> void:
	add_to_group("zombies")
	_target = global_position
	var body := MeshInstance3D.new()
	var mesh := CapsuleMesh.new()
	mesh.radius = 0.38
	mesh.height = 1.75
	body.mesh = mesh
	_visual_body = body
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("#65705d")
	mat.roughness = 0.98
	body.material_override = mat
	body.position.y = 0.9
	add_child(body)
	var shape_node := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.38
	shape.height = 1.8
	shape_node.shape = shape
	shape_node.position.y = 0.9
	add_child(shape_node)
	_groan_clock = randf_range(1.0, 4.0)

func _process(delta: float) -> void:
	_stumble_phase += delta * (3.0 if velocity.length() > 0.15 else 1.2)
	if is_instance_valid(_visual_body):
		_visual_body.rotation.z = sin(_stumble_phase) * 0.11
		_visual_body.rotation.x = cos(_stumble_phase * 0.57) * 0.045
		_visual_body.position.x = sin(_stumble_phase * 0.5) * 0.035
	_groan_clock -= delta
	if _groan_clock <= 0.0:
		_groan_clock = randf_range(3.0, 7.0)
		_play_groan()

func _physics_process(delta: float) -> void:
	_bite_cooldown = maxf(0.0, _bite_cooldown - delta)
	if not is_on_floor():
		velocity.y -= float(ProjectSettings.get_setting("physics/3d/default_gravity")) * delta
	_player = get_tree().get_first_node_in_group("player") as Node3D
	var destination := _target
	var speed := walk_speed
	if _player and global_position.distance_to(_player.global_position) <= detection_range:
		destination = _player.global_position
		speed = chase_speed
		if global_position.distance_to(destination) <= bite_range and _bite_cooldown <= 0.0:
			if _player.has_method("receive_zombie_bite"):
				_player.receive_zombie_bite()
			_bite_cooldown = 2.2
	else:
		_wander_clock -= delta
		if _wander_clock <= 0.0 or global_position.distance_to(_target) < 1.0:
			_wander_clock = randf_range(3.0, 7.0)
			_target = global_position + Vector3(randf_range(-wander_radius,wander_radius),0,randf_range(-wander_radius,wander_radius))
	var direction := destination - global_position
	direction.y = 0.0
	if direction.length() > 0.2:
		direction = direction.normalized()
		velocity.x = direction.x * speed
		velocity.z = direction.z * speed
		look_at(global_position + direction, Vector3.UP)
	else:
		velocity.x = move_toward(velocity.x,0.0,4.0*delta)
		velocity.z = move_toward(velocity.z,0.0,4.0*delta)
	move_and_slide()

func take_hit(damage: float) -> void:
	health -= damage
	if health <= 0.0:
		queue_free()

func _play_groan() -> void:
	# Lightweight procedural groan: low, short tones, no external audio asset required.
	var player := AudioStreamPlayer3D.new()
	player.stream = AudioStreamWAV.new()
	var wav := player.stream as AudioStreamWAV
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = 11025
	wav.stereo = false
	var samples := PackedByteArray()
	var sample_count := 1800
	samples.resize(sample_count * 2)
	for i in range(sample_count):
		var envelope := 1.0 - float(i) / float(sample_count)
		var tone := sin(float(i) * TAU * 78.0 / 11025.0) * envelope * 0.13
		var value := int(clampf(tone,-1.0,1.0) * 32767.0)
		samples[i*2] = value & 255
		samples[i*2+1] = (value >> 8) & 255
	wav.data = samples
	player.volume_db = -12.0
	player.max_distance = 18.0
	add_child(player)
	player.finished.connect(player.queue_free)
	player.play()
