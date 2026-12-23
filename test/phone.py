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
check('iPhone: a flavor id with a suffix is accepted',phone.allowed(P,'com.example.paid.dev'))
check("iPhone: another app's id is refused","doesn't use that id" in refused(phone.check,app('com.example.bank'),P))
check('iPhone: an id that only starts the same is refused',not phone.allowed(P,'com.example.shop.evil') and not phone.allowed(P,'com.example.shopping'))
check('iPhone: a program path outside the app is refused','invalid' in refused(phone.check,app(program='../../x'),P))
a=app(); os.symlink(T,a+'/Frameworks/x.framework'); check('iPhone: an app with a link is refused','link' in refused(phone.check,a,P))
a=app(); os.link(P+'/ios/Flutter/Paid.xcconfig',a+'/x'); check('iPhone: an app with a hard link is refused','link' in refused(phone.check,a,P))
m,s=pty.openpty(); out=io.StringIO()
os.write(s,b'2026-12-23 17:59:16.555-0400 Runner[409:a1f] [UIFocus] system noise\n2026-12-23 17:59:16.555-0400 Runner[409:a1f] flutter: The Dart VM service is listening on http://[fd00::1]:1/secret=/\n2026-12-23 17:59:16.555-0400 Runner[409:a1f] flutter: hel\x1b]0;title\x07lo\x1b[2J\nsecond line\n2026-12-23 17:59:16.555-0400 Runner[409:a1f] [X] noise\n')
threading.Timer(1,os.close,[s]).start()
with contextlib.redirect_stdout(out): phone.Phone({}).drain(m)
os.close(m); print(repr(out.getvalue())) if out.getvalue()!='flutter: hello\nsecond line\n' else None; check("iPhone: only the app's own messages are shown, without control codes",out.getvalue()=='flutter: hello\nsecond line\n')
def fake(address,print_address,helper='sleep 60'):
    server=socket.socket(socket.AF_INET6); server.bind(('::1',0)); server.listen(4); port=server.getsockname()[1]
    def serve():
        with contextlib.suppress(OSError):
            while True:
                c=server.accept()[0]; c.recv(4096); c.sendall(b'HTTP/1.0 200 OK\r\nContent-Length: 5\r\n\r\nhello'); c.close()
    threading.Thread(target=serve,daemon=True).start(); sent=[]; real=subprocess.Popen
    def control(*c,seconds=120):
        sent.append(c)
        if 'install' in c: return True,{'installedApplications':[{'installationURL':'file:///phone/Runner.app/'}]},{}
        if 'details' in c: return True,{'connectionProperties':{'tunnelIPAddress':address}},{}
        if 'processes' in c: return True,{'runningProcesses':[{'processIdentifier':7,'executable':'file:///phone/Runner.app/Runner'}]},{}
        return True,{},{}
    def popen(c,**k):
        if c[0]=='/usr/bin/xcrun': return real(['/bin/sh','-c',f'echo Waiting for the application to terminate; sleep .5; echo "flutter: The Dart VM service is listening on http://[{print_address}]:{port}/tok_en=/"; exec sleep 60'],**k)
        k.pop('env'); return real(['/bin/sh','-c',helper],**k)
    phone.control,phone.tool=control,lambda *c:'/usr/bin/true'; x=phone.Phone({'id':'d','udid':'u','version':'0','build':'none'})
    class Fake:
        def __getattr__(self,n): return popen if n=='Popen' else getattr(subprocess,n)
    phone.subprocess=Fake(); return x,sent,server
ready=T+'/ready'; x,sent,server=fake('::1','::1'); err=io.StringIO(); problem=[]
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
try: body=urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{j.get('port')}/",timeout=5).read()
except Exception: body=b''
check('iPhone: the debug connection reaches the app',body==b'hello')
x.close(); time.sleep(.3); check('iPhone: quitting closes the app and every helper',all(c.poll() is not None for c in x.children) and len(x.children)==2 and any('terminate' in c and '7' in c for c in sent)); server.close()
x,sent,server=fake('::1','fd00::2')
with contextlib.redirect_stderr(err): why=refused(x.start,a,'com.example.shop','Runner',T+'/r2')
x.close(); server.close(); check('iPhone: a debug connection outside the private link is refused','not on the private connection' in why and not os.path.exists(T+'/r2'))
shutil.rmtree(T); sys.exit(failed)
