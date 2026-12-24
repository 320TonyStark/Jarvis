extends Node
## Persistent survival state, inventory, and searchable container contents.
signal money_changed(total: int)
signal job_completed(title: String, reward: int)
signal survival_changed(hunger: float, thirst: float, health: float, infected: bool)
signal inventory_changed()
signal container_changed(container_id: String)
signal player_died()

const SAVE_PATH := "user://jarvis_city_save.cfg"
var money: int = 250
var completed_jobs: int = 0
var hunger: float = 100.0
var thirst: float = 100.0
var health: float = 100.0
var infected: bool = false
var pan_equipped: bool = false
var inventory: Array[Dictionary] = []
var containers: Dictionary = {}
var _needs_clock := 0.0
var _save_clock := 0.0
var _death_emitted := false

func _ready() -> void:
	load_game()
	if inventory.is_empty():
		add_item("Bandage", 2)
		add_item("Noodles", 1)
	_check_death()

func _process(delta: float) -> void:
	if health <= 0.0:
		return
	_needs_clock += delta
	if _needs_clock < 1.0:
		return
	var elapsed := _needs_clock
	_needs_clock = 0.0
	_save_clock += elapsed
	hunger = maxf(0.0, hunger - 0.18 * elapsed)
	thirst = maxf(0.0, thirst - 0.28 * elapsed)
	if hunger <= 0.0 or thirst <= 0.0:
		health = maxf(0.0, health - 0.35 * elapsed)
	_check_death()
	survival_changed.emit(hunger, thirst, health, infected)
	if _save_clock >= 30.0:
		_save_clock = 0.0
		save_game()

func _check_death() -> void:
	if health <= 0.0 and not _death_emitted:
		health = 0.0
		_death_emitted = true
		save_game()
		player_died.emit()

func restart_survival_run() -> void:
	health = 100.0
	hunger = 85.0
	thirst = 85.0
	infected = false
	pan_equipped = false
	_death_emitted = false
	survival_changed.emit(hunger, thirst, health, infected)
	save_game()

func complete_job(title: String, reward: int) -> void:
	var safe_reward := maxi(0, reward)
	money += safe_reward
	completed_jobs += 1
	save_game()
	money_changed.emit(money)
	job_completed.emit(title, safe_reward)

func add_item(item_name: String, amount: int = 1) -> void:
	if amount <= 0:
		return
	for stack in inventory:
		if String(stack.get("name", "")) == item_name:
			stack["count"] = int(stack.get("count", 0)) + amount
			inventory_changed.emit()
			save_game()
			return
	inventory.append({"name": item_name, "count": amount})
	inventory_changed.emit()
	save_game()

func remove_item(item_name: String, amount: int = 1) -> bool:
	for index in range(inventory.size()):
		if String(inventory[index].get("name", "")) == item_name and int(inventory[index].get("count", 0)) >= amount:
			inventory[index]["count"] = int(inventory[index]["count"]) - amount
			if int(inventory[index]["count"]) <= 0:
				inventory.remove_at(index)
			inventory_changed.emit()
			save_game()
			return true
	return false

func has_item(item_name: String) -> bool:
	for stack in inventory:
		if String(stack.get("name", "")) == item_name and int(stack.get("count", 0)) > 0:
			return true
	return false

func use_inventory_item(item_name: String) -> String:
	if health <= 0.0:
		return "You cannot use items while incapacitated."
	match item_name:
		"Noodles":
			if remove_item("Noodles"):
				hunger = minf(100.0, hunger + 24.0)
				thirst = minf(100.0, thirst + 2.0)
				survival_changed.emit(hunger, thirst, health, infected)
				save_game()
				return "You ate a pack of noodles."
		"Canned Beans", "Canned Corn", "Canned Soup":
			if remove_item(item_name):
				hunger = minf(100.0, hunger + 19.0)
				survival_changed.emit(hunger, thirst, health, infected)
				save_game()
				return "You ate %s." % item_name.to_lower()
		"Sealed Canned Beans", "Sealed Canned Corn", "Sealed Canned Soup":
			return "Open this can with a Can Opener first."
		"Water Bottle":
			if remove_item("Water Bottle"):
				thirst = minf(100.0, thirst + 38.0)
				survival_changed.emit(hunger, thirst, health, infected)
				save_game()
				return "You drank some water."
		"Bandage":
			if health < 100.0 and remove_item("Bandage"):
				health = minf(100.0, health + 18.0)
				survival_changed.emit(hunger, thirst, health, infected)
				save_game()
				return "You used a bandage."
		"Frying Pan":
			pan_equipped = true
			return "Frying pan equipped. Left-click to swing it."
	return "Nothing to use that item on."

func open_canned_food(item_name: String) -> String:
	if not item_name.begins_with("Sealed "):
		return "That can is already open."
	if not has_item("Can Opener"):
		return "You need a Can Opener."
	if not remove_item(item_name):
		return "You no longer have that can."
	var food := item_name.trim_prefix("Sealed ")
	add_item(food)
	return "%s opened." % food

func ensure_container(container_id: String, starting_items: Array[Dictionary]) -> void:
	if not containers.has(container_id):
		containers[container_id] = starting_items.duplicate(true)
		save_game()

func get_container_items(container_id: String) -> Array:
	if not containers.has(container_id):
		containers[container_id] = []
	return containers[container_id]

func take_from_container(container_id: String, item_name: String) -> bool:
	var contents: Array = get_container_items(container_id)
	for index in range(contents.size()):
		if String(contents[index].get("name", "")) == item_name and int(contents[index].get("count", 0)) > 0:
			contents[index]["count"] = int(contents[index]["count"]) - 1
			if int(contents[index]["count"]) <= 0:
				contents.remove_at(index)
			add_item(item_name)
			container_changed.emit(container_id)
			save_game()
			return true
	return false

func store_in_container(container_id: String, item_name: String) -> bool:
	if not remove_item(item_name):
		return false
	var contents: Array = get_container_items(container_id)
	for stack in contents:
		if String(stack.get("name", "")) == item_name:
			stack["count"] = int(stack.get("count", 0)) + 1
			container_changed.emit(container_id)
			save_game()
			return true
	contents.append({"name": item_name, "count": 1})
	container_changed.emit(container_id)
	save_game()
	return true

func receive_zombie_bite() -> void:
	if health <= 0.0:
		return
	health = maxf(0.0, health - 18.0)
	# Infection is transmitted only by a zombie bite (saliva), never by blood.
	infected = true
	_check_death()
	survival_changed.emit(hunger, thirst, health, infected)
	save_game()

func save_game() -> void:
	var save := ConfigFile.new()
	save.set_value("player", "money", money)
	save.set_value("player", "completed_jobs", completed_jobs)
	save.set_value("player", "hunger", hunger)
	save.set_value("player", "thirst", thirst)
	save.set_value("player", "health", health)
	save.set_value("player", "infected", infected)
	save.set_value("player", "inventory", inventory)
	save.set_value("player", "containers", containers)
	save.set_value("player", "pan_equipped", pan_equipped)
	var error := save.save(SAVE_PATH)
	if error != OK:
		push_warning("Could not save Jarvis City progress: %s" % error_string(error))

func load_game() -> void:
	var save := ConfigFile.new()
	if save.load(SAVE_PATH) != OK:
		return
	money = maxi(0, int(save.get_value("player", "money", 250)))
	completed_jobs = maxi(0, int(save.get_value("player", "completed_jobs", 0)))
	hunger = clampf(float(save.get_value("player", "hunger", 100.0)), 0.0, 100.0)
	thirst = clampf(float(save.get_value("player", "thirst", 100.0)), 0.0, 100.0)
	health = clampf(float(save.get_value("player", "health", 100.0)), 0.0, 100.0)
	infected = bool(save.get_value("player", "infected", false))
	pan_equipped = bool(save.get_value("player", "pan_equipped", false))
	inventory.clear()
	for entry in save.get_value("player", "inventory", []):
		if entry is Dictionary:
			inventory.append(entry)
	containers = save.get_value("player", "containers", {})
	_death_emitted = health <= 0.0
