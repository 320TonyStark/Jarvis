extends Area3D
class_name SearchableContainer

@export var container_id: String = "kitchen_cabinet"
@export var container_title: String = "Cabinet"
@export var starting_items: Array[Dictionary] = []

func _ready() -> void:
	GameState.ensure_container(container_id, starting_items)

func interact(_player: Node3D) -> void:
	var hud := get_tree().get_first_node_in_group("city_hud")
	if hud and hud.has_method("open_container"):
		hud.open_container(container_id, container_title)
