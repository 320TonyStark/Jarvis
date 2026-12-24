extends Node3D
## Furnished, enterable suburban home with a kitchen, dining area, living room and bedroom.
@export var room_title: String = "Neighborhood Home"
var _player: Node3D
var _exit_position: Vector3
var _room_id := "home"

func _ready() -> void:
	add_to_group("interiors")

func enter(player: Node3D) -> void:
	_player = player
	_exit_position = global_position + Vector3(0, 1.1, 7.0)
	_player.global_position = global_position + Vector3(0, 1.1, 2.0)
	_room_id = "home_%d_%d" % [roundi(global_position.x), roundi(global_position.z)]
	_build_room()
	_show_message("%s — E searches cupboards, drawers and storage." % room_title)

func leave(player: Node3D) -> void:
	player.global_position = _exit_position
	queue_free()

func _build_room() -> void:
	# Structure: a compact 12 m house with a clear entrance and room divisions.
	_solid_box("Floor", Vector3(0,-0.15,0), Vector3(12,0.3,12), Color("#62594e"))
	_solid_box("Ceiling", Vector3(0,3.35,0), Vector3(12,0.18,12), Color("#494943"))
	_solid_box("BackWall", Vector3(0,1.7,-6), Vector3(12,3.4,0.25), Color("#aaa18e"))
	_solid_box("LeftWall", Vector3(-6,1.7,0), Vector3(0.25,3.4,12), Color("#9d9584"))
	_solid_box("RightWall", Vector3(6,1.7,0), Vector3(0.25,3.4,12), Color("#9d9584"))
	_solid_box("FrontLeft", Vector3(-4.25,1.7,6), Vector3(3.5,3.4,0.25), Color("#aaa18e"))
	_solid_box("FrontRight", Vector3(4.25,1.7,6), Vector3(3.5,3.4,0.25), Color("#aaa18e"))
	_solid_box("EntryHeader", Vector3(0,3.05,6), Vector3(5.0,0.7,0.25), Color("#aaa18e"))
	_prop_box("Baseboard_Back", Vector3(0,0.12,-5.82), Vector3(11.5,0.22,0.08), Color("#554b40"))
	_prop_box("Baseboard_Left", Vector3(-5.82,0.12,0), Vector3(0.08,0.22,11.5), Color("#554b40"))
	_prop_box("Baseboard_Right", Vector3(5.82,0.12,0), Vector3(0.08,0.22,11.5), Color("#554b40"))
	# Kitchen: base cabinets, worktop, sink, stove, upper cabinets and refrigerator.
	_solid_box("KitchenBaseCabinets", Vector3(0,0.72,-4.7), Vector3(5.0,1.35,1.15), Color("#625344"))
	_prop_box("KitchenCountertop", Vector3(0,1.43,-4.7), Vector3(5.18,0.13,1.28), Color("#343b3a"))
	for x in [-2.0,-1.0,0.0,1.0,2.0]:
		_prop_box("CabinetDoor", Vector3(x,0.77,-4.105), Vector3(0.91,0.94,0.055), Color("#8b765e"))
		_prop_box("CabinetHandle", Vector3(x+0.32,0.78,-4.06), Vector3(0.045,0.24,0.045), Color("#b0a28a"))
	_solid_box("UpperCabinetLeft", Vector3(-1.45,2.48,-5.42), Vector3(1.8,1.25,0.62), Color("#76634f"))
	_solid_box("UpperCabinetRight", Vector3(1.45,2.48,-5.42), Vector3(1.8,1.25,0.62), Color("#76634f"))
	for x in [-1.9,-1.0,1.0,1.9]:
		_prop_box("UpperCabinetPanel", Vector3(x,2.48,-5.08), Vector3(0.78,1.05,0.045), Color("#9a846a"))
		_prop_box("UpperCabinetPull", Vector3(x+0.25,2.48,-5.03), Vector3(0.035,0.2,0.035), Color("#b9aa8e"))
	_prop_box("SinkBasin", Vector3(-0.85,1.51,-4.63), Vector3(0.95,0.08,0.72), Color("#a6aaa5"))
	_prop_box("SinkFaucet", Vector3(-0.85,1.75,-4.95), Vector3(0.07,0.42,0.07), Color("#9da6a4"))
	_prop_box("StoveTop", Vector3(1.38,1.52,-4.63), Vector3(1.18,0.09,0.88), Color("#242829"))
	for x in [1.05,1.7]:
		for z in [-4.9,-4.38]:
			_prop_cylinder("Burner", Vector3(x,1.59,z), 0.19, 0.035, Color("#111516"))
	_solid_box("RefrigeratorBody", Vector3(4.55,1.25,-4.7), Vector3(1.55,2.5,1.45), Color("#8c9695"))
	_prop_box("FridgeDoor", Vector3(4.55,1.3,-3.94), Vector3(1.42,2.24,0.07), Color("#aeb6b2"))
	_prop_box("FridgeHandle", Vector3(5.12,1.35,-3.86), Vector3(0.055,0.72,0.06), Color("#454d4d"))
	# Small appliances and kitchen clutter give the counter scale and life.
	_prop_box("Microwave", Vector3(-2.05,1.88,-4.65), Vector3(0.82,0.62,0.62), Color("#252b2d"))
	_prop_box("MicrowaveGlass", Vector3(-2.05,1.9,-4.32), Vector3(0.58,0.38,0.025), Color("#18262b"))
	_prop_cylinder("UtensilCup", Vector3(0.35,1.72,-4.45), 0.12, 0.34, Color("#77776d"))
	# Dining area.
	_prop_box("DiningTableTop", Vector3(-2.0,0.92,-0.6), Vector3(2.8,0.16,1.55), Color("#60452f"))
	for x in [-3.15,-0.85]:
		for z in [-1.15,-0.05]:
			_solid_box("DiningTableLeg", Vector3(x,0.44,z), Vector3(0.13,0.88,0.13), Color("#493629"))
	for chair_pos in [Vector3(-3.8,0.5,-0.6),Vector3(-0.2,0.5,-0.6),Vector3(-2.0,0.5,-1.75)]:
		_solid_box("DiningChairSeat", chair_pos, Vector3(0.72,0.14,0.72), Color("#73553b"))
		_solid_box("DiningChairBack", chair_pos+Vector3(0,0.58,0.31), Vector3(0.72,1.0,0.12), Color("#73553b"))
	# Living room with rug, sofa, cushions, coffee table and lamp.
	_prop_box("LivingRoomRug", Vector3(2.4,0.035,1.45), Vector3(4.4,0.07,3.0), Color("#514c43"))
	_solid_box("SofaBase", Vector3(2.5,0.52,2.25), Vector3(3.4,0.8,1.15), Color("#55564f"))
	_solid_box("SofaBack", Vector3(2.5,1.08,2.72), Vector3(3.4,1.15,0.32), Color("#62635a"))
	for x in [1.35,2.5,3.65]:
		_prop_box("SofaCushion", Vector3(x,0.99,2.18), Vector3(1.0,0.2,0.83), Color("#777467"))
	_prop_box("CoffeeTableTop", Vector3(2.5,0.55,0.35), Vector3(2.1,0.12,1.0), Color("#493a2d"))
	_prop_box("CoffeeTableLeg", Vector3(2.5,0.28,0.35), Vector3(1.8,0.5,0.08), Color("#302c27"))
	_prop_cylinder("FloorLampStem", Vector3(4.65,1.1,0.1), 0.045, 2.2, Color("#343737"))
	_prop_box("FloorLampShade", Vector3(4.65,2.22,0.1), Vector3(0.55,0.4,0.55), Color("#b6a27e"))
	# Bedroom zone, bed, mattress, pillows and bedside table.
	_solid_box("BedroomDividerFront", Vector3(-3.0,1.55,0.4), Vector3(0.16,3.1,0.8), Color("#898273"))
	_solid_box("BedroomDividerBack", Vector3(-3.0,1.55,4.0), Vector3(0.16,3.1,3.6), Color("#898273"))
	_prop_box("BedroomOpeningHeader", Vector3(-3.0,2.95,1.65), Vector3(0.18,0.35,1.7), Color("#898273"))
	_solid_box("BedFrame", Vector3(-4.55,0.48,2.8), Vector3(2.35,0.65,3.1), Color("#4c4035"))
	_prop_box("Mattress", Vector3(-4.55,0.9,2.8), Vector3(2.28,0.25,3.0), Color("#b7b2a5"))
	_prop_box("BedBlanket", Vector3(-4.55,1.05,3.55), Vector3(2.2,0.12,1.45), Color("#68716c"))
	for x in [-5.15,-3.95]:
		_prop_box("Pillow", Vector3(x,1.08,1.65), Vector3(0.95,0.2,0.55), Color("#d0c9b8"))
	_solid_box("BedsideTable", Vector3(-4.55,0.65,0.65), Vector3(0.9,1.25,0.75), Color("#594735"))
	_prop_box("BedsideDrawer", Vector3(-4.55,0.75,0.25), Vector3(0.75,0.28,0.035), Color("#8a7054"))
	# Windows and curtains make the room read as a house rather than an empty box.
	_prop_box("KitchenWindowGlass", Vector3(-3.9,2.05,-5.82), Vector3(1.7,1.2,0.035), Color("#334b56"))
	_prop_box("KitchenWindowSill", Vector3(-3.9,1.42,-5.7), Vector3(2.0,0.12,0.32), Color("#665747"))
	_prop_box("LivingWindowGlass", Vector3(5.82,2.05,1.0), Vector3(0.035,1.25,2.1), Color("#334b56"))
	_prop_box("LivingCurtain", Vector3(5.72,2.05,1.0), Vector3(0.12,1.8,2.5), Color("#776e60"))
	# Containers are in front of the actual furniture so the interaction ray can hit them.
	_make_container("Upper cabinet","upper_cabinet",Vector3(-1.45,2.2,-4.92),Vector3(1.7,1.25,0.9),[
		{"name":"Noodles","count":2},{"name":"Sealed Canned Beans","count":2}
	])
	_make_container("Upper cabinet right","upper_cabinet_right",Vector3(1.45,2.2,-4.92),Vector3(1.7,1.25,0.9),[
		{"name":"Sealed Canned Soup","count":1},{"name":"Noodles","count":1}
	])
	_make_container("Kitchen drawer","kitchen_drawer",Vector3(0,1.35,-3.92),Vector3(1.25,0.75,0.7),[
		{"name":"Can Opener","count":1},{"name":"Frying Pan","count":1}
	])
	_make_container("Pantry cupboard","pantry_cupboard",Vector3(3.45,1.5,-3.55),Vector3(1.25,1.9,0.9),[
		{"name":"Sealed Canned Corn","count":2},{"name":"Water Bottle","count":1},{"name":"Sealed Canned Soup","count":1}
	])
	_make_container("Refrigerator","refrigerator",Vector3(4.55,1.25,-3.15),Vector3(1.4,2.3,0.9),[
		{"name":"Water Bottle","count":2},{"name":"Noodles","count":1}
	])
	_make_container("Bedside drawer","bedside_drawer",Vector3(-4.55,0.8,1.0),Vector3(0.9,1.0,0.8),[
		{"name":"Bandage","count":1}
	])
	_make_container("Cardboard box","hall_box",Vector3(0.2,0.55,4.5),Vector3(1.2,1.0,1.0),[
		{"name":"Bandage","count":1},{"name":"Noodles","count":1}
	])
	var exit := Area3D.new()
	exit.name = "ExitDoor"
	exit.position = Vector3(0,1.0,5.55)
	var exit_shape_node := CollisionShape3D.new()
	var exit_shape := BoxShape3D.new()
	exit_shape.size = Vector3(2.6,2.0,1.0)
	exit_shape_node.shape = exit_shape
	exit.add_child(exit_shape_node)
	exit.set_script(load("res://scripts/exit_door.gd"))
	add_child(exit)

func _make_container(title: String, suffix: String, position: Vector3, size: Vector3, items: Array[Dictionary]) -> void:
	var area := Area3D.new()
	area.name = "Search_" + suffix
	area.position = position
	var shape_node := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	shape_node.shape = shape
	area.add_child(shape_node)
	area.set_script(load("res://scripts/container_interactable.gd"))
	area.set("container_id", _room_id + "_" + suffix)
	area.set("container_title", title)
	area.set("starting_items", items)
	add_child(area)

func _solid_box(label: String, position: Vector3, size: Vector3, color: Color) -> void:
	var body := StaticBody3D.new()
	body.name = label
	body.position = position
	body.add_child(_make_box_mesh(label + "Visual", size, color))
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.add_child(collision)
	add_child(body)

func _prop_box(label: String, position: Vector3, size: Vector3, color: Color) -> void:
	var mesh := _make_box_mesh(label, size, color)
	mesh.position = position
	add_child(mesh)

func _prop_cylinder(label: String, position: Vector3, radius: float, height: float, color: Color) -> void:
	var mesh := MeshInstance3D.new()
	mesh.name = label
	var cylinder := CylinderMesh.new()
	cylinder.top_radius = radius
	cylinder.bottom_radius = radius
	cylinder.height = height
	mesh.mesh = cylinder
	mesh.position = position
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.9
	mesh.material_override = material
	add_child(mesh)

func _make_box_mesh(label: String, size: Vector3, color: Color) -> MeshInstance3D:
	var mesh_node := MeshInstance3D.new()
	mesh_node.name = label
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh_node.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.88
	mesh_node.material_override = material
	return mesh_node

func _show_message(message: String) -> void:
	var hud := get_tree().get_first_node_in_group("city_hud")
	if hud and hud.has_method("show_message"):
		hud.show_message(message)
