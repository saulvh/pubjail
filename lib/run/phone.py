import datetime,glob,hashlib,json,os,plistlib,pty,re,select,shutil,signal,socket,stat,subprocess,sys,tempfile,threading,time
def fail(m): sys.exit('pubjail: '+m)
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
        out.append({'id':d['identifier'],'udid':h.get('udid',''),'name':p.get('name','iPhone'),'version':p.get('osVersionNumber',''),'build':p.get('osBuildUpdate',''),'mode':p.get('developerModeStatus'),'transport':c.get('transportType')})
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
def sign(app,bundle,udid):
    found=profile(bundle,udid)
    if not found: fail(f'no signing profile on this Mac covers {bundle} on this iPhone. Run the app once from Xcode or with a normal flutter run, so that Xcode makes one')
    path,key,prefix,team=found
    for n in ('PlugIns','Extensions','Watch','AppClips','SC_Info','_CodeSignature'): shutil.rmtree(os.path.join(app,n),ignore_errors=True)
    shutil.copyfile(path,os.path.join(app,'embedded.mobileprovision'))
    d=tempfile.mkdtemp(); rights=os.path.join(d,'rights.plist')
    try:
        with open(rights,'wb') as f: plistlib.dump({'application-identifier':f'{prefix}.{bundle}','com.apple.developer.team-identifier':team,'get-task-allow':True,'keychain-access-groups':[f'{prefix}.{bundle}']},f)
        inner=sorted((os.path.join(p,n) for p,ds,fs in os.walk(app) for n in ds+fs if n.endswith(('.framework','.dylib','.bundle'))),key=lambda x:-x.count('/'))
        for p in inner:
            if p.endswith('.bundle') and not os.path.exists(os.path.join(p,'Info.plist')): continue
            r=run('/usr/bin/codesign','--force','--sign',key,'--timestamp=none','--generate-entitlement-der',p,text=True)
            if r.returncode and not p.endswith('.bundle'): fail('could not sign the app: '+r.stderr.strip().split('\n')[-1][-200:])
        r=run('/usr/bin/codesign','--force','--sign',key,'--timestamp=none','--generate-entitlement-der','--entitlements',rights,app,text=True)
        if r.returncode: fail('could not sign the app: '+r.stderr.strip().split('\n')[-1][-200:])
    finally: shutil.rmtree(d)
def tool(*c): return run('/usr/bin/xcrun',*c,text=True).stdout.strip()
def allowed(project,bundle):
    values=set()
    for p in glob.glob(os.path.join(glob.escape(project),'ios','*.xcodeproj','project.pbxproj'))+glob.glob(os.path.join(glob.escape(project),'ios','**','*.xcconfig'),recursive=True):
        if '/Pods/' in p: continue
        with open(p,encoding='utf-8',errors='replace') as f: values|={v.strip().strip('"') for v in re.findall(r'^\s*"?PRODUCT_BUNDLE_IDENTIFIER(?:\[[^\]\n]*\])?"?\s*=\s*([^;\n]+)',f.read(),re.M)}
    for v in values:
        parts=re.split(r'\$[({][^)}]*[)}]',v)
        if parts[0].count('.')<1: continue
        if re.fullmatch('[A-Za-z0-9.-]*'.join(re.escape(x) for x in parts),bundle): return True
    return False
def check(app,project):
    if os.path.islink(app): fail('the built app is a link, so it was not installed')
    for d,ds,fs in os.walk(app):
        for n in ds+fs:
            m=os.lstat(os.path.join(d,n))
            if not (stat.S_ISDIR(m.st_mode) or stat.S_ISREG(m.st_mode) and m.st_nlink==1): fail('the built app contains a link or a special file, so it was not installed')
    try:
        with open(os.path.join(app,'Info.plist'),'rb') as f: i=plistlib.load(f)
        bundle,program=i['CFBundleIdentifier'],i['CFBundleExecutable']
    except Exception: fail('could not read the built app')
    if not isinstance(bundle,str) or not re.fullmatch(r'[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+',bundle) or not isinstance(program,str) or not re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_. -]*',program): fail('the built app has an invalid name or id')
    if not allowed(project,bundle): fail(f"the built app calls itself {bundle}, but your Xcode project doesn't use that id, so it was not installed")
    return bundle,program
def choose(want):
    found=phones(); hits=[p for p in found if want in (p['id'],p['udid'],p['name'])] if want else found
    if not hits: fail(f'iPhone {want} was not found' if want else 'no Android device or iPhone is connected')
    if len(hits)>1: fail('more than one iPhone is connected ('+', '.join(p['udid'] for p in hits)+'); choose one with -d')
    if hits[0]['mode']!='enabled': fail('developer mode is off on this iPhone; turn it on under Settings, Privacy & Security')
    return hits[0]
CODES=re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|[\x00-\x08\x0b-\x1f\x7f-\x9f]')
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
        m,s=pty.openpty()
        q=subprocess.Popen(['/usr/bin/xcrun','devicectl','device','process','launch','--device',d,'--start-stopped','--terminate-existing','--console','--environment-variables','{"OS_ACTIVITY_DT_MODE": "enable"}',bundle,'--enable-dart-profiling','--enable-checked-mode','--verify-entry-points',f'--vm-service-host={address}'],stdin=s,stdout=s,stderr=s,start_new_session=True); os.close(s); self.children.append(q)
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
                helper=subprocess.Popen([tool('-f','python3'),os.path.join(os.path.dirname(os.path.abspath(__file__)),'debugger.py'),d,str(self.pid),app,program,mode],stdin=subprocess.DEVNULL,stdout=note,stderr=note,env={'PATH':'/usr/bin:/bin','HOME':os.path.expanduser('~'),'PYTHONPATH':tool('lldb','-P')},start_new_session=True); self.children.append(helper)
            if helper and helper.poll():
                note.seek(0); fail('the debugger could not start the app: '+note.read().decode('utf-8','replace').strip().split('\n')[-1][-300:])
            found=re.search(rb'Dart VM service is listening on http://\[([0-9a-f:]+)\]:(\d{4,5})/([A-Za-z0-9_=-]+)/',text)
        if found.group(1).decode()!=address: fail("the app's debug connection is not on the private connection")
        port=int(found.group(2)); l=socket.socket(); l.bind(('127.0.0.1',0)); l.listen(16)
        with open(ready+'.new','w') as f: json.dump({'port':l.getsockname()[1],'token':found.group(3).decode(),'udid':self.phone['udid'],'version':self.phone['version'],'build':self.phone['build']},f)
        os.rename(ready+'.new',ready)
        threading.Thread(target=self.drain,args=(m,),daemon=True).start()
        def serve():
            while True:
                try: c=l.accept()[0]
                except OSError: time.sleep(.1); continue
                threading.Thread(target=relay,args=(c,address,port),daemon=True).start()
        threading.Thread(target=serve,daemon=True).start()
        q.wait()
    def drain(self,m):
        rest=b''; shown=False
        try:
            while True:
                d=os.read(m,65536)
                if not d: break
                *lines,rest=(rest+d).split(b'\n'); rest=rest[-65536:]
                for line in lines:
                    text=CODES.sub('',line.decode('utf-8','replace')).rstrip()
                    stamp=re.match(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+\S* [^\[\]]+\[[0-9:a-fA-Fx]+\] ?',text)
                    if stamp: text=text[stamp.end():]; shown=text.startswith('flutter: ') and 'Dart VM service is listening on' not in text
                    if shown: print(text,flush=True)
        except OSError: pass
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
    if sys.argv[1]=='choose': print(choose(sys.argv[2])['udid'])
    elif sys.argv[1]=='start':
        want,folder,project,ready=sys.argv[2:6]; apps=glob.glob(os.path.join(glob.escape(folder),'build','ios','iphoneos','*.app'))
        if len(apps)!=1: fail('expected one built app, found '+str(len(apps)))
        app=apps[0]; bundle,program=check(app,project); p=choose(want); sign(app,bundle,p['udid']); phone=Phone(p)
        def leave(*_): phone.close(); os._exit(0)
        for n in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP): signal.signal(n,leave)
        print(f"pubjail: installing {bundle} on your iPhone",file=sys.stderr,flush=True)
        try: phone.start(app,bundle,program,ready)
        finally: phone.close()
