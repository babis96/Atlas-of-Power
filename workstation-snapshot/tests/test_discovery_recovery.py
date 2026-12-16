import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import atlas_worker_discovery as discovery


class TestDiscoveryRecovery(unittest.TestCase):
    def test_failed_series_retried_without_blocking_next(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder/'catalogue-1.json').write_text(json.dumps([{'pages':1},[{'id':'one'},{'id':'two'}]]))
            path = folder/'cursor.json'
            with patch.object(discovery,'fetch_series',side_effect=TimeoutError('read timed out')):
                with self.assertRaises(TimeoutError):
                    discovery.advance(folder)
            state = json.loads(path.read_bytes())
            self.assertEqual(state['index'],1)
            self.assertIn('one',state['retries'])
            state['due'] = 0
            path.write_text(json.dumps(state))
            with patch.object(discovery,'fetch_series') as fetch:
                discovery.advance(folder)
                fetch.assert_called_once_with(folder,'two')
            state = json.loads(path.read_bytes())
            state.update(turn=3,due=0)
            state['retries']['one']['due']=0
            path.write_text(json.dumps(state))
            with patch.object(discovery,'fetch_series') as fetch:
                discovery.advance(folder)
                fetch.assert_called_once_with(folder,'one')
            after = json.loads(path.read_bytes())
            self.assertEqual(after['index'],state['index'])
            self.assertFalse(after['retries'])
