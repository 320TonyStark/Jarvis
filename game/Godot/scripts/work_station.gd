extends Area3D
func interact(_player: Node3D) -> void:
	GameState.complete_job("Office shift", 120)
	var hud := get_tree().get_first_node_in_group("city_hud")
	if hud and hud.has_method("show_message"):
		hud.show_message("Shift complete: +$120. You can work again anytime.")
