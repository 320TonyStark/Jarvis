extends StaticBody3D
class_name InteractableBuilding

@export var interior_scene: PackedScene
@export var building_label: String = "Building"

func interact(player: Node3D) -> void:
	if interior_scene == null:
		print("%s: interior scene is not assigned." % building_label)
		return
	var interior := interior_scene.instantiate() as Node3D
	if interior == null:
		push_warning("Interior scene root must be a Node3D.")
		return
	get_tree().current_scene.add_child(interior)
	interior.global_position = global_position + Vector3(0, 0, -2)
