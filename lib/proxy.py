import os,select,socket,sys,threading
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode=True
from mirror import Mirror
*allow_files,log_file,port_file,store=sys.argv[1:6]
log=open(log_file,'w',buffering=1)
def ok(h):
    for name in allow_files:
        try:
            with open(name) as f:
                if any(h==l.strip() for l in f if l.strip()): return True
        except FileNotFoundError: pass
    return False
mirror=Mirror(store,ok,log)
def pipe(a,b):
    try:
        while True:
            r,_,_=select.select([a,b],[],[],120)
            if not r: break
            for s in r:
                d=s.recv(65536)
                if not d: return
                (b if s is a else a).sendall(d)
    except OSError: pass
    finally:
        a.close(); b.close()
def h(c):
    try:
        buf=b''
        while b'\r\n\r\n' not in buf:
            d=c.recv(4096)
            if not d: return
            buf+=d
        m,t,_=buf.split(b'\r\n',1)[0].decode().split(' ',2)
        if m!='CONNECT':
            if mirror.serve(c,m,t): return c.close()
            log.write(f'DENY-PLAIN {m} {t}\n'); c.sendall(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'); return c.close()
        host,p=t.rsplit(':',1)
        if p!='443' or not ok(host.lower()):
            log.write(f'DENY {host}:{p}\n'); c.sendall(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'); return c.close()
        log.write(f'ALLOW {host}\n')
        u=socket.create_connection((host,443),20); c.sendall(b'HTTP/1.1 200 OK\r\n\r\n'); pipe(c,u)
    except Exception as e: log.write(f'ERR {e}\n'); c.close()
s=socket.socket(); s.bind(('127.0.0.1',0)); s.listen(256)
with open(port_file+'.new','w') as f: f.write(str(s.getsockname()[1]))
os.rename(port_file+'.new',port_file)
while True:
    c,_=s.accept(); threading.Thread(target=h,args=(c,),daemon=True).start()
