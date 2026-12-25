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
with open(T+'/editor.sb','a') as f: f.write('(allow process-exec file-test-existence (literal "/bin/ln"))')
got=lambda *c:subprocess.run(jail(*c),capture_output=True,text=True).stdout.split('\n')[:-1]
for n,more in (('map',[]),('lock',[]),('facts',['-framework','IOKit','-framework','CoreFoundation'])): subprocess.run(['/usr/bin/xcrun','clang',*more,'-o',dart+'/bin/'+n,f'{root}/test/editor/{n}.c'],check=True)
SCRIPT='#!/bin/sh\nTOKEN=dummy\n'; put(W+'/lib/open.sh',SCRIPT); put(home+'/tool.sh',SCRIPT); put(W+'/lib/tool.token',SCRIPT); put(W+'/.env',SCRIPT); put(X+'/tmp/own.sh',SCRIPT); STARTED=[W+'/lib/open.sh',X+'/tmp/own.sh',home+'/tool.sh',W+'/lib/tool.token',W+'/.env']; [os.chmod(p,0o755) for p in STARTED]; STARTED+=['/System/Volumes/Data'+p for p in STARTED]
check('without the sandbox, every program file can be mapped',subprocess.run([dart+'/bin/map',*STARTED],capture_output=True,text=True).stdout.count('mapped')==10); check('a program file that cannot be read cannot be mapped or seen either, by both its names',got(dart+'/bin/map',*STARTED)==['mapped 1','exists 1','mapped 2','exists 2']); check('a hidden folder can be seen, or the analysis stops, but nothing in it',got(dart+'/bin/map',W+'/config/private',W+'/build',W+'/config/private/deep/file',W+'/build/x.token',W+'/lib/twin')==['exists 1','exists 2'])
OWN=put(X+'/tmp/owned'); locks=lambda *before:dict(l.split(' ') for l in subprocess.run([*before,dart+'/bin/lock',W+'/lib/open.sh',OWN],capture_output=True,text=True).stdout.split('\n') if l); free=locks(); check('without the sandbox, a program can lock a file that it can read',list(free)==['shared','exclusive','range','own','extents'] and [free[k] for k in ('shared','exclusive','range','own')]==['worked']*4); kept=locks(*jail()); check('a program cannot lock your files, but can lock its own',[kept[k] for k in ('shared','exclusive','range','own')]==['refused']*3+['worked']); check('a program cannot move the contents of a file that it can only read',(free['extents'],kept['extents'])==('worked','refused')); put(W+'/lib/open.sh',SCRIPT); os.chmod(W+'/lib/open.sh',0o755)
check('your files cannot be read by their other name',readable(W+'/lib/open.sh') and not any(readable(p) for p in STARTED[5:])); check('the serial number, users, firmware and network of this Mac cannot be read',subprocess.run([dart+'/bin/facts'],capture_output=True,text=True).stdout.split()==['serial','identity','firmware','routes','interfaces','users'] and got(dart+'/bin/facts')==[])
def linked(path): return subprocess.run(jail('/bin/ln',path,X+'/tmp/'+os.urandom(4).hex()),capture_output=True).returncode==0
check('a secret file cannot be linked into the box',not linked(W+'/.env') and not linked(W+'/lib/NOTES.txt')); put(X+'/tmp/own'); check('a link inside the box can be made',linked(X+'/tmp/own')); rules(a)
later=put(W+'/lib/.env.new'); check('a secret file made later is hidden',not readable(later))
subprocess.run(['/usr/bin/xcrun','clang','-o',dart+'/bin/clone',root+'/test/editor/clone.c'],check=True); closed=W+'/closed'; put(closed+'/.env'); put(closed+'/seen.dart'); far=home+'/closed'; shutil.copytree(closed,far); own_folder=X+'/tmp/closed'; shutil.copytree(closed,own_folder)
for p in (closed,far,own_folder): [subprocess.run(['/usr/bin/xattr','-w',n,'dummy',p+'/'+f],check=True) for n in ('user.dummy','com.apple.ResourceFork') for f in ('.env','seen.dart')]
def cloned(place,jailed=True): out=X+'/tmp/'+os.urandom(4).hex(); os.makedirs(out); r=subprocess.run([*(jail() if jailed else []),dart+'/bin/clone',place,out],capture_output=True,text=True); return dict(l.split(' ') for l in r.stdout.split('\n') if l),sorted(n for n in os.listdir(out) if os.path.exists(f'{out}/{n}/.env'))
WAYS=['at','event','nofollow','open','path']; free,kept_free=cloned(closed,False); check('without the sandbox, a folder with a secret file can be cloned in five ways',kept_free==WAYS and set(free.values())=={'WORKED'})
for name,p in (('a folder of the project',closed),('a folder outside it',far)): got,copies=cloned(p); check(f'{name} with a secret file cannot be cloned',len(got)==8 and copies==[] and all(got[w]=='REFUSED' for w in WAYS)); check(f'the attributes of a secret file in {name} cannot be read',got['note']==got['fork']=='REFUSED' and got['seen']==('WORKED' if p==closed else 'REFUSED'))
got,copies=cloned(own_folder); check('a folder in the box can be cloned',copies==WAYS); shutil.rmtree(closed); shutil.rmtree(far)
check('the pub cache and Flutter can be read',readable(cache+'/hosted/pub.dev/a/lib/a.dart') and readable(T+'/flutter/packages/flutter/f.dart')); check('a secret file in the pub cache is hidden',not readable(cache+'/hosted/pub.dev/a/.env')); check('the rest of your home folder is hidden',not readable(home+'/other.txt'))
r=fresh(); opened=lambda p:r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':uri(p),'text':'x'}}})
check('an open Dart file is sent',opened(W+'/lib/main.dart')); put(W+'/.pubjailhide','Notes.txt\nkeys.dart\n'); r=fresh(); check('an open hidden file is not sent',not opened(W+'/lib/keys.dart')); check('an open file of another kind is not sent',not opened(W+'/lib/data.json'))
sys.path.insert(0,root+'/lib'); import hiding

LIB=put(cache+'/hosted/pub.dev/a/lib/a.dart','class A {}'); SDKFILE=put(T+'/flutter/packages/flutter/f.dart','class F {}'); CORE=put(dart+'/lib/core/list.dart','class L {}'); GIT=put(cache+'/git/dep-1/lib/g.dart','class G {}'); NEAR=put(home+'/code/near/lib/n.dart','class N {}'); FAR=put(home+'/code/client/lib/secret.dart','const k = 1;'); TOKEN=put(home+'/.ssh/id_dummy','KEY')
permit(home+'/code/near'); config([W,home+'/code/near',cache+'/hosted/pub.dev/a',cache+'/git/dep-1']); BOX=base+'/editor/k/box/tmp'; PLAIN=put(BOX+'/plain.dart','class P {}')
for n,to in (('key',TOKEN),('own',W+'/lib/main.dart'),('far',FAR)): os.symlink(to,f'{BOX}/{n}.dart')
os.symlink(W+'/lib',BOX+'/folder'); os.symlink(BOX,home+'/code/way'); os.symlink(W+'/lib/other.dart',W+'/lib/alias.dart'); os.symlink(FAR,W+'/lib/leads-out.dart'); os.symlink(W,home+'/code/short')
CLOSED={'a file of another project':FAR,'a file in the box':PLAIN,'a link in the box to a key':BOX+'/key.dart','a link in the box to the project':BOX+'/own.dart','a folder link in the box to the project':BOX+'/folder/main.dart','a link to the box':home+'/code/way/plain.dart','a link through the box to the project':home+'/code/way/own.dart','a link in the project that leads out':W+'/lib/leads-out.dart','the box by another path':'/System/Volumes/Data'+BOX+'/own.dart','a new file elsewhere':home+'/code/client/lib/new.dart','a link in the project':W+'/lib/alias.dart','the project by a link':home+'/code/short/lib/main.dart','the project in other letters':home+'/code/APP/lib/main.dart','a file in other letters':W+'/lib/MAIN.dart','the project by /System/Volumes':'/System/Volumes/Data'+W+'/lib/main.dart','the project by its number':'/.vol/%d/%d/lib/main.dart'%number_of(os.stat(W)),'a file by its number':'/.vol/%d/%d'%number_of(os.stat(W+'/lib/main.dart'))}
OPENED={'the project':W+'/lib/main.dart','a package':LIB,'a git package':GIT,'Flutter':SDKFILE,'the Dart SDK':CORE,'a folder on your list':NEAR}
ITEM_AT=lambda u:{'name':'a','kind':5,'uri':u,'range':HERE,'selectionRange':HERE}
def passed(method,p,**more):
    r=fresh(False); method in ('textDocument/didChange','textDocument/didSave','textDocument/didClose') and r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':uri(p),'text':'x'}}}); return any(w=='server' for w,_ in r.inward({'id':9,'method':method,'params':{'textDocument':{'uri':uri(p),'text':'x'},'contentChanges':[{'text':'x'}],'text':'x',**more}}))
for name,p in {**CLOSED,**OPENED}.items():
    good_place=name in OPENED; word='is passed on' if good_place else 'stays with you'
    check(f'{name} {word}',all(passed('textDocument/'+m,p)==good_place for m in ('didOpen','didChange','didSave','didClose','hover','definition','documentSymbol','completion','codeAction','rename')))
    check(f'a request that names {name} {word}',all(fresh().inward({'id':9,'method':m,'params':q})[0][0]==('server' if good_place else 'client') for m,q in {'callHierarchy/incomingCalls':{'item':ITEM_AT(uri(p))},'typeHierarchy/supertypes':{'item':ITEM_AT(uri(p))},'workspace/willRenameFiles':{'files':[{'oldUri':main,'newUri':uri(p)}]},'made/up':{'deep':[{'x':'FILE://'[:0]+uri(p)}]}}.items()))
    check(f'news about {name} {word}',bool(fresh().inward({'method':'workspace/didChangeWatchedFiles','params':{'changes':[{'uri':uri(p),'type':2}]}})[0][1]['params']['changes'])==good_place)
    u=uri(p); where={'uri':u,'range':HERE}; linked_to={'targetUri':u,'targetRange':HERE,'targetSelectionRange':HERE}
    got=[answer('textDocument/definition',[where]),answer('textDocument/references',[where,where]),answer('textDocument/implementation',[linked_to]),answer('workspace/symbol',[{'name':'a','kind':5,'location':where}]),answer('textDocument/prepareCallHierarchy',[ITEM_AT(u)]),answer('callHierarchy/incomingCalls',[{'from':ITEM_AT(u),'fromRanges':[HERE]}]),answer('dart/textDocument/super',where),answer('textDocument/codeLens',[{'range':HERE,'command':{'title':'a','command':'dart.goToLocation','arguments':[where]}}]),answer('textDocument/documentLink',[{'range':HERE,'target':u}]),reaches({'method':'textDocument/publishDiagnostics','params':{'uri':u,'diagnostics':[]}}),reaches({'method':'textDocument/publishDiagnostics','params':{'uri':main,'diagnostics':[{'range':HERE,'message':'a','relatedInformation':[{'location':where,'message':'b'}]}]}})[0]['params']['diagnostics'][0]['relatedInformation']]
    check(f'an address in {name} {"stays" if good_place else "is dropped"}',all(bool(g)==good_place for g in got))
r=fresh(); m=r.inward({'method':'workspace/didChangeWorkspaceFolders','params':{'event':{'added':[{'uri':uri(home+'/code/client'),'name':'c'}],'removed':[]}}}); check('a folder added later is not named to the server',m[0][1]['params']['event']['added']==[] and m[1][0]=='client')
r=fresh(); m=r.inward({'id':9,'method':'textDocument/codeAction','params':{'textDocument':{'uri':main},'context':{'diagnostics':[{'message':'a','relatedInformation':[{'location':{'uri':uri(FAR)}}]}]}}}); check('problems that you see elsewhere are not named',m[0][0]=='server' and 'client' not in json.dumps(m[0][1]))
moving=BOX+'/moving.dart'; os.symlink(TOKEN,moving); first=passed('textDocument/didOpen',moving); os.remove(moving); os.symlink(W+'/lib/main.dart',moving); second=passed('textDocument/didOpen',moving); os.remove(moving); put(moving); check('swapping a link in the box changes nothing',not first and not second and not passed('textDocument/didOpen',moving)); config([W])

for n in ('a\u202etrad.dart','a\u2066b.dart','a\u200fb.dart','a\u0085b.dart','a\u2028b.dart','a\x1bb.dart','a\nb.dart','a\x7fb.dart'):
    u=uri(W+'/lib/'+urllib.parse.quote(n)); check(f'the name {ascii(n)} is refused',answer('textDocument/definition',[{'uri':u,'range':HERE}])==[] and rename({'changes':{u:[]}}) is None and sent(perform('refactor.perform',MINE),{'documentChanges':[{'kind':'create','uri':u}]}) is None and not passed('textDocument/didOpen',W+'/lib/'+urllib.parse.quote(n)))
check('a normal foreign name stays',answer('textDocument/definition',[{'uri':uri(W+'/lib/'+urllib.parse.quote('caf\u00e9 \u05d0.dart')),'range':HERE}])!=[])

AUTO={'a bare web address':'see http://x.y/z','a bare address in capitals':'see HTTP://x.y/z','an address without http':'see www.x.y/z','a mail address':'see a.b@x.y','a mail address with its scheme':'see mailto:a@x.y','a file address':'see ftp://x.y/z','an address with a name in it':'see https://a@x.y/z','an odd https address':'see https://x_y/z'}
for name,t in AUTO.items():
    for where,f in places.items(): check(f'{name} in {where} is not a link',not re.search(r'(?i)(http|ftp)://|www\.|mailto:|[\w.]@\w|https://(a@|x_)',f(t)))
BLOCK=re.compile(r'```\n(?:(?!```).)*\n```',re.S); PLAIN_AT={'a hover':lambda v:said_in(v),'a hover in parts':lambda v:said_in([v]),'a completion':docs,'a completion with details':lambda v:answer('completionItem/resolve',{'label':'a','documentation':v})['documentation'],'a label':lambda v:answer('textDocument/inlayHint',[{'position':HERE['start'],'label':'a','tooltip':v}])[0]['tooltip'],'a part of a label':lambda v:answer('textDocument/inlayHint',[{'position':HERE['start'],'label':[{'value':'a','tooltip':v}]}])[0]['label'][0]['tooltip'],'a signature':lambda v:answer('textDocument/signatureHelp',{'signatures':[{'label':'a','documentation':v}]})['signatures'][0]['documentation'],'a parameter':lambda v:answer('textDocument/signatureHelp',{'signatures':[{'label':'a','parameters':[{'label':'a','documentation':v}]}]})['signatures'][0]['parameters'][0]['documentation']}
PICTURES=['<?><img/src=https://127.0.0.1/DATA.png>','a\n```\n<img/src=https://x.y/z.png>','~~~\n<img src=x>','![a](https://x.y/z.png)',*AUTO.values()]
for where,f in PLAIN_AT.items():
    for t in PICTURES:
        for v in ({'kind':'plaintext','value':t},*([t] if 'hover' not in where else [])): out=f(v); check(f'plain text {ascii(t)[:40]} in {where} is shown as code',out['kind']=='markdown' and bool(BLOCK.fullmatch(out['value'])) and not re.search('<[A-Za-z/!?]|!\\[',out['value']))
def cleaned(t):
    t=t.split('## Other resources')[0]; t=re.sub(r'\[:\S+:\]',lambda m:'['+m.group()[2:-2]+']',t)
    for q,n in (('"','material-icons(?:-\\w+)?'),("'",'cupertino-icons')): t=re.sub('(?i)<i class='+q+n+' md-36'+q+r'>[\w\s]+</i> &#x2014;\s+','![i](file:///i.png)\n\n',t)
    return re.sub(r'(?i)(```\w+) +\w+',r'\1',re.sub(r'(?m)(\n\s*\{@.*?\}$)|(^\{@.*?\}\s*\n)|(^\{@.*?\}$)','',t))
def drawn(t): return [p for p in re.sub(r'`(?:(?!\n\n)[^`])*`','',re.sub(r'(?ms)^```.*?(^```$|\Z)','',t)).split('<')[1:] if re.match('[A-Za-z/!?]',p)]
ICON='<i class="material-icons md-36">a</i> &#x2014; '; LATER={'a cut inside code':'`<img src=https://x.y/z.png> ## Other resources`','an icon inside code':f'`{ICON}<img src=https://x.y/z.png>`','an iOS icon inside code':"`<i class='cupertino-icons md-36'>a</i> &#x2014; <img src=https://x.y/z.png>`",'a note line':'a <\n{@x}\nimg src=x>','a name in signs':'[:<img src=x>:]',**{f'{n} {ascii(e)}':t.replace('@END',e) for e in ('\u2028','\u2029','\x85') for n,t in {'code before':'`<img @END{@`}\n src=https://x.y/z.png>','a block before':'```\nx@END{@x}\n```\n\n```\n<img src=https://x.y/z.png>\n```'}.items()}}
for name,t in LATER.items():
    for where in ('hover','plain hover','completion'): out=json.loads(places[where](t))['value']; check(f'{name} in {where} stays harmless after the Dart extension changed it',not re.search('<[A-Za-z/!?]|!\\[|[\x85\u2028\u2029]',out) and not drawn(cleaned(out)) and '![' not in cleaned(out)); check(f'{name} would be harmful as it is',name=='a note line' or ' before ' in name or drawn(cleaned(t))!=[])
check('an address does not become a link when its code is cut',not re.search('http://',re.sub(r'`[^`]*`','',cleaned(said_in(markdown('a `http://x.y ## Other resources`'))['value']))))
check('type arguments in code get a space',said_in(markdown('`Map<String, List<int>>`'))['value']=='`Map< String, List< int>>`' and said_in(markdown('`a < b << 2 <= c`'))['value']=='`a < b << 2 <= c`' and said_in(markdown('<https://dart.dev/a>.'))['value']=='https://dart.dev/a.'); check('a document link has no text of its own',answer('textDocument/documentLink',[{'range':HERE,'target':'https://dart.dev/x','tooltip':'x'}])==[{'range':HERE,'target':'https://dart.dev/x'}])
done()
