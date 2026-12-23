extends Node
## Persistent city progress plus the core survival simulation.
signal money_changed(total: int)
signal job_completed(title: String, reward: int)
signal survival_changed(hunger: float, thirst: float, health: float, infected: bool)
signal inventory_changed
signal container_changed(title: String, items: Array)
signal container_closed

const SAVE_PATH := "user://jarvis_city_save.cfg"
var money: int = 250
var completed_jobs: int = 0
var hunger: float = 100.0
var thirst: float = 100.0
var health: float = 100.0
var infected: bool = false
var inventory: Array[Dictionary] = []
var containers: Dictionary = {}
var current_container_id: String = ""
var current_container_title: String = ""
var _survival_emit_timer: float = 0.0

func _ready() -> void:
	load_game()
	if inventory.is_empty():
		inventory = [
			{"id":"instant_noodles","name":"Instant noodles","quantity":2,"kind":"food","hunger":30.0,"thirst":-4.0},
			{"id":"canned_soup","name":"Canned soup (sealed)","quantity":2,"kind":"canned"},
			{"id":"canned_beans","name":"Canned beans (sealed)","quantity":1,"kind":"canned"},
			{"id":"can_opener","name":"Can opener","quantity":1,"kind":"tool"},
			{"id":"frying_pan","name":"Frying pan","quantity":1,"kind":"weapon"},
			{"id":"water_bottle","name":"Water bottle","quantity":2,"kind":"drink","thirst":38.0}
		]
	inventory_changed.emit()

func _process(delta: float) -> void:
	hunger = maxf(0.0, hunger - 0.10 * delta)
	thirst = maxf(0.0, thirst - 0.16 * delta)
	if hunger <= 0.0 or thirst <= 0.0:
		health = maxf(0.0, health - 1.0 * delta)
	if infected:
		health = maxf(0.0, health - 0.18 * delta)
	_survival_emit_timer += delta
	if _survival_emit_timer >= 0.5:
		_survival_emit_timer = 0.0
		survival_changed.emit(hunger, thirst, health, infected)

func complete_job(title: String, reward: int) -> void:
	var safe_reward := maxi(0, reward)
	money += safe_reward
	completed_jobs += 1
	save_game()
	money_changed.emit(money)
	job_completed.emit(title, safe_reward)

func has_item(item_id: String) -> bool:
	for item in inventory:
		if str(item.get("id", "")) == item_id and int(item.get("quantity", 0)) > 0:
			return true
	return false

func add_item(item: Dictionary) -> void:
	var item_id := str(item.get("id", ""))
	for existing in inventory:
		if str(existing.get("id", "")) == item_id and str(existing.get("kind", "")) == str(item.get("kind", "")):
			existing["quantity"] = int(existing.get("quantity", 1)) + int(item.get("quantity", 1))
			inventory_changed.emit()
			return
	inventory.append(item.duplicate(true))
	inventory_changed.emit()

func eat_item(index: int) -> bool:
	if index < 0 or index >= inventory.size():
		return false
	var item: Dictionary = inventory[index]
	var kind := str(item.get("kind", ""))
	if kind != "food" and kind != "drink":
		return false
	hunger = clampf(hunger + float(item.get("hunger", 0.0)), 0.0, 100.0)
	thirst = clampf(thirst + float(item.get("thirst", 0.0)), 0.0, 100.0)
	_consume_one(index)
	inventory_changed.emit()
	survival_changed.emit(hunger, thirst, health, infected)
	return true

func open_can(index: int) -> bool:
	if index < 0 or index >= inventory.size() or not has_item("can_opener"):
		return false
	var item: Dictionary = inventory[index]
	var opened: Dictionary = {}
	match str(item.get("id", "")):
		"canned_soup":
			opened = {"id":"soup","name":"Opened canned soup","quantity":1,"kind":"food","hunger":38.0,"thirst":5.0}
		"canned_beans":
			opened = {"id":"beans","name":"Opened canned beans","quantity":1,"kind":"food","hunger":34.0,"thirst":-1.0}
		"canned_peaches":
			opened = {"id":"peaches","name":"Opened canned peaches","quantity":1,"kind":"food","hunger":22.0,"thirst":12.0}
		_:
			return false
	_consume_one(index)
	add_item(opened)
	add_item({"id":"empty_can","name":"Empty can","quantity":1,"kind":"misc"})
	inventory_changed.emit()
	return true

func _consume_one(index: int) -> void:
	var item: Dictionary = inventory[index]
	var quantity := int(item.get("quantity", 1)) - 1
	if quantity <= 0:
		inventory.remove_at(index)
	else:
		item["quantity"] = quantity

func open_container(container_id: String, title: String, starting_items: Array) -> void:
	if not containers.has(container_id):
		var safe_items: Array[Dictionary] = []
		for entry in starting_items:
			if entry is Dictionary:
				safe_items.append(entry.duplicate(true))
		containers[container_id] = safe_items
	current_container_id = container_id
	current_container_title = title
	container_changed.emit(current_container_title, containers[current_container_id])
	var hud := get_tree().get_first_node_in_group("city_hud")
	if hud and hud.has_method("show_container_inventory"):
		hud.show_container_inventory()

func close_container() -> void:
	current_container_id = ""
	current_container_title = ""
	container_closed.emit()

func take_container_item(index: int) -> bool:
	if current_container_id.is_empty() or not containers.has(current_container_id):
		return false
	var contents: Array = containers[current_container_id]
	if index < 0 or index >= contents.size():
		return false
	var item: Dictionary = contents[index]
	contents.remove_at(index)
	add_item(item)
	container_changed.emit(current_container_title, contents)
	return true

func receive_zombie_bite() -> void:
	health = maxf(0.0, health - 15.0)
	infected = true
	var hud := get_tree().get_first_node_in_group("city_hud")
	if hud and hud.has_method("show_message"):
		hud.show_message("A zombie bite exposed you to saliva. Infection has begun.")
	survival_changed.emit(hunger, thirst, health, infected)

func save_game() -> void:
	var save := ConfigFile.new()
	save.set_value("player", "money", money)
	save.set_value("player", "completed_jobs", completed_jobs)
	save.set_value("survival", "hunger", hunger)
	save.set_value("survival", "thirst", thirst)
	save.set_value("survival", "health", health)
	save.set_value("survival", "infected", infected)
	var error := save.save(SAVE_PATH)
	if error != OK:
		push_warning("Could not save Jarvis City progress: %s" % error_string(error))

func load_game() -> void:
	var save := ConfigFile.new()
	if save.load(SAVE_PATH) != OK:
		return
	money = maxi(0, int(save.get_value("player", "money", 250)))
	completed_jobs = maxi(0, int(save.get_value("player", "completed_jobs", 0)))
	hunger = clampf(float(save.get_value("survival", "hunger", 100.0)), 0.0, 100.0)
	thirst = clampf(float(save.get_value("survival", "thirst", 100.0)), 0.0, 100.0)
	health = clampf(float(save.get_value("survival", "health", 100.0)), 0.0, 100.0)
	infected = bool(save.get_value("survival", "infected", false))
