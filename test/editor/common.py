import ast,json,os,re,shutil,signal,socket,stat,subprocess,sys,tempfile,threading,time,urllib.parse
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
def permit(*tops,w=W): return put(base+'/folders/'+boxes.key([w]),''.join(t+'\n' for t in tops))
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
def deny(p): subprocess.run(['/bin/chmod','+a','everyone deny readattr,readsecurity',p],check=True)
def ended(name,**more): state=base+'/editor-state/'+name; put(state+'/note.json',json.dumps(more)); put(state+'/lock',''); return state
def done(): shutil.rmtree(T,ignore_errors=True); sys.exit(failed)
