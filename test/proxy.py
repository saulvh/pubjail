import os,select,socket,sys,threading,time
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); failed=0
with open(root+'/lib/proxy.py') as f: source=f.read()
space={'select':select,'socket':socket}; exec(source[source.index('def exact'):source.index('def h(c)')],space)
def second(name,length,ciphers,alone,family=socket.AF_UNIX):
    n=name.encode(); sni=b'\0\0'+(len(n)+5).to_bytes(2,'big')+(len(n)+3).to_bytes(2,'big')+b'\0'+len(n).to_bytes(2,'big')+n
    start=b'\3\3'+b'R'*32+b'\x20'+bytes(32)+len(ciphers).to_bytes(2,'big')+ciphers+b'\1\0'; pad=length-4-len(start)-2-len(sni)-4; ext=sni+b'\0\x15'+pad.to_bytes(2,'big')+bytes(pad)
    m=bytearray(b'\1'+(length-4).to_bytes(3,'big')+start+len(ext).to_bytes(2,'big')+ext)
    if length<65536: m[48:53]=b'\x17\3\3'+(length-53).to_bytes(2,'big')
    r=b''.join(b'\x16\3\3'+len(m[i:i+16384]).to_bytes(2,'big')+m[i:i+16384] for i in range(0,len(m),16384)); me,a=socket.socketpair(); b,far=socket.socketpair(); got=[b'']
    def take():
        while True:
            d=far.recv(65536)
            if not d: return
            got[0]+=d
    def give():
        try: me.sendall(r[:alone]); time.sleep(.5); me.sendall(r[alone:])
        except OSError: pass
    for f in (lambda:space['pipe'](a,b,'pub.dev'),take,give): threading.Thread(target=f,daemon=True).start()
    time.sleep(2); return len(got[0])
for name,ok in (('proxy: the same site in a later hello works',second('pub.dev',12288,b'\x13\1',5)>12288),('proxy: another site in a later hello is refused',not second('example.com',12288,b'\x13\1',5)),('proxy: another site in a later hello sent in pieces is refused',not second('example.com',12288,b'\x13\1',4)),('proxy: another site in a very long later hello is refused',not second('example.com',70000,b'\x13\1'*20000,5))):
    print(('ok    ' if ok else 'FAIL  ')+name,flush=True); failed|=not ok
sys.exit(failed)
