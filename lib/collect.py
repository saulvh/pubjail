import ctypes,fnmatch,os,shutil,stat,sys,unicodedata
base,box,project=sys.argv[1:4]; place=box if '/' in box else box+'/project'; wanted=sys.argv[4:]
BLOCKED={'analysis_options.yaml','pubspec.yaml','pubspec_overrides.yaml','pubspec.lock','package_config.json','package_graph.json','.dart_tool','.git','.vscode','.idea','.cursor','.zed','.fleet','.packages','claude.md','claude.local.md','agents.md','agents.override.md','gemini.md','agent.md','warp.md','qwen.md','skill.md','copilot-instructions.md','build.gradle','build.gradle.kts','settings.gradle','settings.gradle.kts','gradlew','gradlew.bat','cargo.toml','build.rs','package.swift','pom.xml'}
DOTS={'.last_build_id','.well-known','.nojekyll','.htaccess','.ds_store'}
ENDS=('.dart','.code-workspace','.iml')
FOLDER=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
libc=ctypes.CDLL(None,use_errno=True)
MAC=sys.platform=='darwin'
if MAC: libc.flistxattr.restype=ctypes.c_ssize_t; libc.flistxattr.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_size_t,ctypes.c_int]; libc.fremovexattr.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int]
class Refused(Exception): pass
def strip(fd):
    n=libc.flistxattr(fd,None,0,0)
    if n<=0: return
    names=ctypes.create_string_buffer(n); n=libc.flistxattr(fd,names,n,0)
    for name in names.raw[:max(n,0)].split(b'\0'):
        if name and not name.startswith(b'com.apple.cs.'): libc.fremovexattr(fd,name,0)
def plain(n): return ''.join(c for c in unicodedata.normalize('NFKD',n).casefold() if unicodedata.category(c)!='Cf')
def check(n):
    p=plain(n)
    if p in BLOCKED or p=='head' or p.startswith('.') and not (p in DOTS or p.startswith('.env') and p!='.envrc') or p.endswith(ENDS): raise Refused(f'it contains {n!r}, which an editor or git could load')
def descend(fd,parts,make=False):
    fd=os.dup(fd)
    for n in parts:
        if make:
            try: os.mkdir(n,0o755,dir_fd=fd)
            except FileExistsError: pass
        try: new=os.open(n,FOLDER,dir_fd=fd)
        finally: os.close(fd)
        fd=new
    return fd
def take(src,dst,name,to,inside,count):
    check(name); count[0]+=1
    if count[0]>200000: raise Refused('it has too many files')
    s=os.stat(name,dir_fd=src,follow_symlinks=False)
    if stat.S_ISDIR(s.st_mode):
        a=os.open(name,FOLDER,dir_fd=src)
        try:
            os.mkdir(to,0o755,dir_fd=dst); b=os.open(to,FOLDER,dir_fd=dst)
            try:
                for n in os.listdir(a): take(a,b,n,n,inside+[name],count)
            finally: os.close(b)
        finally: os.close(a)
    elif stat.S_ISREG(s.st_mode):
        a=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=src)
        try:
            if not stat.S_ISREG(os.fstat(a).st_mode): raise Refused('it changed while it was copied')
            if not MAC or libc.fclonefileat(a,dst,os.fsencode(to),0):
                b=os.open(to,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=dst)
                with os.fdopen(os.dup(a),'rb') as r,os.fdopen(b,'wb') as w: shutil.copyfileobj(r,w,1<<20)
            b=os.open(to,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=dst)
            try: MAC and (libc.fchflags(b,0),strip(b)); os.fchmod(b,s.st_mode&0o755|0o600)
            finally: os.close(b)
        finally: os.close(a)
    elif stat.S_ISLNK(s.st_mode):
        t=os.readlink(name,dir_fd=src); steps=[x for x in t.split('/') if x not in ('','.')]
        climbs=any(x=='..' and i and steps[i-1]!='..' for i,x in enumerate(steps)); p=os.path.normpath('/'.join(inside[1:]+[t]))
        if t.startswith('/') or climbs or p=='..' or p.startswith('../') or not inside: raise Refused(f'its link {name!r} points outside it')
        os.symlink(t,to,dir_fd=dst)
    else: raise Refused(f'{name!r} is not a normal file')
def wipe(fd,name):
    try: s=os.stat(name,dir_fd=fd,follow_symlinks=False)
    except FileNotFoundError: return
    if not stat.S_ISDIR(s.st_mode): return os.unlink(name,dir_fd=fd)
    a=os.open(name,FOLDER,dir_fd=fd)
    try:
        for n in os.listdir(a): wipe(a,n)
    finally: os.close(a)
    os.rmdir(name,dir_fd=fd)
def match(fd,parts,done=()):
    if not parts: yield done; return
    try: names=[n for n in os.listdir(fd) if fnmatch.fnmatchcase(n,parts[0])]
    except OSError: return
    for n in names:
        if len(parts)==1: yield done+(n,); continue
        try: a=os.open(n,FOLDER,dir_fd=fd)
        except OSError: continue
        try: yield from match(a,parts[1:],done+(n,))
        finally: os.close(a)
root=os.open(base,os.O_RDONLY|os.O_DIRECTORY); failed=0
try: src=descend(root,['boxes',*place.split('/')])
except OSError: sys.exit('pubjail: WARNING: the build replaced its private copy of your project, so nothing was copied. Run pubjail clean')
dst=os.open(project,os.O_RDONLY|os.O_DIRECTORY)
for w in wanted:
    parts=os.path.normpath(w).split('/')
    if w.startswith('/') or parts[0] in ('..','.'): continue
    for found in sorted(match(src,parts)):
        rel='/'.join(found); a=b=-1
        try:
            for n in found: check(n)
            a=descend(src,found[:-1]); b=descend(dst,found[:-1],True)
            part='pubjail-partial'; wipe(b,part)
            try: take(a,b,found[-1],part,[],[0]); wipe(b,found[-1]); os.rename(part,found[-1],src_dir_fd=b,dst_dir_fd=b)
            finally: wipe(b,part)
            print(f'pubjail: copied {(rel if rel.isprintable() else ascii(rel)).replace("##[","# #[")} into your project')
        except (Refused,OSError,RecursionError) as e:
            failed=1; print(f'pubjail: WARNING: did not copy {rel!r}: {e}. It is still in {base}/boxes/{place}. If this happens again, run pubjail clean',file=sys.stderr)
        finally:
            for f in (a,b):
                if f>=0: os.close(f)
sys.exit(failed)
