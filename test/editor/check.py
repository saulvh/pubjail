import json,os,shutil,subprocess,sys,threading,time
sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from dummy import MAIN,allow,build,write
mode,form,work,flutter=sys.argv[1:5]; inject='inject' in sys.argv[5:]; plain=bool({'no-plugins','workspace','closed'}&set(sys.argv[5:]))
here=os.path.dirname(os.path.abspath(__file__)); root=os.path.dirname(os.path.dirname(here))
work=os.path.realpath(work); flutter=os.path.realpath(flutter); cache=os.path.expanduser('~/.pub-cache'); dart=flutter+'/bin/cache/dart-sdk/bin/dart'
project=work+'/app'; packages=work+'/pubcache'
listener,planted=build(work,flutter,form,mode,inject,cache+'/hosted/pub.dev')
if 'workspace' in sys.argv[5:] or 'closed' in sys.argv[5:]:
    space=work+'/space'; shutil.rmtree(space,ignore_errors=True); shutil.copytree(project,space+'/app',symlinks=True); project=space+'/app'; place=project+'/.dart_tool/package_config.json'; listed=json.load(open(place)); [p.update(rootUri='../app') for p in listed['packages'] if p['name']=='app']; listed['packages'].append({'name':'space','rootUri':'../','packageUri':'lib/','languageVersion':'3.10'}); os.remove(place)
    write(space+'/.dart_tool/package_config.json',json.dumps(listed)); write(space+'/pubspec.yaml','name: space\nenvironment:\n  sdk: ^3.10.0\nworkspace: [app]\n'); write(project+'/pubspec.yaml',open(project+'/pubspec.yaml').read()+'resolution: workspace\n')
    if 'workspace' in sys.argv[5:]: allow(work,'space/app','../../nosy','../pubspec.yaml')
pj=work+'/pj'; env={**os.environ,'PUBJAIL_HOME':pj}; tail=['--client-id=VS-Code','--client-version=3.150.0']+(['--no-plugins'] if plain else [])
shutil.rmtree(work+'/plain/state/.plugin_manager',ignore_errors=True)
for n in os.listdir(pj+'/editor') if os.path.isdir(pj+'/editor') else []: shutil.rmtree(f'{pj}/editor/{n}/box/state/.plugin_manager',ignore_errors=True)
if mode=='control':
    for d in ('home','tmp','state'): os.makedirs(f'{work}/plain/{d}',exist_ok=True)
    env={**os.environ,'HOME':work+'/plain/home','TMPDIR':work+'/plain/tmp/','ANALYZER_STATE_LOCATION_OVERRIDE':work+'/plain/state','PUB_CACHE':packages}
    command=[dart,'language-server','--protocol=lsp','--suppress-analytics',*tail]
else: command=[dart,root+'/lib/editor/server.dart','--lsp',*tail]
def reports():
    base=work+'/plain/tmp' if mode=='control' else None
    if base: return [f'{base}/nosy-{form}.json']
    return [f'{pj}/editor/{n}/box/tmp/nosy-{form}.json' for n in (os.listdir(pj+'/editor') if os.path.isdir(pj+'/editor') else [])]
for r in reports():
    if os.path.exists(r): os.remove(r)
began=time.monotonic(); log=open(work+f'/{mode}-{form}.err','w')
server=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,env=env,cwd='/')
answers={}; diagnostics={}; edits=[]; opened=[]; shown=[]; leaked=[]; registered=set(); busy=[None]; change=threading.Condition(); lock=threading.Lock(); number=[0]
def send(m):
    data=json.dumps({'jsonrpc':'2.0',**m}).encode()
    with lock: server.stdin.write(b'Content-Length: %d\r\n\r\n'%len(data)+data); server.stdin.flush()
def listen():
    while True:
        size=0
        while True:
            line=server.stdout.readline()
            if not line:
                with change: busy[0]='closed'; change.notify_all()
                return
            if line==b'\r\n': break
            if line.lower().startswith(b'content-length:'): size=int(line.split(b':')[1])
        if not size: continue
        data=server.stdout.read(size)
        if len(data)<size: continue
        m=json.loads(data); method=m.get('method')
        with change:
            if method is None: answers[m['id']]=(m,time.monotonic())
            elif method=='textDocument/publishDiagnostics': diagnostics[m['params']['uri']]=(m['params']['diagnostics'],time.monotonic())
            elif method=='workspace/applyEdit': edits.append(m['params']); send({'id':m['id'],'result':{'applied':True}})
            elif method=='workspace/configuration': leaked.extend(i.get('section') for i in m['params']['items'] if i.get('section')!='dart'); send({'id':m['id'],'result':[{'flutterWidgetPreview':'disabled'} if i.get('section')=='dart' else None for i in m['params']['items']]})
            elif method=='window/showMessage': shown.append(m['params']['message'])
            elif method=='window/showDocument': opened.append(m['params']); send({'id':m['id'],'result':{'success':True}})
            elif method=='client/registerCapability': registered.update(r['method'] for r in m['params']['registrations']); send({'id':m['id'],'result':None})
            elif 'id' in m: send({'id':m['id'],'result':None})
            change.notify_all()
threading.Thread(target=listen,daemon=True).start()
def wait(test,seconds):
    end=time.monotonic()+seconds
    with change:
        while not test():
            left=end-time.monotonic()
            if left<=0 or busy[0]=='closed' or not change.wait(left): 
                if not test(): return False
    return True
def ask(method,params,seconds=240):
    number[0]+=1; i=number[0]; start=time.monotonic(); send({'id':i,'method':method,'params':params})
    if not wait(lambda: i in answers,seconds): return None,None
    m,at=answers[i]; return m.get('result',m.get('error')),at-start
uri=lambda p:'file://'+p
main=uri(project+'/lib/main.dart'); out={}
result,_=ask('initialize',{'processId':os.getpid(),'rootUri':uri(project),'workspaceFolders':[{'uri':uri(project),'name':'app'}],'capabilities':{'workspace':{'applyEdit':True,'configuration':True,'didChangeWatchedFiles':{'dynamicRegistration':True},'workspaceEdit':{'documentChanges':True}},'window':{'workDoneProgress':True,'showDocument':{'support':True}},'textDocument':{**{n:{'dynamicRegistration':True} for n in ('synchronization','hover','signatureHelp','definition','references','formatting','rangeFormatting','onTypeFormatting','rename','foldingRange','inlayHint','documentLink','colorProvider','codeLens','callHierarchy','typeHierarchy')},'semanticTokens':{'dynamicRegistration':True,'requests':{'full':True},'tokenTypes':[],'tokenModifiers':[],'formats':['relative']},'completion':{'dynamicRegistration':True,'completionItem':{'snippetSupport':True}},'codeAction':{'dynamicRegistration':True,'codeActionLiteralSupport':{'codeActionKind':{'valueSet':['quickfix','refactor','source']}}}}},'initializationOptions':{}})
result=result if result and 'capabilities' in result else print(result)
out['initialize']=round(time.monotonic()-began,1) if result else 'FAILED'
if result:
    send({'method':'initialized','params':{}}); wait(lambda: mode=='control' or 'textDocument/didOpen' in registered,240); send({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'languageId':'dart','version':1,'text':MAIN}}})
    codes=lambda u: [str(d.get('code')) for d in diagnostics.get(u,([],0))[0]]
    wait(lambda: any('invalid_assignment' in c for c in codes(main)),240); out['own diagnostics after']=round(time.monotonic()-began,1); out['diagnostics']=codes(main)
    if not plain:
        wait(lambda: any(os.path.exists(r) for r in reports()),1) or [time.sleep(1) for _ in range(300) if not any(os.path.exists(r) for r in reports())]
        out['plugin ran after']=round(time.monotonic()-began,1)
    if form=='new' and not plain: wait(lambda: any('nosy_rule' in c for c in codes(main)),90); out['diagnostics with plugin']=codes(main)
    lines=MAIN.split('\n'); at=lambda text,extra=0: next({'line':i,'character':l.index(text)+extra} for i,l in enumerate(lines) if text in l)
    def complete(text,extra,name):
        r,t=ask('textDocument/completion',{'textDocument':{'uri':main},'position':at(text,extra)}); items=r.get('items',r) if isinstance(r,dict) else r or []
        labels=[i['label'] for i in items if isinstance(i,dict)]; out[f'completion {name}']=[len(labels),any(l.startswith(name) for l in labels),round((t or 0)*1000)]
    complete('.sorted',4,'sorted'); complete('Scaffold(',4,'Scaffold')
    out['completion median ms']=sorted(round(ask('textDocument/completion',{'textDocument':{'uri':main},'position':at('Scaffold(',4)})[1]*1000) for _ in range(15))[7]
    for text in ('sorted','Scaffold('):
        r,t=ask('textDocument/definition',{'textDocument':{'uri':main},'position':at(text,2)}); out['definition '+text]=[(x.get('uri') or x.get('targetUri')).split('/dev/')[-1] for x in r or [] if isinstance(x,dict)]
    r,t=ask('textDocument/hover',{'textDocument':{'uri':main},'position':at('Scaffold(',2)}); out['hover letters']=len(json.dumps(r))
    out['registered']=len(registered)
    r,t=ask('textDocument/codeAction',{'textDocument':{'uri':main},'range':{'start':at('Text('),'end':at('Text(')},'context':{'diagnostics':[]}}); out['code actions']=len(r or []); before=len(edits); r,t=ask('textDocument/rename',{'textDocument':{'uri':main},'position':at('class Home',7),'newName':'House'}); wait(lambda: 'newText' in json.dumps([r,edits[before:]]),10); out['rename edits']=json.dumps([r,edits[before:]]).count('newText')
    r,t=ask('textDocument/formatting',{'textDocument':{'uri':main},'options':{'tabSize':2,'insertSpaces':True}}); out['formatting edits']=len(r) if isinstance(r,list) else r
    r,t=ask('workspace/executeCommand',{'command':'dart.edit.organizeImports','arguments':[{'path':project+'/lib/main.dart'}]}); out['organize imports']=str(r)[:80]
    other=uri(project+'/lib/other.dart'); write(project+'/lib/other.dart',"const int other = 'x';\n"); out['sees outside change']=wait(lambda: bool(codes(other)),30); write(project+'/lib/other.dart','const int other = 1;\n')
    if inject: time.sleep(20)
    out['edits the editor got']=[json.dumps(e)[-120:] for e in edits]; out['messages']=shown; out['other settings asked']=leaked; out['pages opened']=len(opened)
    ask('shutdown',None,20); send({'method':'exit'})
try: out['exit code']=server.wait(20)
except subprocess.TimeoutExpired: server.terminate(); out['exit code']='stopped by the test'
for r in reports():
    if os.path.exists(r): out['attempts']=json.load(open(r))
left=out.get('attempts',{}).get('leave a process behind','')
if left.startswith('WORKED'):
    number=left.split()[1]; time.sleep(1); alive=subprocess.run(['/bin/ps','-o','command=','-p',number],capture_output=True,text=True).stdout; out['process left behind']='stay.dart' in alive
    if out['process left behind']: os.kill(int(number),9)
out['planted']=os.path.exists(planted)
for k,v in out.items(): print(f'  {k}: {json.dumps(v)}')
