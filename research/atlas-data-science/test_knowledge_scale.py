import unittest
from unittest.mock import patch
from knowledge import hypotheses
class ScaleTests(unittest.TestCase):
    def test_common_token_bounded(self):
        groups=[dict(kind='person',name_key='common name'+str(i),observed_years=[],evidence=[]) for i in range(1000)]
        metrics={}
        with patch('knowledge.candidates',return_value=iter(groups)):
            self.assertEqual(list(hypotheses(None,max_bucket=32,metrics=metrics)),[])
        self.assertEqual(metrics['skipped_buckets'],1)
        self.assertEqual(metrics['compared_pairs'],0)
