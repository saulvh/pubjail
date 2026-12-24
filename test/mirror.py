import http.client,io,os,socket,sys,tempfile,threading
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','lib'))
from mirror import Mirror
import mirror
BASE='http://mirror.pubjail.invalid/repo.maven.apache.org/maven2/'
WEB={}; CALLS=[]
class Reply(io.BytesIO):
    def __init__(self,status,body,headers): super().__init__(body); self.status=status; self.headers=headers; self.will_close=True
    def getheader(self,name,default=None): return self.headers.get(name,default)
    def isclosed(self): return True
class Web:
    def __init__(self,host): self.host=host
    def request(self,method,path,headers): self.key=self.host+path; CALLS.append(self.key)
    def getresponse(self): s,b,h=WEB.get(self.key,(404,b'',{})); return Reply(s,b,{'Content-Length':str(len(b)),**h})
    def close(self): pass
failed=0
def check(name,want,got):
    global failed
    if want==got: print('ok   ',name)
    else: failed=1; print('FAIL ',name,'(expected',want,'got',got,')')
def ask(m,url,method='GET'):
    a,b=socket.socketpair(); out=[]
    t=threading.Thread(target=lambda:out.append(m.serve(a,method,url)) or a.close()); t.start()
    data=b''
    while d:=b.recv(65536): data+=d
    t.join(); b.close()
    if not out[0]: return None,b''
    head,_,body=data.partition(b'\r\n\r\n')
    return int(head.split()[1]),body
with tempfile.TemporaryDirectory() as store, open(os.devnull,'w') as log:
    blocked=set()
    m=Mirror(store,lambda h:h not in blocked,log,Web)
    WEB['repo.maven.apache.org/maven2/a/a.jar']=(200,b'real',{})
    check('shared downloads: first request is fetched',(200,b'real'),ask(m,BASE+'a/a.jar'))
    WEB['repo.maven.apache.org/maven2/a/a.jar']=(200,b'other',{}); n=len(CALLS)
    check('shared downloads: second request is reused',(200,b'real'),ask(m,BASE+'a/a.jar'))
    check('shared downloads: reuse makes no request',n,len(CALLS))
    WEB['repo.maven.apache.org/maven2/a/maven-metadata.xml']=(200,b'1',{}); ask(m,BASE+'a/maven-metadata.xml')
    WEB['repo.maven.apache.org/maven2/a/maven-metadata.xml']=(200,b'2',{})
    check('shared downloads: version lists are always fresh',b'2',ask(m,BASE+'a/maven-metadata.xml')[1])
    WEB['repo.maven.apache.org/maven2/a/short.jar']=(200,b'half',{'Content-Length':'9'}); n=len(os.listdir(store)); ask(m,BASE+'a/short.jar')
    check('shared downloads: a cut-off file is not kept',n,len(os.listdir(store)))
    ask(m,BASE+'a/missing.jar'); check('shared downloads: an error is not kept',n,len(os.listdir(store)))
    for name,url in {'another server':'http://mirror.pubjail.invalid/github.com/a/a.jar','another name':'http://example.com/maven2/a.jar','a path outside the package folder':'http://mirror.pubjail.invalid/repo.maven.apache.org/other/a.jar','dots in a path':BASE+'../a.jar','encoded dots':BASE+'%2e%2e/a.jar','a query':BASE+'a.jar?x=1','a line break':BASE+'a\r\nX: y.jar'}.items():
        check('shared downloads: '+name+' is refused',(None,b''),ask(m,url))
    check('shared downloads: uploads are refused',(None,b''),ask(m,BASE+'a/a.jar','PUT'))
    WEB['repo.maven.apache.org/maven2/a/move.jar']=(302,b'',{'Location':'https://evil.example/a.jar'}); WEB['evil.example/a.jar']=(200,b'evil',{})
    check('shared downloads: a redirect to an unlisted server is refused',502,ask(m,BASE+'a/move.jar')[0])
    WEB['repo.maven.apache.org/maven2/a/plain.jar']=(302,b'',{'Location':'http://github.com/a.jar'})
    check('shared downloads: a redirect to plain HTTP is refused',502,ask(m,BASE+'a/plain.jar')[0])
    class Busy(Web):
        def getresponse(self):
            r=super().getresponse(); return Reply(429,b'wait',{'Content-Length':'4'}) if CALLS.count(self.key)<3 else r
    mirror.WAITS=(0,0,0); m.connect=Busy; WEB['repo.maven.apache.org/maven2/a/busy.jar']=(200,b'late',{})
    check('shared downloads: a busy site is asked again',(200,b'late'),ask(m,BASE+'a/busy.jar')); m.connect=Web
    WEB['repo.maven.apache.org/maven2/a/closed.jar']=(429,b'',{}); check('shared downloads: a site that stays busy ends in an error',(429,4),(ask(m,BASE+'a/closed.jar')[0],CALLS.count('repo.maven.apache.org/maven2/a/closed.jar')))
    mirror.MAX_STORE=m.used; WEB['repo.maven.apache.org/maven2/a/full.jar']=(200,b'x',{}); n=len(os.listdir(store))
    check('shared downloads: a full store still serves files',(200,b'x'),ask(m,BASE+'a/full.jar'))
    check('shared downloads: a full store keeps nothing more',n,len(os.listdir(store)))
    blocked.add('repo.maven.apache.org'); check('shared downloads: a site removed from the list is refused',(None,b''),ask(m,BASE+'a/a.jar'))
sys.exit(failed)
