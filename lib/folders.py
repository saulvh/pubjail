import fcntl,fnmatch,itertools,json,os,pwd,re,shlex,stat,sys,urllib.parse
FILES=('pubspec.yaml','pubspec.lock','pubspec_overrides.yaml')
FIXED=r'/([.]dart_tool|android/[.]gradle|android/app/[.]cxx|ios/Pods)'
for f in (sys.stdout,sys.stderr): f.reconfigure(encoding='utf-8',errors='surrogateescape' if f is sys.stdout else 'backslashreplace')
class Unclear(Exception): pass
class Cut(Unclear): pass
def quoted(t,p):
    if t[p]=="'":
        m=re.compile(r"'((?:[^']|'')*)'").match(t,p)
        if m: return re.sub(r'\s*\n\s*',' ',m[1].replace("''","'")),m.end()
    else:
        m=re.compile(r'"(?:[^"\\]|\\["\\/nt]|\\u[0-9a-fA-F]{4})*"').match(t,p)
        if m: return json.loads(re.sub(r'\s*\n\s*',' ',m[0]).replace('\t','\\t')),m.end()
    raise Cut
def space(t,p):
    while m:=re.compile(r'[ \t\n]+|(?:(?<=\s)|^)#[^\n]*').match(t,p): p=m.end()
    if p>=len(t): raise Cut
    return p
def flow(t,p):
    p=space(t,p); c=t[p]
    if c in '"\'': return quoted(t,p)
    if c=='[':
        out=[]; p=space(t,p+1)
        while t[p]!=']':
            v,p=flow(t,p); out.append(v); p=space(t,p)
            if t[p]==',': p=space(t,p+1)
            elif t[p]!=']': raise Unclear
        return out,p+1
    if c=='{':
        out={}; p=space(t,p+1)
        while t[p]!='}':
            k,p=flow(t,p); p=space(t,p); v=None
            if t[p]==':':
                p=space(t,p+1)
                if t[p] not in ',}': v,p=flow(t,p); p=space(t,p)
            if not isinstance(k,str) or k in out or k=='<<': raise Unclear
            out[k]=v
            if t[p]==',': p=space(t,p+1)
            elif t[p]!='}': raise Unclear
        return out,p+1
    m=re.compile(r'(?![&*!|>%@`,\]}#]|[?:-](?:[\s,\[\]{}]|$))(?:[^\s,\[\]{}:]|:(?![\s,\[\]{}]|$)|[ \t\n]+(?![\s#:,\[\]{}]))+').match(t,p)
    if not m: raise Unclear
    return m[0],m.end()
work=[0]
class Yaml:
    def __init__(self,text):
        if re.search(r'[\x00-\x08\x0b-\x1f\x7f\x85\u2028\u2029]',text:=text.replace('\r\n','\n')): raise Unclear
        self.lines=[]; self.i=0
        for l in text.split('\n'):
            s=l.strip(' \t')
            if not s or s[0]=='#': continue
            if re.match(r'---\s*(\s#.*)?$',l) and not self.lines: continue
            if re.match(r'(---|\.\.\.)(\s|$)|%',l): raise Unclear
            self.lines.append((len(l)-len(l.lstrip(' ')),l.strip(' ')))
    def more(self): return self.lines[self.i] if self.i<len(self.lines) else (-1,'')
    def whole(self):
        out=self.block(self.more()[0]) if self.lines else {}
        if self.i<len(self.lines) or not isinstance(out,dict): raise Unclear
        return out
    def block(self,n):
        t=self.more()[1]
        if t=='-' or t.startswith('- '): return self.items(n)
        out={}
        while self.more()[0]==n:
            t=self.more()[1]; k=self.key(t)
            if not k or k[0] in out: raise Unclear
            self.i+=1; out[k[0]]=self.value(t[k[1]:],n)
        if self.more()[0]>n: raise Unclear
        return out
    def items(self,n):
        out=[]
        while self.more()[0]==n and re.match(r'-( |$)',self.more()[1]):
            t=self.more()[1]; rest=t[1:].lstrip(' ')
            if rest and (rest.startswith('- ') or rest=='-' or rest[0] not in '[{' and self.key(rest)): self.lines[self.i]=(n+len(t)-len(rest),rest); out.append(self.block(n+len(t)-len(rest)))
            else: self.i+=1; out.append(self.value(t[1:],n))
        return out
    def key(self,t):
        if t[0] in '"\'':
            k,p=quoted(t,0); m=re.compile(r'[ \t]*:(?=[ \t]|$)').match(t,p)
            return m and (k,m.end())
        m=re.match(r'(.*?)[ \t]*:(?=[ \t]|$)',t)
        if not m or re.search(r'\s#',m[1]): return None
        if re.match(r'[\[\]{},&*!|>%@`#]|[?-](\s|$)|<<$|$|\t',m[1]): raise Unclear
        return m[1],m.end()
    def value(self,t,n):
        t=re.sub(r'^\s*#.*','',' '+t).strip(' \t'); after,line=self.more()
        if not t and after>n:
            if line[0] not in '[{' and (re.match(r'-( |$)',line) or self.key(line)): return self.block(after)
            t=line; self.i+=1; after,line=self.more()
        if not t: return self.items(n) if after==n and re.match(r'-( |$)',line) and not self.listing(n) else None
        if t[0] in '|>':
            while self.more()[0]>n: self.i+=1
            return ''
        if t[0] in '[{"\'':
            while True:
                try: v,p=flow(t,0); break
                except Cut:
                    if self.i>=len(self.lines): raise Unclear
                    t+='\n'+self.lines[self.i][1]; self.i+=1; work[0]+=len(t)
                    if work[0]>1<<21: raise Unclear
            if not re.match(r'\s*$|\s+#',t[p:]) or t[0] in '"\'' and self.more()[0]>n: raise Unclear
            return v
        if t[0] in '&*!%@`': raise Unclear
        v=re.sub(r'\s#.*','',t).rstrip()
        if re.search(r':(\s|$)',v): raise Unclear
        while self.more()[0]>n: v+=' '+self.more()[1]; self.i+=1
        return v
    def listing(self,n): return self.lines[self.i-1][0]==n and re.match(r'-( |$)',self.lines[self.i-1][1])
def fail(*lines):
    for l in lines: print('pubjail: '+l if not l.startswith('  ') else l,file=sys.stderr)
    sys.exit(1)
def within(p,top): return p==top or p.startswith(top.rstrip('/')+'/')
def true(p):
    try: fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NONBLOCK)
    except (OSError,ValueError): return None
    try: return os.fsdecode(fcntl.fcntl(fd,50,bytes(1024)).split(b'\0')[0]) if sys.platform=='darwin' else os.path.realpath(p)
    finally: os.close(fd)
def plain(p):
    try: return stat.S_ISREG(os.lstat(p).st_mode)
    except (OSError,ValueError): return False
def parents(p):
    yield p
    while p!=os.path.dirname(p): p=os.path.dirname(p); yield p
def number(p):
    try: s=os.stat(p); return s.st_dev,s.st_ino
    except OSError: return None
def refused(p):
    own={number(q) for h in (os.path.expanduser('~'),pwd.getpwuid(os.getuid()).pw_dir,base) for q in parents(os.path.realpath(h))}|{number(q) for q in ('/System/Volumes/Data','/System/Volumes','/System')}-{None}
    if number(p) in own: return 'is or contains your home folder, or the folder where pubjail keeps its own files'
    if number(base) in {number(q) for q in parents(p)}: return 'is in the folder where pubjail keeps its own files'
def show(p): r=os.path.relpath(p,project); return r if r.isprintable() else ascii(r)
unclear=set()
def read(p):
    try: fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except FileNotFoundError: return {}
    except (OSError,ValueError): unclear.add(p); return {}
    with os.fdopen(fd,'rb') as f:
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode): raise Unclear
            t=f.read((1<<20)+1)
            if len(t)>1<<20: raise Unclear
            return Yaml(t.decode('utf-8-sig')).whole()
        except (Unclear,OSError,UnicodeDecodeError,RecursionError): unclear.add(p); return {}
def spec(d):
    out=dict(read(d+'/pubspec.yaml')); extra=read(d+'/pubspec_overrides.yaml')
    out.update({k:extra[k] for k in ('dependency_overrides','workspace','resolution') if k in extra}); return out
def section(s,k): return s.get(k) if isinstance(s.get(k),dict) else {}
def spread(t):
    m=re.search(r'\{([^{}]*)\}',t)
    if not m: yield t; return
    for part in m[1].split(','): yield from spread(t[:m.start()]+part+t[m.end():])
def folders(d):
    try:
        with os.scandir(d) as f: return sorted(e.name for e in f if e.is_dir(follow_symlinks=False) and not e.name.startswith('.'))
    except OSError: return []
def matching(d,parts,seen):
    if (d,*parts) in seen or len(seen)>20000: return
    seen.add((d,*parts))
    if not parts: yield d; return
    g,rest=parts[0],parts[1:]
    if g=='**':
        yield from matching(d,rest,seen)
        for n in folders(d): yield from matching(d+'/'+n,parts,seen)
    elif re.search(r'[*?\[]',g):
        for n in folders(d):
            if fnmatch.fnmatchcase(n,g): yield from matching(d+'/'+n,rest,seen)
    elif os.path.isdir(d+'/'+g) and not os.path.islink(d+'/'+g): yield from matching(d+'/'+g,rest,seen)
def members(top,s,found):
    for t in s.get('workspace') if isinstance(s.get('workspace'),list) else []:
        if not isinstance(t,str) or len(t)>4096: continue
        every=list(itertools.islice(spread(t),1001)); seen=set()
        for g in every[:1000]:
            if g.startswith('/') or '..' in g.split('/'): continue
            for p in matching(top.rstrip('/'),[n for n in g.split('/') if n not in ('','.')],seen):
                if p in found or not plain(p+'/pubspec.yaml') or len(found)>999: continue
                found[p]=spec(p); members(p,found[p],found)
        if len(every)>1000 or len(seen)>20000: unclear.add(top+'/pubspec.yaml')
def needed():
    wants={}; trouble={}; own=spec(project); main={project:own}; root=project; s=own
    while s.get('resolution')=='workspace':
        up=next((p for p in list(parents(root))[1:] if plain(p+'/pubspec.yaml') and isinstance(spec(p).get('workspace'),list)),None)
        if not up: break
        root=up; s=spec(up)
    main[root]=s; members(root,s,main); members(project,own,main)
    if root!=project: wants[root]=True
    changed=set().union(*(section(s,'dependency_overrides') for s in main.values())); seen=set(); left=[(p,None) for p in main if p!=root]+[(root,None)]
    while left and len(seen)<2000:
        d,path=left.pop(0)
        if path is not None:
            at=d; linked=False
            if path.startswith('/'): at='/'
            for part in path.split('/'):
                if part in ('','.'): continue
                at=os.path.dirname(at) if part=='..' else os.path.join(at,part); linked|=os.path.islink(at)
            if linked and not within(os.path.realpath(os.path.join(d,path)),project): trouble[at]='goes through a link. In pubspec.yaml, write the path of the real folder'; continue
            if path.startswith('/') and not within(at,project): trouble[at]='is written as a full path. In pubspec.yaml, write it relative to the project, such as ../ui'; continue
            d=at
        real=true(d)
        if not real or not plain(real+'/pubspec.yaml') or real in seen: continue
        if real!=root or path is not None:
            if not within(real,project): wants[real]=False
        if not real.isprintable(): trouble[real]='has unusual characters in its name'; continue
        seen.add(real); s=main.get(real) or spec(real)
        for k in ('dependencies','dev_dependencies','dependency_overrides') if real in main else ('dependencies',):
            for n,v in section(s,k).items():
                if isinstance(v,dict) and isinstance(v.get('path'),str) and (k=='dependency_overrides' or n not in changed): left.append((real,v['path']))
    return wants,trouble,root
def approved(place):
    out={}
    try:
        with open(place,encoding='utf-8') as f: lines=f.read().split('\n')
    except FileNotFoundError: return out
    except (OSError,ValueError) as e: fail(f'could not read {place}: {e}')
    for l in lines:
        if not l.strip(): continue
        only=os.path.basename(l)=='pubspec.yaml'; p=os.path.dirname(l) if only else l
        if not l.startswith('/') or true(p)!=p or os.path.islink(p) or only and not plain(l): print(f'pubjail: WARNING: {l if l.isprintable() else ascii(l)}, which you allowed for this project, is gone or is now a link, so it is left out',file=sys.stderr); continue
        why=refused(p)
        if why: fail(f'{p} {why}, so it can\'t be opened to a build. Remove it from {place}')
        if not within(p,project): out[p]=only and out.get(p,True)
    return {p:only for p,only in out.items() if not any(q!=p and within(p,q) and not out[q] for q in out)}
def check(place,plan):
    if os.path.lexists(plan): os.remove(plan)
    wants,trouble,root=needed(); have=approved(place)
    if not wants and not trouble and not have: return
    if not project.isprintable(): fail('this project uses packages from folders outside it, and the path of the project has unusual characters, so pubjail can\'t build it')
    if true(project)!=project: fail(f'this project uses packages from folders outside it, so open it by its exact name first: cd {shlex.quote(true(project) or project)}')
    if trouble: fail(*(f'{show(p)} is a package outside your project that pubjail can\'t open: its path {why}' for p,why in sorted(trouble.items())))
    missing={p:only for p,only in wants.items() if not any(p==q and (only or not o) or within(p,q) and not o for q,o in have.items())}
    for p in missing:
        if why:=refused(p): fail(f'this project uses {show(p)}, which {why}, so it can\'t be opened to a build')
    missing={p:only for p,only in missing.items() if not any(q!=p and within(p,q) and not missing[q] for q in missing)}
    if missing:
        names=[show(p)+('/pubspec.yaml' if only else '') for p,only in sorted(missing.items())]; roots={show(p)+'/pubspec.yaml' for p,only in missing.items() if only}
        fail('this project uses packages from folders outside it that you have not allowed yet:',*('  '+n+('  (the pub workspace: only its pubspec files)' if n in roots else '') for n in names),'package code can read everything in a folder you allow, except files you hide. If you know these folders, run this here and build again:','  pubjail allow-folder '+' '.join(map(shlex.quote,names)))
    if have:
        with open(plan,'w') as f: json.dump([[p,only,*number(p)] for p,only in sorted(have.items())],f)
    print('\n'.join([root if any(within(root,p) for p in have) else project,*sorted(have)]))
def allow(place,paths):
    if true(project)!=project: fail(f'open the project by its exact name first: cd {shlex.quote(true(project) or project)}')
    new=[]
    for t in paths:
        only=os.path.basename(t)=='pubspec.yaml' and plain(t); p=true(os.path.dirname(t) or '.') if only else true(t); name=t if t.isprintable() else ascii(t)
        if not p: fail(f'{name} is not a folder')
        if not p.isprintable(): fail(f'{ascii(p)} has unusual characters in its name, so it can\'t be opened to a build')
        if within(p,project): fail(f'{name} is already part of this project')
        if why:=refused(p): fail(f'{p} {why}, so it can\'t be opened to a build')
        new.append(p+'/pubspec.yaml' if only else p)
    os.makedirs(os.path.dirname(place),exist_ok=True); old=[]
    if os.path.exists(place):
        with open(place,encoding='utf-8') as f: old=[l for l in f.read().split('\n') if l.strip()]
    with open(place+'.new','w',encoding='utf-8') as f: f.writelines(l+'\n' for l in dict.fromkeys(old+new))
    os.replace(place+'.new',place)
    for p in new: print(f'pubjail: package code of this project can now read {p}'+(' and the other pubspec files next to it' if p.endswith('/pubspec.yaml') and plain(p) else ''))
    print(f'pubjail: to undo this, remove the line from {place} and run pubjail clean')
def exact(p): return ''.join(c if c.isalnum() and c.isascii() or c in '/_-' or ord(c)>127 else '.' if c in '"\\^]' else f'[{c}]' for c in p)
def kept(tops):
    found={os.path.join(t,'build'):0 for t in tops}; skip=[re.compile(FIXED+'$')]
    def fail(e): raise e
    for t in tops:
        for d,ds,fs in os.walk(t,onerror=fail):
            if {'pubspec.yaml','build.gradle','build.gradle.kts'}&set(fs): found[os.path.join(d,'build')]=0
            ds[:]=[n for n in ds if n!='.git' and os.path.join(d,n) not in found and not skip[0].search('/'+os.path.relpath(os.path.join(d,n),t)) and not os.path.islink(os.path.join(d,n))]
    return list(found)
def tools(flutter):
    try:
        with open(os.path.join(flutter,'packages/flutter_tools/.dart_tool/package_config.json'),encoding='utf-8') as f: roots=[p['rootUri'] for p in json.load(f)['packages']]
    except (OSError,ValueError,KeyError,TypeError): return []
    found={os.path.join(os.path.realpath(urllib.parse.unquote(r[7:])),'pubspec.yaml') for r in roots if isinstance(r,str) and r.startswith('file:///')}
    return sorted(p for p in found if os.path.isfile(p) and not os.path.islink(p) and not os.access(p,os.X_OK))
def rules(base,hidden,plan,flutter=None):
    q=lambda p:'"'+os.path.normpath(p).replace('\\','\\\\').replace('"','\\"')+'"'
    with open(base,encoding='utf-8') as f: out=[f.read()]
    with open(hidden) as f: names=json.load(f)
    folders=[]; out+=[f'(allow file-test-existence (literal {q(p)}))\n' for p in tools(flutter)]
    if os.path.exists(plan):
        with open(plan) as f: folders=json.load(f)
    closed=[]
    for p,only,*_ in folders:
        if only: out+=[f'(allow file-test-existence (path-ancestors {q(p+"/"+n)}))\n(allow file-test-existence file-read* (literal {q(p+"/"+n)}))\n' for n in FILES]
        else: out.append(f'(allow file-test-existence (path-ancestors {q(p)}))\n(allow file-test-existence file-read* process-exec (subpath {q(p)}))\n'); closed.append(f'(deny file-write* file-link (with no-report) (subpath {q(p)}))\n(deny file-test-existence file-read* process-exec* (with no-report) (regex #"^{exact(p)}/(.*/)?[.]git/"))\n(deny file-test-existence file-read-data file-read-xattr (with no-report) (regex #"^{exact(p)}/(.*/)?[.]git$"))\n')
    out+=closed
    if any(not only and project.startswith(p+'/') for p,only,*_ in folders): out.append(f'(allow file-test-existence file-read* (regex #"^{exact(project)}/(.*/)?[.]git(/|$)"))\n')
    out+=[f'(deny file-test-existence file-read* process-exec* (with no-report) (subpath {q(os.path.join(project,n))}))\n' for n in names]
    if names:
        tops=[project]+[p for p,only,*_ in folders if not only]; old='(deny file-test-existence file-read-data file-read-xattr process-exec* (with no-report) '
        out+=[f'{old}(regex #"^{exact(t)}(/.*)?{FIXED}(/|$)"))\n' for t in tops]+[f'{old}(subpath {q(p)}))\n' for p in kept(tops)]
    print(''.join(out))
mode,project,base,*rest=sys.argv[1:]
if mode=='check': check(*rest)
elif mode=='allow': allow(rest[0],rest[1:])
elif mode=='rules': rules(*rest)
elif mode=='allowed': print(json.dumps(sorted(approved(*rest).items())))
elif mode=='unclear':
    needed()
    if unclear: print('pubjail: could not check these files for packages outside your project: '+', '.join(sorted(map(show,unclear))[:5])+'. If they name one, allow its folder: pubjail allow-folder <path>',file=sys.stderr)
