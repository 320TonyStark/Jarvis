extends CharacterBody3D
## Arcade-style drivable city car with a third-person chase camera.
@export var max_speed: float = 22.0
@export var acceleration: float = 12.0
@export var braking: float = 18.0
@export var steering_rate: float = 1.35
var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var drive_speed: float = 0.0
var _driver: Node3D
var _camera: Camera3D

func _ready() -> void:
	_build_car()
	set_physics_process(false)

func _build_car() -> void:
	var body := MeshInstance3D.new()
	var body_mesh := BoxMesh.new()
	body_mesh.size = Vector3(2.0,1.0,4.3)
	body.mesh = body_mesh
	body.position.y = 0.72
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color("#477b9d")
	paint.metallic = 0.35
	paint.roughness = 0.32
	body.material_override = paint
	add_child(body)
	var roof := MeshInstance3D.new()
	var roof_mesh := BoxMesh.new()
	roof_mesh.size = Vector3(1.55,0.65,2.0)
	roof.mesh = roof_mesh
	roof.position = Vector3(0,1.5,-0.1)
	roof.material_override = paint
	add_child(roof)
	for x in [-0.98,0.98]:
		for z in [-1.35,1.35]:
			var wheel := MeshInstance3D.new()
			var wheel_mesh := CylinderMesh.new()
			wheel_mesh.top_radius = 0.43
			wheel_mesh.bottom_radius = 0.43
			wheel_mesh.height = 0.24
			wheel.mesh = wheel_mesh
			wheel.rotation.z = PI*0.5
			wheel.position = Vector3(x,0.48,z)
			var rubber := StandardMaterial3D.new()
			rubber.albedo_color = Color("#1b2025")
			wheel.material_override = rubber
			add_child(wheel)
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(2.0,1.45,4.3)
	collision.shape = shape
	collision.position.y = 0.72
	add_child(collision)
	_camera = Camera3D.new()
	_camera.name = "ChaseCamera"
	_camera.position = Vector3(0,3.8,8.5)
	_camera.rotation.x = deg_to_rad(-19.0)
	_camera.current = false
	add_child(_camera)

func interact(player: Node3D) -> void:
	if _driver != null:
		return
	_driver = player
	_driver.set_physics_process(false)
	_driver.set_process_unhandled_input(false)
	_driver.hide()
	_camera.current = true
	set_physics_process(true)
	var hud := get_tree().get_first_node_in_group("city_hud")
	if hud and hud.has_method("show_message"):
		hud.show_message("Driving: WASD steer/accelerate, Space brake, E exit.")

func _unhandled_input(event: InputEvent) -> void:
	if _driver != null and event.is_action_pressed("interact"):
		_exit_vehicle()

func _physics_process(delta: float) -> void:
	if _driver == null:
		return
	var throttle := Input.get_axis("move_back","move_forward")
	var steer := Input.get_axis("move_right","move_left")
	var target_speed := throttle * max_speed
	var rate := acceleration if absf(throttle) > 0.05 else braking
	drive_speed = move_toward(drive_speed,target_speed,rate*delta)
	if Input.is_action_pressed("jump"):
		drive_speed = move_toward(drive_speed,0.0,braking*1.8*delta)
	if absf(drive_speed) > 0.1:
		rotate_y(steer*steering_rate*delta*signf(drive_speed))
	var forward := -global_transform.basis.z
	velocity.x = forward.x*drive_speed
	velocity.z = forward.z*drive_speed
	if not is_on_floor():
		velocity.y -= gravity*delta
	else:
		velocity.y = 0.0
	move_and_slide()

func _exit_vehicle() -> void:
	if _driver == null:
		return
	var player := _driver
	_driver = null
	set_physics_process(false)
	_camera.current = false
	player.global_position = global_position + global_transform.basis.x*2.8 + Vector3(0,1.1,0)
	player.show()
	player.set_physics_process(true)
	player.set_process_unhandled_input(true)
	var player_camera := player.get_node_or_null("Head/Camera3D") as Camera3D
	if player_camera:
		player_camera.current = true
	var hud := get_tree().get_first_node_in_group("city_hud")
	if hud and hud.has_method("show_message"):
		hud.show_message("Exited vehicle.")
