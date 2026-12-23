extends SceneTree

const HUD_SCENE: PackedScene = preload("res://scenes/city_hud.tscn")


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var hud: CanvasLayer = HUD_SCENE.instantiate()
	root.add_child(hud)
	await process_frame

	var performance_label: Label = hud.get("_performance_label")
	assert(performance_label != null, "HUD must create its performance label")
	assert(performance_label.get_parent() == hud, "Performance label must be attached to the HUD")
	assert(not performance_label.visible, "Performance label must start hidden")
	assert(performance_label.text.contains("FPS"), "Performance label must display FPS")

	var toggle := InputEventKey.new()
	toggle.keycode = KEY_F8
	toggle.pressed = true
	toggle.echo = true
	hud._unhandled_input(toggle)
	assert(not performance_label.visible, "F8 key echo must not toggle the performance label")

	toggle.echo = false
	hud._unhandled_input(toggle)
	assert(performance_label.visible, "F8 must show the performance label")

	hud._process(0.016)
	assert(performance_label.text.contains("ms"), "Performance label must display frame time")

	hud._unhandled_input(toggle)
	assert(not performance_label.visible, "A second F8 press must hide the performance label")

	hud.queue_free()
	quit(0)
