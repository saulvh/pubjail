import json,os,queue,select,signal,subprocess,sys,threading,time
SAID={'refused':'refused something from the analysis server','deaf':'stopped the analysis server: it does not read its messages','unclear':'stopped the analysis server: it sent something unclear','failed':'stopped after an error','leftover':'could not stop a leftover process of the analysis server','first':'the editor did not start with initialize','hidden':'could not use a .pubjailhide file or read a folder of this project, so it is not clear what to hide. A .pubjailhide must be a normal file, not a link','many':'there are too many lines in .pubjailhide files, or they have too many ** parts. Use fewer lines, such as one folder instead of each file in it','long':'the name of a folder of this project, or a line in a .pubjailhide file, is too long for the Mac sandbox','sandbox':'the Mac sandbox did not start, so no analysis runs. If your .pubjailhide files have many lines, use fewer, such as one folder instead of each file in it','own':'this project contains your own files, so it cannot be opened to package code','preview':'stopped: Flutter Widget Preview is not turned off in VS Code','prepare':'could not prepare the folder for the editor. Close VS Code and run: pubjail clean','proxy':'the download proxy did not start','watcher':'stopped: the watcher ended','kept':'could not clean up after an editor window that was closed. Close VS Code and run: pubjail clean'}
talk=os.dup(2); null=os.open('/dev/null',os.O_RDWR); os.dup2(null,2)
def say(name):
    try: os.write(talk,f'pubjail: {SAID[name]}\n'.encode())
    except OSError: pass
def leave(name): say(name); name=='first' or tell(name); sys.exit(1)
def tell(name):
    try: send('client',{'jsonrpc':'2.0','method':'window/showMessage','params':{'type':1,'message':'pubjail: '+SAID[name]}})
    except (OSError,ValueError): pass
def failed(*_): say('failed'); tell('failed')
sys.excepthook=failed
sys.dont_write_bytecode=True; here=os.path.dirname(os.path.abspath(__file__)); lib=os.path.dirname(here); sys.path.insert(0,here)
import boxes
from access import Access,named,real
from relay import Relay,strict
from shape import plainly
dart=real(sys.argv[1]); args=[a for a in sys.argv[2:] if a not in ('--lsp','language-server') and not a.startswith('--protocol')]
client_in=sys.stdin.buffer; client_out=sys.stdout.buffer; gate=threading.Lock(); inner=threading.Lock(); order=threading.Lock(); waiting=queue.Queue(); SLOW=60; FULL=1<<29; held=[0]
def read(stream,most=1<<28,parts=None):
    size=None
    while True:
        line=stream.readline(4096)
        if not line: return None
        if line in (b'\r\n',b'\n'): break
        name,_,value=line.partition(b':')
        if name.strip().lower()==b'content-length' and size is None: size=int(value)
        elif name.strip().lower()!=b'content-type': raise ValueError('text outside the protocol')
    if size is None or not 0<=size<=most: raise ValueError('no length')
    body=stream.read(size)
    return strict(body,parts) if len(body)==size else None
def send(where,message):
    if where=='stop': return halt()
    data=json.dumps(message,separators=(',',':'),allow_nan=False).encode(); data=b'Content-Length: %d\r\n\r\n'%len(data)+data
    if where=='client':
        with gate: client_out.write(data); client_out.flush()
        return
    with inner: held[0]+=len(data); full=held[0]>FULL
    if full: raise OverflowError
    waiting.put(data)
def feed():
    pipe=server.stdin.fileno(); os.set_blocking(pipe,False)
    try:
        while (data:=waiting.get()) is not None:
            rest=memoryview(data)
            while rest:
                if not select.select([],[pipe],[],SLOW)[1]: say('deaf'); return finish()
                try: rest=rest[os.write(pipe,rest):]
                except BlockingIOError: pass
            with inner: held[0]-=len(data)
        server.stdin.close()
    except OSError: pass
first=read(client_in)
if not first or first.get('method')!='initialize': leave('first')
params=first['params']; folders=[f['uri'] for f in params.get('workspaceFolders') or []] or [params['rootUri']]*bool(params.get('rootUri'))
home=real(os.path.expanduser('~')); base=os.environ.get('PUBJAIL_HOME') or f'{home}/.pubjail'; os.makedirs(base,exist_ok=True) if home else None; base=real(base); cache=real(os.environ.get('PUB_CACHE') or f'{home}/.pub-cache')
if not dart or not home or not base: leave('prepare')
names=[named(f.rstrip('/')) for f in folders if type(f) is str and f[:5].lower()=='file:']
if None in names: leave('own')
access=Access(names,dart,home,base,cache)
if access.unclear=='many': leave('many')
if access.unclear=='long': leave('long')
if access.unclear: leave('hidden')
if access.bad: leave('own')
box=base+'/editor/'+boxes.key(access.roots); X=box+'/box'; name=f'{os.getpid()}-{os.urandom(4).hex()}'; run=X+'/run/'+name; own=base+'/editor-state/'+name
with boxes.Gate(base):
    if boxes.sweep(base): say('kept')
    os.makedirs(own); lock=boxes.held(own+'/lock')
    try: boxes.prepare(X); boxes.keep(own,{'box':box,'run':run}); os.makedirs(run)
    except OSError: leave('prepare')
    with open(box+'/roots.json','w') as f: json.dump(access.roots,f)
with open(here+'/editor.sb') as f: rules=f.read()+access.text()
with open(own+'/editor.sb','w') as f: f.write(rules)
watcher=subprocess.Popen(['/usr/bin/python3','-I',here+'/watch.py',own,str(os.getpid())],stderr=subprocess.DEVNULL,start_new_session=True)
server=proxy=None; code=[None]; ending=threading.Lock()
def finish(*_):
    if not ending.acquire(blocking=False): return
    for p in (server,proxy):
        try: p and os.killpg(p.pid,signal.SIGKILL)
        except (ProcessLookupError,PermissionError): pass
    if not boxes.end(own): say('leftover')
    os._exit(0 if code[0]==0 else 1)
def halt():
    try: os.killpg(server.pid,signal.SIGKILL)
    except (ProcessLookupError,PermissionError): pass
    if not boxes.stop(run): say('leftover')
for n in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP): signal.signal(n,finish)
proxy=subprocess.Popen(['/usr/bin/python3','-I',here+'/pub.py',own+'/port'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
boxes.keep(own,{'box':box,'run':run,'proxy':proxy.pid})
for _ in range(300):
    if os.path.exists(own+'/port'): break
    time.sleep(0.1)
else: say('proxy'); code[0]=1; finish()
with open(own+'/port') as f: port=f.read()
site=f'http://127.0.0.1:{port}'
env={'HOME':X+'/home','TMPDIR':X+'/tmp/','PATH':dart+'/bin:/usr/bin:/bin','LANG':'en_US.UTF-8','ANALYZER_STATE_LOCATION_OVERRIDE':X+'/state','PUB_CACHE':X+'/pub','CI':'true','PUB_HOSTED_URL':'http://pub.pubjail.invalid','https_proxy':site,'http_proxy':site,'HTTPS_PROXY':site,'HTTP_PROXY':site,'NO_PROXY':''}
server=subprocess.Popen(['/usr/bin/sandbox-exec','-D','DART='+dart,'-D','X='+X,'-D','RUN='+run,'-D','PROXY='+port,'-f',own+'/editor.sb',dart+'/bin/dart','language-server','--protocol=lsp','--suppress-analytics',*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,cwd=X,start_new_session=True)
relay=Relay(access,say)
told=[0]; begun=[False]
def missing():
    if len(access.missing)==told[0]: return
    told[0]=len(access.missing)
    for text in access.advice()[:5]: send('client',{'jsonrpc':'2.0','method':'window/showMessage','params':{'type':2,'message':plainly('pubjail: '+text)}})
def outward():
    heard=False
    try:
        while (raw:=read(server.stdout,1<<25,1000000)) is not None:
            heard=True
            with order: messages=relay.outward(raw)
            for m in messages: send(*m)
    except Exception: relay.stopped or say('unclear')
    if relay.stopped: return
    try: code[0]=server.wait(5)
    except subprocess.TimeoutExpired: code[0]=1
    if not heard and code[0]==65: say('sandbox'); tell('sandbox')
    finish()
def inward(raw):
    with order: messages=relay.inward(raw)
    for m in messages: send(*m)
    begun[0]=begun[0] or any(where=='server' and m.get('method')=='initialized' for where,m in messages)
    if begun[0]: missing()
    if relay.stopped and raw.get('method')=='exit': code[0]=0; finish()
def guarded():
    watcher.wait(); say('watcher'); finish()
for work in (feed,outward,guarded): threading.Thread(target=work,daemon=True).start()
try:
    inward(first)
    while (raw:=read(client_in)) is not None: inward(raw)
    waiting.put(None); code[0]=server.wait(5)
except Exception: say('failed')
finish()
while True: time.sleep(1)
