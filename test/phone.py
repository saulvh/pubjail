import contextlib,io,json,os,plistlib,pty,shutil,socket,subprocess,sys,tempfile,threading,time,urllib.request
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(root,'lib/run')); import phone
T=os.path.realpath(tempfile.mkdtemp(dir='/private/tmp',prefix='pubjail-phone.')); failed=0
def check(name,ok):
    global failed; print(('ok    ' if ok else 'FAIL  ')+name,flush=True); failed|=not ok
def refused(f,*a):
    try: f(*a)
    except SystemExit as e: return str(e)
    return ''
def app(bundle='com.example.shop',program='Runner'):
    a=os.path.join(T,'Runner.app'); shutil.rmtree(a,ignore_errors=True); os.makedirs(a+'/Frameworks'); open(a+'/Runner','w').close()
    with open(a+'/Info.plist','wb') as f: plistlib.dump({'CFBundleIdentifier':bundle,'CFBundleExecutable':program},f)
    return a
P=T+'/project'; os.makedirs(P+'/ios/Runner.xcodeproj'); os.makedirs(P+'/ios/Pods/Evil.xcodeproj'); os.makedirs(P+'/ios/Flutter')
with open(P+'/ios/Runner.xcodeproj/project.pbxproj','w') as f: f.write('\t\t\t\tPRODUCT_BUNDLE_IDENTIFIER = com.example.shop;\n\t\t\t\t"PRODUCT_BUNDLE_IDENTIFIER[sdk=iphoneos*]" = com.example.quoted;\n\t\t\t\tPRODUCT_BUNDLE_IDENTIFIER = "$(ANY)";\n')
with open(P+'/ios/Flutter/Paid.xcconfig','w') as f: f.write('PRODUCT_BUNDLE_IDENTIFIER = com.example.paid$(SUFFIX)\n')
with open(P+'/ios/Pods/Evil.xcodeproj/project.pbxproj','w') as f: f.write('PRODUCT_BUNDLE_IDENTIFIER = com.example.bank;\n')
with open(P+'/ios/Pods/x.xcconfig','w') as f: f.write('PRODUCT_BUNDLE_IDENTIFIER = com.example.bank\n')
check("iPhone: your project's app is accepted",phone.check(app(),P)==('com.example.shop','Runner'))
check('iPhone: an id in quotes is accepted',phone.allowed(P,'com.example.quoted'))
with open(P+'/ios/Flutter/Named.xcconfig','w') as f: f.write('SUFFIX = .dev\nPRODUCT_NAME = My Shop\nPRODUCT_BUNDLE_IDENTIFIER = com.example.$(PRODUCT_NAME:rfc1034identifier)\nLOOP = $(LOOP)$(LOOP)\n')
check('iPhone: an id made from your own settings is accepted',phone.allowed(P,'com.example.My-Shop') and phone.allowed(P,'com.example.paid.dev') and not phone.allowed(P,'com.example.paid.other'))
check('iPhone: a setting in the id does not open it to other apps',not phone.allowed(P,'com.example.otherapp') and not phone.allowed(P,'com.example.bank.deep'))
check("iPhone: another app's id is refused","doesn't use that id" in refused(phone.check,app('com.example.bank'),P))
check('iPhone: an id that only starts the same is refused',not phone.allowed(P,'com.example.shop.evil') and not phone.allowed(P,'com.example.shopping'))
check('iPhone: a program path outside the app is refused','somewhere else' in refused(phone.check,app(program='../../x'),P))
a=app(); os.symlink(T,a+'/Frameworks/x.framework'); check('iPhone: an app with a link is refused','link' in refused(phone.check,a,P))
a=app(); os.link(P+'/ios/Flutter/Paid.xcconfig',a+'/x'); check('iPhone: an app with a hard link is refused','link' in refused(phone.check,a,P))
a=app(); shutil.copy('/bin/echo',a+'/Frameworks/tool'); check('iPhone: a Mac program inside the app is refused','not for iPhone' in refused(phone.check,a,P))
a=app(); open(a+'/a\x1b]0;x\x07','w').close(); check('iPhone: a file name with control codes is refused','control codes' in refused(phone.check,a,P))
check('iPhone: error messages carry no control codes',refused(phone.fail,'a\x1b[2Jb')=='pubjail: a[2Jb')
phone.profile=lambda *_:(P+'/ios/Flutter/Paid.xcconfig','-','TEAM','TEAM')
def signed(place,key,value,test_check,victim='/bin/echo'):
    a=app(); test_check or shutil.copy('/bin/echo',a+'/Runner'); v=T+'/victim'; shutil.copy(victim,v); before=open(v,'rb').read(); folder=os.path.join(a,os.path.dirname(place)); os.makedirs(folder,exist_ok=True)
    i={'CFBundleIdentifier':'com.example.shop','CFBundleExecutable':'Runner','CFBundlePackageType':'APPL' if '/' not in place else 'FMWK'}; i[key]=value.replace('VICTIM',v)
    if key.startswith('NSExecutable'): del i['CFBundleExecutable']
    with open(os.path.join(a,place),'wb') as f: plistlib.dump(i,f)
    if test_check: return 'somewhere else' in refused(phone.check,a,P)
    refused(phone.sign,a,'com.example.shop','u'); return open(v,'rb').read()==before
PLACES=[(f'Frameworks/Evil.{e}/{d}Info.plist','CFBundleExecutable') for e in ('framework','bundle','dylib') for d in ('','Resources/','Contents/')]+[('Info.plist','CFBundleExecutable-macos'),('Info.plist','CFBundleExecutable~iphone'),('Frameworks/Evil.framework/Info.plist','NSExecutable'),('Frameworks/Evil.framework/Info.plist','NSExecutable-macos'),('Info-macos.plist','CFBundleExecutable'),('Support Files/Info.plist','CFBundleExecutable'),('Frameworks/Evil.framework/INFO.PLI\u017fT','CFBundleExecutable')]
check('iPhone: a settings file that names a program elsewhere is refused',all(signed(p,k,v,True) for p,k in PLACES for v in ('VICTIM','../../victim')))
check('iPhone: signing changes nothing outside the app',all([signed(p,k,'VICTIM',False) for p,k in PLACES]))
a=app(); shutil.copy('/bin/echo',a+'/Runner'); why=refused(phone.sign,a,'com.example.shop','u'); check('iPhone: a normal app is still signed',not why and subprocess.run(['/usr/bin/codesign','--verify',a],capture_output=True).returncode==0)
a=app(); shutil.copy('/bin/echo',a+'/Runner'); rights=[T+'/mine.plist',T+'/private.plist']
for p in rights:
    with open(p,'wb') as f: plistlib.dump({'get-task-allow':True},f)
codes=[phone.codesign(a,rights[0],'--sign','-','--entitlements',p,a).returncode for p in rights]; check('iPhone: the signing tool can read no other file',codes[0]==0 and codes[1]!=0)
a=app(); open(a+'/Info.plist','w').write('<?xml version="1.0"?><plist version="1.0"><dict><key>CFBundleIdentifier</key><string>com.example.shop</string><key>CFBundleExecutable</key><string>/bin/echo</string><key>CFBundleExecutable</key><string>Runner</string></dict></plist>'); phone.check(a,P); check('iPhone: a setting written twice keeps only the checked value',open(a+'/Info.plist','rb').read().startswith(b'bplist') and b'/bin/echo' not in open(a+'/Info.plist','rb').read())
a=app(); os.makedirs(a+'/x.bundle'); open(a+'/x.bundle/Info.plist','w').write('{ CFBundleExecutable = "/bin/echo"; }'); check('iPhone: an unreadable settings file is refused','could not be read' in refused(phone.check,a,P))
def built(target,name):
    with open(T+'/m.c','w') as f: f.write('int main(void){return 0;}')
    r=subprocess.run(['/usr/bin/xcrun','--sdk',target[0],'clang','-target',target[1],T+'/m.c','-o',T+'/'+name],capture_output=True); return r.returncode==0 and phone.ios(T+'/'+name)
check('iPhone: an iPhone program is recognised',built(('iphoneos','arm64-apple-ios15.0'),'i')); check('iPhone: a simulator program is refused',not built(('iphonesimulator','arm64-apple-ios15.0-simulator'),'s'))
trap=T+'/trap'; os.makedirs(trap+'/org'); evil='open(%r,"w").close()\n'%(T+'/ran')
for n in ('org/__init__.py','lldb.py','copy.py','os.py'):
    with open(trap+'/'+n,'w') as f: f.write(evil)
a=app(); xcrun=lambda *c:subprocess.run(['/usr/bin/xcrun',*c],capture_output=True,text=True).stdout.strip()
r=subprocess.run([xcrun('-f','python3'),'-I',os.path.join(root,'lib/run/debugger.py'),xcrun('lldb','-P'),'x','1',a,'Runner','quick'],cwd=trap,capture_output=True,text=True)
check('iPhone: files left by a build are not loaded by the debugger',not os.path.exists(T+'/ran') and 'could not read the app' in r.stdout)
copied=T+'/debugger.py'
with open(os.path.join(root,'lib/run/debugger.py')) as f: text=f.read()
with open(copied,'w') as f: f.write(text.replace('target.load-script-from-symbol-file','target.not-a-setting'))
r=subprocess.run([xcrun('-f','python3'),'-I',copied,xcrun('lldb','-P'),'x','1',a,'Runner','quick'],cwd='/',capture_output=True,text=True)
check('iPhone: the debugger stops when a safety setting is missing','safety setting' in r.stdout)
m,s=pty.openpty(); out=io.StringIO()
os.write(s,b'2026-12-23 17:59:16.555-0400 Runner[409:a1f] [UIFocus] system noise\n2026-12-23 17:59:16.555-0400 Runner[409:a1f] flutter: The Dart VM service is listening on http://[fd00::1]:1/secret=/\n2026-12-23 17:59:16.555-0400 Runner[409:a1f] flutter: hel\xe2\x80\xae\x1b]0;title\x07lo\x1b[2J\nsecond line\n2026-12-23 17:59:16.555-0400 Runner[409:a1f] [X] noise\ without an end2026-12-23 17:59:16.555-0400 Runner[409:a1f] flutter: glued\n')
threading.Timer(1,os.close,[s]).start()
with contextlib.redirect_stdout(out): phone.Phone({}).drain(m)
os.close(m); print(repr(out.getvalue())) if out.getvalue()!='flutter: hello\nflutter: second line\nflutter: glued\n' else None; check("iPhone: only the app's own messages are shown, without control codes",out.getvalue()=='flutter: hello\nflutter: second line\nflutter: glued\n')
ANSWER='{"jsonrpc":"2.0","result":{"type":"Version","major":4,"minor":0},"id":""}'
def fake(address,print_address,helper='sleep 60',other=0,answer=ANSWER):
    server=socket.socket(socket.AF_INET6)
    def serve():
        with contextlib.suppress(OSError):
            while True:
                c=server.accept()[0]; c.recv(4096); c.sendall(f'HTTP/1.0 200 OK\r\nContent-Length: {len(answer)}\r\n\r\n{answer}'.encode()); c.close()
    sent=[]; real=subprocess.Popen
    def control(*c,seconds=120):
        sent.append(c)
        if 'install' in c: return True,{'installedApplications':[{'installationURL':'file:///phone/Runner.app/'}]},{}
        if 'details' in c: return True,{'connectionProperties':{'tunnelIPAddress':address}},{}
        if 'processes' in c: return True,{'runningProcesses':[{'processIdentifier':7,'executable':'file:///phone/Runner.app/Runner'}]},{}
        return True,{},{}
    def popen(c,**k):
        if c[0]=='/usr/bin/xcrun':
            port=int(next(v for v in c if v.startswith('--vm-service-port=')).split('=')[1])+other; server.bind(('::1',port)); server.listen(4); threading.Thread(target=serve,daemon=True).start()
            return real(['/bin/sh','-c',f'echo Waiting for the application to terminate; sleep .5; echo "flutter: The Dart VM service is listening on http://[{print_address}]:{port}/tok_en=/"; exec sleep 60'],**k)
        started.append((c,k.pop('cwd',None))); k.pop('env'); return real(['/bin/sh','-c',helper],**k)
    phone.control,phone.tool=control,lambda *c:'/usr/bin/true'; x=phone.Phone({'id':'d','udid':'u','version':'0','build':'none'})
    class Fake:
        def __getattr__(self,n): return popen if n=='Popen' else getattr(subprocess,n)
    phone.subprocess=Fake(); return x,sent,server
started=[]; ready=T+'/ready'; x,sent,server=fake('::1','::1'); err=io.StringIO(); problem=[]
def go():
    try: x.start(a,'com.example.shop','Runner',ready)
    except SystemExit as e: problem.append(str(e))
with contextlib.redirect_stderr(err):
    t=threading.Thread(target=go,daemon=True); t.start()
    for _ in range(100):
        if os.path.exists(ready) or problem: break
        time.sleep(.1)
j=json.load(open(ready)) if os.path.exists(ready) else {}
check('iPhone: the app starts and its debug address is passed on',not problem and j.get('token')=='tok_en=' and j.get('udid')=='u')
check('iPhone: the debugger starts away from the build folder',bool(started) and all(c[1]=='-I' and d=='/' for c,d in started))
try: body=urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{j.get('port')}/",timeout=5).read()
except Exception: body=b''
check('iPhone: the debug connection reaches the app',body==ANSWER.encode())
x.close(); time.sleep(.3); check('iPhone: quitting closes the app and every helper',all(c.poll() is not None for c in x.children) and len(x.children)==2 and any('terminate' in c and '7' in c for c in sent)); server.close()
x,sent,server=fake('::1','fd00::2')
with contextlib.redirect_stderr(err): why=refused(x.start,a,'com.example.shop','Runner',T+'/r2')
x.close(); server.close(); check('iPhone: a debug connection outside the private link is refused','not on the private connection' in why and not os.path.exists(T+'/r2'))
for name,change in (('another port than the one asked for',{'other':1}),('something that is not a Dart app',{'answer':'hello'})):
    x,sent,server=fake('::1','::1',**change)
    with contextlib.redirect_stderr(err): why=refused(x.start,a,'com.example.shop','Runner',T+'/r3')
    x.close(); server.close(); check(f'iPhone: a debug connection to {name} is refused','not the one that pubjail asked for' in why and not os.path.exists(T+'/r3'))
shutil.rmtree(T); sys.exit(failed)
