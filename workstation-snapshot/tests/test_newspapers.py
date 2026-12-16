import hashlib
import unittest
from atlas_newspapers import verified


class OCRTests(unittest.TestCase):
    def test_exact_hash(self):
        text='ΕΛΛΗΝΙΚΟΣ ΤΗΛΕΓΡΑΦΟΣ'
        meta=dict(ocr_sha256=hashlib.sha256(text.encode()).hexdigest(),ocr_characters=len(text))
        self.assertTrue(verified(text,meta))
        self.assertFalse(verified(text.lower(),meta))
        self.assertFalse(verified('',meta))
        self.assertFalse(verified(None,meta))
