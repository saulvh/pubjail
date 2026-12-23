import socket,ssl,sys
port=int(open(sys.argv[1]).read())
for n in ('example.com','example.org'):
    s=socket.create_connection(('127.0.0.1',port),10); s.sendall(b'CONNECT example.com:443 HTTP/1.1\r\n\r\n'); s.recv(99)
    c=ssl.create_default_context(); c.check_hostname=False; c.verify_mode=ssl.CERT_NONE
    try: c.wrap_socket(s,server_hostname=n); print(f'name_{n}=yes')
    except OSError: print(f'name_{n}=no')
