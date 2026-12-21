import unittest

from scripts.validate_jarvis import validate


class JarvisCoreValidationTests(unittest.TestCase):
    def test_current_core_configuration_is_valid(self):
        self.assertEqual(validate(), [])


if __name__ == "__main__":
    unittest.main()
