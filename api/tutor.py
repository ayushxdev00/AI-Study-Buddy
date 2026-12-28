"""Vercel serverless AI tutor endpoint."""
from http.server import BaseHTTPRequestHandler
import json, os, urllib.request, urllib.error

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length=int(self.headers.get("content-length","0"))
            if length>20000: return self.reply(413,{"error":"Request too large"})
            data=json.loads(self.rfile.read(length) or b"{}")
            question=str(data.get("question","")).strip()
            if not question: return self.reply(400,{"error":"Enter a question."})
            key=os.getenv("OPENAI_API_KEY")
            if not key:
                return self.reply(200,{"answer":"The AI tutor is ready to connect. Add OPENAI_API_KEY in your Vercel project environment variables to enable live AI answers. Your notes, planner, flashcards and quiz tracker work locally in this browser."})
            payload=json.dumps({"model":os.getenv("OPENAI_MODEL","gpt-4o-mini"),"messages":[{"role":"system","content":"You are a patient study tutor. Explain concepts clearly, step by step, with a short example."},{"role":"user","content":question}]}).encode()
            req=urllib.request.Request(os.getenv("OPENAI_BASE_URL","https://api.openai.com/v1")+"/chat/completions",data=payload,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
            with urllib.request.urlopen(req,timeout=40) as res: result=json.loads(res.read())
            return self.reply(200,{"answer":result["choices"][0]["message"]["content"]})
        except urllib.error.HTTPError as e: return self.reply(502,{"error":"AI provider request failed with HTTP "+str(e.code)})
        except Exception: return self.reply(500,{"error":"Unable to process the tutor request."})
    def do_GET(self): return self.reply(405,{"error":"Use POST"})
    def reply(self,status,data):
        body=json.dumps(data).encode()
        self.send_response(status);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(body)
