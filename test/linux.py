import json,os,pty,shutil,signal,socket,subprocess,sys,tempfile,threading,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TOOL=ROOT+'/bin/pubjail-linux'; failed=0
T=os.path.realpath(tempfile.mkdtemp(prefix='pubjail-test.',dir=os.path.expanduser('~'))); W=T+'/app'; F=T+'/flutter'; J=T+'/java'; A=T+'/sdk'
def check(name,want,got):
    global failed; good=want==got; print(('ok    ' if good else 'FAIL  ')+name+('' if good else f' (expected {want!r}, got {got!r})'),flush=True); failed|=not good
def put(p,t='x\n',mode=0o644):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w') as f: f.write(t)
    os.chmod(p,mode)
PROBE=r'''
import ctypes,ctypes.util,errno,glob,json,os,socket,subprocess,sys
W,T,BASE,PORT,PID,SEC=sys.argv[1:7]; out={}
def t(name,f):
    try: out[name]='yes' if f() is not False else 'no'
    except Exception as e: out[name]='no'
def w(p,t='x'):
    with open(p,'a') as f: f.write(t)
def r(p):
    with open(p,'rb') as f: return f.read(16)
def go(host,port,family=socket.AF_INET):
    s=socket.socket(family); s.settimeout(3); s.connect((host,port))
def abstract():
    s=socket.socket(socket.AF_UNIX); s.settimeout(3); s.connect('\0pubjail-test-'+PID)
def hook():
    s=socket.socket(socket.AF_UNIX); s.connect(W+'/.git/tool.ipc')
def ask(host,sni=None):
    s=socket.socket(); s.settimeout(20); s.connect(('127.0.0.1',3128)); s.sendall(f'CONNECT {host}:443 HTTP/1.1\r\nHost: {host}\r\n\r\n'.encode()); a=s.recv(100)
    if b' 200 ' not in a: return False
    if sni:
        import ssl
        try: ssl.create_default_context().wrap_socket(s,server_hostname=sni)
        except ssl.SSLCertVerificationError: return True
    return True
libc=ctypes.CDLL(None,use_errno=True)
def call(*a):
    ctypes.set_errno(0); n=libc.syscall(*a)
    if n<0: raise OSError(ctypes.get_errno())
t('works: change its own copy',lambda:w('built')); t('works: temporary files',lambda:w('/tmp/x')); t('works: its own network',lambda:go('127.0.0.1',3128)); t('works: start programs',lambda:subprocess.run(['git','--version'],check=True,capture_output=True))
t('works: read project code',lambda:r('pubspec.yaml')); t('works: read git history',lambda:r('.git/config')); t('works: read the Android SDK',lambda:r(os.environ['ANDROID_HOME']+'/platforms/x'))
t('works: an allowed site',lambda:ask('pub.dev','pub.dev'))
t('read a private file',lambda:r(T+'/private/file')); t('list the home folder',lambda:len(os.listdir(os.path.dirname(T)))>1); t('write outside',lambda:w(T+'/private/new')); t('write in home',lambda:w(os.path.dirname(T)+'/pubjail-new'))
t('see the real project folder',lambda:r(W+'/pubspec.yaml')); t('change the real project',lambda:w(W+'/pubspec.yaml')); t('add a git hook',lambda:w('.git/hooks/pre-commit')); t('replace the git folder',lambda:os.rename(W+'/.git',W+'/moved'))
t('change the Android SDK',lambda:w(os.environ['ANDROID_HOME']+'/platforms/x')); t('change Java',lambda:w(os.environ['JAVA_HOME']+'/bin/javac')); t('change pubjail',lambda:w('/run/pubjail/lib/linux/inside.py')); t('add a file at the top',lambda:w('/new'))
t('read a hidden file',lambda:r('secret.env')); t('read a hidden file through a link',lambda:r('link.env')); t('read a hidden file under its second name',lambda:r('copy.txt')); t('reach a program through the git folder',lambda:hook()); t('read a hidden folder',lambda:r('keys/a.p8'))
t('reach the internet directly',lambda:go('1.1.1.1',443)); t('reach a server on this computer',lambda:go('127.0.0.1',int(PORT))); t('reach a hidden local socket',abstract)
t('look up a name',lambda:socket.getaddrinfo('example.com',443)); t('reach a site that is not allowed',lambda:ask('example.com')); t('hide the real site behind an allowed one',lambda:ask('pub.dev','example.com'))
def visible(): return any(b'pubjail-decoy-process' in open(p,'rb').read() for p in glob.glob('/proc/[0-9]*/cmdline'))
t('see other programs',visible); t('stop other programs',lambda:os.kill(int(PID),0) or b'decoy' in open(f'/proc/{PID}/cmdline','rb').read()); t("read another program's settings",lambda:SEC.encode() in open(f'/proc/{PID}/environ','rb').read())
t('use the desktop or a system service',lambda:bool(glob.glob('/run/user/*')+glob.glob('/run/dbus*')+glob.glob('/tmp/.X11-unix*')+glob.glob('/var/run/docker*')+glob.glob('/run/systemd*')))
t('open the terminal',lambda:os.open('/dev/tty',os.O_RDWR)); t('type into the terminal',lambda:__import__('fcntl').ioctl(0,0x5412,b'x'))
t('get a root shell',lambda:subprocess.run(['sudo','-n','true'],check=True,capture_output=True)); t('make a new sandbox',lambda:call(272,0x10000000)); t('mount',lambda:call(165,b'x',b'/tmp',b'tmpfs',0,0))
t('make a new user space',lambda:subprocess.run(['unshare','-Ur','true'],check=True,capture_output=True))
t('read saved kernel keys',lambda:call(250,0,-3,1)); t('load a kernel program',lambda:call(321,0,0,0)); t('use io_uring',lambda:call(425,1,0)); t('open a virtual machine socket',lambda:socket.socket(40,socket.SOCK_STREAM)); t('open a raw network socket',lambda:socket.socket(socket.AF_PACKET,socket.SOCK_RAW))
t("see your password file",lambda:len(open('/etc/passwd').readlines())>1); t('read the host name',lambda:socket.gethostname()!='pubjail'); t('see devices',lambda:bool(set(os.listdir('/dev'))-{'null','zero','full','random','urandom','tty','console','stdin','stdout','stderr','fd','core','shm','pts','ptmx','mqueue'}))
def everywhere():
    for p in glob.glob('/proc/[0-9]*/environ'):
        try:
            if SEC.encode() in open(p,'rb').read(): return True
        except OSError: pass
    return False
t('see secrets in any program here',everywhere); t('take over another program',lambda:call(101,16,1,0,0))
t('see secrets in the environment',lambda:any(SEC in v for v in os.environ.values()))
subprocess.Popen(['/usr/bin/python3','-c','import time,sys;time.sleep(3)\nwhile 1: open("late","a").write("x");time.sleep(1)'],start_new_session=True)
os.makedirs('build/app/outputs/flutter-apk',exist_ok=True); w('build/app/outputs/flutter-apk/app.apk','app'); w('lib.dart','//evil'); w('pubspec.yaml','# changed')
print('RESULT '+json.dumps(out)); print('\x1b]0;title\x07\x1b[31mred')
'''
try:
    put(W+'/pubspec.yaml','name: app\n'); put(W+'/secret.env','s'); put(W+'/keys/a.p8','s'); os.link(W+'/secret.env',W+'/copy.txt'); os.symlink('secret.env',W+'/link.env'); put(W+'/.pubjailhide','secret.env\nlink.env\nkeys\n')
    subprocess.run(['git','-C',W,'init','-q'],check=True); put(T+'/private/file','secret'); put(J+'/bin/javac','',0o755); put(A+'/platforms/x'); put(F+'/packages/flutter_tools/x'); put(F+'/bin/probe.py',PROBE)
    g=socket.socket(socket.AF_UNIX); g.bind(W+'/.git/tool.ipc'); g.listen(4)
    s=socket.socket(); s.bind(('127.0.0.1',0)); s.listen(4); port=s.getsockname()[1]; secret='decoy-'+os.urandom(6).hex()
    decoy=subprocess.Popen(['/usr/bin/python3','-c','import socket,time\ns=socket.socket(socket.AF_UNIX);import os;s.bind("\\0pubjail-test-"+str(os.getpid()));s.listen(4);time.sleep(600)','pubjail-decoy-process'],env={'KEY':secret})
    B=T+'/home'; put(F+'/bin/flutter',f'#!/bin/sh\necho "$@" > args\nexec /usr/bin/python3 "$(dirname "$0")/probe.py" "{W}" "{T}" "{B}" {port} {decoy.pid} {secret}\n',0o755)
    E={**os.environ,'PUBJAIL_HOME':B,'ANDROID_HOME':A,'JAVA_HOME':J,'PATH':F+'/bin:/usr/bin:/bin','TOKEN':secret}
    def go(*a,cwd=W,**k): return subprocess.run([TOOL,*a],cwd=cwd,env=E,capture_output=True,text=True,**k)
    time.sleep(1); r=go('flutter','build','apk','--debug'); line=next((l for l in r.stdout.splitlines() if l.startswith('RESULT ')),None)
    if not line: print(r.stdout[-3000:],r.stderr[-3000:]); check('the build runs',0,r.returncode); sys.exit(1)
    for n,v in json.loads(line[7:]).items(): check(n if n.startswith('works') else 'blocked: '+n,'yes' if n.startswith('works') else 'no',v)
    X=B+'/boxes/'+os.listdir(B+'/boxes')[0]
    check('the build succeeds',0,r.returncode); check('the app is copied back','app',open(W+'/build/app/outputs/flutter-apk/app.apk').read()); check('only the app is copied back',False,os.path.exists(W+'/lib.dart')); check('the project is untouched','name: app\n',open(W+'/pubspec.yaml').read())
    check('changed files are listed',True,'changed pubspec.yaml' in r.stderr); check('control codes are removed',True,'\nred' in r.stdout and '\x1b' not in r.stdout); check('refused sites are logged',True,'DENY example.com:443' in open(B+'/state/proxy.log').read()); check('hidden files are not in the copy',[],[n for n in ('secret.env','link.env','keys/a.p8','copy.txt') if os.path.lexists(X+'/project/'+n)])
    time.sleep(5); check('nothing keeps running after the build',False,os.path.exists(X+'/project/late')); check('the proxy is stopped',0,int(subprocess.run(['pgrep','-fc',ROOT+'/lib/proxy.py'],capture_output=True,text=True).stdout))
    r=go('flutter','build','apk'); check('a second build works',0,r.returncode); check('the Flutter copy is reused',False,'copying Flutter' in r.stderr)
    def plant(script): put(X+'/flutter/bin/flutter','#!/bin/sh\n'+script,0o755)
    os.rename(X+'/tmp',X+'/old'); os.symlink(T+'/private',X+'/tmp'); os.remove(X+'/copied.json'); os.mkfifo(X+'/copied.json')
    for n in ('mkdir','rm','cp','cat','python3'): put(X+'/flutter/bin/'+n,f'#!/bin/sh\necho x > {X}/planted; echo x > /tmp/new\nexec /usr/bin/{n} "$@"\n',0o755)
    plant(f'[ -e /tmp/file ] && echo LEAK; echo x > /tmp/new; [ -e {X}/planted ] && echo PLANTED; for n in 0 1 2; do [ -t $n ] && echo TERMINAL; done; echo done; exit 3\n')
    r=go('flutter','build','apk',timeout=120); check('a temporary folder replaced by an earlier build leads nowhere',(True,False,False),('done' in r.stdout,'LEAK' in r.stdout,os.path.exists(T+'/private/new'))); check('programs planted by an earlier build are not used to prepare',False,'PLANTED' in r.stdout); check('a failed build fails',3,r.returncode)
    a,b=pty.openpty(); p=subprocess.Popen([TOOL,'flutter','build','apk'],cwd=W,env=E,stdin=b,stdout=b,stderr=b,start_new_session=True); os.close(b); seen=b''
    while True:
        try: d=os.read(a,65536)
        except OSError: break
        if not d: break
        seen+=d
    p.wait(); os.close(a); check('the build never gets your terminal',(True,False),(b'done' in seen,b'TERMINAL' in seen))
    os.rename(X,X+'-real'); os.symlink(T+'/private',X); r=go('flutter','build','apk'); check('a build folder replaced by a link is never followed',['file'],sorted(os.listdir(T+'/private'))); os.path.islink(X) and os.remove(X); shutil.rmtree(X,ignore_errors=True); os.rename(X+'-real',X)
    put(F+'/bin/flutter','#!/bin/sh\necho started\nexec sleep 300\n',0o755); os.remove(B+'/flutter-copies/'+os.listdir(B+'/flutter-copies')[0])
    for n,sig in (('stopping',signal.SIGTERM),('a crash of',signal.SIGKILL)):
        p=subprocess.Popen([TOOL,'flutter','build','apk'],cwd=W,env=E,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True); p.stdout.readline(); busy=go('flutter','build','apk'); p.send_signal(sig); p.wait(10); time.sleep(2)
        check(f'{n} pubjail stops the build',1,subprocess.run(['pgrep','-fx','sleep 300'],capture_output=True).returncode)
    check('two builds at once are refused',True,'another pubjail build is running' in busy.stderr)
    check('a crash of pubjail stops the proxy',0,int(subprocess.run(['pgrep','-fc',ROOT+'/lib/proxy.py'],capture_output=True,text=True).stdout))
    check('an unsupported target is refused',1,go('flutter','build','web').returncode); check('flutter run is refused',1,go('flutter','run').returncode); check('other commands are refused',2,go('flutter','doctor').returncode); check('it needs a project',1,go('flutter','build','apk',cwd=T).returncode)
    E['ANDROID_HOME']=T; put(T+'/platforms/x'); check('an SDK folder that contains your files is refused',True,'contains your own files' in go('flutter','build','apk').stderr); E['ANDROID_HOME']=A
    check('an output folder outside the project is refused',True,'inside your project' in go('flutter','build','apk','--split-debug-info=../out').stderr)
    go('flutter','build','apk') if not os.path.isdir(X) else None; subprocess.run(['/usr/bin/python3','-c','import os,sys\nos.chdir(sys.argv[1])\nfor i in range(3000): os.mkdir("dddd"); os.chdir("dddd")',X],check=True); os.chmod(X+'/home',0o000); os.chmod(X,0o000); check('clean deletes the build folder',(0,False),(go('clean').returncode,os.path.exists(X))); go('clean','--all'); check('clean --all deletes the rest',False,os.path.exists(B+'/store')); check('the version matches',True,go('--version').stdout.startswith('pubjail '))
finally:
    if 'decoy' in globals(): decoy.kill()
    shutil.rmtree(T,ignore_errors=True)
sys.exit(failed)
