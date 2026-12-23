extends Node
## Sends low-frequency, loopback-only performance samples to Jarvis Desktop.
## Telemetry is optional: the game remains fully playable when Jarvis is closed.

const TELEMETRY_URL := "http://127.0.0.1:8765/v1/game/telemetry"
const SAMPLE_INTERVAL := 0.5

var _http: HTTPRequest
var _elapsed := 0.0
var _request_pending := false
var _session_id := ""

func _ready() -> void:
	_session_id = "%d-%d" % [OS.get_process_id(), Time.get_ticks_usec()]
	_http = HTTPRequest.new()
	_http.timeout = 1.0
	_http.use_threads = true
	_http.request_completed.connect(_on_request_completed)
	add_child(_http)

func _process(delta: float) -> void:
	_elapsed += delta
	if _elapsed < SAMPLE_INTERVAL or _request_pending:
		return
	_elapsed = 0.0
	_send_sample(delta)

func _send_sample(delta: float) -> void:
	var packet := {
		"schema_version": 1,
		"session_id": _session_id,
		"fps": float(Engine.get_frames_per_second()),
		"frame_time_ms": delta * 1000.0,
		"memory_static_bytes": int(Performance.get_monitor(Performance.MEMORY_STATIC)),
		"object_count": int(Performance.get_monitor(Performance.OBJECT_COUNT)),
		"node_count": int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)),
		"draw_calls": int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		"render_objects": int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)),
		"render_primitives": int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
		"npc_count": get_tree().get_nodes_in_group("game_npcs").size(),
		"vehicle_count": get_tree().get_nodes_in_group("game_vehicles").size(),
	}
	var headers := PackedStringArray(["Content-Type: application/json"])
	var result := _http.request(TELEMETRY_URL, headers, HTTPClient.METHOD_POST, JSON.stringify(packet))
	_request_pending = result == OK

func _on_request_completed(_result: int, _response_code: int, _headers: PackedStringArray, _body: PackedByteArray) -> void:
	_request_pending = false
