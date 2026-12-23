import socket,ssl,sys
port=int(open(sys.argv[1]).read())
for n in ('example.com','example.org'):
    s=socket.create_connection(('127.0.0.1',port),10); s.sendall(b'CONNECT example.com:443 HTTP/1.1\r\n\r\n'); s.recv(99)
    c=ssl.create_default_context(); c.check_hostname=False; c.verify_mode=ssl.CERT_NONE
    try: c.wrap_socket(s,server_hostname=n); print(f'name_{n}=yes')
    except OSError: print(f'name_{n}=no')
def hello(*extra):
    name=b'example.com'; ext=b''
    for kind,data in ((0,(len(name)+3).to_bytes(2,'big')+b'\0'+len(name).to_bytes(2,'big')+name),(43,b'\2\3\4'),(10,b'\0\2\0\x1d'),(13,b'\0\2\4\3'),(51,b'\0\x24\0\x1d\0\x20'+b'\x09'*32),*extra): ext+=kind.to_bytes(2,'big')+len(data).to_bytes(2,'big')+data
    body=b'\3\3'+b'\7'*32+b'\0'+b'\0\2\x13\1'+b'\1\0'+len(ext).to_bytes(2,'big')+ext
    body=b'\1'+len(body).to_bytes(3,'big')+body
    s=socket.create_connection(('127.0.0.1',port),10); s.sendall(b'CONNECT example.com:443 HTTP/1.1\r\n\r\n'); s.recv(99)
    try: s.sendall(b'\x16\3\1'+len(body).to_bytes(2,'big')+body); return bool(s.recv(5))
    except OSError: return False
for n,e in (('plain',()),('hidden',((0xfe0d,b'\0'),)),('hidden_old',((0xffce,b'\0'),))): print(f'hello_{n}={"yes" if hello(*e) else "no"}')
