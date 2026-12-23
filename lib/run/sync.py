import ctypes,json,os,select,shutil,signal,stat,subprocess,sys
source,copy,state=sys.argv[1:4]; command=sys.argv[4:]
SKIP={'.git','build','android/.gradle','android/.kotlin','android/app/.cxx','ios/Pods','ios/.symlinks','ios/Flutter/ephemeral'}
libc=ctypes.CDLL(None,use_errno=True)
def skipped(rel,name,siblings):
    return rel in SKIP or name=='.dart_tool' or name=='build' and bool(siblings&{'pubspec.yaml','build.gradle','build.gradle.kts'})
def remove(p):
    if os.path.isdir(p) and not os.path.islink(p): shutil.rmtree(p)
    elif os.path.lexists(p): os.remove(p)
def folder(p):
    if os.path.islink(p) or os.path.lexists(p) and not os.path.isdir(p): os.remove(p)
    os.makedirs(p,exist_ok=True); os.chmod(p,0o755)
def mark(p):
    try: s=os.lstat(p)
    except OSError: return None
    return [s.st_mode,s.st_size,s.st_mtime_ns,s.st_ino]
def sync(reset):
    try:
        with open(state) as f: old=json.load(f)
    except (OSError,ValueError): old={}
    new={}
    def fail(e): raise e
    folder(copy)
    for d,ds,fs in os.walk(source,onerror=fail):
        rel=os.path.relpath(d,source); names=set(fs); keep=[]
        for n in ds:
            r=os.path.normpath(os.path.join(rel,n))
            if skipped(r,n,names): continue
            if os.path.islink(os.path.join(d,n)): fs.append(n)
            else: keep.append(n); folder(os.path.join(copy,r))
        ds[:]=keep
        for n in fs:
            r=os.path.normpath(os.path.join(rel,n)); a=os.path.join(d,n); b=os.path.join(copy,r)
            if r=='.git': continue
            m=mark(a)
            if m is None or not (stat.S_ISREG(m[0]) or stat.S_ISLNK(m[0])): continue
            o=old.get(r)
            if o and o[0]==m and (not reset or o[1]==mark(b)): new[r]=o; continue
            remove(b)
            if stat.S_ISLNK(m[0]): os.symlink(os.readlink(a),b)
            else:
                if libc.clonefile(os.fsencode(a),os.fsencode(b),0): shutil.copyfile(a,b)
                os.chmod(b,m[0]&0o777|0o600); os.utime(b)
            new[r]=[m,mark(b)]
    for r in old:
        if r not in new and not skipped(r,os.path.basename(r),set()): remove(os.path.join(copy,r))
    if os.path.lexists(os.path.join(source,'.git')):
        g=os.path.join(copy,'.git')
        if not os.path.islink(g): remove(g); os.symlink(os.path.join(source,'.git'),g)
    with open(state,'w') as f: json.dump(new,f)
if not command:
    sync(True); sys.exit()
signal.signal(signal.SIGINT,signal.SIG_IGN)
child=subprocess.Popen(command,stdin=subprocess.PIPE,preexec_fn=lambda:signal.signal(signal.SIGINT,signal.SIG_DFL))
signal.signal(signal.SIGTERM,lambda *a:child.terminate())
keys=True
while child.poll() is None:
    if not keys:
        child.wait(); break
    if not select.select([0],[],[],0.2)[0]: continue
    data=os.read(0,4096)
    try:
        if not data: keys=False; child.stdin.close(); continue
        if b'r' in data or b'R' in data:
            try: sync(False)
            except OSError as e: print(f'pubjail: could not copy your latest changes: {e}',file=sys.stderr)
        child.stdin.write(data); child.stdin.flush()
    except BrokenPipeError: keys=False
sys.exit(child.returncode if child.returncode>=0 else 128-child.returncode)
