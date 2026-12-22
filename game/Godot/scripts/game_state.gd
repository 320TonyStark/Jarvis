extends Node
## Small persistent economy/job state shared by the city and interiors.
signal money_changed(total: int)
signal job_completed(title: String, reward: int)

var money: int = 250
var completed_jobs: int = 0

func complete_job(title: String, reward: int) -> void:
	var safe_reward := maxi(0, reward)
	money += safe_reward
	completed_jobs += 1
	money_changed.emit(money)
	job_completed.emit(title, safe_reward)
