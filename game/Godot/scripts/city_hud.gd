extends CanvasLayer
@onready var money_label: Label = $Panel/Margin/VBox/Money
@onready var status_label: Label = $Panel/Margin/VBox/Status
@onready var hint_label: Label = $Hint
var _message_timer: float = 0.0

func _ready() -> void:
	add_to_group("city_hud")
	money_label.text = "CASH  $%d" % GameState.money
	GameState.money_changed.connect(_on_money_changed)
	GameState.job_completed.connect(_on_job_completed)
	status_label.text = "Explore the city • E interact • Esc release mouse"
	status_label.modulate = Color("#d7e1e8")
	hint_label.text = "WASD move  •  Shift sprint  •  Space jump  •  E interact/drive"
	hint_label.modulate = Color("#f4e5c5")

func _process(delta: float) -> void:
	if _message_timer > 0.0:
		_message_timer -= delta
		if _message_timer <= 0.0:
			status_label.text = "Explore the city • E interact • Esc release mouse"

func show_message(message: String) -> void:
	status_label.text = message
	_message_timer = 5.0

func _on_money_changed(total: int) -> void:
	money_label.text = "CASH  $%d" % total

func _on_job_completed(title: String, reward: int) -> void:
	show_message("%s completed — earned $%d" % [title, reward])
