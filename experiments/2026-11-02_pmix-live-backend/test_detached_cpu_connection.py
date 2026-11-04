"""旧CPU監視が一時502で終了した実不具合の軽量回帰。通信・native実行なし。"""
import unittest
from unittest.mock import MagicMock,patch
from urllib.error import HTTPError
import watch_detached_cpu as watch


class ConnectionRegression(unittest.TestCase):
 def run_watch(self,events):
  backend=MagicMock();saved=[]
  with patch.object(watch,'policy'),patch.object(watch,'Detached',return_value=backend),patch.object(watch,'cycle',side_effect=events),patch.object(watch.time,'sleep') as sleep,patch.object(watch,'save',side_effect=lambda path,state:saved.append(dict(state))):
   watch.main()
  return backend,saved,sleep.call_count
 def test_502_reconnects_and_then_recovers(self):
  backend,states,sleeps=self.run_watch([HTTPError('https://invalid.test',502,'Bad Gateway',{},None),{'status':'all_terminal_and_recovered','notify':False}])
  self.assertEqual(sleeps,1);self.assertEqual(states[-1]['status'],'all_terminal_and_recovered');self.assertEqual(states[1]['last_connection_error_code'],502);backend.close.assert_called_once()
 def test_auth_error_requires_attention(self):
  saved=[];backend=MagicMock()
  with patch.object(watch,'policy'),patch.object(watch,'Detached',return_value=backend),patch.object(watch,'cycle',side_effect=HTTPError('https://invalid.test',401,'Unauthorized',{},None)),patch.object(watch,'save',side_effect=lambda path,state:saved.append(dict(state))):
   with self.assertRaises(HTTPError):watch.main()
  self.assertEqual(saved[-1]['status'],'attention_required');backend.close.assert_called_once()


if __name__=='__main__':unittest.main()
