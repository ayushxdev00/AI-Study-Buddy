"""AI Study Buddy: a dependency-free study planner, notes, flashcards and AI tutor."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import json, os, sqlite3, urllib.request, urllib.error

ROOT = Path(__file__).parent
DB = Path(os.getenv("STUDY_BUDDY_DB", ROOT / "study_buddy.db"))

def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, title TEXT NOT NULL, due_date TEXT, done INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS cards(id INTEGER PRIMARY KEY, question TEXT NOT NULL, answer TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS quiz_scores(id INTEGER PRIMARY KEY, topic TEXT NOT NULL, score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 100), created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    return db

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "static"), **kwargs)

    def send_json(self, payload, status=200):
        data = json.dumps(payload).encode()
        self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length > 100_000: raise ValueError("Request too large")
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health": return self.send_json({"status":"ok","app":"AI Study Buddy"})
        tables = {"/api/notes":"notes", "/api/tasks":"tasks", "/api/cards":"cards", "/api/scores":"quiz_scores"}
        if path in tables:
            with connect() as db:
                rows = [dict(r) for r in db.execute(f"SELECT * FROM {tables[path]} ORDER BY id DESC")]
            return self.send_json(rows)
        if path == "/api/stats":
            with connect() as db:
                stats = {
                    "notes": db.execute("SELECT COUNT(*) FROM notes").fetchone()[0],
                    "tasks": db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0],
                    "completed": db.execute("SELECT COUNT(*) FROM tasks WHERE done=1").fetchone()[0],
                    "cards": db.execute("SELECT COUNT(*) FROM cards").fetchone()[0],
                    "average_score": round((db.execute("SELECT AVG(score) FROM quiz_scores").fetchone()[0] or 0), 1)
                }
            return self.send_json(stats)
        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        try: data = self.body()
        except (ValueError, json.JSONDecodeError) as e: return self.send_json({"error":str(e)}, 400)
        try:
            if path == "/api/tutor":
                question = str(data.get("question","")).strip()
                if not question: return self.send_json({"error":"Enter a question."},400)
                key = os.getenv("OPENAI_API_KEY")
                if not key:
                    return self.send_json({"answer":"AI mode is not configured yet. Add OPENAI_API_KEY to your environment to enable live AI answers. Meanwhile, try asking a focused question and use the Notes and Flashcards sections to revise."})
                payload = json.dumps({"model":os.getenv("OPENAI_MODEL","gpt-4o-mini"),"messages":[{"role":"system","content":"You are a patient study tutor. Explain concepts clearly, step by step, with a short example."},{"role":"user","content":question}]}).encode()
                req = urllib.request.Request(os.getenv("OPENAI_BASE_URL","https://api.openai.com/v1")+"/chat/completions", data=payload, headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
                with urllib.request.urlopen(req, timeout=45) as response: result=json.loads(response.read())
                return self.send_json({"answer":result["choices"][0]["message"]["content"]})
            table_fields = {
                "/api/notes":("notes",("title","body")),
                "/api/tasks":("tasks",("title","due_date")),
                "/api/cards":("cards",("question","answer")),
                "/api/scores":("quiz_scores",("topic","score"))
            }
            if path not in table_fields: return self.send_json({"error":"Not found"},404)
            table, fields = table_fields[path]
            values = [data.get(f) for f in fields]
            if any(v is None or (str(v).strip()=="" and not (table=="tasks" and fields.index(f)==1)) for f,v in zip(fields,values)): return self.send_json({"error":"All required fields must be filled in."},400)
            if table == "tasks" and not str(values[1]).strip(): values[1] = None
            if table == "quiz_scores":
                values[1]=int(values[1])
                if not 0 <= values[1] <= 100: return self.send_json({"error":"Score must be 0–100."},400)
            with connect() as db:
                cur = db.execute(f"INSERT INTO {table} ({','.join(fields)}) VALUES ({','.join('?' for _ in fields)})", values)
                item = dict(db.execute(f"SELECT * FROM {table} WHERE id=?", (cur.lastrowid,)).fetchone())
            return self.send_json(item,201)
        except (ValueError, TypeError): return self.send_json({"error":"Invalid input."},400)
        except urllib.error.HTTPError as e: return self.send_json({"error":f"AI provider returned HTTP {e.code}."},502)
        except Exception as e: return self.send_json({"error":str(e)},500)

    def do_PATCH(self):
        path = urlparse(self.path)
        if not path.path.startswith("/api/tasks/"): return self.send_json({"error":"Not found"},404)
        try: task_id=int(path.path.rsplit("/",1)[1]); data=self.body()
        except Exception: return self.send_json({"error":"Invalid request"},400)
        with connect() as db:
            cur=db.execute("UPDATE tasks SET done=? WHERE id=?", (1 if data.get("done") else 0,task_id))
            if not cur.rowcount: return self.send_json({"error":"Task not found"},404)
        return self.send_json({"ok":True})

    def do_DELETE(self):
        path=urlparse(self.path).path
        parts=path.strip("/").split("/")
        tables={"notes":"notes","tasks":"tasks","cards":"cards","scores":"quiz_scores"}
        if len(parts)!=3 or parts[0]!="api" or parts[1] not in tables: return self.send_json({"error":"Not found"},404)
        try: item_id=int(parts[2])
        except ValueError: return self.send_json({"error":"Invalid ID"},400)
        with connect() as db: cur=db.execute(f"DELETE FROM {tables[parts[1]]} WHERE id=?",(item_id,))
        if not cur.rowcount: return self.send_json({"error":"Not found"},404)
        return self.send_json({"ok":True})

if __name__ == "__main__":
    connect().close()
    port=int(os.getenv("PORT","8000"))
    print(f"AI Study Buddy running at http://localhost:{port}")
    ThreadingHTTPServer(("0.0.0.0",port),Handler).serve_forever()
