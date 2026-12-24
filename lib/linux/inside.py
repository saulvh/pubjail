import os,socket,sys,threading,time
command=sys.argv[1:]; places=[(3128,'/run/pubjail/proxy')]
if port:=os.environ.pop('PUBJAIL_APP_PORT',''): places.append((int(port),'/run/pubjail/app'))
servers=[]
for n,where in places:
    s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(('127.0.0.1',n)); s.listen(256); servers.append((s,where))
if os.fork():
    for s,_ in servers: s.close()
    os.execvp(command[0],command)
null=os.open('/dev/null',os.O_RDWR)
for n in (0,1,2): os.dup2(null,n)
def copy(a,b):
    try:
        while True:
            d=a.recv(65536)
            if not d: break
            b.sendall(d)
    except OSError: pass
    for x in (a,b):
        try: x.shutdown(socket.SHUT_RDWR)
        except OSError: pass
def relay(c,where):
    u=socket.socket(socket.AF_UNIX)
    try: u.connect(where)
    except OSError: return c.close()
    t=threading.Thread(target=copy,args=(u,c),daemon=True); t.start(); copy(c,u); t.join(); c.close(); u.close()
def serve(s,where):
    while True:
        try: threading.Thread(target=relay,args=(s.accept()[0],where),daemon=True).start()
        except (OSError,RuntimeError): time.sleep(.1)
for s,where in servers[1:]: threading.Thread(target=serve,args=(s,where),daemon=True).start()
serve(*servers[0])
