import socket,ssl,sys
port=int(open(sys.argv[1]).read())
def reach(n):
    try:
        s=socket.create_connection(('127.0.0.1',port),20); s.sendall(b'CONNECT example.com:443 HTTP/1.1\r\n\r\n'); s.recv(99)
        c=ssl.create_default_context(); c.check_hostname=False; c.verify_mode=ssl.CERT_NONE; c.wrap_socket(s,server_hostname=n); return True
    except OSError: return False
def result(f): return 'yes' if any(f() for _ in range(3)) else 'no'
for n in ('example.com','example.org'): print(f'name_{n}={result(lambda:reach(n))}')
def hello(*extra,then=None,short=0):
    name=b'example.com'; ext=b''
    for kind,data in ((0,(len(name)+3).to_bytes(2,'big')+b'\0'+len(name).to_bytes(2,'big')+name),(43,b'\2\3\4'),(10,b'\0\2\0\x1d'),(13,b'\0\2\4\3'),(51,b'\0\x24\0\x1d\0\x20'+b'\x09'*32),*extra): ext+=kind.to_bytes(2,'big')+len(data).to_bytes(2,'big')+data
    body=b'\3\3'+b'\7'*32+b'\0'+b'\0\2\x13\1'+b'\1\0'+len(ext).to_bytes(2,'big')+ext
    body=b'\1'+(len(body)-short).to_bytes(3,'big')+body
    if then=='same': body+=body
    s=socket.create_connection(('127.0.0.1',port),20); s.sendall(b'CONNECT example.com:443 HTTP/1.1\r\n\r\n'); s.recv(99)
    try: s.sendall(b'\x16\3\1'+len(body).to_bytes(2,'big')+body); return bool(s.recv(5))
    except OSError: return False
for n,e in (('plain',()),('hidden',((0xfe0d,b'\0'),)),('hidden_old',((0xffce,b'\0'),)),('second_name',((0,b'\0\x0e\0\0\x0bexample.org'),))): print(f'hello_{n}={result(lambda:hello(*e))}')
for n,k in (('trailing',{'then':'same'}),('short',{'short':9})): print(f'hello_{n}={result(lambda:hello(**k))}')
