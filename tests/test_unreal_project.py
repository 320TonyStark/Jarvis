import unittest

from scripts.validate_unreal_project import validate


class UnrealProjectStructureTests(unittest.TestCase):
    def test_unreal_project_scaffold_is_complete(self):
        self.assertTrue(validate())


if __name__ == "__main__":
    unittest.main()
