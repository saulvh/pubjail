import errno,fcntl,json,os,re,stat,sys,unicodedata,urllib.parse
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import hiding
from boxes import fold,gone
PRIVATE=('.git','.ssh','.aws'); COPIES=('build','.dart_tool','android/.gradle','android/app/.cxx','ios/Pods'); KEPT=('package_config.json','package_graph.json','version')
ODD=re.compile('[\x00-\x1f\x7f-\x9f\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069\ud800-\udfff\\\\]|//|/\\.\\.?(/|$)')
CLOSED=('/.vol','/dev','/System/Volumes'); LOOK=0x40000000|os.O_DIRECTORY|os.O_CLOEXEC; LIST=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
def number_of(s): return s.st_dev,s.st_ino
def where(fd): return os.fsdecode(fcntl.fcntl(fd,50,bytes(1024)).split(b'\0')[0])
def plain(path): return type(path) is str and path.startswith('/') and len(path)>1 and not ODD.search(path) and not path.endswith('/')
def follow(path,closed=()):
    if not plain(path): raise OSError(errno.EINVAL,'an unclear path')
    todo=path.split('/')[1:]; links=0; shut=[fold(p) for p in (*CLOSED,*closed)]; at=os.open('/',LOOK)
    try:
        while todo:
            part=todo.pop(0)
            if part in ('','.'): continue
            if part!='..' and stat.S_ISLNK(os.stat(part,dir_fd=at,follow_symlinks=False).st_mode):
                links+=1; text=os.readlink(part,dir_fd=at); todo=text.split('/')+todo
                if links>40: raise OSError(errno.ELOOP,'too many links')
                if not text.startswith('/'): continue
                new=os.open('/',LOOK)
            else: new=os.open(part,LOOK|(0 if part=='..' else os.O_NOFOLLOW),dir_fd=at)
            os.close(at); at=new
            if inside(fold(where(at)),shut): raise OSError(errno.EACCES,'a closed place')
        return where(at),number_of(os.fstat(at))
    finally: os.close(at)
def real(path):
    try: return follow(path)[0]
    except (OSError,ValueError): return None
def named(uri):
    if not isinstance(uri,str) or len(uri)>4096 or not uri.startswith('file:///') or re.search(r'[\x00-\x20?#\\\x7f]',uri): return None
    try: path=urllib.parse.unquote(uri[7:],errors='strict')
    except UnicodeDecodeError: return None
    return None if ODD.search(path) else path
def address(path): return 'file://'+urllib.parse.quote(path)
class Found:
    def __init__(self,shown,path,rest,own,number,file): self.shown=shown; self.path=path; self.rest=rest; self.own=own; self.number=number; self.file=file
def inside(path,places): return any(path==p or path.startswith(p.rstrip('/')+'/') for p in places)
def letters(text,fold):
    out=''
    for c in text:
        if c.isascii() and c.isalpha(): out+=f'[{c.lower()}{c.upper()}]' if fold else c
        elif c.isascii() and c.isdigit() or c in '/_-': out+=c
        elif ord(c)<128 and c.isprintable() and c!='"': out+='\\'+c
        else: out+='.+'
    return out
def shape(pattern):
    out=''; i=0
    while i<len(pattern):
        c=pattern[i]; i+=1
        if c=='*': out+='.*'
        elif c=='?': out+='.+'
        elif c=='[':
            j=i+(pattern[i:i+1]=='!'); j+=pattern[j:j+1]==']'; end=pattern.find(']',j)
            if end<0: out+='\\['
            else: out+='.+'; i=end+1
        else: out+=letters(c,True)
    return out
def rule(folder,pattern): return '^'+letters(folder.rstrip('/'),True)+('/' if '/' in pattern else '/(.*/)?')+shape(pattern)+'(/|$)'
def number(p):
    try: s=os.lstat(p)
    except FileNotFoundError: return None
    except OSError: return 'unclear'
    return (s.st_dev,s.st_ino) if stat.S_ISREG(s.st_mode) and s.st_nlink>1 else None
class Access:
    def __init__(self,names,dart,home,base,cache):
        self.home=home; self.base=base; self.cache=cache; self.places={}; self.missing=[]; self.rules=[]; self.links=set(); self.closed=set(); self.copies=[]; self.kept=[]; self.unclear=None; self.named={}; self.read={}
        self.names=sorted(set(names)); self.bad=not all([self.settle(n,True) for n in self.names]); self.roots=sorted({p for p,_,_ in self.places.values()})
        if self.bad: return
        flutter=os.path.dirname(os.path.dirname(os.path.dirname(dart))); self.dart=dart
        self.flutter=flutter if os.path.isdir(flutter+'/packages/flutter') else dart
        self.tools=[*([cache+'/hosted',cache+'/git'] if cache else []),self.flutter,dart]; self.folders=list(self.roots); self.settle(self.flutter); self.settle(dart)
        self.dependencies(); self.hide()
    def settle(self,name,own=False):
        try: path,number=follow(name,[self.base])
        except (OSError,ValueError): return None
        if not self.safe(path): return None
        self.places[name]=path,number,own or self.places.get(name,(0,0,False))[2]; return path
    def place(self,name):
        at=name; best=None
        while len(at)>1:
            if at in self.places:
                if self.places[at][2]: return at
                best=best or at
            at=os.path.dirname(at)
        return best
    def walk(self,uri,new=False):
        name=named(uri); start=name and (self.place(name) or self.refresh() and self.place(name))
        if not start: return None
        path,number,own=self.places[start]; parts=name[len(start):].split('/')[1:]; at=None; file=False; full=path+name[len(start):]
        if inside(fold(full),[fold(p) for p in (*CLOSED,self.base)]): return None
        if name[len(start):] and not all(p and p not in ('.','..') and p==unicodedata.normalize('NFC',p) for p in parts): return None
        try:
            at=os.open(start,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC); found=number_of(os.fstat(at))
            if found!=number: return None
            for i,part in enumerate(parts):
                last=i==len(parts)-1
                if part not in os.listdir(at):
                    if not last or not new: return None
                    try: os.stat(part,dir_fd=at,follow_symlinks=False); return None
                    except FileNotFoundError: found=None; break
                s=os.stat(part,dir_fd=at,follow_symlinks=False); found=number_of(s); file=stat.S_ISREG(s.st_mode)
                if s.st_dev!=number[0] or not file and not stat.S_ISDIR(s.st_mode) or file and not last: return None
                if not file:
                    below=os.open(part,LIST,dir_fd=at); os.close(at); at=below
                    if number_of(os.fstat(at))!=found or where(at)!='/'.join([path,*parts[:i+1]]): return None
            return Found(name,full,parts,own,found,file)
        except (OSError,ValueError): return None
        finally:
            if at is not None: os.close(at)
    def text_of(self,found):
        try:
            with open(os.open(found.path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC),encoding='utf-8-sig',newline='') as f: return f.read(1<<24) if number_of(os.fstat(f.fileno()))==found.number else None
        except (OSError,UnicodeDecodeError): return None
    def patterns(self,d):
        path=d+'/.pubjailhide'
        if gone(path): return []
        try:
            with open(path,encoding='utf-8-sig',errors='replace') as f: text=f.read((1<<20)+1)
        except OSError: text=None
        if text is None or len(text)>1<<20: self.unclear=self.unclear or path; return []
        return [p for l in text.splitlines() if not l.strip().startswith('#') and (p:=l.strip().strip('/'))]
    def tour(self,folder):
        def stuck(e):
            if isinstance(e,FileNotFoundError): return
            if e.filename==folder: self.unclear=self.unclear or folder
            else: self.links.add(e.filename)
        return os.walk(folder,onerror=stuck)
    def ends(self,link):
        q=os.path.realpath(link)
        if gone(q): return set()
        try: d=follow(os.path.dirname(q))[0] if os.path.dirname(q)!='/' else ''; return {d+'/'+n for n in os.listdir(d or '/') if fold(n)==fold(os.path.basename(q))}
        except (OSError,ValueError): self.unclear=self.unclear or link; return set()
    def safe(self,place): return place!='/' and os.path.isdir(place) and not inside(self.home,[place]) and not inside(self.base,[place]) and not inside(place,[self.base])
    def allowed(self):
        listed=[l.strip() for l in hiding.lines(self.base+'/editor-folders.txt') if l.strip() and not l.strip().startswith('#')]
        return [p for p in (real(os.path.expanduser(l).rstrip('/')) for l in listed if l.startswith(('/','~/'))) if p and self.safe(p)]
    def configs(self):
        for root in self.names:
            d=os.path.dirname(root); yield root+'/.dart_tool/package_config.json'
            if not os.path.exists(root+'/.dart_tool/package_config.json'):
                while d!='/' and real(d) not in (None,self.home):
                    if os.path.exists(d+'/.dart_tool/package_config.json'): self.want(d); yield d+'/.dart_tool/package_config.json'; break
                    d=os.path.dirname(d)
            for d,ds,_ in os.walk(root):
                if '.dart_tool' in map(fold,ds): yield d+'/.dart_tool/package_config.json'
                ds[:]=[n for n in ds if n not in ('.git','.dart_tool','build','node_modules','Pods','.symlinks','ephemeral')]
    def want(self,name,late=False):
        path=real(name)
        if not path: return
        if not inside(path,self.folders+self.tools):
            if late: return
            if not self.safe(path) or not inside(path,self.allowed()): path in self.missing or self.missing.append(path); return
            self.folders.append(path)
        self.settle(name)
    def dependencies(self):
        for config in dict.fromkeys(self.configs()): self.read[config]=None; self.load(config)
    def load(self,config,late=False):
        try: when=os.stat(config).st_mtime_ns; names=[] if when==self.read[config] else [named(u.rstrip('/')) for u,_ in self.packages(config).values()]
        except (OSError,ValueError,KeyError,TypeError,AttributeError): return False
        changed=when!=self.read[config]; self.read[config]=when
        for n in names:
            if n: self.want(n,late)
        return changed
    def refresh(self): return any([self.load(c,True) for c in self.read])
    def packages(self,config):
        when=os.stat(config).st_mtime_ns
        if self.named.get(config,(None,))[0]!=when:
            with open(config) as f: listed=json.load(f)['packages']
            base='file://'+urllib.parse.quote(os.path.dirname(config))+'/'; self.named[config]=when,{p['name']:(urllib.parse.urljoin(base,p['rootUri']),p.get('packageUri','')) for p in listed}
        return self.named[config][1]
    def imports(self,path,uri):
        if re.fullmatch('dart:[a-z][a-z_]{0,40}',uri): return True
        root=self.place(path); package=uri.startswith('package:'); parts=uri[8 if package else 0:].split('/')
        if not root or not uri.endswith('.dart') or ':' in ''.join(parts) or '' in parts or '.' in parts or package and ('..' in parts or len(parts)<2): return False
        place=os.path.normpath(os.path.dirname(path)+'/'+uri)
        if package:
            d=os.path.dirname(path)
            while not os.path.exists(d+'/.dart_tool/package_config.json'):
                if d=='/' or real(d) in (None,self.home): return False
                d=os.path.dirname(d)
            try: base,inner=self.packages(d+'/.dart_tool/package_config.json')[parts[0]]; place=os.path.normpath('/'.join([named(base.rstrip('/')),inner,*parts[1:]]))
            except (OSError,ValueError,KeyError,TypeError,AttributeError): return False
        found=self.walk(address(place)); return bool(found) and found.file and found.path.endswith('.dart') and not self.hides(found.path) and (package or inside(place,[root]))
    def hide(self):
        own=[]
        for folder in self.folders:
            self.rules+=[rule(folder,p) for p in (*PRIVATE,*hiding.SECRET)]; d=os.path.dirname(folder); own.append(folder)
            while d not in ('/',self.home): own.append(d); d=os.path.dirname(d)
        for tool in self.tools: self.rules+=[rule(tool,p) for p in (*PRIVATE,*hiding.SECRET)]
        if self.cache: self.rules.append('^'+letters(self.cache,True)+'/git/cache(/|$)')
        found=[]; packs=set(self.folders)
        for folder in self.folders:
            for d,ds,fs in self.tour(folder):
                names=set(map(fold,fs))
                if '.pubjailhide' in names: own.append(d)
                if 'pubspec.yaml' in names: packs.add(d)
                ds[:]=[n for n in ds if n!='.git']
        listed=[(d,p) for d in sorted(set(own)) for p in self.patterns(d)]
        if listed: self.copies=['^'+letters(d,True)+'/'+shape(n)+'(/|$)' for d in sorted(packs) for n in COPIES]; self.kept=[f'{d}/.dart_tool/{n}' for d in sorted(packs) for n in KEPT]
        self.rules+=[rule(d,p) for d,p in listed]
        names=re.compile('|'.join(f'(?:{shape(p)})' for p in (*PRIVATE,*hiding.SECRET,*(p for _,p in listed if '/' not in p))),re.S); deep=[rule(d,p) for d,p in listed if '/' in p]
        paths=re.compile('|'.join(f'(?:{r})' for r in deep),re.S) if deep else None
        self.test=re.compile('|'.join(f'(?:{r})' for r in self.rules),re.S); self.built=re.compile('|'.join(f'(?:{r})' for r in self.copies) or '(?!)',re.S)
        for folder in self.folders:
            for d,ds,fs in self.tour(folder):
                for n in ds+fs:
                    p=os.path.join(d,n)
                    if (names.fullmatch(n) or names.fullmatch(fold(n)) or paths and paths.search(fold(p))) and self.test.search(fold(p)):
                        found.append(p)
                        if not self.test.search(p): self.links.add(p)
                        if os.path.islink(p): ends=self.ends(p); self.links|=ends; found+=ends
                ds[:]=[n for n in ds if n not in PRIVATE]
        self.closed={p for p in found if os.path.isdir(p)}
        twice={n for p in found for f in hiding.files(p) if (n:=number(f)) and n!='unclear'}
        if twice: self.links|={f for folder in self.folders for f in hiding.files(folder) if number(f) in {*twice,'unclear'}}
        self.links={p for p in self.links if inside(p,self.folders) and p not in self.folders}
    def hides(self,path): return bool(self.test.search(fold(path))) or inside(path,self.links) or path not in self.kept and bool(self.built.search(fold(path)))
    def text(self):
        quote=lambda p:'"'+p.replace('\\','\\\\').replace('"','\\"')+'"'; ends='(/|$)'
        out=[f'(allow file-test-existence (path-ancestors {quote(p)}))\n(allow file-test-existence file-read* (subpath {quote(p)}))' for p in self.folders+self.tools]
        out+=[f'(deny file-read-data file-read-xattr file-link (with no-report) (regex #"{p}"))\n(deny file-test-existence (with no-report) (regex #"{p[:-len(ends)]}/"))' for p in self.copies]+[f'(allow file-test-existence file-read-data file-read-xattr (literal {quote(p)}))' for p in self.kept]
        out+=[f'(deny file-test-existence file-read-data file-read-xattr file-link (with no-report) (regex #"{r}"))' for r in self.rules]
        out+=[f'(deny file-test-existence file-read-data file-read-xattr file-link (with no-report) (subpath {quote(p)}))' for p in sorted(self.links)]
        out+=[f'(allow file-test-existence (literal {quote(p)}))' for p in sorted(self.closed)]
        return '\n'.join(out)+'\n'
