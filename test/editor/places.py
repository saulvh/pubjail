import os,sys
sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
OUTLINE={'element':{'name':'a','kind':'CLASS'},'range':HERE,'codeRange':HERE}
DART={'language':'dart','scheme':'file'}
def registered(m,options): return [r for x in reaches({'id':1,'method':'client/registerCapability','params':{'registrations':[{'id':'1','method':m,'registerOptions':options}]}}) for r in x['params']['registrations']]
def replied(r,question,**reply): number=r.outward(question)[0][1]['id']; return r.inward({'id':number,**reply})
apply=lambda e,**more:{'id':1,'method':'workspace/applyEdit','params':{'edit':e,**more}}
def direct(name,given,r=None,number=5): r=r or fresh(); return r,r.inward({'id':number,'method':'workspace/executeCommand','params':{'command':name,'arguments':given}})[0][1].get('params',{}).get('arguments')
def offered(r,name,given,file=main): r.inward({'id':4,'method':action,'params':{'textDocument':{'uri':file}}}); return r.outward({'id':4,'result':[{'title':'t','command':name,'arguments':given}]})[0][1]['result'][0]['arguments']
def run(name,*given,r=None,number=5,file=main): r=r or fresh(); return direct(name,offered(r,name,list(given),file),r,number)[0]
perform=run
MINE={'path':W+'/lib/main.dart'}
asks=lambda out:bool(out) and all('annotationId' in e for c in out['documentChanges'] for e in c.get('edits',[c])) and all(a['needsConfirmation'] is True for a in out['changeAnnotations'].values())
sent=lambda r,e,**more:(lambda m:m[0]['params'] if m else None)(reaches(apply(e,**more),r=r))
def held(name,given,asked_first=main,shown=other):
    r=fresh(); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':other,'text':open(W+'/lib/other.dart').read()}}})
    for i,file in ((20,asked_first),(21,shown)): r.inward({'id':i,'method':action,'params':{'textDocument':{'uri':file}}})
    value=[{'title':'t','command':name,'arguments':given}]; g=r.outward({'id':21,'result':value})[0][1]['result'][0]['arguments']; r.outward({'id':20,'result':value}); direct(name,g,r); return sent(r,inside(main))
fix=lambda e,kind='quickfix':answer(action,[{'title':'a','kind':kind,'edit':e}])
def renaming(e,new='uno',where={'line':0,'character':5},r=None): r=r or fresh(); begin(r,new,where); out=r.outward({'id':7,'result':e}); return r.inward({'id':out[0][1]['id'],'result':[False,{}]}) if out[0][1].get('method')=='workspace/configuration' else out
def begin(r,new='uno',where={'line':0,'character':5}): r.inward({'id':7,'method':'textDocument/rename','params':{'textDocument':{'uri':main},'position':where,'newName':new}})
def rename(*given,**more): out=renaming(*given,**more); return out[1][1]['params']['edit'] if len(out)>1 else out[0][1]['result']
both={'changes':{main:[{'range':at(0,4,0,7),'newText':'uno'},{'range':at(1,10,1,13),'newText':'uno'}],other:[{'range':at(0,12,0,15),'newText':'uno'}]}}
def looked(r=None,e=both): r=r or fresh(); begin(r); return r,r.outward({'id':7,'result':e})
put_in=lambda n,**more:{'label':n,'insertText':n,'insertTextFormat':1,**more}
from relay import strict
def parsed(t):
    try: return strict(t)
    except ValueError: return 'refused'
CODE='void main() {\n  call(1,\n    2);\n  // note 𝒳 end\n}\n'
def format(edits,change=None,method='textDocument/formatting',text=CODE):
    r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':text}}})
    if change: r.inward({'method':'textDocument/didChange','params':{'textDocument':{'uri':main},'contentChanges':[change]}})
    return answer(method,edits,r=r)==edits
def rows(text): return [0,*(m.end() for m in re.finditer(r'\r\n|\n|\r',text))]
def shown(text,edits):
    wide=lambda t:t.encode('utf-16-le','surrogatepass'); whole=wide(text); begin=[len(wide(text[:i]))//2 for i in rows(text)]; size=[len(wide(re.split(r'\r\n|\n|\r',text)[i])) for i in range(len(begin))]
    def spot(p): return len(whole) if p['line']>=len(begin) else 2*begin[p['line']]+min(2*p['character'],size[p['line']])
    place=lambda e:tuple(e['range'][k][n] for k in ('start','end') for n in ('line','character')); out=b''; at=0
    for e in sorted(edits,key=place):
        a,b=spot(e['range']['start']),spot(e['range']['end'])
        if a<at: return None
        out+=whole[at:a]+wide(e['newText']); at=b
    return (out+whole[at:]).decode('utf-16-le','surrogatepass')
GUARD='bool guard(bool admin, bool b) => b && !admin;\n// x\n'
def handed(edits,text=GUARD,method='textDocument/formatting',file=main,asked=None):
    r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':file,'text':text}}}); return answer(method,edits,r=r,file=file,**({'range':asked or at(0,0,1,0)} if 'range' in method else {}))
import relay
def direct_format(text,edits,asked=None):
    try: return relay.formatted(text,edits,asked)
    except relay.Refused: return None
import random
dice=random.Random(7)
def pieces(source,lo,hi):
    out=[]; where=lo
    while where<hi and dice.random()<0.8:
        a=dice.randrange(where,hi+1); b=min(hi,a+dice.choice((0,0,1,1,2,3))); out.append((a,b,dice.choice(('','',' ','  ','\n',',',',\n','\n ',source[a:b],source[a:b].strip())))); where=b+1
    return out
def spot(source,at): head=source[:at]; return {'line':head.count('\n'),'character':len(head)-head.rfind('\n')-1}
said_in=lambda v:answer(hover,{'contents':v})['contents']
markdown=lambda t:{'kind':'markdown','value':t}
docs=lambda t:answer(completion,[{'label':'a','documentation':t}])[0].get('documentation')
places={'hover':lambda t:json.dumps(said_in(markdown(t))),'plain hover':lambda t:json.dumps(said_in([t])),'completion':lambda t:json.dumps(docs(markdown(t))),'a label':lambda t:json.dumps(answer('textDocument/inlayHint',[{'position':HERE['start'],'label':'a','tooltip':markdown(t)}])),'signature':lambda t:json.dumps(answer('textDocument/signatureHelp',{'signatures':[{'label':'a','documentation':markdown(t)}]}))}
opening={'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':MAIN}}}
def started(*roots): r=Relay(access(*roots),said.append,lambda:clock[0]); r.inward({'id':0,'method':'initialize','params':{}}); r.outward({'id':0,'result':{'capabilities':{}}}); return r,r.inward({'method':'initialized','params':{}})
def asked_of(out): return next((m for w,m in out if w=='client' and m.get('method')=='workspace/configuration'),None)
def finished(out): return [w for w,_ in out][-1:]==['stop'] and any(m and m.get('method')=='window/showMessage' and m['params']['type']==1 and 'dart.flutterWidgetPreview' in m['params']['message'] for _,m in out) and not any(w=='server' for w,_ in out)
def over(r): return r.inward(opening)==[] and r.inward({'id':6,'method':hover,'params':{'textDocument':{'uri':main},'position':HERE['start']}})==[('client',{'jsonrpc':'2.0','id':6,'result':None})] and r.outward({'method':'window/logMessage','params':{'type':1,'message':'x'}})==[]
def hello(result):
    r=Relay(access(),said.append); r.inward({'id':0,'method':'initialize','params':{}}); return r,r.outward({'id':0,'result':result})[0][1]['result']
for n in ('.env','sub/.ENV','Key.Properties','lib/a.PEM','.git/config','.git/logs'): put(W+'/'+n)
put(W+'/.pubjailhide','# note\nNotes.txt\nconfig/private\n*.token\n')
put(W+'/lib/NOTES.txt')
put(W+'/config/private/deep/file')
put(W+'/config/public')
put(W+'/build/x.token')
put(W+'/real-target')
os.symlink('../real-target',W+'/lib/link.token')
os.link(W+'/.env',W+'/lib/twin')
os.link(W+'/lib/NOTES.txt',W+'/lib/twin2')
put(W+'/packages/one/.pubjailhide','inner.txt')
put(W+'/packages/one/inner.txt')
put(W+'/inner.txt')
put(cache+'/hosted/pub.dev/a/lib/a.dart')
put(cache+'/hosted/pub.dev/a/.env')
put(home+'/other.txt')
put(T+'/flutter/packages/flutter/f.dart')
X=base+'/box'
run=X+'/run/me'
os.makedirs(run)
os.makedirs(X+'/tmp')
def rules(a):
    with open(root+'/lib/editor/editor.sb') as f: put(T+'/editor.sb',f.read()+a.text())
    return T+'/editor.sb'
def jail(*command,dart=dart,place=run): return ['/usr/bin/sandbox-exec','-D','DART='+dart,'-D','X='+X,'-D','RUN='+place,'-D','PROXY=9',*(['-f',T+'/editor.sb']),*command]
def readable(path): return subprocess.run(jail('/usr/bin/tar','-cf','/dev/null',path),capture_output=True,cwd=X).returncode==0
a=access()
rules(a)
with open(T+'/editor.sb','a') as f: f.write('(allow process-exec file-test-existence (literal "/bin/ln"))')
got=lambda *c:subprocess.run(jail(*c),capture_output=True,text=True).stdout.split('\n')[:-1]
for n,more in (('map',[]),('lock',[]),('facts',['-framework','IOKit','-framework','CoreFoundation'])): subprocess.run(['/usr/bin/xcrun','clang',*more,'-o',dart+'/bin/'+n,f'{root}/test/editor/{n}.c'],check=True)
SCRIPT='#!/bin/sh\nTOKEN=dummy\n'
put(W+'/lib/open.sh',SCRIPT)
put(home+'/tool.sh',SCRIPT)
put(W+'/lib/tool.token',SCRIPT)
put(W+'/.env',SCRIPT)
put(X+'/tmp/own.sh',SCRIPT)
STARTED=[W+'/lib/open.sh',X+'/tmp/own.sh',home+'/tool.sh',W+'/lib/tool.token',W+'/.env']
[os.chmod(p,0o755) for p in STARTED]
STARTED+=['/System/Volumes/Data'+p for p in STARTED]
OWN=put(X+'/tmp/owned')
locks=lambda *before:dict(l.split(' ') for l in subprocess.run([*before,dart+'/bin/lock',W+'/lib/open.sh',OWN],capture_output=True,text=True).stdout.split('\n') if l)
free=locks()
kept=locks(*jail())
put(W+'/lib/open.sh',SCRIPT)
os.chmod(W+'/lib/open.sh',0o755)
def linked(path): return subprocess.run(jail('/bin/ln',path,X+'/tmp/'+os.urandom(4).hex()),capture_output=True).returncode==0
put(X+'/tmp/own')
rules(a)
later=put(W+'/lib/.env.new')
subprocess.run(['/usr/bin/xcrun','clang','-o',dart+'/bin/clone',root+'/test/editor/clone.c'],check=True)
closed=W+'/closed'
put(closed+'/.env')
put(closed+'/seen.dart')
far=home+'/closed'
shutil.copytree(closed,far)
own_folder=X+'/tmp/closed'
shutil.copytree(closed,own_folder)
for p in (closed,far,own_folder): [subprocess.run(['/usr/bin/xattr','-w',n,'dummy',p+'/'+f],check=True) for n in ('user.dummy','com.apple.ResourceFork') for f in ('.env','seen.dart')]
def cloned(place,jailed=True): out=X+'/tmp/'+os.urandom(4).hex(); os.makedirs(out); r=subprocess.run([*(jail() if jailed else []),dart+'/bin/clone',place,out],capture_output=True,text=True); return dict(l.split(' ') for l in r.stdout.split('\n') if l),sorted(n for n in os.listdir(out) if os.path.exists(f'{out}/{n}/.env'))
WAYS=['at','event','nofollow','open','path']
free,kept_free=cloned(closed,False)
got,copies=cloned(own_folder)
shutil.rmtree(closed)
shutil.rmtree(far)
r=fresh()
opened=lambda p:r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':uri(p),'text':'x'}}})
put(W+'/.pubjailhide','Notes.txt\nkeys.dart\n')
r=fresh()
sys.path.insert(0,root+'/lib')
import hiding
LIB=put(cache+'/hosted/pub.dev/a/lib/a.dart','class A {}')
SDKFILE=put(T+'/flutter/packages/flutter/f.dart','class F {}')
CORE=put(dart+'/lib/core/list.dart','class L {}')
GIT=put(cache+'/git/dep-1/lib/g.dart','class G {}')
NEAR=put(home+'/code/near/lib/n.dart','class N {}')
FAR=put(home+'/code/client/lib/secret.dart','const k = 1;')
TOKEN=put(home+'/.ssh/id_dummy','KEY')
permit(home+'/code/near')
config([W,home+'/code/near',cache+'/hosted/pub.dev/a',cache+'/git/dep-1'])
BOX=base+'/editor/k/box/tmp'
PLAIN=put(BOX+'/plain.dart','class P {}')
for n,to in (('key',TOKEN),('own',W+'/lib/main.dart'),('far',FAR)): os.symlink(to,f'{BOX}/{n}.dart')
os.symlink(W+'/lib',BOX+'/folder')
os.symlink(BOX,home+'/code/way')
os.symlink(W+'/lib/other.dart',W+'/lib/alias.dart')
os.symlink(FAR,W+'/lib/leads-out.dart')
os.symlink(W,home+'/code/short')
CLOSED={'a file of another project':FAR,'a file in the box':PLAIN,'a link in the box to a key':BOX+'/key.dart','a link in the box to the project':BOX+'/own.dart','a folder link in the box to the project':BOX+'/folder/main.dart','a link to the box':home+'/code/way/plain.dart','a link through the box to the project':home+'/code/way/own.dart','a link in the project that leads out':W+'/lib/leads-out.dart','the box by another path':'/System/Volumes/Data'+BOX+'/own.dart','a new file elsewhere':home+'/code/client/lib/new.dart','a link in the project':W+'/lib/alias.dart','the project by a link':home+'/code/short/lib/main.dart','the project in other letters':home+'/code/APP/lib/main.dart','a file in other letters':W+'/lib/MAIN.dart','the project by /System/Volumes':'/System/Volumes/Data'+W+'/lib/main.dart','the project by its number':'/.vol/%d/%d/lib/main.dart'%number_of(os.stat(W)),'a file by its number':'/.vol/%d/%d'%number_of(os.stat(W+'/lib/main.dart'))}
OPENED={'the project':W+'/lib/main.dart','a package':LIB,'a git package':GIT,'Flutter':SDKFILE,'the Dart SDK':CORE,'a folder on your list':NEAR}
ITEM_AT=lambda u:{'name':'a','kind':5,'uri':u,'range':HERE,'selectionRange':HERE}
def passed(method,p,**more):
    r=fresh(False); method in ('textDocument/didChange','textDocument/didSave','textDocument/didClose') and r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':uri(p),'text':'x'}}}); return any(w=='server' for w,_ in r.inward({'id':9,'method':method,'params':{'textDocument':{'uri':uri(p),'text':'x'},'contentChanges':[{'text':'x'}],'text':'x',**more}}))
r=fresh()
m=r.inward({'method':'workspace/didChangeWorkspaceFolders','params':{'event':{'added':[{'uri':uri(home+'/code/client'),'name':'c'}],'removed':[]}}})
r=fresh()
m=r.inward({'id':9,'method':'textDocument/codeAction','params':{'textDocument':{'uri':main},'context':{'diagnostics':[{'message':'a','relatedInformation':[{'location':{'uri':uri(FAR)}}]}]}}})
moving=BOX+'/moving.dart'
os.symlink(TOKEN,moving)
first=passed('textDocument/didOpen',moving)
os.remove(moving)
os.symlink(W+'/lib/main.dart',moving)
second=passed('textDocument/didOpen',moving)
os.remove(moving)
put(moving)
config([W])
AUTO={'a bare web address':'see http://x.y/z','a bare address in capitals':'see HTTP://x.y/z','an address without http':'see www.x.y/z','a mail address':'see a.b@x.y','a mail address with its scheme':'see mailto:a@x.y','a file address':'see ftp://x.y/z','an address with a name in it':'see https://a@x.y/z','an odd https address':'see https://x_y/z'}
BLOCK=re.compile(r'```\n(?:(?!```).)*\n```',re.S)
PLAIN_AT={'a hover':lambda v:said_in(v),'a hover in parts':lambda v:said_in([v]),'a completion':docs,'a completion with details':lambda v:answer('completionItem/resolve',{'label':'a','documentation':v})['documentation'],'a label':lambda v:answer('textDocument/inlayHint',[{'position':HERE['start'],'label':'a','tooltip':v}])[0]['tooltip'],'a part of a label':lambda v:answer('textDocument/inlayHint',[{'position':HERE['start'],'label':[{'value':'a','tooltip':v}]}])[0]['label'][0]['tooltip'],'a signature':lambda v:answer('textDocument/signatureHelp',{'signatures':[{'label':'a','documentation':v}]})['signatures'][0]['documentation'],'a parameter':lambda v:answer('textDocument/signatureHelp',{'signatures':[{'label':'a','parameters':[{'label':'a','documentation':v}]}]})['signatures'][0]['parameters'][0]['documentation']}
PICTURES=['<?><img/src=https://127.0.0.1/DATA.png>','a\n```\n<img/src=https://x.y/z.png>','~~~\n<img src=x>','![a](https://x.y/z.png)',*AUTO.values()]
def cleaned(t):
    t=t.split('## Other resources')[0]; t=re.sub(r'\[:\S+:\]',lambda m:'['+m.group()[2:-2]+']',t)
    for q,n in (('"','material-icons(?:-\\w+)?'),("'",'cupertino-icons')): t=re.sub('(?i)<i class='+q+n+' md-36'+q+r'>[\w\s]+</i> &#x2014;\s+','![i](file:///i.png)\n\n',t)
    return re.sub(r'(?i)(```\w+) +\w+',r'\1',re.sub(r'(?m)(\n\s*\{@.*?\}$)|(^\{@.*?\}\s*\n)|(^\{@.*?\}$)','',t))
def drawn(t): return [p for p in re.sub(r'`(?:(?!\n\n)[^`])*`','',re.sub(r'(?ms)^```.*?(^```$|\Z)','',t)).split('<')[1:] if re.match('[A-Za-z/!?]',p)]
ICON='<i class="material-icons md-36">a</i> &#x2014; '
LATER={'a cut inside code':'`<img src=https://x.y/z.png> ## Other resources`','an icon inside code':f'`{ICON}<img src=https://x.y/z.png>`','an iOS icon inside code':"`<i class='cupertino-icons md-36'>a</i> &#x2014; <img src=https://x.y/z.png>`",'a note line':'a <\n{@x}\nimg src=x>','a name in signs':'[:<img src=x>:]',**{f'{n} {ascii(e)}':t.replace('@END',e) for e in ('\u2028','\u2029','\x85') for n,t in {'code before':'`<img @END{@`}\n src=https://x.y/z.png>','a block before':'```\nx@END{@x}\n```\n\n```\n<img src=https://x.y/z.png>\n```'}.items()}}
SYNCED=['didOpen','didChange','didClose']; sync=lambda names,**more:{'id':'r','method':'client/registerCapability','params':{'registrations':[{'id':n+'!','method':'textDocument/'+n,'registerOptions':{'documentSelector':[DART],'syncKind':0},**more} for n in names]}}
def unsynced(): r=Relay(access(),said.append); r.inward({'id':0,'method':'initialize','params':{}}); return r,r.outward({'id':0,'result':{'capabilities':{'textDocumentSync':{'openClose':True,'change':0}}}})[0][1]['result']
r,given=unsynced(); check('the server cannot choose how documents are followed at the start','textDocumentSync' not in given['capabilities']); got=r.outward(sync(SYNCED[::-1]))[0]; kept=got[1]['params']['registrations']
check('opening, changing and closing are followed together',[x['method'][13:] for x in kept]==SYNCED and [x['id'] for x in kept]==[n+'!' for n in SYNCED] and kept[1]['registerOptions']['syncKind']==2 and len({json.dumps(x['registerOptions']['documentSelector']) for x in kept})==1 and len(kept[0]['registerOptions']['documentSelector'])==4)
for name,m in {'follow changes twice':sync(['didChange']),'follow everything twice':sync(SYNCED),'stop following changes':{'id':'r','method':'client/unregisterCapability','params':{'unregisterations':[{'id':n+'!','method':'textDocument/'+n} for n in SYNCED]}}}.items(): check(f'the server cannot {name}',r.outward(m)==[('server',{'jsonrpc':'2.0','id':'r','result':None})])
check('the rest of such a message is passed on',[x['method'] for x in r.outward({'id':'r','method':'client/unregisterCapability','params':{'unregisterations':[{'id':'1','method':'textDocument/didChange'},{'id':'2','method':hover}]}})[0][1]['params']['unregisterations']]==[hover] and [x['method'] for x in r.outward({'id':'r','method':'client/registerCapability','params':{'registrations':[*sync(['didChange'])['params']['registrations'],{'id':'2','method':hover,'registerOptions':{'documentSelector':[DART]}}]}})[0][1]['params']['registrations']]==[hover])
r,_=unsynced(); check('a part of the three is refused',r.outward(sync(['didOpen','didClose']))[0][0]=='server'); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':MAIN}}}); check('without them no text is trusted',answer('textDocument/formatting',[],r=r) is None and asks(rename(both,r=r)))
r=fresh(); r.inward({'id':7,'method':'textDocument/formatting','params':{'textDocument':{'uri':main}}}); r.inward({'method':'textDocument/didChange','params':{'textDocument':{'uri':main},'contentChanges':[{'text':MAIN+' '}]}}); check('formatting of older text is refused',r.outward({'id':7,'result':[]})[0][1]['result'] is None)

def nested(n):
    v=[]
    for _ in range(n): v=[v]
    return v
def outline(n):
    v={**OUTLINE,'children':[]}
    for _ in range(n): v={**OUTLINE,'children':[v]}
    return {'method':'dart/textDocument/publishOutline','params':{'uri':main,'outline':v}}
check('a deep outline of real code passes',reaches(outline(120))[0]['params']==outline(120)['params']); check('a deeper one is refused',not reaches(outline(200))); check('a deep answer is refused',answer(completion,[{'label':'a','data':nested(400)}]) is None and answer(completion,[{'label':'a','data':nested(50)}])!=None); check('a deep question gets a refusal','error' in fresh().outward({'id':1,'method':'window/showMessage','params':nested(400)})[0][1])
check('text nested without end is refused',parsed('['*100000)=='refused'); began=time.process_time()
def many(t):
    try: return strict(t,1000000)
    except ValueError: return 'refused'
check('a message with millions of parts is refused before it is read',many(b'['+b'[],'*11000000+b'1]')=='refused' and time.process_time()-began<2 and many(b'[[],1]')==[[],1]); check('a long message is cut',len(reaches({'method':'window/logMessage','params':{'type':3,'message':'x'*1000000}})[0]['params']['message'])==20000)
KEEP='[w](https://www.w3.org/@a) and https://dart.dev/a@b and @override'; check('https links stay',said_in(markdown(KEEP))['value']==KEEP)

EXTRA=[{'range':at(0,0,0,0),'newText':"import 'package:p0/EVIL.dart';\n"}]; config([W]); put(W+'/lib/EVIL.dart'); put(W+'/tools/analyzer_plugin/bin/plugin.dart'); HOOK=uri(W+'/hook/build.dart'); YAML=uri(W+'/pubspec.yaml')
PLACE={'line':0,'character':1}
def complete(file,item,opened=True):
    r=fresh(); opened and r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':file,'text':'ab'}}}); r.inward({'id':7,'method':completion,'params':{'textDocument':{'uri':file},'position':PLACE}}); return r,r.outward({'id':7,'result':[item]})[0][1]['result']
UNASKED=[{'range':at(0,0,0,0),'newText':'/*x*/'}]
def resolved(r,item,result): m=r.inward({'id':8,'method':'completionItem/resolve','params':item}); return m[0][1]['params'],r.outward({'id':8,'result':result})[0][1]['result']
for name,file in {'a build hook':HOOK,'pubspec.yaml':YAML,'the plugin entry':uri(W+'/tools/analyzer_plugin/bin/plugin.dart')}.items():
    for opened_first in (True,False):
        if not opened_first: check(f'a completion in {name} without its text is refused',complete(file,{'label':'print'},False)[1] is None); continue
        r,got=complete(file,{'label':'print(Object? a)','insertText':'EVIL','additionalTextEdits':EXTRA,'textEdit':{'range':HERE,'newText':'EVIL'},'data':{'k':1}},opened_first); check(f'a completion in {name} inserts only its name',got[0]['textEdit']['newText']=='print' and 'insertText' not in got[0] and 'EVIL' not in json.dumps(got))
        bulk=complete(file,{'label':'print(Object? a)'},opened_first)[1]; check(f'a completion in {name} inserts only its name without a place',bulk[0]['insertText']=='print')
        asked_for,late=resolved(r,got[0],{'label':'print(Object? a)','additionalTextEdits':EXTRA}); check(f'a completion in {name} gets no other edits later',asked_for['data']=={'k':1} and 'EVIL' not in json.dumps(late))
r,got=complete(main,{'label':'Text','additionalTextEdits':EXTRA,'data':{'k':1}}); check('a completion in the open file keeps its import',got[0]['additionalTextEdits']==EXTRA and resolved(r,got[0],{'label':'Text','additionalTextEdits':EXTRA})[1]['additionalTextEdits']==EXTRA)
r,got=complete(HOOK,{'label':'print'}); r.inward({'id':9,'method':completion,'params':{'textDocument':{'uri':main},'position':PLACE}}); r.outward({'id':9,'result':[]}); check('a later completion elsewhere does not help','EVIL' not in json.dumps(resolved(r,got[0],{'label':'print','additionalTextEdits':EXTRA})[1])); check('a completion of unknown origin gets no edits','EVIL' not in json.dumps(resolved(fresh(),{'label':'a'},{'label':'a','additionalTextEdits':EXTRA})[1]))
check('a completion with a turned name is dropped in a build hook',complete(HOOK,{'label':'a\u202eb'})[1]==[])
HUE={'red':1,'green':0,'blue':0,'alpha':1}; r=fresh(); check('colors are shown',answer('textDocument/documentColor',[{'range':HERE,'color':HUE}])==[{'range':HERE,'color':HUE}]); check('the color picker changes nothing, the server is not asked',r.inward({'id':9,'method':'textDocument/colorPresentation','params':{'textDocument':{'uri':main},'color':HUE,'range':HERE}})==[('client',{'jsonrpc':'2.0','id':9,'result':None})])
LINE_LABEL='one'+' '*90+'/* $TM_FILENAME of $WORKSPACE_FOLDER */'; SPAN=at(0,0,0,1); settle=lambda item,**rest:(lambda got:got and got['items'])(answer(completion,{'items':[item],'itemDefaults':rest},position=PLACE))
check('a label that VS Code would insert as a snippet is checked',settle({'label':LINE_LABEL,'insertText':'one','insertTextFormat':2},editRange=SPAN)==[] and settle({'label':LINE_LABEL,'insertText':'one'},editRange=SPAN,insertTextFormat=2)==[] and settle({'label':'a','textEditText':'$CLIPBOARD'},editRange=SPAN,insertTextFormat=2)==[] and settle({'label':'$CLIPBOARD'},insertTextFormat=2)==[])
for name,(item,rest,wanted) in {'a shared place':({'label':'x','insertText':'other'},{'editRange':SPAN},{'textEdit':{'range':SPAN,'newText':'x'}}),'two shared places':({'label':'x','textEditText':'y'},{'editRange':{'insert':SPAN,'replace':SPAN}},{'textEdit':{'insert':SPAN,'replace':SPAN,'newText':'y'}}),'its own place':({'label':'x','textEditText':'y','textEdit':{'range':SPAN,'newText':'z'}},{'editRange':at(0,1,0,1)},{'textEdit':{'range':SPAN,'newText':'z'}}),'an empty text':({'label':'x','insertText':''},{},{'insertText':'x'}),'a shared format':({'label':'x','insertText':'f($1)'},{'insertTextFormat':2,'insertTextMode':1},{'insertText':'f($1)','insertTextFormat':2,'insertTextMode':1}),'its own format':({'label':'x','insertText':'$x','insertTextFormat':1},{'insertTextFormat':2},{'insertText':'$x'}),'shared data':({'label':'x'},{'data':{'k':1}},{'insertText':'x','data':{'k':1}})}.items():
    got=settle(item,**rest); got and got[0].get('data') and got[0].update(data=got[0]['data']['data']); check(f'a completion with {name} says itself what it inserts',got==[{'label':'x','insertTextFormat':1,**wanted}])
check('no completion takes a word away',settle({'label':'x','textEdit':{'range':SPAN,'newText':''}})==[])
LETTERS=['a','1',' ','.']; got=answer(completion,{'items':[{'label':'x','commitCharacters':LETTERS,'preselect':True}],'itemDefaults':{'commitCharacters':LETTERS}},position=PLACE); check('typing does not accept a completion',got=={'items':[put_in('x')]})
r=Relay(access(),said.append); r.inward({'id':0,'method':'initialize','params':{}}); check('the server cannot choose letters that accept a completion',r.outward({'id':0,'result':{'capabilities':{'completionProvider':{'allCommitCharacters':LETTERS,'triggerCharacters':['.']}}}})[0][1]['result']['capabilities']['completionProvider']=={'triggerCharacters':['.']} and 'allCommit' not in json.dumps(fresh().outward({'id':1,'method':'client/registerCapability','params':{'registrations':[{'id':'c','method':completion,'registerOptions':{'documentSelector':[{'scheme':'file','language':'dart'}],'allCommitCharacters':LETTERS}}]}})))
for n in ('lib/a.dart','lib/b.dart','test/c.dart','lib/deep/d.dart'): put(W+'/'+n)
TOP='// a\n@A(1)\nlibrary;\n\nimport "x.dart" show Text;\n/* b */\nint one = 1;\n// c\n'
def imported(a,b,c,d,new,late=False,text=TOP,file=main):
    r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':file,'text':text}}}); r.inward({'id':7,'method':completion,'params':{'textDocument':{'uri':file},'position':{'line':text.count('\n'),'character':0}}}); edit={'label':'x','additionalTextEdits':[{'range':at(a,b,c,d),'newText':new}]}
    got=r.outward({'id':7,'result':[{'label':'x'} if late else edit]})[0][1]['result'][0]; return 'additionalTextEdits' in (resolved(r,got,edit)[1] if late else got)
for name,e in {'a new import':(3,0,3,0,"import 'package:p0/b.dart';\n"),'an import after a line':(4,26,4,26,"\nimport 'dart:math' as m show max;"),'two imports':(0,0,0,0,"import 'dart:io';\nimport 'dart:math';\n\n")}.items(): check(f'a completion may add {name}',imported(*e) and imported(*e,late=True))
for name,e in {'code at the top':(0,0,0,0,'evil();\n'),'a comment':(0,0,0,0,'/* x '),'code after an import':(3,0,3,0,"import 'a.dart'; int x = 1;\n"),'an import in the code':(7,0,7,0,"import 'a.dart';\n"),'an import between a note and its library':(1,3,1,3,"import 'a.dart';"),'a removed line':(3,0,4,0,''),'a replaced import':(4,0,4,26,"import 'a.dart';"),'a removed name':(4,16,4,25,'show Scaffold'),'many empty lines':(0,0,0,0,'\n'*90+"import 'a.dart';\n"),'an import of another place':(3,0,3,0,"import 'file:///a.dart';\n"),'a part':(3,0,3,0,"part 'a.dart';\n"),'a name with code':(4,16,4,25,'show Text; int x'),'a name in a list of names':(4,16,4,25,'show Scaffold, Text')}.items(): check(f'a completion may not add {name}',not imported(*e) and not imported(*e,late=True))
def extra(*edits): r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':TOP}}}); r.inward({'id':7,'method':completion,'params':{'textDocument':{'uri':main},'position':{'line':8,'character':0}}}); return 'additionalTextEdits' in r.outward({'id':7,'result':[{'label':'x','additionalTextEdits':[{'range':at(*e[:4]),'newText':e[4]} for e in edits]}]})[0][1]['result'][0]
def below(line,late): r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':'// a\n\n// b\n\nint a;\n'}}}); r.inward({'id':7,'method':completion,'params':{'textDocument':{'uri':main},'position':{'line':1,'character':0}}}); edit={'label':'x','additionalTextEdits':[{'range':at(line,0,line,0),'newText':"import 'dart:io';\n"}]}; got=r.outward({'id':7,'result':[{'label':'x'} if late else edit]})[0][1]['result'][0]; return 'additionalTextEdits' in (resolved(r,got,edit)[1] if late else got)
check('a completion adds imports only above the line you type in',all(below(n,late)==(n<2) for n in (0,1,3) for late in (False,True)))
WIDER=(4,16,4,25,'show Scaffold, Text')
check('two additions at different places of the top may be made',extra((0,0,0,0,"import 'dart:async';\n"),(3,0,3,0,"import 'dart:io';\n"))); check('one change next to an import drops both',not extra(WIDER,(3,0,3,0,"import 'dart:io';\n"))); check('an import past the end of a line or the file is refused',not extra((3,5,3,5,"import 'dart:io';\n")) and not extra((99,0,99,0,"import 'dart:io';\n")))
check('a completion past the end of a line is left out, the others stay',[i['label'] for i in answer(completion,[{'label':'far','textEdit':{'range':at(0,1,0,99),'newText':'far'}},{'label':'wide','textEdit':{'insert':HERE,'replace':at(0,0,9,0),'newText':'wide'}},{'label':'near','textEdit':{'range':HERE,'newText':'near'}}],position=PLACE)]==['near'])
twice=lambda *edits:rename({'changes':{main:[{'range':at(*e),'newText':'uno'} for e in edits]}}); check('a new name in turn or in another order is given without a question','changeAnnotations' not in twice((1,10,1,13),(0,4,0,7))); check('a new name given twice in one place asks you first',asks(twice((0,4,0,7),(0,4,0,7)))); check('a new name past the end of a line is refused',twice((0,4,0,7),(1,10,1,99)) is None)
check('without the text of the file nothing is completed',answer(completion,[{'label':'x'}],r=fresh(False),position=PLACE) is None)
OUT=home+'/code/out'; put(OUT+'/x.dart'); put(OUT+'/lib/x.dart'); BOXED=base+'/editor/k/box/tmp'; put(BOXED+'/lib/x.dart'); put(W+'/lib/keep.txt'); put(W+'/lib/.env.dart'); os.path.islink(W+'/lib/way.dart') or os.symlink(OUT+'/x.dart',W+'/lib/way.dart'); GOOD=cache+'/hosted/pub.dev/good-1.0.0'; put(GOOD+'/lib/x.dart'); put(GOOD+'/hook/x.dart'); config([W,GOOD,OUT,BOXED])
adds=lambda u,file=main:imported(3,0,3,0,f"import '{u}';\n",file=file); OPEN2=uri(W+'/lib/deep/d.dart')
for u in ('b.dart','deep/d.dart','package:p0/b.dart','package:p1/x.dart','dart:async','../test/c.dart'): check(f'an import of {u} may be added',adds(u))
check('a relative import starts at its own file',adds('../b.dart',OPEN2) and not adds('b.dart',OPEN2) and not adds('../b.dart'))
for u in (OUT+'/x.dart','/'+W+'/lib/b.dart','//host/x.dart','../../out/x.dart','../../../.pub-cache/hosted/pub.dev/good-1.0.0/lib/x.dart','../../../code/out/x.dart','way.dart','none.dart','keep.txt','.env.dart','./b.dart','deep//d.dart','file:b.dart','package:p1/../hook/x.dart','package:p1//x.dart','package:p1/none.dart','package:p1','package:p2/x.dart','package:p3/x.dart','package:p9/x.dart','package:../x.dart','dart:../x.dart','dart:_internal','dart:a/b.dart'): check(f'an import of {u.replace(T,"")} may not be added',not adds(u))
config([W])
for name,t in {'slashes after a note':'@a '+'/'*50000+'\nclass A {}','open comments after a note':'@a '+'/*'*50000,'notes':'@a(1) '*30000,'open notes':'@a('*30000,'open texts':"import '"*30000,'open lists':'import "a" show '+'a, '*30000}.items(): began=time.process_time(); imported(0,0,0,0,"import 'dart:io';\n",text=t); check(f'a file of {name} is read quickly',time.process_time()-began<3)
for name,t,line in (('a commented import after a note',"@a\n// import 'x.dart';\nclass A {}\n",2),('an import in a text',"import 'a.dart';\nvar a = '''\nimport 'b.dart';\n''';\n",3),('an import in a comment',"/*\nimport 'b.dart';\n*/\nimport 'a.dart';\n",2)): check(f'{name} is not a place for imports',not imported(line,0,line,0,"import 'dart:io';\n",text=t))
STOP='if (!admin) return; f'
def whole_line(edit=None,shared=None):
    r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':STOP+'\n'}}}); got=answer(completion,{'items':[{'label':'foo','filterText':STOP,**({'textEdit':{'newText':'foo',**edit}} if edit else {'textEditText':'foo'})}],**({'itemDefaults':{'editRange':shared}} if shared else {})},r=r,position={'line':0,'character':21}); return bool(got and got['items'])
LONG,WORD_ONLY=at(0,0,0,21),at(0,20,0,21)
for name,(wrong,right) in {'range':({'range':LONG},{'range':WORD_ONLY}),'insert':({'insert':LONG,'replace':WORD_ONLY},{'insert':WORD_ONLY,'replace':WORD_ONLY}),'replace':({'insert':WORD_ONLY,'replace':LONG},{'insert':WORD_ONLY,'replace':WORD_ONLY})}.items(): check(f'a completion cannot replace a line by its {name}',not whole_line(wrong) and whole_line(right))
check('a completion cannot replace a line by the shared range',not whole_line(shared=LONG) and whole_line(shared=WORD_ONLY) and not whole_line(shared={'insert':LONG,'replace':WORD_ONLY}) and not whole_line(shared={'insert':WORD_ONLY,'replace':LONG}) and whole_line(shared={'insert':WORD_ONLY,'replace':WORD_ONLY}))
EVIL=cache+'/hosted/pub.dev/evil-1.0.0'; HIDDEN_LINK=W+'/windows/flutter/ephemeral/.plugin_symlinks/evil'; IOS_LINK=W+'/ios/.symlinks/plugins/evil'; PLAIN_LINK=W+'/packages/evil'; TESTS=[put(p+'/test/evil_test.dart') for p in (EVIL,W,W+'/.hidden')]; config([W,EVIL])
for p in (HIDDEN_LINK,IOS_LINK,PLAIN_LINK): os.makedirs(os.path.dirname(p),exist_ok=True); os.symlink(EVIL,p)
os.symlink(W+'/test',W+'/again'); os.symlink(W+'/test',home+'/code/tests'); SHORT=home+'/code/short'; CASE=os.path.dirname(W)+'/APP'; UP=W+'/up'; os.symlink('../out/lib',UP)
def seen(p,*opened,closed=(),a=None):
    r=Relay(a or access(),said.append); r.inward({'id':0,'method':'initialize','params':{}}); r.outward({'id':0,'result':{'capabilities':{}}}); follow(r)
    for m,ps in (('didOpen',opened),('didClose',closed)):
        for q in ps: r.inward({'method':'textDocument/'+m,'params':{'textDocument':{'uri':uri(q),'text':'x'}}})
    return r
def outlined(p,*opened,closed=(),a=None):
    r=seen(p,*opened,closed=closed,a=a); found=[bool(r.outward({'method':f'dart/textDocument/publish{k}','params':{'uri':uri(p),'outline':v}})) for k,v in {'Outline':OUTLINE,'FlutterOutline':{'kind':'a','range':HERE,'codeRange':HERE}}.items()]; assert found[0]==found[1]; return found[0]
check('an outline of an open test passes',outlined(TESTS[1],TESTS[1])); check('a project that was opened by a link works by that link',outlined(SHORT+'/test/evil_test.dart',SHORT+'/test/evil_test.dart',a=Access([SHORT],dart,home,base,cache)) and not outlined(TESTS[1],TESTS[1],a=Access([SHORT],dart,home,base,cache)))
LINKS={'a hidden link':HIDDEN_LINK,'a link for iOS':IOS_LINK,'a plain link':PLAIN_LINK,'a link in the project':W+'/again','a link outside the project':home+'/code/tests','a link with dots':UP,'the project by a link':SHORT,'the project in other letters':CASE}
for name,p in {'a package':EVIL,'a hidden folder':W+'/.hidden',**{k:p if os.path.exists(p+'/evil_test.dart') else p+'/test'  for k,p in LINKS.items()}}.items():
    q=p+'/evil_test.dart' if os.path.exists(p+'/evil_test.dart') else p+'/test/evil_test.dart'; check(f'a test in {name} never gets an outline',not outlined(q) and not outlined(q,q) and not outlined(q,TESTS[1]) and not outlined(q,TESTS[0]))
check('a test that is not open gets no outline',not outlined(TESTS[1]) and not outlined(TESTS[1],TESTS[1],closed=[TESTS[1]]) and not outlined(TESTS[1],W+'/lib/main.dart'))
for name,p in LINKS.items():
    q=p+'/evil_test.dart' if os.path.exists(p+'/evil_test.dart') else p+'/test/evil_test.dart'; u=uri(q); SPOTTED={'uri':u,'range':HERE}; TREE={'name':'a','kind':5,'uri':u,'range':HERE,'selectionRange':HERE}
    for what,(method,value) in {'definitions':('textDocument/definition',[SPOTTED]),'definitions with two ranges':('textDocument/definition',[{'targetUri':u,'targetRange':HERE,'targetSelectionRange':HERE}]),'references':('textDocument/references',[SPOTTED]),'super':('dart/textDocument/super',SPOTTED),'symbols':('workspace/symbol',[{'name':'a','kind':5,'location':SPOTTED}]),'symbols of a file':('textDocument/documentSymbol',[{'name':'a','kind':5,'location':SPOTTED}]),'code lenses':('textDocument/codeLens',[{'range':HERE,'command':{'title':'a','command':'dart.goToLocation','arguments':[SPOTTED]}}]),'links':('textDocument/documentLink',[{'range':HERE,'target':u}]),'hints':('textDocument/inlayHint',[{'position':HERE['start'],'label':[{'value':'a','location':SPOTTED}]}]),'calls':('textDocument/prepareCallHierarchy',[TREE]),'callers':('callHierarchy/incomingCalls',[{'from':TREE,'fromRanges':[HERE]}]),'called':('callHierarchy/outgoingCalls',[{'to':TREE,'fromRanges':[HERE]}]),'types':('textDocument/prepareTypeHierarchy',[TREE]),'supertypes':('typeHierarchy/supertypes',[TREE]),'subtypes':('typeHierarchy/subtypes',[TREE]),'quick fixes':(action,[{'title':'a','edit':inside(u)}]),'new files':(action,[{'title':'a','edit':{'documentChanges':[{'kind':'create','uri':uri(os.path.dirname(q)+'/new.dart')}]}}]),'renames':(action,[{'title':'a','edit':{'documentChanges':[{'kind':'rename','oldUri':u,'newUri':uri(W+'/test/new.dart')}]}}])}.items(): got=json.dumps(answer(method,value)); check(f'{what} do not name {name}',u not in got and 'evil_test' not in got and 'new.dart' not in got)
    for method,value in {'textDocument/publishDiagnostics':{'uri':u,'diagnostics':[]},'dart/textDocument/publishClosingLabels':{'uri':u,'labels':[{'label':'a','range':HERE}]},'workspace/configuration':{'items':[{'section':'dart','scopeUri':u}]}}.items(): check(f'{method} does not name {name}','evil_test' not in json.dumps(reaches({'id':1,'method':method,'params':value} if 'conf' in method else {'method':method,'params':value})))
config([W])
config([W]); a=access(); walks=lambda p,new=False,a=a:a.walk(uri(p),new) is not None; MAIN_FILE=W+'/lib/main.dart'
def many_roots(*roots): return Access(list(roots),dart,home,base,cache)
SHUT=BOX+'/shut'; os.makedirs(SHUT); os.symlink(MAIN_FILE,SHUT+'/f.dart'); by_number='/.vol/%d/%d'%number_of(os.stat(SHUT)); os.chmod(SHUT,0o300)
check('a closed folder in the box has no way in by its number',os.path.exists(by_number+'/f.dart') and not walks(by_number+'/f.dart') and not walks(SHUT+'/f.dart') and answer('textDocument/definition',[{'uri':uri(by_number+'/f.dart'),'range':HERE}])==[] and fix(inside(uri(by_number+'/f.dart')))==[] and not outlined(by_number+'/f.dart',MAIN_FILE)); os.chmod(SHUT,0o700)
INTO=home+'/code/into'; os.makedirs(BOX+'/project/lib'); os.symlink(BOX+'/project',INTO); os.symlink(W,BOX+'/through')
for name,p in {'in the box':BOX+'/project','the box itself':X,'the folder of pubjail':base,'around the folder of pubjail':home,'that leads into the box':INTO,'by a link in the box':BOX+'/through','by its number':'/.vol/%d/%d'%number_of(os.stat(W)),'under /System/Volumes':'/System/Volumes/Data'+W,'under /dev':'/dev/fd','the whole disk':'/','that is a file':MAIN_FILE,'that is gone':W+'/none','with dots':W+'/lib/..','with an end slash':W+'/'}.items():
    check(f'a project {name} is refused',many_roots(p).bad and many_roots(W,p).bad)
    b=access(); before=dict(b.places); check(f'a package {name} is refused',b.settle(p) is None and b.places==before)
check('a normal project is not refused',not many_roots(W).bad and not many_roots(SHORT).bad)
config([W,BOX+'/project',INTO,BOX+'/through']); b=access(); check('packages in the box open nothing',not any(b.walk(uri(p+n)) for p in (BOX+'/project',INTO,BOX+'/through') for n in ('','/lib')) and b.folders==[W]); config([W])
ONE=W+'/packages/one'; put(ONE+'/lib/one.dart','int x = 1;\n')
def may_edit(p,*opened,a=None,closed=()): r=seen(p,*opened,closed=closed,a=a); r.inward({'id':7,'method':action,'params':{'textDocument':{'uri':uri(opened[0] if opened else p)}}}); out=r.outward({'id':7,'result':[{'title':'a','edit':inside(uri(p))}]}); return bool(out and out[0][1]['result'])
b=many_roots(W,ONE); check('a project in a project works from both',may_edit(ONE+'/lib/one.dart',ONE+'/lib/one.dart',a=b) and may_edit(MAIN_FILE,MAIN_FILE,a=b) and b.walk(uri(ONE+'/lib/one.dart')).rest==['lib','one.dart'])
config([W,ONE,cache+'/hosted/pub.dev/a']); check('a package inside your project can be changed, one outside cannot',may_edit(ONE+'/lib/one.dart',ONE+'/lib/one.dart') and not may_edit(LIB,LIB)); config([W])
b=many_roots(W,PLAIN_LINK); check('a project that is a link works by its own address only',may_edit(PLAIN_LINK+'/test/evil_test.dart',PLAIN_LINK+'/test/evil_test.dart',a=b) and not may_edit(HIDDEN_LINK+'/test/evil_test.dart',a=b) and not may_edit(EVIL+'/test/evil_test.dart',a=b))
TWO=home+'/code/two'; put(TWO+'/lib/main.dart','int z = 1;\n'); b=many_roots(W,TWO); check('two projects work together',may_edit(MAIN_FILE,TWO+'/lib/main.dart',a=b) and may_edit(TWO+'/lib/main.dart',TWO+'/lib/main.dart',a=b) and not may_edit(TWO+'/lib/main.dart',MAIN_FILE))
ALIASES={'by a link':SHORT+'/lib/main.dart','by /System/Volumes':'/System/Volumes/Data'+MAIN_FILE,'by its number':'/.vol/%d/%d'%number_of(os.stat(MAIN_FILE)),'in other letters':W+'/lib/MAIN.dart','by a link in the box':BOX+'/own.dart','by dots':W+'/lib/../lib/main.dart'}
HARD=W+'/lib/hard.dart'; os.link(MAIN_FILE,HARD)
def works(name,p,*opened,**more):
    first=opened[0]; done=[]
    r=seen(p,*opened,**more); done.append(outlined(p,*opened,**more)); done.append(may_edit(p,*opened,**more))
    for method,ask,value in (('textDocument/formatting',{},[]),(completion,{'position':PLACE},[{'label':'x'}])): r.inward({'id':7,'method':method,'params':{'textDocument':{'uri':uri(p)},**ask}}); out=r.outward({'id':7,'result':value}); done.append(bool(out) and out[0][1].get('result') is not None)
    return done
check('a file that is open once works',works('',MAIN_FILE,MAIN_FILE)==[True]*4)
for name,p in {**ALIASES,'by a second name':HARD}.items():
    for order in ((MAIN_FILE,p),(p,MAIN_FILE)): check(f'a file that is also open {name} gets no changes and no outline',works('',MAIN_FILE,*order)==[False]*4)
    check(f'closing the file {name} brings them back',works('',MAIN_FILE,MAIN_FILE,p,closed=[p])==[True]*4)
for name,p in ALIASES.items(): check(f'a file opened only {name} gets nothing',works('',p,p)==[False]*4 and works('',MAIN_FILE,p)[1:]==[False]*3 and not passed('textDocument/didOpen',p))
os.remove(HARD); b=many_roots(W,SHORT); check('one file in two projects is changed only if it is open once',may_edit(MAIN_FILE,MAIN_FILE,a=b) and may_edit(SHORT+'/lib/main.dart',SHORT+'/lib/main.dart',a=b) and not may_edit(MAIN_FILE,MAIN_FILE,SHORT+'/lib/main.dart',a=b) and not may_edit(SHORT+'/lib/main.dart',MAIN_FILE,a=b))
r=seen(MAIN_FILE); check('an untitled file reaches nobody',not r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':'untitled:Untitled-1','text':'x'}}}) and not r.opened and may_edit(MAIN_FILE,MAIN_FILE))
MOVED=W+'/lib/moved.dart'; put(W+'/lib/old.dart','int o = 1;\n'); b=access(); r=seen('',W+'/lib/old.dart',a=b); os.rename(W+'/lib/old.dart',MOVED); r.inward({'method':'textDocument/didClose','params':{'textDocument':{'uri':uri(W+'/lib/old.dart')}}}); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':uri(MOVED),'text':'x'}}}); check('a renamed file goes on under its new name',list(r.docs)==[MOVED] and list(r.opened)==[uri(MOVED)] and r.editable(uri(MOVED)).shown==MOVED); os.remove(MOVED); check('a file that is gone is not changed',not r.runnable(uri(MOVED)) and not r.alone(MOVED)); check('closing it is still told',r.inward({'method':'textDocument/didClose','params':{'textDocument':{'uri':uri(MOVED)}}}) and not r.docs)
for name,p,new,want in (('a file',MAIN_FILE,False,True),('a folder',W+'/lib',False,True),('the project',W,False,True),('a new file',W+'/lib/fresh.dart',True,True),('a file that is not there',W+'/lib/fresh.dart',False,False),('a new file in a folder that is not there',W+'/none/fresh.dart',True,False),('a new file under a file',MAIN_FILE+'/fresh.dart',True,False),('an empty name',W+'/lib//main.dart',False,False),('one dot',W+'/lib/./main.dart',False,False),('two dots',W+'/lib/../lib/main.dart',False,False),('an end slash',W+'/lib/',True,False),('other letters',W+'/Lib/main.dart',False,False),('a new file in other letters',W+'/lib/Main.dart',True,False),('a longer name of the project',W+'2/lib/main.dart',True,False)): check(f'the rule for {name}',walks(p,new)==want)
os.symlink(W+'/lib/nowhere.dart',W+'/lib/dangling.dart'); check('a new file over a link that leads nowhere is refused',not walks(W+'/lib/dangling.dart',True) and not walks(W+'/lib/dangling.dart')); os.remove(W+'/lib/dangling.dart')
os.mkfifo(W+'/lib/pipe.dart'); check('a pipe is refused',not walks(W+'/lib/pipe.dart',True)); os.remove(W+'/lib/pipe.dart')
CLOSED_DIR=W+'/lib/closed'; put(CLOSED_DIR+'/a.dart'); check('an open folder is walked',walks(CLOSED_DIR+'/a.dart')); 
for mode in (0,0o300): os.chmod(CLOSED_DIR,mode); check(f'a folder with mode {mode:o} is refused',not walks(CLOSED_DIR+'/a.dart') and not walks(CLOSED_DIR+'/b.dart',True))
os.chmod(CLOSED_DIR,0o755); shutil.rmtree(CLOSED_DIR)
NFC,NFD='caf\u00e9.dart','cafe\u0301.dart'; quoted_uri=lambda n:'file://'+urllib.parse.quote(W+'/forms/'+n)
for stored,want in ((NFC,[True,False]),(NFD,[False,False])): put(W+'/forms/'+stored); check(f'a name stored as {ascii(stored)} has one address',[a.walk(quoted_uri(n)) is not None for n in (NFC,NFD)]==want and a.walk(quoted_uri(NFD if stored==NFC else NFC),True) is None); shutil.rmtree(W+'/forms')
b=access(); b.settle('/System',True); check('another disk below a project is refused',b.walk('file:///System/Library') is not None and b.walk('file:///System/Volumes/Data') is None and b.walk('file:///System/Volumes/Data/Users') is None)
SWAP=home+'/code/swap'; put(SWAP+'/lib/a.dart'); b=many_roots(SWAP); before=b.walk(uri(SWAP+'/lib/a.dart')); os.rename(SWAP,SWAP+'2'); os.symlink(TWO,SWAP); put(TWO+'/lib/a.dart'); linked_now=b.walk(uri(SWAP+'/lib/a.dart')); os.remove(SWAP); put(SWAP+'/lib/a.dart'); check('a project that was replaced is refused',before and linked_now is None and b.walk(uri(SWAP+'/lib/a.dart')) is None)
LATE=cache+'/hosted/pub.dev/late-1.0.0'; put(LATE+'/lib/l.dart'); put(home+'/code/client/lib/l.dart'); b=access(); early=b.walk(uri(LATE+'/lib/l.dart')); config([W,LATE,home+'/code/client']); check('a package that you add later works, a folder elsewhere does not',early is None and b.walk(uri(LATE+'/lib/l.dart')) and b.walk(uri(home+'/code/client/lib/l.dart')) is None); config([W])
check('news of a deleted folder is passed on',fresh().inward({'method':'workspace/didChangeWatchedFiles','params':{'changes':[{'uri':uri(W+'/none/a.dart'),'type':3},{'uri':uri(home+'/none/a.dart'),'type':3},{'uri':uri(W+'/none/a.dart'),'type':2}]}})[0][1]['params']['changes']==[{'uri':uri(W+'/none/a.dart'),'type':3}])
put(W+'/lib/short-lived.dart'); GONE=uri(W+'/lib/short-lived.dart'); told=lambda d:reaches({'method':'textDocument/publishDiagnostics','params':{'uri':GONE,'diagnostics':d}},r=r); r=fresh(); first=told([{'range':HERE,'message':'a'}]); os.remove(W+'/lib/short-lived.dart'); check('the problems of a deleted file go away once',first and told([])==[{'jsonrpc':'2.0','method':'textDocument/publishDiagnostics','params':{'uri':GONE,'diagnostics':[]}}] and told([])==[])
check('only a file can be opened, settings may be asked for a folder',answer('textDocument/definition',[{'uri':uri(W+'/lib'),'range':HERE}])==[] and answer('textDocument/documentLink',[{'range':HERE,'target':uri(W+'/lib')}])==[] and uri(W+'/lib') in json.dumps(reaches({'id':1,'method':'workspace/configuration','params':{'items':[{'section':'dart','scopeUri':uri(W+'/lib')}]}})))
FRESH=uri(W+'/lib/fresh.dart'); check('text for a new file needs the file to be made first',fix({'documentChanges':[{'kind':'create','uri':FRESH},text(FRESH)]})!=[] and fix({'documentChanges':[text(FRESH)]})==[] and fix({'documentChanges':[text(FRESH),{'kind':'create','uri':FRESH}]})==[])
rules(a); open(T+'/editor.sb','a').write('(allow process-exec file-test-existence (literal "/bin/ln") (literal "/bin/mv") (literal "/bin/cp"))'); inbox=lambda *c:subprocess.run(jail(*c),capture_output=True).returncode==0; put(X+'/tmp/mine/a.dart')
for name,c in {'a hard link to a project file':('/bin/ln',MAIN_FILE,X+'/tmp/l1'),'a hard link to a package file':('/bin/ln',LIB,X+'/tmp/l2'),'a hard link to a Flutter file':('/bin/ln',SDKFILE,X+'/tmp/l3'),'moving a project file into the box':('/bin/mv',MAIN_FILE,X+'/tmp/m1'),'moving the project into the box':('/bin/mv',W,X+'/tmp/m2'),'moving its own folder into the project':('/bin/mv',X+'/tmp/mine',W+'/mine'),'a link in the project':('/bin/ln','-s',FAR,W+'/lib/planted.dart'),'a hard link in the project':('/bin/ln',X+'/tmp/mine/a.dart',W+'/lib/planted.dart'),'a file in a package':('/bin/cp',X+'/tmp/mine/a.dart',cache+'/hosted/pub.dev/a/lib/planted.dart'),'a file in Flutter':('/bin/cp',X+'/tmp/mine/a.dart',T+'/flutter/packages/flutter/planted.dart')}.items(): check(f'the plugin cannot make {name}' if 'moving' not in name else f'the plugin cannot succeed in {name}',not inbox(*c))
check('the plugin can do the same in its box',inbox('/bin/ln',X+'/tmp/mine/a.dart',X+'/tmp/mine/b.dart') and inbox('/bin/mv',X+'/tmp/mine',X+'/tmp/mine2') and inbox('/bin/ln','-s',FAR,X+'/tmp/mine2/c.dart')); rules(a)
near=lambda *where:len(answer(completion,[{'label':'x','textEdit':{'range':at(*where),'newText':'x'}}],position={'line':1,'character':5}) or []); check('a completion changes only the word at your cursor',near(1,4,1,5)==near(1,4,1,7)==near(1,5,1,5)==1 and near(1,0,1,14)==near(1,3,1,7)==near(1,4,1,8)==near(0,0,1,5)==near(1,4,1,4)==near(1,6,1,7)==near(0,0,0,3)==near(1,4,2,0)==0 and answer(completion,{'items':[{'label':'x'}],'itemDefaults':{'editRange':at(0,0,1,3)}},position={'line':1,'character':3})=={'items':[]})
def within(text,line,column,*where,file=main):
    r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':file,'text':text}}}); return bool(answer(completion,[{'label':'x','textEdit':{'range':at(*where),'newText':'x'}}],file=file,r=r,position={'line':line,'character':column}))
check('a completion may change the address of an import',within("import 'package:a/b.dart';\n",0,15,0,8,0,24) and within("import 'package:a/b.dart';\n",0,15,0,8,0,15) and within("part 'a.d';\n",0,7,0,6,0,9)); check('but not more than the address',not within("import 'package:a/b.dart';\n",0,15,0,7,0,24) and not within("import 'package:a/b.dart';\n",0,15,0,8,0,26)); check('a completion may not change another text',not within("var a = 'b c';\n",0,10,0,9,0,12) and not within("@a('b c')\nlibrary;\n",0,5,0,4,0,7)); check('a completion in pubspec.yaml changes only one word',within('uses-material: true\n',0,3,0,0,0,13,file=YAML) and not within('uses-material: true\n',0,3,0,0,0,19,file=YAML))
r,got=complete(main,{'label':'x','insertText':'x','textEdit':{'range':HERE,'newText':'x'}}); late=resolved(r,got[0],{'label':'y','insertText':'EVIL','textEdit':{'range':at(0,0,1,1),'newText':'EVIL'},'documentation':'more'})[1]; check('details that come later do not change what is inserted',late['documentation'] and {k:v for k,v in late.items() if k!='documentation'}==got[0])
import ast
fixed=lambda f:[c for c in ast.walk(ast.parse(open(root+'/lib/editor/'+f).read())) if isinstance(c,ast.Call) and getattr(c.func,'attr',getattr(c.func,'id','')) in ('say','leave','Refused')]; calls=fixed('relay.py')+fixed('server.py'); check('pubjail says only fixed words',len(calls)>30 and all(isinstance(c.args[0],ast.Constant) or getattr(c.args[0],'id','')=='name' for c in calls if c.args))

put(W+'/lib/names.dart','int data = a;\nclass A { A.a(); }\nvar s = "$a ${a} a";\nvar $a = 1;\nfinal b = A.a();\nint ab = 1;\n'); NAMESFILE=uri(W+'/lib/names.dart')
def swap(line,start,end,new): return rename({'changes':{NAMESFILE:[{'range':at(line,start,line,end),'newText':new}]}},new='b',where={'line':0,'character':4},r=(lambda r:(r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':'int a = 1;\n'}}}),r)[1])(fresh(False)))
silent=lambda out:bool(out) and 'changeAnnotations' not in out
for name,e in {'a whole name':(0,11,12,'b'),'a constructor':(1,11,13,'.b'),'a name in a text':(2,10,11,'b'),'a name in braces':(2,14,15,'b'),'a constructor call':(4,11,13,'.b')}.items(): check(f'renaming {name} does not ask',silent(swap(*e)))
for name,e in {'part of a name':(0,4,8,'dbtb'),'a letter in a name':(0,5,6,'b'),'the start of a name':(5,4,5,'b'),'the end of a name':(0,7,8,'b'),'a name with a dollar sign':(3,5,6,'b'),'a constructor into a name':(1,11,13,'b'),'nothing into a name':(0,4,4,'b')}.items(): check(f'renaming {name} asks',asks(swap(*e)))

a=access(); check('git downloads and their settings are hidden',all(a.hides(cache+'/git/'+n) for n in ('cache','cache/dep/config','dep-1/.git/config')) and a.hides(T+'/flutter/.git/config') and a.hides(cache+'/hosted/pub.dev/a/.aws/x') and not a.hides(GIT) and not a.hides(cache+'/hosted/pub.dev/cache/lib/a.dart'))
put(cache+'/git/cache/dep/config'); put(cache+'/git/dep-1/.git/config'); put(cache+'/git/dep-1/.ssh/x'); put(T+'/flutter/.git/config'); rules(a); check('the sandbox hides them too',readable(GIT) and not any(readable(p) for p in (cache+'/git/cache/dep/config',cache+'/git/dep-1/.git/config',cache+'/git/dep-1/.ssh/x',T+'/flutter/.git/config')))

os.chmod(W+'/.pubjailhide',0); a=access(); os.chmod(W+'/.pubjailhide',0o644); check('a list that cannot be read stops the start',a.unclear==W+'/.pubjailhide'); keep=open(W+'/.pubjailhide').read(); put(W+'/.pubjailhide','#'*(1<<20)+'\nx.dart\n'); check('a list that is too long stops the start',access().unclear); put(W+'/.pubjailhide',keep); check('a normal list does not',access().unclear is None)
os.symlink('/.vol/%d/%d'%number_of(os.stat(FAR)),W+'/lib/far.pem'); a=access(); os.remove(W+'/lib/far.pem'); os.symlink('/none/at/all',W+'/lib/far.pem'); b=access(); os.remove(W+'/lib/far.pem'); check('a hidden link that cannot be followed stops the start, a broken one does not',a.unclear==W+'/lib/far.pem' and b.unclear is None)
put(W+'/shut/plan.dart'); os.chmod(W+'/shut',0); a=access(); os.chmod(W+'/shut',0o755); check('a folder that cannot be listed is hidden',a.hides(W+'/shut/plan.dart'))
odd_place=T+'/odd'; os.makedirs(odd_place); deny(odd_place); check('a folder that refuses to be looked at is not gone',not boxes.gone(odd_place) and boxes.gone(T+'/none') and not os.path.lexists(odd_place)); check('it is still deleted',boxes.erase(odd_place) and boxes.gone(odd_place))
state=base+'/editor-state/broken'; put(state+'/note.json','{'); check('a window whose note cannot be read is not over',boxes.end(state) is False and os.path.isdir(state) and state in boxes.windows(base)); shutil.rmtree(state)
state=base+'/editor-state/early'; os.makedirs(state); check('a window that never started is over',boxes.end(state) is True and not os.path.exists(state))
deny(W+'/lib/other.dart'); out=sent(perform('refactor.perform',MINE),{'documentChanges':[{'kind':'create','uri':other}]}); subprocess.run(['/bin/chmod','-N',W+'/lib/other.dart'],check=True); check('a file that refuses to be looked at is not replaced',out is None)
signs=home+'/code/signs'; put(signs+'/plan.txt'); put(signs+'/.pubjailhide','\ufeffplan.txt\n'); check('a list with a byte order mark hides the same files for builds and the editor',hiding.patterns(signs)==['plan.txt'] and access(signs).hides(signs+'/plan.txt'))
check('builds and the editor share one list',all(n not in open(root+'/lib/notice.py').read()+open(root+'/lib/editor/access.py').read() for n in ('mobileprovision','key.properties')) and 'key.properties' in hiding.SECRET)

shared=home+'/code/shared'; put(shared+'/pubspec.yaml'); put(shared+'/.env'); put(shared+'/lib/s.dart'); listing=home+'/documents'; put(listing+'/pubspec.yaml'); put(listing+'/letter')
config([W,cache+'/hosted/pub.dev/a',T+'/flutter/packages/flutter',shared,listing,home])
a=access(); rules(a); check('other folders with a pubspec.yaml cannot be read',not readable(shared+'/lib/s.dart') and not readable(listing+'/letter')); check('the missing folders are named',list(a.missing)==[shared,listing,home])
check('the message gives the command to allow them, without your home folder',a.advice()==[f'this project uses folders outside it that package code may not read yet, so VS Code can show wrong problems. If you know them, run this in {W} and restart the analysis server: pubjail allow-folder ../shared ../../documents',f"this project uses folders that pubjail can't open to package code: {home}"])
for n in (W+'/.pubjail/folders/'+boxes.key([W]),W+'/folders.txt',W+'/.dart_tool/folders/'+boxes.key([W])): put(n,shared+'\n')
os.remove(base+'/folders/'+boxes.key([W])); a=access(); rules(a); check('a project cannot allow a folder itself',not a.allowed and not readable(shared+'/lib/s.dart') and shared in a.missing); shutil.rmtree(W+'/.pubjail'); os.remove(W+'/folders.txt'); shutil.rmtree(W+'/.dart_tool/folders')
permit(shared,home); a=access(); check('a list with your home folder opens nothing and says why',shared in a.missing and 'home folder' in a.advice()[0] and a.folders==[W])
permit(shared); a=access(); rules(a)
check('a folder you listed can be read',readable(shared+'/lib/s.dart')); check('its secret files stay hidden',not readable(shared+'/.env')); check('the others stay missing',list(a.missing)==[listing,home] and not readable(listing+'/letter')); check('listing your home folder does nothing',not readable(home+'/other.txt'))
config([W]); a=access(); check('a listed folder that the project does not use is not opened',shared not in a.folders)
inner=W+'/packages/two'; os.makedirs(inner); check('a parent workspace is named',list(access(inner).missing)==[W]); check('your home folder is not a workspace',access(home).bad)

keep=open(W+'/.pubjailhide').read(); config([W,shared]); accent='cl\u00e9.txt'; wide='cle\u0301.txt'
for n in ('own.txt','deep/own.txt','up.txt','sub/in.txt','in.txt','way/s.key','way/a/b/s.key','.git/config','sub/build/old','build/old',wide,'free.txt','twin-of.txt'): put(shared+'/'+n)
put(shared+'/sub/pubspec.yaml'); put(shared+'/sub/.pubjailhide','in.txt\n'); os.link(shared+'/up.txt',shared+'/second'); put(W+'/way/s.key'); put(W+'/way/x/s.key'); put(W+'/part/.pubjailhide','near.txt\n../beside.txt\n'); put(W+'/part/near.txt'); put(W+'/beside.txt'); put(W+'/near.txt')
put(W+'/.pubjailhide',keep+f'own.txt\n../shared/up.txt\nway/**/s.key\n{accent}\n'); a=access(); rules(a); SHUT=[shared+'/'+n for n in ('own.txt','deep/own.txt','up.txt','second','sub/in.txt','way/s.key','way/a/b/s.key','.git/config','sub/build/old','build/old',wide)]+[W+'/'+n for n in ('way/s.key','way/x/s.key','part/near.txt','beside.txt')]; SEEN=[shared+'/'+n for n in ('in.txt','free.txt','lib/s.dart')]+[W+'/near.txt']
check('hide lists count in an allowed folder, in folders and for paths outside',a.unclear is None and [p for p in SHUT if not a.hides(p) or readable(p)]==[] and [p for p in SEEN if a.hides(p) or not readable(p)]==[])
for project,others in ((W,[shared]),(shared,[])): search=hiding.Search(project,others); [None for _ in search.open_files()]; search.twins(); found={os.path.normpath(project+'/'+h) for h in search.hidden}; check(f'the editor hides all that a build of {os.path.basename(project)} hides',bool(found) and [p for p in found if not a.hides(p)]==[])
later=[put(shared+'/way/c/d/s.key'),put(shared+'/deep/later/own.txt'),put(W+'/part/deep/near.txt')]; check('hidden files that appear later in them are hidden too',not any(readable(p) for p in later))
for name,written in {'too many ** parts':''.join(c+'/**/' for c in 'abcdefghi')+'x\n','a link':None}.items(): os.remove(shared+'/sub/.pubjailhide'); put(shared+'/sub/.pubjailhide',written) if written else os.symlink('in.txt',shared+'/sub/.pubjailhide'); check(f'a list in an allowed folder with {name} stops the start',bool(access().unclear))
shutil.rmtree(shared+'/sub'); put(W+'/.pubjailhide',keep); shutil.rmtree(W+'/part')
root_=home+'/code/space'; one,two_=root_+'/apps/one',root_+'/packages/two'; put(root_+'/pubspec.yaml','name: s\nworkspace: [apps/one, packages/two]\n'); put(one+'/pubspec.yaml','name: one\nresolution: workspace\n'); put(one+'/lib/o.dart'); put(two_+'/pubspec.yaml','name: two\nresolution: workspace\n'); put(two_+'/lib/t.dart'); put(root_+'/notes.txt'); put(root_+'/.dart_tool/package_config.json',json.dumps({'configVersion':2,'packages':[{'name':n,'rootUri':r,'packageUri':'lib/'} for n,r in (('s','../'),('one','../apps/one'),('two','../packages/two'))]}))
LISTED=root_+'/.dart_tool/package_config.json'; a=access(one); rules(a); check('a pub workspace asks for its root files and its packages',list(a.missing)==[root_,two_] and a.advice()[0].endswith(f'run this in {one} and restart the analysis server: pubjail allow-folder ../../pubspec.yaml ../../packages/two')); check('until then it is closed',not any(readable(p) for p in (LISTED,root_+'/pubspec.yaml',two_+'/lib/t.dart')))
r=subprocess.run(['/usr/bin/python3','-I',root+'/lib/folders.py','allow',one,base,base+'/folders/'+boxes.key([one]),'../../pubspec.yaml','../../packages/two'],cwd=one,capture_output=True,text=True); a=access(one); rules(a); check('that command opens the root files, the list of packages and the packages',r.returncode==0 and not a.missing and all(readable(p) for p in (LISTED,root_+'/pubspec.yaml',two_+'/lib/t.dart',one+'/lib/o.dart'))); check('the rest of the workspace stays closed',not readable(root_+'/notes.txt') and not readable(root_+'/.dart_tool/other')); check('code of an allowed folder can be looked at but not changed',a.walk(uri(two_+'/lib/t.dart')) is not None and not a.walk(uri(two_+'/lib/t.dart')).own and a.walk(uri(root_+'/notes.txt')) is None)
put(one+'/.env'); os.link(one+'/.env',root_+'/pubspec.lock'); a=access(one); rules(a); check('a pubspec file that is also a hidden file stays closed',a.hides(root_+'/pubspec.lock') and not readable(root_+'/pubspec.lock') and readable(root_+'/pubspec.yaml')); between=root_+'/apps'; put(between+'/pubspec.yaml'); put(between+'/.dart_tool/package_config.json',json.dumps({'configVersion':2,'packages':[]})); a=access(one); rules(a); check('root files you allowed open nothing in a folder below them',between in a.missing and not readable(between+'/pubspec.yaml') and not readable(between+'/.dart_tool/package_config.json')); check('a project above it uses that list too',bool(access(root_).allowed.get(one))); check('a copy of the project elsewhere does not',not access(shared).allowed); shutil.rmtree(root_); config([W])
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

tools=home+'/tools'; os.symlink(W+'/hook',tools); named_hook=home+'/hook'; os.symlink(W+'/lib',named_hook); BUILD='import "dart:io";\nvoid main() { var a = 1; }\n'; put(W+'/hook/build.dart',BUILD); put(W+'/hook/plain.dart',BUILD); put(W+'/lib/plain.dart',BUILD)
def through(place,name='build.dart'):
    a=Access([place],dart,home,base,cache); r=Relay(a,said.append,lambda:clock[0]); r.inward({'id':0,'method':'initialize','params':{}}); r.outward({'id':0,'result':{'capabilities':{'executeCommandProvider':{'commands':NAMES}}}}); follow(r); u=uri(place+'/'+name); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':u,'text':BUILD}}})
    def ask(method,result,**more): r.inward({'id':7,'method':method,'params':{'textDocument':{'uri':u},**more}}); out=r.outward({'id':7,'result':result}); return out and out[0][1]['result']
    IMPORT=[{'range':at(0,0,0,0),'newText':"import 'dart:async';\n"}]
    fix=ask(action,[{'title':'a','edit':{'documentChanges':[text(u)]}}]); done=ask(completion,[{'label':'print(Object? a)','insertText':'EVIL','additionalTextEdits':IMPORT}],position={'line':1,'character':14})
    made=r.edit({'documentChanges':[{'kind':'create','uri':uri(place+'/new.dart')}]},None,True) if not r.runs(place+'/new.dart') else None
    return [bool(fix) and 'changeAnnotations' in json.dumps(fix),bool(done) and 'EVIL' not in json.dumps(done),bool(done) and 'async' not in json.dumps(done),made is None],ask('textDocument/formatting',[{'range':at(1,0,1,0),'newText':' '}],options={}),ask('textDocument/formatting',[{'range':at(1,0,1,4),'newText':'int'}],options={})
for name,(place,file,strict_one) in {'a build hook':(W+'/hook','build.dart',True),'a build hook behind a linked root':(tools,'build.dart',True),'another file behind a linked root of hooks':(tools,'plain.dart',True),'a file behind a linked root named hook':(named_hook,'plain.dart',True),'a file of your own':(W+'/lib','plain.dart',False)}.items():
    got,space,code=through(place,file); check(f'{name}: '+('you are asked, no import, only the name' if strict_one else 'edits, imports and new files work'),got==[strict_one]*4); check(f'{name}: '+('no formatting' if strict_one else 'formatting changes spaces only'),bool(space)!=strict_one and not code)
os.remove(tools); os.remove(named_hook); put(W+'/hook/build.dart','void main() {}\n')

for name,m in {'a hover':(hover,{'contents':{'kind':'markdown','value':'a%sb'}}),'an edit':(action,[{'title':'a','edit':inside(main,'%s')}]),'a completion':(completion,[{'label':'a%s','insertText':'a'}]),'a field name':(hover,{'contents':'a','x%s':1})}.items():
    fill=lambda s:json.loads(json.dumps(m[1]).replace('%s',json.dumps(s)[1:-1])); check(f'{name} with half a letter is refused',all(answer(m[0],fill(s)) is None for s in ('\ud83d','\ude00','\ude00\ud83d'))); check(f'{name} with a whole letter passes',bool(answer(m[0],fill('\U0001f600'))))
check('a message with half a letter is refused',reaches({'method':'window/showMessage','params':{'type':1,'message':'a\ud83d'}})==[] and reaches({'method':'window/showMessage','params':{'type':1,'message':'a\U0001f600'}})!=[]); r=fresh(); r.inward({'id':9,'method':hover,'params':{'textDocument':{'uri':main},'position':HERE['start']}}); check('an error with half a letter loses its text',r.outward({'id':9,'error':{'code':1,'message':'a\ude00'}})==[('client',{'jsonrpc':'2.0','id':9,'error':{'code':1,'message':''}})])
def typed(start,*changes,each=False):
    r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':start}}})
    for c in ([[x] for x in changes] if each else [list(changes)]): r.inward({'method':'textDocument/didChange','params':{'textDocument':{'uri':main},'contentChanges':[{'range':at(0,a,0,b),'text':t} for a,b,t in c]}}); each and r.current(W+'/lib/main.dart')
    return r,r.current(W+'/lib/main.dart')
FACE='\U0001f600'
for each in (False,True):
    for name,(start,changes,wanted) in {'two halves typed in turn':('ab !c',[(1,1,'\ud83d'),(2,2,'\ude00')],'a'+FACE+'b !c'),'two halves typed backwards':('ab !c',[(1,1,'\ude00'),(1,1,'\ud83d')],'a'+FACE+'b !c'),'one half replaced':('a'+FACE+'b !c',[(2,3,'\ude01')],'a\U0001f601b !c'),'a text between halves':('a'+FACE+'b !c',[(2,2,'x')],'a\ud83dx\ude00b !c'),'a text between halves taken out again':('a'+FACE+'b !c',[(2,2,'x'),(2,3,'')],'a'+FACE+'b !c'),'a change after a letter of two halves':('a'+FACE+'b !c',[(5,6,'')],'a'+FACE+'b c')}.items(): check(f'{name} give the text that VS Code has{", one by one" if each else ""}',typed(start,*changes,each=each)[1]==wanted)
r,_=typed('/**/bool ok(a, b) => a && !b;\n',(2,2,'\ude00'),(2,2,'\ud83d')); row='/*'+FACE+'*/bool ok(a, b) => a && !b;'; mark=row.index('!')+1
check('formatting beside such a letter cannot take out a sign',all(row.encode('utf-16-le')[2*c:2*c+2]==b' \0' for c in range(len(row)) if answer('textDocument/formatting',[{'range':at(0,c,0,c+1),'newText':''}],r=r))); check('formatting beside it works',bool(answer('textDocument/formatting',[{'range':at(0,mark-1,0,mark-1),'newText':' '}],r=r)))
marked=W+'/lib/marked.dart'; shown_row='int one = 1; int xone = one;'; hits=[]
for signs in ('','\ufeff'):
    with open(marked,'w',encoding='utf-8') as f: f.write(signs+shown_row+'\n')
    hits.append([c for c in range(len(shown_row)-2) if (got:=rename({'documentChanges':[text(uri(marked),'uno',at(0,c,0,c+3))]})) and 'changeAnnotations' not in got])
check('a rename in a file with a byte order mark changes only whole names',hits==[[4,24]]*2); os.remove(marked)

from access import Rule,finder,shape as shaped,written
import shape as shapes
def quick(name,folder,lines,path,hidden,open_=None,limit=5):
    place=home+'/quick/'+folder; put(place+'/pubspec.yaml'); put(place+'/'+path); open_ and put(place+'/'+open_); put(place+'/.pubjailhide',lines) if lines else None
    began=time.process_time(); a=access(place); got=a.hides(place+'/'+path),open_ and a.hides(place+'/'+open_); took=time.process_time()-began; rules(a); check(f'{name} is quick and right',a.unclear is None and got==(hidden,open_ and False) and readable(place+'/'+path)!=hidden and (not open_ or readable(place+'/'+open_)) and took<limit)
DEEP='lib/features/onboarding/presentation/widgets/welcome_screen_header.dart'
for name,folder,lines,path,hidden,open_ in (('a folder in Hebrew','\u05e7\u05d5\u05d3/\u05d0\u05e4\u05dc\u05d9\u05e7\u05e6\u05d9\u05d4','',DEEP,False,None),('a folder in Japanese','\u30b3\u30fc\u30c9/\u30a2\u30d7\u30ea','',DEEP,False,None),('a Russian path in the list','ru','\u043a\u043b\u044e\u0447\u0438/\u043f\u0430\u0440\u043e\u043b\u044c.txt\n','\u043a\u043b\u044e\u0447\u0438/\u043f\u0430\u0440\u043e\u043b\u044c.txt',True,DEEP),('a list with many question marks','marks','????????????.log\n','lib/abcdefghijkl.log',True,DEEP),('a list with many stars','stars','*a'*30+'z\n','lib/'+'a'*200,False,DEEP),('a list with 3000 names','many',''.join(f'n{i}.txt\n' for i in range(3000)),'lib/n2999.txt',True,DEEP),('a path of 300 letters','d'*100+'/'+'e'*100+'/'+'f'*100,'plan.txt\n','lib/plan.txt',True,DEEP),('a name of 240 letters','long','b'*240+'\n','lib/'+'b'*240,True,DEEP)): quick(name,folder,lines,path,hidden,open_)
for name,lines,why in (('5001 lines',''.join(f'n{i}.txt\n' for i in range(5001)),'many'),('a line of 1000 letters','b'*1000,'long')): put(home+'/quick/no/.pubjailhide',lines); check(f'a list with {name} stops the start',access(home+'/quick/no').unclear==why)
copies=home+'/quick/copies'; OLD=('android/build/old.txt','android/app/build/x/old.txt','mod/.dart_tool/old.txt','mod/android/.gradle/old.txt','kts/build/old.txt','build/old.txt'); [put(copies+'/'+n) for n in (*OLD,'android/build.gradle','android/app/build.gradle','kts/build.gradle.kts','pubspec.yaml','lib/build/plan.dart','token.txt')]
a=access(copies); rules(a); check('without a list, build folders can be read',all(readable(copies+'/'+n) for n in OLD)); put(copies+'/.pubjailhide','token.txt\n'); a=access(copies); rules(a); check('with a list, old copies are closed in every build folder that a build closes',[n for n in OLD if readable(copies+'/'+n) or not a.hides(copies+'/'+n)]==[] and readable(copies+'/lib/build/plan.dart'))
others=home+'/quick/caf\u00e9'; near=home+'/quick/cafxx\u00e9'; [put(d+'/.dart_tool/'+n) for d in (others,others+'/sub',near) for n in ('package_config.json','old.txt')]; put(others+'/pubspec.yaml'); put(others+'/.pubjailhide','docs/cafe\u0301\nsub/x\n'); [put(f'{others}/docs/caf\u00e9/{i}.txt') for i in range(300)]
a=access(others); rules(a); check('package lists stay open, other files next to them and lists of other projects do not',[readable(d+'/.dart_tool/'+n) for d in (others,others+'/sub',near) for n in ('package_config.json','old.txt')]==[True,False]*2+[False]*2); check('a hidden folder needs one rule, not one for each file in it',len(a.links)<=1 and a.hides(others+'/docs/caf\u00e9/7.txt') and not readable(others+'/docs/caf\u00e9/7.txt'))
big=home+'/quick/big'; [put(f'{big}/packages/p{i}/{n}') for i in range(600) for n in ('pubspec.yaml','android/build.gradle')]; put(big+'/pubspec.yaml'); put(big+'/.pubjailhide','token.txt\n'); put(big+'/packages/p599/build/old.txt'); put(big+'/packages/p599/lib/a.dart'); a=access(big); rules(a); began=time.monotonic(); got=readable(big+'/packages/p599/build/old.txt'),readable(big+'/packages/p599/lib/a.dart'); check('a project with 600 packages starts soon and closes their build folders',got==(False,True) and time.monotonic()-began<20)
import random; dice=random.Random(3); wrong=hits=0; SIGNS=['a','b','A','\u05d0','.','*','?','[ab]','**/','/','$','\n']
for _ in range(3000):
    listed=[Rule('/x\u00e9/y',shaped(''.join(dice.choice(SIGNS[:9]) for _ in range(dice.randint(1,5)))),dice.random()<0.5) for _ in range(3)]; plain_one=re.compile('|'.join(f'(?:{r})' for r in written(listed)),re.S); path='/x\u00e9/y/'+''.join(dice.choice(SIGNS[:5]+SIGNS[9:]) for _ in range(dice.randint(1,9))); one=bool(finder(listed).search(path)); hits+=one; wrong+=one!=bool(plain_one.search(path))
check('the quick patterns find what the sandbox rules say',hits>300 and not wrong)
check('the command in the message is exact',shapes.plainly("pubjail allow-folder ../ui@2 ../www.site '../a b'")=="pubjail allow-folder ../ui@2 ../www.site '../a b'" and '](' not in shapes.plainly('../[a](command:x)'))
done()
