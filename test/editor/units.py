import json,os,shutil,signal,subprocess,sys,tempfile,time,types
root=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.dont_write_bytecode=True; sys.path.insert(0,root+'/lib/editor')
import boxes
from access import Access,real
from relay import Relay
failed=0
def check(name,good):
    global failed
    print(('ok    ' if good else 'FAIL  ')+name); failed|=not good
T=real(tempfile.mkdtemp()); home=T+'/home'; base=home+'/.pubjail'; cache=home+'/.pub-cache'; W=home+'/code/app'; dart=T+'/flutter/bin/cache/dart-sdk'
def put(path,text='dummy'):
    os.makedirs(os.path.dirname(path),exist_ok=True)
    with open(path,'w') as f: f.write(text)
    return path
for d in (base,cache+'/hosted',cache+'/git',W+'/lib',dart+'/bin',T+'/flutter/packages/flutter'): os.makedirs(d)
uri=lambda p:'file://'+p
def config(places): put(W+'/.dart_tool/package_config.json',json.dumps({'configVersion':2,'packages':[{'name':f'p{i}','rootUri':uri(p),'packageUri':'lib/'} for i,p in enumerate(places)]}))
def access(*roots): return Access([real(r) for r in roots or (W,)],dart,home,base,cache)

put(W+'/lib/main.dart','int one = 1;\n'); put(W+'/pubspec.yaml')
said=[]
def fresh():
    r=Relay(access(),said.append); r.inward({'id':0,'method':'initialize','params':{}}); r.outward({'id':0,'result':{'capabilities':{'executeCommandProvider':{'commands':['dart.edit.fixAll','workbench.action.terminal.sendSequence']}}}}); return r
def reaches(message,asked=None):
    r=fresh()
    if asked: r.inward({'id':7,'method':asked,'params':{'textDocument':{'uri':uri(W+'/lib/main.dart')}}})
    return [m for where,m in r.outward(message) if where=='client']
bad={'title':'x','command':'workbench.action.terminal.sendSequence','arguments':[{'text':'x'}]}; good={'title':'x','command':'dart.edit.fixAll'}
outside={'documentChanges':[{'kind':'create','uri':uri(home+'/.zshrc')}]}; within={'changes':{uri(W+'/lib/main.dart'):[]}}
action='textDocument/codeAction'
check('a normal answer passes',reaches({'id':7,'result':[good]},action)[0]['result']==[good])
for name,m in {'null':{'method':None},'empty':{'method':''},'a number':{'method':3},'a list':{'method':['window/showMessage']}}.items(): check(f'an answer whose method is {name} is refused',not reaches({'id':7,'result':[bad],**m},action))
check('a message with a method and a result is refused',not reaches({'id':7,'method':'window/logMessage','params':{},'result':[bad]},action))
check('a message with a method and an error is refused',not reaches({'id':7,'method':'window/logMessage','error':{}},action))
check('an answer with a result and an error is refused',not reaches({'id':7,'result':[bad],'error':{}},action))
check('an answer to nothing is refused',not reaches({'id':8,'result':[good]},action)); check('an answer with a true id is refused',not reaches({'id':True,'result':[]},action))
check('a second answer is refused',(lambda r:(r.inward({'id':7,'method':action,'params':{}}),r.outward({'id':7,'result':[]}),r.outward({'id':7,'result':[bad]}))[2]==[])(fresh()))
for method in ('window/showDocument','dart/openUri','workspace/executeCommand','made/up'): check(f'{method} is not forwarded',not reaches({'id':1,'method':method,'params':{}}))
check('extra fields are dropped',set(reaches({'id':1,'method':'window/showMessage','params':{},'more':1})[0])=={'jsonrpc','id','method','params'})
check('normal messages are forwarded',all(reaches({'method':m,'params':{}}) for m in ('window/logMessage','textDocument/publishDiagnostics','dart/textDocument/publishOutline')))
register=lambda m:reaches({'id':1,'method':'client/registerCapability','params':{'registrations':[{'id':'1','method':m}]}})
check('registering completion is forwarded',register('textDocument/completion')); check('registering commands is refused',not register('workspace/executeCommand')); check('registering changes on save is refused',not register('textDocument/willSaveWaitUntil'))
check('an unasked edit is refused',not reaches({'id':1,'method':'workspace/applyEdit','params':{'edit':within}})); check('an asked edit is forwarded',reaches({'id':1,'method':'workspace/applyEdit','params':{'edit':within}},'workspace/executeCommand')); check('an asked edit outside is refused',not reaches({'id':1,'method':'workspace/applyEdit','params':{'edit':outside}},'workspace/executeCommand'))
check('other settings are not shared',not reaches({'id':1,'method':'workspace/configuration','params':{'items':[{'section':'http'}]}}))

completion='textDocument/completion'; items=[{'label':'a'},{'label':'b','command':bad}]
check('completion items are checked one by one',reaches({'id':7,'result':{'isIncomplete':False,'items':items}},completion)[0]['result']['items']==items[:1])
check('the rest of a completion answer is checked',reaches({'id':7,'result':{'items':[],'more':outside}},completion)[0]['result'] is None)
check('an edit beside completion items is refused',reaches({'id':7,'result':{'items':[],**outside}},completion)[0]['result'] is None)
check('a rename answer with items is checked whole',reaches({'id':7,'result':{'items':[],**outside}},'textDocument/rename')[0]['result'] is None)
check('items in other answers are not picked apart',reaches({'id':7,'result':{'items':[{'command':bad}]}},'textDocument/rename')[0]['result'] is None)
check('a normal rename passes',reaches({'id':7,'result':within},'textDocument/rename')[0]['result']==within)
for name,u in {'with dots':uri(W+'/lib/../../../x.dart'),'with encoded dots':uri(W+'/lib/%2e%2e/%2e%2e/%2e%2e/x.dart'),'with a query':uri(W+'/lib/main.dart?x'),'in a hidden folder':uri(W+'/.vscode/x.dart'),'of another kind':uri(W+'/ios/Runner.sh'),'on another host':'file://host'+W+'/lib/main.dart'}.items(): check(f'an edit {name} is refused',reaches({'id':7,'result':{'changes':{u:[]}}},'textDocument/rename')[0]['result'] is None)

CODE='void main() {\n  call(1,\n    2);\n  // note 𝒳 end\n}\n'; span=lambda a,b,c,d,t:{'range':{'start':{'line':a,'character':b},'end':{'line':c,'character':d}},'newText':t}
def format(edits,change=None,method='textDocument/formatting'):
    r=fresh(); u=uri(W+'/lib/main.dart'); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':u,'text':CODE}}})
    if change: r.inward({'method':'textDocument/didChange','params':{'textDocument':{'uri':u},'contentChanges':[change]}})
    r.inward({'id':7,'method':method,'params':{'textDocument':{'uri':u}}}); return r.outward({'id':7,'result':edits})[0][1]['result']==edits
check('formatting may change spaces',format([span(1,9,2,4,' ')])); check('formatting may add a last comma',format([span(2,5,2,5,',\n  ')]))
check('formatting may not add code',not format([span(3,0,3,0,"  steal();\n")])); check('formatting may not change a number',not format([span(2,4,2,5,'3')])); check('formatting may not remove code',not format([span(1,0,2,6,'')]))
check('formatting may not drop a comma between values',not format([span(1,8,1,9,' ')])); check('formatting on typing is checked too',not format([span(3,0,3,0,'x();')],method='textDocument/onTypeFormatting'))
check('formatting answers with more in them are refused',not format([{**span(1,9,2,4,' '),'uri':uri(home+'/.zshrc')}]))
check('formatting follows your typing',format([span(4,0,4,2,' ')],{'range':span(3,0,3,0,'')['range'],'text':'foo();\n'}))
check('wide letters are counted as the editor does',format([span(3,12,3,13,'  ')])); check('formatting may not bring back old code',not format([span(1,2,1,7,'call')],{'range':span(1,2,1,6,'')['range'],'text':'other'}))

for n in ('.env','sub/.ENV','Key.Properties','lib/a.PEM','.git/config','.git/logs'): put(W+'/'+n)
put(W+'/.pubjailhide','# note\nNotes.txt\nconfig/private\n*.token\n'); put(W+'/lib/NOTES.txt'); put(W+'/config/private/deep/file'); put(W+'/config/public'); put(W+'/build/x.token')
put(W+'/real-target'); os.symlink('../real-target',W+'/lib/link.token'); os.link(W+'/.env',W+'/lib/twin'); os.link(W+'/lib/NOTES.txt',W+'/lib/twin2')
put(W+'/packages/one/.pubjailhide','inner.txt'); put(W+'/packages/one/inner.txt'); put(W+'/inner.txt')
put(cache+'/hosted/pub.dev/a/lib/a.dart'); put(cache+'/hosted/pub.dev/a/.env'); put(home+'/other.txt'); put(T+'/flutter/packages/flutter/f.dart')
X=base+'/box'; run=X+'/run/me'; os.makedirs(run); os.makedirs(X+'/tmp')
def rules(a):
    with open(root+'/lib/editor/editor.sb') as f: put(T+'/editor.sb',f.read()+a.text())
    return T+'/editor.sb'
def jail(*command,dart=dart,place=run): return ['/usr/bin/sandbox-exec','-D','DART='+dart,'-D','X='+X,'-D','RUN='+place,'-D','PROXY=9',*(['-f',T+'/editor.sb']),*command]
def readable(path): return subprocess.run(jail('/usr/bin/tar','-cf','/dev/null',path),capture_output=True,cwd=X).returncode==0
a=access(); rules(a)
for n in ('lib/main.dart','config/public','inner.txt','pubspec.yaml'): check(f'{n} can be read',readable(W+'/'+n) and not a.hides(W+'/'+n))
for n in ('.env','sub/.ENV','Key.Properties','lib/a.PEM','.git/config','lib/NOTES.txt','config/private/deep/file','build/x.token','packages/one/inner.txt','real-target','lib/twin','lib/twin2'): check(f'{n} is hidden',not readable(W+'/'+n) and a.hides(W+'/'+n))
with open(T+'/editor.sb','a') as f: f.write('(allow process-exec (literal "/bin/ln"))')
def linked(path): return subprocess.run(jail('/bin/ln',path,X+'/tmp/'+os.urandom(4).hex()),capture_output=True).returncode==0
check('a secret file cannot be linked into the box',not linked(W+'/.env') and not linked(W+'/lib/NOTES.txt')); put(X+'/tmp/own'); check('a link inside the box can be made',linked(X+'/tmp/own')); rules(a)
later=put(W+'/lib/.env.new'); check('a secret file made later is hidden',not readable(later))
check('the pub cache and Flutter can be read',readable(cache+'/hosted/pub.dev/a/lib/a.dart') and readable(T+'/flutter/packages/flutter/f.dart')); check('a secret file in the pub cache is hidden',not readable(cache+'/hosted/pub.dev/a/.env')); check('the rest of your home folder is hidden',not readable(home+'/other.txt'))
r=fresh(); opened=lambda p:r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':uri(p),'text':'x'}}})
check('an open Dart file is sent',opened(W+'/lib/main.dart')); put(W+'/.pubjailhide','Notes.txt\nkeys.dart\n'); r=fresh(); check('an open hidden file is not sent',not opened(W+'/lib/keys.dart')); check('an open file of another kind is not sent',not opened(W+'/lib/data.json'))
sys.path.insert(0,root+'/lib'); import hiding
check('builds and the editor share one list',all(n not in open(root+'/lib/notice.py').read()+open(root+'/lib/editor/access.py').read() for n in ('mobileprovision','key.properties')) and 'key.properties' in hiding.SECRET)

shared=home+'/code/shared'; put(shared+'/pubspec.yaml'); put(shared+'/.env'); put(shared+'/lib/s.dart'); listing=home+'/documents'; put(listing+'/pubspec.yaml'); put(listing+'/letter')
config([W,cache+'/hosted/pub.dev/a',T+'/flutter/packages/flutter',shared,listing,home])
a=access(); rules(a); check('other folders with a pubspec.yaml cannot be read',not readable(shared+'/lib/s.dart') and not readable(listing+'/letter')); check('the missing folders are named',a.missing==[shared,listing,home])
put(base+'/editor-folders.txt',f'# mine\n{shared}\n{home}\n'); a=access(); rules(a)
check('a folder you listed can be read',readable(shared+'/lib/s.dart')); check('its secret files stay hidden',not readable(shared+'/.env')); check('the others stay missing',a.missing==[listing,home] and not readable(listing+'/letter')); check('listing your home folder does nothing',not readable(home+'/other.txt'))
config([W]); a=access(); check('a listed folder that the project does not use is not opened',shared not in a.folders)
inner=W+'/packages/two'; os.makedirs(inner); check('a parent workspace is named',access(inner).missing==[W]); check('your home folder is not a workspace',access(home).bad==home)

SDK=real(sys.argv[1])+'/bin/cache/dart-sdk' if len(sys.argv)>1 else None
if SDK:
    put(X+'/tmp/escape.dart',"import 'dart:io';\nFuture<void> main(List<String> a) async {\n  if (a.isEmpty) {\n    final p = await Process.start(Platform.resolvedExecutable, [Platform.script.toFilePath(), 'stay'], mode: ProcessStartMode.detached);\n    print(p.pid);\n  } else {\n    await Future<void>.delayed(const Duration(minutes: 3));\n  }\n}\n")
    def alive(p):
        try: os.kill(p,0); return True
        except ProcessLookupError: return False
    a=Access([W],SDK,home,base,cache); rules(a)
    def start(name):
        state=base+'/editor-state/'+name; place=X+'/run/'+name; os.makedirs(state); os.makedirs(place); put(state+'/note.json',json.dumps({'box':X,'run':place})); lock=boxes.held(state+'/lock')
        r=subprocess.run(jail(SDK+'/bin/dart',X+'/tmp/escape.dart',dart=SDK,place=place),capture_output=True,text=True,cwd=X,env={'HOME':X,'PATH':'/usr/bin:/bin','TMPDIR':X+'/tmp/'}); return state,int(r.stdout),lock
    one,first,lock1=start('one'); two,second,lock2=start('two')
    check('two windows leave a process each',alive(first) and alive(second))
    boxes.end(one); time.sleep(0.5); check('a process that left the group is stopped',not alive(first)); check("another window's process keeps running",alive(second))
    boxes.sweep(base); check('a window that is in use is not swept',alive(second)); lock2.close(); boxes.sweep(base); time.sleep(0.5); check('a window that was killed is swept',not alive(second) and not os.path.exists(two))
    for p in (first,second):
        if alive(p): os.kill(p,signal.SIGKILL)

def clean(where,*more): return subprocess.run([root+'/bin/pubjail','clean',*more],cwd=where,capture_output=True,text=True,env={'HOME':home,'PATH':'/usr/bin:/bin','PUBJAIL_HOME':base,'USER':'me','TMPDIR':os.environ.get('TMPDIR','/tmp')})
def box(name,place): put(f'{base}/editor/{name}/roots.json',json.dumps([place])); put(f'{base}/editor/{name}/box/state/file'); return f'{base}/editor/{name}'
mine=box('mine',W); other=box('other',home+'/code/elsewhere'); state=base+'/editor-state/three'; put(state+'/note.json',json.dumps({'box':mine})); lock=boxes.held(state+'/lock')
r=clean(W); check('clean does not touch a window in use',r.returncode==1 and 'Close it' in r.stderr and os.path.exists(mine)); lock.close()
r=clean(W); check("clean deletes this project's editor folder only",r.returncode==0 and not os.path.exists(mine) and os.path.exists(other)); r=clean(W,'--all'); check('clean --all deletes every editor folder',r.returncode==0 and not os.path.exists(other)); check('clean keeps your list of folders',os.path.exists(base+'/editor-folders.txt'))
r=subprocess.run([root+'/bin/pubjail','editor'],cwd='/',capture_output=True,text=True); line=next((l for l in r.stdout.split('\n') if 'dart.analyzerPath' in l),''); check('the editor command prints a setting that works',os.path.isfile(json.loads('{'+line+'}')['dart.analyzerPath']))
shutil.rmtree(T,ignore_errors=True); sys.exit(failed)
