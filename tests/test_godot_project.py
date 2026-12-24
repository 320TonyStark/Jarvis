import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class GodotProjectStructureTests(unittest.TestCase):
    def test_godot_project_scaffold_is_complete(self):
        required=[
            "game/Godot/project.godot",
            "game/Godot/scenes/main.tscn",
            "game/Godot/scenes/interior_room.tscn",
            "game/Godot/scenes/city_hud.tscn",
            "game/Godot/scripts/player_controller.gd",
            "game/Godot/scripts/city_world.gd",
            "game/Godot/scripts/interactable_building.gd",
            "game/Godot/scripts/interior_room.gd",
            "game/Godot/scripts/game_state.gd",
            "game/Godot/scripts/container_interactable.gd",
            "game/Godot/scripts/zombie.gd",
            "game/Godot/scripts/pedestrian.gd",
            "game/Godot/scripts/traffic_car.gd",
            "game/Godot/scripts/driveable_car.gd",
            "scripts/game_pipeline.py",
            "scripts/blender/generate_godot_assets.py",
        ]
        for relative in required:
            with self.subTest(path=relative):
                self.assertTrue((ROOT/relative).is_file())

    def test_godot_is_the_only_production_engine(self):
        config=(ROOT/"game/Godot/project.godot").read_text(encoding="utf-8")
        pipeline=(ROOT/"scripts/game_pipeline.py").read_text(encoding="utf-8")
        self.assertIn('"gl_compatibility"',config)
        self.assertIn("Godot",pipeline)
        self.assertNotIn("UnrealEditor",pipeline)
        self.assertNotIn("UE_ROOT",pipeline)

    def test_player_has_first_person_controls_and_sprint(self):
        source=(ROOT/"game/Godot/scripts/player_controller.gd").read_text(encoding="utf-8")
        for token in ("InputEventMouseMotion","Input.MOUSE_MODE_CAPTURED","move_and_slide()","_interact()","sprint_speed"):
            self.assertIn(token,source)

    def test_city_has_buildings_traffic_and_pedestrians(self):
        source=(ROOT/"game/Godot/scripts/city_world.gd").read_text(encoding="utf-8")
        for token in ("generate_city()","_spawn_traffic","_spawn_pedestrians","_make_building","_make_sidewalks"):
            self.assertIn(token,source)

    def test_static_city_visuals_are_batched_with_multimesh(self):
        source=(ROOT/"game/Godot/scripts/city_world.gd").read_text(encoding="utf-8")
        self.assertIn("_queue_box_visual",source)
        self.assertIn("_flush_visual_batches()",source)
        self.assertIn("MultiMesh.new()",source)
        self.assertIn("set_instance_transform",source)
        self.assertIn("parent.transform * Transform3D",source)

    def test_static_street_furniture_is_batched_with_shared_meshes(self):
        source=(ROOT/"game/Godot/scripts/city_world.gd").read_text(encoding="utf-8")
        for token in (
            "_static_meshes",
            "_mesh_visual_batches",
            "_queue_mesh_visual",
            "_flush_mesh_visual_batches()",
            '"tree_trunks"',
            '"tree_crowns"',
            '"lamp_posts"',
            '"lamp_heads"',
            "MultiMesh.new()",
            "set_instance_transform",
        ):
            with self.subTest(token=token):
                self.assertIn(token,source)

    def test_drivable_car_has_enter_drive_and_exit(self):
        source=(ROOT/"game/Godot/scripts/driveable_car.gd").read_text(encoding="utf-8")
        for token in ("func interact(","func _physics_process(","func _exit_vehicle(","move_and_slide()"):
            self.assertIn(token,source)

    def test_enterable_interiors_and_work_economy_are_wired(self):
        door=(ROOT/"game/Godot/scripts/interactable_building.gd").read_text(encoding="utf-8")
        interior=(ROOT/"game/Godot/scripts/interior_room.gd").read_text(encoding="utf-8")
        job=(ROOT/"game/Godot/scripts/work_station.gd").read_text(encoding="utf-8")
        state=(ROOT/"game/Godot/scripts/game_state.gd").read_text(encoding="utf-8")
        self.assertIn('res://scenes/interior_room.tscn',door)
        self.assertIn('func leave(',interior)
        self.assertIn('GameState.complete_job',job)
        self.assertIn('money_changed.emit',state)

    def test_hud_and_game_state_are_autoloaded(self):
        config=(ROOT/"game/Godot/project.godot").read_text(encoding="utf-8")
        hud=(ROOT/"game/Godot/scenes/city_hud.tscn").read_text(encoding="utf-8")
        self.assertIn('GameState="*res://scripts/game_state.gd"',config)
        self.assertIn('city_hud', (ROOT/"game/Godot/scripts/city_hud.gd").read_text(encoding="utf-8"))
        self.assertIn('CASH',hud)

    def test_blender_abandoned_neighborhood_kit_is_integrated(self):
        generator=(ROOT/"scripts/blender/generate_godot_assets.py").read_text(encoding="utf-8")
        world=(ROOT/"game/Godot/scripts/city_world.gd").read_text(encoding="utf-8")
        for token in ("jarvis_abandoned_neighborhood.blend","SM_Lowrise.glb",
                      "SM_Midrise.glb","SM_Corner.glb","M_Rusted_Metal",
                      "fire_escape_landing","damp_patch","SM_Rubble",
                      "JARVIS_GODOT_ASSET_EXPORT_OK"):
            with self.subTest(token=token):
                self.assertIn(token,generator)
        for token in ("_try_make_blender_building","res://assets/generated/",
                      "BlenderAuthoredArchitecture","_add_building_collision"):
            with self.subTest(token=token):
                self.assertIn(token,world)

    def test_survival_horror_visual_environment_and_weathered_materials(self):
        scene=(ROOT/"game/Godot/scenes/main.tscn").read_text(encoding="utf-8")
        world=(ROOT/"game/Godot/scripts/city_world.gd").read_text(encoding="utf-8")
        for token in ("fog_enabled = true","fog_density =","tonemap_mode = 2",
                      "adjustment_contrast =","adjustment_saturation ="):
            with self.subTest(token=token):
                self.assertIn(token,scene)
        for token in ("_weathered_surface_shader","broad_grime","fine_wear",
                      "ROUGHNESS =","lower_wall_dirt"):
            with self.subTest(token=token):
                self.assertIn(token,world)

    def test_blender_generator_exports_glb(self):
        source=(ROOT/"scripts/blender/generate_godot_assets.py").read_text(encoding="utf-8")
        self.assertIn('export_format="GLB"',source)
        self.assertNotIn("export_scene.fbx",source)

    def test_survival_needs_inventory_and_bite_only_infection(self):
        state=(ROOT/"game/Godot/scripts/game_state.gd").read_text(encoding="utf-8")
        for token in ("hunger: float","thirst: float","func add_item(","func open_canned_food(",
                      "func receive_zombie_bite()","Infection is transmitted only by a zombie bite",
                      '"Frying Pan"',"containers"):
            with self.subTest(token=token):
                self.assertIn(token,state)

    def test_loot_hud_and_residential_kitchen_containers(self):
        hud=(ROOT/"game/Godot/scripts/city_hud.gd").read_text(encoding="utf-8")
        interior=(ROOT/"game/Godot/scripts/interior_room.gd").read_text(encoding="utf-8")
        container=(ROOT/"game/Godot/scripts/container_interactable.gd").read_text(encoding="utf-8")
        for token in ("open_container(","_refresh_inventory","_refresh_container","TAKE","STORE"):
            with self.subTest(token=token):
                self.assertIn(token,hud)
        for token in ("KitchenCounter","UpperCabinet","Kitchen drawer","Pantry cupboard",
                      "Cardboard box","Can Opener","Frying Pan","Sealed Canned Beans"):
            with self.subTest(token=token):
                self.assertIn(token,interior)
        self.assertIn("GameState.ensure_container",container)

    def test_zombies_wander_groan_chase_and_bite(self):
        zombie=(ROOT/"game/Godot/scripts/zombie.gd").read_text(encoding="utf-8")
        world=(ROOT/"game/Godot/scripts/city_world.gd").read_text(encoding="utf-8")
        for token in ("wander_radius","detection_range","_play_groan()","receive_zombie_bite()","take_hit("):
            with self.subTest(token=token):
                self.assertIn(token,zombie)
        self.assertIn("_spawn_zombies(8, half)",world)

    def test_player_can_reach_zero_health_and_death_is_signaled(self):
        state=(ROOT/"game/Godot/scripts/game_state.gd").read_text(encoding="utf-8")
        player=(ROOT/"game/Godot/scripts/player_controller.gd").read_text(encoding="utf-8")
        hud=(ROOT/"game/Godot/scripts/city_hud.gd").read_text(encoding="utf-8")
        self.assertIn("health = maxf(0.0, health - 18.0)",state)
        self.assertIn("signal player_died()",state)
        self.assertIn("health = clampf(float(save.get_value(\"player\", \"health\", 100.0)), 0.0, 100.0)",state)
        self.assertIn("GameState.health <= 0.0",player)
        self.assertIn("_show_game_over",hud)
        self.assertIn("_restart_after_death",hud)

    def test_zombies_have_articulated_humanoid_parts_and_audio_listener(self):
        zombie=(ROOT/"game/Godot/scripts/zombie.gd").read_text(encoding="utf-8")
        scene=(ROOT/"game/Godot/scenes/main.tscn").read_text(encoding="utf-8")
        for token in ("_build_humanoid()","Head","Torso","LeftArm","RightArm","LeftLeg","RightLeg","_play_groan()"):
            with self.subTest(token=token):
                self.assertIn(token,zombie)
        self.assertIn("AudioListener3D",scene)

    def test_home_interior_is_furnished_and_has_residential_rooms(self):
        interior=(ROOT/"game/Godot/scripts/interior_room.gd").read_text(encoding="utf-8")
        for token in ("KitchenCountertop","SinkBasin","StoveTop","RefrigeratorBody",
                      "DiningTableTop","SofaBase","BedFrame","Mattress","Pillow",
                      "BedroomDivider","func _make_container"):
            with self.subTest(token=token):
                self.assertIn(token,interior)

if __name__=="__main__":
    unittest.main()
