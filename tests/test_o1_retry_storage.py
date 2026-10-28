import hashlib,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.o1_retry_storage import retry_reservation,CAPS,INVENTORY_RESERVE
from kaggle_nb.gpu_reservation import key

class Storage(unittest.TestCase):
 def setUp(self):self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
 def attempt(self,n,kind='smoke',closed=False):
  p=self.root/str(n)/'job01/execution.json';p.parent.mkdir(parents=True)
  p.write_text(json.dumps(dict(kind=kind,slug='fixture'+str(n),version=1)))
  row=dict(key=key('masahirotatsuta/fixture'+str(n),1),state='settled' if closed else 'prepared')
  if closed:
   a=p.parent/'recovered';a.mkdir();(a/'status.json').write_text('{"status":"error"}')
   data=(a/'status.json').read_bytes();(a/'inventory.json').write_text(json.dumps({'status.json':dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())}))
  return p,row
 def test_closed_uses_actual_without_deletion(self):
  a,x=self.attempt(1);b,y=self.attempt(2,closed=True)
  r=retry_reservation([a,b],dict(bookings=[x,y]),'smoke')
  self.assertEqual(r['items'][0]['basis'],'settled_all_raw_plus_inventory')
  self.assertLess(r['existing_retry_bytes'],1000);self.assertTrue((b.parent/'recovered/status.json').exists())
  self.assertEqual(r['next_retry_reserved_bytes'],CAPS['smoke']+INVENTORY_RESERVE)
 def test_unsettled_keeps_full_cap(self):
  a,x=self.attempt(1);b,y=self.attempt(2)
  r=retry_reservation([a,b],dict(bookings=[x,y]),'smoke')
  self.assertEqual(r['existing_retry_bytes'],CAPS['smoke']+INVENTORY_RESERVE)
 def test_terminal_without_settlement_not_released(self):
  a,x=self.attempt(1);b,y=self.attempt(2,closed=True);y['state']='terminal_unsettled'
  r=retry_reservation([a,b],dict(bookings=[x,y]),'smoke')
  self.assertEqual(r['items'][0]['basis'],'unsettled_full_cap')
 def test_original_change_rejected(self):
  a,x=self.attempt(1);b,y=self.attempt(2,closed=True);(b.parent/'recovered/status.json').write_text('broken')
  with self.assertRaises(ValueError):retry_reservation([a,b],dict(bookings=[x,y]),'smoke')
 def test_missing_inventory_refused(self):
  a,x=self.attempt(1);b,y=self.attempt(2,closed=True);(b.parent/'recovered/inventory.json').unlink()
  with self.assertRaises(FileNotFoundError):retry_reservation([a,b],dict(bookings=[x,y]),'smoke')
 def test_first_kind_reserved_in_primary(self):
  a,x=self.attempt(1);b,y=self.attempt(2,'sources')
  r=retry_reservation([a,b],dict(bookings=[x,y]),'main');self.assertEqual(r['total_reserved_bytes'],0)
 def test_over_cap_rejected(self):
  pairs=[self.attempt(i) for i in range(6)]
  r=retry_reservation([p for p,_ in pairs],dict(bookings=[r for _,r in pairs]),'smoke')
  self.assertFalse(r['fits'])

if __name__=='__main__':unittest.main()
