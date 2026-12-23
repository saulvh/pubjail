import os,socket,sys,threading,time
command=sys.argv[1:]
s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(('127.0.0.1',3128)); s.listen(256)
if os.fork(): s.close(); os.execvp(command[0],command)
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
def relay(c):
    u=socket.socket(socket.AF_UNIX)
    try: u.connect('/run/pubjail/proxy')
    except OSError: return c.close()
    t=threading.Thread(target=copy,args=(u,c),daemon=True); t.start(); copy(c,u); t.join(); c.close(); u.close()
while True:
    try: threading.Thread(target=relay,args=(s.accept()[0],),daemon=True).start()
    except (OSError,RuntimeError): time.sleep(.1)
