import ctypes,filecmp,json,os,select,shutil,signal,stat,subprocess,sys
source,copy,state=sys.argv[1:4]; HIDDEN=set(json.loads(sys.argv[4])); command=sys.argv[5:]
SKIP={'.git','build','android/.gradle','android/.kotlin','android/app/.cxx','ios/Pods','ios/.symlinks','ios/Flutter/ephemeral'}
def twins():
    out=set()
    for h in HIDDEN:
        p=os.path.join(source,h)
        for f in [p] if not os.path.isdir(p) else [os.path.join(d,n) for d,_,fs in os.walk(p) for n in fs]:
            try: s=os.lstat(f)
            except OSError: continue
            if stat.S_ISREG(s.st_mode) and s.st_nlink>1: out.add((s.st_dev,s.st_ino))
    return out
def identity(p):
    try: s=os.lstat(p); return s.st_dev,s.st_ino
    except OSError: return None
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
def same(a,b,m):
    n=mark(b)
    if n is None or stat.S_IFMT(m[0])!=stat.S_IFMT(n[0]): return False
    if stat.S_ISLNK(m[0]): return os.readlink(a)==os.readlink(b)
    return n[1]==m[1] and n[0]&0o7777==m[0]&0o777|0o600 and filecmp.cmp(a,b,shallow=False)
def prune(wanted,folders):
    real={}
    for w in wanted: real.setdefault(os.path.dirname(w) or '.',set()).add(os.path.basename(w))
    for d,ds,fs in os.walk(copy):
        rel=os.path.relpath(d,copy); names=real.get(rel,set()); keep=[]
        for n in ds+fs:
            r=os.path.normpath(os.path.join(rel,n)); p=os.path.join(d,n)
            if r=='.git' or skipped(r,n,names) and (n!='.dart_tool' or 'pubspec.yaml' in names) and not os.path.islink(p) and os.path.isdir(p): continue
            if r in folders and os.path.isdir(p) and not os.path.islink(p): keep.append(n)
            elif r not in wanted: remove(p)
        ds[:]=keep
def sync(reset):
    try:
        with open(state) as f: old=json.load(f)
    except (OSError,ValueError): old={}
    new={}; same_files=twins(); folders=set(); filecmp.clear_cache()
    def fail(e): raise e
    folder(copy)
    for d,ds,fs in os.walk(source,onerror=fail):
        rel=os.path.relpath(d,source); names=set(fs); keep=[]
        for n in ds:
            r=os.path.normpath(os.path.join(rel,n))
            if r in HIDDEN or skipped(r,n,names): continue
            if os.path.islink(os.path.join(d,n)): fs.append(n)
            else: keep.append(n); folders.add(r); folder(os.path.join(copy,r))
        ds[:]=keep
        for n in fs:
            r=os.path.normpath(os.path.join(rel,n)); a=os.path.join(d,n); b=os.path.join(copy,r)
            if r=='.git' or r in HIDDEN or same_files and identity(a) in same_files: continue
            m=mark(a)
            if m is None or not (stat.S_ISREG(m[0]) or stat.S_ISLNK(m[0])): continue
            o=old.get(r)
            if same(a,b,m) if reset else o and o[0]==m: new[r]=[m,mark(b)]; continue
            remove(b)
            if stat.S_ISLNK(m[0]): os.symlink(os.readlink(a),b)
            else:
                if sys.platform!='darwin' or libc.clonefile(os.fsencode(a),os.fsencode(b),0): shutil.copyfile(a,b)
                os.chmod(b,m[0]&0o777|0o600); os.utime(b)
            new[r]=[m,mark(b)]
    for r in old:
        if r not in new and not skipped(r,os.path.basename(r),set()): remove(os.path.join(copy,r))
    if reset: prune(new,folders)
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
