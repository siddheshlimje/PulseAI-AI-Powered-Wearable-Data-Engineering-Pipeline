import argparse, json, threading, time, webbrowser, traceback
from datetime import date, datetime
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
import pipeline as p
import health
from insights import records, deliver, answer

PORT = 8766
URL = f'http://127.0.0.1:{PORT}'
lock = threading.Lock()


def run(today,send=True):
    with lock, closing(p.connect()) as db:
        p.ingest(db,today)
        if send:
            deliver(db,today)


def schedule():
    done = None
    while True:
        now = datetime.now()
        if now.hour>=7 and done!=now.date():
            try:
                run(now.date())
                done = now.date()
            except Exception:
                traceback.print_exc()
        time.sleep(60)


def data(db,user,today):
    users = [r[0] for r in db.execute('SELECT DISTINCT user_id FROM daily ORDER BY user_id')]
    if not p.REAL:
        users = [name for name in p.DEMO_USERS if name in users]
    if user not in users:
        user = users[0] if users else ''
    batch = db.execute('SELECT * FROM batches ORDER BY id DESC LIMIT 1').fetchone()
    msg = db.execute('SELECT body FROM messages WHERE user_id=? AND report_day=?',(user,str(today))).fetchone()
    return dict(users=users,user=user,rows=records(db,user,today-p.DAY,28),
                end=str(today-p.DAY),demo=not p.REAL,batch=dict(batch) if batch else {},
                message=msg[0] if msg else 'No new report. Check yesterday’s data and the 07:00 schedule.')


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path!='/chat' or self.headers.get('Host')!=f'127.0.0.1:{PORT}' or self.headers.get('Origin',URL)!=URL:
            return self.send_error(403)
        if self.headers.get_content_type()!='application/json':
            return self.send_error(415)
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0<size<=65000:
                raise ValueError()
            req = json.loads(self.rfile.read(size))
            q,user = req['q'].strip(), req['user']
            history = req.get('history',[])
            if not 0<len(q)<=1200 or not isinstance(user,str) or not isinstance(history,list) or len(history)>6 or len(history)%2:
                raise ValueError()
            clean = []
            for i,item in enumerate(history):
                role = ('user','assistant')[i%2]
                if item['role']!=role or not isinstance(item['content'],str):
                    raise ValueError()
                clean.append(dict(role=role,content=item['content'][:1200]))
        except (ValueError,TypeError,KeyError,AttributeError):
            return self.send_error(400)
        with closing(p.connect()) as db:
            result = health.chat(db,user,date.today()-p.DAY,q,clean,req.get('share') is True)
        self.respond(json.dumps(result).encode(),'application/json')

    def do_GET(self):
        if self.headers.get('Host')!=f'127.0.0.1:{PORT}':
            return self.send_error(403)
        url = urlsplit(self.path)
        params = parse_qs(url.query)
        user = params.get('user',[''])[0]
        today = date.today()
        if url.path=='/':
            body = (p.ROOT/'web/index.html').read_bytes()
            mime = 'text/html'
        elif url.path=='/model':
            body = json.dumps(dict(model=health.MODEL,ready=health.ready())).encode()
            mime = 'application/json'
        elif url.path in ['/data','/ask']:
            with closing(p.connect()) as db:
                result = data(db,user,today) if url.path=='/data' else answer(
                    db,user,today-p.DAY,params.get('q',[''])[0][:300])
            body = json.dumps(result).encode()
            mime = 'application/json'
        else:
            return self.send_error(404)
        self.respond(body,mime)

    def respond(self,body,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self,*args):
        pass  # Keep questions out of access logs.


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--once',action='store_true',help='Load and deliver now, then exit')
    parser.add_argument('--no-browser',action='store_true')
    args = parser.parse_args()
    run(date.today(),args.once or datetime.now().hour>=7)
    if not args.once:
        server = ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
        threading.Thread(target=schedule,daemon=True).start()
        print(URL,' | Ctrl+C to stop',flush=True)
        if not args.no_browser:
            webbrowser.open(URL)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.server_close()
