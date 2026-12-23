import os,socket,sys,threading,time
lib,d=sys.argv[1:]; os.makedirs(d,exist_ok=True); open(d+'/allow','w').write('listed.test\n'); sys.path.insert(0,lib)
sys.argv=['proxy',d+'/allow',d+'/none',d+'/log',d+'/port',d+'/store']
up=socket.socket(); up.bind(('127.0.0.1',0)); up.listen(9); real=socket.create_connection; got=[]
def answer(c):
    b=b''; c.settimeout(2)
    try:
        while True:
            x=c.recv(65536)
            if not x: break
            b+=x; c.sendall(b'S')
    except OSError: pass
    got.append(b)
def serve():
    while True: answer(up.accept()[0])
def reach(address,*_):
    if address!=('listed.test',443): raise OSError('no')
    return real(up.getsockname())
socket.create_connection=reach
threading.Thread(target=serve,daemon=True).start()
threading.Thread(target=lambda:exec(compile(open(lib+'/proxy.py').read(),'proxy','exec'),{'__name__':'proxy','__file__':lib+'/proxy.py'}),daemon=True).start()
while not os.path.exists(d+'/port'): time.sleep(.1)
port=int(open(d+'/port').read()); two=lambda n:n.to_bytes(2,'big')
def record(b,kind=22): return bytes([kind])+b'\3\3'+two(len(b))+b
def message(name):
    n=name.encode(); e=b'\0\0'+two(len(n)+5)+two(len(n)+3)+b'\0'+two(len(n))+n
    b=b'\3\3'+b'R'*32+b'\0\0\2\x13\1\1\0'+two(len(e))+e
    return b'\1'+len(b).to_bytes(3,'big')+b
good,bad=message('listed.test'),message('other.test'); change=record(b'\1',20); data=record(b'x'*40,23); sealed=record(b'\1'+b'\x99'*39)
cases={'same':record(good),'after_change':change+record(bad),'after_alert':record(b'\1\0',21)+record(bad),'after_data':data+record(bad),'alone':record(bad),'split':record(bad[:1])+record(bad[1:]),'split_late':record(bad[:9])+record(bad[9:]),'retry':change+record(good),'sealed':change+sealed+data}
for name,second in cases.items():
    got.clear(); c=real(('127.0.0.1',port)); c.settimeout(5); c.sendall(b'CONNECT listed.test:443 HTTP/1.1\r\n\r\n'); c.recv(99)
    try: c.sendall(record(good)); c.recv(1); c.sendall(second); time.sleep(.3)
    except OSError: pass
    c.close(); end=time.time()+4
    while not got and time.time()<end: time.sleep(.05)
    all_of=b''.join(got); passed=(b'other.test' in all_of or bad[1:] in all_of) if name not in ('same','retry','sealed') else all_of==record(good)+second
    print(f'later_{name}={"yes" if passed else "no"}',flush=True)
os._exit(0)
