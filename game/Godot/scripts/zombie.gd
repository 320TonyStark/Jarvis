extends CharacterBody3D
class_name JarvisZombie

@export var wander_radius: float = 9.0
@export var walk_speed: float = 1.05
@export var chase_speed: float = 2.2
@export var detection_range: float = 16.0
@export var bite_range: float = 1.35
var health: float = 100.0
var _target: Vector3
var _wander_clock := 0.0
var _bite_cooldown := 0.0
var _groan_clock := 2.0
var _player: Node3D
var _visual_root: Node3D
var _left_arm: Node3D
var _right_arm: Node3D
var _left_leg: Node3D
var _right_leg: Node3D
var _walk_phase := 0.0
var _is_chasing := false

func _ready() -> void:
	add_to_group("zombies")
	_target = global_position
	_build_humanoid()
	var shape_node := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.34
	shape.height = 1.82
	shape_node.shape = shape
	shape_node.position.y = 0.91
	add_child(shape_node)
	_groan_clock = randf_range(1.0, 3.0)

func _build_humanoid() -> void:
	# Prefer the Blender-authored, layered human models when the generated asset
	# pack is installed. Keep the procedural rig as a safe fallback.
	var variants := [
		"res://assets/generated/SM_Zombie_01.glb",
		"res://assets/generated/SM_Zombie_02.glb",
		"res://assets/generated/SM_Zombie_03.glb"
	]
	var available: Array[String] = []
	for asset_path in variants:
		if ResourceLoader.exists(asset_path):
			available.append(asset_path)
	if not available.is_empty():
		var packed := load(available[randi_range(0, available.size()-1)]) as PackedScene
		if packed:
			_visual_root = Node3D.new()
			_visual_root.name = "BlenderZombieVisual"
			add_child(_visual_root)
			_visual_root.add_child(packed.instantiate())
			_left_arm = _find_articulated_pivot(_visual_root, "LeftArmPivot")
			_right_arm = _find_articulated_pivot(_visual_root, "RightArmPivot")
			_left_leg = _find_articulated_pivot(_visual_root, "LeftLegPivot")
			_right_leg = _find_articulated_pivot(_visual_root, "RightLegPivot")
			return
	_visual_root = Node3D.new()
	_visual_root.name = "HumanoidVisual"
	add_child(_visual_root)
	var skin := _mat(Color("#8b9180"))
	var shirt := _mat(Color("#4b514a"))
	var pants := _mat(Color("#343b3e"))
	var boots := _mat(Color("#242525"))
	var dark := _mat(Color("#202524"))
	_part("Torso", CapsuleMesh.new(), Vector3(0,1.17,0), Vector3(0.32,0.52,0.2), shirt)
	_part("Hips", BoxMesh.new(), Vector3(0,0.79,0), Vector3(0.43,0.24,0.25), pants)
	_part("Neck", CylinderMesh.new(), Vector3(0,1.57,0), Vector3(0.105,0.12,0.105), skin)
	_part("Head", SphereMesh.new(), Vector3(0,1.79,-0.015), Vector3(0.235,0.29,0.22), skin)
	_part("Hair", SphereMesh.new(), Vector3(0,1.91,0.005), Vector3(0.24,0.13,0.23), dark)
	_part("Jaw", BoxMesh.new(), Vector3(0,1.69,-0.17), Vector3(0.19,0.09,0.075), skin)
	_part("LeftEye", SphereMesh.new(), Vector3(-0.078,1.81,-0.207), Vector3(0.035,0.027,0.018), dark)
	_part("RightEye", SphereMesh.new(), Vector3(0.078,1.81,-0.207), Vector3(0.035,0.027,0.018), dark)
	_left_arm = _limb("LeftArm", Vector3(-0.27,1.42,0), shirt, skin)
	_right_arm = _limb("RightArm", Vector3(0.27,1.42,0), shirt, skin)
	_left_leg = _leg("LeftLeg", Vector3(-0.13,0.7,0), pants, boots)
	_right_leg = _leg("RightLeg", Vector3(0.13,0.7,0), pants, boots)
	_part("ChestTear", BoxMesh.new(), Vector3(0.1,1.27,-0.195), Vector3(0.09,0.22,0.018), dark)
	_part("Belt", BoxMesh.new(), Vector3(0,0.91,-0.13), Vector3(0.38,0.055,0.035), dark)

func _find_articulated_pivot(root: Node, suffix: String) -> Node3D:
	for child in root.get_children():
		if child is Node3D and child.name.ends_with(suffix):
			return child as Node3D
		var nested := _find_articulated_pivot(child, suffix)
		if nested:
			return nested
	return null

func _mat(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.94
	return material

func _part(label: String, mesh: PrimitiveMesh, position: Vector3, dimensions: Vector3, material: Material) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.name = label
	mesh.material = material
	instance.mesh = mesh
	instance.position = position
	instance.scale = dimensions
	_visual_root.add_child(instance)
	return instance

func _limb(label: String, position: Vector3, cloth: Material, exposed: Material) -> Node3D:
	var pivot := Node3D.new()
	pivot.name = label
	pivot.position = position
	_visual_root.add_child(pivot)
	_add_limb_piece(pivot,"Upper",Vector3(0,-0.19,0),Vector3(0.115,0.29,0.12),cloth)
	_add_limb_piece(pivot,"Forearm",Vector3(0,-0.49,-0.015),Vector3(0.09,0.25,0.095),exposed)
	_add_limb_piece(pivot,"Hand",Vector3(0,-0.66,-0.025),Vector3(0.095,0.09,0.075),exposed)
	return pivot

func _leg(label: String, position: Vector3, cloth: Material, boot: Material) -> Node3D:
	var pivot := Node3D.new()
	pivot.name = label
	pivot.position = position
	_visual_root.add_child(pivot)
	_add_limb_piece(pivot,"Thigh",Vector3(0,-0.2,0),Vector3(0.14,0.34,0.15),cloth)
	_add_limb_piece(pivot,"Shin",Vector3(0,-0.49,-0.015),Vector3(0.105,0.27,0.11),cloth)
	_add_limb_piece(pivot,"Boot",Vector3(0,-0.65,-0.075),Vector3(0.13,0.09,0.24),boot)
	return pivot

func _add_limb_piece(parent: Node3D, label: String, position: Vector3, dimensions: Vector3, material: Material) -> void:
	var mesh := MeshInstance3D.new()
	mesh.name = label
	var capsule := CapsuleMesh.new()
	capsule.radius = 0.5
	capsule.height = 1.0
	capsule.material = material
	mesh.mesh = capsule
	mesh.position = position
	mesh.scale = dimensions
	parent.add_child(mesh)

func _process(delta: float) -> void:
	_walk_phase += delta * (5.0 if _is_chasing else 2.6)
	if is_instance_valid(_visual_root):
		_visual_root.rotation.z = sin(_walk_phase * 0.5) * 0.035
		_visual_root.rotation.x = 0.07 if _is_chasing else 0.0
		if _left_arm:
			_left_arm.rotation.x = sin(_walk_phase) * 0.42 - (0.42 if _is_chasing else 0.0)
			_right_arm.rotation.x = -sin(_walk_phase) * 0.42 - (0.42 if _is_chasing else 0.0)
			_left_leg.rotation.x = -sin(_walk_phase) * 0.38
			_right_leg.rotation.x = sin(_walk_phase) * 0.38
	_groan_clock -= delta
	if _groan_clock <= 0.0:
		_groan_clock = randf_range(3.5, 7.5)
		_play_groan()

func _physics_process(delta: float) -> void:
	_bite_cooldown = maxf(0.0, _bite_cooldown - delta)
	if not is_on_floor():
		velocity.y -= float(ProjectSettings.get_setting("physics/3d/default_gravity")) * delta
	_player = get_tree().get_first_node_in_group("player") as Node3D
	var destination := _target
	var speed := walk_speed
	_is_chasing = false
	if _player and GameState.health > 0.0 and global_position.distance_to(_player.global_position) <= detection_range:
		destination = _player.global_position
		speed = chase_speed
		_is_chasing = true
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
	var player := AudioStreamPlayer3D.new()
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = 11025
	wav.stereo = false
	var sample_count := 6600
	var samples := PackedByteArray()
	samples.resize(sample_count * 2)
	for i in range(sample_count):
		var t := float(i) / float(wav.mix_rate)
		var envelope := minf(1.0, float(i) / 900.0) * (1.0 - float(i) / float(sample_count))
		var modulation := 1.0 + 0.035 * sin(t * TAU * 4.0)
		var tone := sin(t * TAU * 72.0 * modulation) * envelope * 0.22
		var value := int(clampf(tone,-1.0,1.0) * 32767.0)
		samples[i*2] = value & 255
		samples[i*2+1] = (value >> 8) & 255
	wav.data = samples
	player.stream = wav
	player.volume_db = -7.0
	player.max_distance = 32.0
	player.unit_size = 8.0
	add_child(player)
	player.finished.connect(player.queue_free)
	player.play()
	_visual_root = Node3D.new()
	_visual_root.name = "HumanoidVisual"
	add_child(_visual_root)
	var skin := _mat(Color("#8b9180"))
	var shirt := _mat(Color("#4b514a"))
	var pants := _mat(Color("#343b3e"))
	var boots := _mat(Color("#242525"))
	var dark := _mat(Color("#202524"))
	_part("Torso", CapsuleMesh.new(), Vector3(0,1.17,0), Vector3(0.32,0.52,0.2), shirt)
	_part("Hips", BoxMesh.new(), Vector3(0,0.79,0), Vector3(0.43,0.24,0.25), pants)
	_part("Neck", CylinderMesh.new(), Vector3(0,1.57,0), Vector3(0.105,0.12,0.105), skin)
	_part("Head", SphereMesh.new(), Vector3(0,1.79,-0.015), Vector3(0.235,0.29,0.22), skin)
	_part("Hair", SphereMesh.new(), Vector3(0,1.91,0.005), Vector3(0.24,0.13,0.23), dark)
	_part("Jaw", BoxMesh.new(), Vector3(0,1.69,-0.17), Vector3(0.19,0.09,0.075), skin)
	_part("LeftEye", SphereMesh.new(), Vector3(-0.078,1.81,-0.207), Vector3(0.035,0.027,0.018), dark)
	_part("RightEye", SphereMesh.new(), Vector3(0.078,1.81,-0.207), Vector3(0.035,0.027,0.018), dark)
	_left_arm = _limb("LeftArm", Vector3(-0.27,1.42,0), shirt, skin)
	_right_arm = _limb("RightArm", Vector3(0.27,1.42,0), shirt, skin)
	_left_leg = _leg("LeftLeg", Vector3(-0.13,0.7,0), pants, boots)
	_right_leg = _leg("RightLeg", Vector3(0.13,0.7,0), pants, boots)
	_part("ChestTear", BoxMesh.new(), Vector3(0.1,1.27,-0.195), Vector3(0.09,0.22,0.018), dark)
	_part("Belt", BoxMesh.new(), Vector3(0,0.91,-0.13), Vector3(0.38,0.055,0.035), dark)

func _mat(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.94
	return material

func _part(label: String, mesh: PrimitiveMesh, position: Vector3, dimensions: Vector3, material: Material) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.name = label
	mesh.material = material
	instance.mesh = mesh
	instance.position = position
	instance.scale = dimensions
	_visual_root.add_child(instance)
	return instance

func _limb(label: String, position: Vector3, cloth: Material, exposed: Material) -> Node3D:
	var pivot := Node3D.new()
	pivot.name = label
	pivot.position = position
	_visual_root.add_child(pivot)
	_add_limb_piece(pivot,"Upper",Vector3(0,-0.19,0),Vector3(0.115,0.29,0.12),cloth)
	_add_limb_piece(pivot,"Forearm",Vector3(0,-0.49,-0.015),Vector3(0.09,0.25,0.095),exposed)
	_add_limb_piece(pivot,"Hand",Vector3(0,-0.66,-0.025),Vector3(0.095,0.09,0.075),exposed)
	return pivot

func _leg(label: String, position: Vector3, cloth: Material, boot: Material) -> Node3D:
	var pivot := Node3D.new()
	pivot.name = label
	pivot.position = position
	_visual_root.add_child(pivot)
	_add_limb_piece(pivot,"Thigh",Vector3(0,-0.2,0),Vector3(0.14,0.34,0.15),cloth)
	_add_limb_piece(pivot,"Shin",Vector3(0,-0.49,-0.015),Vector3(0.105,0.27,0.11),cloth)
	_add_limb_piece(pivot,"Boot",Vector3(0,-0.65,-0.075),Vector3(0.13,0.09,0.24),boot)
	return pivot

func _add_limb_piece(parent: Node3D, label: String, position: Vector3, dimensions: Vector3, material: Material) -> void:
	var mesh := MeshInstance3D.new()
	mesh.name = label
	var capsule := CapsuleMesh.new()
	capsule.radius = 0.5
	capsule.height = 1.0
	capsule.material = material
	mesh.mesh = capsule
	mesh.position = position
	mesh.scale = dimensions
	parent.add_child(mesh)

func _process(delta: float) -> void:
	_walk_phase += delta * (5.0 if _is_chasing else 2.6)
	if is_instance_valid(_visual_root):
		_visual_root.rotation.z = sin(_walk_phase * 0.5) * 0.035
		_visual_root.rotation.x = 0.07 if _is_chasing else 0.0
		if _left_arm:
			_left_arm.rotation.x = sin(_walk_phase) * 0.42 - (0.42 if _is_chasing else 0.0)
			_right_arm.rotation.x = -sin(_walk_phase) * 0.42 - (0.42 if _is_chasing else 0.0)
			_left_leg.rotation.x = -sin(_walk_phase) * 0.38
			_right_leg.rotation.x = sin(_walk_phase) * 0.38
	_groan_clock -= delta
	if _groan_clock <= 0.0:
		_groan_clock = randf_range(3.5, 7.5)
		_play_groan()

func _physics_process(delta: float) -> void:
	_bite_cooldown = maxf(0.0, _bite_cooldown - delta)
	if not is_on_floor():
		velocity.y -= float(ProjectSettings.get_setting("physics/3d/default_gravity")) * delta
	_player = get_tree().get_first_node_in_group("player") as Node3D
	var destination := _target
	var speed := walk_speed
	_is_chasing = false
	if _player and GameState.health > 0.0 and global_position.distance_to(_player.global_position) <= detection_range:
		destination = _player.global_position
		speed = chase_speed
		_is_chasing = true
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
	var player := AudioStreamPlayer3D.new()
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = 11025
	wav.stereo = false
	var sample_count := 6600
	var samples := PackedByteArray()
	samples.resize(sample_count * 2)
	for i in range(sample_count):
		var t := float(i) / float(wav.mix_rate)
		var envelope := minf(1.0, float(i) / 900.0) * (1.0 - float(i) / float(sample_count))
		var modulation := 1.0 + 0.035 * sin(t * TAU * 4.0)
		var tone := sin(t * TAU * 72.0 * modulation) * envelope * 0.22
		var value := int(clampf(tone,-1.0,1.0) * 32767.0)
		samples[i*2] = value & 255
		samples[i*2+1] = (value >> 8) & 255
	wav.data = samples
	player.stream = wav
	player.volume_db = -7.0
	player.max_distance = 32.0
	player.unit_size = 8.0
	add_child(player)
	player.finished.connect(player.queue_free)
	player.play()
