extends Node3D
## Procedurally dressed, enterable starter interior with a repeatable work task.
@export var room_title: String = "Neighborhood Office"
var _player: Node3D

func _ready() -> void:
	_build_room()
	_show_message("Welcome to %s. Find the desk and press E to complete a shift." % room_title)

func _build_room() -> void:
	var floor := _box("Floor", Vector3(0, -0.15, 0), Vector3(12, 0.3, 12), Color("#8d8270"))
	var walls := [
		_box("BackWall", Vector3(0, 1.7, -6), Vector3(12, 3.4, 0.25), Color("#d8d0bd")),
		_box("LeftWall", Vector3(-6, 1.7, 0), Vector3(0.25, 3.4, 12), Color("#c7c0b0")),
		_box("RightWall", Vector3(6, 1.7, 0), Vector3(0.25, 3.4, 12), Color("#c7c0b0"))
	]
	var desk := _box("WorkDesk", Vector3(0, 0.9, -2.8), Vector3(3.2, 0.15, 1.2), Color("#704b32"))
	desk.add_to_group("work_desk_visual")
	var legs := [
		_box("DeskLeg1", Vector3(-1.35, 0.4, -3.2), Vector3(0.12, 0.9, 0.12), Color("#45352a")),
		_box("DeskLeg2", Vector3(1.35, 0.4, -3.2), Vector3(0.12, 0.9, 0.12), Color("#45352a")),
		_box("DeskLeg3", Vector3(-1.35, 0.4, -2.4), Vector3(0.12, 0.9, 0.12), Color("#45352a")),
		_box("DeskLeg4", Vector3(1.35, 0.4, -2.4), Vector3(0.12, 0.9, 0.12), Color("#45352a"))
	]
	var marker := Area3D.new()
	marker.name = "WorkStation"
	marker.position = Vector3(0, 1.1, -1.7)
	var shape_node := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(2.5, 2.2, 2.4)
	shape_node.shape = shape
	marker.add_child(shape_node)
	marker.set_script(load("res://scripts/work_station.gd"))
	add_child(marker)
	var exit := Area3D.new()
	exit.name = "ExitInterior"
	exit.position = Vector3(0, 1.0, 5.1)
	var exit_shape_node := CollisionShape3D.new()
	var exit_shape := BoxShape3D.new()
	exit_shape.size = Vector3(2.5, 2.0, 1.6)
	exit_shape_node.shape = exit_shape
	exit.add_child(exit_shape_node)
	exit.set_script(load("res://scripts/exit_door.gd"))
	add_child(exit)

func _box(label: String, position: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var mesh_node := MeshInstance3D.new()
	mesh_node.name = label
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh_node.mesh = mesh
	mesh_node.position = position
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.86
	mesh_node.material_override = material
	add_child(mesh_node)
	return mesh_node

func _show_message(message: String) -> void:
	var hud := get_tree().get_first_node_in_group("city_hud")
	if hud and hud.has_method("show_message"):
		hud.show_message(message)
