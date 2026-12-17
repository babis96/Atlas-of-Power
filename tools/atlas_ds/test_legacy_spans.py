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
                         ('exact', [(len(prefix), len(prefix + name))]))

    def test_two_matching_names_in_same_window_stay_unresolved(self):
        raw = 'Ιωάννης Καποδίστριας, Ιωάννης Καποδίστριας'
        status, spans = locate(raw, raw, 'ιωαννησ καποδιστριασ')
        self.assertEqual(status, 'multiple_occurrences')
        self.assertEqual([raw[a:b] for a,b in spans], ['Ιωάννης Καποδίστριας'] * 2)
        self.assertLess(spans[0][1], spans[1][0])
