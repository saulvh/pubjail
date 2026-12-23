import os,resource,socket,subprocess,sys,time
proxy,lab=sys.argv[1:]; port=lab+'/flood-port'
p=subprocess.Popen([sys.executable,'-I',proxy,lab+'/none',lab+'/none',lab+'/flood-log',port,lab+'/flood-store'],stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_NOFILE,(48,48)))
try:
    for i in range(100):
        if os.path.exists(port): break
        time.sleep(.1)
    where=('127.0.0.1',int(open(port).read())); held=[]
    for i in range(120):
        s=socket.socket(); s.settimeout(5); s.connect(where); held.append(s)
    time.sleep(1)
    for s in held: s.close()
    time.sleep(1); s=socket.create_connection(where,10); s.sendall(b'GET http://example.org/ HTTP/1.1\r\n\r\n')
    print('yes' if b'403' in s.recv(100) and p.poll() is None else 'no')
except (OSError,ValueError): print('no')
finally: p.kill()
