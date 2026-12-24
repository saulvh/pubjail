import json,re
from access import inside,local
from dartcode import same
from shape import clean,registration,stray,welcome
FORWARD={'window/showMessage','window/showMessageRequest','window/logMessage','window/workDoneProgress/create','$/progress','$/logTrace','$/cancelRequest','$/analyzerStatus','textDocument/publishDiagnostics','workspace/configuration','workspace/applyEdit','workspace/semanticTokens/refresh','workspace/inlayHint/refresh','workspace/codeLens/refresh','workspace/diagnostic/refresh','client/registerCapability','client/unregisterCapability','dart/textDocument/publishClosingLabels','dart/textDocument/publishOutline','dart/textDocument/publishFlutterOutline'}
FORMATTING={'textDocument/formatting','textDocument/rangeFormatting','textDocument/rangesFormatting','textDocument/onTypeFormatting'}
EDITABLE=('.dart','/pubspec.yaml','/analysis_options.yaml'); SHOWN=re.compile(r'\.dart$|/(pubspec|analysis_options)\.yaml$|/lib/fix_data(\.yaml|/.*\.yaml)$',re.S)
class Refused(Exception): pass
def strict(text):
    def constant(name): raise ValueError('a number that is not in JSON')
    return json.loads(text,parse_constant=constant)
def whole(value): return isinstance(value,int) and not isinstance(value,bool) and value>=0
def tidy(m):
    if not isinstance(m,dict): raise Refused('a message that is not an object')
    if 'id' in m and (isinstance(m['id'],bool) or not isinstance(m['id'],(int,str))): raise Refused('a message with an unclear id')
    if 'method' in m:
        if not isinstance(m['method'],str) or not m['method']: raise Refused('a message with an unclear method')
        if 'result' in m or 'error' in m: raise Refused('a message that is both a request and an answer')
        return {'jsonrpc':'2.0',**{k:m[k] for k in ('id','method','params') if k in m}}
    if 'id' not in m or ('result' in m)==('error' in m): raise Refused('an unclear answer')
    if 'error' in m and not isinstance(m['error'],dict): raise Refused('an unclear answer')
    return {'jsonrpc':'2.0',**{k:m[k] for k in ('id','result','error') if k in m}}
def place(text,position):
    line,column=position['line'],position['character']
    if not whole(line) or not whole(column): raise Refused('an unclear position')
    starts=[0,*(e.end() for e in re.finditer(r'\r\n|\n|\r',text))]
    if line>=len(starts): return len(text)
    end=starts[line+1] if line+1<len(starts) else len(text); row=text[starts[line]:end].rstrip('\r\n')
    return starts[line]+len(row.encode('utf-16-le','surrogatepass')[:2*column].decode('utf-16-le','ignore'))
def formatted(text,edits):
    if edits is None: return None
    if text is None or not isinstance(edits,list): raise Refused('formatting of an unknown file')
    spans=[]
    for e in edits:
        if not isinstance(e,dict) or set(e)!={'range','newText'} or not isinstance(e['newText'],str): raise Refused('an unclear formatting answer')
        a,b=place(text,e['range']['start']),place(text,e['range']['end'])
        if a>b: raise Refused('an unclear formatting answer')
        spans.append((a,b,e['newText']))
    out=''; at=0
    for a,b,new in sorted(spans,key=lambda s:s[:2]):
        if a<at: raise Refused('an unclear formatting answer')
        out+=text[at:a]+new; at=b
    if not same(out+text[at:],text): raise Refused('formatting that changes the code')
    return edits
class Relay:
    def __init__(self,access,say):
        self.access=access; self.say=say; self.commands=set(); self.asked={}; self.asks=set(); self.docs={}
    def editable(self,uri):
        path=local(uri); root=path and next((r for r in self.access.roots if inside(path,[r])),None)
        return bool(root) and not any(p.startswith('.') for p in path[len(root):].split('/')) and path.endswith(EDITABLE) and not self.access.hides(path)
    def problem(self,value):
        if isinstance(value,list): return next((p for p in map(self.problem,value) if p),None)
        if not isinstance(value,dict): return None
        uris=[]
        if value.get('changes') is not None:
            if not isinstance(value['changes'],dict): return 'an unclear edit'
            uris+=value['changes']
        if value.get('documentChanges') is not None:
            if not isinstance(value['documentChanges'],list): return 'an unclear edit'
            for c in value['documentChanges']:
                if not isinstance(c,dict): return 'an unclear edit'
                named=[c[k] for k in ('uri','oldUri','newUri') if k in c]+([c['textDocument'].get('uri')] if isinstance(c.get('textDocument'),dict) else [])
                if not named: return 'an unclear edit'
                uris+=named
        for uri in uris:
            if not self.editable(uri): return f'an edit to {uri}'
        if (why:=stray(value)): return why
        name=value.get('command')
        if name is not None and not isinstance(name,dict) and (not isinstance(name,str) or name not in self.commands): return f'the editor command {name}'
        return next((p for k,v in value.items() if k!='data' and (p:=self.problem(v))),None)
    def trim(self,method,value):
        if method=='textDocument/completion' and isinstance(value,dict):
            if (why:=self.problem({k:v for k,v in value.items() if k!='items'})): raise Refused(why)
            if not isinstance(value.get('items'),list): raise Refused('an unclear completion answer')
            return {**value,'items':self.trim('items',value['items'])}
        if not isinstance(value,list):
            if (why:=self.problem(value)): raise Refused(why)
            return value
        kept=[]
        for item in value:
            if (why:=self.problem(item)): self.say(f'refused {why}')
            else: kept.append(item)
        return kept
    def outward(self,raw):
        try: m=tidy(raw)
        except Refused as e: self.say(f'refused {e}'); return []
        if 'method' not in m:
            key=json.dumps(m['id'])
            if key not in self.asked: self.say('refused an answer to nothing'); return []
            method,text=self.asked.pop(key)
            if 'error' in m: return [('client',{**m,'error':clean({k:v for k,v in m['error'].items() if k in ('code','message')})})]
            try:
                if method=='initialize': m['result'],names=welcome(m['result']); self.commands=names|{'dart.goToLocation'}
                elif method in FORMATTING: formatted(text,m['result'])
                else: m['result']=self.trim(method,clean(m['result']))
            except (Refused,KeyError,TypeError,AttributeError) as e: self.say(f'refused {e}' if isinstance(e,Refused) else 'refused an unclear answer'); m['result']=None
            return [('client',m)]
        if 'params' in m: m['params']=clean(m['params'])
        why=self.refusal(m)
        if not why:
            if 'id' in m: self.asks.add(json.dumps(m['id']))
            return [('client',m)]
        self.say(f'refused {why}')
        if 'id' not in m: return []
        if m['method']=='workspace/applyEdit': return [('server',{'jsonrpc':'2.0','id':m['id'],'result':{'applied':False}})]
        if m['method']=='workspace/configuration' and isinstance(m.get('params'),dict) and isinstance(m['params'].get('items'),list): return [('server',{'jsonrpc':'2.0','id':m['id'],'result':[None]*len(m['params']['items'])})]
        return [('server',{'jsonrpc':'2.0','id':m['id'],'error':{'code':-32601,'message':'pubjail refused this'}})]
    def refusal(self,m):
        method=m['method']; params=m.get('params')
        if method not in FORWARD: return f'the message {method}'
        if method=='workspace/applyEdit':
            if not any(a[0]=='workspace/executeCommand' for a in self.asked.values()): return 'an edit that you did not ask for'
            return self.problem(params)
        if method=='workspace/configuration':
            items=params.get('items') if isinstance(params,dict) else None
            if not isinstance(items,list) or any(not isinstance(i,dict) or i.get('section')!='dart' for i in items): return 'to share other editor settings'
        if method=='client/registerCapability':
            listed=params.get('registrations') if isinstance(params,dict) else None
            if not isinstance(listed,list): return 'an unclear registration'
            kept=[]
            for r in listed:
                if (new:=registration(r)): kept.append(new)
                else: self.say(f'refused to register {r.get("method") if isinstance(r,dict) else None}')
            if not kept: return 'an empty registration'
            params['registrations']=kept
        if method=='$/progress':
            value=params.get('value') if isinstance(params,dict) else None
            if not isinstance(value,dict) or value.get('kind') not in ('begin','report','end'): return 'an unclear progress message'
        return self.problem(params)
    def inward(self,m):
        method=m.get('method'); params=m.get('params'); params=params if isinstance(params,dict) else {}
        if method is None:
            key=json.dumps(m.get('id'))
            if key not in self.asks: return []
            self.asks.discard(key); return [('server',m)]
        params.pop('partialResultToken',None); uri=None
        if 'textDocument' in params:
            uri=params['textDocument'].get('uri') if isinstance(params['textDocument'],dict) else None; path=local(uri)
            if not path or self.access.hides(path) or not SHOWN.search(path): return [('client',{'jsonrpc':'2.0','id':m['id'],'result':None})] if 'id' in m else []
        if method=='workspace/didChangeConfiguration':
            settings=params.get('settings'); m={**m,'params':{'settings':{'dart':settings['dart']} if isinstance(settings,dict) and 'dart' in settings else None}}
        if method in ('textDocument/willSaveWaitUntil','textDocument/willSave'): return [('client',{'jsonrpc':'2.0','id':m['id'],'result':None})] if 'id' in m else []
        if method=='dart/connectToDtd' and 'id' in m: return [('client',{'jsonrpc':'2.0','id':m['id'],'error':{'code':-32601,'message':'pubjail does not connect package code to the Dart Tooling Daemon'}})]
        if method=='textDocument/didOpen': self.docs[uri]=[params['textDocument']['text']]
        elif method=='textDocument/didChange' and uri in self.docs:
            self.docs[uri]+=params['contentChanges']
            if len(self.docs[uri])>500: self.current(uri)
        elif method=='textDocument/didClose': self.docs.pop(uri,None)
        if 'id' in m: self.asked[json.dumps(m['id'])]=(method,self.current(uri) if method in FORMATTING else None)
        out=[('server',m)]
        if method=='workspace/didChangeWorkspaceFolders' and any(not (p:=local(f.get('uri'))) or not inside(p,self.access.folders) for f in params['event'].get('added',[])): out.append(('client',{'jsonrpc':'2.0','method':'window/showMessage','params':{'type':2,'message':'pubjail: restart the analysis server to read the folder you added'}}))
        return out
    def current(self,uri):
        if uri not in self.docs: return None
        text,*changes=self.docs[uri]
        for c in changes:
            if c.get('range') is None: text=c['text']
            else: a,b=place(text,c['range']['start']),place(text,c['range']['end']); text=text[:a]+c['text']+text[b:]
        self.docs[uri]=[text]; return text
