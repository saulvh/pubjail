import datetime,glob,hashlib,http.client,json,os,plistlib,pty,random,re,select,shutil,signal,socket,stat,struct,subprocess,sys,tempfile,threading,time
def fail(m): sys.exit('pubjail: '+''.join(c for c in m if c.isprintable()))
def run(*c,seconds=120,text=False):
    try: return subprocess.run(c,stdin=subprocess.DEVNULL,capture_output=True,text=text,timeout=seconds)
    except subprocess.TimeoutExpired: fail(f'{os.path.basename(c[0])} did not answer. If your Mac shows a question about your keychain or your iPhone asks to trust this computer, answer it and try again')
def control(*c,seconds=120):
    d=tempfile.mkdtemp(); p=os.path.join(d,'out.json')
    try:
        r=run('/usr/bin/xcrun','devicectl',*c,'--json-output',p,seconds=seconds)
        try:
            with open(p) as f: j=json.load(f)
        except (OSError,ValueError): j={}
        return r.returncode==0,j.get('result') or {},j.get('error') or {}
    finally: shutil.rmtree(d)
def reason(e):
    out=[]
    while isinstance(e,dict):
        t=((e.get('userInfo') or {}).get('NSLocalizedDescription') or {}).get('string')
        if t: out.append(t)
        e=((e.get('userInfo') or {}).get('NSUnderlyingError') or {}).get('error')
    t=out[-1] if out else 'no reason was given'
    return ''.join(c for c in t if c.isprintable())[:300]
def phones():
    ok,r,_=control('list','devices')
    out=[]
    for d in r.get('devices',[]):
        h=d.get('hardwareProperties',{}); c=d.get('connectionProperties',{}); p=d.get('deviceProperties',{})
        if h.get('reality')!='physical' or h.get('platform')!='iOS' or c.get('pairingState')!='paired': continue
        out.append({'id':d['identifier'],'udid':h.get('udid',''),'name':p.get('name','iPhone'),'version':p.get('osVersionNumber',''),'build':p.get('osBuildUpdate',''),'mode':p.get('developerModeStatus'),'transport':c.get('transportType'),'near':c.get('tunnelState')!='unavailable'})
    return out
def profile(bundle,udid):
    best=None; have=set(re.findall(r'\b[0-9A-F]{40}\b',run('/usr/bin/security','find-identity','-v','-p','codesigning',text=True).stdout))
    for folder in ('Library/Developer/Xcode/UserData/Provisioning Profiles','Library/MobileDevice/Provisioning Profiles'):
        for p in glob.glob(os.path.join(os.path.expanduser('~'),folder,'*.mobileprovision')):
            try: d=plistlib.loads(run('/usr/bin/security','cms','-D','-i',p).stdout)
            except Exception: continue
            e=d.get('Entitlements',{}); prefix,_,pattern=e.get('application-identifier','').partition('.')
            if not e.get('get-task-allow') or 'iOS' not in d.get('Platform',[]) or udid not in d.get('ProvisionedDevices',[]) or d['ExpirationDate']<datetime.datetime.utcnow(): continue
            if pattern!=bundle and not (pattern.endswith('*') and bundle.startswith(pattern[:-1])): continue
            keys=[k for k in (hashlib.sha1(c).hexdigest().upper() for c in d.get('DeveloperCertificates',[])) if k in have]
            if not keys: continue
            rank=(pattern==bundle,d['ExpirationDate'])
            if best is None or rank>best[0]: best=(rank,p,keys[0],prefix,e.get('com.apple.developer.team-identifier',prefix))
    return best and best[1:]
def codesign(app,rights,*c): return run('/usr/bin/sandbox-exec','-D','APP='+os.path.realpath(app),'-D','RIGHTS='+os.path.realpath(rights),'-D','HOME='+os.path.realpath(os.path.expanduser('~')),'-f',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sign.sb'),'/usr/bin/codesign','--force','--timestamp=none','--generate-entitlement-der',*c,text=True)
def sign(app,bundle,udid):
    found=profile(bundle,udid)
    if not found: fail(f'no signing profile on this Mac covers {bundle} on this iPhone. Run the app once from Xcode or with a normal flutter run, so that Xcode makes one')
    path,key,prefix,team=found
    for n in ('PlugIns','Extensions','Watch','AppClips','SC_Info','_CodeSignature'): shutil.rmtree(os.path.join(app,n),ignore_errors=True)
    shutil.copyfile(path,os.path.join(app,'embedded.mobileprovision'))
    d=tempfile.mkdtemp(); rights=os.path.join(d,'rights.plist')
    try:
        with open(rights,'wb') as f: plistlib.dump({'application-identifier':f'{prefix}.{bundle}','com.apple.developer.team-identifier':team,'get-task-allow':True,'keychain-access-groups':[f'{prefix}.{bundle}']},f)
        inner=sorted((os.path.join(p,n) for p,ds,fs in os.walk(app) for n in [x for x in ds if x.endswith(('.framework','.bundle'))]+[x for x in fs if x.endswith('.dylib')]),key=lambda x:-x.count('/'))
        for p in inner:
            if p.endswith('.bundle') and not os.path.exists(os.path.join(p,'Info.plist')): continue
            r=codesign(app,rights,'--sign',key,*(['--identifier',bundle+'.'+re.sub('[^A-Za-z0-9]+','-',os.path.basename(p))] if p.endswith('.dylib') else []),p)
            if r.returncode and not p.endswith('.bundle'): fail('could not sign the app: '+r.stderr.strip().split('\n')[-1][-200:])
        r=codesign(app,rights,'--sign',key,'--entitlements',os.path.realpath(rights),app)
        if r.returncode: fail('could not sign the app: '+r.stderr.strip().split('\n')[-1][-200:])
    finally: shutil.rmtree(d)
def tool(*c): return run('/usr/bin/xcrun',*c,text=True).stdout.strip()
def settings(project):
    known={'TARGET_NAME':set()}
    for p in glob.glob(os.path.join(glob.escape(project),'ios','*.xcodeproj','project.pbxproj'))+glob.glob(os.path.join(glob.escape(project),'ios','**','*.xcconfig'),recursive=True):
        if '/Pods/' in p[len(project):]: continue
        with open(p,encoding='utf-8',errors='replace') as f: text=f.read()
        if p.endswith('.pbxproj'): known['TARGET_NAME']|={v.strip('"') for v in re.findall(r'isa = PBXNativeTarget;.*?\bname = ("[^"\n]*"|[^;\n]*);',text,re.S)}
        for k,v in re.findall(r'^\s*"?([A-Za-z_][A-Za-z0-9_]*)(?:\[[^\]\n]*\])?"?\s*=\s*([^;\n]*)',text,re.M): known.setdefault(k,set()).add(v.strip().strip('"'))
    return known
def allowed(project,bundle):
    known=settings(project); count=[0]
    def expand(v,seen):
        count[0]+=1
        if count[0]>5000: return set()
        m=re.search(r'\$\(([A-Za-z0-9_]+)(?::([a-z0-9]+))?\)|\$\{([A-Za-z0-9_]+)(?::([a-z0-9]+))?\}',v)
        if not m: return {v}
        name,how=m[1] or m[3],m[2] or m[4]; out=set()
        for x in ({''} if name in seen else known.get(name) or {''}):
            for y in expand(x,seen|{name}):
                if how=='rfc1034identifier': y=re.sub(r'[^A-Za-z0-9.-]','-',y)
                elif how=='lower': y=y.lower()
                elif how: continue
                out|=expand(v[:m.start()]+y+v[m.end():],seen)
        return out
    return any(bundle in expand(v,frozenset({'PRODUCT_BUNDLE_IDENTIFIER'})) for v in known.get('PRODUCT_BUNDLE_IDENTIFIER',()))
def ios(p,platform=2):
    with open(p,'rb') as f:
        def one(at):
            f.seek(at); h=f.read(32); wide=h[:4]==b'\xcf\xfa\xed\xfe'
            if not wide and h[:4]!=b'\xce\xfa\xed\xfe' or len(h)<32: return False
            n,size=struct.unpack('<II',h[16:24]); f.seek(at+(32 if wide else 28)); c=f.read(min(size,1<<20)); at=0; found=False
            for _ in range(min(n,10000)):
                if at+12>len(c): return False
                kind,step,value=struct.unpack_from('<III',c,at)
                if kind==0x32:
                    if value!=platform: return False
                    found=True
                elif kind==0x25: found=True
                elif kind in (0x24,0x2f,0x30): return False
                if step<8: return False
                at+=step
            return found
        h=f.read(8)
        if h[:4] in (b'\xcf\xfa\xed\xfe',b'\xce\xfa\xed\xfe'): return one(0)
        if h[:4] in (b'\xfe\xed\xfa\xce',b'\xfe\xed\xfa\xcf',b'\xca\xfe\xba\xbf'): return False
        if h[:4]!=b'\xca\xfe\xba\xbe': return True
        n=struct.unpack('>I',h[4:])[0]
        if not 0<n<20: return False
        parts=[struct.unpack('>5I',f.read(20))[2] for _ in range(n)]
        return all(one(x) for x in parts)
def settle(p,name):
    try:
        with open(p,'rb') as f: i=plistlib.load(f)
        if not isinstance(i,dict): raise ValueError
    except Exception: fail(f'the built app contains a settings file that could not be read ({name}), so it was not installed')
    for k,v in list(i.items()):
        if k.startswith(('CFBundleExecutable','NSExecutable')) and (not isinstance(v,str) or '/' in v or v in ('','.','..') or not v.isprintable()): fail(f'the built app contains a settings file ({name}) that points to a program somewhere else, so it was not installed')
        if k.startswith('CFBundleResourceSpecification'): del i[k]
    os.chmod(p,0o644)
    with open(p,'wb') as f: plistlib.dump(i,f,fmt=plistlib.FMT_BINARY)
def check(app,project,platform=2):
    if os.path.islink(app): fail('the built app is a link, so it was not installed')
    for d,ds,fs in os.walk(app):
        for n in ds+fs:
            m=os.lstat(os.path.join(d,n))
            if not (stat.S_ISDIR(m.st_mode) or stat.S_ISREG(m.st_mode) and m.st_nlink==1): fail('the built app contains a link or a special file, so it was not installed')
            if not n.isprintable(): fail('the built app contains a file with control codes in its name, so it was not installed')
            if stat.S_ISREG(m.st_mode) and not ios(os.path.join(d,n),platform): fail(f'the built app contains {n}, a program that is not for '+('iPhone' if platform==2 else 'the iPhone simulator')+', so it was not installed')
            c=n.casefold()
            if c.startswith('info') and c.endswith('.plist') and stat.S_ISREG(m.st_mode): settle(os.path.join(d,n),n)
    try:
        with open(os.path.join(app,'Info.plist'),'rb') as f: i=plistlib.load(f)
        bundle,program=i['CFBundleIdentifier'],i['CFBundleExecutable']
    except Exception: fail('could not read the built app')
    if not isinstance(bundle,str) or not re.fullmatch(r'[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+',bundle) or not isinstance(program,str) or not re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_. -]*',program): fail('the built app has an invalid name or id')
    if not allowed(project,bundle): fail(f"the built app calls itself {bundle}, but your Xcode project doesn't use that id, so it was not installed")
    return bundle,program
def choose(want):
    if want=='simulator': return None
    found=phones(); hits=[p for p in found if want in (p['id'],p['udid'],p['name'])] if want else [p for p in found if p['near']]
    if not hits: return None
    if len(hits)>1: fail('more than one iPhone is connected ('+', '.join(p['udid'] for p in hits)+'); choose one with -d')
    if hits[0]['mode']!='enabled': fail('developer mode is off on this iPhone; turn it on under Settings, Privacy & Security')
    return hits[0]
CODES=re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|[\x00-\x08\x0b-\x1f\x7f-\x9f\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069]')
STAMP=re.compile(r'(?=(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{1,9}[+-]\d{4} [^\[\]]{1,200}\[[0-9:a-fA-Fx]+\]))')
def pieces(text):
    cuts=[0]+[m.start() for m in STAMP.finditer(text) if m.start()]+[len(text)]
    return [text[a:b] for a,b in zip(cuts,cuts[1:])] or ['']
class Phone:
    def __init__(self,phone): self.phone=phone; self.pid=None; self.children=[]; self.over=False
    def close(self,*_):
        if self.over: return
        self.over=True
        for c in self.children:
            if c.poll() is None: c.kill()
        if self.pid: control('device','process','terminate','--device',self.phone['id'],'--pid',str(self.pid),'--kill',seconds=20)
    def start(self,app,bundle,program,ready):
        d=self.phone['id']; ok,r,e=control('device','install','app','--device',d,app,seconds=600)
        if not ok: fail('could not install the app: '+reason(e))
        place=r['installedApplications'][0]['installationURL']
        ok,r,e=control('device','info','details','--device',d); address=(r.get('connectionProperties') or {}).get('tunnelIPAddress')
        if not address: fail('could not open a private connection to the iPhone: '+reason(e))
        have=glob.glob(os.path.expanduser('~/Library/Developer/Xcode/iOS DeviceSupport/*'+glob.escape(f"{self.phone['version']} ({self.phone['build']})")+'*/Symbols'))
        mode='full' if have else 'quick'
        if mode=='quick': print('pubjail: this Mac has no saved system files for the iPhone\'s iOS version, so the app starts quickly but runs slower than usual. To save them, open Xcode with the iPhone connected and let it finish preparing the phone',file=sys.stderr)
        port=random.SystemRandom().randint(20000,48000); m,s=pty.openpty()
        q=subprocess.Popen(['/usr/bin/xcrun','devicectl','device','process','launch','--device',d,'--start-stopped','--terminate-existing','--console','--environment-variables','{"OS_ACTIVITY_DT_MODE": "enable"}',bundle,'--enable-dart-profiling','--enable-checked-mode','--verify-entry-points',f'--vm-service-host={address}',f'--vm-service-port={port}'],stdin=s,stdout=s,stderr=s,start_new_session=True); os.close(s); self.children.append(q)
        text=b''; helper=None; found=None; end=time.monotonic()+(300 if mode=='full' else 90); note=tempfile.TemporaryFile()
        while not found:
            if time.monotonic()>end: fail('the app started but did not open its debug connection')
            if select.select([m],[],[],.5)[0]:
                try: b=os.read(m,65536)
                except OSError: b=b''
                if not b: fail('could not start the app. Unlock the iPhone and try again. '+''.join(c for c in text.decode('utf-8','replace').strip().split('\n')[-1] if c.isprintable())[:300])
                text=(text+b)[-1<<20:]
            if helper is None and b'Waiting for the application to terminate' in text:
                ok,r,e=control('device','info','processes','--device',d)
                self.pid=next((x['processIdentifier'] for x in r.get('runningProcesses',[]) if x.get('executable','').startswith(place) and '.appex/' not in x['executable']),None)
                if not self.pid: fail('the app closed right after it started')
                helper=subprocess.Popen([tool('-f','python3'),'-I',os.path.join(os.path.dirname(os.path.abspath(__file__)),'debugger.py'),tool('lldb','-P'),d,str(self.pid),app,program,mode],stdin=subprocess.DEVNULL,stdout=note,stderr=note,cwd='/',env={'PATH':'/usr/bin:/bin','HOME':os.path.expanduser('~')},start_new_session=True); self.children.append(helper)
            if helper and helper.poll():
                note.seek(0); fail('the debugger could not start the app: '+note.read().decode('utf-8','replace').strip().split('\n')[-1][-300:])
            found=re.search(rb'Dart VM service is listening on http://\[([0-9a-f:]+)\]:(\d{4,5})/([A-Za-z0-9_=-]+)/',text)
        if found.group(1).decode()!=address: fail("the app's debug connection is not on the private connection")
        if int(found.group(2))!=port or not dart(address,port,found.group(3).decode()): fail("the app's debug connection is not the one that pubjail asked for, so it was not used")
        l=socket.socket(); l.bind(('127.0.0.1',0)); l.listen(16)
        with open(ready+'.new','w') as f: json.dump({'port':l.getsockname()[1],'token':found.group(3).decode(),'udid':self.phone['udid'],'version':self.phone['version'],'build':self.phone['build']},f)
        os.rename(ready+'.new',ready)
        threading.Thread(target=self.drain,args=(m,text),daemon=True).start()
        def serve():
            while True:
                try: c=l.accept()[0]
                except OSError: time.sleep(.1); continue
                threading.Thread(target=relay,args=(c,address,port),daemon=True).start()
        threading.Thread(target=serve,daemon=True).start()
        q.wait()
    def drain(self,m,first=b''):
        rest=b''; shown=False
        try:
            while True:
                d,first=first or os.read(m,65536),b''
                if not d: break
                *lines,rest=(rest+d).split(b'\n'); rest=rest[-65536:]
                for line in lines:
                    for text in pieces(CODES.sub('',line.decode('utf-8','replace')).rstrip()):
                        stamp=STAMP.match(text)
                        if stamp: text=text[stamp.end(1):].lstrip(' '); shown=text.startswith('flutter: ') and 'Dart VM service is listening on' not in text
                        elif text: text='flutter: '+text
                        if shown and (text or not stamp): print(text,flush=True)
        except OSError: pass
def dart(address,port,token,limit=15):
    end=time.monotonic()+limit
    for _ in range(10):
        c=http.client.HTTPConnection(address,port,timeout=5); late=None
        try:
            c.connect(); late=threading.Timer(max(0,end-time.monotonic()),c.sock.shutdown,(socket.SHUT_RDWR,)); late.daemon=True; late.start(); c.request('GET',f'/{token}/getVersion'); r=c.getresponse(); j=json.loads(r.read(1<<16))
            return r.status==200 and j['result']['type']=='Version'
        except OSError:
            if time.monotonic()>=end: return False
            time.sleep(.3)
        except (http.client.HTTPException,ValueError,KeyError,TypeError,RecursionError): return False
        finally:
            if late: late.cancel()
            c.close()
    return False
def relay(c,address,port):
    try: u=socket.create_connection((address,port),10); u.settimeout(None)
    except OSError: return c.close()
    def copy(a,b):
        try:
            while True:
                d=a.recv(65536)
                if not d: break
                b.sendall(d)
        except OSError: pass
        for x in (a,b):
            try: x.shutdown(socket.SHUT_RDWR)
            except OSError: pass
    t=threading.Thread(target=copy,args=(u,c),daemon=True); t.start(); copy(c,u); t.join(); c.close(); u.close()
if __name__=='__main__':
    os.chdir('/')
    if sys.argv[1]=='choose': print((choose(sys.argv[2]) or {'udid':'simulator'})['udid'])
    elif sys.argv[1]=='start':
        want,folder,project,ready=sys.argv[2:6]; apps=glob.glob(os.path.join(glob.escape(folder),'build','ios','iphoneos','*.app'))
        if len(apps)!=1: fail('expected one built app, found '+str(len(apps)))
        app=os.path.join(folder,'App.app'); os.rename(apps[0],app); bundle,program=check(app,project); p=choose(want) or fail('the iPhone is no longer connected'); sign(app,bundle,p['udid']); phone=Phone(p)
        def leave(*_): phone.close(); os._exit(0)
        for n in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP): signal.signal(n,leave)
        print(f"pubjail: installing {bundle} on your iPhone",file=sys.stderr,flush=True)
        try: phone.start(app,bundle,program,ready)
        finally: phone.close()
