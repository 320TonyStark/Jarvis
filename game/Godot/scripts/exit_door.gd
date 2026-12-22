extends Area3D
func interact(player: Node3D) -> void:
	var interior := get_parent()
	if interior and interior.has_method("leave"):
		interior.leave(player)
