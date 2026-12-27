"""Local web page for the demo:  python app.py   then open http://127.0.0.1:8000"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from campusmind.assistant import DEFAULT_MODEL, PDF, Assistant

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>CampusMind</title><style>
body{font:17px/1.55 Georgia,serif;background:#f6f3ea;color:#1d2b27;margin:0}
main{max-width:760px;margin:auto;padding:48px 20px}
h1{font-size:34px;margin:0}p.sub{color:#5a6a64;margin:4px 0 28px}
form{display:flex;gap:8px}input{flex:1;min-width:0;font:inherit;padding:12px;border:1px solid #1d2b27;background:#fff}
button{font:inherit;padding:12px 22px;border:0;background:#0f5b4a;color:#fff;cursor:pointer}
#a{font-size:22px;margin:32px 0 8px;white-space:pre-wrap}#t{color:#5a6a64;font-size:14px}
details{border-top:1px solid #cfc9b8;padding:12px 0}summary{cursor:pointer}
summary b{color:#0f5b4a}a{color:#0f5b4a}details p{font-size:15px;color:#3b4a45}</style>
<main><h1>CampusMind</h1><p class=sub>Answers from the syllabus, on this laptop. Try it with Wi-Fi off.</p>
<form id=f><input id=q placeholder="Which page replacement algorithms must students implement?" autofocus><button>Ask</button></form>
<div id=a></div><div id=t></div><div id=s></div></main><script>
const $=i=>document.getElementById(i);
$('f').onsubmit=async e=>{e.preventDefault();const q=$('q').value.trim();if(!q)return;
$('a').textContent='Reading the document...';$('t').textContent='';$('s').replaceChildren();
try{const r=await(await fetch('/ask',{method:'POST',body:JSON.stringify({q})})).json();
$('a').textContent=r.answer;$('t').textContent=r.seconds.toFixed(1)+' s, passages used below';
for(const x of r.sources){const d=document.createElement('details'),m=document.createElement('summary'),
b=document.createElement('b'),l=document.createElement('a'),p=document.createElement('p');
b.textContent='Page '+x.pages.join('-')+' ';l.textContent='open in PDF';l.href='/doc.pdf#page='+x.pages[0];l.target='_blank';
p.textContent=x.text;m.append(b,l);d.append(m,p);$('s').append(d)}}
catch(err){$('a').textContent='Something went wrong: '+err}}</script>"""


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.reply(PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/doc.pdf":
            self.reply(PDF.read_bytes(), "application/pdf")
        else:
            self.send_error(404)

    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["q"]
        self.reply(json.dumps(bot.ask(q)).encode(), "application/json")

    def log_message(self, *_):
        pass


ap = argparse.ArgumentParser()
ap.add_argument("--model", default=DEFAULT_MODEL)
ap.add_argument("--port", type=int, default=8000)
a = ap.parse_args()
bot = Assistant(a.model)
print(f"Open http://127.0.0.1:{a.port}   (Ctrl+C to stop)")
HTTPServer(("127.0.0.1", a.port), Handler).serve_forever()
