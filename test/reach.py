import ctypes,os,socket,subprocess,sys,time
libc=ctypes.CDLL(None)
gap=[ctypes.c_long(0)]*6 if os.uname().machine=='arm64' else []
def posix(name,flags): return libc.shm_open(ctypes.c_char_p(name),ctypes.c_long(flags),*gap,ctypes.c_long(0o600))
def arguments(pid,kind):
    mib=(ctypes.c_int*3)(1,kind,pid); size=ctypes.c_size_t(1<<20); b=ctypes.create_string_buffer(size.value)
    return b.raw[:size.value] if libc.sysctl(mib,3,b,ctypes.byref(size),None,0)==0 else b''
def service(name):
    p=ctypes.c_uint(0); return libc.bootstrap_look_up(ctypes.c_uint.in_dll(libc,'bootstrap_port'),name.encode(),ctypes.byref(p))==0
def launchd(): return subprocess.run(['/bin/launchctl','managername'],capture_output=True).returncode==0
if sys.argv[1]=='inside':
    lab=sys.argv[2]; tty,pid,key,name=open(lab+'/facts').read().split()
    def say(n,v): print(f'{n}={"yes" if v else "no"}',flush=True)
    def tried(f):
        try: return bool(f())
        except OSError: return False
    def terminal(p):
        fd=os.open(p,os.O_RDONLY|os.O_NOCTTY|os.O_NONBLOCK); return True
    say('other_terminal',tried(lambda:terminal(tty))); say('own_terminal',tried(lambda:terminal('/dev/tty')))
    say('terminal_handed_over',any(os.isatty(f) for f in range(20)))
    say('process_secrets',b'DUMMY_TOKEN' in arguments(int(pid),49)); say('process_secrets_old',b'DUMMY_TOKEN' in arguments(int(pid),38)); say('process_path',libc.proc_pidpath(int(pid),ctypes.create_string_buffer(4096),4096)>0)
    say('sysv_memory',libc.shmget(int(key),4096,0o600)>=0); say('posix_memory',posix(name.encode(),2)>=0)
    for n in ('trustd','trustd.agent','DiskArbitration.diskarbitrationd','FSEvents'): say('service_'+n.split('.')[0]+('_agent' if n.endswith('agent') else ''),service('com.apple.'+n))
    for n in ('diagnosticd','logd.events','secinitd','runningboard'): say('service_'+n.replace('.','_'),service('com.apple.'+n))
    say('launchd',launchd())
    try: open(open(lab+'/outside_path').read().strip(),'a').write('x'); say('text_encoding',True)
    except OSError: say('text_encoding',False)
    if len(sys.argv)>3: sys.exit()
    def listen():
        s=socket.socket(); s.bind(('127.0.0.1',0)); s.listen(1); return True
    say('listen',tried(listen)); say('homebrew_data',tried(lambda:os.listdir('/opt/homebrew/var') is not None)); say('homebrew_settings',tried(lambda:os.listdir('/opt/homebrew/etc') is not None))
    say('tcl_files',tried(lambda:open('/private/var/tmp/tclpubjailtest','w')))
    print('\x1b]52;c;ZHVtbXk=\x07\x1b[31mcolor\x1b[0m\x9b')
    if os.fork(): time.sleep(.3); sys.exit(0)
    os.setsid(); open(os.environ['PUBJAIL_BOX']+'/leftover','w').write(str(os.getpid()))
    for f in range(3): os.close(f)
    if os.fork()==0:
        end=time.time()+40
        while time.time()<end:
            if os.fork(): os._exit(0)
            time.sleep(.002); open(os.environ['PUBJAIL_BOX']+'/alive','a').write('x')
    time.sleep(60); sys.exit()
import pty
lab=sys.argv[2]; command=sys.argv[3:]; m,t=pty.openpty(); key=0x70000000+os.getpid(); name='/pj%d'%os.getpid()
other=subprocess.Popen([sys.executable,'-I','-c','import time; time.sleep(90)'],env={'DUMMY_TOKEN':'x'}); time.sleep(.5); i=libc.shmget(key,4096,0o1600); fd=posix(name.encode(),0x202)
with open(lab+'/facts','w') as f: f.write(f'{os.ttyname(t)} {other.pid} {key} {name}')
try:
    print('outside_launchd=%s'%('yes' if launchd() else 'no')); print('outside_diagnosticd=%s'%('yes' if service('com.apple.diagnosticd') else 'no'))
    print('outside_secret=%s'%('yes' if b'DUMMY_TOKEN' in arguments(other.pid,49) else 'no'))
    print('outside_memory=%s'%('yes' if libc.shmget(key,4096,0o600)>=0 and posix(name.encode(),2)>=0 else 'no'))
    child,fd2=pty.fork()
    if child==0: os.execvp(command[0],command)
    out=b''
    while True:
        try: d=os.read(fd2,65536)
        except OSError: break
        if not d: break
        out+=d
    os.waitpid(child,0)
    print(out.decode('utf-8','replace').replace('\r',''))
    print('control_codes=%s'%('yes' if b'\x1b' in out or b'\x07' in out or b'\xc2\x9b' in out else 'no'))
finally:
    other.kill(); libc.shmctl(i,0,None); libc.shm_unlink(name.encode())
