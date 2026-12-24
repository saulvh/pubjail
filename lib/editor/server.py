import json,os,signal,subprocess,sys,threading,time
sys.dont_write_bytecode=True; here=os.path.dirname(os.path.abspath(__file__)); lib=os.path.dirname(here); sys.path.insert(0,here)
import boxes
from access import Access,local,real
from relay import Relay,strict
dart=real(sys.argv[1]); args=[a for a in sys.argv[2:] if a not in ('--lsp','language-server') and not a.startswith('--protocol')]
client_in=sys.stdin.buffer; client_out=sys.stdout.buffer; gate=threading.Lock(); inner=threading.Lock(); order=threading.Lock()
def say(text): sys.stderr.write('pubjail: '+ascii(text)[1:-1][:400]+'\n'); sys.stderr.flush()
def read(stream):
    size=None
    while True:
        line=stream.readline(4096)
        if not line: return None
        if line in (b'\r\n',b'\n'): break
        name,_,value=line.partition(b':')
        if name.strip().lower()==b'content-length' and size is None: size=int(value)
        elif name.strip().lower()!=b'content-type': raise ValueError('text outside the protocol')
    if size is None or not 0<=size<=1<<28: raise ValueError('no length')
    body=stream.read(size)
    return strict(body) if len(body)==size else None
def send(where,message):
    data=json.dumps(message,separators=(',',':')).encode()
    stream,lock=(client_out,gate) if where=='client' else (server.stdin,inner)
    with lock: stream.write(b'Content-Length: %d\r\n\r\n'%len(data)+data); stream.flush()
first=read(client_in)
if not first or first.get('method')!='initialize': sys.exit('pubjail: the editor did not start with initialize')
params=first['params']; folders=[f['uri'] for f in params.get('workspaceFolders') or []] or [params['rootUri']]*bool(params.get('rootUri'))
home=real(os.path.expanduser('~')); base=real(os.environ.get('PUBJAIL_HOME') or home+'/.pubjail'); cache=real(os.environ.get('PUB_CACHE') or home+'/.pub-cache')
access=Access([p for p in map(local,folders) if p],dart,home,base,cache)
if access.bad: sys.exit(f'pubjail: {access.bad} contains your own files, so it cannot be opened to package code')
box=base+'/editor/'+boxes.key(access.roots); X=box+'/box'; name=f'{os.getpid()}-{os.urandom(4).hex()}'; run=X+'/run/'+name; own=base+'/editor-state/'+name
with boxes.Gate(base):
    boxes.sweep(base); os.makedirs(own); lock=boxes.held(own+'/lock')
    for d in ('home','tmp','state','pub','run/'+name): os.makedirs(f'{X}/{d}',exist_ok=True)
    with open(box+'/roots.json','w') as f: json.dump(access.roots,f)
    with open(own+'/note.json','w') as f: json.dump({'box':box,'run':run},f)
with open(here+'/editor.sb') as f: rules=f.read()+access.text()
with open(own+'/editor.sb','w') as f: f.write(rules)
server=proxy=None; code=[None]; ending=threading.Lock()
def finish(*_):
    if not ending.acquire(blocking=False): return
    for p in (server,proxy):
        try: p and os.killpg(p.pid,signal.SIGKILL)
        except (ProcessLookupError,PermissionError): pass
    if not boxes.end(own): say('could not stop a leftover language server process')
    os._exit(code[0] if code[0] is not None else 143)
for n in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP): signal.signal(n,finish)
proxy=subprocess.Popen(['/usr/bin/python3','-I',lib+'/proxy.py',here+'/allow.txt',here+'/allow.txt',own+'/proxy.log',own+'/port',own+'/store'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,start_new_session=True)
with open(own+'/note.json','w') as f: json.dump({'box':box,'run':run,'proxy':proxy.pid},f)
for _ in range(300):
    if os.path.exists(own+'/port'): break
    time.sleep(0.1)
else: say('the download proxy did not start'); code[0]=1; finish()
with open(own+'/port') as f: port=f.read()
site=f'http://127.0.0.1:{port}'
env={'HOME':X+'/home','TMPDIR':X+'/tmp/','PATH':dart+'/bin:/usr/bin:/bin','LANG':'en_US.UTF-8','ANALYZER_STATE_LOCATION_OVERRIDE':X+'/state','PUB_CACHE':X+'/pub','CI':'true','https_proxy':site,'http_proxy':site,'HTTPS_PROXY':site,'HTTP_PROXY':site,'NO_PROXY':''}
server=subprocess.Popen(['/usr/bin/sandbox-exec','-D','DART='+dart,'-D','X='+X,'-D','RUN='+run,'-D','PROXY='+port,'-f',own+'/editor.sb',dart+'/bin/dart','language-server','--protocol=lsp','--suppress-analytics',*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=env,cwd=X,start_new_session=True)
relay=Relay(access,say)
def show(text): say(text); send('client',{'jsonrpc':'2.0','method':'window/showMessage','params':{'type':2,'message':'pubjail: '+text}})
def missing():
    if access.missing: show(f'this project uses folders outside it that package code may not read: {", ".join(access.missing[:5])}{" and more" if len(access.missing)>5 else ""}. To allow one, add its path to {base}/editor-folders.txt and restart the analysis server')
def outward():
    try:
        while (raw:=read(server.stdout)) is not None:
            with order: messages=relay.outward(raw)
            for m in messages: send(*m)
    except Exception as e: say(f'stopped the language server: {e}')
    try: code[0]=server.wait(5)
    except subprocess.TimeoutExpired: code[0]=1
    finish()
def inward(raw):
    with order: messages=relay.inward(raw)
    for m in messages: send(*m)
    if raw.get('method')=='initialized': missing()
threading.Thread(target=outward,daemon=True).start()
try:
    inward(first)
    while (raw:=read(client_in)) is not None: inward(raw)
    server.stdin.close(); code[0]=server.wait(5)
except Exception as e: say(f'stopped: {type(e).__name__}')
finish()
while True: time.sleep(1)
