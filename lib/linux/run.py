import glob,json,os,re,select,shutil,socket,subprocess,sys,tempfile,termios,threading,time
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VALUED=('--flavor','-t','--target','--dart-define','-D','--dart-define-from-file')
PLATFORMS={'arm64-v8a':'android-arm64','x86_64':'android-x64','armeabi-v7a':'android-arm'}
def die(m): sys.exit('pubjail: '+''.join(c for c in m if c.isprintable()))
def say(m): print('pubjail: '+m,file=sys.stderr,flush=True)
def parse(args):
    device=flavor=''; options=[]; args=list(args)
    while args:
        a=args.pop(0); n,equals,v=a.partition('=')
        if n in ('-d','--device-id'):
            device=v if equals else args.pop(0) if args else ''
            if not device: die(f'{n} needs a device id')
        elif n in VALUED:
            if not equals:
                if not args: die(f'{n} needs a value')
                v=args.pop(0); options+=[n,v]
            else: options.append(a)
            if n=='--flavor': flavor=v
        else: die(f'flutter run does not support {a} yet; run pubjail --help for the options that work')
    if flavor and not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',flavor): die('invalid flavor name')
    return device,flavor,options
class Phone:
    def __init__(self,sdk,state):
        self.adb=sdk+'/platform-tools/adb'; self.state=state; self.device=self.app=self.port=''; self.log=self.writer=self.terminal=self.server=None; self.pair=''; self.over=False; self.free=threading.Semaphore(32)
        if not os.access(self.adb,os.X_OK): die(f'adb not found at {self.adb}; install Android SDK Platform-Tools')
    def ask(self,*a,seconds=60):
        try: r=subprocess.run([self.adb,*(['-s',self.device] if self.device else []),*a],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',timeout=seconds)
        except subprocess.TimeoutExpired: die('the Android device did not answer')
        return r.returncode,r.stdout.replace('\r','')
    def shell(self,*a): return self.ask('shell',*a)[1].strip()
    def choose(self,want):
        found=[l.split('\t')[0] for l in self.ask('devices')[1].splitlines() if l.endswith('\tdevice')]
        if want and want not in found: die(f'Android device {want} is not connected')
        if not found: die('no Android device or emulator is connected')
        if not want and len(found)>1: die('more than one Android device is connected ('+', '.join(found)+'); choose one with -d')
        self.device=want or found[0]; kind=self.shell('getprop','ro.product.cpu.abi')
        if kind not in PLATFORMS: die('unsupported device type '+kind)
        return PLATFORMS[kind]
    def emulator(self,step,app):
        if subprocess.run(['/usr/bin/python3','-I',ROOT+'/lib/run/emulator.py',step,self.adb,self.device,app],stdin=subprocess.DEVNULL).returncode: sys.exit(1)
    def install(self,apk,app,ours):
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*([.][A-Za-z][A-Za-z0-9_]*)+',app): die('the built app has an invalid id')
        if not ours: say(f"WARNING: the built app calls itself {app}, and pubjail did not find that id in android/app/build.gradle. If you don't know it, a package may have changed it")
        say(f'installing {app} on {self.device}'); self.emulator('before',app); code,out=self.ask('install','-r','-t',apk,seconds=600)
        if code:
            if 'INSTALL_FAILED_UPDATE_INCOMPATIBLE' in out: die(f'{app} is already on {self.device} with a different signing key, usually from a normal flutter run. To replace it and delete its data there, run: {self.adb} -s {self.device} uninstall {app}' if ours else f'another app with the id {app} is already on {self.device}, so nothing was installed')
            die('could not install the app: '+(out.strip().split('\n')[-1])[:300])
        self.app=app; self.shell('am','force-stop',app); self.emulator('after',app); start=self.shell('cmd','package','resolve-activity','--brief','-c','android.intent.category.LAUNCHER',app).split('\n')[-1]
        if not re.fullmatch(re.escape(app)+r'/[A-Za-z0-9_.]+',start): die("could not find the app's start screen")
        if self.ask('shell','am','start','-n',start)[0]: die('could not start the app')
    def connect(self):
        found=pid=None
        for _ in range(150):
            pid=self.shell('pidof',self.app)
            if pid.isdigit():
                hits=re.findall(r'Dart VM service is listening on http://127\.0\.0\.1:(\d{4,5})/[A-Za-z0-9_=-]+/',self.ask('logcat','-d','-v','raw','--pid='+pid)[1])
                if hits: found=int(hits[-1]); break
            select.select([],[],[],.2)
        if not found: die('the app started but did not open its debug connection')
        uid=re.search(rf'^package:{re.escape(self.app)} uid:(\d+)$',self.shell('cmd','package','list','packages','-U',self.app),re.M); owners=[c[7] for l in self.shell('cat','/proc/net/tcp','/proc/net/tcp6').splitlines() if len(c:=l.split())>7 and c[3]=='0A' and c[1].endswith(f':{found:04X}')]
        if not uid or int(uid[1])<10000 or not owners or any(o!=uid[1] for o in owners): die("the app's debug connection does not belong to the app")
        port=self.ask('forward','tcp:0',f'tcp:{found}')[1].strip()
        if not port.isdigit() or not 1024<=int(port)<=65535: die('could not connect to the app')
        self.port=port; self.pair=f'{self.device} tcp:{port} tcp:{found}'; self.log=subprocess.Popen([self.adb,'-s',self.device,'logcat','-v','time','--pid='+pid],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        path=self.state+'/app'
        if os.path.lexists(path): os.remove(path)
        self.server=socket.socket(socket.AF_UNIX); self.server.bind(path); self.server.listen(16); threading.Thread(target=self.serve,daemon=True).start()
    def serve(self):
        def copy(a,b):
            try:
                while d:=a.recv(65536): b.sendall(d)
            except OSError: pass
            for x in (a,b):
                try: x.shutdown(socket.SHUT_RDWR)
                except OSError: pass
        def pass_on(c):
            try:
                with c:
                    if not self.connected(): return
                    with socket.create_connection(('127.0.0.1',int(self.port)),10) as d:
                        d.settimeout(None); back=threading.Thread(target=copy,args=(d,c),daemon=True); back.start(); copy(c,d); back.join()
            except (OSError,RuntimeError): pass
            finally: self.free.release()
        while True:
            self.free.acquire()
            try: c=self.server.accept()[0]
            except OSError:
                self.free.release()
                if self.over: return
                time.sleep(.1); continue
            threading.Thread(target=pass_on,args=(c,),daemon=True).start()
    def connected(self):
        try: r=subprocess.run([self.adb,'forward','--list'],stdin=subprocess.DEVNULL,capture_output=True,text=True,errors='replace',timeout=10)
        except (OSError,subprocess.TimeoutExpired): return False
        return self.pair in [' '.join(l.split()) for l in r.stdout.splitlines()]
    def talk(self,p,reload):
        if os.isatty(0):
            self.terminal=termios.tcgetattr(0); t=termios.tcgetattr(0); t[3]&=~(termios.ICANON|termios.ECHO); t[6][termios.VMIN]=1; t[6][termios.VTIME]=0; termios.tcsetattr(0,termios.TCSANOW,t)
        while p.poll() is None:
            if not select.select([0],[],[],.2)[0]: continue
            d=os.read(0,4096)
            if not d:
                if self.terminal: p.terminate()
                else: p.stdin.close()
                return
            if b'r' in d or b'R' in d: reload()
            try: p.stdin.write(d); p.stdin.flush()
            except BrokenPipeError: return
    def close(self):
        if self.terminal:
            try: termios.tcsetattr(0,termios.TCSANOW,self.terminal)
            except termios.error: pass
        self.over=True
        if self.log: self.log.kill(); self.log.wait()
        if self.writer: self.writer.join(40)
        if self.server: self.server.close()
        for needed,*command in ((self.port,'forward','--remove','tcp:'+self.port),(self.app,'shell','am','force-stop',self.app)):
            try: needed and subprocess.run([self.adb,'-s',self.device,*command],stdin=subprocess.DEVNULL,capture_output=True,timeout=20)
            except (OSError,subprocess.TimeoutExpired): say(f'could not run adb {" ".join(command)}')
        if self.app: subprocess.run(['/usr/bin/python3','-I',ROOT+'/lib/run/emulator.py','off',self.adb,self.device,self.app],stdin=subprocess.DEVNULL)
        shutil.rmtree(self.state+'/run',ignore_errors=True)
PUT='''import json,os,shutil,sys
x,sdk,files=sys.argv[1:]; d=x+'/run'
if os.path.islink(d) or os.path.isfile(d): os.remove(d)
elif os.path.isdir(d): shutil.rmtree(d)
os.makedirs(d+'/sdk/platform-tools'); os.symlink('/run/pubjail/lib/run/adb',d+'/sdk/platform-tools/adb')
for n in ('build-tools','platforms','licenses','cmdline-tools','ndk','cmake'): os.symlink(sdk+'/'+n,d+'/sdk/'+n)
for n,t in json.loads(files).items(): open(d+'/'+n,'w').write(t)
'''
def run(b,phone,flavor,options,given):
    apk='build/app/outputs/flutter-apk/app-'+(flavor.lower()+'-' if flavor else '')+'debug.apk'; place=phone.state+'/run'; shutil.rmtree(place,ignore_errors=True); os.makedirs(place)
    if subprocess.run(['/usr/bin/python3','-I',ROOT+'/lib/collect.py',os.path.dirname(phone.state),b.p[len(b.x)-len(b.key):],place,apk],stdout=subprocess.DEVNULL).returncode or not os.path.isfile(place+'/'+apk): die('could not copy the built app')
    tools=sorted(glob.glob(glob.escape(b.sdk)+'/build-tools/*/aapt2'),key=lambda p:[int(n) for n in re.findall(r'\d+',p.split('/')[-2])])
    if not tools: die('no Android build-tools in '+b.sdk)
    with tempfile.TemporaryFile('w+') as f:
        if b.run(tools[-1],'dump','packagename',b.p+'/'+apk,trusted=True,stdout=f): die("could not read the app's id")
        f.seek(0); app=f.read().strip()
    phone.install(place+'/'+apk,app,not subprocess.run(['/usr/bin/python3','-I',ROOT+'/lib/run/known.py',b.w,app]).returncode); phone.connect()
    model=''.join(c for c in phone.shell('getprop','ro.product.model') if c.isascii() and (c.isalnum() or c=='_')); props=''.join(f'[{n}]: [{phone.shell("getprop",n)}]\n' for n in ('ro.hardware','ro.product.cpu.abi','ro.product.cpu.abilist','ro.build.version.sdk','ro.build.version.release'))
    if b.run('/usr/bin/python3','-I','-c',PUT,b.x,b.sdk,json.dumps({'device':phone.device+'\n','port':phone.port+'\n','app':app+'\n','model':model+'\n','props':props,'log':''}),trusted=True): die('could not prepare hot reload')
    phone.writer=threading.Thread(target=b.run,args=('/bin/sh','-c','cat > "$1"','sh',b.x+'/run/log'),kwargs={'trusted':True,'stdin':phone.log.stdout},daemon=True); phone.writer.start()
    def reload():
        try: code=b.run('/usr/bin/python3','-I','/run/pubjail/lib/run/sync.py',b.w,b.spot,b.x+'/copied.json',given,'--changes',whole=True,trusted=True,seconds=60)
        except (OSError,subprocess.TimeoutExpired): code=1
        if code: say('could not copy your latest changes')
    return b.run('/usr/bin/env','ANDROID_HOME='+b.x+'/run/sdk','NO_PROXY=127.0.0.1','no_proxy=127.0.0.1','flutter','run','-d',phone.device,'--use-application-binary='+apk,'--no-dds','--no-devtools',*b.inner(options),port=phone.port,talk=lambda p:phone.talk(p,reload))
