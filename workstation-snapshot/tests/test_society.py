import unittest
from atlas_period import number
from atlas_society import display,EVENTS


class SocietyTest(unittest.TestCase):
    def test_population(self):
        self.assertEqual(display(0.1103153745,'share of population (0–1)',number),'11,03%')
        with self.assertRaises(ValueError):
            display(1.2,'share of population (0–1)',number)

    def test_index(self):
        self.assertEqual(display(-5,'Polity IV index (-10 to +10)',number),'-5')

    def test_sources(self):
        self.assertEqual([scan for _,_,_,scan in EVENTS if scan],[6,7,9,12,13,14,15,16])
