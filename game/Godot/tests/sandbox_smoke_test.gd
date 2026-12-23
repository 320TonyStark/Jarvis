extends SceneTree


func _initialize() -> void:
    assert(ResourceLoader.exists("res://scenes/main.tscn"), "Main city scene must exist")
    assert(ResourceLoader.exists("res://scenes/city_hud.tscn"), "City HUD scene must exist")
    quit(0)
