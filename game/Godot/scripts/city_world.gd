extends Node3D
class_name JarvisCityWorld

@export_range(2, 8, 1) var blocks_per_side: int = 5
@export var block_spacing: float = 34.0
@export var road_width: float = 11.0
@export var generate_on_ready: bool = true
var _materials: Dictionary = {}
# Static decorative boxes share a small number of MultiMesh draw calls instead
# of creating hundreds of individual MeshInstance3D nodes.
var _visual_batches: Dictionary = {}
# Shared meshes and MultiMesh batches for repeated static trees and streetlights.
var _static_meshes: Dictionary = {}
var _mesh_visual_batches: Dictionary = {}
var _rng := RandomNumberGenerator.new()

func _ready() -> void:
	if generate_on_ready:
		generate_city()

func generate_city() -> void:
	for child in get_children():
		child.queue_free()
	_materials.clear()
	_rng.seed = 20261222
	_make_ground()
	var half := float(blocks_per_side - 1) * block_spacing * 0.5
	for i in range(blocks_per_side):
		var offset := float(i) * block_spacing - half
		_make_road(Vector3(offset, 0.02, 0), Vector3(road_width, 0.04, blocks_per_side * block_spacing + road_width))
		_make_road(Vector3(0, 0.021, offset), Vector3(blocks_per_side * block_spacing + road_width, 0.04, road_width))
		_make_sidewalks(offset, half)
	for x in range(blocks_per_side - 1):
		for z in range(blocks_per_side - 1):
			var center := Vector3((float(x) - float(blocks_per_side - 2) * 0.5) * block_spacing, 0,
				(float(z) - float(blocks_per_side - 2) * 0.5) * block_spacing)
			_make_building(center, x, z)
	_spawn_traffic(4, half)
	_spawn_pedestrians(10)
	_spawn_zombies(8, half)
	_spawn_player_car()
	_spawn_street_furniture(half)
	_flush_visual_batches()
	_flush_mesh_visual_batches()

func _make_ground() -> void:
	_solid_box("Ground", Vector3(0,-0.4,0), Vector3(210,0.8,210), Color("#65756d"))

func _make_road(position: Vector3, size: Vector3) -> void:
	var road := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	road.mesh = mesh
	road.position = position
	road.material_override = _material("road", Color("#28343d"), 0.96)
	add_child(road)
	# Dashed lane markings are cheap, static meshes.
	if size.x < size.z:
		for z in range(-int(size.z * 0.5) + 5, int(size.z * 0.5) - 4, 9):
			_solid_visual("LaneMark", position + Vector3(0,0.026,z), Vector3(0.16,0.025,3.2), Color("#d7c99a"))
	else:
		for x in range(-int(size.x * 0.5) + 5, int(size.x * 0.5) - 4, 9):
			_solid_visual("LaneMark", position + Vector3(x,0.026,0), Vector3(3.2,0.025,0.16), Color("#d7c99a"))

func _make_sidewalks(road_offset: float, half: float) -> void:
	for side in [-1.0, 1.0]:
		var p := Vector3(road_offset + side * (road_width * 0.5 + 1.3), 0.13, 0)
		_solid_visual("Sidewalk", p, Vector3(2.6,0.22,half*2.0+road_width), Color("#a9a69a"))
		var q := Vector3(0,0.135,road_offset + side * (road_width * 0.5 + 1.3))
		_solid_visual("Sidewalk", q, Vector3(half*2.0+road_width,0.22,2.6), Color("#a9a69a"))

func _make_building(center: Vector3, x: int, z: int) -> void:
	# Give the outskirts recognizable single-family homes instead of repeating
	# anonymous apartment/shop blocks. Their open entry is backed by a real room.
	if (x + z) % 2 == 0:
		_make_suburban_home(center, x, z)
		return
	var width := _rng.randf_range(14.0, 18.0)
	var depth := _rng.randf_range(14.0, 18.0)
	var floors := _rng.randi_range(2, 6)
	var height := float(floors) * 3.15
	var wall_colors := [Color("#c7b99f"),Color("#a96e56"),Color("#71868c"),Color("#c8c6b9"),Color("#8a8176")]
	var wall_color: Color = wall_colors[_rng.randi_range(0, wall_colors.size()-1)]
	var trim := Color("#343c43")
	if _try_make_blender_building(center, x, z, floors):
		return
	var building := Node3D.new()
	building.name = "Building_%02d_%02d" % [x,z]
	building.position = center
	add_child(building)
	# Three solid sides plus a split front wall make a real doorway opening.
	_solid_box_child(building,"BackWall",Vector3(0,height*0.5,depth*0.5),Vector3(width,height,0.45),wall_color)
	_solid_box_child(building,"LeftWall",Vector3(-width*0.5,height*0.5,0),Vector3(0.45,height,depth),wall_color)
	_solid_box_child(building,"RightWall",Vector3(width*0.5,height*0.5,0),Vector3(0.45,height,depth),wall_color)
	_solid_box_child(building,"FrontLeft",Vector3(-width*0.34,height*0.5,-depth*0.5),Vector3(width*0.32,height,0.45),wall_color)
	_solid_box_child(building,"FrontRight",Vector3(width*0.34,height*0.5,-depth*0.5),Vector3(width*0.32,height,0.45),wall_color)
	_solid_box_child(building,"DoorLintel",Vector3(0,height-0.25,-depth*0.5),Vector3(width*0.36,0.5,0.45),trim)
	_solid_visual_child(building,"Roof",Vector3(0,height+0.12,0),Vector3(width+0.6,0.24,depth+0.6),trim)
	_solid_visual_child(building,"EntryCanopy",Vector3(0,2.75,-depth*0.5-0.9),Vector3(4.0,0.22,2.1),trim)
	for floor in range(floors):
		var y := 1.8 + float(floor)*3.15
		for column in range(3):
			var wx := -width*0.34 + float(column)*width*0.34
			if absf(wx) < 1.5:
				continue
			_solid_visual_child(building,"Window",Vector3(wx,y,-depth*0.5-0.24),Vector3(1.55,1.3,0.09),Color("#263f50"))
			_solid_visual_child(building,"Window",Vector3(wx,y,depth*0.5+0.24),Vector3(1.55,1.3,0.09),Color("#263f50"))
			var side_z := -depth*0.28 + float(column)*depth*0.28
			_solid_visual_child(building,"SideWindow",Vector3(-width*0.5-0.24,y,side_z),Vector3(0.09,1.3,1.35),Color("#263f50"))
			_solid_visual_child(building,"SideWindow",Vector3(width*0.5+0.24,y,side_z),Vector3(0.09,1.3,1.35),Color("#263f50"))
	# Door target is an Area3D so the player can look at it without a solid door blocking the ray.
	var door := Area3D.new()
	door.name = "Entrance"
	door.position = Vector3(0,1.2,-depth*0.5-0.38)
	var door_shape_node := CollisionShape3D.new()
	var door_shape := BoxShape3D.new()
	door_shape.size = Vector3(2.2,2.4,1.0)
	door_shape_node.shape = door_shape
	door.add_child(door_shape_node)
	door.set_script(load("res://scripts/interactable_building.gd"))
	door.set("building_label", building.name)
	door.set("room_title", ["Suburban Family Home","Small Neighborhood Home","Abandoned House","Corner House"][int((x+z)%4)])
	building.add_child(door)


func _make_suburban_home(center: Vector3, x: int, z: int) -> void:
	var home := Node3D.new()
	home.name = "SuburbanHome_%02d_%02d" % [x,z]
	home.position = center
	add_child(home)
	# Use the authored Blender house when the generated pack is installed.
	# The fallback below remains available for a clean source checkout.
	var authored_house: PackedScene = null
	if ResourceLoader.exists("res://assets/generated/SM_Suburban_House.glb"):
		authored_house = load("res://assets/generated/SM_Suburban_House.glb") as PackedScene
	if authored_house:
		home.add_child(authored_house.instantiate())
		_collision_box_child(home,"RearWall",Vector3(0,1.9,5.65),Vector3(12.0,3.4,0.22))
		_collision_box_child(home,"LeftWall",Vector3(-6.0,1.9,0),Vector3(0.22,3.4,11.5))
		_collision_box_child(home,"RightWall",Vector3(6.0,1.9,0),Vector3(0.22,3.4,11.5))
		_collision_box_child(home,"FrontLeft",Vector3(-3.95,1.9,-5.65),Vector3(4.1,3.4,0.22))
		_collision_box_child(home,"FrontRight",Vector3(3.95,1.9,-5.65),Vector3(4.1,3.4,0.22))
		_collision_box_child(home,"FrontHeader",Vector3(0,3.25,-5.65),Vector3(3.8,0.7,0.22))
		_add_home_entrance(home, "Suburban Family Home", ["Suburban Family Home","Abandoned Ranch House","Small Neighborhood Home","Corner Family Home"][(x+z)%4])
		return
	var siding_colors := [Color("#8c8877"), Color("#a18e78"), Color("#777d78"), Color("#9b9a8c")]
	var siding: Color = siding_colors[_rng.randi_range(0, siding_colors.size()-1)]
	var trim := Color("#d0c6ae")
	var roof := Color("#34383a")
	var width := 14.0
	var depth := 13.0
	var wall_height := 3.35
	_solid_box_child(home,"HouseFoundation",Vector3(0,0.22,0),Vector3(14.4,0.44,13.4),Color("#77736a"))
	# Main walls, with a proper front doorway facing the street (-Z).
	_solid_box_child(home,"RearWall",Vector3(0,1.9,6.45),Vector3(width,3.35,0.22),siding)
	_solid_box_child(home,"LeftWall",Vector3(-7,1.9,0),Vector3(0.22,3.35,13.0),siding)
	_solid_box_child(home,"RightWall",Vector3(7,1.9,0),Vector3(0.22,3.35,13.0),siding)
	_solid_box_child(home,"FrontLeft",Vector3(-4.45,1.9,-6.45),Vector3(5.1,3.35,0.22),siding)
	_solid_box_child(home,"FrontRight",Vector3(4.45,1.9,-6.45),Vector3(5.1,3.35,0.22),siding)
	_solid_box_child(home,"FrontHeader",Vector3(0,3.15,-6.45),Vector3(3.8,0.85,0.22),siding)
	_solid_visual_child(home,"RoofLeft",Vector3(-3.55,4.15,0),Vector3(7.9,0.28,14.0),roof)
	_solid_visual_child(home,"RoofRight",Vector3(3.55,4.15,0),Vector3(7.9,0.28,14.0),roof)
	# Gable end and fascia boards make the silhouette read as a house.
	_solid_visual_child(home,"FrontGable",Vector3(0,4.05,-6.32),Vector3(0.18,2.1,0.2),trim)
	_solid_visual_child(home,"FrontFascia",Vector3(0,5.05,-6.48),Vector3(14.3,0.2,0.22),trim)
	# Windows have deep frames, sills, mullions and dark reflective glass.
	for wx in [-4.8,4.8]:
		_solid_visual_child(home,"FrontWindowGlass",Vector3(wx,2.05,-6.59),Vector3(2.0,1.45,0.08),Color("#253b43"))
		for dx in [-1.08,1.08]:
			_solid_visual_child(home,"WindowJamb",Vector3(wx+dx,2.05,-6.68),Vector3(0.12,1.72,0.14),trim)
		for wy in [1.2,2.9]:
			_solid_visual_child(home,"WindowRail",Vector3(wx,wy,-6.68),Vector3(2.28,0.12,0.14),trim)
		_solid_visual_child(home,"WindowMullion",Vector3(wx,2.05,-6.7),Vector3(0.08,1.45,0.1),trim)
	# Porch, steps, posts and a visibly framed front door.
	_solid_visual_child(home,"Porch",Vector3(0,0.42,-7.35),Vector3(6.0,0.22,2.5),Color("#777064"))
	_solid_visual_child(home,"PorchRoof",Vector3(0,3.25,-7.45),Vector3(6.4,0.2,2.6),roof)
	for px in [-2.7,2.7]:
		_solid_visual_child(home,"PorchPost",Vector3(px,1.85,-8.35),Vector3(0.18,2.9,0.18),trim)
	_solid_visual_child(home,"FrontDoor",Vector3(0,1.45,-6.61),Vector3(1.45,2.75,0.12),Color("#4b4034"))
	_solid_visual_child(home,"DoorInset",Vector3(0,1.65,-6.69),Vector3(1.05,1.45,0.035),Color("#74604a"))
	_solid_visual_child(home,"DoorKnob",Vector3(0.52,1.35,-6.74),Vector3(0.08,0.08,0.08),Color("#b5a16d"))
	_solid_visual_child(home,"FrontStep",Vector3(0,0.16,-8.75),Vector3(3.4,0.28,0.85),Color("#89857a"))
	# Siding courses, gutters and a chimney break up the large flat surfaces.
	for y in [0.65,0.95,1.25,1.55,1.85,2.15,2.45,2.75,3.05]:
		_solid_visual_child(home,"SidingCourse",Vector3(0,y,-6.59),Vector3(13.8,0.035,0.035),Color("#625f56"))
	_solid_visual_child(home,"Chimney",Vector3(-4.7,5.0,3.8),Vector3(1.0,3.2,1.0),Color("#755d4d"))
	# A small yard: fence sections, mailbox, shrubs and patchy grass.
	for side in [-1.0,1.0]:
		for index in range(5):
			var zpos := -10.5 + float(index)*1.15
			_solid_visual_child(home,"FencePicket",Vector3(side*8.0,0.75,zpos),Vector3(0.12,1.5,0.65),Color("#817b6d"))
		_solid_visual_child(home,"FenceRail",Vector3(side*8.0,0.45,-8.2),Vector3(0.16,0.14,5.8),trim)
		_solid_visual_child(home,"FenceRail",Vector3(side*8.0,1.0,-8.2),Vector3(0.16,0.14,5.8),trim)
		_solid_visual_child(home,"Shrub",Vector3(side*5.8,0.65,-9.0),Vector3(1.6,1.1,1.4),Color("#435744"))
	_solid_visual_child(home,"MailboxPost",Vector3(5.9,0.8,-11.2),Vector3(0.12,1.6,0.12),Color("#51483c"))
	_solid_visual_child(home,"Mailbox",Vector3(5.9,1.55,-11.2),Vector3(0.55,0.42,0.75),Color("#4c5553"))
	var door := Area3D.new()
	door.name = "Entrance"
	door.position = Vector3(0,1.2,-6.95)
	var shape_node := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(2.2,2.4,1.0)
	shape_node.shape = shape
	door.add_child(shape_node)
	door.set_script(load("res://scripts/interactable_building.gd"))
	door.set("building_label",home.name)
	door.set("room_title",["Suburban Family Home","Abandoned Ranch House","Small Neighborhood Home","Corner Family Home"][(x+z)%4])
	home.add_child(door)

func _try_make_blender_building(center: Vector3, x: int, z: int, floors: int) -> bool:
	var variant := "SM_Lowrise" if floors <= 3 else ("SM_Midrise" if floors <= 5 else "SM_Corner")
	var asset_path := "res://assets/generated/" + variant + ".glb"
	if not ResourceLoader.exists(asset_path):
		return false
	var packed := load(asset_path) as PackedScene
	if packed == null:
		push_warning("Blender building asset could not be loaded: " + asset_path)
		return false
	var dimensions := Vector3(15.5, 9.6, 15.5)
	if variant == "SM_Midrise":
		dimensions = Vector3(16.0, 15.8, 15.0)
	elif variant == "SM_Corner":
		dimensions = Vector3(15.0, 18.6, 15.5)
	var building := Node3D.new()
	building.name = "Building_%02d_%02d" % [x,z]
	building.position = center
	add_child(building)
	var model := packed.instantiate()
	model.name = "BlenderAuthoredArchitecture"
	building.add_child(model)
	# Collision follows the same open-front layout as the original buildings.
	_add_building_collision(building, "BackWall", Vector3(0,dimensions.y*0.5,dimensions.z*0.5), Vector3(dimensions.x,dimensions.y,0.45))
	_add_building_collision(building, "LeftWall", Vector3(-dimensions.x*0.5,dimensions.y*0.5,0), Vector3(0.45,dimensions.y,dimensions.z))
	_add_building_collision(building, "RightWall", Vector3(dimensions.x*0.5,dimensions.y*0.5,0), Vector3(0.45,dimensions.y,dimensions.z))
	_add_building_collision(building, "FrontLeft", Vector3(-dimensions.x*0.34,dimensions.y*0.5,-dimensions.z*0.5), Vector3(dimensions.x*0.32,dimensions.y,0.45))
	_add_building_collision(building, "FrontRight", Vector3(dimensions.x*0.34,dimensions.y*0.5,-dimensions.z*0.5), Vector3(dimensions.x*0.32,dimensions.y,0.45))
	var door := Area3D.new()
	door.name = "Entrance"
	door.position = Vector3(0,1.2,-dimensions.z*0.5-0.38)
	var shape_node := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(2.2,2.4,1.0)
	shape_node.shape = shape
	door.add_child(shape_node)
	door.set_script(load("res://scripts/interactable_building.gd"))
	door.set("building_label", building.name)
	door.set("room_title", ["Suburban Family Home","Small Neighborhood Home","Abandoned House","Corner House"][int((x+z)%4)])
	building.add_child(door)
	return true

func _add_building_collision(parent: Node3D, label: String, position: Vector3, size: Vector3) -> void:
	var body := StaticBody3D.new()
	body.name = label
	body.position = position
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.add_child(collision)
	parent.add_child(body)

func _solid_box(label: String, position: Vector3, size: Vector3, color: Color) -> void:
	var body := StaticBody3D.new()
	body.name = label
	body.position = position
	var mesh_node := _mesh_box(label+"Visual",size,color)
	body.add_child(mesh_node)
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.add_child(collision)
	add_child(body)

func _collision_box_child(parent: Node3D, label: String, position: Vector3, size: Vector3) -> void:
	var body := StaticBody3D.new()
	body.name = label + "Collision"
	body.position = position
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.add_child(collision)
	parent.add_child(body)

func _add_home_entrance(home: Node3D, label: String, room_title: String) -> void:
	var door := Area3D.new()
	door.name = "Entrance"
	door.position = Vector3(0,1.2,-6.95)
	var shape_node := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(2.2,2.4,1.0)
	shape_node.shape = shape
	door.add_child(shape_node)
	door.set_script(load("res://scripts/interactable_building.gd"))
	door.set("building_label", label)
	door.set("room_title", room_title)
	home.add_child(door)

func _solid_box_child(parent: Node3D, label: String, position: Vector3, size: Vector3, color: Color) -> void:
	var body := StaticBody3D.new()
	body.name = label
	body.position = position
	body.add_child(_mesh_box(label+"Visual",size,color))
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.add_child(collision)
	parent.add_child(body)

func _solid_visual(_label: String, position: Vector3, size: Vector3, color: Color) -> void:
	_queue_box_visual(Transform3D(Basis.IDENTITY, position), size, color)

func _solid_visual_child(parent: Node3D, _label: String, position: Vector3, size: Vector3, color: Color) -> void:
	# Bake the building's local transform into the instance so all static
	# decoration can be rendered from one city-level MultiMeshInstance3D.
	var instance_transform := parent.transform * Transform3D(Basis.IDENTITY, position)
	_queue_box_visual(instance_transform, size, color)

func _solid_visual_child_rotated(parent: Node3D, _label: String, position: Vector3, size: Vector3, color: Color, angle: float) -> void:
	var instance_transform := parent.transform * Transform3D(Basis(Vector3(0,0,1), angle), position)
	_queue_box_visual(instance_transform, size, color)

func _queue_box_visual(instance_transform: Transform3D, size: Vector3, color: Color) -> void:
	var key := "%s|%s" % [str(size), str(color)]
	if not _visual_batches.has(key):
		var mesh := BoxMesh.new()
		mesh.size = size
		_visual_batches[key] = {
			"mesh": mesh,
			"color": color,
			"transforms": [],
		}
	var batch: Dictionary = _visual_batches[key]
	batch["transforms"].append(instance_transform)

func _flush_visual_batches() -> void:
	for key in _visual_batches:
		var batch: Dictionary = _visual_batches[key]
		var transforms: Array = batch["transforms"]
		if transforms.is_empty():
			continue
		var multimesh := MultiMesh.new()
		multimesh.transform_format = MultiMesh.TRANSFORM_3D
		multimesh.mesh = batch["mesh"]
		multimesh.instance_count = transforms.size()
		for index in range(transforms.size()):
			multimesh.set_instance_transform(index, transforms[index])
		var instance := MultiMeshInstance3D.new()
		instance.name = "BatchedStaticVisual_%d" % transforms.size()
		instance.multimesh = multimesh
		instance.material_override = _material("color_"+str(batch["color"]), batch["color"])
		add_child(instance)
	_visual_batches.clear()

func _mesh_box(label: String, size: Vector3, color: Color) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.name = label
	var mesh := BoxMesh.new()
	mesh.size = size
	node.mesh = mesh
	node.material_override = _material("color_"+str(color),color)
	return node

func _material(key: String, color: Color, roughness: float = 0.82) -> Material:
	if not _materials.has(key):
		var material := ShaderMaterial.new()
		material.shader = _weathered_surface_shader()
		material.set_shader_parameter("base_color", color)
		material.set_shader_parameter("base_roughness", roughness)
		_materials[key] = material
	return _materials[key]

func _weathered_surface_shader() -> Shader:
	if _materials.has("__weathered_shader"):
		return _materials["__weathered_shader"]
	var shader := Shader.new()
	shader.code = """
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec4 base_color : source_color = vec4(0.45, 0.45, 0.45, 1.0);
uniform float base_roughness : hint_range(0.0, 1.0) = 0.82;
varying vec3 world_position;

float hash_noise(vec3 p) {
	p = fract(p * 0.3183099 + vec3(0.1, 0.2, 0.3));
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float value_noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash_noise(i);
	float b = hash_noise(i + vec3(1.0, 0.0, 0.0));
	float c = hash_noise(i + vec3(0.0, 1.0, 0.0));
	float d = hash_noise(i + vec3(1.0, 1.0, 0.0));
	float e = hash_noise(i + vec3(0.0, 0.0, 1.0));
	float f1 = hash_noise(i + vec3(1.0, 0.0, 1.0));
	float g = hash_noise(i + vec3(0.0, 1.0, 1.0));
	float h = hash_noise(i + vec3(1.0, 1.0, 1.0));
	return mix(mix(mix(a,b,f.x),mix(c,d,f.x),f.y),
		mix(mix(e,f1,f.x),mix(g,h,f.x),f.y),f.z);
}

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float broad_grime = value_noise(world_position * 0.24);
	float fine_wear = value_noise(world_position * 2.8);
	float mottling = mix(0.88, 1.08, broad_grime) * mix(0.96, 1.035, fine_wear);
	float lower_wall_dirt = 1.0 - smoothstep(0.0, 2.8, world_position.y);
	float grime = mix(1.0, 0.72 + broad_grime * 0.12, lower_wall_dirt * 0.32);
	ALBEDO = base_color.rgb * mottling * grime;
	ROUGHNESS = clamp(base_roughness + (1.0 - fine_wear) * 0.12, 0.58, 1.0);
}
"""
	_materials["__weathered_shader"] = shader
	return shader

func _spawn_traffic(count: int, half: float) -> void:
	var extent := half + 0.5
	var route := PackedVector3Array([
		Vector3(-extent,0,-extent),Vector3(extent,0,-extent),
		Vector3(extent,0,extent),Vector3(-extent,0,extent)
	])
	for i in range(count):
		var car := Node3D.new()
		car.set_script(load("res://scripts/traffic_car.gd"))
		car.set("route", route)
		car.set("target_index", (i+1)%route.size())
		car.position = route[i]
		add_child(car)

func _spawn_pedestrians(count: int) -> void:
	var route := PackedVector3Array([
		Vector3(-12,0,-12),Vector3(12,0,-12),Vector3(12,0,12),Vector3(-12,0,12)
	])
	for i in range(count):
		var pedestrian := CharacterBody3D.new()
		pedestrian.set_script(load("res://scripts/pedestrian.gd"))
		pedestrian.set("waypoints", route)
		pedestrian.set("target_index", (i+1)%route.size())
		pedestrian.position = route[i%route.size()] + Vector3(float(i%3)*0.6,0,float(i/3)*0.8)
		add_child(pedestrian)

func _spawn_player_car() -> void:
	var car := CharacterBody3D.new()
	car.name = "PlayerCar"
	car.set_script(load("res://scripts/driveable_car.gd"))
	car.position = Vector3(22.5,0,4.4)
	car.rotation.y = PI
	car.add_to_group("game_vehicles")
	add_child(car)

func _spawn_street_furniture(half: float) -> void:
	for road_index in range(blocks_per_side):
		var road_offset := float(road_index)*block_spacing-half
		for block_index in range(blocks_per_side-1):
			var along := float(block_index)*block_spacing-half+block_spacing*0.5
			for side in [-1.0,1.0]:
				_make_tree(Vector3(road_offset+side*(road_width*0.5+1.3),0,along))
				_make_tree(Vector3(along,0,road_offset+side*(road_width*0.5+1.3)))
	for sx in [-1.0,1.0]:
		for sz in [-1.0,1.0]:
			_make_street_lamp(Vector3(sx*7.8,0,sz*7.8))

func _make_tree(position: Vector3) -> void:
	if not _static_meshes.has("tree_trunk"):
		var new_trunk_mesh := CylinderMesh.new()
		new_trunk_mesh.top_radius = 0.16
		new_trunk_mesh.bottom_radius = 0.24
		new_trunk_mesh.height = 1.8
		_static_meshes["tree_trunk"] = new_trunk_mesh
	if not _static_meshes.has("tree_crown"):
		var new_crown_mesh := SphereMesh.new()
		new_crown_mesh.radius = 1.15
		new_crown_mesh.height = 2.25
		_static_meshes["tree_crown"] = new_crown_mesh
	_queue_mesh_visual("tree_trunks", _static_meshes["tree_trunk"], position+Vector3(0,0.9,0), _material("tree_bark",Color("#594334")))
	_queue_mesh_visual("tree_crowns", _static_meshes["tree_crown"], position+Vector3(0,2.55,0), _material("tree_leaves",Color("#526e55")))

func _make_street_lamp(position: Vector3) -> void:
	if not _static_meshes.has("lamp_post"):
		var new_post_mesh := CylinderMesh.new()
		new_post_mesh.top_radius = 0.07
		new_post_mesh.bottom_radius = 0.1
		new_post_mesh.height = 4.8
		_static_meshes["lamp_post"] = new_post_mesh
	if not _static_meshes.has("lamp_head"):
		var new_head_mesh := BoxMesh.new()
		new_head_mesh.size = Vector3(0.75,0.18,0.32)
		_static_meshes["lamp_head"] = new_head_mesh
		var lamp_material := StandardMaterial3D.new()
		lamp_material.albedo_color = Color("#f2d9a2")
		lamp_material.emission_enabled = true
		lamp_material.emission = Color("#e9c47d")
		lamp_material.emission_energy_multiplier = 0.8
		_materials["lamp_head"] = lamp_material
	_queue_mesh_visual("lamp_posts", _static_meshes["lamp_post"], position+Vector3(0,2.4,0), _material("lamp_post",Color("#303941")))
	_queue_mesh_visual("lamp_heads", _static_meshes["lamp_head"], position+Vector3(0.25,4.75,0), _materials["lamp_head"])

func _queue_mesh_visual(batch_key: String, mesh: Mesh, position: Vector3, material: Material) -> void:
	if not _mesh_visual_batches.has(batch_key):
		_mesh_visual_batches[batch_key] = {
			"mesh": mesh,
			"material": material,
			"transforms": [],
		}
	var batch: Dictionary = _mesh_visual_batches[batch_key]
	batch["transforms"].append(Transform3D(Basis.IDENTITY, position))

func _flush_mesh_visual_batches() -> void:
	for key in _mesh_visual_batches:
		var batch: Dictionary = _mesh_visual_batches[key]
		var transforms: Array = batch["transforms"]
		if transforms.is_empty():
			continue
		var multimesh := MultiMesh.new()
		multimesh.transform_format = MultiMesh.TRANSFORM_3D
		multimesh.mesh = batch["mesh"]
		multimesh.instance_count = transforms.size()
		for index in range(transforms.size()):
			multimesh.set_instance_transform(index, transforms[index])
		var instance := MultiMeshInstance3D.new()
		instance.name = "BatchedStreetFurniture_%s" % key
		instance.multimesh = multimesh
		instance.material_override = batch["material"]
		add_child(instance)
	_mesh_visual_batches.clear()


func _spawn_zombies(count: int, half: float) -> void:
	for index in range(count):
		var zombie := CharacterBody3D.new()
		zombie.name = "WanderingZombie_%02d" % index
		zombie.set_script(load("res://scripts/zombie.gd"))
		var side := -1.0 if index % 2 == 0 else 1.0
		var along := _rng.randf_range(-half, half)
		if index % 4 < 2:
			zombie.position = Vector3(side * (half + 8.0), 0.0, along)
		else:
			zombie.position = Vector3(along, 0.0, side * (half + 8.0))
		add_child(zombie)
