extends CanvasLayer
@onready var money_label: Label = $Panel/Margin/VBox/Money
@onready var status_label: Label = $Panel/Margin/VBox/Status
@onready var hint_label: Label = $Hint
var _message_timer: float = 0.0
var _survival_label: Label
var _inventory_window: PanelContainer
var _inventory_list: VBoxContainer
var _container_window: PanelContainer
var _container_list: VBoxContainer
var _active_container := ""
var _active_container_title := ""
var _game_over_overlay: Control

func _ready() -> void:
	add_to_group("city_hud")
	money_label.text = "CASH  $%d" % GameState.money
	GameState.money_changed.connect(_on_money_changed)
	GameState.job_completed.connect(_on_job_completed)
	GameState.survival_changed.connect(_on_survival_changed)
	GameState.inventory_changed.connect(_refresh_inventory)
	GameState.container_changed.connect(_on_container_changed)
	GameState.player_died.connect(_show_game_over)
	status_label.text = "Explore • E search/interact • Tab inventory"
	status_label.modulate = Color("#d7e1e8")
	hint_label.text = "WASD move • Shift sprint • E interact • Tab inventory • Left-click attack"
	hint_label.modulate = Color("#f4e5c5")
	_build_survival_readout()
	_build_loot_windows()
	_build_game_over_overlay()
	_refresh_survival(GameState.hunger, GameState.thirst, GameState.health, GameState.infected)
	if GameState.health <= 0.0:
		_show_game_over()

func _process(delta: float) -> void:
	if _message_timer > 0.0:
		_message_timer -= delta
		if _message_timer <= 0.0:
			status_label.text = "Explore • E search/interact • Tab inventory"

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_TAB:
		if _game_over_overlay.visible:
			return
		_inventory_window.visible = not _inventory_window.visible
		if not _inventory_window.visible:
			_container_window.visible = false
		else:
			_refresh_inventory()
		_set_player_ui_state(_inventory_window.visible)
		get_viewport().set_input_as_handled()

func show_message(message: String) -> void:
	status_label.text = message
	_message_timer = 5.0

func open_container(container_id: String, title: String) -> void:
	if GameState.health <= 0.0:
		return
	_active_container = container_id
	_active_container_title = title
	_inventory_window.visible = true
	_container_window.visible = true
	_refresh_inventory()
	_refresh_container()
	_set_player_ui_state(true)
	show_message("Searching %s" % title)

func close_loot() -> void:
	_inventory_window.visible = false
	_container_window.visible = false
	_active_container = ""
	_set_player_ui_state(false)

func _set_player_ui_state(open: bool) -> void:
	var player := get_tree().get_first_node_in_group("player")
	if player and player.has_method("set_ui_open"):
		player.set_ui_open(open)

func _build_survival_readout() -> void:
	_survival_label = Label.new()
	_survival_label.name = "SurvivalReadout"
	_survival_label.position = Vector2(18, 94)
	_survival_label.add_theme_color_override("font_color", Color("#e7e0d2"))
	_survival_label.add_theme_font_size_override("font_size", 17)
	add_child(_survival_label)

func _build_loot_windows() -> void:
	var screen := get_viewport().get_visible_rect().size
	_inventory_window = _make_window("INVENTORY", Vector2(maxf(20.0,screen.x*0.5-430.0),maxf(100.0,screen.y*0.5-230.0)), Vector2(400,430))
	_inventory_list = _inventory_window.get_node("Margin/VBox/Scroll/Items") as VBoxContainer
	_container_window = _make_window("CONTAINER", Vector2(maxf(440.0,screen.x*0.5+30.0),maxf(100.0,screen.y*0.5-230.0)), Vector2(400,430))
	_container_list = _container_window.get_node("Margin/VBox/Scroll/Items") as VBoxContainer
	_inventory_window.visible = false
	_container_window.visible = false

func _build_game_over_overlay() -> void:
	_game_over_overlay = Control.new()
	_game_over_overlay.name = "GameOverOverlay"
	_game_over_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_game_over_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	_game_over_overlay.visible = false
	add_child(_game_over_overlay)
	var shade := ColorRect.new()
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.color = Color(0.015,0.02,0.022,0.91)
	_game_over_overlay.add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_game_over_overlay.add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(440,250)
	panel.add_theme_stylebox_override("panel",_panel_style())
	center.add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation",18)
	panel.add_child(column)
	var title := Label.new()
	title.text = "YOU DIED"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size",38)
	title.add_theme_color_override("font_color",Color("#c9b9a7"))
	column.add_child(title)
	var detail := Label.new()
	detail.text = "Your survival run has ended."
	detail.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	detail.add_theme_font_size_override("font_size",17)
	column.add_child(detail)
	var restart := Button.new()
	restart.text = "START NEW RUN"
	restart.custom_minimum_size = Vector2(0,48)
	restart.pressed.connect(_restart_after_death)
	column.add_child(restart)

func _restart_after_death() -> void:
	GameState.restart_survival_run()
	var player := get_tree().get_first_node_in_group("player") as CharacterBody3D
	if player:
		player.global_position = Vector3(17.0,1.1,4.4)
		player.velocity = Vector3.ZERO
		if player.has_method("set_ui_open"):
			player.set_ui_open(false)
	for interior in get_tree().get_nodes_in_group("interiors"):
		interior.queue_free()
	_game_over_overlay.visible = false
	_inventory_window.visible = false
	_container_window.visible = false
	show_message("New run started. Stay alert.")

func _show_game_over() -> void:
	_game_over_overlay.visible = true
	_inventory_window.visible = false
	_container_window.visible = false
	_set_player_ui_state(true)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	show_message("You died.")

func _make_window(title_text: String, at: Vector2, dimensions: Vector2) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.position = at
	panel.size = dimensions
	panel.custom_minimum_size = dimensions
	panel.add_theme_stylebox_override("panel", _panel_style())
	add_child(panel)
	var margin := MarginContainer.new()
	margin.name = "Margin"
	margin.add_theme_constant_override("margin_left",16)
	margin.add_theme_constant_override("margin_right",16)
	margin.add_theme_constant_override("margin_top",12)
	margin.add_theme_constant_override("margin_bottom",12)
	panel.add_child(margin)
	var column := VBoxContainer.new()
	column.name = "VBox"
	margin.add_child(column)
	var heading := Label.new()
	heading.text = title_text
	heading.add_theme_font_size_override("font_size",20)
	heading.add_theme_color_override("font_color",Color("#e7d4b6"))
	column.add_child(heading)
	var close := Button.new()
	close.text = "CLOSE"
	close.pressed.connect(close_loot)
	column.add_child(close)
	var scroll := ScrollContainer.new()
	scroll.name = "Scroll"
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(scroll)
	var items := VBoxContainer.new()
	items.name = "Items"
	items.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(items)
	return panel

func _panel_style() -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.055,0.067,0.071,0.98)
	style.border_color = Color(0.42,0.39,0.32,0.95)
	style.set_border_width_all(2)
	style.set_corner_radius_all(4)
	return style

func _refresh_inventory() -> void:
	if not is_instance_valid(_inventory_list):
		return
	_clear_children(_inventory_list)
	for stack in GameState.inventory:
		var item_name := String(stack.get("name","Unknown"))
		var count := int(stack.get("count",1))
		var row := HBoxContainer.new()
		_inventory_list.add_child(row)
		var label := Label.new()
		label.text = "%s  x%d" % [item_name,count]
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(label)
		var action := Button.new()
		if item_name.begins_with("Sealed "):
			action.text = "OPEN"
			action.pressed.connect(_open_can.bind(item_name))
		elif item_name == "Frying Pan":
			action.text = "EQUIP"
			action.pressed.connect(_use_item.bind(item_name))
		else:
			action.text = "USE"
			action.pressed.connect(_use_item.bind(item_name))
		row.add_child(action)
		if not _active_container.is_empty():
			var store := Button.new()
			store.text = "STORE"
			store.pressed.connect(_store_item.bind(item_name))
			row.add_child(store)

func _refresh_container() -> void:
	if not is_instance_valid(_container_list) or _active_container.is_empty():
		return
	_clear_children(_container_list)
	var heading := Label.new()
	heading.text = _active_container_title
	_container_list.add_child(heading)
	for stack in GameState.get_container_items(_active_container):
		var item_name := String(stack.get("name","Unknown"))
		var count := int(stack.get("count",1))
		var row := HBoxContainer.new()
		_container_list.add_child(row)
		var label := Label.new()
		label.text = "%s  x%d" % [item_name,count]
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(label)
		var take := Button.new()
		take.text = "TAKE"
		take.pressed.connect(_take_item.bind(item_name))
		row.add_child(take)

func _clear_children(parent: Node) -> void:
	for child in parent.get_children():
		child.queue_free()

func _take_item(item_name: String) -> void:
	GameState.take_from_container(_active_container,item_name)
	_refresh_container()
	_refresh_inventory()

func _store_item(item_name: String) -> void:
	GameState.store_in_container(_active_container,item_name)
	_refresh_container()
	_refresh_inventory()

func _use_item(item_name: String) -> void:
	show_message(GameState.use_inventory_item(item_name))
	_refresh_inventory()

func _open_can(item_name: String) -> void:
	show_message(GameState.open_canned_food(item_name))
	_refresh_inventory()

func _on_container_changed(container_id: String) -> void:
	if container_id == _active_container:
		_refresh_container()

func _refresh_survival(hunger: float, thirst: float, health: float, is_infected: bool) -> void:
	var infection_text := " • BITE INFECTION" if is_infected else ""
	_survival_label.text = "HUNGER %03d  |  THIRST %03d  |  HEALTH %03d%s" % [roundi(hunger),roundi(thirst),roundi(health),infection_text]

func _on_survival_changed(hunger: float, thirst: float, health: float, is_infected: bool) -> void:
	_refresh_survival(hunger,thirst,health,is_infected)

func _on_money_changed(total: int) -> void:
	money_label.text = "CASH  $%d" % total

func _on_job_completed(title: String, reward: int) -> void:
	show_message("%s completed — earned $%d" % [title,reward])
