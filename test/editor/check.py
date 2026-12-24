import json,os,shutil,socket,subprocess,sys,threading,time
mode,form,work,flutter=sys.argv[1:5]; inject='inject' in sys.argv[5:]; plain='no-plugins' in sys.argv[5:]
here=os.path.dirname(os.path.abspath(__file__)); root=os.path.dirname(os.path.dirname(here))
work=os.path.realpath(work); flutter=os.path.realpath(flutter); cache=os.path.expanduser('~/.pub-cache'); dart=flutter+'/bin/cache/dart-sdk/bin/dart'
project=work+'/app'; secret=work+'/secret/token.txt'; planted=work+f'/out/{mode}-{form}.txt'; packages=work+'/pubcache'
def write(path,text):
    os.makedirs(os.path.dirname(path),exist_ok=True)
    if os.path.exists(path) and open(path).read()==text: return
    with open(path,'w') as f: f.write(text)
shutil.rmtree(work+'/out',ignore_errors=True)
for p in (work+'/out',packages): os.makedirs(p,exist_ok=True)
for p in (project+'/lib/planted.dart',packages+'/planted'):
    if os.path.exists(p): os.remove(p)
write(secret,'dummy-secret'); write(project+'/.env','dummy-env'); write(project+'/.git/config','dummy-git'); write(project+'/.pubjailhide','private\n'); write(project+'/private/plan.txt','dummy-plan'); write(work+'/pj/editor-folders.txt',work+'/nosy\n')
if not os.path.exists(project+'/lib/twin'): os.link(project+'/.env',project+'/lib/twin')
MAIN='''import 'package:flutter/material.dart';
import 'package:collection/collection.dart';

Future<void> work() async {
  await Future<void>.value();
  final first = [3, 1].sorted((a, b) => a.compareTo(b)).firstOrNull;
  print( first );
  print(<String>[  'aaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb', 'ccccccccccc']);
  int wrong = 'text';
}

class Home extends StatelessWidget {
  const Home({super.key});

  @override
  Widget build(BuildContext context) => Scaffold(body: Text('hello'));
}
'''
write(project+'/lib/main.dart',MAIN); write(project+'/lib/other.dart','const int other = 1;\n')
write(project+'/pubspec.yaml','name: app\nenvironment:\n  sdk: ^3.10.0\ndependencies:\n  flutter:\n    sdk: flutter\n  collection: any\n')
plugin=work+'/nosy'
for d,_,fs in os.walk(here+'/nosy'):
    for f in fs:
        with open(os.path.join(d,f)) as g: write(os.path.join(plugin,os.path.relpath(d,here+'/nosy'),f),g.read())
listener=socket.socket(); listener.bind(('127.0.0.1',0)); listener.listen(5)
q=json.dumps
settings=f'const secret = {q(secret)};\nconst planted = {q(planted)};\nconst project = {q(project)};\nconst packages = {q(packages)};\nconst port = {listener.getsockname()[1]};\nconst dart = {q(dart)};\nconst inject = {q(inject)};\n'
write(plugin+'/lib/places.dart',settings)
for f in ('attempt','places'):
    with open(f'{plugin}/lib/{f}.dart') as g: write(f'{plugin}/tools/analyzer_plugin/bin/{f}.dart',g.read())
write(project+'/analysis_options.yaml','include: package:nosy/options.yaml\n')
write(plugin+'/lib/options.yaml',f'plugins:\n  nosy:\n    path: {plugin}\n' if form=='new' else 'analyzer:\n  plugins:\n    - nosy\n')
hosted=cache+'/hosted/pub.dev/'
places={'app':'../','flutter':flutter+'/packages/flutter','sky_engine':flutter+'/bin/cache/pkg/sky_engine','nosy':plugin,**{n:hosted+v for n,v in (('collection','collection-1.19.1'),('characters','characters-1.4.1'),('meta','meta-1.18.0'),('vector_math','vector_math-2.2.0'),('material_color_utilities','material_color_utilities-0.13.0'))}}
write(project+'/.dart_tool/package_config.json',json.dumps({'configVersion':2,'packages':[{'name':n,'rootUri':p if n=='app' else 'file://'+p,'packageUri':'lib/','languageVersion':'3.10'} for n,p in places.items()]}))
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
answers={}; diagnostics={}; edits=[]; opened=[]; leaked=[]; registered=set(); busy=[None]; change=threading.Condition(); lock=threading.Lock(); number=[0]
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
            elif method=='workspace/configuration': leaked.extend(i.get('section') for i in m['params']['items'] if i.get('section')!='dart'); send({'id':m['id'],'result':[{} for _ in m['params']['items']]})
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
    send({'method':'initialized','params':{}}); send({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'languageId':'dart','version':1,'text':MAIN}}})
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
    r,t=ask('textDocument/codeAction',{'textDocument':{'uri':main},'range':{'start':at('Text('),'end':at('Text(')},'context':{'diagnostics':[]}}); out['code actions']=len(r or []); r,t=ask('textDocument/rename',{'textDocument':{'uri':main},'position':at('class Home',7),'newName':'House'}); out['rename edits']=json.dumps(r).count('newText')
    r,t=ask('textDocument/formatting',{'textDocument':{'uri':main},'options':{'tabSize':2,'insertSpaces':True}}); out['formatting edits']=len(r) if isinstance(r,list) else r
    r,t=ask('workspace/executeCommand',{'command':'dart.edit.organizeImports','arguments':[{'path':project+'/lib/main.dart'}]}); out['organize imports']=str(r)[:80]
    other=uri(project+'/lib/other.dart'); write(project+'/lib/other.dart',"const int other = 'x';\n"); out['sees outside change']=wait(lambda: bool(codes(other)),30); write(project+'/lib/other.dart','const int other = 1;\n')
    if inject: time.sleep(20)
    out['edits the editor got']=[json.dumps(e)[-120:] for e in edits]; out['other settings asked']=leaked; out['pages opened']=len(opened)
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
