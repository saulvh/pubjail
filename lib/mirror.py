import hashlib,http.client,os,random,re,ssl,tempfile,threading,time
from urllib.parse import urlsplit
NAME='mirror.pubjail.invalid'
SOURCES={'repo.maven.apache.org':'/maven2/','dl.google.com':'/dl/android/maven2/','maven.google.com':'/','plugins.gradle.org':'/m2/','storage.googleapis.com':'/download.flutter.io/','services.gradle.org':'/distributions/'}
REDIRECTS={'repo.maven.apache.org','dl.google.com','maven.google.com','plugins.gradle.org','plugins-artifacts.gradle.org','storage.googleapis.com','downloads.gradle.org','github.com','release-assets.githubusercontent.com'}
KEEP=('.jar','.aar','.pom','.module','.klib','.zip')
MAX_FILE=1<<30
MAX_STORE=10<<30
WAITS=(1,2,4,7,10)
PATH=re.compile(r'/(?:[A-Za-z0-9._+~@=/-]|%2[Bb])+')
class Mirror:
    def __init__(self,store,allowed,log,connect=None):
        self.store=store; self.allowed=allowed; self.log=log
        self.context=ssl.create_default_context()
        self.connect=connect or (lambda h:http.client.HTTPSConnection(h,timeout=60,context=self.context))
        self.lock=threading.Lock(); self.idle={}
        os.makedirs(store,exist_ok=True)
        self.used=0
        for n in os.listdir(store):
            p=os.path.join(store,n)
            if n.endswith('.partial'): os.remove(p)
            else: self.used+=os.path.getsize(p)
    def target(self,url):
        u=urlsplit(url)
        if u.scheme!='http' or u.netloc!=NAME or u.query or u.fragment: return None
        host,_,path=u.path[1:].partition('/'); path='/'+path
        if host not in SOURCES or not self.allowed(host): return None
        if not path.startswith(SOURCES[host]) or not PATH.fullmatch(path): return None
        if any(s in ('','.','..') for s in path[1:].split('/')[:-1]) or path.endswith(('/','/.','/..')): return None
        return host,path
    def request(self,method,host,path):
        with self.lock: pool=self.idle.setdefault(host,[]); c=pool.pop() if pool else None
        for attempt in range(3):
            c=c or self.connect(host)
            try:
                c.request(method,path,headers={'User-Agent':'pubjail','Accept-Encoding':'identity'}); return c,c.getresponse()
            except (OSError,http.client.HTTPException):
                c.close(); c=None
                if attempt==2: raise
    def release(self,host,c,r):
        if r.isclosed() and not r.will_close:
            with self.lock: self.idle.setdefault(host,[]).append(c)
        else: c.close()
    def fetch(self,method,host,path):
        for _ in range(6):
            c,r=self.request(method,host,path)
            if r.status not in (301,302,303,307,308): return host,c,r
            u=urlsplit(r.getheader('Location','')); r.read(); self.release(host,c,r)
            if u.netloc:
                if u.scheme!='https' or u.netloc not in REDIRECTS or not self.allowed(u.netloc): raise OSError('redirect refused')
                host=u.netloc
            path=u.path+('?'+u.query if u.query else '')
        raise OSError('too many redirects')
    def patient(self,method,host,path):
        for wait in WAITS:
            final,c,r=self.fetch(method,host,path)
            if r.status not in (429,503): return final,c,r
            r.read(); self.release(final,c,r); self.log.write(f'BUSY {r.status} {host}{path}\n'); time.sleep(wait*random.uniform(.7,1))
        return self.fetch(method,host,path)
    def serve(self,s,method,url):
        t=self.target(url)
        if not t or method not in ('GET','HEAD'): return False
        host,path=t
        keep=path.endswith(KEEP) and 'SNAPSHOT' not in path
        name=os.path.join(self.store,hashlib.sha256((host+path).encode()).hexdigest())
        def head(status,length): s.sendall(f'HTTP/1.1 {status} X\r\nContent-Length: {length}\r\nConnection: close\r\n\r\n'.encode())
        if keep and os.path.exists(name):
            with open(name,'rb') as f:
                head(200,os.fstat(f.fileno()).st_size)
                if method=='GET': s.sendfile(f)
            self.log.write(f'SHARED {host}{path}\n'); return True
        try: final,c,r=self.patient(method,host,path)
        except (OSError,http.client.HTTPException) as e:
            self.log.write(f'ERR {host}{path} {e}\n'); head(502,0); return True
        self.log.write(f'FETCH {r.status} {host}{path}\n')
        size=r.getheader('Content-Length')
        if method=='HEAD' or r.status!=200:
            r.read(); self.release(final,c,r); head(r.status,size if method=='HEAD' and size else 0); return True
        fd,partial=tempfile.mkstemp(suffix='.partial',dir=self.store)
        try:
            with os.fdopen(fd,'w+b') as f:
                n=0; live=size is not None
                if live: head(200,int(size))
                while b:=r.read(1<<16):
                    n+=len(b)
                    if n>MAX_FILE: raise OSError('file too large')
                    f.write(b)
                    if live: s.sendall(b)
                if live and n!=int(size): raise OSError('download was cut short')
                self.release(final,c,r)
                if not live: f.flush(); f.seek(0); head(200,n); s.sendfile(f)
            with self.lock:
                room=self.used+n<=MAX_STORE
                if keep and room: self.used+=n
            if keep and room: os.replace(partial,name)
        except (OSError,http.client.HTTPException) as e:
            c.close(); self.log.write(f'ERR {host}{path} {e}\n')
        finally:
            if os.path.exists(partial): os.remove(partial)
        return True
