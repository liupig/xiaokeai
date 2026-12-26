"""Shortlist for the dance lab, separate from all playback assets and review records."""
import json,os,sys,threading,webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'artifacts/热门舞蹈选片-18'
DB=OUT/'我的选舞.json'
ROOT='http://127.0.0.1:18318'
catalog=json.loads((HERE/'catalog.json').read_bytes())
lookup={o['key']:o for o in catalog['list']}
lock=threading.Lock()

def data():
    return json.loads(DB.read_bytes()) if DB.exists() else {}
def build():
    src=HERE/'index.html'
    OUT.mkdir(parents=True,exist_ok=True)
    assert len(lookup)==len(catalog['list'])
    old=json.loads((OUT.parent/'舞蹈精修-17/审片素材/片单.json').read_bytes())
    assert not {x['name'].casefold() for x in lookup.values()} & {c['title'].casefold() for c in old}
    for item in lookup.values():
        assert item['sources']
        for s in item['sources']:
            assert urlsplit(s['url']).hostname in {'www.youtube.com','www.bilibili.com','www.douyin.com','jingxuan.douyin.com','m.bilibili.com'}
    raw=json.dumps(catalog,ensure_ascii=False,indent=1)
    (OUT/'选舞资料.json').write_text(raw,encoding='utf-8')
    (OUT/'热舞选片.html').write_text(src.read_text('utf-8').replace('__DATA__',raw.replace('<',r'\u003c')),encoding='utf-8')
    (OUT/'启动选片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review18\\serve18.py"\r\n')
class Screen(BaseHTTPRequestHandler):
    def reply(self,status,obj,kind='application/json; charset=utf-8'):
        raw=obj if isinstance(obj,bytes) else json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        try:self.wfile.write(raw)
        except (ConnectionResetError,BrokenPipeError):pass
    def allowed(self):
        return self.headers.get('Host')=='127.0.0.1:'+str(self.server.server_port)
    def do_GET(self):
        if not self.allowed():return self.reply(403,{})
        route=urlsplit(self.path).path
        if route=='/':return self.reply(200,(OUT/'热舞选片.html').read_bytes(),'text/html; charset=utf-8')
        if route=='/catalog.json':return self.reply(200,catalog)
        if route=='/api/health':return self.reply(200,dict(service='dance-candidates-18',count=len(lookup)))
        if route=='/picks':
            with lock:return self.reply(200,data())
        if route=='/favicon.ico':return self.reply(204,b'')
        self.reply(404,{})
    def do_POST(self):
        if (not self.allowed() or self.headers.get('Origin')!='http://'+self.headers['Host'] or self.path!='/picks' or self.headers.get_content_type()!='application/json'):return self.reply(403,{})
        try:
            length=int(self.headers.get('Content-Length',0))
            if not 0<length<=10240:raise ValueError
            obj=json.loads(self.rfile.read(length))
            key=obj['key']
            if key not in lookup or obj['choice'] not in ('yes','no','') or not isinstance(obj['note'],str) or len(obj['note'])>300:raise ValueError
            if type(obj['version'])!=int or not 0<=obj['version']<len(lookup[key]['sources']):raise ValueError
        except (KeyError,ValueError,TypeError):return self.reply(400,{})
        with lock:
            try:
                d=data()
                if obj['choice'] or obj['note'] or obj['version']:
                    d[key]=dict(name=lookup[key]['name'],choice=obj['choice'],note=obj['note'],version=obj['version'],url=lookup[key]['sources'][obj['version']]['url'])
                else:d.pop(key,None)
                tmp=DB.with_suffix('.tmp')
                tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
                os.replace(tmp,DB)
            except (ValueError,OSError):return self.reply(500,{})
        self.reply(200,{'ok':True})
    def log_message(self,*a):pass
if __name__=='__main__':
    build()
    if '--build' in sys.argv:sys.exit()
    try:server=ThreadingHTTPServer(('127.0.0.1',18318),Screen)
    except OSError:
        import urllib.request
        if json.loads(urllib.request.urlopen(ROOT+'/api/health',timeout=3).read()).get('service')!='dance-candidates-18':raise
        server=None
    if '--no-open' not in sys.argv:webbrowser.open(ROOT)
    if server:
        with server:server.serve_forever()
