import os,sys
sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
changed='workspace/didChangeConfiguration'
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
def begin(data): p=subprocess.run(['/usr/bin/python3','-I',root+'/lib/editor/server.py',FAKE],input=data,capture_output=True,cwd='/',env={'HOME':home,'PATH':'/usr/bin:/bin','PUBJAIL_HOME':base,'PUB_CACHE':cache}); words=set(p.stderr.decode().strip().split('\n')); shown=[json.loads(x[x.index('{'):])['params']['message'] for x in p.stdout.decode().split('Content-Length: ')[1:]]; begin.shown=shown; return p.returncode==1 and words<=WORDS and set(shown)<=words
framed=lambda m:(lambda d:b'Content-Length: %d\r\n\r\n'%len(d)+d)(json.dumps(m).encode()); opening=lambda u:framed({'id':1,'method':'initialize','params':{'workspaceFolders':[{'uri':u,'name':'x'}]}})
odd_name=home+'/code/[a](command:b)'; put(odd_name+'/.pubjailhide'); os.chmod(odd_name+'/.pubjailhide',0)
for name,data in {'text outside the protocol':b'[a](command:b): 1\r\n\r\n','another first message':framed({'method':'[a](command:b)'}),'an unclear first message':framed({'method':'initialize','params':{'workspaceFolders':3}}),'a folder with an odd name':opening(uri(urllib.parse.quote(odd_name))),'your home folder':opening(uri(home))}.items(): check(f'a start with {name} says only fixed words',begin(data))
for name,lines,said_so in (('a line that is too long','b'*1000,'too long'),('too many lines','\n'.join(f'n{i}.txt' for i in range(5001)),'too many'),('a list that is a link',None,'normal file')):
    listed=home+'/code/listed/'+name.replace(' ','_'); put(listed+'/pubspec.yaml'); put(listed+'/.pubjailhide',lines) if lines else os.symlink(listed+'/pubspec.yaml',listed+'/.pubjailhide'); check(f'VS Code shows a message about {name}',begin(opening(uri(listed))) and len(begin.shown)==1 and said_so in begin.shown[0])
nestled=home+'/code/nestled'; put(nestled+'/pubspec.yaml'); put(nestled+'/.dart_tool/package_config.json','['*200000); check('a package list with thousands of brackets does not stop the start',access(nestled).unclear is None)
faulty=T+'/faulty'; shutil.copytree(root+'/lib',faulty+'/lib'); t=open(faulty+'/lib/editor/server.py').read(); put(faulty+'/lib/editor/server.py',t.replace('access=Access(','access=1/0;Access(')); w=Window(tree=faulty); check('VS Code shows a message after an error at the start',until(lambda: any('stopped after an error' in str((m.get('params') or {}).get('message')) for m in w.all),20)); w.p.wait(20)
broken=T+'/broken'; shutil.copytree(root+'/lib',broken+'/lib'); put(broken+'/lib/editor/editor.sb','(version 1)(nonsense)'); w=Window(tree=broken); check('VS Code shows a message when the sandbox does not start',until(lambda: any('sandbox did not start' in str((m.get('params') or {}).get('message')) for m in w.all),20)); w.p.wait(20); stopped('nothing runs after that')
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
kept_list=permit(home+'/code/near'); r=clean(W); check("clean deletes this project's editor folder only",r.returncode==0 and boxes.gone(mine) and os.path.exists(other)); r=clean(W,'--all'); check('clean --all deletes every editor folder',r.returncode==0 and not os.path.exists(other)); check('clean keeps your list of folders',open(kept_list).read()==home+'/code/near\n')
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
done()
