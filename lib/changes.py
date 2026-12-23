import hashlib,json,os,stat,sys
mode,root,store=sys.argv[1:4]
SKIP={'build','.dart_tool','android/.gradle','android/.kotlin','android/app/.cxx','ios/Pods','ios/.symlinks'}
LATER=('.gradle','.gradle.kts','.pbxproj','.xcscheme','.xcconfig','.sh','.command','.podspec','.rb','.py','.js','.dart','.swift','.kt','.java','.jar')
NAMES={'gradlew','gradlew.bat','podfile','makefile','fastfile','package.json','pubspec.yaml','gradle-wrapper.properties','gradle.properties','.zshrc','.envrc'}
def entry(p):
    s=os.lstat(p)
    if stat.S_ISLNK(s.st_mode): return ['link',os.readlink(p)]
    if not stat.S_ISREG(s.st_mode): return ['other',stat.S_IFMT(s.st_mode)]
    h=hashlib.sha256()
    f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(f,'rb') as r:
        for b in iter(lambda:r.read(1<<20),b''): h.update(b)
    return ['file',h.hexdigest(),s.st_mode&0o777]
def scan():
    out={}
    def bad(e): out[os.path.relpath(e.filename,root)]=['unreadable']
    for d,ds,fs in os.walk(root,onerror=bad):
        rel=os.path.relpath(d,root)
        keep=[]
        for n in ds:
            r=os.path.normpath(os.path.join(rel,n))
            if os.path.islink(os.path.join(d,n)): fs.append(n)
            elif r not in SKIP: keep.append(n)
        ds[:]=keep
        for n in fs:
            r=os.path.normpath(os.path.join(rel,n))
            try: out[r]=entry(os.path.join(d,n))
            except FileNotFoundError: pass
            except OSError: out[r]=['unreadable']
    return out
def later(r):
    n=os.path.basename(r).lower()
    return n in NAMES or n.endswith(LATER) or '.git' in r.lower().split('/')
def show(r): return r.encode('unicode_escape','backslashreplace').decode() if not r.isprintable() else r
if mode=='before':
    with open(store,'w') as f: json.dump(scan(),f)
    sys.exit()
with open(store) as f: old=json.load(f)
new=scan(); os.remove(store)
rows=[]
for r in sorted(old.keys()|new.keys()):
    if old.get(r)==new.get(r): continue
    rows.append((not later(r),r,'added' if r not in old else 'deleted' if r not in new else 'changed'))
rows.sort()
lines=[f"  {k:<8}{show(r)}{'' if n else '  (can run later)'}" for n,r,k in rows]
with open(sys.argv[4],'w') as f: f.write(''.join(l+'\n' for l in lines))
if not lines: print('pubjail: no project files changed outside the build folders'); sys.exit()
print(f"pubjail: {len(lines)} project file{'s' if len(lines)>1 else ''} changed during this build (by Flutter, its tools or package code):")
print('\n'.join(lines[:30]))
if len(lines)>30: print(f'  and {len(lines)-30} more')
print(f'  full list: {sys.argv[4]}')
