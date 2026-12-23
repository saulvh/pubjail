import ctypes,os,signal,sys,time
places=[os.fsencode(p) for p in sys.argv[1:]]
check=ctypes.CDLL('/usr/lib/libsandbox.dylib').sandbox_check; check.restype=ctypes.c_int
libc=ctypes.CDLL(None); buffer=(ctypes.c_int*65536)()
gap=[ctypes.c_long(0)]*5 if os.uname().machine=='arm64' else []
def denied(pid,path):
    return check(ctypes.c_long(pid),ctypes.c_char_p(b'file-write-data'),ctypes.c_long(1),*gap,ctypes.c_char_p(path))
def jailed(pid):
    return any(denied(pid,p)==0 and denied(pid,os.path.dirname(p))==1 for p in places)
def pids():
    n=libc.proc_listallpids(buffer,ctypes.sizeof(buffer))
    if n<=0: sys.exit('pubjail: could not list processes')
    return set(buffer[:n])
if not places: sys.exit()
known={os.getpid()}; now=time.monotonic(); end=now+10; quiet=now+0.25
while now<min(end,quiet):
    seen=pids(); known&=seen
    for p in sorted(seen-known,reverse=True):
        if p>0 and jailed(p):
            quiet=time.monotonic()+0.25
            try: os.kill(p,signal.SIGKILL)
            except ProcessLookupError: pass
        else: known.add(p)
    now=time.monotonic()
if now<quiet: sys.exit('pubjail: could not stop a leftover build process')
