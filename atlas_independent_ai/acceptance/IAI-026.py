import unittest
from candidate import world_filter

class Tests(unittest.TestCase):
    def test_contract(self):
        a={"world":"historical"}; b={"world":"synthetic"}
        self.assertEqual(world_filter([a,b],"historical"),[a])
        with self.assertRaises(ValueError): world_filter([],"mixed")

if __name__ == "__main__":
    unittest.main()
