import unittest
import unicodedata

from legacy_spans import locate


class LegacySpanTest(unittest.TestCase):
    def test_offsets_address_original_code_points(self):
        prefix = ' 📜 α\u0313 '
        name = 'Ι\u0313ωα\u0301ννης Καποδι\u0301στριας'
        raw = prefix + name + ' · '
        excerpt = unicodedata.normalize('NFC', raw.strip())
        self.assertEqual(locate(raw, excerpt, 'ιωαννησ καποδιστριασ'),
                         ('exact', (len(prefix), len(prefix + name))))

    def test_two_matching_names_in_same_window_stay_unresolved(self):
        raw = 'Ιωάννης Καποδίστριας, Ιωάννης Καποδίστριας'
        self.assertIsNone(locate(raw, raw, 'ιωαννησ καποδιστριασ')[1])
