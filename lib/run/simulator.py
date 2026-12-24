import ctypes,glob,json,os,plistlib,pty,random,re,select,shutil,signal,socket,subprocess,sys,threading,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import phone
from phone import fail
HERE=os.path.dirname(os.path.abspath(__file__)); HOME=os.path.realpath(os.path.expanduser('~')); FOLDER=HOME+'/Library/Developer/CoreSimulator/Devices'
KEEP={'com.apple.metal.simulator','com.apple.metal.simulator.SpringBoard','com.apple.metal.simulator.backboardd','com.apple.metal.simulator.SBRendererService','com.apple.IOSurface.Remote','IndigoHIDRegistrationPort'}
CLIPBOARD='com.apple.coredevice.dtpasteboardd'; BRIDGE='com.apple.CoreSimulator.bridge'; OLD_CLIPBOARD='com.apple.CoreSimulator.SimPasteboardInterface'
ID=re.compile(r'[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}')
def simctl(*c,seconds=300,env={}):
    try: r=subprocess.run(['/usr/bin/xcrun','simctl',*c],stdin=subprocess.DEVNULL,capture_output=True,text=True,errors='replace',timeout=seconds,env={'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','HOME':HOME,'LANG':'en_US.UTF-8',**env})
    except subprocess.TimeoutExpired: return 1,'the simulator did not answer'
    return r.returncode,(r.stdout+(r.stderr if r.returncode else '')).strip()
def last(text): return ''.join(c for c in text.split('\n')[-1] if c.isprintable())[-300:]
def kinds():
    code,text=simctl('list','-j','runtimes')
    try: found=[r for r in json.loads(text)['runtimes'] if r.get('isAvailable') and r.get('platform')=='iOS']
    except (ValueError,KeyError): found=[]
    return sorted(found,key=lambda r:[int(x) for x in re.findall(r'\d+',r['version'])],reverse=True)
def host(udid):
    end=time.monotonic()+180
    while True:
        code,text=simctl('spawn',udid,'launchctl','print',f'user/{os.getuid()}')
        found=set(re.findall(r'"([^"\n]+)" = \{(?:(?!\n\t+\}).)*?host-side = 1',text,re.S)); count=text.count('host-side = 1')
        if not code and len(found)>3 and len(found)==count: return found
        if time.monotonic()>end: fail(f"could not list the simulator's connections to your Mac, so the app was not installed (code {code}, {len(found)} of {count}{', '+last(text) if code else ''})")
        time.sleep(1)
def choose(want):
    found=kinds()
    if not found: fail('Xcode has no iPhone simulator on this Mac. Add one in Xcode under Settings, Components')
    tests=[lambda n:n.casefold()==want.casefold()] if want not in ('','simulator') else [lambda n:re.fullmatch(r'iPhone \d+ Pro',n),lambda n:re.fullmatch(r'iPhone \d+',n),lambda n:n.startswith('iPhone')]
    for test in tests:
        for r in found:
            hits=[t for t in r.get('supportedDeviceTypes',[]) if test(t['name'])]
            if hits: return max(hits,key=lambda t:[int(x) for x in re.findall(r'\d+',t['name'])]),r
    fail(f'{want} was not found: no connected device and no simulator has that name')
class Sandbox(ctypes.Structure): _fields_=[('builtin',ctypes.c_char_p),('data',ctypes.c_void_p),('size',ctypes.c_size_t)]
def rules(out,values):
    lib=ctypes.CDLL('/usr/lib/libsandbox.1.dylib'); lib.sandbox_create_params.restype=ctypes.c_void_p; lib.sandbox_set_param.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_char_p]
    lib.sandbox_compile_file.restype=ctypes.POINTER(Sandbox); lib.sandbox_compile_file.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.POINTER(ctypes.c_char_p)]
    p=lib.sandbox_create_params(); keep=[(k.encode(),v.encode()) for k,v in values.items()]; e=ctypes.c_char_p()
    for k,v in keep:
        if lib.sandbox_set_param(p,k,v): fail("could not prepare the simulator's sandbox")
    r=lib.sandbox_compile_file(os.path.join(HERE,'simulator.sb').encode(),p,ctypes.byref(e))
    if not r: fail("could not prepare the simulator's sandbox: "+last((e.value or b'').decode('utf-8','replace').split('\n')[0]))
    with open(out,'wb') as f: f.write(ctypes.string_at(r.contents.data,r.contents.size))
def locked(pid,path):
    f=ctypes.CDLL(None).sandbox_check; f.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int]; return f(pid,b'file-read-data',1|0x40000000,ctypes.c_char_p(path.encode()))==1
def programs(udid):
    rows=[l.split(None,2) for l in subprocess.run(['/bin/ps','-axwwo','pid=,ppid=,command='],capture_output=True,text=True,errors='replace').stdout.split('\n') if l.strip()]
    first=[int(r[0]) for r in rows if len(r)==3 and r[2].startswith('launchd_sim ') and f'/{udid}/' in r[2]]; out=list(first)
    for p in out: out+=[int(r[0]) for r in rows if int(r[1])==p]
    return first,out
def compiler(out,*c):
    r=phone.run('/usr/bin/xcrun',*c,'-o',out,text=True)
    if r.returncode: fail("could not prepare the simulator's sandbox: "+last(r.stderr.strip()))
def stop(udid): return subprocess.run(['/usr/bin/python3','-I',os.path.join(os.path.dirname(HERE),'stop.py'),os.path.join(FOLDER,udid,'data')],stdin=subprocess.DEVNULL).returncode==0
def there(path):
    try: os.lstat(path)
    except FileNotFoundError: return False
    except OSError: pass
    return True
def number(path):
    try: s=os.lstat(path); return s.st_dev,s.st_ino
    except OSError: return None
def trash(mark): top=os.path.realpath(os.confstr(65537)); return [p for p in (os.path.join(top,n) for n in os.listdir(top) if n.startswith('Deleting-')) if mark and number(p+'/data')==mark]
def erase(path,seconds=900):
    base=os.path.dirname(HERE)
    p=subprocess.Popen(['/usr/bin/sandbox-exec','-D','TARGET='+path,'-f',base+'/clean.sb','/usr/bin/python3','-I',base+'/erase.py',path],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    for wait in (min(20,seconds),seconds):
        try: return p.wait(wait)==0
        except subprocess.TimeoutExpired:
            if wait<seconds: print('pubjail: deleting the simulator takes longer than usual, because the app made very many files',file=sys.stderr,flush=True)
    os.killpg(p.pid,signal.SIGKILL); p.wait(); return False
def warn(m): print('pubjail: WARNING: '+m,file=sys.stderr,flush=True)
MARK=re.compile(r'\d+:\d+')
def clear(note,udid=None):
    try:
        with open(note) as f: old=f.read().split()
    except (OSError,ValueError): old=['?'] if there(note) else None
    if udid and (old is None or udid not in old): old=[udid]
    if old is None: return
    known=next((tuple(map(int,m.split(':'))) for m in old if MARK.fullmatch(m)),None); old=[u for u in old if not MARK.fullmatch(u)]
    if not old or not all(ID.fullmatch(u) for u in old): warn('the note about the last simulator is damaged. If a simulator named "pubjail iPhone ..." is left, delete it in Xcode and do not start it: outside pubjail it is not locked')
    for u in (u for u in old if ID.fullmatch(u)):
        place=os.path.join(FOLDER,u); data=os.path.join(place,'data'); stopped=stop(u)
        for p in (data+'/tmp',data):
            if os.path.islink(p): os.unlink(p)
        simctl('shutdown',u); stopped=stop(u) and stopped or stop(u)
        if not stopped: warn('a program from the simulator is still running, inside its sandbox')
        if there(data) and not erase(data): warn(f'could not delete everything in {data}')
        mark=number(data)
        if mark:
            with open(note+'.new','w') as f: f.write(f'{u} {mark[0]}:{mark[1]}')
            os.rename(note+'.new',note)
        mark=mark or known
        for n in range(3):
            simctl('shutdown',u); simctl('delete',u); code,text=simctl('list','devices')
            if not code and u not in text: break
            time.sleep(1)
        else: fail(f'the simulator {u} could not be deleted. Delete it in Xcode, and do not start it: outside pubjail it is not locked')
        end=time.monotonic()+30
        while there(place) and time.monotonic()<end: time.sleep(.1)
        for p in (place,*trash(mark),f'{HOME}/Library/Logs/CoreSimulator/{u}','/private/var/tmp/com.apple.CoreSimulator.SimDevice.'+u):
            if there(p) and not erase(p): warn(f'could not delete {p}')
    if there(note): os.remove(note)
class Simulator:
    def __init__(self,kind,runtime,state): self.kind,self.runtime,self.state=kind,runtime,state; self.note=os.path.join(state,'simulator'); self.udid=None; self.holder=None; self.over=False
    def close(self,*_):
        for n in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP): signal.signal(n,signal.SIG_IGN)
        if self.over: return
        self.over=True
        try:
            if self.udid: clear(self.note,self.udid)
        finally:
            if self.holder and self.holder.poll() is None: self.holder.kill()
    def boot(self,folder):
        clear(self.note); held=signal.pthread_sigmask(signal.SIG_BLOCK,(signal.SIGTERM,signal.SIGINT,signal.SIGHUP)); code,text=simctl('create','pubjail '+self.kind['name'],self.kind['identifier'],self.runtime['identifier']); u=text.split('\n')[-1]
        if code or not ID.fullmatch(u): signal.pthread_sigmask(signal.SIG_SETMASK,held); fail('could not create a simulator: '+last(text))
        self.udid=u
        with open(self.note,'w') as f: f.write(u)
        signal.pthread_sigmask(signal.SIG_SETMASK,held)
        self.port=random.SystemRandom().randint(20000,48000); self.master,self.slave=pty.openpty(); tty=os.ttyname(self.slave); device=os.path.join(FOLDER,u); logs=f'{HOME}/Library/Logs/CoreSimulator/{u}'; os.makedirs(logs,exist_ok=True)
        guard=os.path.join(folder,'guard.dylib'); compiled=os.path.join(folder,'rules'); hold=os.path.join(folder,'hold')
        compiler(guard,'--sdk','iphonesimulator','clang','-arch','arm64','-arch','x86_64','-mios-simulator-version-min=15.0','-dynamiclib',os.path.join(HERE,'guard.c')); compiler(hold,'--sdk','macosx','clang','-fobjc-arc','-framework','Foundation',os.path.join(HERE,'hold.m'))
        rules(compiled,{'RUNTIME':os.path.realpath(self.runtime['runtimeRoot']),'DEVICE':device,'LOGS':logs,'SOCKETS':'/private/var/tmp/com.apple.CoreSimulator.SimDevice.'+u,'GUARD':guard,'LOG':tty,'PORT':str(self.port)})
        code,text=simctl('boot',u,env={'SIMCTL_CHILD_DYLD_INSERT_LIBRARIES':guard,'SIMCTL_CHILD_PUBJAIL_RULES':compiled,'SIMCTL_CHILD_PUBJAIL_LOG':tty})
        if code: fail('the simulator did not start: '+last(text))
        code,text=simctl('bootstatus',u,seconds=600)
        if code: fail('the simulator did not finish starting: '+last(text))
        self.check()
        simctl('spawn',u,'launchctl','bootout',f'user/{os.getuid()}/{CLIPBOARD}',seconds=120)
        given=os.path.join(device,'bridge.plist'); domain=f'user/{os.getuid()}'
        try:
            with open(os.path.join(device,'data/Library/LaunchDaemons',BRIDGE+'.plist'),'rb') as f: bridge=plistlib.load(f)
            del bridge['MachServices'][OLD_CLIPBOARD]
            with open(given,'wb') as f: plistlib.dump(bridge,f)
        except (OSError,ValueError,KeyError,TypeError,plistlib.InvalidFileException): fail("could not close the simulator's clipboard, so the app was not installed")
        end=time.monotonic()+300; code=text=''
        while True:
            why=simctl('spawn',u,'launchctl','bootout',f'{domain}/{BRIDGE}',seconds=120)[1]; code,text=simctl('spawn',u,'launchctl','print',f'{domain}/{BRIDGE}',seconds=120)
            if code and 'Could not find service' in text: break
            if time.monotonic()>end: fail("could not close the simulator's clipboard, so the app was not installed: "+last(why or text))
            time.sleep(1)
        shut=host(u)-KEEP|{'com.apple.CoreSimulator.host.bootstrap_port'}
        self.holder=subprocess.Popen([hold,phone.run('/usr/bin/xcode-select','-p',text=True).stdout.strip(),u,str(programs(u)[0][0]),*sorted(shut)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,start_new_session=True)
        answer=self.holder.stdout.readline().strip() if select.select([self.holder.stdout],[],[],300)[0] else 'no answer'
        if answer!='ready':
            try: code=self.holder.wait(5)
            except subprocess.TimeoutExpired: code='-'
            fail(f"could not close the simulator's connections to your Mac, so the app was not installed (step {code}, {''.join(c for c in answer if c.isprintable())[:100]})")
        code,text=simctl('spawn',u,'launchctl','bootstrap',domain,given,seconds=300)
        if code: fail('the simulator did not restart its helper: '+last(text))
        self.mark(os.path.join(device,'data')); self.mark(logs)
    def mark(self,place):
        unmarked=['/usr/bin/find',place,'!','-xattrname','com.apple.quarantine']
        for _ in range(5):
            subprocess.run([*unmarked,'-exec','/usr/bin/xattr','-s','-w','com.apple.quarantine','0081;00000000;pubjail;','{}','+'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            left=subprocess.run(unmarked,stdin=subprocess.DEVNULL,capture_output=True).stdout
            if not left: return
        fail("could not mark the simulator's files as downloaded, so the app was not installed: "+last(ascii(left.decode(errors='replace').strip())))
    def check(self):
        first,every=programs(self.udid)
        if len(first)!=1 or len(every)<20 or not all(locked(p,'/Users') for p in every if alive(p)): fail("the simulator is not in pubjail's sandbox, so the app was not installed")
    def broken(self):
        if self.holder.poll()==7: fail('a program in the simulator tried to take over a closed connection to your Mac, so the simulator was stopped')
        if self.holder.poll()==9: fail('the simulator did not answer for more than 3 seconds, so pubjail stopped it. This can happen when your Mac is very busy')
    def start(self,app,bundle,ready):
        u=self.udid; place=os.path.join(FOLDER,u,'incoming'); os.makedirs(place); inside=os.path.join(place,'App.app'); shutil.copytree(app,inside,symlinks=True)
        code,text=simctl('install',u,inside,seconds=300)
        if code: fail('could not install the app: '+last(text))
        shutil.rmtree(place)
        code,text=simctl('launch','--terminate-running-process',u,bundle,'--enable-dart-profiling','--enable-checked-mode','--verify-entry-points','--vm-service-host=127.0.0.1',f'--vm-service-port={self.port}',env={'SIMCTL_CHILD_OS_ACTIVITY_DT_MODE':'enable'})
        pid=re.fullmatch(re.escape(bundle)+r': (\d+)',text.split('\n')[-1])
        if code or not pid: fail('could not start the app: '+last(text))
        pid=int(pid[1]); text=b''; found=None; end=time.monotonic()+90
        while not found:
            if time.monotonic()>end: fail('the app started but did not open its debug connection')
            self.broken()
            if not alive(pid): fail('the app closed right after it started')
            if select.select([self.master],[],[],.5)[0]: text=(text+os.read(self.master,65536))[-1<<20:]
            found=re.search(rb'Dart VM service is listening on http://127\.0\.0\.1:(\d{4,5})/([A-Za-z0-9_=-]+)/',text)
        self.check(); token=found.group(2).decode()
        if int(found.group(1))!=self.port or not phone.dart('127.0.0.1',self.port,token): fail("the app's debug connection is not the one that pubjail asked for, so it was not used")
        with open(ready+'.new','w') as f: json.dump({'port':self.port,'token':token,'udid':u,'version':self.runtime['version'],'build':self.runtime['buildversion']},f)
        os.rename(ready+'.new',ready); threading.Thread(target=phone.Phone({}).drain,args=(self.master,text),daemon=True).start()
        while alive(pid) and self.holder.poll() is None: time.sleep(.1)
        self.broken()
def alive(pid):
    try: os.kill(pid,0); return True
    except OSError: return False
def window():
    p=phone.run('/usr/bin/xcode-select','-p',text=True).stdout.strip(); hub=os.path.join(os.path.dirname(p),'Applications/DeviceHub.app')
    if os.path.isdir(hub): phone.run('/usr/bin/open','-g',hub)
if __name__=='__main__':
    os.chdir('/')
    if sys.argv[1]=='choose': choose(sys.argv[2])
    elif sys.argv[1]=='clear': clear(os.path.join(sys.argv[2],'simulator'))
    elif sys.argv[1]=='start':
        want,folder,project,ready,state=sys.argv[2:7]; folder=os.path.realpath(folder); apps=glob.glob(os.path.join(glob.escape(folder),'build','ios','iphonesimulator','*.app'))
        if len(apps)!=1: fail('expected one built app, found '+str(len(apps)))
        app=os.path.join(folder,'App.app'); os.rename(apps[0],app); bundle,program=phone.check(app,project,7); sim=Simulator(*choose(want),state)
        def leave(*_): sim.close(); os._exit(0)
        for n in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP): signal.signal(n,leave)
        parent=os.getppid()
        def watch():
            while os.getppid()==parent: time.sleep(1)
            os.kill(os.getpid(),signal.SIGTERM)
        threading.Thread(target=watch,daemon=True).start()
        print(f"pubjail: starting a locked {sim.kind['name']} simulator for {bundle}",file=sys.stderr,flush=True)
        try: sim.boot(folder); window(); sim.start(app,bundle,ready)
        finally: sim.close()
