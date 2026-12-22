extends Area3D
class_name InteractableBuilding

@export var building_label: String = "Building"
@export var room_title: String = "Neighborhood Office"

func interact(player: Node3D) -> void:
	var interior: Node = load("res://scenes/interior_room.tscn").instantiate()
	get_tree().current_scene.add_child(interior)
	interior.global_position = global_position + Vector3(0, 0, -2)
	interior.set("room_title", room_title)
	interior.call("enter", player)
