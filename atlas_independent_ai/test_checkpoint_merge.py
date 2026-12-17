import unittest
from checkpoint_merge import merge
class MergeTests(unittest.TestCase):
    def test_union(self):
        a={"events":[{"id":1}],"calls":{"local":[1,2]},"accepted":{"A":{"sha":"a"}}}
        b={"events":[{"id":1},{"id":2}],"calls":{"local":[2,3]},"accepted":{"B":{"sha":"b"}}}
        c=merge(a,b)
        self.assertEqual(c["calls"]["local"],[1,2,3])
        self.assertEqual(len(c["events"]),2)
        self.assertEqual(set(c["accepted"]),{"A","B"})
        self.assertEqual(merge(c,c),c)
    def test_conflict(self):
        with self.assertRaises(ValueError):
            merge({"accepted":{"A":1}},{"accepted":{"A":2}})
