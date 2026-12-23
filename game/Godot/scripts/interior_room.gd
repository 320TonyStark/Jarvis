extends Node3D
## Enterable neighborhood home interior with a searchable kitchen and storage.
@export var room_title: String = "Neighborhood Home"
var _player: Node3D
var _exit_position: Vector3
var _room_id := "home"

func enter(player: Node3D) -> void:
	_player = player
	_exit_position = global_position + Vector3(0, 1.1, -1.5)
	_player.global_position = global_position + Vector3(0, 1.1, 2.0)
	_room_id = "home_%d_%d" % [roundi(global_position.x),roundi(global_position.z)]
	_build_room()
	_show_message("%s — E opens cabinets, drawers and boxes." % room_title)

func leave(player: Node3D) -> void:
	player.global_position = _exit_position
	queue_free()

func _build_room() -> void:
	_solid_box("Floor", Vector3(0,-0.15,0), Vector3(12,0.3,12), Color("#8d8270"))
	_solid_box("BackWall", Vector3(0,1.7,-6), Vector3(12,3.4,0.25), Color("#d8d0bd"))
	_solid_box("LeftWall", Vector3(-6,1.7,0), Vector3(0.25,3.4,12), Color("#c7c0b0"))
	_solid_box("RightWall", Vector3(6,1.7,0), Vector3(0.25,3.4,12), Color("#c7c0b0"))
	_solid_box("KitchenCounter", Vector3(0,0.9,-4.55), Vector3(5.0,1.8,1.0), Color("#766b5d"))
	_solid_box("CounterTop", Vector3(0,1.86,-4.55), Vector3(5.15,0.12,1.12), Color("#393e3b"))
	_solid_box("UpperCabinetLeft", Vector3(-1.45,2.55,-5.45), Vector3(1.8,1.25,0.55), Color("#8b765e"))
	_solid_box("UpperCabinetRight", Vector3(1.45,2.55,-5.45), Vector3(1.8,1.25,0.55), Color("#8b765e"))
	_solid_box("KitchenSink", Vector3(-0.85,1.98,-4.55), Vector3(1.0,0.08,0.68), Color("#9da7a4"))
	_solid_box("Stove", Vector3(1.35,1.98,-4.55), Vector3(1.2,0.12,0.82), Color("#292d2e"))
	_solid_box("Refrigerator", Vector3(4.55,1.25,-4.65), Vector3(1.5,2.5,1.35), Color("#89918e"))
	_solid_box("FryingPanProp", Vector3(1.35,2.12,-4.55), Vector3(0.62,0.045,0.42), Color("#30383a"))
	_solid_box("Fridge", Vector3(4.6,1.25,-4.7), Vector3(1.65,2.5,1.45), Color("#9aa09b"))
	_solid_box("DiningTable", Vector3(-2.0,0.85,-0.9), Vector3(2.8,0.14,1.6), Color("#674b35"))
	_solid_box("Sofa", Vector3(2.5,0.65,2.2), Vector3(3.5,1.1,1.3), Color("#5d5c52"))
	_solid_box("Desk", Vector3(0,0.9,4.0), Vector3(3.2,0.15,1.2), Color("#704b32"))
	_make_container("Upper cabinet","upper_cabinet",Vector3(-1.45,2.55,-4.98),Vector3(1.7,1.1,0.85),[
		{"name":"Noodles","count":2},{"name":"Sealed Canned Beans","count":2}
	])
	_make_container("Kitchen drawer","kitchen_drawer",Vector3(0,1.55,-3.88),Vector3(1.25,0.9,0.65),[
		{"name":"Can Opener","count":1},{"name":"Frying Pan","count":1}
	])
	_make_container("Pantry cupboard","pantry_cupboard",Vector3(3.5,1.6,-3.4),Vector3(1.3,2.0,0.8),[
		{"name":"Sealed Canned Corn","count":2},{"name":"Water Bottle","count":1},{"name":"Sealed Canned Soup","count":1}
	])
	_make_container("Refrigerator","refrigerator",Vector3(4.55,1.25,-3.9),Vector3(1.5,2.5,1.1),[
		{"name":"Water Bottle","count":2},{"name":"Noodles","count":1}
	])
	_solid_box("CardboardBox", Vector3(-4.0,0.5,2.2), Vector3(1.4,1.0,1.2), Color("#9a7955"))
	_make_container("Cardboard box","hall_box",Vector3(-4.0,1.2,2.9),Vector3(1.4,1.5,1.2),[
		{"name":"Bandage","count":1},{"name":"Noodles","count":1}
	])
	var workstation := Area3D.new()
	workstation.name = "WorkStation"
	workstation.position = Vector3(0,1.0,4.1)
	var work_shape_node := CollisionShape3D.new()
	var work_shape := BoxShape3D.new()
	work_shape.size = Vector3(2.5,2.0,2.2)
	work_shape_node.shape = work_shape
	workstation.add_child(work_shape_node)
	workstation.set_script(load("res://scripts/work_station.gd"))
	add_child(workstation)
	var exit := Area3D.new()
	exit.name = "ExitDoor"
	exit.position = Vector3(0,1.0,5.15)
	var exit_shape_node := CollisionShape3D.new()
	var exit_shape := BoxShape3D.new()
	exit_shape.size = Vector3(2.8,2.0,1.5)
	exit_shape_node.shape = exit_shape
	exit.add_child(exit_shape_node)
	exit.set_script(load("res://scripts/exit_door.gd"))
	add_child(exit)

func _make_container(title: String, suffix: String, position: Vector3, size: Vector3, items: Array[Dictionary]) -> void:
	var area := Area3D.new()
	area.name = "Search_" + suffix
	area.position = position
	var shape_node := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	shape_node.shape = shape
	area.add_child(shape_node)
	area.set_script(load("res://scripts/container_interactable.gd"))
	area.set("container_id", _room_id + "_" + suffix)
	area.set("container_title", title)
	area.set("starting_items", items)
	add_child(area)

func _solid_box(label: String, position: Vector3, size: Vector3, color: Color) -> void:
	var body := StaticBody3D.new()
	body.name = label
	body.position = position
	var mesh_node := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh_node.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.86
	mesh_node.material_override = material
	body.add_child(mesh_node)
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.add_child(collision)
	add_child(body)

func _show_message(message: String) -> void:
	var hud := get_tree().get_first_node_in_group("city_hud")
	if hud and hud.has_method("show_message"):
		hud.show_message(message)
