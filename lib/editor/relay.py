import json,math,re,time
from access import ODD,inside,local,named,real
from boxes import fold,gone
from dartcode import quoted,same
from shape import DIAGNOSTIC,EDIT,KIND,LOCATION,MESSAGES,NOTHING,PLAIN,SETTINGS,answers,every,flag,gate,note,num,pick,place,registration,welcome
FORMATTING={'textDocument/formatting','textDocument/rangeFormatting','textDocument/rangesFormatting','textDocument/onTypeFormatting'}
SHOWN=re.compile(r'\.dart$|/(pubspec|analysis_options)\.yaml$|/lib/fix_data(\.yaml|/.*\.yaml)$',re.S)
class Refused(Exception): pass
def strict(text):
    def constant(name): raise ValueError('a number that is not in JSON')
    def whole(text): return int(text) if len(text)<18 else constant(text)
    def part(text): v=float(text[:400]); return v if len(text)<400 and math.isfinite(v) else constant(text)
    return json.loads(text,parse_constant=constant,parse_int=whole,parse_float=part)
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
class Lines:
    def __init__(self,text): self.text=text; self.rows={}; self.starts=[0,*(e.end() for e in re.finditer(r'\r\n|\n|\r',text))]
    def at(self,position):
        line,column=position['line'],position['character']
        if num(line) is NOTHING or num(column) is NOTHING: raise Refused('an unclear position')
        if line>=len(self.starts): return len(self.text)
        if line not in self.rows:
            end=self.starts[line+1] if line+1<len(self.starts) else len(self.text); row=self.text[self.starts[line]:end].rstrip('\r\n'); self.rows[line]=(len(row),None if row.isascii() else row.encode('utf-16-le','surrogatepass'))
        size,wide=self.rows[line]
        if wide is None: return self.starts[line]+min(column,size)
        units=wide[:2*column]
        if len(units)>1 and 0xd8<=units[-1]<=0xdb: raise Refused('a position inside a letter')
        return self.starts[line]+len(units.decode('utf-16-le','surrogatepass'))
def formatted(text,edits):
    if text is None: raise Refused('formatting of an unknown file')
    lines=Lines(text); spans=[(lines.at(e['range']['start']),lines.at(e['range']['end']),e['newText']) for e in edits]
    if any(a>b for a,b,_ in spans): raise Refused('an unclear formatting answer')
    out=[]; at=0
    for a,b,new in sorted(spans,key=lambda s:s[:2]):
        if a<at: raise Refused('an unclear formatting answer')
        out.append(text[at:a]+new); at=b
    if not same(''.join(out)+text[at:],text): raise Refused('formatting that changes the code')
FILES=('.dart','/pubspec.yaml','/analysis_options.yaml'); IDENTIFIER=re.compile(r'[A-Za-z_$][A-Za-z0-9_$]*'); WORDLY=re.compile(r'[\w$]'); IN_FILE={'dart.edit.organizeImports','dart.edit.fixAll','dart.edit.sortMembers'}
ASK={'pubjail':{'label':'Changes from Dart or a plugin','needsConfirmation':True,'description':'Check each change before you apply it'}}; WAIT=30
def mark(name,given): return json.dumps([name,[a for a in given if not (name.startswith('refactor.') and isinstance(a,dict))]],sort_keys=True)
def files(value):
    if isinstance(value,str):
        if value[:5].lower()=='file:': yield value
    elif isinstance(value,list):
        for v in value: yield from files(v)
    elif isinstance(value,dict):
        for k,v in value.items():
            if k not in ('text','contentChanges','data','newText'): yield from files(v)
def bare(item):
    label=re.split(r'[({\n\u2026]',item['label'])[0]
    if not label.strip() or len(label)>100 or ODD.search(label): return NOTHING
    out={k:v for k,v in item.items() if k not in ('additionalTextEdits','insertTextFormat','insertTextMode')}; out['insertText']=label
    if 'textEditText' in out: out['textEditText']=label
    if 'textEdit' in out: out['textEdit']={**out['textEdit'],'newText':label}
    return out
class Relay:
    def __init__(self,access,say,clock=time.monotonic):
        self.access=access; self.say=say; self.clock=clock; self.commands=set(); self.asked={}; self.asks={}; self.docs={}; self.places=[]; self.offered={}; self.started=None; self.file=None
        self.answers=answers(self.command,self.action)
    def editable(self,uri):
        path=self.access.reach(uri); root=path and next((r for r in self.access.roots if inside(path,[r])),None)
        if not root or any(p.startswith('.') for p in path[len(root):].split('/')) or not path.endswith(FILES) or self.access.hides(path): raise Refused(f'an edit to {uri}')
        return path
    def command(self,value):
        if not isinstance(value,dict) or not isinstance(value.get('command'),str) or value['command'] not in self.commands: return NOTHING
        given=value.get('arguments'); given=given if isinstance(given,list) else []
        if value['command']=='dart.goToLocation':
            given=pick(given,every(LOCATION))
            if given is NOTHING or len(given)!=1: return NOTHING
        elif self.file:
            if len(self.offered)>5000: self.offered.clear()
            self.offered[mark(value['command'],given)]=self.file
        title=note(value.get('title')); return {'title':'' if title is NOTHING else title,'command':value['command'],'arguments':given}
    def action(self,value):
        if not isinstance(value,dict): return NOTHING
        if isinstance(value.get('command'),str): return self.command(value)
        out=pick(value,{'title!':note,'kind':KIND,'isPreferred':flag,'diagnostics':[DIAGNOSTIC],'disabled':{'reason!':note},'command':self.command})
        if out is NOTHING or value.get('command') is not None and 'command' not in out: self.say('refused an unclear action'); return NOTHING
        if value.get('edit') is not None:
            try: out['edit']=self.edit(value['edit'],self.file,not out.get('kind','').startswith('source'))
            except Refused as e: self.say(f'refused {e}'); return NOTHING
        return out if 'edit' in out or 'command' in out or 'disabled' in out else NOTHING
    def edit(self,value,file,ask,known=None):
        if not isinstance(value,dict): raise Refused('an unclear edit')
        listed=value.get('documentChanges')
        if listed is None: listed=[{'textDocument':{'uri':u},'edits':e} for u,e in value['changes'].items()] if isinstance(value.get('changes'),dict) else None
        if not isinstance(listed,list): raise Refused('an unclear edit')
        out=[]; confirm=False
        for c in listed:
            if not isinstance(c,dict): raise Refused('an unclear edit')
            if c.get('kind') in ('create','rename'):
                old,new=('oldUri','newUri') if c['kind']=='rename' else (None,'uri')
                for k in (old,new):
                    if k and (not self.editable(c.get(k)).endswith('.dart') or self.runs(local(c[k]))): raise Refused(f'an edit to {c.get(k)}')
                if not gone(local(c[new])) or not gone(named(c[new])): raise Refused(f'to replace {c[new]}')
                confirm=True; out.append({'kind':c['kind'],**{k:place(c[k]) for k in (old,new) if k},'options':{'overwrite':False,'ignoreIfExists':False}}); continue
            if 'kind' in c or not isinstance(c.get('textDocument'),dict): raise Refused('an unclear edit')
            uri=c['textDocument'].get('uri'); path=self.editable(uri); edits=pick(c.get('edits'),every(EDIT)); version=num(c['textDocument'].get('version'))
            if edits is NOTHING: raise Refused('an unclear edit')
            if self.runs(path) or not (path==file and path in self.docs or known and known(path,edits)): confirm=True
            out.append({'textDocument':{'uri':place(uri),'version':None if version is NOTHING else version},'edits':edits})
        if not confirm: return {'documentChanges':out}
        if not ask: raise Refused('an edit to another file')
        for c in out:
            for e in c.get('edits',[c]):
                if e.get('insertTextFormat')==2: raise Refused('a snippet outside the open file')
                e['annotationId']='pubjail'
        return {'documentChanges':out,'changeAnnotations':ASK}
    def runs(self,path):
        parts=fold(path).split('/'); return not path.endswith('.dart') or bool({'hook','analyzer_plugin'}&set(parts[:-1])) or parts[-1]=='flutter_test_config.dart'
    def text(self,path):
        if path in self.docs: return self.current(path)
        try:
            with open(path,encoding='utf-8',newline='') as f: return f.read(1<<24)
        except (OSError,UnicodeDecodeError): return None
    def renamed(self,old,new):
        def known(path,edits):
            text=self.text(path)
            names={old,old.lstrip('$')}-{''}
            if text is None or not names or not IDENTIFIER.fullmatch(new): return False
            lines=Lines(text); inner=[]
            for e in edits:
                a,b=lines.at(e['range']['start']),lines.at(e['range']['end']); before=text[a:b]; dot='.' if before.startswith('.') else ''
                if a>=b or before[len(dot):] not in names or e['newText']!=dot+new or 'insertTextFormat' in e or WORDLY.match(text,b): return False
                if not dot and a and text[a-1]=='$' and before[0]!='$': inner.append(a-1)
                elif not dot and a and WORDLY.match(text,a-1): return False
            return not inner or quoted(text,inner)
        return known
    def answer(self,method,given,result):
        if method=='initialize': out,names=welcome(result); self.commands=names|{'dart.goToLocation'}; return out
        if result is None: return None
        path,params=given
        if method in FORMATTING:
            edits=pick(result,every(PLAIN))
            if edits is NOTHING or not path or not path.endswith('.dart'): raise Refused('an unclear formatting answer')
            formatted(params,edits); return edits
        if method=='textDocument/rename': return self.edit(result,None,True,self.renamed(*params))
        if method=='workspace/willRenameFiles': return self.edit(result,None,True)
        if method not in self.answers: raise Refused(f'an answer to {method}')
        self.file=path
        if method=='textDocument/colorPresentation' and (not path or self.runs(path)): return []
        out=pick(result,self.answers[method])
        if out is NOTHING: raise Refused(f'an unclear answer to {method}')
        if method=='textDocument/completion': return self.completed(path,out)
        if method=='completionItem/resolve':
            out=self.kept(path,out,None)
            if out is NOTHING: raise Refused('a completion with an unclear name')
        return out
    def completed(self,path,out):
        whole=out if isinstance(out,dict) else {'items':out}; rest=whole.get('itemDefaults',{}).pop('data',None)
        whole['items']=[i for i in (self.kept(path,i,rest) for i in whole['items']) if i is not NOTHING]; return whole if whole is out else whole['items']
    def kept(self,path,item,rest):
        if not path or self.runs(path): item=bare(item)
        if item is NOTHING: return item
        if path and path not in self.places: self.places.append(path)
        return {**item,'data':{'pubjail':self.places.index(path) if path else -1,'data':item.get('data',rest)}}
    def outward(self,raw):
        gate(self.access)
        try: m=tidy(raw)
        except Refused as e: self.say(f'refused {e}'); return []
        if 'method' not in m:
            key=json.dumps(m['id'])
            if key not in self.asked: self.say('refused an answer to nothing'); return []
            method,given=self.asked.pop(key)
            if self.started and self.started[0]==key: self.started=None
            if 'error' in m:
                code=m['error'].get('code'); text=note(m['error'].get('message')); return [('client',{**m,'error':{'code':code if type(code) is int and abs(code)<1<<31 else -32603,'message':'' if text is NOTHING else text}})]
            try: m['result']=self.answer(method,given,m['result'])
            except (Refused,KeyError,TypeError,AttributeError,ValueError,RecursionError) as e: self.say(f'refused {e}' if isinstance(e,Refused) else 'refused an unclear answer'); m['result']=None
            return [('client',m)]
        given=m.pop('params',None)
        try:
            params=self.request(m['method'],given)
            if params is not None: m['params']=params
            if 'id' in m: self.asks[json.dumps(m['id'])]=m['method']
            return [('client',m)]
        except (Refused,KeyError,TypeError,AttributeError,ValueError,RecursionError) as e: self.say(f'refused {e}' if isinstance(e,Refused) else 'refused an unclear message')
        if 'id' not in m: return []
        if m['method']=='workspace/applyEdit': return [('server',{'jsonrpc':'2.0','id':m['id'],'result':{'applied':False}})]
        if m['method']=='workspace/configuration' and isinstance(given,dict) and isinstance(given.get('items'),list): return [('server',{'jsonrpc':'2.0','id':m['id'],'result':[None]*len(given['items'])})]
        return [('server',{'jsonrpc':'2.0','id':m['id'],'error':{'code':-32601,'message':'pubjail refused this'}})]
    def request(self,method,params):
        if method=='workspace/applyEdit':
            started=self.started; self.started=None
            if not started or self.clock()>started[3]: raise Refused('an edit that you did not ask for')
            return {'edit':self.edit(params['edit'],started[1],started[2])}
        if method=='client/registerCapability':
            kept=[]
            for r in params['registrations']:
                if (new:=registration(r)): kept.append(new)
                else: self.say(f'refused to register {r.get("method") if isinstance(r,dict) else None}')
            if not kept: raise Refused('an empty registration')
            return {'registrations':kept}
        if method not in MESSAGES: raise Refused(f'the message {method}')
        if MESSAGES[method] is None: return None
        out=pick(params,MESSAGES[method])
        if out is NOTHING: raise Refused(f'an unclear message {method}')
        return out
    def inward(self,m):
        method=m.get('method'); params=m.get('params'); params=params if isinstance(params,dict) else {}; empty=[('client',{'jsonrpc':'2.0','id':m['id'],'result':None})] if 'id' in m else []
        if method is None:
            kind=self.asks.pop(json.dumps(m.get('id')),None)
            if kind=='workspace/configuration' and isinstance(m.get('result'),list): m={**m,'result':[self.settings(r) for r in m['result']]}
            return [('server',m)] if kind else []
        params.pop('partialResultToken',None); path=None
        if 'textDocument' in params:
            path=self.access.reach(params['textDocument'].get('uri')) if isinstance(params['textDocument'],dict) else None
            if not path or self.access.hides(path) or not SHOWN.search(path) or method in FORMATTING and not path.endswith('.dart'): return empty
        if method=='completionItem/resolve':
            data=params.get('data'); n=data.get('pubjail') if isinstance(data,dict) else None; path=self.places[n] if type(n) is int and 0<=n<len(self.places) else None
            params={k:v for k,v in params.items() if k!='data'}
            if isinstance(data,dict) and data.get('data') is not None: params['data']=data['data']
            m={**m,'params':params}
        outside=False
        if method=='workspace/didChangeWatchedFiles': params['changes']=[c for c in params.get('changes') or [] if self.access.reach(c.get('uri'))]
        if method=='workspace/didChangeWorkspaceFolders':
            event=params['event']; kept={k:[f for f in event.get(k) or [] if self.access.reach(f.get('uri'))] for k in ('added','removed')}; outside=len(kept['added'])<len(event.get('added') or []); params['event']=kept
        if method=='textDocument/codeAction' and isinstance(params.get('context'),dict): params['context']['diagnostics']=[{k:v for k,v in d.items() if k not in ('relatedInformation','codeDescription')} for d in params['context'].get('diagnostics') or []]
        if method!='initialize' and not all(self.access.reach(u) for u in files(params)): return empty
        if method=='workspace/didChangeConfiguration':
            settings=params.get('settings'); m={**m,'params':{'settings':{'dart':self.settings(settings['dart'])} if isinstance(settings,dict) and 'dart' in settings else None}}
        if method in ('textDocument/willSaveWaitUntil','textDocument/willSave','dart/diagnosticServer'): return empty
        if method=='dart/connectToDtd' and 'id' in m: return [('client',{'jsonrpc':'2.0','id':m['id'],'error':{'code':-32601,'message':'pubjail does not connect package code to the Dart Tooling Daemon'}})]
        given=None
        if method=='textDocument/didOpen': self.docs[path]=[params['textDocument']['text']]
        elif method=='textDocument/didChange' and path in self.docs:
            self.docs[path]+=params['contentChanges']
            if len(self.docs[path])>500: self.current(path)
        elif method=='textDocument/didClose': self.docs.pop(path,None)
        elif method=='workspace/executeCommand' and 'id' in m:
            name=params.get('command'); listed=params.get('arguments') or []
            if name not in self.commands: return empty
            first=listed[0] if listed else None; first=first.get('path') if isinstance(first,dict) else first
            file=self.offered.get(mark(name,listed)) or (real(first) if isinstance(first,str) and first.startswith('/') and '\0' not in first else None)
            if name not in ('dart.logAction','refactor.validate'): self.started=(json.dumps(m['id']),file,name not in IN_FILE,self.clock()+WAIT*(4 if 'InWorkspace' in name else 1))
        elif method in FORMATTING: given=self.current(path)
        elif method=='textDocument/rename': given=(self.word(path,params.get('position')),params.get('newName') or '')
        if 'id' in m: self.asked[json.dumps(m['id'])]=(method,(path,given))
        out=[('server',m)]
        if outside: out.append(('client',{'jsonrpc':'2.0','method':'window/showMessage','params':{'type':2,'message':'pubjail: restart the analysis server to read the folder you added'}}))
        return out
    def settings(self,value): return {k:v for k,v in value.items() if k in SETTINGS} if isinstance(value,dict) else None
    def word(self,path,position):
        try: text=self.text(path); at=Lines(text).at(position)
        except (Refused,TypeError,KeyError): return ''
        row=text.rfind('\n',0,at)+1; end=text.find('\n',at); return next((w.group() for w in IDENTIFIER.finditer(text,row,len(text) if end<0 else end) if w.start()<=at<=w.end()),'')
    def current(self,path):
        if path not in self.docs: return None
        text,*changes=self.docs[path]
        for c in changes:
            if c.get('range') is None: text=c['text']
            else: lines=Lines(text); a,b=lines.at(c['range']['start']),lines.at(c['range']['end']); text=text[:a]+c['text']+text[b:]
        self.docs[path]=[text]; return text
