"""Run: python server.py. Uses only Python's standard library."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from uuid import uuid4
import urllib.request,urllib.error,os,json,re,hmac,hashlib,base64,html,threading,webbrowser
from bot import Bot
from menu import BASE,MENU,RESTAURANTS
from ai_adapter import check

# .env is optional, never included in the distributed archive.
if (BASE/".env").exists():
    for line in (BASE/".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k,v=line.split("=",1)
            os.environ.setdefault(k.strip(),v.strip().strip('"').strip("'"))
# Easiest setup: put the API key alone into key.txt next to this file.
for name in ("key.txt","key.txt.txt"):
    if (BASE/name).exists():
        key=(BASE/name).read_text(encoding="utf-8-sig").strip()
        if key:
            os.environ.setdefault("AI_API_KEY",key)
            openai=key.startswith("sk-")
            if not os.environ.get("AI_ENDPOINT"): os.environ["AI_ENDPOINT"]="https://api.openai.com/v1/chat/completions" if openai else "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
            if not os.environ.get("AI_MODEL"): os.environ["AI_MODEL"]="gpt-6-luna" if openai else "gemini-3.5-flash-lite"
HOST=os.getenv("HOST","127.0.0.1")
PORT=int(os.getenv("PORT","8000"))
ADMIN=os.getenv("ADMIN_TOKEN","")
TWILIO_TOKEN=os.getenv("TWILIO_AUTH_TOKEN","")
TWILIO_URL=os.getenv("TWILIO_WEBHOOK_URL","")
BOT=Bot()
# Meta WhatsApp Cloud API (test number only).
META_TOKEN=os.getenv("META_ACCESS_TOKEN","")
META_PHONE=os.getenv("META_PHONE_NUMBER_ID","")
META_SECRET=os.getenv("META_APP_SECRET","")
META_VERIFY=os.getenv("META_VERIFY_TOKEN","")
META_VERSION=os.getenv("META_GRAPH_VERSION","v23.0")
SEEN=set()
def meta_send(to,text):
    body={"messaging_product":"whatsapp","to":to,"type":"text","text":{"body":text[:4000]}}
    req=urllib.request.Request(f"https://graph.facebook.com/{META_VERSION}/{META_PHONE}/messages",json.dumps(body).encode(),
        {"Authorization":"Bearer "+META_TOKEN,"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=8) as r: r.read()
    except urllib.error.HTTPError as e:
        print("Meta send failed, HTTP",e.code)  # no numbers or message text in logs
    except Exception:
        print("Meta send failed")
def meta_incoming(data):
    for entry in data.get("entry",[]):
        for change in entry.get("changes",[]):
            for m in change.get("value",{}).get("messages",[]):
                if m.get("id") in SEEN: continue  # Meta may deliver twice
                SEEN.add(m.get("id"))
                sender=m.get("from","")
                sid=hmac.new(META_SECRET.encode(),sender.encode(),hashlib.sha256).hexdigest()[:32]
                msg=m.get("text",{}).get("body","")
                meta_send(sender,BOT.reply(sid,msg) if msg else "Пожалуйста, отправьте текстовое сообщение.")
# 360dialog WhatsApp sandbox: one env variable (D360_API_KEY) is enough.
D360_KEY=os.getenv("D360_API_KEY","").strip()
D360_BASE=os.getenv("D360_BASE","https://waba-sandbox.360dialog.io").rstrip("/")
PUBLIC_URL=(os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL","")).rstrip("/")
# Only 360dialog learns this address, so strangers cannot post fake messages.
D360_PATH="/webhook/360/"+hmac.new(D360_KEY.encode(),b"hook",hashlib.sha256).hexdigest()[:32]
def d360_call(path,body):
    req=urllib.request.Request(D360_BASE+path,json.dumps(body).encode(),{"D360-API-KEY":D360_KEY,"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=15) as r: r.read()
def d360_register():
    if not PUBLIC_URL: return print("WhatsApp: no public address, webhook not set",flush=True)
    try: d360_call("/v1/configs/webhook",{"url":PUBLIC_URL+D360_PATH}); print("WhatsApp: CONNECTED (360dialog sandbox)",flush=True)
    except Exception as e: print("WhatsApp: ERROR",getattr(e,"code",type(e).__name__),flush=True)
def d360_answer(field,sender,msg):
    sid=hmac.new(D360_KEY.encode(),sender.encode(),hashlib.sha256).hexdigest()[:32]
    try:
        reply=BOT.reply(sid,msg) if msg else "Пожалуйста, отправьте текстовое сообщение."
        d360_call("/v1/messages",{"messaging_product":"whatsapp","recipient_type":"individual",field:sender,"type":"text","text":{"body":reply[:4000]}})
        print("WhatsApp: answered",flush=True)  # no numbers or message text in logs
    except Exception as e: print("WhatsApp: send failed",getattr(e,"code",type(e).__name__),flush=True)
def d360_incoming(data):
    for entry in data.get("entry",[]):
        for change in entry.get("changes",[]):
            for m in change.get("value",{}).get("messages",[]):
                if m.get("id") in SEEN: continue
                SEEN.add(m.get("id"))
                field,sender=("to",m["from"]) if m.get("from") else ("recipient",m.get("from_user_id",""))
                if sender: threading.Thread(target=d360_answer,args=(field,sender,m.get("text",{}).get("body","")),daemon=True).start()
class Handler(BaseHTTPRequestHandler):
    server_version="MK-AI/1.0"
    def log_message(self,fmt,*args):
        # Never write visitor phone numbers, raw messages or addresses to server logs.
        pass
    def send(self,data,code=200,kind="application/json; charset=utf-8"):
        body=data if isinstance(data,bytes) else (json.dumps(data,ensure_ascii=False).encode() if kind.startswith("application/json") else data.encode())
        self.send_response(code)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=="/":
            self.send((BASE/"webchat.html").read_bytes(),kind="text/html; charset=utf-8")
        elif path=="/health":
            self.send({"ok":True,"restaurants":len(RESTAURANTS),"menu_items":len(MENU),"mode":"demo"})
        elif path=="/webhook/meta":
            q=parse_qs(urlsplit(self.path).query)
            token=q.get("hub.verify_token",[""])[0]
            if META_VERIFY and hmac.compare_digest(token.encode(),META_VERIFY.encode()):
                self.send(q.get("hub.challenge",[""])[0],kind="text/plain; charset=utf-8")
            else: self.send({"error":"Forbidden"},403)
        elif path=="/api/dashboard":
            provided=self.headers.get("X-Admin-Token","")
            authorized=hmac.compare_digest(provided,ADMIN) if ADMIN else HOST in ("127.0.0.1","localhost") and self.client_address[0] in ("127.0.0.1","::1")
            if not authorized: return self.send({"error":"Administrator token required"},403)
            self.send(BOT.store.dashboard())
        else: self.send({"error":"Not found"},404)
    def do_POST(self):
        try:
            n=int(self.headers.get("Content-Length","0"))
            if n<1 or n>64000: return self.send({"error":"Invalid request size"},400)
            raw=self.rfile.read(n)
            path=urlsplit(self.path).path
            if D360_KEY and hmac.compare_digest(path.encode(),D360_PATH.encode()):
                d360_incoming(json.loads(raw.decode("utf-8")))
                return self.send({"ok":True})
            if path=="/webhook/meta":
                if not (META_TOKEN and META_PHONE and META_SECRET): return self.send({"error":"Disabled"},403)
                expected="sha256="+hmac.new(META_SECRET.encode(),raw,hashlib.sha256).hexdigest()
                if not hmac.compare_digest(expected.encode(),self.headers.get("X-Hub-Signature-256","").encode()):
                    return self.send({"error":"Invalid webhook signature"},403)
                meta_incoming(json.loads(raw.decode("utf-8")))
                return self.send({"ok":True})
            if path=="/api/chat":
                body=json.loads(raw.decode("utf-8"))
                sid=body.get("session","");msg=body.get("message","")
                if not isinstance(msg,str) or len(msg)>1500: return self.send({"error":"Invalid message"},400)
                if not isinstance(sid,str) or not re.fullmatch("[a-f0-9]{32}",sid): sid=uuid4().hex
                reply=BOT.reply(sid,msg)
                return self.send({"reply":reply,"session":sid})
            if path=="/webhook/whatsapp":
                # Optional sandbox only; no need for Twilio SDK. Disabled without both settings.
                if not TWILIO_TOKEN or not TWILIO_URL: return self.send({"error":"Sandbox webhook disabled"},403)
                params=parse_qs(raw.decode("utf-8"),keep_blank_values=True)
                signed=TWILIO_URL+''.join(k+v for k in sorted(params) for v in sorted(set(params[k])))
                expected=base64.b64encode(hmac.new(TWILIO_TOKEN.encode(),signed.encode(),hashlib.sha1).digest()).decode()
                if not hmac.compare_digest(expected,self.headers.get("X-Twilio-Signature","")):
                    return self.send({"error":"Invalid webhook signature"},403)
                sender=params.get("From",[""])[0]
                sid=hmac.new(TWILIO_TOKEN.encode(),sender.encode(),hashlib.sha256).hexdigest()[:32]
                msg=params.get("Body",[""])[0]
                reply=BOT.reply(sid,msg) if msg else "Пожалуйста, отправьте текстовое сообщение."
                return self.send("<Response><Message>"+html.escape(reply)+"</Message></Response>",kind="application/xml; charset=utf-8")
            return self.send({"error":"Not found"},404)
        except (ValueError,TypeError,AttributeError,UnicodeError):
            return self.send({"error":"Invalid request"},400)
        except Exception:
            # Return a generic message to the client, never expose secrets or internal traces.
            return self.send({"error":"Сервис временно недоступен. Повторите позже."},500)
if __name__=="__main__":
    if HOST not in ("127.0.0.1","localhost") and not ADMIN:
        print("Manager panel disabled on public host without ADMIN_TOKEN.")
    print(f"MK AI Concierge | {len(MENU)} demo menu positions | http://localhost:{PORT}")
    print("AI:", check(), flush=True)
    server=ThreadingHTTPServer((HOST,PORT),Handler)
    if HOST in ("127.0.0.1","localhost") and os.getenv("OPEN_BROWSER","1")=="1":
        threading.Timer(0.8,lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    if D360_KEY: threading.Timer(3,d360_register).start()
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nServer stopped.")
    finally: server.server_close()
