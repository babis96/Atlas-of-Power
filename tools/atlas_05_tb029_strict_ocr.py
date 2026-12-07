#!/usr/bin/env python3
"""Strict NFC OCR scoring; keep case and Greek breathings/accents.
Whitespace is collapsed only, no accent removal, no case folding.
Report character and word micro-averages separately, never confidence as accuracy.
"""
import unicodedata, unittest
def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).split())
def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nextrow=[i]
        for j,y in enumerate(b,1):
            nextrow.append(min(nextrow[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=nextrow
    return row[-1]
def score(reference, actual):
    a,b=norm(reference),norm(actual)
    aw,bw=a.split(),b.split()
    if not a or not aw: raise ValueError("empty reference")
    c,w=distance(a,b),distance(aw,bw)
    return dict(reference_chars=len(a),reference_words=len(aw),edits=c,word_edits=w,cer=c/len(a),wer=w/len(aw))
def aggregate(rows):
    if not rows: raise ValueError("empty sample")
    totals={k:sum(r[k] for r in rows) for k in ("reference_chars","reference_words","edits","word_edits")}
    return dict(totals,cer=totals["edits"]/totals["reference_chars"],wer=totals["word_edits"]/totals["reference_words"])
class StrictTests(unittest.TestCase):
    def test_canonical_equivalence(self):
        self.assertEqual(score("ἄνθρωπος",unicodedata.normalize("NFD","ἄνθρωπος"))["edits"],0)
    def test_accents(self):
        self.assertEqual(score("ἄνθρωπος","άνθρωπος")["edits"],1)
        self.assertGreater(score("ἄνθρωπος","ανθρωπος")["wer"],0)
    def test_case(self):
        self.assertEqual(score("Ἐλλάς","ἐλλάς")["edits"],1)
    def test_whitespace(self):
        self.assertEqual(score("ἡ  γῆ","ἡ\nγῆ")["edits"],0)
    def test_insertion(self):
        self.assertEqual(score("α","αβγ")["cer"],2)
    def test_empty(self):
        with self.assertRaises(ValueError):score("","")
        with self.assertRaises(ValueError):aggregate([])
    def test_micro(self):
        self.assertEqual(aggregate([score("α","β"),score("αβγ","αβγ")])["cer"],.25)
if __name__=="__main__": unittest.main()
