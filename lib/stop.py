import ctypes,os,signal,subprocess,sys,time
places=[os.fsencode(p) for p in sys.argv[1:]]
check=ctypes.CDLL('/usr/lib/libsandbox.dylib').sandbox_check; check.restype=ctypes.c_int
gap=[ctypes.c_long(0)]*5 if os.uname().machine=='arm64' else []
def denied(pid,path):
    return check(ctypes.c_long(pid),ctypes.c_char_p(b'file-write-data'),ctypes.c_long(1),*gap,ctypes.c_char_p(path))
def jailed(pid):
    return any(denied(pid,p)==0 and denied(pid,os.path.dirname(p))==1 for p in places)
def pids():
    out=subprocess.run(['/bin/ps','-x','-o','pid='],capture_output=True,text=True).stdout.split()
    return [int(p) for p in out if int(p)!=os.getpid()]
end=time.monotonic()+5
while (found:=[p for p in pids() if jailed(p)]) and time.monotonic()<end:
    for s in (signal.SIGSTOP,signal.SIGKILL):
        for p in found:
            try: os.kill(p,s)
            except ProcessLookupError: pass
    time.sleep(0.05)
if found: print(f'pubjail: could not stop {len(found)} leftover build processes',file=sys.stderr)
sys.exit(bool(found))
