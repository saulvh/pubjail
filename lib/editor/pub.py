import http.client,json,os,re,socketserver,ssl,sys,http.server
place=sys.argv[1]; NAME='pub.pubjail.invalid'; HERE=f'http://{NAME}/'; SITE='https://pub.dev/'
WORD='[A-Za-z0-9_]{1,100}'; VERSION='[0-9][A-Za-z0-9.+-]{0,100}'
INFO=re.compile(f'/api/(packages/{WORD}(/versions/{VERSION}|/advisories)?|package-name-completion-data)'); FILE=re.compile(f'/api/archives/{WORD}-{VERSION}\\.tar\\.gz')
context=ssl.create_default_context(); LIMIT=1<<28
class Handler(http.server.BaseHTTPRequestHandler):
    timeout=60
    def log_message(self,*_): pass
    def refuse(self,status=403): self.send_response(status); self.send_header('Content-Length','0'); self.send_header('Connection','close'); self.end_headers(); self.close_connection=True
    def do_GET(self):
        path=self.path[len(HERE)-1:].replace('%2B','+').replace('%2b','+') if self.path.startswith(HERE) else ''
        info=INFO.fullmatch(path)
        if not info and not FILE.fullmatch(path): return self.refuse()
        try:
            site=http.client.HTTPSConnection('pub.dev',timeout=60,context=context); site.request('GET',path.replace('+','%2B'),headers={'User-Agent':'pubjail','Accept':'application/vnd.pub.v2+json' if info else '*/*','Accept-Encoding':'identity'}); r=site.getresponse()
            if r.status!=200: site.close(); return self.refuse(r.status if 400<=r.status<600 else 502)
            data=r.read(LIMIT+1); site.close()
            if len(data)>LIMIT: return self.refuse(502)
            if info: data=json.dumps(json.loads(data)).replace(SITE+'api/',HERE+'api/').encode()
        except (OSError,ValueError,http.client.HTTPException): return self.refuse(502)
        self.send_response(200); self.send_header('Content-Type','application/json; charset=utf-8' if info else 'application/octet-stream'); self.send_header('Content-Length',str(len(data))); self.send_header('Connection','close'); self.end_headers(); self.wfile.write(data); self.close_connection=True
class Server(socketserver.ThreadingMixIn,http.server.HTTPServer): daemon_threads=True; request_queue_size=64
if __name__=='__main__':
    server=Server(('127.0.0.1',0),Handler)
    with open(place+'.new','w') as f: f.write(str(server.server_port))
    os.rename(place+'.new',place); server.serve_forever()
