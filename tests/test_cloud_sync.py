import tempfile
import unittest
from pathlib import Path
from copy import deepcopy
from omni.core import Store
from omni import cloud_state
from omni.cloud_sync import Sync,CloudConflict

class Server:
    def __init__(self):self.revision=0;self.snapshot=None;self.writer=None;self.generator=None
class Client:
    def __init__(self,server,writer):self.s=server;self.writer=writer
    def acquire(self):
        ok=self.s.writer in (None,self.writer) and self.s.generator in (None,self.writer)
        if ok:self.s.writer=self.writer
        return {"ok":ok,"revision":self.s.revision,"snapshot":deepcopy(self.s.snapshot)}
    def heartbeat(self,rev):return self.s.writer==self.writer and rev==self.s.revision
    def save(self,rev,data,finish=False):
        ok=rev==self.s.revision and self.s.writer==self.writer
        if ok:
            self.s.snapshot=deepcopy(data);self.s.revision+=1
            if finish:self.s.generator=None
        return {"ok":ok,"revision":self.s.revision}
    def begin_generation(self,rev):
        if self.s.generator or self.s.writer!=self.writer or rev!=self.s.revision:return False
        self.s.generator=self.writer;return True
    def end_generation(self):self.s.generator=None
    def release(self):
        if self.s.writer==self.writer and not self.s.generator:self.s.writer=None

class SyncTests(unittest.TestCase):
    def test_two_devices_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Store(Path(tmp)/"a.db");b=Store(Path(tmp)/"b.db");server=Server()
            try:
                a.note("최초 기록");a.set("nickname","탐구자");a.set("chatgpt_host_id","A")
                b.set("chatgpt_host_id","B")
                x=Sync(Client(server,"a"),a);y=Sync(Client(server,"b"),b)
                x.attach();self.assertTrue(x.begin());self.assertFalse(x.begin())
                with self.assertRaises(CloudConflict):y.attach()
                a.note("새 기록");x.finish(True);x.close()
                y.attach();self.assertEqual(b.stats(),a.stats());self.assertEqual(b.get("nickname"),"탐구자")
                self.assertEqual(b.get("chatgpt_host_id"),"B")
                b.note("B 변경");y.close();a.note("저장 못 한 A 변경")
                with self.assertRaises(CloudConflict):x.attach()
                self.assertEqual(a.rows("SELECT body FROM notes ORDER BY id DESC")[0][0],"저장 못 한 A 변경")
                self.assertEqual(server.snapshot["tables"]["notes"][-1]["body"],"B 변경")
            finally:a.close();b.close()
    def test_initial_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            old=Store(Path(tmp)/"old.db");new=Store(Path(tmp)/"account.db")
            try:
                old.note("이전할 기록");old.set("plan_enabled","1")
                sync=Sync(Client(Server(),"device"),new);sync.attach(initial=cloud_state.snapshot(old))
                self.assertEqual(old.stats(),new.stats())
                self.assertFalse(new.get("plan_enabled"))
                self.assertEqual(old.rows("SELECT body FROM notes")[0][0],"이전할 기록")
            finally:old.close();new.close()
