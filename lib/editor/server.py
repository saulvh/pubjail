import hashlib,json,os,re,signal,subprocess,sys,threading,time,urllib.parse
here=os.path.dirname(os.path.abspath(__file__)); lib=os.path.dirname(here)
dart=os.path.realpath(sys.argv[1]); args=[a for a in sys.argv[2:] if a not in ('--lsp','language-server')]
client_in=sys.stdin.buffer; client_out=sys.stdout.buffer; gate=threading.Lock()
COMMANDS={'dart.goToLocation'}
SECRET=r'/(\.git|\.ssh|\.aws|\.env|\.env\.[^/]*|\.netrc|\.npmrc|key\.properties|id_rsa|id_ed25519|[^/]*\.(jks|keystore|p12|p8|pem|mobileprovision))(/|$)'
def say(text): sys.stderr.write('pubjail: '+ascii(text)[1:-1]+'\n'); sys.stderr.flush()
def read(stream):
    size=None
    while True:
        line=stream.readline(4096)
        if not line: return None
        if line in (b'\r\n',b'\n'): break
        name,_,value=line.partition(b':')
        if name.strip().lower()==b'content-length': size=int(value)
        elif name.strip().lower()!=b'content-type': raise ValueError('text outside the protocol')
    if size is None or not 0<=size<=1<<28: raise ValueError('no length')
    body=stream.read(size)
    if len(body)<size: return None
    return json.loads(body)
def send(stream,message,lock):
    data=json.dumps(message,separators=(',',':')).encode()
    with lock: stream.write(b'Content-Length: %d\r\n\r\n'%len(data)+data); stream.flush()
def local(uri):
    parts=urllib.parse.urlsplit(uri)
    if parts.scheme!='file' or parts.netloc not in ('','localhost'): return None
    return os.path.realpath(urllib.parse.unquote(parts.path))
def inside(path,places): return any(path==p or path.startswith(p.rstrip('/')+'/') for p in places)
home=os.path.realpath(os.path.expanduser('~'))
def safe(place): return place!='/' and os.path.isdir(place) and not inside(home,[place])
first=read(client_in)
if not first or first.get('method')!='initialize': sys.exit('pubjail: the editor did not start with initialize')
params=first['params']; folders=[f['uri'] for f in params.get('workspaceFolders') or []] or [params[k] for k in ('rootUri',) if params.get(k)]
roots=sorted({p for p in map(local,folders) if p})
bad=[r for r in roots if not safe(r)]
if bad: sys.exit(f'pubjail: {bad[0]} contains your own files, so it cannot be opened to package code')
cache=os.path.realpath(os.environ.get('PUB_CACHE') or home+'/.pub-cache')
def configs():
    for root in roots:
        d=root
        while d not in ('/',home):
            yield d+'/.dart_tool/package_config.json'; d=os.path.dirname(d)
        for d,ds,_ in os.walk(root):
            ds[:]=[n for n in ds if n not in ('.git','build','node_modules','Pods','.symlinks','ephemeral') and d[len(root):].count('/')<4]
            if d.endswith('/.dart_tool'): yield d+'/package_config.json'; ds[:]=[]
readable={r for r in roots}; literal=set()
for config in configs():
    try:
        with open(config) as f: packages=json.load(f)['packages']
        base='file://'+urllib.parse.quote(os.path.dirname(config))+'/'
        places=[local(urllib.parse.urljoin(base,p['rootUri'])) for p in packages]
    except (OSError,ValueError,KeyError,TypeError): continue
    top=os.path.dirname(os.path.dirname(config)); literal|={config,top+'/pubspec.yaml',top+'/pubspec.lock',top+'/analysis_options.yaml',os.path.dirname(config)+'/package_graph.json'}
    for p in places:
        if p and not inside(p,[cache]) and safe(p) and os.path.isfile(p+'/pubspec.yaml'): readable.add(p)
flutter=os.path.dirname(os.path.dirname(os.path.dirname(dart)))
if not os.path.isdir(flutter+'/packages/flutter'): flutter=dart
base=os.path.realpath(os.environ.get('PUBJAIL_HOME') or home+'/.pubjail'); X=base+'/editor/'+hashlib.sha256('\n'.join(roots).encode()).hexdigest()[:16]
for d in ('home','tmp','state','pub'): os.makedirs(f'{X}/{d}',exist_ok=True)
own=f'{base}/editor-state/{os.getpid()}'; os.makedirs(own)
quote=lambda p:'"'+p.replace('\\','\\\\').replace('"','\\"')+'"'
with open(here+'/editor.sb') as f: rules=f.read()
rules+=''.join(f'(allow file-read* (subpath {quote(p)}))\n' for p in sorted(readable)+[cache+'/hosted',cache+'/git'])
rules+=''.join(f'(allow file-read* (literal {quote(p)}))\n' for p in sorted(literal))
rules+=''.join(f'(deny file-read-data (with no-report) (require-all (subpath {quote(p)}) (regex #"{SECRET}")))\n' for p in sorted(readable))
with open(own+'/editor.sb','w') as f: f.write(rules)
proxy=subprocess.Popen(['/usr/bin/python3','-I',lib+'/proxy.py',here+'/allow.txt',here+'/allow.txt',own+'/proxy.log',own+'/port',own+'/store'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,start_new_session=True)
for _ in range(300):
    if os.path.exists(own+'/port'): break
    time.sleep(0.1)
with open(own+'/port') as f: port=f.read()
site=f'http://127.0.0.1:{port}'
env={'HOME':X+'/home','TMPDIR':X+'/tmp/','PATH':dart+'/bin:/usr/bin:/bin','LANG':'en_US.UTF-8','ANALYZER_STATE_LOCATION_OVERRIDE':X+'/state','PUB_CACHE':X+'/pub','CI':'true','https_proxy':site,'http_proxy':site,'HTTPS_PROXY':site,'HTTP_PROXY':site,'NO_PROXY':''}
command=['/usr/bin/sandbox-exec','-D','DART='+dart,'-D','FLUTTER='+flutter,'-D','X='+X,'-D','PROXY='+port,'-f',own+'/editor.sb',dart+'/bin/dart','language-server','--protocol=lsp','--suppress-analytics',*[a for a in args if not a.startswith('--protocol')]]
server=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=env,cwd=X,start_new_session=True)
inner=threading.Lock(); asked={}; code=[None]
def finish(*_):
    for p in (server,proxy):
        try: os.killpg(p.pid,signal.SIGKILL)
        except (ProcessLookupError,PermissionError): pass
    subprocess.run(['/bin/rm','-rf',own])
    os._exit(code[0] if code[0] is not None else 143)
for n in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP): signal.signal(n,finish)
def editable(uri):
    path=local(uri) if isinstance(uri,str) else None
    if not path: return False
    root=next((r for r in roots if inside(path,[r])),None)
    return bool(root) and not any(p.startswith('.') for p in path[len(root):].split('/')) and path.endswith(('.dart','/pubspec.yaml','/analysis_options.yaml'))
def problem(value):
    if isinstance(value,list): return next((p for p in map(problem,value) if p),None)
    if not isinstance(value,dict): return None
    if isinstance(value.get('changes'),dict):
        for uri in value['changes']:
            if not editable(uri): return f'an edit to {uri}'
    if isinstance(value.get('documentChanges'),list):
        for change in value['documentChanges']:
            if not isinstance(change,dict): return 'an unclear edit'
            for uri in [change[k] for k in ('uri','oldUri','newUri') if k in change]+([change['textDocument'].get('uri')] if isinstance(change.get('textDocument'),dict) else []):
                if not editable(uri): return f'an edit to {uri}'
    name=value.get('command')
    if isinstance(name,str) and name not in COMMANDS: return f'the editor command {name}'
    return next((p for p in map(problem,value.values()) if p),None)
def trim(value):
    if isinstance(value,dict) and isinstance(value.get('items'),list): return {**value,'items':trim(value['items'])}
    if not isinstance(value,list):
        if why:=problem(value): say(f'refused {why}'); return None
        return value
    kept=[]
    for item in value:
        if why:=problem(item): say(f'refused {why}')
        else: kept.append(item)
    return kept
def answer(message,result): send(server.stdin,{'jsonrpc':'2.0','id':message['id'],'result':result},inner)
def outward():
    try:
        while (message:=read(server.stdout)) is not None:
            if not isinstance(message,dict): raise ValueError('not a message')
            method=message.get('method')
            if method is None:
                kind=asked.pop(json.dumps(message.get('id')),None)
                if kind is None: say('dropped an answer to nothing'); continue
                if kind=='initialize': COMMANDS.update(message['result']['capabilities'].get('executeCommandProvider',{}).get('commands',[]))
                elif 'result' in message: message={**message,'result':trim(message['result'])}
            elif method=='workspace/applyEdit':
                why=problem(message.get('params')) or (None if 'workspace/executeCommand' in asked.values() else 'an edit that you did not ask for')
                if why: say(f'refused {why}'); answer(message,{'applied':False}); continue
            elif method in ('window/showDocument','dart/openUri'):
                say(f'refused to open {message.get("params")}')
                if 'id' in message: answer(message,{'success':False})
                continue
            elif method=='workspace/configuration':
                items=message['params']['items']
                if any(i.get('section')!='dart' for i in items): say('refused to share other editor settings'); answer(message,[None]*len(items)); continue
            send(client_out,message,gate)
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e: say(f'stopped the language server: {e}')
    try: code[0]=server.wait(5)
    except subprocess.TimeoutExpired: code[0]=1
    finish()
threading.Thread(target=outward,daemon=True).start()
def inward(message):
    if 'method' in message and 'id' in message:
        if message['method']=='dart/connectToDtd':
            send(client_out,{'jsonrpc':'2.0','id':message['id'],'error':{'code':-32601,'message':'pubjail does not connect package code to the Dart Tooling Daemon'}},gate); return
        asked[json.dumps(message['id'])]=message['method']
    if message.get('method')=='workspace/didChangeWorkspaceFolders':
        added=[local(f['uri']) for f in message['params']['event'].get('added',[])]
        if any(not p or not inside(p,readable) for p in added): send(client_out,{'jsonrpc':'2.0','method':'window/showMessage','params':{'type':2,'message':'pubjail: restart the analysis server to read the folder you added'}},gate)
    send(server.stdin,message,inner)
try:
    inward(first)
    while (message:=read(client_in)) is not None: inward(message)
    server.stdin.close(); code[0]=server.wait(5)
except (subprocess.TimeoutExpired,BrokenPipeError,OSError,ValueError): pass
finish()
