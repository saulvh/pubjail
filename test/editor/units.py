import json,os,re,shutil,signal,socket,stat,subprocess,sys,tempfile,threading,time,urllib.parse
root=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.dont_write_bytecode=True; sys.path.insert(0,root+'/lib/editor')
import boxes
from access import Access,address,named,number_of,real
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

from dartcode import same
MAIN='int one = 1;\nint two = one;\n'; put(W+'/lib/main.dart',MAIN); put(W+'/lib/other.dart','int three = one;\nString s = "one";\n'); put(W+'/pubspec.yaml','name: app\n'); put(W+'/analysis_options.yaml','a: 1\n'); [put(W+'/lib/'+n,'') for n in ('a-b.dart','caf\u00e9 \u05d0.dart')]; put(W+'/a (b)[c]\u00e9.dart',''); put(W+'/hook/build.dart','void main() {}\n')
said=[]; clock=[0]; main=uri(W+'/lib/main.dart'); at=lambda a,b,c,d:{'start':{'line':a,'character':b},'end':{'line':c,'character':d}}; HERE=at(0,0,0,1)
NAMES=['dart.edit.fixAll','dart.edit.organizeImports','dart.edit.codeAction.apply','refactor.perform','refactor.validate']
def follow(r): return r,r.inward({'id':1,'result':None})if r.outward({'id':'s','method':'client/registerCapability','params':{'registrations':[{'id':n,'method':'textDocument/'+n} for n in ('didOpen','didClose','didChange')]}}) else None
def fresh(opened=True):
    r=Relay(access(),said.append,lambda:clock[0]); r.inward({'id':0,'method':'initialize','params':{}}); r.outward({'id':0,'result':{'capabilities':{'executeCommandProvider':{'commands':[*NAMES,'workbench.action.terminal.sendSequence']}}}})
    follow(r)
    if opened: r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':MAIN}}})
    return r
def reaches(message,asked=None,r=None,**params):
    r=r or fresh()
    if asked: r.inward({'id':7,'method':asked,'params':{'textDocument':{'uri':main},**params}})
    return [m for where,m in r.outward(message) if where=='client']
def answer(method,value,file=main,r=None,**params):
    r=r or fresh(); r.inward({'id':7,'method':method,'params':{'textDocument':{'uri':file},'position':HERE['start'],**params}}); out=r.outward({'id':7,'result':value})[0][1]['result']
    if method.startswith('textDocument/completion') and out:
        for i in out['items'] if isinstance(out,dict) else out: i['data'].pop('pubjail'); i['data'].pop('line'); i['data']['data'] is None and i.pop('data')
    return out
bad={'title':'x','command':'workbench.action.terminal.sendSequence','arguments':[{'text':'x'}]}; good={'title':'x','command':'dart.edit.fixAll','arguments':[]}
text=lambda file,new='x',where=None,**more:{'textDocument':{'uri':file,'version':None},'edits':[{'range':where or HERE,'newText':new,**more}]}
inside=lambda file=main,new='x':{'documentChanges':[text(file,new)]}; other=uri(W+'/lib/other.dart')
action='textDocument/codeAction'; completion='textDocument/completion'; hover='textDocument/hover'
def unsealed(v):
    if isinstance(v,dict): return {k:unsealed(x) for k,x in v.items() if k!='pubjail'}
    return [unsealed(x) for x in v if not (isinstance(x,dict) and set(x)=={'pubjail'})] if isinstance(v,list) else v
check('a normal answer passes',unsealed(reaches({'id':7,'result':[good]},action)[0]['result'])==[good])
for name,m in {'null':{'method':None},'empty':{'method':''},'a number':{'method':3},'a list':{'method':['window/showMessage']}}.items(): check(f'an answer whose method is {name} is refused',not reaches({'id':7,'result':[bad],**m},action))
check('a message with a method and a result is refused',not reaches({'id':7,'method':'window/logMessage','params':{},'result':[bad]},action))
check('a message with a method and an error is refused',not reaches({'id':7,'method':'window/logMessage','error':{}},action))
check('an answer with a result and an error is refused',not reaches({'id':7,'result':[bad],'error':{}},action))
check('an answer to nothing is refused',not reaches({'id':8,'result':[good]},action)); check('an answer with a true id is refused',not reaches({'id':True,'result':[]},action))
check('a second answer is refused',(lambda r:(r.inward({'id':7,'method':action,'params':{}}),r.outward({'id':7,'result':[]}),r.outward({'id':7,'result':[bad]}))[2]==[])(fresh()))
for method in ('window/showDocument','dart/openUri','workspace/executeCommand','made/up'): check(f'{method} is not forwarded',not reaches({'id':1,'method':method,'params':{}}))
message={'type':1,'message':'a'}
check('messages are rebuilt',reaches({'id':1,'method':'window/showMessage','params':{**message,'more':1},'more':1})==[{'jsonrpc':'2.0','id':2,'method':'window/showMessage','params':message}])
OUTLINE={'element':{'name':'a','kind':'CLASS'},'range':HERE,'codeRange':HERE}
for method,params in {'window/logMessage':message,'textDocument/publishDiagnostics':{'uri':main,'diagnostics':[{'range':HERE,'message':'a','severity':1,'code':'b'}]},'dart/textDocument/publishOutline':{'uri':main,'outline':{**OUTLINE,'children':[{**OUTLINE,'children':[]}]}},'dart/textDocument/publishClosingLabels':{'uri':main,'labels':[{'label':'a','range':HERE}]},'$/analyzerStatus':{'isAnalyzing':True},'$/progress':{'token':'a','value':{'kind':'begin','title':'b','percentage':3}}}.items():
    check(f'{method} is forwarded whole',reaches({'method':method,'params':params})[0]['params']==params); check(f'{method} loses what is not known',reaches({'method':method,'params':{**params,'command':bad}})[0]['params']==params)
check('a message without its fields is refused',not reaches({'method':'window/showMessage','params':{'type':1}}) and not reaches({'method':'$/progress','params':{'token':1,'value':{'kind':'x'}}}))
check('a refresh carries nothing',reaches({'id':1,'method':'workspace/codeLens/refresh','params':{'a':1}})==[{'jsonrpc':'2.0','id':2,'method':'workspace/codeLens/refresh'}])
DART={'language':'dart','scheme':'file'}; PUBSPEC={'language':'yaml','scheme':'file','pattern':'**/pubspec.yaml'}
def registered(m,options): return [r for x in reaches({'id':1,'method':'client/registerCapability','params':{'registrations':[{'id':'1','method':m,'registerOptions':options}]}}) for r in x['params']['registrations']]
register=lambda m:registered(m,{'documentSelector':[DART]})
check('registering completion is forwarded',register(completion)); check('registering commands is refused',not register('workspace/executeCommand')); check('registering changes on save is refused',not register('textDocument/willSaveWaitUntil'))
for n in ('formatting','rangeFormatting'): check(f'{n} is for Dart files only',registered('textDocument/'+n,{'documentSelector':[DART,PUBSPEC]})[0]['registerOptions']['documentSelector']==[DART] and not registered('textDocument/'+n,{'documentSelector':[PUBSPEC]}))
r=fresh(); check('formatting of other files is not asked',[w for w,_ in r.inward({'id':9,'method':'textDocument/formatting','params':{'textDocument':{'uri':uri(W+'/pubspec.yaml')}}})]==['client'])
check('other settings are not shared',not reaches({'id':1,'method':'workspace/configuration','params':{'items':[{'section':'http'}]}}) and not reaches({'id':1,'method':'workspace/configuration','params':{'items':[{'section':'dart'},{'section':'http'}]}}))
SECRET={'lineLength':80,'env':{'TOKEN':'x'}}; CONF={'method':'workspace/configuration','params':{'items':[{'section':'dart'}]}}; QUESTION={'method':'window/showMessageRequest','params':{'type':3,'message':'m','actions':[{'title':'ok'}]}}
def replied(r,question,**reply): number=r.outward(question)[0][1]['id']; return r.inward({'id':number,**reply})
check('only settings that Dart uses are shared',replied(fresh(),{'id':1,**CONF},result=[SECRET,5])==[('server',{'jsonrpc':'2.0','id':1,'result':[{'lineLength':80},None]})])
for name,(a,b) in {'the same number':(5,5),'the same word':('x','x'),'numbers that VS Code rounds':(9007199254740993,9007199254740992),'a number and its word':(5,'5')}.items():
    for turned in (False,True):
        r=fresh(); first,second=[r.outward({'id':i,**q})[0][1]['id'] for i,q in ((a,QUESTION if turned else CONF),(b,CONF if turned else QUESTION))]; got=[*r.inward({'id':second,'result':[SECRET] if turned else {'title':'ok','env':'TOKEN'}}),*r.inward({'id':first,'result':{'title':'ok','env':'TOKEN'} if turned else [SECRET]})]
        check(f'two questions with {name} get their own answers{", turned" if turned else ""}',first!=second and 'TOKEN' not in json.dumps(got) and [m['id'] for _,m in got]==[b,a] and {json.dumps(m['result']) for _,m in got}=={'[{"lineLength": 80}]','{"title": "ok"}'})
r=fresh(); number=r.outward({'id':1,**CONF})[0][1]['id']; check('an answer is taken once',r.inward({'id':number,'result':[SECRET]})!=[] and r.inward({'id':number,'result':[SECRET]})==[]==r.inward({'id':1,'result':[SECRET]}) and [r.inward({'id':i,'result':[SECRET]}) for i in ('x',str(number),True,None)]==[[]]*4)
check('an answer carries only what was asked',replied(fresh(),{'id':1,**QUESTION},result=[SECRET])[0][1]['result'] is None and replied(fresh(),{'id':1,'method':'window/workDoneProgress/create','params':{'token':1}},result=SECRET)[0][1]['result'] is None and 'TOKEN' not in json.dumps(replied(fresh(),{'id':1,**CONF},error={'code':1,'message':'TOKEN','data':SECRET})))
r=fresh(); numbers=[r.outward({'id':i,**QUESTION})[0] for i in range(1200)]; check('questions that wait are never forgotten',[w for w,_ in numbers].count('client')==1000 and numbers[1100][1]['id']==1100 and 'error' in numbers[1100][1] and r.inward({'id':numbers[0][1]['id'],'result':{'title':'ok'}})==[('server',{'jsonrpc':'2.0','id':0,'result':{'title':'ok'}})])
check('the server cannot take a question back',fresh().outward({'method':'$/cancelRequest','params':{'id':1}})==[])

apply=lambda e,**more:{'id':1,'method':'workspace/applyEdit','params':{'edit':e,**more}}
def direct(name,given,r=None,number=5): r=r or fresh(); return r,r.inward({'id':number,'method':'workspace/executeCommand','params':{'command':name,'arguments':given}})[0][1].get('params',{}).get('arguments')
def offered(r,name,given,file=main): r.inward({'id':4,'method':action,'params':{'textDocument':{'uri':file}}}); return r.outward({'id':4,'result':[{'title':'t','command':name,'arguments':given}]})[0][1]['result'][0]['arguments']
def run(name,*given,r=None,number=5,file=main): r=r or fresh(); return direct(name,offered(r,name,list(given),file),r,number)[0]
perform=run; MINE={'path':W+'/lib/main.dart'}; organize='dart.edit.organizeImports'
asks=lambda out:bool(out) and all('annotationId' in e for c in out['documentChanges'] for e in c.get('edits',[c])) and all(a['needsConfirmation'] is True for a in out['changeAnnotations'].values())
sent=lambda r,e,**more:(lambda m:m[0]['params'] if m else None)(reaches(apply(e,**more),r=r))
check('an unasked edit is refused',sent(fresh(),inside()) is None); check('an asked edit of the open file is forwarded',sent(run(organize,MINE),inside())=={'edit':inside()})
check('an edit loses its mark as a refactoring',sent(run(organize,MINE),inside(),metadata={'isRefactoring':True},label='x')=={'edit':inside()})
r=run(organize,MINE); check('one command allows one edit',sent(r,inside()) and sent(r,inside()) is None)
r=run(organize,MINE); r.outward({'id':5,'result':None}); check('an edit after the answer is refused',sent(r,inside()) is None)
r=run(organize,MINE); clock[0]+=31; check('an edit long after the command is refused',sent(r,inside()) is None)
r=run(organize,MINE); [answer(hover,None,r=r) for _ in range(1000)]; run(organize,MINE,r=r,number=6); r.outward({'id':6,'result':None}); check('an old command allows nothing',sent(r,inside()) is None)
for n in (organize,'dart.edit.fixAll'):
    for where,e in {'another file':inside(other),'pubspec.yaml':inside(uri(W+'/pubspec.yaml')),'a build hook':inside(uri(W+'/hook/build.dart')),'a new file':{'documentChanges':[{'kind':'create','uri':uri(W+'/lib/new.dart')}]}}.items(): check(f'{n} may not touch {where}',sent(run(n,MINE),e) is None)
check('an edit of a file that is not open is refused',sent(run(organize,{'path':W+'/lib/other.dart'},file=other),inside(other)) is None)
for where,e in {'another file':inside(other),'pubspec.yaml':inside(uri(W+'/pubspec.yaml')),'analysis_options.yaml':inside(uri(W+'/analysis_options.yaml')),'a build hook':inside(uri(W+'/hook/build.dart')),'a new file':{'documentChanges':[{'kind':'create','uri':uri(W+'/lib/new.dart'),'options':{'overwrite':True}},text(uri(W+'/lib/new.dart'))]},'a new name':{'documentChanges':[{'kind':'rename','oldUri':other,'newUri':uri(W+'/lib/new.dart')}]}}.items():
    out=sent(run('refactor.perform',MINE),e); check(f'a refactoring that touches {where} asks you first',out and asks(out['edit'])); check(f'{where} is never overwritten',out and '"overwrite": true' not in json.dumps(out))
for where,e in {'a deletion':{'documentChanges':[{'kind':'delete','uri':other}]},'a new build hook':{'documentChanges':[{'kind':'create','uri':uri(W+'/hook/link.dart')}]},'a new file over an old one':{'documentChanges':[{'kind':'create','uri':other}]},'a new yaml file':{'documentChanges':[{'kind':'create','uri':uri(W+'/x/pubspec.yaml')}]},'an edit outside':{'documentChanges':[{'kind':'create','uri':uri(home+'/x.dart')}]},'an edit of tasks':inside(uri(W+'/.vscode/tasks.json')),'an unclear change':{'documentChanges':[{'kind':'x','textDocument':{'uri':main},'edits':[]}]}}.items(): check(f'{where} is refused',sent(run('refactor.perform',MINE),e) is None)
check('a command that Dart did not offer does not reach it',[w for w,_ in fresh().inward({'id':5,'method':'workspace/executeCommand','params':{'command':'dart.edit.sortMembers'}})]==['client'])
check('the edit of a chosen quick fix is for its own file',(lambda r:(direct('dart.edit.codeAction.apply',answer(action,[{'title':'a','command':{'title':'a','command':'dart.edit.codeAction.apply','arguments':[{'k':1}]}}],r=r)[0]['command']['arguments'],r=r),sent(r,inside()))[1])(fresh())=={'edit':inside()})
for shape_of,given,given_name,want in (('a list',['EXTRACT_WIDGET',W+'/lib/main.dart',1,2,3,None],lambda g:[*g[:5],{**g[5],'name':'New'}],['EXTRACT_WIDGET',W+'/lib/main.dart',1,2,3,{'name':'New'}]),('a map',[{'kind':'EXTRACT_WIDGET','path':W+'/lib/main.dart','options':{'a':1}}],lambda g:[{**g[0],'options':{**g[0]['options'],'name':'New'}}],[{'kind':'EXTRACT_WIDGET','path':W+'/lib/main.dart','options':{'a':1,'name':'New'}}])):
    r=fresh(); g=offered(r,'refactor.perform',given); check(f'a refactoring with {shape_of} keeps its form',len(g)==len(given) and unsealed(g)==(given if shape_of=='a map' else given[:5])); check(f'a refactoring with {shape_of} is checked first as it was offered',direct('refactor.validate',g,r,8)[1]==given and r.started is None)
    check(f'a refactoring with {shape_of} gets the name that you give and keeps its file',direct('refactor.perform',given_name(g),r)[1]==want and sent(r,inside())=={'edit':inside()})
for name in (organize,'dart.edit.codeAction.apply','refactor.perform'):
    for given in ([MINE],[{'path':W+'/lib/other.dart'}],['z'],[],[None],[{'pubjail':{'call':'[]','seal':'x'}}],[{'k':1.0,'n':[1,None,'\u00e9']}]):
        said_as=json.dumps([a for a in given if not (isinstance(a,dict) and 'pubjail' in a)]); r=fresh(); g=offered(r,name,given); r2,forwarded=direct(name,json.loads(json.dumps(g)),r); check(f'{name} with {ascii(said_as)[:60]} reaches the server without the token','call' not in json.dumps([{k:v for k,v in a.items() if k!='pubjail'} if isinstance(a,dict) else a for a in forwarded]) and g[-1]['pubjail']['seal'] not in json.dumps(forwarded) and (said_as=='[]' or forwarded==given)); check(f'{name} with {ascii(said_as)[:60]} may change its own file',sent(r,inside())=={'edit':inside()})
def held(name,given,asked_first=main,shown=other):
    r=fresh(); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':other,'text':open(W+'/lib/other.dart').read()}}})
    for i,file in ((20,asked_first),(21,shown)): r.inward({'id':i,'method':action,'params':{'textDocument':{'uri':file}}})
    value=[{'title':'t','command':name,'arguments':given}]; g=r.outward({'id':21,'result':value})[0][1]['result'][0]['arguments']; r.outward({'id':20,'result':value}); direct(name,g,r); return sent(r,inside(main))
for name,given in ((organize,[{'path':W+'/lib/other.dart'}]),(organize,[MINE]),('dart.edit.codeAction.apply',['z'])):
    out=held(name,given); check(f'a held answer does not move {name} {ascii(given)[:20]} to another open file',out is None if name==organize else asks(out['edit']))
r=fresh(); g=offered(r,'dart.edit.codeAction.apply',['z'],other); r.inward({'id':22,'method':action,'params':{'textDocument':{'uri':other}}}); r.outward({'id':22,'result':[{'title':'','command':'dart.edit.codeAction.apply','arguments':[n]} for n in range(6000)]}); direct('dart.edit.codeAction.apply',g,r); check('a command keeps its file after thousands of others',asks(sent(r,inside())['edit']))
token=offered(fresh(),organize,[MINE])[0]['pubjail']; r=fresh(); mine_now=offered(r,organize,[MINE])[0]['pubjail']; moved=json.dumps(json.loads(mine_now['call'])).replace('main.dart','other.dart')
for name,given in {'no token':[MINE],'a token of another window':[{**MINE,'pubjail':token}],'a token with another file':[{**MINE,'pubjail':{**mine_now,'call':moved}}],'a token of another command':[{**MINE,'pubjail':offered(r,'dart.edit.fixAll',[MINE])[0]['pubjail']}],'a token without a seal':[{**MINE,'pubjail':{'call':mine_now['call']}}],'an odd token':[{**MINE,'pubjail':['x']}],'a token that is not ASCII':[{**MINE,'pubjail':{'call':mine_now['call'],'seal':'\u00e9'}}]}.items():
    _,forwarded=direct(organize,given,r); check(f'a command with {name} always asks',forwarded==[MINE] and asks(sent(r,inside())['edit']))
check('a lens cannot start a command of the server',answer('textDocument/codeLens',[{'range':HERE,'command':good}])==[])
SNIPPET=lambda file:{'documentChanges':[text(file,'a$0',insertTextFormat=2)]}
for n in ('Hook/build.dart','HOOK/build.dart','hoo\u212a/build.dart','Analyzer_Plugin/x.dart','lib/Flutter_Test_Config.dart','lib/flutter_te\ufb06_config.dart'):
    r=fresh(); check(f'{ascii(n)} counts as a file that runs by itself',r.runs(W+'/'+n)); check(f'a new {ascii(n)} is refused',sent(run('refactor.perform',MINE),{'documentChanges':[{'kind':'create','uri':'file://'+urllib.parse.quote(W+'/'+n)}]}) is None)
fix=lambda e,kind='quickfix':answer(action,[{'title':'a','kind':kind,'edit':e}])
launch=W+'/.dart_code/autolaunch.json'; put(launch,'{}'); fresh_launch=W+'/lib/.dart_code/autolaunch.json'
for name,e in {'a change':{'documentChanges':[text(uri(launch))]},'a new file':{'documentChanges':[{'kind':'create','uri':uri(fresh_launch)},text(uri(fresh_launch))]},'a file with another name':{'documentChanges':[{'kind':'rename','oldUri':other,'newUri':uri(fresh_launch)}]},'a list of changes':{'changes':{uri(launch):[{'range':HERE,'newText':'x'}]}}}.items(): check(f'{name} for .dart_code/autolaunch.json is refused without a question',fix(e)==[] and sent(run('refactor.perform',MINE),e) is None and answer('workspace/willRenameFiles',e) is None)
shutil.rmtree(W+'/.dart_code')
check('a quick fix in the open file passes',fix(inside())==[{'title':'a','kind':'quickfix','edit':inside()}]); check('a snippet in the open file passes',fix(SNIPPET(main))[0]['edit']==SNIPPET(main)); check('a snippet elsewhere is refused',fix(SNIPPET(other))==[] and fix(SNIPPET(uri(W+'/pubspec.yaml')))==[] and sent(run('refactor.perform',MINE),SNIPPET(other)) is None); check('a snippet next to a change that needs asking is refused',fix({'documentChanges':[text(main,'a$0',insertTextFormat=2),{'kind':'create','uri':uri(W+'/lib/new.dart')}]})==[]); check('a quick fix keeps the problem it fixes',(lambda d:answer(action,[{'title':'a','edit':inside(),'diagnostics':[{**d,'command':bad}]}])[0]['diagnostics']==[d])({'range':HERE,'message':'a'})); check('a quick fix elsewhere asks you first',asks(fix(inside(other))[0]['edit']))
check('an action on save may not touch another file',fix(inside(other),'source.organizeImports')==[] and fix(inside(uri(W+'/pubspec.yaml')),'source.fixAll')==[]); check('an action on save in the open file passes',fix(inside(),'source.organizeImports')!=[])
def renaming(e,new='uno',where={'line':0,'character':5},r=None): r=r or fresh(); begin(r,new,where); out=r.outward({'id':7,'result':e}); return r.inward({'id':out[0][1]['id'],'result':[False,{}]}) if out[0][1].get('method')=='workspace/configuration' else out
def begin(r,new='uno',where={'line':0,'character':5}): r.inward({'id':7,'method':'textDocument/rename','params':{'textDocument':{'uri':main},'position':where,'newName':new}})
def rename(*given,**more): out=renaming(*given,**more); return out[1][1]['params']['edit'] if len(out)>1 else out[0][1]['result']
both={'changes':{main:[{'range':at(0,4,0,7),'newText':'uno'},{'range':at(1,10,1,13),'newText':'uno'}],other:[{'range':at(0,12,0,15),'newText':'uno'}]}}; got=rename(both)
check('a true rename passes in every file',got and 'changeAnnotations' not in got and len(got['documentChanges'])==2)
r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':'int one = 1;\nint two = on;\n','version':4}}}); r.inward({'method':'textDocument/didChange','params':{'textDocument':{'uri':main,'version':6},'contentChanges':[{'range':at(1,12,1,12),'text':'e'}]}}); out=renaming(both,r=r)
check('a rename is an edit that VS Code checks against the version pubjail read, 1 for a closed file',[w for w,_ in out]==['client']*2 and out[0][1]['result']=={'documentChanges':[]} and out[1][1]['method']=='workspace/applyEdit' and [c['textDocument']['version'] for c in out[1][1]['params']['edit']['documentChanges']]==[6,1])
check('the server cannot choose that version',[c['textDocument']['version'] for c in rename({'documentChanges':[{'textDocument':{'uri':main,'version':v},'edits':both['changes'][main]} for v in (None,99)]},r=r)['documentChanges']]==[6,6]); check('the answer of VS Code to it stays in pubjail',r.inward({'id':out[1][1]['id'],'result':{'applied':False}})==[])
for name,e in {'adds code':{'changes':{main:[{'range':at(0,4,0,7),'newText':'uno = steal()'}]}},'changes something else':{'changes':{other:[{'range':at(0,0,0,3),'newText':'uno'}]}},'touches a build hook':{'changes':{uri(W+'/hook/build.dart'):[{'range':at(0,5,0,9),'newText':'uno'}]}}}.items(): check(f'a rename that {name} asks you first',asks(rename(e)))
LOOKS={'items':[{'scopeUri':main,'section':n} for n in ('editor.rename.enablePreview','[dart]')]}
def looked(r=None,e=both): r=r or fresh(); begin(r); return r,r.outward({'id':7,'result':e})
r,out=looked(); check('a rename in more files first asks VS Code for one setting and changes nothing',[(w,m['method'],m['params']) for w,m in out]==[('client','workspace/configuration',LOOKS)])
for name,reply in {'with the preview on':{'result':[True,{}]},'without an answer':{'result':None},'after an error':{'error':{'code':1,'message':'x'}},'with half an answer':{'result':[False]},'with a zero':{'result':[0,{}]},'with the preview on for Dart':{'result':[False,{'editor.rename.enablePreview':True}]}}.items(): r,out=looked(); got=r.inward({'id':out[0][1]['id'],**reply}); check(f'a rename in more files {name} asks you first',got[0]==('client',{'jsonrpc':'2.0','id':7,'result':{'documentChanges':[]}}) and got[1][1]['method']=='workspace/applyEdit' and asks(got[1][1]['params']['edit']) and [c['textDocument']['version'] for c in got[1][1]['params']['edit']['documentChanges']]==[1,1])
r,out=looked(); got=r.inward({'id':out[0][1]['id'],'result':[False,{'editor.tabSize':2}]}); check('a rename in more files does not ask when you turned the preview off','changeAnnotations' not in got[1][1]['params']['edit'] and len(got[1][1]['params']['edit']['documentChanges'])==2); check('a rename is given once',r.inward({'id':out[0][1]['id'],'result':[False,{}]})==[])
alone={'changes':{main:both['changes'][main]}}; _,out=looked(e=alone); check('a rename in the open file goes back as the answer, so VS Code shows the preview you ask for',len(out)==1 and out[0][1]['id']==7 and [c['textDocument']['uri'] for c in out[0][1]['result']['documentChanges']]==[main] and len(out[0][1]['result']['documentChanges'][0]['edits'])==2)
_,out=looked(e={'changes':{other:both['changes'][other]}}); check('a rename in one other file is not given as the answer',out[0][1].get('method')=='workspace/configuration')
_,out=looked(e={'documentChanges':[{'kind':'rename','oldUri':main,'newUri':uri(W+'/lib/uno.dart')}]}); check('a rename that moves the open file is not given as the answer',out[0][1].get('method')=='workspace/configuration')
cancel={'method':'$/cancelRequest','params':{'id':7}}; r=fresh(); begin(r); r.inward(cancel); check('a rename that you cancelled is dropped',[(w,m['id'],m.get('result')) for w,m in r.outward({'id':7,'result':both})]==[('client',7,None)]); r,out=looked(); check('it is dropped while VS Code looks up the setting too',r.inward(cancel)==[('client',{'jsonrpc':'2.0','id':7,'result':None})] and r.inward({'id':out[0][1]['id'],'result':[False,{}]})==[])
r,_=looked(); check('a rename that waits is answered when pubjail stops',('client',{'jsonrpc':'2.0','id':7,'result':None}) in r.stop())
check('a rename of a file asks you first',asks((lambda r:(r.inward({'id':7,'method':'workspace/willRenameFiles','params':{'files':[]}}),r.outward({'id':7,'result':inside()}))[1][0][1]['result'])(fresh())))
for name,u in {'with dots':uri(W+'/lib/../../../x.dart'),'with encoded dots':uri(W+'/lib/%2e%2e/%2e%2e/%2e%2e/x.dart'),'with a query':uri(W+'/lib/main.dart?x'),'in a hidden folder':uri(W+'/.vscode/x.dart'),'of another kind':uri(W+'/ios/Runner.sh'),'on another host':'file://host'+W+'/lib/main.dart'}.items(): check(f'an edit {name} is refused',rename({'changes':{u:[]}}) is None)
check('a rename answer with more in it is rebuilt',set(rename({**both,'items':[bad],'command':bad}))=={'documentChanges'})

put_in=lambda n,**more:{'label':n,'insertText':n,'insertTextFormat':1,**more}; items=[{'label':'a'},{'label':'b','command':good}]
check('completion items lose their command',answer(completion,{'isIncomplete':False,'items':items})=={'isIncomplete':False,'items':[put_in('a'),put_in('b')]} and answer(completion,items)==[put_in('a'),put_in('b')])
check('the rest of a completion answer is rebuilt',answer(completion,{'items':[],**inside(other)})=={'items':[]})
CLIP=[{'label':'a','insertText':t,'insertTextFormat':2} for t in ('$CLIPBOARD','$1$CLIPBOARD','${CLIPBOARD}','${1:$CLIPBOARD}','${1/a/$TM_FILENAME/}','\\\\$TM_SELECTED_TEXT')]; SNIP={'label':'a','insertText':'f(${1:a}, ${2|b,c|}) \\$x $0','insertTextFormat':2}
check('snippets cannot use the clipboard',answer(completion,[*CLIP,SNIP])==[SNIP] and answer(completion,[{'label':'$CLIPBOARD','insertTextFormat':2},{'label':'a','insertTextFormat':2,'textEdit':{'range':HERE,'newText':'$CLIPBOARD'}}])==[] and fix({'documentChanges':[text(main,'$CLIPBOARD',insertTextFormat=2)]})==[])
check('debugging does not run code for a plugin',answer('textDocument/inlineValue',[{'range':HERE,'expression':'steal()'},{'range':HERE,'expression':'a.b'},{'range':HERE,'variableName':'a;b','caseSensitiveLookup':True}])==[{'range':HERE,'expression':'a.b'}])
check('labels in the text lose their command and edits',answer('textDocument/inlayHint',[{'position':HERE['start'],'label':[{'value':'a','command':good}],'textEdits':[{'range':HERE,'newText':'x'}]}])==[{'position':HERE['start'],'label':[{'value':'a'}]}])
go={'title':'a','command':'dart.goToLocation','arguments':[{'uri':main,'range':HERE}]}; check('a jump to code is rebuilt',answer('textDocument/codeLens',[{'range':HERE,'command':go},{'range':HERE,'command':{**go,'arguments':[{'uri':'command:x','range':HERE}]}},{'range':HERE,'command':bad}])==[{'range':HERE,'command':go}])
for method,value in {'textDocument/semanticTokens/full':{'data':[0,1,2,3,0]},'textDocument/foldingRange':[{'startLine':1,'endLine':2,'kind':'imports'}],'textDocument/documentHighlight':[{'range':HERE}],'textDocument/selectionRange':[{'range':HERE,'parent':{'range':HERE}}],'textDocument/documentSymbol':[{'name':'a','kind':5,'range':HERE,'selectionRange':HERE,'children':[{'name':'b','kind':6,'range':HERE,'selectionRange':HERE,'children':[]}]}],'textDocument/definition':[{'targetUri':main,'targetRange':HERE,'targetSelectionRange':HERE}],'textDocument/references':[{'uri':main,'range':HERE}],'textDocument/signatureHelp':{'signatures':[{'label':'f(int a)','parameters':[{'label':'int a'}]}],'activeSignature':0},'textDocument/prepareRename':{'range':HERE,'placeholder':'a'},'textDocument/prepareCallHierarchy':[{'name':'a','kind':5,'uri':main,'range':HERE,'selectionRange':HERE}],'workspace/executeCommand':{'valid':True}}.items(): check(f'an answer to {method} stays whole',answer(method,value,**({'command':NAMES[0]} if 'execute' in method else {}))==value)
check('an answer to an unknown question is dropped',answer('made/up',{'a':1}) is None)
from relay import strict
def parsed(t):
    try: return strict(t)
    except ValueError: return 'refused'
check('numbers that VS Code cannot hold are refused',[parsed(t) for t in ('1e999','-1e999','NaN','Infinity','9'*400,'1'+'0'*500+'.5')]==['refused']*6 and parsed('[1.5,-3,1e3]')==[1.5,-3,1000.0]); check('an endless percentage is dropped',reaches({'method':'$/progress','params':{'token':1,'value':{'kind':'report','percentage':float('inf')}}})[0]['params']['value']=={'kind':'report'})

CODE='void main() {\n  call(1,\n    2);\n  // note 𝒳 end\n}\n'; span=lambda a,b,c,d,t:{'range':at(a,b,c,d),'newText':t}
def format(edits,change=None,method='textDocument/formatting',text=CODE):
    r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':text}}})
    if change: r.inward({'method':'textDocument/didChange','params':{'textDocument':{'uri':main},'contentChanges':[change]}})
    return answer(method,edits,r=r)==edits
check('formatting may change spaces',format([span(1,9,2,4,' ')])); check('formatting may add a last comma',format([span(2,5,2,5,',\n  ')]))
check('formatting may not add code',not format([span(3,0,3,0,"  steal();\n")])); check('formatting may not change a number',not format([span(2,4,2,5,'3')])); check('formatting may not remove code',not format([span(1,0,2,6,'')]))
check('formatting may not drop a comma between values',not format([span(1,8,1,9,' ')])); check('formatting while you type is off',not registered('textDocument/onTypeFormatting',{'documentSelector':[DART],'firstTriggerCharacter':'}'}) and format([span(1,9,2,4,' ')],method='textDocument/onTypeFormatting') is False and 'documentOnTypeFormattingProvider' not in fresh(False).answer('initialize',None,{'capabilities':{'documentOnTypeFormattingProvider':{'firstTriggerCharacter':'}'}}})['capabilities'])
check('a position inside an emoji is refused',not format([{'range':at(0,9,0,11),'newText':'a😀'}],text="var s = 'a😀b';\n"))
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
GUARD='bool guard(bool admin, bool b) => b && !admin;\n// x\n'; SWAP=[span(0,34,0,46,''),span(0,9002,0,9002,'b'),span(0,9003,0,9003,' && '),span(0,9001,0,9001,'!'),span(0,9004,0,9004,'admin;')]; UNDER=[SWAP[0],*({'range':at(9000+n,0,9000+n,0),'newText':t} for n,t in ((2,'b'),(3,' && '),(1,'!'),(4,'admin;')))]
def handed(edits,text=GUARD,method='textDocument/formatting',file=main,asked=None):
    r=fresh(False); r.inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':file,'text':text}}}); return answer(method,edits,r=r,file=file,**({'range':asked or at(0,0,1,0)} if 'range' in method else {}))
r=fresh(); check('formatting of a build hook is not asked, of your own file it is',[[w for w,_ in r.inward({'id':9+i,'method':'textDocument/formatting','params':{'textDocument':{'uri':u}}})] for i,u in enumerate((uri(W+'/hook/build.dart'),main))]==[['client'],['server']])
check('the order trick would change the code in VS Code',shown(GUARD,SWAP)==GUARD.replace('b && !admin','!b && admin') and not same(shown(GUARD,UNDER),GUARD))
for n in ('formatting','rangeFormatting'): check(f'{n} with positions outside a line or the file is refused',handed(SWAP,method='textDocument/'+n) is None and handed(UNDER,method='textDocument/'+n) is None and handed([span(0,46,0,47,'')],method='textDocument/'+n) is None and handed([span(2,0,3,0,'')],method='textDocument/'+n) is None)
check('formatting up to the end of a line and the file works',handed([span(0,46,0,46,' ')]) and handed([span(1,4,2,0,'\n\n')]) and handed([span(0,1,0,1,' ')],text='a') and handed([span(0,0,0,0,'\n')],text='') and handed([span(0,5,0,5,' ')],text='// \U0001f600')==[span(0,5,0,5,' ')] and handed([span(0,6,0,6,' ')],text='// \U0001f600') is None)
check('edits at one place become one',handed([span(0,34,0,34,' '),span(0,34,0,35,'b'),span(0,35,0,36,'  ')])==[span(0,34,0,36,' b  ')]); check('edits in another order come sorted',handed([span(1,2,1,3,'  '),span(0,4,0,5,'  ')])==[span(0,4,0,5,'  '),span(1,2,1,3,'  ')])
import relay
def direct_format(text,edits,asked=None):
    try: return relay.formatted(text,edits,asked)
    except relay.Refused: return None
import random; dice=random.Random(7); wrong=passed=0
for _ in range(4000):
    source=dice.choice(('int f(a) => a - 1;\nvar b = 2;\n','int f(a) => a - 1;\r\nvar b = 2;','/* \U0001f600 */ f(a - 1);\n')); line=dice.randrange(len(rows(source))); width=len(re.split(r'\r\n|\n',source)[line].encode('utf-16-le'))//2; c=dice.randrange(width+1); tail=re.split(r'\r\n|\n',source)[line].encode('utf-16-le')[2*c:].decode('utf-16-le','replace'); cuts=sorted(dice.randrange(len(tail)+1) for _ in range(3)); parts=[tail[i:j] for i,j in zip([0,*cuts],[*cuts,len(tail)])]
    edits=[span(line,c,line,width,'')]+[span(line,q,line,q,dice.choice(('',' '))+t) for t in parts for q in [width+dice.choice((0,0,0,1,2))]]; dice.shuffle(edits); got=direct_format(source,edits)
    if got: passed+=1; seen=shown(source,got); wrong+=seen is None or not same(seen,source) or shown(source,got[::-1])!=seen or any((x['range']['end']['line'],x['range']['end']['character'])>=(y['range']['start']['line'],y['range']['start']['character']) for x,y in zip(got,got[1:]))
check('whatever formatting passes, VS Code writes the same code',passed>100 and not wrong)
PART='textDocument/rangeFormatting'; TWO_CALLS='void main() {\n  guard();\n  erase();\n}\n'; first,second=[span(1,2,1,10,''),span(2,1,2,1,'guard();')],[span(2,2,2,10,''),span(1,0,1,0,'erase();')]
check('two answers for two ranges could turn your code around',shown(TWO_CALLS,first+second[:1]+[span(2,2,2,2,'')]) is not None and not same(TWO_CALLS.replace('guard','x').replace('erase','guard').replace('x','erase'),TWO_CALLS))
check('formatting of a range changes nothing outside it',handed([span(1,0,1,2,'    '),span(2,0,2,2,'    ')],TWO_CALLS,PART,asked=at(1,0,1,10))==[span(1,0,1,2,'    ')] and handed([span(1,0,1,2,''),span(1,9,2,3,'')],TWO_CALLS,PART,asked=at(1,0,1,10))==[span(1,0,1,2,'')] and handed(second[1:],TWO_CALLS,PART,asked=at(2,0,2,10)) in (None,[]))
check('formatting of a range moves no code, even back to where it was',handed([span(1,2,1,10,'guard();')],TWO_CALLS,PART,asked=at(1,0,1,10)) is None and handed([span(1,2,1,10,'guard();')],TWO_CALLS)!=None)
ENDED='f(); // a\n \ng();\n'; one_end,two_end=[span(0,9,1,0,'')],[span(1,1,2,0,'')]
check('two answers may not pull code into a comment',all(same(shown(ENDED,e),ENDED) for e in (one_end,two_end)) and not same(shown(ENDED,one_end+two_end),ENDED) and handed(one_end,ENDED,PART,asked=at(0,0,1,0)) is None and handed(two_end,ENDED,PART,asked=at(1,1,2,4))==two_end)
COMMA='f(a\n  );\n'; one_comma,two_comma=[span(0,3,0,3,',')],[span(1,0,1,0,',')]
check('two answers may not add two commas',all(same(shown(COMMA,e),COMMA) for e in (one_comma,two_comma)) and not same(shown(COMMA,one_comma+two_comma),COMMA) and handed(one_comma,COMMA,PART,asked=at(0,0,0,3))==one_comma and handed(two_comma,COMMA,PART,asked=at(1,0,1,4)) is None)
def pieces(source,lo,hi):
    out=[]; where=lo
    while where<hi and dice.random()<0.8:
        a=dice.randrange(where,hi+1); b=min(hi,a+dice.choice((0,0,1,1,2,3))); out.append((a,b,dice.choice(('','',' ','  ','\n',',',',\n','\n ',source[a:b],source[a:b].strip())))); where=b+1
    return out
def spot(source,at): head=source[:at]; return {'line':head.count('\n'),'character':len(head)-head.rfind('\n')-1}
accepted=both_kept=turned=0; began=time.process_time()
for _ in range(30000):
    source=dice.choice(('f(); // a\n \n  g(b,  ); \n','f(a // x\n\n   ,   );\n','var a = (1,  ); /* b  c */  \n\n//d\n\n\nh();\n','m(a   )   ;// e  \n  \n  n(b /*c*/   );\n','[a,\n b ,  \n // z\n   ];\n')); marks=sorted(dice.sample(range(len(source)+1),4))
    if marks[1]==marks[2]: continue
    answers=[]
    for lo,hi in (marks[:2],marks[2:]): answers.append(direct_format(source,[{'range':{'start':spot(source,a),'end':spot(source,b)},'newText':t} for a,b,t in pieces(source,lo,hi)],{'start':spot(source,lo),'end':spot(source,hi)}))
    if all(answers): both_kept+=1; turned+=not same(shown(source,answers[0]+answers[1]),source)
check('whatever two answers for two ranges pass, both together keep the code',both_kept>300 and not turned)
for name,mark in (('a line sign','\u2028'),('a paragraph sign','\u2029'),('a next line sign','\x85')): check(f'formatting may not put {name} in a comment',handed([span(1,2,1,3,mark)]) is None)
check('formatting may take a wide space from the end of a comment',handed([span(0,5,0,6,'')],text='/// a\u3000\nint a;\n')==[span(0,5,0,6,'')])
check('formatting follows your typing',format([span(4,0,4,2,' ')],{'range':span(3,0,3,0,'')['range'],'text':'foo();\n'}))
check('wide letters are counted as the editor does',format([span(3,12,3,13,'  ')])); check('formatting may not bring back old code',not format([span(1,2,1,7,'call')],{'range':span(1,2,1,6,'')['range'],'text':'other'}))

for name,a,b in (('new lines around code','f(a,b){g();}','f(a, b) {\n  g();\n}\n'),('a last comma in a call','f(a, b);','f(\n  a,\n  b,\n);'),('a last comma after one value','f(a);','f(\n  a,\n);'),('a last comma after one parameter','x((a) { g(); });','x((\n  a,\n) {\n  g();\n});'),('spaces in an interpolation',"var s = 'a ${ b+c } d';","var s = 'a ${b + c} d';"),('spaces after a comment','f(); // a  \n','f(); // a\n'),('a last comma before a comment','f(a // x\n);','f(\n  a, // x\n);'),('nested type arguments','List<List<int> > a;','List<List<int>> a;')): check(f'formatting may change {name}',same(a,b))
for name,a,b in (('a line break inside a comment','f(); // a g();\n','f(); // a\ng();\n'),('a line break that ends a comment','// a\ng();\n','// a g();\n'),('spaces inside a string',"var s = 'a b';","var s = 'a  b';"),('spaces inside a raw string',"var s = r'a b';","var s = r'ab';"),('line breaks in a long string',"var s = '''a\nb''';","var s = '''a b''';"),('spaces in a string in an interpolation',"var s = '${f('a b')}';","var s = '${f('ab')}';"),('text beside an interpolation',"var s = 'a ${b} c';","var s = 'a ${b}c';"),('two words into one','int x;','intx;'),('two signs into one','a - -b;','a --b;'),('a comment into code','/* g(); */','g();'),('a record into a value','var a = (1,);','var a = (1);'),('a comma inside a string',"var s = 'a,)';","var s = 'a)';"),('code that cannot be read',"var s = 'a","var  s = 'a"),('a space into a wide one','int a;','int\xa0a;')): check(f'formatting may not change {name}',not same(a,b))
COMMAS={'a list after a condition':'var a = [if (c) (1,)];','a list after a loop':'var a = [for (;;) (1,)];','a set after a loop':'var a = {for (var i in l) (i,)};','an else':'var a = [if (c) 1 else (2,)];','a line after a condition':'f() { if (c) (1,).g(); }','a condition and a not':'f() { if (a) !(b,); }','a value with two types':'var a = (<int, int>{},);','a call with two types':'var a = (g<int, int>(1),);','two comparisons':'g() => (a < b, c > d,);','a pattern with two types':'f(x) => switch (x) { (Map<int, int> _,) => 1, _ => 2 };','a pattern after a type':'f(x) => switch (x) { A<int, int>() && (_,) => 1, _ => 2 };','a switch case':'f(x) { switch (x) { case (_,): g(); } }','a pattern in a condition':'f(x) { if (x case (_,)) g(); }','a guard':'f(x) => switch (x) { 1 when (a,) == b => 1, _ => 2 };','a record type':'(int,) f() => a;','a type of a field':'late final (int,) a;','a type in a type':'List<(int,)> a;','a type after is':'f() { a is (int,); }','a type after is not':'f() { a is! (int,); }','a type after as':'f() { a as (int,); }','a type name':'typedef T = (int,);','an extension':'extension E on (int,) {}','a parameter':'f(@A() (int,) a) {}','a type after a note':'@A() (int,) f() => a;','a type after a note with a type':'@A<int>() (int,) f() => a;','a comparison':'f() { a > (1,); }','a comparison after another':'f() { a < b && c > (1,); }','a value after a sign':'f() { a = (1,); }','a value after return':'f() { return (1,); }','a value after await':'f() async { await (1,); }','a loop over a value':'f() { for (var i in (1,)) {} }','a pattern that takes apart':'f() { var (a,) = b; }','a list pattern':'f(x) => switch (x) { [(_,)] => 1, _ => 2 };','a key':'f() { ({(1,): 2}); }','an argument':'f() { g(1, (2,)); }'}
for name,a in COMMAS.items(): check(f'formatting may not take the last comma from {name}',not same(a,a.replace(',)',')')) and not same(a.replace(',)',')'),a) and same(a,a.replace(' ','  ')))
CALLS={'a call':'f() { g(a,); }','a function with a type of two types':'void f(Map<int, int> a,) {}','a call with two types':'f() { g<int, List<int>>(a,); }','a call of a list item':'f() { a[0](b,); }','a call of an answer':'f() { a()(b,); }','a call of a value that is there':'f() { a!(b,); }','a call after a condition':'f() { if (c) g(a,); }','a function type':'void Function(int,)? a;','a constructor with a type':'f() { new A<int>(b,); }','a super call':'class A { A() : super(b,); }','a check':'f() { assert(a,); }','a function without a name':'f() { g((a,) {}); }','one that waits':'f() { g((a,) async {}); }','a comparison in a call':'f() { g(a < b,); }','a condition over lines':'f() { if (a,) {} }'}
for name,a in CALLS.items(): check(f'formatting may take the last comma from {name}',same(a,a.replace(',)',')')) and same(a.replace(',)',')'),a))
for name,a,b in (('the space after a note','@m (int,) f() => (1,);','@m(int,) f() => (1,);'),('the space after a note with two names','@a.m (int, int) f() {}','@a.m(int, int) f() {}'),('the space after a note with types','@m<List<int>> (1) f() {}','@m<List<int>>(1) f() {}'),('the space after a note with a constructor','@m<int>.b (1) f() {}','@m<int>.b(1) f() {}'),('a line break after a note','@m\n(int,) f() => (1,);','@m(int,) f() => (1,);'),('a comment after a note','@m/**/(int,) f() => (1,);','@m(int,)/**/ f() => (1,);'),('the last comma of a type after a note','@m (int,) f() => (1,);','@m (int) f() => (1,);'),('the space after a note inside brackets','f(@m (int,) a) {}','f(@m(int,) a) {}'),('a tab before a language version','//\t@dart=2.9\n','// @dart=2.9\n'),('a tab after a language version','// @dart=2.9\t\n','// @dart=2.9\n'),('a space in a language version','// @dart=2. 9\n','// @dart=2.9\n'),('two signs into a shift','a < < b;','a << b;'),('a mark and a comparison','a! = b;','a != b;'),('a condition and a cascade','a? ..b;','a?..b;'),('a number and a name','1 .5;','1.5;'),('a raw string','r "a";','r"a";')): check(f'formatting may not change {name}',not same(a,b) and not same(b,a))
for name,a,b in (('the space in a note with values','@m( 1 )  f() {}','@m(1)\nf() {}'),('the last comma of a note','@m(1,) f() {}','@m(1) f() {}'),('the space before a call','f (x);','f(x);'),('the space after a note without values','@m   int f (x) {}','@m\nint f(x) {}'),('the space before a function after a note','@a.m void f (x) {}','@a.m void f(x) {}'),('the space around a note with types','@m<int>(1)   f (x) {}','@m<int>(1) f(x) {}'),('spaces after a language version','// @dart=2.9  \n','// @dart=2.9\n')): check(f'formatting may change {name}',same(a,b))

said_in=lambda v:answer(hover,{'contents':v})['contents']; markdown=lambda t:{'kind':'markdown','value':t}
FINE='```dart\n(new) Map<String, int> f(List<Object> a) => b![0];\n```\n*package:x/y.dart*\n\n---\nSee [a](https://dart.dev/x#y) and `List<int>`.'
check('normal hover text stays readable',said_in(markdown(FINE))['value'].replace('\n','')==FINE.replace('\n','').replace('p<','p< ').replace('List<','List< ').replace('![','! ['))
docs=lambda t:answer(completion,[{'label':'a','documentation':t}])[0].get('documentation')
places={'hover':lambda t:json.dumps(said_in(markdown(t))),'plain hover':lambda t:json.dumps(said_in([t])),'completion':lambda t:json.dumps(docs(markdown(t))),'a label':lambda t:json.dumps(answer('textDocument/inlayHint',[{'position':HERE['start'],'label':'a','tooltip':markdown(t)}])),'signature':lambda t:json.dumps(answer('textDocument/signatureHelp',{'signatures':[{'label':'a','documentation':markdown(t)}]}))}
LINKS={'a command link':'[a](command:x.y?%5B%5D)','a VS Code link':'[a](vscode://x/y)','an unknown link':'[a](my-app:x)','a plain web link':'[a](http://x.y)','a file link':'[a](file:///x/y)','a link in brackets':'[a](<command:x>)','a link on the next line':'> [a](\n> command:x)','a named link':'[a][b]\n\n[b]: command:x','a named link on the next line':'[a][b]\n\n[b]:\ncommand:x','a link in capitals':'[a](COMMAND:x)','a link with an escaped colon':'[a](command\\:x)','a link with a coded letter':'[a](&#99;ommand:x)','a link with a coded colon':'[a](command&colon;x)','a web link that ends early':'[a](https://a/\\\\)[b](command:x)','a web link with a title':'[a](https://a/ "](command:x)")'}
for name,t in LINKS.items():
    for where,f in places.items(): check(f'{name} in {where} is broken',not re.search(r'\]\((?!https://a/[")])|\]:(?! https:)',json.loads(f(t))['value'] if where in ('hover','plain hover','completion') else f(t)))
for name,t in {'an automatic link':'<command:x>','an HTML link':'<a href="command:x">a</a>','an HTML image':'<img src="https://x.y/z.png">','an image in capitals':'<IMG\nSRC=https://x.y/z.png>','an image with a slash':'<img/src=https://x.y/z.png>','a video':'<video poster="https://x.y/z.png"></video>','a drawing':'<svg><image href="https://x.y/z.png"/></svg>','a style':'<b title=">" style="background:url(https://x.y/z.png)">','a comment':'<!-- <img src=x> -->','an image after an odd quote':'` x\n`<img src=x>`','an image in a table':'| `a | <img src=x>` |\n|---|---|','an image after an escaped quote':'\\`<img src=x>`','an image in double quotes':'`` ` `<img src=x>`'}.items():
    for where,f in places.items(): check(f'{name} in {where} is broken','<' not in re.sub('< ','',f(t)))
IMAGES={'an image':'![a](https://x.y/z.png)','a named image':'![a][b]\n\n[b]: https://x.y/z.png','a short named image':'![b]\n\n[b]: https://x.y/z.png','an image in a link':'[![a](https://x.y/z.png)](https://x.y)','an image after a fence that does not end':'~~~\n```\n![a](https://x.y/z.png)','an image after a fence in a quote':'> ```\n![a](https://x.y/z.png)\n```'}
for name,t in IMAGES.items():
    for where,f in places.items(): check(f'{name} in {where} is broken','![' not in re.sub(r'(?s)^```.*?^```$','',json.loads(f(t))['value'],flags=re.M) if where in ('hover','plain hover','completion') else True)
apart=lambda v:re.sub(r'(?s)^```.*?^```$','',said_in(v)['value'],flags=re.M); PICTURE='![a][b]'; NAMED='[b]: https://x.y/z.png'
for name,v in {'around code':markdown(PICTURE+'\n```dart\nx\n```\n'+NAMED),'before the picture, around code':markdown(NAMED+'\n```\nx\n```\n'+PICTURE),'in two parts':[PICTURE,NAMED],'in two parts with code between':[PICTURE,{'language':'dart','value':'x'},NAMED]}.items():
    check(f'a picture and its address {name} is broken','![' not in apart(v)); check(f'an address with a name {name} is broken',']:' not in apart(v))
for name,l in {'a fence':'dart\n```\n![x](https://a.b/c)\n```','a space':'dart x','a link':'](command:x)','a number':3}.items(): check(f'{name} as a language is dropped',said_in([{'language':l,'value':'x'}])['value']=='```\nx\n```')
check('a normal language stays',said_in([{'language':'dart','value':'x'}])['value']=='```dart\nx\n```'); check('code cannot end its own block',said_in([{'language':'dart','value':'x\n```\n![a](https://x.y/z)'}])['value'].count('```')==2)
check('a text has a length limit',len(said_in(markdown('a b '*1000000))['value'])<=100000); check('parts of a hover become one text',said_in(['a',{'language':'dart','value':'b'}])['kind']=='markdown'); check('Markdown trust flags are removed',said_in({**markdown('a'),'isTrusted':True,'supportHtml':True,'baseUri':'command:x'})==markdown('a')); check('an unclear text is dropped',answer(hover,{'contents':{'kind':'x','value':'a'}}) is None)
insert={'insertText':'[a](command:x)','textEdit':{'range':HERE,'newText':'<img src=x>'}}; check('text to insert is not changed',answer(completion,[{'label':'a',**insert},{'label':'a','insertText':insert['insertText']}],position=HERE['start'])==[{'label':'a','insertTextFormat':1,'textEdit':insert['textEdit']},put_in('a',insertText=insert['insertText'])])
for name,m in {'a message':{'method':'window/showMessage','params':{'type':1,'message':'[a](command:x)'}},'a question':{'id':1,'method':'window/showMessageRequest','params':{'type':1,'message':'[a](command:x)','actions':[{'title':'[a](command:x)'}]}},'a title':{'method':'$/progress','params':{'token':1,'value':{'kind':'begin','title':'[a](command:x)'}}},'a problem':{'method':'textDocument/publishDiagnostics','params':{'uri':main,'diagnostics':[{'range':HERE,'message':'[a](command:x)','source':'[a](command:x)'}]}},'a name in the outline':{'method':'dart/textDocument/publishOutline','params':{'uri':main,'outline':{**OUTLINE,'element':{'name':'[a](command:x)','kind':'CLASS'}}}}}.items(): check(f'a link in {name} is broken',(lambda t:'command' in t and '](' not in t)(json.dumps(reaches(m))))
for name,m in {'an action':(action,[{**good,'title':'[a](command:x)'}]),'a completion':(completion,[{'label':'a','detail':'[a](command:x)','labelDetails':{'detail':'[a](command:x)'}}]),'a symbol':('textDocument/documentSymbol',[{'name':'[a](command:x)','kind':1,'range':HERE,'selectionRange':HERE}])}.items(): check(f'a link in the name of {name} is broken',(lambda t:'command' in t and '](' not in t)(json.dumps(answer(*m))))

links=lambda *t:[l['target'] for l in answer('textDocument/documentLink',[{'range':HERE,'target':x} for x in t])]
SAFE=['https://dart.dev/lints/a_b','https://pub.dev/packages/x?tab=versions#y',uri(W+'/lib/a-b.dart')]; check('normal document links stay',links(*SAFE)==SAFE)
UNSAFE=['command:x','vscode://x','http://x.y','javascript:x','https://a/\\\\)<command:x>','https://a/\\\\)![x](https://b/c)','https://a/%29%5Bb%5D%28command:x%29','https://a/ b','https://a/(b)','https://a@b/c','https://a/`','https://a/\n',uri(W+'/a%29%5Bb%5D.dart'),uri(W+'/a%20b.dart'),'file://host/x.dart','https://a/'+'x'*3000,5]
for t in UNSAFE:
    check(f'a document link to {str(t)[:40]!r} is dropped',links(t,SAFE[0])==SAFE[:1])
    if not str(t).startswith('file:///'): check(f'a jump to {str(t)[:40]!r} is dropped',answer('textDocument/definition',[{'uri':t,'range':HERE},{'targetUri':t,'targetRange':HERE,'targetSelectionRange':HERE}])==[])
    check(f'a problem loses its link to {str(t)[:40]!r}','codeDescription' not in reaches({'method':'textDocument/publishDiagnostics','params':{'uri':main,'diagnostics':[{'range':HERE,'message':'a','codeDescription':{'href':t}}]}})[0]['params']['diagnostics'][0])
check('a normal problem link stays',reaches({'method':'textDocument/publishDiagnostics','params':{'uri':main,'diagnostics':[{'range':HERE,'message':'a','codeDescription':{'href':SAFE[0]}}]}})[0]['params']['diagnostics'][0]['codeDescription']=={'href':SAFE[0]})
odd=uri(W+'/a (b)[c]\\d.dart'); check('addresses are written again',answer('textDocument/definition',[{'uri':uri(W+'/a%20(b)[c]é.dart'),'range':HERE}])[0]['uri']==uri(W+'/a%20%28b%29%5Bc%5D%C3%A9.dart') and answer('textDocument/definition',[{'uri':odd,'range':HERE}])==[])

for name,t in {'spaces after a link':'](' +' '*1000000,'many links':'](https://a/'*90000,'open brackets':'['*1000000,'backslashes':'\\'*1000000,'tags':'<a '*300000,'names':']: '*300000,'quotes':'`'*1000000,'fences':'```\n'*250000,'equal signs':'src >'*200000,'schemes':'vscode-a-'*100000,'control letters':'\x01'*1000000,'letters':'a'*1000000}.items():
    began=time.process_time(); said_in(markdown(t)); check(f'a long text of {name} is read quickly',time.process_time()-began<2)
for name,t in {'dollars':'$'*300000,'braces':'${'*150000}.items():
    began=time.process_time(); answer(completion,[{'label':'a','insertText':t,'insertTextFormat':2}]); check(f'a long snippet of {name} is read quickly',time.process_time()-began<2)
began=time.process_time(); format([span(0,n,0,n,'') for n in range(20000)],text='a'*1000000); check('many edits in a long line are read quickly',time.process_time()-began<4)

changed='workspace/didChangeConfiguration'
for o in (None,{},{'section':'dart'},{'section':'http'}): said.clear(); r=fresh(); check(f'the server cannot follow settings itself ({o})',r.outward({'id':'c','method':'client/registerCapability','params':{'registrations':[{'id':'pubjail','method':changed,'registerOptions':o}]}})==[('server',{'jsonrpc':'2.0','id':'c','result':None})] and not said)
check('the server cannot stop pubjail from following settings',not reaches({'id':1,'method':'client/unregisterCapability','params':{'unregisterations':[{'id':'pubjail','method':changed}]}}))
opening={'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':MAIN}}}; OFF={'flutterWidgetPreview':'disabled','lineLength':80}; second=home+'/code/second'; put(second+'/lib/s.dart')
def started(*roots): r=Relay(access(*roots),said.append,lambda:clock[0]); r.inward({'id':0,'method':'initialize','params':{}}); r.outward({'id':0,'result':{'capabilities':{}}}); return r,r.inward({'method':'initialized','params':{}})
def asked_of(out): return next((m for w,m in out if w=='client' and m.get('method')=='workspace/configuration'),None)
r,out=started(W,second); q=asked_of(out); check('VS Code is asked for the preview setting of every root and of the window',q and [i.get('scopeUri') for i in q['params']['items']]==[uri(W),uri(second),None] and {i['section'] for i in q['params']['items']}=={'dart'})
check('pubjail follows the settings',[m['params']['registrations'][0]['registerOptions'] for w,m in out if m.get('method')=='client/registerCapability']==[{'section':'dart'}]); check('nothing reaches the server before the answer',{w for w,_ in out}=={'client'} and r.inward(opening)==[]==r.inward({'id':5,'method':hover,'params':{'textDocument':{'uri':main},'position':HERE['start']}}))
out=r.inward({'id':q['id'],'result':[OFF]*3}); check('with the preview off everything goes on in order',[(w,m['method']) for w,m in out]==[('server','initialized'),('server','textDocument/didOpen'),('server',hover)])
def ended(out): return [w for w,_ in out][-1:]==['stop'] and any(m and m.get('method')=='window/showMessage' and m['params']['type']==1 and 'dart.flutterWidgetPreview' in m['params']['message'] for _,m in out) and not any(w=='server' for w,_ in out)
def over(r): return r.inward(opening)==[] and r.inward({'id':6,'method':hover,'params':{'textDocument':{'uri':main},'position':HERE['start']}})==[('client',{'jsonrpc':'2.0','id':6,'result':None})] and r.outward({'method':'window/logMessage','params':{'type':1,'message':'x'}})==[]
for name,reply in {'it starts when you open it':{'result':[OFF,OFF,{'flutterWidgetPreview':'startLazily'}]},'it starts at once':{'result':[{'flutterWidgetPreview':'startEagerly'}]*3},'only one root has it on':{'result':[OFF,{'flutterWidgetPreview':'startLazily'},OFF]},'there is no answer for a root':{'result':[OFF,OFF]},'the setting is missing':{'result':[{},OFF,OFF]},'the answer is empty':{'result':None},'the answer has another form':{'result':[OFF,None,OFF]},'the answer is an error':{'error':{'code':1,'message':'x'}}}.items():
    r,out=started(W,second); r.inward(opening); check(f'nothing starts when {name}',ended(r.inward({'id':asked_of(out)['id'],**reply})) and over(r))
for name,news in {'settings':{'method':changed,'params':{'settings':None}},'folders':{'method':'workspace/didChangeWorkspaceFolders','params':{'event':{'added':[{'uri':uri(W),'name':'x'}],'removed':[]}}}}.items():
    r,out=started(); r.inward({'id':asked_of(out)['id'],'result':[OFF]*2}); q=asked_of(r.inward(news)); check(f'after a change of {name} VS Code is asked again',q is not None and r.inward({'id':q['id'],'result':[OFF]*2})==[] and [w for w,_ in r.inward(opening)]==['server'])
    r.inward({'id':8,'method':hover,'params':{'textDocument':{'uri':main},'position':HERE['start']}}); r.outward({'method':'textDocument/publishDiagnostics','params':{'uri':main,'diagnostics':[{'range':HERE,'message':'m'}]}}); out=r.inward({'id':asked_of(r.inward(news))['id'],'result':[OFF,{'flutterWidgetPreview':'startLazily'}]})
    check(f'the preview turned on by a change of {name} ends the analysis',ended(out) and over(r)); check('open questions get an answer and old problems go',('client',{'jsonrpc':'2.0','id':8,'result':None}) in out and any(m and m.get('params')=={'uri':main,'diagnostics':[]} for _,m in out))
r=fresh(); told=lambda v:r.inward({'method':changed,'params':{'settings':v}})[0][1]['params']
check('only Dart settings are passed on',told({'dart':{'lineLength':1,'env':2},'http':{'proxy':'x'}})=={'settings':{'dart':{'lineLength':1}}} and told({'http':1})=={'settings':None} and told(None)=={'settings':None} and told('x')=={'settings':None})
check('registration options are rebuilt',registered('textDocument/hover',{'documentSelector':[DART,PUBSPEC],'workDoneProgress':True,'more':1})==[{'id':'1','method':'textDocument/hover','registerOptions':{'documentSelector':[DART,PUBSPEC]}}])
check('options that a feature needs stay',registered('textDocument/rename',{'documentSelector':[DART],'prepareProvider':True})[0]['registerOptions']=={'documentSelector':[DART],'prepareProvider':True})
for name,f in {'every file':{'scheme':'file'},'a pattern for every file':{'scheme':'file','pattern':'**'},'a plugin pattern':{'scheme':'file','pattern':'**/.env'},'another language':{'scheme':'file','language':'json'},'no scheme':{'language':'dart'},'another scheme':{'language':'dart','scheme':'untitled'},'a Dart pattern':{**DART,'pattern':'**/*'},'a notebook':{**DART,'notebook':'x'},'a string':'dart'}.items():
    check(f'a selector for {name} is left out',registered('textDocument/hover',{'documentSelector':[f,DART]})[0]['registerOptions']=={'documentSelector':[DART]}); check(f'only a selector for {name} is refused',not registered('textDocument/hover',{'documentSelector':[f]}))
for o in (None,{},{'documentSelector':None},{'documentSelector':[]}): check(f'a registration with {o} is refused',not registered('textDocument/hover',o))
check('renames are told for Dart files and folders only',registered('workspace/willRenameFiles',{'filters':[{'scheme':'file','pattern':{'glob':'**/*.dart','matches':'file'}},{'scheme':'file','pattern':{'glob':'**'}}]})[0]['registerOptions']=={'filters':[{'scheme':'file','pattern':{'glob':'**/*.dart','matches':'file'}}]})
for u in ('untitled:Untitled-1','vscode-userdata:/x/settings.json','git:/x/a.dart','file://host/x/a.dart','file:///x/../a.dart',None,5):
    d={'textDocument':{'uri':u,'text':'x'},'contentChanges':[]}; r=fresh(); check(f'a document at {u} is not passed on',r.inward({'method':'textDocument/didOpen','params':d})==[]==r.inward({'method':'textDocument/didChange','params':d}) and [w for w,_ in r.inward({'id':9,'method':'textDocument/hover','params':d})]==['client'])
check('fix data files are passed on',all(fresh().inward({'method':'textDocument/didOpen','params':{'textDocument':{'uri':uri(W+n),'text':'x'}}}) for n in ('/lib/fix_data.yaml','/lib/fix_data/a/b.yaml','/pubspec.yaml') if put(W+n,'name: app\n')))

def hello(result):
    r=Relay(access(),said.append); r.inward({'id':0,'method':'initialize','params':{}}); return r,r.outward({'id':0,'result':result})[0][1]['result']
renames={'willRename':{'filters':[{'scheme':'file','pattern':{'glob':'**/*.dart','matches':'file'}}]}}
r,given=hello({'capabilities':{'hoverProvider':True,'positionEncoding':'utf-8','textDocumentSync':{'openClose':True,'change':2,'willSave':True,'willSaveWaitUntil':True,'save':{'includeText':True}},'notebookDocumentSync':{},'diagnosticProvider':{},'workspace':{'fileOperations':{'didCreate':{},**renames}},'executeCommandProvider':{'commands':['dart.edit.fixAll','workbench.action.terminal.sendSequence','dart.startDebugging']}},'more':1})
check('only known features are switched on',given=={'capabilities':{'hoverProvider':True,'workspace':{'fileOperations':renames},'executeCommandProvider':{'commands':['dart.edit.fixAll']}}})
check('a command that Dart does not offer is refused','dart.startDebugging' not in r.commands and answer(action,[{'title':'x','command':'dart.startDebugging'},good],r=r)!=[] and len(answer(action,[{'title':'x','command':'dart.startDebugging'},good],r=r))==1); check('a Dart command that was not offered is refused',answer(action,[{'title':'x','command':'dart.edit.sortMembers'}],r=r)==[])
check('an unclear welcome switches nothing on',hello(None)[1]=={'capabilities':{}} and hello({'capabilities':[1]})[1]=={'capabilities':{}})
save={'id':7,'method':'textDocument/willSaveWaitUntil','params':{'textDocument':{'uri':uri(W+'/lib/main.dart')},'reason':1}}; r=fresh()
check('a question before saving does not reach the server',[w for w,_ in r.inward(save)]==['client'] and r.inward({'method':'textDocument/willSave','params':save['params']})==[])
r=fresh(); m=r.outward({'id':1,'method':'client/registerCapability','params':{'registrations':[{'id':'1','method':'textDocument/hover','registerOptions':{'documentSelector':[DART]}},{'id':'2','method':'textDocument/willSaveWaitUntil'},{'id':'3','method':'textDocument/didSave'}]}}); check('unwanted registrations are left out',[x['id'] for x in m[0][1]['params']['registrations']]==['1'])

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
put(base+'/editor-folders.txt',home+'/code/near\n'); config([W,home+'/code/near',cache+'/hosted/pub.dev/a',cache+'/git/dep-1']); BOX=base+'/editor/k/box/tmp'; PLAIN=put(BOX+'/plain.dart','class P {}')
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
def deny(p): subprocess.run(['/bin/chmod','+a','everyone deny readattr,readsecurity',p],check=True)
odd_place=T+'/odd'; os.makedirs(odd_place); deny(odd_place); check('a folder that refuses to be looked at is not gone',not boxes.gone(odd_place) and boxes.gone(T+'/none') and not os.path.lexists(odd_place)); check('it is still deleted',boxes.erase(odd_place) and boxes.gone(odd_place))
state=base+'/editor-state/broken'; put(state+'/note.json','{'); check('a window whose note cannot be read is not over',boxes.end(state) is False and os.path.isdir(state) and state in boxes.windows(base)); shutil.rmtree(state)
def nest(place,deep=3000):
    os.makedirs(place); here=os.getcwd(); os.chdir(place)
    for _ in range(deep): os.mkdir('a'); os.chdir('a')
    os.chdir(here)
def ended(name,**more): state=base+'/editor-state/'+name; put(state+'/note.json',json.dumps(more)); put(state+'/lock',''); return state
nest(X+'/run/deep'); state=ended('deep',box=X,run=X+'/run/deep'); began=time.monotonic(); check('a window with thousands of nested folders is over',boxes.end(state) is True and boxes.gone(X+'/run/deep') and boxes.gone(state)); took=time.monotonic()-began; check(f'deleting them does not take long ({took:.0f} s)',took<30)
nest(X+'/run/deep2'); states=[ended('a1',box=X,run=3),ended('a2',box=X,run=X+'/run/deep2'),ended('a3',box=X,run=X+'/run/plain')]; put(states[0]+'/note.json','{'); states.append(ended('a0',box=X,run=3)); check('a window that cannot be cleaned up does not stop the others, and is named',boxes.sweep(base)==[states[3],states[0]] and [boxes.gone(s) for s in states]==[False,True,True,False]); [shutil.rmtree(states[i]) for i in (0,3)]
state=base+'/editor-state/early'; os.makedirs(state); check('a window that never started is over',boxes.end(state) is True and not os.path.exists(state))
deny(W+'/lib/other.dart'); out=sent(perform('refactor.perform',MINE),{'documentChanges':[{'kind':'create','uri':other}]}); subprocess.run(['/bin/chmod','-N',W+'/lib/other.dart'],check=True); check('a file that refuses to be looked at is not replaced',out is None)
signs=home+'/code/signs'; put(signs+'/plan.txt'); put(signs+'/.pubjailhide','\ufeffplan.txt\n'); check('a list with a byte order mark hides the same files for builds and the editor',hiding.patterns(signs)==['plan.txt'] and access(signs).hides(signs+'/plan.txt'))
check('builds and the editor share one list',all(n not in open(root+'/lib/notice.py').read()+open(root+'/lib/editor/access.py').read() for n in ('mobileprovision','key.properties')) and 'key.properties' in hiding.SECRET)

shared=home+'/code/shared'; put(shared+'/pubspec.yaml'); put(shared+'/.env'); put(shared+'/lib/s.dart'); listing=home+'/documents'; put(listing+'/pubspec.yaml'); put(listing+'/letter')
config([W,cache+'/hosted/pub.dev/a',T+'/flutter/packages/flutter',shared,listing,home])
a=access(); rules(a); check('other folders with a pubspec.yaml cannot be read',not readable(shared+'/lib/s.dart') and not readable(listing+'/letter')); check('the missing folders are named',a.missing==[shared,listing,home])
put(base+'/editor-folders.txt',f'# mine\n{shared}\n{home}\n'); a=access(); rules(a)
check('a folder you listed can be read',readable(shared+'/lib/s.dart')); check('its secret files stay hidden',not readable(shared+'/.env')); check('the others stay missing',a.missing==[listing,home] and not readable(listing+'/letter')); check('listing your home folder does nothing',not readable(home+'/other.txt'))
config([W]); a=access(); check('a listed folder that the project does not use is not opened',shared not in a.folders)
inner=W+'/packages/two'; os.makedirs(inner); check('a parent workspace is named',access(inner).missing==[W]); check('your home folder is not a workspace',access(home).bad)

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

FAKE=T+'/flutter/bin/cache/dart-sdk'; subprocess.run(['/usr/bin/xcrun','clang','-framework','CoreServices','-framework','Security','-o',FAKE+'/bin/dart',root+'/test/editor/fake.c'],check=True)
for n in ('prod.env','.envrc','build/copy.json','.dart_tool/copy.json'): put(W+'/'+n)
config([W]); put(home+'/.CFUserTextEncoding','0x0:0x0'); put(W+'/.pubjailhide','Notes.txt\n')
class Window:
    def __init__(self,*args,tree=root,errors=subprocess.DEVNULL,preview='disabled'):
        self.got={}; self.preview=preview; self.all=[]; self.p=subprocess.Popen(['/usr/bin/python3','-I',tree+'/lib/editor/server.py',FAKE,'--lsp',*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=errors,cwd='/',env={'HOME':home,'PATH':'/usr/bin:/bin','PUBJAIL_HOME':base,'PUB_CACHE':cache}); threading.Thread(target=self.listen,daemon=True).start()
        self.send({'id':1,'method':'initialize','params':{'workspaceFolders':[{'uri':uri(W),'name':'app'}],'capabilities':{}}})
    def send(self,m): data=json.dumps(m).encode(); self.p.stdin.write(b'Content-Length: %d\r\n\r\n'%len(data)+data); self.p.stdin.flush()
    def listen(self):
        while (l:=self.p.stdout.readline()):
            size=int(l.split(b':')[1]); self.p.stdout.readline(); m=json.loads(self.p.stdout.read(size)); self.all.append(m); m.get('method')=='workspace/configuration' and self.send({'id':m['id'],'result':[{'flutterWidgetPreview':self.preview}]*len(m['params']['items'])}); m.get('method') and 'id' in m or self.got.update({m.get('id'):m})
    def wait(self,i,seconds=40): return until(lambda: i in self.got,seconds)
def until(test,seconds):
    end=time.monotonic()+seconds
    while not (v:=test()) and time.monotonic()<end: time.sleep(0.05)
    return v
def ours(): return [l for l in subprocess.run(['/bin/ps','-axww','-o','pid=,command='],capture_output=True,text=True).stdout.split('\n') if T+'/' in l]
def box_of(): return next(f'{base}/editor/{n}/box' for n in os.listdir(base+'/editor') if os.path.exists(f'{base}/editor/{n}/roots.json') and json.load(open(f'{base}/editor/{n}/roots.json'))==[W])
def stopped(name,seconds=20): check(name,until(lambda: not ours(),seconds)); [os.kill(int(l.split()[0]),signal.SIGKILL) for l in ours()]
hover_ask={'id':2,'method':hover,'params':{'textDocument':{'uri':main},'position':{'line':0,'character':0}}}
Q=home+'/code/Case'; [put(Q+'/'+n) for n in ('Build/copy.json','.Dart_Tool/copy.json','lib/main.dart','sub/PubSpec.yaml','sub/Build/copy.json','sub/.PubjailHide','sub/plan.txt','lib/stra\u00dfe.txt','lib/e\u0301q\u00e9.txt')]; put(Q+'/.pubjailhide','STRASSE.txt\n\u00c9Q\u00c9.txt\n'); put(Q+'/sub/.PubjailHide','plan.txt\n'); os.link(Q+'/lib/stra\u00dfe.txt',Q+'/lib/same.dart'); a=access(Q); rules=a.text(); disk=lambda n:Q+'/'+n
for n in ('Build/copy.json','build/copy.json','.Dart_Tool/copy.json','sub/Build/copy.json','sub/plan.txt','sub/PLAN.txt','lib/stra\u00dfe.txt','lib/e\u0301q\u00e9.txt'): check(f'{ascii(n)} is hidden in any case and form',a.hides(disk(n)))
check('a second name of a file hidden in another form is hidden',a.hides(Q+'/lib/same.dart'))
with open(T+'/case.sb','w') as f: f.write('(version 1)(allow default)'+rules)
for n in ('Build/copy.json','.Dart_Tool/copy.json','sub/Build/copy.json','sub/plan.txt','lib/stra\u00dfe.txt','lib/e\u0301q\u00e9.txt','lib/main.dart'): check(f'the sandbox {"reads" if "main" in n else "hides"} {ascii(n)}',(subprocess.run(['/usr/bin/sandbox-exec','-f',T+'/case.sb','/bin/cat',Q+'/'+n],capture_output=True).returncode==0)==('main' in n))
check('cleaning finds a project in any case and form',boxes.overlap('/a/Caf\u00e9','/a/cafe\u0301/x') and not boxes.overlap('/a/b','/a/bc'))
w=Window(); check('a window starts and answers',w.wait(1) and (w.send(hover_ask) or w.wait(2)) and w.got[2]['result']=={'contents':{'kind':'markdown','value':'hi'}}); w.p.stdin.close(); stopped('closing the window stops everything'); check('nothing stays in the folder for its state',not [n for n in os.listdir(base+'/editor-state') if n!='.lock' and n not in ('one','two')]); X2=box_of()

listener=socket.socket(); listener.bind(('127.0.0.1',0)); listener.listen(9); fetched=[]
def serve():
    while True:
        try: c,_=listener.accept()
        except OSError: return
        c.settimeout(2)
        try: fetched.append(c.recv(200).split(b' ')[1])
        except (OSError,IndexError): pass
        c.close()
threading.Thread(target=serve,daemon=True).start()
def certificate(name):
    put(T+'/ca.cnf',f'[e]\nauthorityInfoAccess=caIssuers;URI:http://127.0.0.1:{listener.getsockname()[1]}/{name}-{os.getpid()}\n')
    for c in ('req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -subj /CN=pubjail-test-ca -days 2','req -newkey rsa:2048 -nodes -keyout leaf.key -out leaf.csr -subj /CN=pubjail-test','x509 -req -in leaf.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 2 -extfile ca.cnf -extensions e -outform DER -out '+W+'/leaf.der'): subprocess.run(['/usr/bin/openssl',*c.split()],check=True,capture_output=True,cwd=T)
def probed(name,start,report):
    certificate(name); p=start(report)
    def noise():
        for i in range(400):
            if os.path.exists(report) and ' end' in open(report).read(): return True
            put(home+'/noise','x'*(i%7)); time.sleep(0.1)
    noise(); time.sleep(1); out=dict(reversed(l.split(' ',1)) for l in open(report).read().split('\n') if ' ' in l) if os.path.exists(report) else {}; p.stdin.close(); p.wait(20); return out
free=probed('free',lambda r:subprocess.Popen([FAKE+'/bin/dart',r,home,W,'--mode=probe'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL),T+'/probe.txt'); check('without the sandbox, a certificate makes macOS fetch an address',any(b'/free-' in f for f in fetched)); check('without the sandbox, the probe works',free.get('prod.env')=='WORKED' and free.get('com.apple.trustd.agent')=='WORKED' and free.get('write .CFUserTextEncoding')=='WORKED' and free.get('sysv memory')=='WORKED')
w=Window('--mode=deep'); w.wait(1); check('a server that nests thousands of folders starts',until(lambda: os.path.exists(X2+'/tmp/deep'),60)); deep_run=os.listdir(X2+'/run'); w.p.stdin.close(); stopped('it is stopped with its folders'); check('nothing of it stays, and the next window opens',deep_run and not os.listdir(X2+'/run') and not [n for n in os.listdir(base+'/editor-state') if n not in ('.lock','one','two')]); w=Window(); check('the window after it starts',w.wait(1)); w.p.stdin.close(); stopped('that window is stopped')
inner=probed('jailed',lambda r:Window(r,home,W,'--mode=probe').p,X2+'/tmp/probe.txt'); subprocess.run(['/usr/bin/ipcrm','-M','0x706a'],capture_output=True); check('the probe ran in the sandbox',inner.get('end')=='WORKED' and inner.get('lib/main.dart')=='WORKED'); check('a certificate makes macOS fetch nothing',not any(b'/jailed-' in f for f in fetched))
for n in ('prod.env','.envrc','build/copy.json','.dart_tool/copy.json','read .CFUserTextEncoding','write .CFUserTextEncoding','com.apple.trustd','com.apple.trustd.agent','com.apple.diagnosticd','com.apple.runningboard','com.apple.analyticsd','com.apple.xpc.activity.unmanaged','sysv memory'): check(f'{n} is refused',inner.get(n)=='REFUSED')
check('the list of packages can still be read',inner.get('.dart_tool/package_config.json')=='WORKED'); a=access(); check('open copies of hidden files are not sent',a.hides(W+'/build/x.dart') and not a.hides(W+'/lib/build/x.dart')); print('note  file names outside:',inner.get('names outside')); stopped('the probe is stopped'); listener.close()

WORDS=re.search(r'^SAID=(\{.*\})$',open(root+'/lib/editor/server.py').read(),re.M); WORDS={'pubjail: '+v for v in ast.literal_eval(WORDS.group(1)).values()} if WORDS else set()
def errors(w): t=w.p.stderr.read().decode(errors='replace'); w.p.wait(20); return [l for l in t.split('\n') if l]
w=Window('--mode=loud',errors=subprocess.PIPE); w.wait(1); w.send(hover_ask); got=errors(w); check('errors and names from the server are not passed on',got and set(got)<=WORDS); check('the exit code of the server is not passed on',w.p.returncode==1); stopped('that server is stopped')
noisy=T+'/noisy'; shutil.copytree(root+'/lib',noisy+'/lib'); t=open(noisy+'/lib/editor/server.py').read(); check('an error can be tested',"watcher.wait(); say('watcher')" in t); put(noisy+'/lib/editor/server.py',t.replace("watcher.wait(); say('watcher')","raise ValueError('[a](command:b)')")); w=Window(tree=noisy,errors=subprocess.PIPE); w.wait(1); w.p.stdin.close(); check('an error inside pubjail is not shown',errors(w)==[]); stopped('that window is stopped too')
def begin(data): p=subprocess.run(['/usr/bin/python3','-I',root+'/lib/editor/server.py',FAKE],input=data,capture_output=True,cwd='/',env={'HOME':home,'PATH':'/usr/bin:/bin','PUBJAIL_HOME':base,'PUB_CACHE':cache}); return p.returncode==1 and p.stdout==b'' and set(p.stderr.decode().strip().split('\n'))<=WORDS
framed=lambda m:(lambda d:b'Content-Length: %d\r\n\r\n'%len(d)+d)(json.dumps(m).encode()); opening=lambda u:framed({'id':1,'method':'initialize','params':{'workspaceFolders':[{'uri':u,'name':'x'}]}})
odd_name=home+'/code/[a](command:b)'; put(odd_name+'/.pubjailhide'); os.chmod(odd_name+'/.pubjailhide',0)
for name,data in {'text outside the protocol':b'[a](command:b): 1\r\n\r\n','another first message':framed({'method':'[a](command:b)'}),'an unclear first message':framed({'method':'initialize','params':{'workspaceFolders':3}}),'a folder with an odd name':opening(uri(urllib.parse.quote(odd_name))),'your home folder':opening(uri(home))}.items(): check(f'a start with {name} says only fixed words',begin(data))
odd_place=home+'/code/[Allow](command:x.y)'; os.makedirs(odd_place); config([W,urllib.parse.quote(odd_place)]); w=Window(); w.wait(1); w.send({'method':'initialized','params':{}}); check('the names of missing folders hold no link',w.wait(None) and '[Allow] (command:x.y)' in w.got[None]['params']['message'] and '](' not in w.got[None]['params']['message']); w.p.stdin.close(); stopped('the last of them is stopped'); config([W])

w=Window('--mode=leave',preview='startLazily',errors=subprocess.PIPE); w.wait(1); until(lambda: len([l for l in ours() if '--mode=leave' in l and 'server.py' not in l])>1,20); w.send({'method':'initialized','params':{}}); check('with the preview on, the server and what it left are stopped',w.wait(None) and 'dart.flutterWidgetPreview' in w.got[None]['params']['message'] and until(lambda: not [l for l in ours() if '--mode=leave' in l and 'server.py' not in l],20)); w.send(hover_ask); check('the window gets empty answers from then on',w.wait(2) and w.got[2]['result'] is None and w.p.poll() is None); w.send({'method':'exit'}); stopped('that window ends when VS Code says so'); check('it ended without an error',w.p.wait(20)==0 and 'pubjail: '+ast.literal_eval(re.search(r'^SAID=(\{.*\})$',open(root+'/lib/editor/server.py').read(),re.M).group(1))['preview'] in w.p.stderr.read().decode())
w=Window(); w.wait(1); w.send({'method':'initialized','params':{}}); until(lambda: any(m.get('method')=='workspace/configuration' for m in w.all),20); w.send(hover_ask); check('with the preview off, the server answers',w.wait(2) and w.got[2]['result'] is not None); w.preview='startEagerly'; w.send({'method':changed,'params':{'settings':None}}); check('turning the preview on later stops it',w.wait(None) and until(lambda: not [l for l in ours() if '/bin/dart' in l and 'server.py' not in l],20)); w.p.stdin.close(); stopped('that window ends too')

w=Window('--mode=deaf'); w.wait(1); w.send({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':'x'*3000000}}}); time.sleep(1); w.p.stdin.close(); stopped('a server that stopped reading is stopped with the window')
w=Window('--mode=stay'); w.wait(1); w.p.stdin.close(); stopped('a server that ignores the end is stopped with the window')
w=Window('--mode=stay'); w.wait(1); os.kill(w.p.pid,signal.SIGSTOP); w.p.stdin.close(); stopped('a relay that is stuck is stopped with the window')
w=Window('--mode=stay'); w.wait(1); os.kill(w.p.pid,signal.SIGKILL); stopped('a relay that was killed takes everything with it')
quick=T+'/quick'; shutil.copytree(root+'/lib',quick+'/lib'); t=open(quick+'/lib/editor/server.py').read(); put(quick+'/lib/editor/server.py',t.replace('SLOW=60','SLOW=2')); check('the time limit can be tested','SLOW=60' in t)
w=Window('--mode=deaf',tree=quick); w.wait(1); w.send({'method':'textDocument/didOpen','params':{'textDocument':{'uri':main,'text':'x'*3000000}}}); stopped('a server that stopped reading is stopped while the window is open'); w.p.stdin.close()
w=Window('--mode=lock'); w.wait(1); w.p.stdin.close(); stopped('a program left behind by a server that locks its folder is stopped'); got=open(X2+'/tmp/lock').read(); check('the folder of a window cannot be locked, the mark of the box cannot be taken away',got.count('REFUSED')==6 and 'WORKED' not in got); check('the locked folder is gone',not os.listdir(X2+'/run'))
w=Window('--mode=lock'); w.wait(1); [deny(X2+'/run/'+n) for n in os.listdir(X2+'/run')]; w.p.stdin.close(); stopped('a program is stopped also when its folder refuses to be looked at'); check('that folder is gone too',not os.listdir(X2+'/run') and not [n for n in os.listdir(base+'/editor-state') if n not in ('.lock','one','two')])
w=Window('--mode=stay'); w.wait(1); [os.kill(int(l.split()[0]),signal.SIGKILL) for l in ours() if '/watch.py' in l]; stopped('without its watcher the server stops'); w.p.stdin.close()
state=base+'/editor-state/blind'; os.makedirs(state); idle=subprocess.Popen(['/bin/sleep','600']); blind=subprocess.Popen(['/usr/bin/python3','-I',root+'/lib/editor/watch.py',state,str(idle.pid)],stdin=subprocess.DEVNULL); check('a watcher that cannot watch the editor stops the server',until(lambda: idle.poll() is not None,8) is True); idle.poll() is None and idle.kill(); idle.wait(); blind.poll() is None and until(lambda: blind.poll() is not None,8); blind.poll() is None and blind.kill(); shutil.rmtree(state,ignore_errors=True)
w=Window('--mode=mess'); check('a server that breaks its folder starts',w.wait(1)); w.p.stdin.close(); stopped('it is stopped'); check('its folder for one window is gone',not os.listdir(X2+'/run')); check('it did break its folder',os.path.isfile(X2+'/home') and os.path.islink(X2+'/state'))
w=Window(); check('the next start works',w.wait(1) and all(stat.S_ISDIR(os.lstat(X2+'/'+n).st_mode) for n in ('home','tmp','state','pub'))); w.p.stdin.close(); stopped('it is stopped too')
w=Window('--mode=mess'); w.wait(1); w.p.stdin.close(); stopped('it is stopped again')

pub=subprocess.Popen(['/usr/bin/python3','-I',root+'/lib/editor/pub.py',T+'/port'],stdin=subprocess.DEVNULL); until(lambda: os.path.exists(T+'/port'),20); port=int(open(T+'/port').read())
def fetch(line):
    s=socket.create_connection(('127.0.0.1',port),10); s.sendall((line+' HTTP/1.1\r\nHost: x\r\nContent-Length: 0\r\n\r\n').encode()); s.settimeout(20); data=s.recv(100); s.close(); return data.split(b' ')[1]
P='GET http://pub.pubjail.invalid'
for line in ('CONNECT pub.dev:443','CONNECT example.com:443','GET http://pub.dev/api/packages/meta','GET http://127.0.0.1/','POST http://pub.pubjail.invalid/api/packages/meta','PUT http://pub.pubjail.invalid/api/packages/versions/new',P+'/api/packages/versions/new',P+'/api/packages/meta?secret=x',P+'/api/packages/../account',P+'/api/archives/meta-1.0.0.tar.gz/../x',P+'/packages/meta','GET //pub.dev/api/packages/meta'): check(f'{line} is refused',fetch(line) in (b'403',b'501'))
pub.kill()
seen=[]; busy=[0,0]; count=threading.Lock(); import http.server
class Up(http.server.BaseHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_GET(self):
        with count: seen.append(self.path); busy[0]+=1; busy[1]=max(busy)
        size=60<<20 if '/archives/' in self.path else 2
        try:
            self.send_response(200); self.path.endswith('/none-1.0.tar.gz') or self.send_header('Content-Length',str(size)); self.end_headers()
            if size==2: self.wfile.write(b'{}')
            else: [self.wfile.write(bytes(1<<20)) for _ in range(60)]
        except OSError: pass
        with count: busy[0]-=1
up=http.server.ThreadingHTTPServer(('127.0.0.1',0),Up); up.daemon_threads=True; threading.Thread(target=up.serve_forever,daemon=True).start()
source=open(root+'/lib/editor/pub.py').read(); check('the number of downloads can be tested','MOST=5000' in source); put(T+'/pubtest.py',"import http.client\nplain=http.client.HTTPConnection\nhttp.client.HTTPSConnection=lambda host,timeout,context: plain('127.0.0.1',%d,timeout=timeout)\n"%up.server_port+source.replace('MOST=5000','MOST=20')); os.remove(T+'/port')
pub=subprocess.Popen(['/usr/bin/python3','-I',T+'/pubtest.py',T+'/port'],stdin=subprocess.DEVNULL); until(lambda: os.path.exists(T+'/port'),20); port=int(open(T+'/port').read())
def ask_pub(path): s=socket.create_connection(('127.0.0.1',port),10); s.sendall(f'{P}{path} HTTP/1.1\r\n\r\n'.encode()); return s
memory=lambda:int(subprocess.run(['/bin/ps','-o','rss=','-p',str(pub.pid)],capture_output=True,text=True).stdout)//1024
slow=[ask_pub(f'/api/archives/x-1.0.{i}.tar.gz') for i in range(8)]; until(lambda: len(seen)>=4,10); time.sleep(3); check('four downloads run at once',len(seen)==4==busy[1]); check('a download is not kept in memory',memory()<100)
s=slow.pop(0); s.settimeout(20); total=0
while (d:=s.recv(1<<20)): total+=len(d)
check('a download arrives whole',total>60<<20); s.close(); [s.close() for s in slow]; until(lambda: busy[0]==0,20); check('a download without a size is refused',fetch(P+'/api/archives/none-1.0.tar.gz')==b'502')
check('a session has a limited number of downloads',[fetch(P+'/api/packages/meta') for _ in range(15)][-1]==b'429' and len(seen)<=20)
pub.kill(); up.shutdown()
parent=subprocess.Popen(['/usr/bin/python3','-I','-c',f'import subprocess,time; subprocess.Popen(["/usr/bin/python3","-I",{root+"/lib/editor/pub.py"!r},{T+"/port2"!r}]); time.sleep(600)']); until(lambda: os.path.exists(T+'/port2'),20); parent.kill(); parent.wait(); check('the download helper ends with its window',until(lambda: not any('/port2' in l for l in ours()),10)); [os.kill(int(l.split()[0]),signal.SIGKILL) for l in ours() if '/port2' in l]

def clean(where,*more): return subprocess.run([root+'/bin/pubjail','clean',*more],cwd=where,capture_output=True,text=True,env={'HOME':home,'PATH':'/usr/bin:/bin','PUBJAIL_HOME':base,'USER':'me','TMPDIR':os.environ.get('TMPDIR','/tmp')})
def box(name,place): put(f'{base}/editor/{name}/roots.json',json.dumps([place])); put(f'{base}/editor/{name}/box/state/file'); return f'{base}/editor/{name}'
mine=box('mine',W); other=box('other',home+'/code/elsewhere'); os.makedirs(mine+'/box/tmp/shut/in'); deny(mine+'/box/tmp/shut'); deny(mine+'/box/tmp'); deny(mine); state=base+'/editor-state/three'; put(state+'/note.json',json.dumps({'box':mine})); lock=boxes.held(state+'/lock')
r=clean(W); check('clean does not touch a window in use',r.returncode==1 and 'Close it' in r.stderr and not boxes.gone(mine)); lock.close()
r=clean(W); check("clean deletes this project's editor folder only",r.returncode==0 and boxes.gone(mine) and os.path.exists(other)); r=clean(W,'--all'); check('clean --all deletes every editor folder',r.returncode==0 and not os.path.exists(other)); check('clean keeps your list of folders',os.path.exists(base+'/editor-folders.txt'))
def left(): return [l for l in ours() if '--mode=leave' in l and 'server.py' not in l]
def leaving(): w=Window('--mode=leave'); w.wait(1); until(lambda: len(left())>1,10); return w
def own_run(): return next(json.load(open(f'{base}/editor-state/{n}/note.json')).get('run') for n in os.listdir(base+'/editor-state') if n not in ('.lock','one','two'))
w=leaving(); X3=box_of(); shutil.rmtree(own_run()); w.p.stdin.close(); stopped('a program left behind is stopped also when its folder is gone')
w=leaving(); shutil.rmtree(os.path.dirname(X3)); w.p.stdin.close(); stopped('a program left behind is stopped also when the whole box is gone'); check('no empty box stays',not os.path.exists(os.path.dirname(X3)))
w=leaving(); X3=box_of(); [put(f'{base}/editor-state/{n}/note.json','{}') for n in os.listdir(base+'/editor-state') if n not in ('.lock','one','two')]; w.p.stdin.close(); w.p.wait(30); until(lambda: len(left())==1,20); check('a program that no window knows of is still there',len(left())==1)
os.rename(X3+'/tmp',X3+'/old'); os.symlink('/',X3+'/tmp'); r=clean(W); check('clean stops a program that can write to the box it deletes',r.returncode==0 and boxes.gone(os.path.dirname(X3)) and until(lambda: not left(),5)); stopped('nothing of it stays')
for n in range(3):
    w=Window(); w.wait(1); X3=box_of(); w.p.stdin.close(); w.p.wait(30); many=X3+'/tmp/many'; os.makedirs(many); [os.close(os.open(f'{many}/{i}',os.O_CREAT|os.O_WRONLY)) for i in range(30000)]
    p=subprocess.Popen([root+'/bin/pubjail','clean'],cwd=W,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env={'HOME':home,'PATH':'/usr/bin:/bin','PUBJAIL_HOME':base,'USER':'me','TMPDIR':os.environ.get('TMPDIR','/tmp')})
    def fewer():
        try: return len(os.listdir(many))<30000-n*4000
        except FileNotFoundError: return True
    until(fewer,60); busy=p.poll() is None; w=Window('--mode=leave'); check('a window can be opened while clean deletes a full box',busy and w.wait(1,60)); out=p.communicate()[0]; until(lambda: len(left())>1,10); check('clean deletes it',p.returncode==0 and 'deleted '+os.path.dirname(X3) in out); check('the box of the new window is whole',os.path.isdir(own_run()) and all(os.path.isdir(X3+'/'+d) for d in ('home','tmp','state','pub','mark')) and os.path.exists(os.path.dirname(X3)+'/roots.json')); w.p.stdin.close(); stopped('closing that window stops everything')
w=Window(); w.wait(1); X3=box_of(); w.p.stdin.close(); w.p.wait(30); many=X3+'/tmp/many'; os.makedirs(many); [os.close(os.open(f'{many}/{i}',os.O_CREAT|os.O_WRONLY)) for i in range(30000)]; n=0
p=subprocess.Popen([root+'/bin/pubjail','clean'],cwd=W,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,env={'HOME':home,'PATH':'/usr/bin:/bin','PUBJAIL_HOME':base,'USER':'me','TMPDIR':os.environ.get('TMPDIR','/tmp')}); until(fewer,60); os.killpg(p.pid,signal.SIGKILL); p.wait(); check('clean was killed while it deleted a box',os.path.exists(X3) and os.path.exists(base+'/state/lock'))
r=clean(W); check('clean works after it was killed',r.returncode==0 and boxes.gone(os.path.dirname(X3)) and not os.path.exists(base+'/state/lock')); w=Window(); check('a window opens after that',w.wait(1)); w.p.stdin.close(); stopped('it is stopped after that')
one_window=ended('unclear',box=W); put(one_window+'/note.json','{'); w=Window(errors=subprocess.PIPE); check('a window opens beside one that cannot be cleaned up',w.wait(1)); w.p.stdin.close(); check('it says so',any('could not clean up' in l for l in errors(w))); stopped('that one is stopped'); X3=box_of()
r=clean(W); check('clean works beside one that cannot be cleaned up, and names it',r.returncode==0 and boxes.gone(os.path.dirname(X3)) and one_window in r.stderr and os.path.isdir(one_window)); r=clean(W,'--all'); check('clean --all deletes it too',r.returncode==0 and boxes.gone(one_window) and one_window not in r.stderr)
sdk=T+'/my "flutter'; put(sdk+'/packages/flutter_tools/x'); put(sdk+'/bin/flutter'); os.chmod(sdk+'/bin/flutter',0o755)
def command(name,where='/',path=sdk+'/bin:/usr/bin:/bin'): return subprocess.run([root+'/bin/pubjail',name],cwd=where,capture_output=True,text=True,env={'HOME':home,'PATH':path,'PUBJAIL_HOME':base,'USER':'me'})
r=command('editor'); shown=json.loads('{'+''.join(l for l in r.stdout.split('\n') if l.startswith('  "'))+'}'); check('the editor command prints settings that work',os.path.isfile(shown.pop('dart.analyzerPath')) and shown=={'dart.flutterSdkPath':sdk,'dart.flutterWidgetPreview':'disabled'})
for name,path in (('without Flutter','/usr/bin:/bin'),('with a launcher',T+'/launcher:/usr/bin:/bin')): put(T+'/launcher/flutter'); os.chmod(T+'/launcher/flutter',0o755); r=command('editor',path=path); check(f'the editor command {name} prints no settings',r.returncode==1 and 'dart.' not in r.stdout and 'flutter' in r.stderr)
own=home+'/code/deep/app'; put(own+'/pubspec.yaml','name: app\n'); up=home+'/code/deep'
def warned(): return [l for l in command('doctor',own).stdout.split('\n') if 'nothing in it runs in pubjail' in l]
check('doctor says nothing about a plain project',warned()==[])
put(up+'/WORKSPACE',''); check('doctor says nothing about WORKSPACE alone',warned()==[])
for name,path in {'.flutter':own+'/.flutter/bin/flutter','vendor/flutter':own+'/vendor/flutter/bin/flutter','the project itself':own+'/bin/flutter','WORKSPACE in a parent folder':up+'/dart/config/ide/flutter.json','.jiri_root in a parent folder':up+'/.jiri_root/x'}.items():
    put(path); got=warned(); check(f'doctor warns about {name}',len(got)==1 and (path in got[0] or os.path.dirname(path) in got[0] or own+'/'+name in got[0])); os.remove(path); shutil.rmtree(own+'/.flutter',ignore_errors=True); shutil.rmtree(own+'/vendor',ignore_errors=True); shutil.rmtree(up+'/.jiri_root',ignore_errors=True)
nested=own+'/packages/a b'; put(nested+'/pubspec.yaml','name: b\n'); put(nested+'/x/bin/flutter'); check('doctor says nothing about a plain nested package',warned()==[])
for n in ('.flutter','vendor/flutter','bin/flutter'): place=nested+'/'+n; put(place if n[0]=='b' else place+'/bin/flutter'); got=warned(); check(f'doctor warns about {n} in a nested package',len(got)==1 and place+' ' in got[0]); shutil.rmtree(nested+'/'+n.split('/')[0])
def named_settings(): return [l for l in command('doctor',own).stdout.split('\n') if 'names dart.analyzerPath' in l]
for name,place in {'the project':own,'a nested package':nested,'a parent folder':up}.items():
    for how,words in {'plain':'// a\n{"dart.analyzerPath": "x",}','with a coded letter':'{"d\\u0061rt.analyzerPath": "x"}','in wide letters':'\ufeff{"dart.analyzerPath": "x"}'.encode('utf-16-le')}.items():
        put(place+'/.vscode/settings.json','{"dart.lineLength": 80}'); before=named_settings(); open(place+'/.vscode/settings.json','wb').write(words if isinstance(words,bytes) else words.encode()); got=named_settings(); check(f'doctor names the settings of {name} that change the analysis, {how}',before==[] and len(got)==1 and place+'/.vscode/settings.json' in got[0]); shutil.rmtree(place+'/.vscode')
shutil.rmtree(own+'/packages')
def started(): return [l for l in command('doctor',own).stdout.split('\n') if 'starts the programs listed in' in l]
check('doctor says nothing without a list of programs',started()==[])
for name,place in {'the project':own,'a parent folder':up}.items(): put(place+'/.dart_code/autolaunch.json','{}'); got=started(); check(f'doctor names a list of programs in {name}',len(got)==1 and place+'/.dart_code/autolaunch.json' in got[0]); shutil.rmtree(place+'/.dart_code')
deep=own+'/packages/a b/.dart_code'; put(deep+'/autolaunch.json','{}'); os.makedirs(up+'/aside/.dart_code',exist_ok=True); put(up+'/aside/.dart_code/autolaunch.json','{}'); got=started(); check('doctor names a list of programs in a folder below the project, not in one beside it',len(got)==1 and deep+'/autolaunch.json' in got[0]); shutil.rmtree(own+'/packages'); os.symlink(up+'/aside',own+'/aside'); check('doctor does not follow links for it',started()==[]); os.remove(own+'/aside'); shutil.rmtree(up+'/aside')
halted=lambda: 'only the first 20000 folders' in command('doctor',own).stdout; before=halted(); [os.makedirs(f'{own}/many/{i}') for i in range(20001)]; check('doctor stops that search after 20000 folders and says so',not before and halted()); shutil.rmtree(own+'/many')
put(own+'/WORKSPACE',''); put(own+'/dart/config/ide/flutter.json'); check('doctor warns about WORKSPACE in the project',len(warned())==1)
shutil.rmtree(T,ignore_errors=True); sys.exit(failed)
