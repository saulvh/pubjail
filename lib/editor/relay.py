import hmac,json,math,os,re,time,urllib.parse
from access import ODD,address,named,number_of
from boxes import fold
from dartcode import Head,loose,quoted,same
from shape import CHANGED,DIAGNOSTIC,KIND,LOCATION,MESSAGES,NOTHING,PLAIN,REPLIES,SYNC,TYPED,answers,edited,every,flag,follow,gate,note,num,pick,registration,settings,settled,welcome
FORMATTING={'textDocument/formatting','textDocument/rangeFormatting'}
SHOWN=re.compile(r'\.dart$|/(pubspec|analysis_options)\.yaml$|/lib/fix_data(\.yaml|/.*\.yaml)$',re.S)
class Refused(Exception): pass
ALONE={*FORMATTING,'textDocument/completion'}; OUTLINES={'dart/textDocument/publishOutline','dart/textDocument/publishFlutterOutline'}; DEEP=300; WAITING=1000
PREVIEW='pubjail stopped the Dart analysis of this window, because Flutter Widget Preview is not turned off. It runs analyzer plugins outside pubjail. Set "dart.flutterWidgetPreview" to "disabled" in your VS Code user settings, and remove it from the settings of this project. Then restart VS Code'
def shallow(value):
    level=[value]
    for _ in range(DEEP):
        level=[v for c in level for v in (c.values() if isinstance(c,dict) else c) if isinstance(v,(dict,list))]
        if not level: return True
    return False
def sound(value):
    try: json.dumps(value,ensure_ascii=False).encode(); return True
    except (UnicodeEncodeError,RecursionError): return False
HALF=re.compile('[\ud800-\udfff]'); PAIR=re.compile('[\U00010000-\U0010ffff]')
def joined(text): return text.encode('utf-16-le','surrogatepass').decode('utf-16-le','surrogatepass') if HALF.search(text) else text
def apart(text): return PAIR.sub(lambda m:chr(0xd800+(ord(m.group())-0x10000>>10))+chr(0xdc00+(ord(m.group())-0x10000&0x3ff)),text)
def strict(text,most=None):
    if most is not None and text.count(b'[')+text.count(b'{')>most: raise ValueError('a message with too many parts')
    def constant(name): raise ValueError('a number that is not in JSON')
    def whole(text): return int(text) if len(text)<18 else constant(text)
    def part(text): v=float(text[:400]); return v if len(text)<400 and math.isfinite(v) else constant(text)
    try: return json.loads(text,parse_constant=constant,parse_int=whole,parse_float=part)
    except RecursionError: raise ValueError('a message nested too deeply')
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
    def __init__(self,text,cut=False): self.text=text; self.cut=cut; self.rows={}; self.starts=[0,*(e.end() for e in re.finditer(r'\r\n|\n|\r',text))]
    def at(self,position):
        line,column=position['line'],position['character']
        if num(line) is NOTHING or num(column) is NOTHING: raise Refused('an unclear position')
        if line>=len(self.starts):
            if self.cut: return len(self.text)
            raise Refused('a position outside the file')
        if line not in self.rows:
            end=self.starts[line+1] if line+1<len(self.starts) else len(self.text); row=self.text[self.starts[line]:end].rstrip('\r\n'); self.rows[line]=(len(row),None if self.cut or row.isascii() else row.encode('utf-16-le','surrogatepass'))
        size,wide=self.rows[line]
        if not self.cut and column>(size if wide is None else len(wide)//2): raise Refused('a position outside the line')
        if wide is None: return self.starts[line]+min(column,size)
        units=wide[:2*column]
        if len(units)>1 and 0xd8<=units[-1]<=0xdb: raise Refused('a position inside a letter')
        return self.starts[line]+len(units.decode('utf-16-le','surrogatepass'))
def formatted(text,edits,asked):
    if text is None: raise Refused('formatting of an unknown file')
    lines=Lines(text); spans=[(lines.at(e['range']['start']),lines.at(e['range']['end']),e) for e in edits]
    if any(a>b for a,b,_ in spans): raise Refused('an unclear formatting answer')
    if asked:
        first,last=lines.at(asked['start']),lines.at(asked['end']); spans=[s for s in spans if first<=s[0] and s[1]<=last]
        if not loose(text,[(a,b,e['newText']) for a,b,e in spans]): raise Refused('formatting that is not safe next to another answer')
    out=[]; at=0; made=[]; last=None
    for a,b,e in sorted(spans,key=lambda s:s[:2]):
        if a<at: raise Refused('an unclear formatting answer')
        if a==last: made[-1][1]=e['range']['end']; made[-1][2].append(e['newText'])
        else: made.append([e['range']['start'],e['range']['end'],[e['newText']]])
        out.append(text[at:a]+e['newText']); at=last=b
    if not same(''.join(out)+text[at:],text): raise Refused('formatting that changes the code')
    return [{'range':{'start':a,'end':b},'newText':''.join(parts)} for a,b,parts in made]
FILES=('.dart','/pubspec.yaml','/analysis_options.yaml'); IDENTIFIER=re.compile(r'[A-Za-z_$][A-Za-z0-9_$]*'); WORDLY=re.compile(r'[\w$]'); IN_FILE={'dart.edit.organizeImports','dart.edit.fixAll','dart.edit.sortMembers'}
ASK={'pubjail':{'label':'Changes from Dart or a plugin','needsConfirmation':True,'description':'Check each change before you apply it'}}; WAIT=30; LOOK='editor.rename.enablePreview'
def spelled(uri):
    try: path=urllib.parse.unquote(uri[7:],errors='strict'); return path if uri[:8]=='file:///' and '\0' not in path else None
    except UnicodeDecodeError: return None
def chosen(options):
    name=options.get('name') if isinstance(options,dict) else None; return {'name':name} if isinstance(name,str) else {}
def files(value):
    if isinstance(value,str):
        if value[:5].lower()=='file:': yield value
    elif isinstance(value,list):
        for v in value: yield from files(v)
    elif isinstance(value,dict):
        for k,v in value.items():
            if k not in ('text','contentChanges','data','newText'): yield from files(v)
WORD=re.compile(r'[A-Za-z0-9_$]*'); KEY=re.compile(r'[A-Za-z0-9_./-]*')
class Spot:
    def __init__(self,path,text,place): self.lines=Lines(text); self.text=text; self.at=self.lines.at(place); self.dart=path.endswith('.dart'); self.strings=Head(text).strings if self.dart else []
    def beside(self,edit):
        if edit is None: return True
        for r in [edit['insert'],edit['replace']] if 'insert' in edit else [edit.get('range',edit)]:
            try: a,b=self.lines.at(r['start']),self.lines.at(r['end'])
            except Refused: return False
            if not a<=self.at<=b or not (WORD if self.dart else KEY).fullmatch(self.text,a,b) and not any(x<=a and b<=y for x,y in self.strings): return False
        return True
def bare(item):
    label=re.split(r'[({\n\u2026]',item['label'])[0]
    if not label.strip() or len(label)>100 or ODD.search(label): return NOTHING
    out={k:v for k,v in item.items() if k not in ('additionalTextEdits','insertTextMode')}; out['insertTextFormat']=1; out.update({'textEdit':{**out['textEdit'],'newText':label}} if 'textEdit' in out else {'insertText':label}); return out
def asking(changes):
    for c in changes:
        for e in c.get('edits',[c]):
            if e.get('insertTextFormat')==2: raise Refused('a snippet outside the open file')
            e['annotationId']='pubjail'
    return {'documentChanges':changes,'changeAnnotations':ASK}
class Relay:
    def __init__(self,access,say,clock=time.monotonic):
        self.access=access; self.say=say; self.clock=clock; self.commands=set(); self.asked={}; self.asks={}; self.docs={}; self.versions={}; self.opened={}; self.marked=set(); self.places=[]; self.started=None; self.file=None; self.count=0; self.synced=False; self.top=(None,None); self.key=os.urandom(32); self.queue=None; self.begun=self.stopped=False; self.ran={}; self.renames={}
        self.answers=answers(self.jump,self.action)
    def mine(self,found): return found.own and bool(found.rest) and (found.file or found.number is None) and not any(p.startswith('.') for p in found.rest)
    def single(self,found):
        for uri,path in self.opened.items():
            if path==found.shown: continue
            try:
                if path is None or number_of(os.stat(path))==found.number: return False
            except (FileNotFoundError,NotADirectoryError): pass
            except (OSError,ValueError): return False
        return True
    def alone(self,name): found=name and self.access.walk(address(name)); return bool(found) and found.file and self.single(found)
    def editable(self,uri,new=False):
        found=self.access.walk(uri,new)
        if not found or not self.mine(found) or not found.path.endswith(FILES) or self.access.hides(found.path) or not self.single(found): raise Refused('an edit to such a file')
        return found
    def runnable(self,uri):
        found=self.access.walk(uri); return bool(found) and found.file and self.mine(found) and found.shown in self.docs and self.single(found)
    def jump(self,value):
        if not isinstance(value,dict) or value.get('command')!='dart.goToLocation': return NOTHING
        given=pick(value.get('arguments'),every(LOCATION)); title=note(value.get('title'))
        return NOTHING if given is NOTHING or len(given)!=1 else {'title':'' if title is NOTHING else title,'command':'dart.goToLocation','arguments':given}
    def command(self,value):
        if not isinstance(value,dict) or not isinstance(value.get('command'),str) or value['command'] not in self.commands: return NOTHING
        given=value.get('arguments'); title=note(value.get('title')); return {'title':'' if title is NOTHING else title,'command':value['command'],'arguments':self.offer(value['command'],given if isinstance(given,list) else [])}
    def seal(self,call): return hmac.new(self.key,call.encode(),'sha256').hexdigest()
    def offer(self,name,given):
        call=json.dumps([self.file,'textDocument/codeAction',name,given]); token={'pubjail':{'call':call,'seal':self.seal(call)}}
        if name.startswith('refactor.') and len(given)==6 and given[5] is None: return [*given[:5],token]
        return [*given[:-1],{**given[-1],**token}] if given and isinstance(given[-1],dict) else [*given,token]
    def taken(self,name,listed):
        if not listed or not isinstance(listed[-1],dict) or 'pubjail' not in listed[-1]: return None,listed
        last=dict(listed[-1]); token=last.pop('pubjail'); call=token.get('call') if isinstance(token,dict) else None; seal=token.get('seal') if isinstance(token,dict) else None; rest=[*listed[:-1],*([last] if last else [])]
        if not isinstance(call,str) or not isinstance(seal,str) or not call.isascii() or not seal.isascii() or not hmac.compare_digest(self.seal(call),seal): return None,rest
        file,_,offered,given=json.loads(call)
        if offered!=name and (offered,name)!=('refactor.perform','refactor.validate'): return None,rest
        if name.startswith('refactor.') and len(given)==6 and (given[5] is None or isinstance(given[5],dict)): given[5]={**(given[5] or {}),**chosen(last)} or None
        elif name.startswith('refactor.') and len(given)==1 and isinstance(given[0],dict) and chosen(last.get('options')): options=given[0].get('options'); given[0]['options']={**(options if isinstance(options,dict) else {}),**chosen(last['options'])}
        return file,given
    def action(self,value):
        if not isinstance(value,dict): return NOTHING
        if isinstance(value.get('command'),str): return self.command(value)
        out=pick(value,{'title!':note,'kind':KIND,'isPreferred':flag,'diagnostics':[DIAGNOSTIC],'disabled':{'reason!':note},'command':self.command})
        if out is NOTHING or value.get('command') is not None and 'command' not in out: self.say('refused'); return NOTHING
        if value.get('edit') is not None:
            try: out['edit']=self.edit(value['edit'],self.file,not out.get('kind','').startswith('source'))
            except Refused: self.say('refused'); return NOTHING
        return out if 'edit' in out or 'command' in out or 'disabled' in out else NOTHING
    def edit(self,value,file,ask,known=None):
        if not isinstance(value,dict): raise Refused('an unclear edit')
        listed=value.get('documentChanges')
        if listed is None: listed=[{'textDocument':{'uri':u},'edits':e} for u,e in value['changes'].items()] if isinstance(value.get('changes'),dict) else None
        if not isinstance(listed,list): raise Refused('an unclear edit')
        out=[]; confirm=False; made=set()
        for c in listed:
            if not isinstance(c,dict): raise Refused('an unclear edit')
            if c.get('kind') in ('create','rename'):
                old,new=('oldUri','newUri') if c['kind']=='rename' else (None,'uri')
                got={k:self.editable(c.get(k),k==new) for k in (old,new) if k}
                if any(self.runs(f.shown) for f in got.values()): raise Refused('an edit to such a file')
                if got[new].number is not None: raise Refused('to replace a file')
                made.add(got[new].shown); confirm=True; out.append({'kind':c['kind'],**{k:address(f.shown) for k,f in got.items()},'options':{'overwrite':False,'ignoreIfExists':False}}); continue
            if 'kind' in c or not isinstance(c.get('textDocument'),dict): raise Refused('an unclear edit')
            found=self.editable(c['textDocument'].get('uri'),True); path=found.shown
            if found.number is None and path not in made: raise Refused('an edit to such a file')
            edits=pick(c.get('edits'),every(edited)); version=self.versions.get(path,1) if known and found.number is not None else num(c['textDocument'].get('version'))
            if edits is NOTHING: raise Refused('an unclear edit')
            if self.runs(path) or not (path==file and path in self.docs or known and known(path,edits)): confirm=True
            out.append({'textDocument':{'uri':address(path),'version':None if version is NOTHING else version},'edits':edits})
        if not confirm: return {'documentChanges':out}
        if not ask: raise Refused('an edit to another file')
        return asking(out)
    def runs(self,path):
        if path not in self.ran: found=path and self.access.walk(address(path),True); self.ran[path]=not found or any(self.fires(p) for p in (path,found.path))
        return self.ran[path]
    def fires(self,path):
        parts=fold(path).split('/'); return not path.endswith('.dart') or bool({'hook','analyzer_plugin'}&set(parts[:-1])) or parts[-1]=='flutter_test_config.dart'
    def text(self,path):
        if not self.synced: return None
        if path in self.docs: return self.current(path)
        found=self.access.walk(address(path)); return self.access.text_of(found) if found and found.file else None
    def renamed(self,old,new):
        def known(path,edits):
            text=self.text(path)
            names={old,old.lstrip('$')}-{''}
            if text is None or not names or not IDENTIFIER.fullmatch(new): return False
            lines=Lines(text); inner=[]; spans=sorted((lines.at(e['range']['start']),lines.at(e['range']['end'])) for e in edits)
            if any(x[1]>y[0] for x,y in zip(spans,spans[1:])): return False
            for e in edits:
                a,b=lines.at(e['range']['start']),lines.at(e['range']['end']); before=text[a:b]; dot='.' if before.startswith('.') else ''
                if a>=b or before[len(dot):] not in names or e['newText']!=dot+new or 'insertTextFormat' in e or WORDLY.match(text,b): return False
                if not dot and a and text[a-1]=='$' and before[0]!='$': inner.append(a-1)
                elif not dot and a and WORDLY.match(text,a-1): return False
            return not inner or quoted(text,inner)
        return known
    def answer(self,method,given,result):
        if method=='initialize': out,names=welcome(result); self.commands=names; return out
        if result is None: return None
        path,params=given
        if method in ALONE and not self.alone(path): raise Refused('a change to a file that is open twice')
        if method in FORMATTING:
            edits=pick(result,every(PLAIN))
            if edits is NOTHING or not path or self.runs(path): raise Refused('an unclear formatting answer')
            text,asked=params
            if self.current(path)!=text: raise Refused('formatting of older text')
            return formatted(text,edits,asked)
        if method=='textDocument/rename': return self.edit(result,None,True,self.renamed(*params)) if params else None
        if method=='workspace/willRenameFiles': return self.edit(result,None,True)
        if method not in self.answers: raise Refused('an answer to an unknown question')
        self.file=path
        out=pick(result,self.answers[method])
        if out is NOTHING: raise Refused('an unclear answer')
        if method=='textDocument/completion': return self.completed(path,params,out)
        if method=='completionItem/resolve': self.importing(path,out,params['data']['line'] if path else 0); return {**params,**{k:out[k] for k in ('detail','documentation','additionalTextEdits') if k in out}}
        return out
    def seen(self,path,edit): return path in self.opened.values() and all('textDocument' in c and c['textDocument']['uri']==address(path) for c in edit['documentChanges'])
    def looked(self,key,told):
        edit=self.renames.pop(key,None)
        if edit is None: return []
        off=isinstance(told,list) and len(told)==2 and told[0] is False and 'enablePreview' not in json.dumps(told[1])
        return [('client',{'jsonrpc':'2.0','id':json.loads(key),'result':{'documentChanges':[]}})]+self.question('rename',0,'workspace/applyEdit',{'edit':edit if off else asking(edit['documentChanges']),'metadata':{'isRefactoring':True}})
    def importing(self,path,item,line):
        edits=item.get('additionalTextEdits')
        if edits is None: return
        try:
            text=None if not self.alone(path) or self.runs(path) or not self.synced else self.current(path); places=None
            if text is not None: lines,head=self.head(text); top=lines.at({'line':line,'character':0}); places=head.imports([(lines.at(e['range']['start']),lines.at(e['range']['end']),e['newText']) for e in edits]) if all(lines.at(e['range']['end'])<=top for e in edits) else None
        except Refused: places=None
        if places is None or not all(self.access.imports(path,p) for p in places): del item['additionalTextEdits']
    def head(self,text):
        if self.top[0]!=text: self.top=(text,(Lines(text),Head(text)))
        return self.top[1]
    def completed(self,path,asked,out):
        whole=out if isinstance(out,dict) else {'items':out}; rest=whole.pop('itemDefaults',{})
        if not path or asked[1] is None: raise Refused('a completion in an unknown file')
        spot=Spot(path,asked[1],asked[0]); line=asked[0]['line']
        whole['items']=[i for i in (self.kept(path,settled(i,rest),spot,line,rest.get('data')) for i in whole['items']) if i is not NOTHING]; return whole if whole is out else whole['items']
    def kept(self,path,item,spot,line,data):
        if item is not NOTHING and self.runs(path): item=bare(item)
        if item is NOTHING or not spot.beside(item.get('textEdit')): return NOTHING
        self.importing(path,item,line)
        if path not in self.places: self.places.append(path)
        return {**item,'data':{'pubjail':self.places.index(path),'line':line,'data':item.get('data',data)}}
    def outward(self,raw):
        gate(self.access); self.ran={}
        if self.stopped: return []
        try: m=tidy(raw)
        except Refused: self.say('refused'); return []
        if 'method' not in m:
            key=json.dumps(m['id'])
            if key not in self.asked: self.say('refused'); return []
            method,given=self.asked.pop(key)
            if self.started and self.started[0]==key: self.started=None
            if 'error' in m:
                code=m['error'].get('code'); text=note(m['error'].get('message')) if sound(m['error'].get('message')) else NOTHING; return [('client',{**m,'error':{'code':code if type(code) is int and abs(code)<1<<31 else -32603,'message':'' if text is NOTHING else text}})]
            try:
                if not shallow(m) or not sound(m): raise Refused('an answer nested too deeply or with half a letter')
                m['result']=self.answer(method,given,m['result'])
            except (Refused,KeyError,TypeError,AttributeError,ValueError,RecursionError): self.say('refused'); m['result']=None
            if method=='textDocument/rename' and m['result'] and not self.seen(given[0],m['result']):
                self.renames[key]=m['result']; where=address(given[0]); return self.question('look',key,'workspace/configuration',{'items':[{'scopeUri':where,'section':n} for n in (LOOK,'[dart]')]})
            return [('client',m)]
        given=m.pop('params',None)
        try:
            if not shallow(raw) or not sound(raw): raise Refused('a message nested too deeply or with half a letter')
            if 'id' in m and len(self.asks)>=WAITING: raise Refused('one more question while many wait for an answer')
            params=self.request(m['method'],given)
            if params=={} and 'id' in m: return [('server',{'jsonrpc':'2.0','id':m['id'],'result':None})]
            if params is not None: m['params']=params
            if 'id' in m: self.count+=1; self.asks[self.count]=(m['method'],m['id']); m['id']=self.count
            return [('client',m)]
        except (Refused,KeyError,TypeError,AttributeError,ValueError,RecursionError): self.say('refused')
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
            kept=[]; followed={r['method']:r['id'] for r in params['registrations'] if isinstance(r,dict) and r.get('method') in SYNC and isinstance(r.get('id'),str)}
            if len(followed)==len(SYNC) and not self.synced: self.synced=True; kept=follow([followed[m] for m in SYNC])
            for r in params['registrations']:
                if isinstance(r,dict) and r.get('method') in (*SYNC,CHANGED,TYPED): continue
                if (new:=registration(r)): kept.append(new)
                else: self.say('refused')
            if not kept and (followed and self.synced or any(isinstance(r,dict) and r.get('method') in (CHANGED,TYPED) for r in params['registrations'])): return {}
            if not kept: raise Refused('an empty registration')
            return {'registrations':kept}
        if method not in MESSAGES: raise Refused('an unknown message')
        if MESSAGES[method] is None: return None
        if method=='textDocument/publishDiagnostics' and isinstance(params,dict) and (name:=named(params.get('uri'))) in self.marked and not self.access.walk(params['uri']): self.marked.discard(name); return {'uri':address(name),'diagnostics':[]}
        out=pick(params,MESSAGES[method])
        if out is NOTHING: raise Refused('an unclear message')
        if method=='textDocument/publishDiagnostics': name=named(out['uri']); (self.marked.add if out['diagnostics'] else self.marked.discard)(name)
        if method in OUTLINES and not self.runnable(params['uri']): raise Refused('an outline of such a file')
        if method=='client/unregisterCapability':
            out['unregisterations']=[r for r in out['unregisterations'] if r['method'] not in (*SYNC,CHANGED)]
            if not out['unregisterations']: return {}
        return out
    def question(self,kind,number,method,params): self.count+=1; self.asks[self.count]=(kind,number); return [('client',{'jsonrpc':'2.0','id':self.count,'method':method,'params':params})]
    def preview(self): items=[*({'section':'dart','scopeUri':address(n)} for n in self.access.names),{'section':'dart'}]; return self.question('preview',len(items),'workspace/configuration',{'items':items})
    def stop(self):
        self.stopped=True; self.queue=None; self.say('preview'); waiting=[('client',{'jsonrpc':'2.0','id':json.loads(k),'result':None}) for k in (*self.asked,*self.renames)]; self.asked={}; self.renames={}
        return [('client',{'jsonrpc':'2.0','method':'window/showMessage','params':{'type':1,'message':PREVIEW}}),*waiting,*[('client',{'jsonrpc':'2.0','method':'textDocument/publishDiagnostics','params':{'uri':address(n),'diagnostics':[]}}) for n in sorted(self.marked)],('stop',None)]
    def inward(self,m):
        method=m.get('method'); self.ran={}
        if self.stopped: return [('client',{'jsonrpc':'2.0','id':m['id'],'result':None})] if method and 'id' in m else []
        if method=='initialized' and not self.begun: self.begun=True; self.queue=[m]; return self.question('register',0,'client/registerCapability',{'registrations':[{'id':'pubjail','method':CHANGED,'registerOptions':{'section':'dart'}}]})+self.preview()
        if self.queue is not None and method and method not in ('shutdown','exit'): self.queue.append(m); return []
        out=self.passed(m); return out+self.preview() if method in (CHANGED,'workspace/didChangeWorkspaceFolders') else out
    def passed(self,m):
        method=m.get('method'); params=m.get('params'); params=params if isinstance(params,dict) else {}; empty=[('client',{'jsonrpc':'2.0','id':m['id'],'result':None})] if 'id' in m else []
        if method is None:
            kind,number=self.asks.pop(m['id'],(None,None)) if type(m.get('id')) is int else (None,None)
            if not kind or kind in ('register','rename'): return []
            if kind=='look': return self.looked(number,m.get('result'))
            if kind=='preview':
                told=m.get('result')
                if not isinstance(told,list) or len(told)!=number or not all(isinstance(v,dict) and v.get('flutterWidgetPreview')=='disabled' for v in told): return self.stop()
                queue,self.queue=self.queue or [],None; return [o for q in queue for o in self.inward(q)]
            if 'error' in m: return [('server',{'jsonrpc':'2.0','id':number,'error':{'code':-32603,'message':'the editor could not do this'}})]
            result=pick(m.get('result'),REPLIES[kind]) if kind in REPLIES else None
            return [('server',{'jsonrpc':'2.0','id':number,'result':None if result is NOTHING else result})]
        if method=='$/cancelRequest':
            key=json.dumps(params.get('id'))
            if self.renames.pop(key,None): return [('client',{'jsonrpc':'2.0','id':params['id'],'result':None})]
            if key in self.asked and self.asked[key][0]=='textDocument/rename': self.asked[key]=('textDocument/rename',(self.asked[key][1][0],None))
        params.pop('partialResultToken',None); path=None; given=None
        document=params.get('textDocument'); where=document.get('uri') if isinstance(document,dict) else None; held=False
        if method=='textDocument/didOpen' and isinstance(where,str) and where[:5].lower()=='file:': self.opened[where]=spelled(where)
        if method=='textDocument/didClose': self.opened.pop(where,None)
        if method in ('textDocument/didChange','textDocument/didSave','textDocument/didClose'):
            path=named(where); held=path in self.docs
            if not held: return empty
        elif 'textDocument' in params:
            found=self.access.walk(where,True)
            if not found or found.number and not found.file or self.access.hides(found.path) or not SHOWN.search(found.path) or method in FORMATTING and self.runs(found.shown): return empty
            path=found.shown
        if method=='completionItem/resolve':
            given=params; data=params.get('data'); n=data.get('pubjail') if isinstance(data,dict) else None; path=self.places[n] if type(n) is int and 0<=n<len(self.places) else None
            params={k:v for k,v in params.items() if k!='data'}
            if isinstance(data,dict) and data.get('data') is not None: params['data']=data['data']
            m={**m,'params':params}
        outside=False
        if method=='workspace/didChangeWatchedFiles': held=True; params['changes']=[c for c in params.get('changes') or [] if self.access.walk(c.get('uri'),True) or c.get('type')==3 and (name:=named(c.get('uri'))) and self.access.place(name)]
        if method=='workspace/didChangeWorkspaceFolders':
            event=params['event']; kept={k:[f for f in event.get(k) or [] if self.access.walk(f.get('uri'))] for k in ('added','removed')}; outside=len(kept['added'])<len(event.get('added') or []); params['event']=kept
        if method=='textDocument/codeAction' and isinstance(params.get('context'),dict): params['context']['diagnostics']=[{k:v for k,v in d.items() if k not in ('relatedInformation','codeDescription')} for d in params['context'].get('diagnostics') or []]
        if method!='initialize' and not held and not all(self.access.walk(u,True) for u in files(params)): return empty
        if method=='workspace/didChangeConfiguration':
            told=params.get('settings'); m={**m,'params':{'settings':{'dart':settings(told['dart'])} if isinstance(told,dict) and 'dart' in told else None}}
        if method in ('textDocument/willSaveWaitUntil','textDocument/willSave','textDocument/colorPresentation','dart/diagnosticServer'): return empty
        if method=='dart/connectToDtd' and 'id' in m: return [('client',{'jsonrpc':'2.0','id':m['id'],'error':{'code':-32601,'message':'pubjail does not connect package code to the Dart Tooling Daemon'}})]
        if method in ('textDocument/didOpen','textDocument/didChange') and path and type(document.get('version')) is int: self.versions[path]=document['version']
        if method=='textDocument/didOpen' and self.synced: self.docs[path]=[params['textDocument']['text']]
        elif method=='textDocument/didChange' and path in self.docs:
            self.docs[path]+=params['contentChanges']
            if len(self.docs[path])>500: self.current(path)
        elif method=='textDocument/didClose': self.docs.pop(path,None); self.versions.pop(path,None)
        elif method=='workspace/executeCommand' and 'id' in m:
            name=params.get('command'); listed=params.get('arguments') or []
            if name not in self.commands: return empty
            file,listed=self.taken(name,listed); m={**m,'params':{**params,'arguments':listed}}
            if name not in ('dart.logAction','refactor.validate'): self.started=(json.dumps(m['id']),file,file is None or name not in IN_FILE,self.clock()+WAIT*(4 if 'InWorkspace' in name else 1))
        elif method in FORMATTING: given=(self.current(path),params['range'] if method=='textDocument/rangeFormatting' else None)
        elif method=='textDocument/completion': given=(params.get('position'),self.current(path))
        elif method=='textDocument/rename': given=(self.word(path,params.get('position')),params.get('newName') or '')
        if 'id' in m: self.asked[json.dumps(m['id'])]=(method,(path,given))
        out=[('server',m)]
        if outside: out.append(('client',{'jsonrpc':'2.0','method':'window/showMessage','params':{'type':2,'message':'pubjail: restart the analysis server to read the folder you added'}}))
        return out
    def word(self,path,position):
        try: text=self.text(path); at=Lines(text).at(position)
        except (Refused,TypeError,KeyError): return ''
        row=text.rfind('\n',0,at)+1; end=text.find('\n',at); return next((w.group() for w in IDENTIFIER.finditer(text,row,len(text) if end<0 else end) if w.start()<=at<=w.end()),'')
    def current(self,path):
        if path not in self.docs: return None
        text,*changes=self.docs[path]
        for c in changes:
            if c.get('range') is None: text=c['text']
            else: text=apart(text); lines=Lines(text,True); a,b=lines.at(c['range']['start']),lines.at(c['range']['end']); text=text[:a]+c['text']+text[b:]
            text=joined(text)
        self.docs[path]=[text]; return text
