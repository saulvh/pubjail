import errno,fcntl,json,os,re,stat,sys,urllib.parse
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import hiding
from boxes import fold,gone
PRIVATE=('.git','.ssh','.aws'); COPIES=('build','.dart_tool','android/.gradle','android/app/.cxx','ios/Pods'); KEPT=('package_config.json','package_graph.json','version')
ODD=re.compile('[\x00-\x1f\x7f-\x9f\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069\ud800-\udfff\\\\]|//|/\\.\\.?(/|$)')
def real(path):
    path=os.path.realpath(path); rest=''
    while path!='/':
        try: fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|getattr(os,'O_EVTONLY',0x8000))
        except OSError: rest='/'+os.path.basename(path)+rest; path=os.path.dirname(path); continue
        try: return os.fsdecode(fcntl.fcntl(fd,50,bytes(1024)).split(b'\0')[0])+rest
        finally: os.close(fd)
    return rest or '/'
def named(uri):
    if not isinstance(uri,str) or len(uri)>4096 or not uri.startswith('file:///') or re.search(r'[\x00-\x20?#\\\x7f]',uri): return None
    try: path=urllib.parse.unquote(uri[7:],errors='strict')
    except UnicodeDecodeError: return None
    return None if ODD.search(path) else path
def local(uri): path=named(uri); return path and real(path)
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
    def __init__(self,roots,dart,home,base,cache):
        self.home=home; self.base=base; self.roots=sorted(set(roots)); self.missing=[]; self.rules=[]; self.links=set(); self.copies=[]; self.kept=[]; self.unclear=None; self.named={}
        self.bad=next((r for r in self.roots if not self.safe(r)),None)
        if self.bad: return
        flutter=os.path.dirname(os.path.dirname(os.path.dirname(dart))); self.dart=dart
        self.flutter=flutter if os.path.isdir(flutter+'/packages/flutter') else dart
        self.tools=[cache+'/hosted',cache+'/git',self.flutter,dart]; self.folders=list(self.roots)
        self.dependencies(); self.hide()
    def reach(self,uri): return self.trace(uri)[0]
    def trace(self,uri):
        path=shown=named(uri); no=None,None
        if not path: return no
        todo=path.split('/'); at=''; links=0; crossed=False; places=self.folders+self.tools; own=[fold(p) for p in places]
        while todo:
            part=todo.pop(0)
            if part in ('','.'): continue
            if part=='..': at=os.path.dirname(at).rstrip('/'); continue
            try: link=os.readlink(at+'/'+part)
            except OSError as e:
                if e.errno not in (errno.EINVAL,errno.ENOENT): return no
                at+='/'+part
                if not inside(at,places) and inside(fold(real(at)),[fold(self.base)]): return no
                continue
            links+=1; crossed=crossed or inside(fold(real(at or '/')),own); todo=link.split('/')+todo; at='' if link.startswith('/') else at
            if links>40: return no
        path=real(at or '/'); shown=path if crossed else shown; return (path,shown) if inside(path,places) and not inside(fold(path),[fold(self.base)]) and not ODD.search(shown) else no
    def patterns(self,d):
        path=d+'/.pubjailhide'
        if gone(path): return []
        try:
            with open(path,encoding='utf-8',errors='replace') as f: text=f.read((1<<20)+1)
        except OSError: text=None
        if text is None or len(text)>1<<20: self.unclear=self.unclear or path; return []
        return [p for l in text.splitlines() if not l.strip().startswith('#') and (p:=l.strip().strip('/'))]
    def walk(self,folder):
        def stuck(e):
            if isinstance(e,FileNotFoundError): return
            if e.filename==folder: self.unclear=self.unclear or folder
            else: self.links.add(e.filename)
        return os.walk(folder,onerror=stuck)
    def safe(self,place): return place!='/' and os.path.isdir(place) and not inside(self.home,[place]) and not inside(self.base,[place]) and not inside(place,[self.base])
    def allowed(self):
        listed=[l.strip() for l in hiding.lines(self.base+'/editor-folders.txt') if l.strip() and not l.strip().startswith('#')]
        return [p for p in (real(os.path.expanduser(l)) for l in listed if l.startswith(('/','~/'))) if self.safe(p)]
    def configs(self):
        for root in self.roots:
            d=os.path.dirname(root)
            if not os.path.exists(root+'/.dart_tool/package_config.json'):
                while d not in ('/',self.home):
                    if os.path.exists(d+'/.dart_tool/package_config.json'): self.want(d); yield d+'/.dart_tool/package_config.json'; break
                    d=os.path.dirname(d)
            for d,ds,_ in os.walk(root):
                if '.dart_tool' in map(fold,ds): yield d+'/.dart_tool/package_config.json'
                ds[:]=[n for n in ds if n not in ('.git','.dart_tool','build','node_modules','Pods','.symlinks','ephemeral')]
    def want(self,place):
        if inside(place,self.folders+self.tools): return
        if self.safe(place) and inside(place,self.allowed()): self.folders.append(place)
        elif place not in self.missing: self.missing.append(place)
    def dependencies(self):
        for config in list(self.configs()):
            try: places=[local(u) for u,_ in self.packages(config).values()]
            except (OSError,ValueError,KeyError,TypeError,AttributeError): continue
            for p in places:
                if p and os.path.isdir(p): self.want(p)
    def packages(self,config):
        when=os.stat(config).st_mtime_ns
        if self.named.get(config,(None,))[0]!=when:
            with open(config) as f: listed=json.load(f)['packages']
            base='file://'+urllib.parse.quote(os.path.dirname(config))+'/'; self.named[config]=when,{p['name']:(urllib.parse.urljoin(base,p['rootUri']),p.get('packageUri','')) for p in listed}
        return self.named[config][1]
    def imports(self,path,uri):
        if re.fullmatch('dart:[a-z][a-z_]{0,40}',uri): return True
        root=next((r for r in self.roots if inside(path,[r])),None); package=uri.startswith('package:'); parts=uri[8 if package else 0:].split('/')
        if not root or not uri.endswith('.dart') or ':' in ''.join(parts) or '' in parts or '.' in parts or package and ('..' in parts or len(parts)<2): return False
        place=os.path.normpath(os.path.dirname(path)+'/'+uri)
        if package:
            d=os.path.dirname(path)
            while not os.path.exists(d+'/.dart_tool/package_config.json'):
                if d in ('/',self.home): return False
                d=os.path.dirname(d)
            try: base,inner=self.packages(d+'/.dart_tool/package_config.json')[parts[0]]; place=os.path.normpath('/'.join([named(base.rstrip('/')),inner,*parts[1:]]))
            except (OSError,ValueError,KeyError,TypeError,AttributeError): return False
        place=self.reach('file://'+urllib.parse.quote(place)); return bool(place) and place.endswith('.dart') and os.path.isfile(place) and not self.hides(place) and (package or inside(place,[root]))
    def hide(self):
        own=[]
        for folder in self.folders:
            self.rules+=[rule(folder,p) for p in (*PRIVATE,*hiding.SECRET)]; d=os.path.dirname(folder); own.append(folder)
            while d not in ('/',self.home): own.append(d); d=os.path.dirname(d)
        for tool in self.tools: self.rules+=[rule(tool,p) for p in (*PRIVATE,*hiding.SECRET)]
        self.rules.append('^'+letters(self.tools[1],True)+'/cache(/|$)')
        found=[]; packs=set(self.folders)
        for folder in self.folders:
            for d,ds,fs in self.walk(folder):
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
            for d,ds,fs in self.walk(folder):
                for n in ds+fs:
                    p=os.path.join(d,n)
                    if (names.fullmatch(n) or names.fullmatch(fold(n)) or paths and paths.search(fold(p))) and self.test.search(fold(p)):
                        found.append(p)
                        if not self.test.search(p): self.links.add(p)
                        if os.path.islink(p): self.links.add(real(p)); found.append(real(p))
                ds[:]=[n for n in ds if n not in PRIVATE]
        twice={n for p in found for f in hiding.files(p) if (n:=number(f)) and n!='unclear'}
        if twice: self.links|={f for folder in self.folders for f in hiding.files(folder) if number(f) in {*twice,'unclear'}}
        self.links={p for p in self.links if inside(p,self.folders) and p not in self.folders}
    def hides(self,path): return bool(self.test.search(fold(path))) or inside(path,self.links) or path not in self.kept and bool(self.built.search(fold(path)))
    def text(self):
        quote=lambda p:'"'+p.replace('\\','\\\\').replace('"','\\"')+'"'
        out=[f'(allow file-read* (subpath {quote(p)}))' for p in self.folders+self.tools]
        out+=[f'(deny file-read-data file-link (with no-report) (regex #"{p}"))' for p in self.copies]+[f'(allow file-read-data (literal {quote(p)}))' for p in self.kept]
        out+=[f'(deny file-read-data file-link (with no-report) (regex #"{r}"))' for r in self.rules]
        out+=[f'(deny file-read-data file-link (with no-report) (subpath {quote(p)}))' for p in sorted(self.links)]
        return '\n'.join(out)+'\n'
