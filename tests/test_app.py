import json, os, tempfile, threading, unittest, urllib.request, urllib.error
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app

class StudyBuddyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        app.DB=Path(cls.tmp.name)/"test.db"
        app.connect().close()
        cls.server=app.ThreadingHTTPServer(("127.0.0.1",0),app.Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start()
        cls.base=f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.tmp.cleanup()
    def request(self,path,method="GET",payload=None):
        data=json.dumps(payload).encode() if payload is not None else None
        req=urllib.request.Request(self.base+path,data=data,method=method,headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req) as r: return r.status,json.loads(r.read())
    def test_health(self):
        status,data=self.request("/api/health"); self.assertEqual(status,200); self.assertEqual(data["status"],"ok")
    def test_note_persistence(self):
        self.request("/api/notes","POST",{"title":"Graphs","body":"Study BFS"})
        _,rows=self.request("/api/notes"); self.assertEqual(rows[0]["title"],"Graphs")
    def test_task_completion(self):
        _,task=self.request("/api/tasks","POST",{"title":"Revise SQL","due_date":""})
        self.request(f"/api/tasks/{task['id']}","PATCH",{"done":True})
        _,stats=self.request("/api/stats"); self.assertEqual(stats["completed"],1)
    def test_flashcard(self):
        self.request("/api/cards","POST",{"question":"What is a stack?","answer":"LIFO"})
        _,rows=self.request("/api/cards"); self.assertEqual(rows[0]["answer"],"LIFO")
    def test_score_validation(self):
        with self.assertRaises(urllib.error.HTTPError):
            self.request("/api/scores","POST",{"topic":"DSA","score":120})

if __name__=="__main__": unittest.main()
