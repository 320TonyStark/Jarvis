extends Area3D
class_name LootContainer

@export var container_id: String = "container"
@export var container_title: String = "Storage"
@export var loot_items: Array[Dictionary] = []

func interact(_player: Node3D) -> void:
	GameState.open_container(container_id, container_title, loot_items)
