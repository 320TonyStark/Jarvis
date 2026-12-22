extends Node
## Persistent money and job state for the local city save.
signal money_changed(total: int)
signal job_completed(title: String, reward: int)

const SAVE_PATH := "user://jarvis_city_save.cfg"
var money: int = 250
var completed_jobs: int = 0

func _ready() -> void:
	load_game()

func complete_job(title: String, reward: int) -> void:
	var safe_reward := maxi(0, reward)
	money += safe_reward
	completed_jobs += 1
	save_game()
	money_changed.emit(money)
	job_completed.emit(title, safe_reward)

func save_game() -> void:
	var save := ConfigFile.new()
	save.set_value("player", "money", money)
	save.set_value("player", "completed_jobs", completed_jobs)
	var error := save.save(SAVE_PATH)
	if error != OK:
		push_warning("Could not save Jarvis City progress: %s" % error_string(error))

func load_game() -> void:
	var save := ConfigFile.new()
	if save.load(SAVE_PATH) != OK:
		return
	money = maxi(0, int(save.get_value("player", "money", 250)))
	completed_jobs = maxi(0, int(save.get_value("player", "completed_jobs", 0)))
