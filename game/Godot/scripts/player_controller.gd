extends CharacterBody3D
class_name JarvisPlayer

signal interaction_message(message: String)
@export var walk_speed: float = 5.8
@export var sprint_speed: float = 9.0
@export var acceleration: float = 20.0
@export var jump_velocity: float = 4.7
@export var mouse_sensitivity: float = 0.0022
@export var interaction_distance: float = 3.6
var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var look_pitch: float = 0.0
var _mouse_captured := true
var _ui_open := false
@onready var ray: RayCast3D = $Head/Camera3D/InteractionRay

func _ready() -> void:
	add_to_group("player")
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	ray.target_position = Vector3(0.0, 0.0, -interaction_distance)

func set_ui_open(open: bool) -> void:
	_ui_open = open
	_mouse_captured = not open
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if open else Input.MOUSE_MODE_CAPTURED

func _unhandled_input(event: InputEvent) -> void:
	if _ui_open or GameState.health <= 0.0:
		return
	if event is InputEventMouseMotion and _mouse_captured:
		rotate_y(-event.relative.x * mouse_sensitivity)
		look_pitch = clampf(look_pitch - event.relative.y * mouse_sensitivity, deg_to_rad(-85.0), deg_to_rad(85.0))
		$Head.rotation.x = look_pitch
	elif event.is_action_pressed("ui_cancel"):
		_mouse_captured = false
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if _mouse_captured:
			_attack_with_pan()
		else:
			_mouse_captured = true
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event.is_action_pressed("interact") and _mouse_captured:
		_interact()

func _physics_process(delta: float) -> void:
	if GameState.health <= 0.0:
		velocity = Vector3.ZERO
		return
	if _ui_open:
		velocity.x = move_toward(velocity.x,0.0,acceleration*delta)
		velocity.z = move_toward(velocity.z,0.0,acceleration*delta)
		if not is_on_floor():
			velocity.y -= gravity * delta
		move_and_slide()
		return
	if not is_on_floor():
		velocity.y -= gravity * delta
	elif Input.is_action_just_pressed("jump"):
		velocity.y = jump_velocity
	var input_2d := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var wish := (transform.basis * Vector3(input_2d.x, 0.0, input_2d.y)).normalized()
	var speed := sprint_speed if Input.is_action_pressed("sprint") else walk_speed
	var target := wish * speed
	velocity.x = move_toward(velocity.x, target.x, acceleration * delta)
	velocity.z = move_toward(velocity.z, target.z, acceleration * delta)
	move_and_slide()

func _interact() -> void:
	ray.force_raycast_update()
	if not ray.is_colliding():
		return
	var target := ray.get_collider()
	if target and target.has_method("interact"):
		target.interact(self)
	elif target and target.get_parent() and target.get_parent().has_method("interact"):
		target.get_parent().interact(self)

func _attack_with_pan() -> void:
	if not GameState.pan_equipped or not GameState.has_item("Frying Pan"):
		return
	var best: Node3D = null
	var best_distance := 2.35
	var forward := -global_transform.basis.z
	for zombie_node in get_tree().get_nodes_in_group("zombies"):
		var zombie := zombie_node as Node3D
		if zombie == null:
			continue
		var offset: Vector3 = zombie.global_position - global_position
		var distance := offset.length()
		if distance < best_distance and forward.dot(offset.normalized()) > 0.1:
			best = zombie
			best_distance = distance
	if best and best.has_method("take_hit"):
		best.take_hit(55.0)
		var hud := get_tree().get_first_node_in_group("city_hud")
		if hud:
			hud.show_message("You swung the frying pan.")

func receive_zombie_bite() -> void:
	if GameState.health <= 0.0:
		return
	GameState.receive_zombie_bite()
	var hud := get_tree().get_first_node_in_group("city_hud")
	if hud:
		hud.show_message("A zombie bit you. Saliva exposure: infection risk!")
