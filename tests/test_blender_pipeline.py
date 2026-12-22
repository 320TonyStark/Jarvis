import unittest

from scripts.validate_blender_pipeline import validate


class BlenderPipelineStructureTests(unittest.TestCase):
    def test_blender_to_unreal_pipeline_is_present(self):
        self.assertTrue(validate())


if __name__ == "__main__":
    unittest.main()
