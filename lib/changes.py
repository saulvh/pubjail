import hashlib,json,os,signal,stat,sys,time
signal.signal(signal.SIGINT,signal.default_int_handler)
mode,root,store=sys.argv[1:4]
SKIP={'build','.dart_tool','android/.gradle','android/.kotlin','android/app/.cxx','ios/Pods','ios/.symlinks'}
INERT=('.png','.jpg','.jpeg','.gif','.webp','.ico','.ttf','.otf','.woff','.woff2','.mp3','.mp4','.wav','.pdf')
MAX_FILE=64<<20
SECONDS=int(os.environ.get('PUBJAIL_SCAN_SECONDS','60'))
SHOWN=30
left=2<<30
def meta(p):
    s=os.lstat(p)
    if stat.S_ISLNK(s.st_mode): return ['link',os.readlink(p),0,0,0]
    if not stat.S_ISREG(s.st_mode): return ['other',stat.S_IFMT(s.st_mode),0,0,0]
    return ['file',s.st_mode&0o7777,s.st_size,s.st_ctime_ns,s.st_ino]
def digest(p,size):
    global left
    if size>MAX_FILE or size>left: return None
    left-=size
    h=hashlib.sha256(); n=0
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as r:
        while n<=size:
            b=r.read(1<<20)
            if not b: return h.hexdigest()
            h.update(b); n+=len(b)
    return None
def walk(deadline=None):
    for d,ds,fs in os.walk(root):
        rel=os.path.relpath(d,root); keep=[]
        for n in ds:
            r=os.path.normpath(os.path.join(rel,n))
            if os.path.islink(os.path.join(d,n)): fs.append(n)
            elif r not in SKIP: keep.append(n)
        ds[:]=keep
        for n in fs:
            if deadline and time.monotonic()>deadline: raise TimeoutError
            yield os.path.normpath(os.path.join(rel,n))
def entry(r):
    p=os.path.join(root,r)
    try:
        m=meta(p)
        return m+[digest(p,m[2]) if m[0]=='file' else None]
    except FileNotFoundError: return None
    except OSError: return ['unreadable',0,0,0,0,None]
def status(r,o):
    p=os.path.join(root,r)
    try: m=meta(p)
    except (FileNotFoundError,NotADirectoryError): return 'deleted'
    except OSError: return None if o[0]=='unreadable' else 'changed'
    if m==o[:5]: return None
    if m[:3]!=o[:3] or o[5] is None: return 'changed'
    try: return None if digest(p,m[2])==o[5] else 'changed'
    except OSError: return 'changed'
def later(r):
    try: s=os.lstat(os.path.join(root,r))
    except OSError: return not r.lower().endswith(INERT)
    return stat.S_ISLNK(s.st_mode) or bool(s.st_mode&0o111) or not r.lower().endswith(INERT)
def show(r): return r if r.isprintable() else r.encode('unicode_escape','backslashreplace').decode()
if mode=='before':
    old={r:e for r in walk() if (e:=entry(r))}
    with open(store,'w') as f: json.dump(old,f)
    sys.exit()
with open(store) as f: old=json.load(f)
os.remove(store)
existing=[(not later(r),r,k) for r in old if (k:=status(r,old[r]))]
added=[]; partial=False
try:
    for r in walk(time.monotonic()+SECONDS):
        if r not in old: added.append((not later(r),r,'added'))
except TimeoutError: partial=True
existing.sort(); added.sort()
line=lambda x:f"  {x[2]:<8}{show(x[1])}{'' if x[0] else '  (may run later)'}"
rows=existing+added
with open(sys.argv[4],'w') as f:
    f.writelines(line(x)+'\n' for x in rows)
    if partial: f.write('  incomplete: the scan for added files was stopped\n')
if partial: print(f'pubjail: WARNING: stopped looking for added files after {SECONDS} seconds; this list is incomplete')
if not rows:
    if not partial: print('pubjail: no project files changed outside the build folders')
    sys.exit()
print(f"pubjail: {len(rows)} project file{'s' if len(rows)>1 else ''} changed during this build (by Flutter, its tools or package code):")
for x in existing+added[:SHOWN]: print(line(x))
hidden=added[SHOWN:]
if hidden: print(f"  WARNING: {len(hidden)} more added files are not shown, {sum(not x[0] for x in hidden)} of them may run later")
print(f'  full list: {sys.argv[4]}')
