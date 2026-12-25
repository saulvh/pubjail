import ctypes,os,select,socket,sys,threading,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode=True
from mirror import Mirror
*allow_files,log_file,port_file,store=sys.argv[1:6]
class Log:
    def __init__(self,f): self.f=f
    def write(self,t): self.f.write(ascii(t.rstrip('\n'))[1:-1].replace('##[','# #[')+'\n')
log=Log(open(log_file,'w',buffering=1))
def ok(h):
    for name in allow_files:
        try:
            with open(name) as f:
                if any(h==l.strip() for l in f if l.strip()): return True
        except FileNotFoundError: pass
    return False
mirror=Mirror(store,ok,log)
def exact(c,n):
    b=b''
    while len(b)<n:
        d=c.recv(n-len(b))
        if not d: raise OSError('closed early')
        b+=d
    return b
def hello(c,first=b''):
    raw=first; body=first[5:]
    while len(body)<4 or len(body)<4+int.from_bytes(body[1:4],'big'):
        head=exact(c,5); size=int.from_bytes(head[3:5],'big')
        if head[0]!=22 or not 0<size<=16640 or len(body)>65536: raise ValueError('not TLS')
        part=exact(c,size); raw+=head+part; body+=part
    if body[0]!=1 or len(body)!=4+int.from_bytes(body[1:4],'big'): raise ValueError('not TLS')
    p=38; p+=1+body[p]; p+=2+int.from_bytes(body[p:p+2],'big'); p+=1+body[p]; end=p+2+int.from_bytes(body[p:p+2],'big'); p+=2
    if end!=len(body): raise ValueError('not TLS')
    names=[]
    while p+4<=end:
        kind=int.from_bytes(body[p:p+2],'big'); size=int.from_bytes(body[p+2:p+4],'big'); data=body[p+4:p+4+size]; p+=4+size
        if kind in (0xfe0d,0xffce): raise ValueError('hidden site name')
        if kind==0:
            if data[2]!=0 or len(data)!=5+int.from_bytes(data[3:5],'big') or int.from_bytes(data[:2],'big')!=len(data)-2: raise ValueError('unclear site name')
            names.append(data[5:].decode('ascii').lower())
    return names,raw
def pipe(a,b,host):
    try:
        while True:
            r,_,_=select.select([a,b],[],[],120)
            if a in r:
                kind=a.recv(1,socket.MSG_PEEK)
                if not kind: break
                if kind not in (b'\x14',b'\x15',b'\x16',b'\x17'): raise OSError('not TLS')
                data=exact(a,5); size=int.from_bytes(data[3:5],'big'); data+=exact(a,size)
                if kind==b'\x16' and size<4: raise OSError('split handshake')
                if kind==b'\x16' and data[5]==1 and data[6]<4:
                    names,data=hello(a,data)
                    if names!=[host]: raise OSError('asked for another site')
                b.sendall(data); r=[s for s in r if s is not a]
                if not r: continue
            if not r: break
            for s in r:
                d=s.recv(65536)
                if not d: return
                (b if s is a else a).sendall(d)
    except (OSError,ValueError,IndexError): pass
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
        c.settimeout(60); c.sendall(b'HTTP/1.1 200 OK\r\n\r\n')
        names,first=hello(c)
        if names!=[host.lower()]: log.write(f'DENY {host}: asked for {names}\n'); return c.close()
        log.write(f'ALLOW {host}\n')
        u=socket.create_connection((host,443),20); c.settimeout(None); u.settimeout(None); u.sendall(first); pipe(c,u,host.lower())
    except Exception as e: log.write(f'ERR {e}\n'); c.close()
if os.environ.get('PUBJAIL_UNIX'):
    ctypes.CDLL(None).prctl(1,15)
    s=socket.socket(socket.AF_UNIX); s.bind(port_file+'.new'); s.listen(256)
else:
    s=socket.socket(); s.bind(('127.0.0.1',0)); s.listen(256)
    with open(port_file+'.new','w') as f: f.write(str(s.getsockname()[1]))
os.rename(port_file+'.new',port_file)
def leave(up):
    while os.getppid()==up: time.sleep(2)
    os._exit(0)
threading.Thread(target=leave,args=(os.getppid(),),daemon=True).start()
while True:
    try: c,_=s.accept(); threading.Thread(target=h,args=(c,),daemon=True).start()
    except (OSError,RuntimeError): time.sleep(0.1)
