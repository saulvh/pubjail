import ctypes,filecmp,json,os,select,shutil,signal,stat,subprocess,sys
source,copy,state=sys.argv[1:4]; given=sys.argv[4]; given=json.load(open(given[1:])) if given[:1]=='@' else json.loads(given); command=sys.argv[5:]; tree=isinstance(given,dict)
HIDDEN=set(given['hidden'] if tree else given); ROOTS=[[source,False,0,0]]+(given['folders'] if tree else []); FILES=('pubspec.yaml','pubspec.lock','pubspec_overrides.yaml')
TOPS=sorted(((p[1:],only) for p,only,*_ in ROOTS),key=lambda t:-len(t[0])) if tree else []
SKIP={'.git','build','android/.gradle','android/.kotlin','android/app/.cxx','ios/Pods','ios/.symlinks','ios/Flutter/ephemeral'}
libc=ctypes.CDLL(None,use_errno=True)
def local(r):
    if not tree: return r
    for t,only in TOPS:
        if r==t or r.startswith(t+'/'): return '?/'+r if only else os.path.relpath(r,t)
    return '?/'+r
def skipped(rel,name,siblings):
    return rel in SKIP or any('/' in s and rel.endswith('/'+s) for s in SKIP) or name=='.dart_tool' or name=='build' and bool(siblings&{'pubspec.yaml','build.gradle','build.gradle.kts'})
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
            if skipped(local(r),n,names) and (n!='.dart_tool' or 'pubspec.yaml' in names) and (local(r)=='.git' or not os.path.islink(p) and os.path.isdir(p)): continue
            if r in folders and os.path.isdir(p) and not os.path.islink(p): keep.append(n)
            elif r not in wanted: remove(p)
        ds[:]=keep
def ours(r): return not r.startswith('/') and os.path.normpath(r)==r and r.split('/')[0] not in ('.','..') and '\0' not in r and os.path.realpath(os.path.dirname(os.path.join(copy,r)))==os.path.normpath(os.path.join(os.path.realpath(copy),os.path.dirname(r)))
def sync(reset):
    try:
        with open(os.open(state,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)) as f: old=json.load(f) if stat.S_ISREG(os.fstat(f.fileno()).st_mode) else {}
        if not isinstance(old,dict) or not all(isinstance(v,list) and len(v)==2 for v in old.values()): old={}
    except (OSError,ValueError,RecursionError): old={}
    new={}; folders=set(); filecmp.clear_cache()
    def fail(e): raise e
    folder(copy)
    for top,only,*known in ROOTS:
        base=''
        if top!=source and os.path.relpath(top,source) in HIDDEN: continue
        if tree:
            s=os.lstat(top); base=top[1:]+'/'; at=''
            if top!=source and (not stat.S_ISDIR(s.st_mode) or [s.st_dev,s.st_ino]!=known): raise OSError(f'{top!r} was replaced after pubjail checked it')
            for part in top[1:].split('/'): at=os.path.join(at,part); folders.add(at); folder(os.path.join(copy,at))
        away=lambda p:os.path.relpath(p,source) in HIDDEN
        for d,ds,fs in [(top,[],[n for n in FILES if os.path.isfile(os.path.join(top,n)) and not os.path.islink(os.path.join(top,n))])] if only else os.walk(top,onerror=fail):
            rel=os.path.relpath(d,top); names=set(fs); keep=[]
            for n in ds:
                l=os.path.normpath(os.path.join(rel,n)); r=base+l
                if away(os.path.join(d,n)) or top!=source and n=='.git' or skipped(l,n,names) or tree and os.path.join(d,n)==source: continue
                if os.path.islink(os.path.join(d,n)): fs.append(n)
                else: keep.append(n); folders.add(r); folder(os.path.join(copy,r))
            ds[:]=keep
            for n in fs:
                l=os.path.normpath(os.path.join(rel,n)); r=base+l; a=os.path.join(d,n); b=os.path.join(copy,r)
                if l=='.git' or top!=source and n=='.git' or away(a): continue
                m=mark(a)
                if m is None or not (stat.S_ISREG(m[0]) or stat.S_ISLNK(m[0])): continue
                o=old.get(r)
                if same(a,b,m) if reset else o and o[0]==m: new[r]=[m,mark(b)]; continue
                c=os.path.join(copy,'.pubjail-new'); remove(c)
                if stat.S_ISLNK(m[0]): os.symlink(os.readlink(a),c)
                else:
                    if sys.platform!='darwin' or libc.clonefile(os.fsencode(a),os.fsencode(c),0): shutil.copyfile(a,c)
                    os.chmod(c,m[0]&0o777|0o600); os.utime(c)
                if os.path.isdir(b) and not os.path.islink(b): remove(b)
                os.replace(c,b)
                new[r]=[m,mark(b)]
    for r in old:
        if r not in new and ours(r) and not skipped(local(r),os.path.basename(r),set()): remove(os.path.join(copy,r))
    if reset: prune(new,folders)
    for t,_ in TOPS: t!=source[1:] and remove(os.path.join(copy,t,'.git'))
    g=os.path.join(copy,source[1:] if tree else '','.git'); own=os.path.join(source,'.git')
    if not os.path.lexists(own): remove(g)
    elif not os.path.islink(g) or os.readlink(g)!=own: remove(g); os.symlink(own,g)
    remove(state)
    with open(os.open(state,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as f: json.dump(new,f)
if not command: remove(os.path.join(os.path.dirname(copy),'project' if tree else 'tree'))
if command in ([],['--changes']):
    sync(not command); sys.exit()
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
