import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class GodotProjectStructureTests(unittest.TestCase):
    def test_godot_project_scaffold_is_complete(self):
        required=[
            "game/Godot/project.godot",
            "game/Godot/scenes/main.tscn",
            "game/Godot/scripts/player_controller.gd",
            "game/Godot/scripts/city_world.gd",
            "game/Godot/scripts/interactable_building.gd",
            "scripts/game_pipeline.py",
            "scripts/blender/generate_godot_assets.py",
        ]
        for relative in required:
            with self.subTest(path=relative):
                self.assertTrue((ROOT/relative).is_file())

    def test_unreal_engine_is_not_the_production_target(self):
        config=(ROOT/"game/Godot/project.godot").read_text(encoding="utf-8")
        pipeline=(ROOT/"scripts/game_pipeline.py").read_text(encoding="utf-8")
        self.assertIn('"gl_compatibility"',config)
        self.assertIn("Godot",pipeline)
        self.assertNotIn("UnrealEditor",pipeline)
        self.assertNotIn("UE_ROOT",pipeline)

    def test_player_has_free_mouse_look_and_wasd_movement(self):
        source=(ROOT/"game/Godot/scripts/player_controller.gd").read_text(encoding="utf-8")
        for token in ("InputEventMouseMotion","Input.MOUSE_MODE_CAPTURED","move_and_slide()","_interact()"):
            self.assertIn(token,source)

    def test_city_generation_is_deterministic(self):
        source=(ROOT/"game/Godot/scripts/city_world.gd").read_text(encoding="utf-8")
        self.assertIn("rng.seed",source)
        self.assertIn("generate_city()",source)

if __name__=="__main__":
    unittest.main()
