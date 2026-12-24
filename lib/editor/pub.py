import http.client,http.server,json,os,re,socketserver,ssl,sys,threading,time
place=sys.argv[1]; NAME='pub.pubjail.invalid'; HERE=f'http://{NAME}/'; SITE='https://pub.dev/'
WORD='[A-Za-z0-9_]{1,100}'; VERSION='[0-9][A-Za-z0-9.+-]{0,100}'
INFO=re.compile(f'/api/(packages/{WORD}(/versions/{VERSION}|/advisories)?|package-name-completion-data)'); FILE=re.compile(f'/api/archives/{WORD}-{VERSION}\\.tar\\.gz')
context=ssl.create_default_context(); LIMIT=1<<28; TEXT=1<<25; PIECE=1<<16; MOST=5000; ONCE=4; OPEN=64
slots=threading.BoundedSemaphore(ONCE); seats=threading.BoundedSemaphore(OPEN); lock=threading.Lock(); asked=[0]
class Handler(http.server.BaseHTTPRequestHandler):
    timeout=60
    def log_message(self,*_): pass
    def refuse(self,status=403): self.send_response(status); self.send_header('Content-Length','0'); self.send_header('Connection','close'); self.end_headers(); self.close_connection=True
    def head(self,kind,size): self.close_connection=True; self.send_response(200); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(size)); self.send_header('Connection','close'); self.end_headers()
    def do_GET(self):
        path=self.path[len(HERE)-1:].replace('%2B','+').replace('%2b','+') if self.path.startswith(HERE) else ''
        info=INFO.fullmatch(path)
        if not info and not FILE.fullmatch(path): return self.refuse()
        with lock: asked[0]+=1; many=asked[0]>MOST
        if many: return self.refuse(429)
        if not slots.acquire(timeout=120): return self.refuse(503)
        try: self.fetch(path,info)
        finally: slots.release()
    def fetch(self,path,info):
        site=http.client.HTTPSConnection('pub.dev',timeout=60,context=context)
        try:
            try:
                site.request('GET',path.replace('+','%2B'),headers={'User-Agent':'pubjail','Accept':'application/vnd.pub.v2+json' if info else '*/*','Accept-Encoding':'identity'}); r=site.getresponse()
                if r.status!=200: return self.refuse(r.status if 400<=r.status<600 else 502)
                if info:
                    data=r.read(TEXT+1)
                    if len(data)>TEXT: return self.refuse(502)
                    data=json.dumps(json.loads(data)).replace(SITE+'api/',HERE+'api/').encode()
                elif r.length is None or r.length>LIMIT: return self.refuse(502)
            except (OSError,ValueError,http.client.HTTPException): return self.refuse(502)
            if info: self.head('application/json; charset=utf-8',len(data)); self.wfile.write(data); return
            self.head('application/octet-stream',r.length)
            while (piece:=r.read(PIECE)): self.wfile.write(piece)
        except (OSError,http.client.HTTPException): self.close_connection=True
        finally: site.close()
class Server(socketserver.ThreadingMixIn,http.server.HTTPServer):
    daemon_threads=True; request_queue_size=64
    def process_request(self,request,address):
        if not seats.acquire(blocking=False): return self.shutdown_request(request)
        try: super().process_request(request,address)
        except RuntimeError: seats.release(); self.shutdown_request(request)
    def process_request_thread(self,request,address):
        try: super().process_request_thread(request,address)
        finally: seats.release()
    def handle_error(self,*_): pass
def leave(parent):
    while os.getppid()==parent: time.sleep(1)
    os._exit(0)
if __name__=='__main__':
    threading.Thread(target=leave,args=(os.getppid(),),daemon=True).start(); server=Server(('127.0.0.1',0),Handler)
    with open(place+'.new','w') as f: f.write(str(server.server_port))
    os.rename(place+'.new',place); server.serve_forever()
