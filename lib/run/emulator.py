import re,subprocess,sys,time
NO=('10.0.2.0/24',),('fe80::/10','fec0::/10')
LAST=4294967294
def fail(m): sys.exit('pubjail: '+''.join(c for c in m if c.isprintable()))
class Emulator:
    def __init__(self,adb,device,app): self.adb,self.device,self.app=adb,device,app
    def ask(self,*a,seconds=40):
        try: r=subprocess.run([self.adb,'-s',self.device,*a],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',timeout=seconds)
        except subprocess.TimeoutExpired: return 1,''
        return r.returncode,r.stdout.replace('\r','').strip()
    def get(self,name): return self.ask('shell','getprop',name)[1]
    def here(self):
        if self.device.startswith('emulator-'): return True
        given=[self.ask('shell','getprop',n) for n in ('ro.kernel.qemu','ro.boot.qemu','ro.hardware')]
        if any(code for code,_ in given): fail(f'could not tell whether {self.device} is an emulator, so the app was not started')
        return '1' in (given[0][1],given[1][1]) or given[2][1] in ('ranchu','goldfish')
    def uid(self):
        code,text=self.ask('shell','cmd','package','list','packages','-U',self.app); m=re.search(rf'^package:{re.escape(self.app)} uid:([\d,]+)$',text,re.M)
        if code or not m and f'package:{self.app} ' in text: fail(f'could not look for {self.app} on the emulator, so the app was not started')
        return {int(u) for u in m[1].split(',') if u} if m else set()
    def listed(self,kind):
        code,text=self.ask('shell','cmd','package','list','packages',kind,'-U'); return {int(u) for m in re.finditer(r'^package:\S+ uid:([\d,]+)$',text,re.M) for u in m[1].split(',') if u} if not code else set()
    def closed(self,uid):
        own=sorted(u for u in self.listed('-3')-self.listed('-s')-uid if 10000<=u<20000); starts=[10000,*(u+1 for u in own)]; ends=[*(u-1 for u in own),LAST]
        return [f'{a}-{b}' for a,b in zip(starts,ends) if a<=b]
    def who(self,want):
        for _ in range(40):
            if self.ask('shell','id','-u',seconds=5)==(0,want): return True
            time.sleep(.5)
        return False
    def firewall(self,uid):
        ports=sorted({5555,*(int(p) for n in ('service.adb.tcp.port','persist.adb.tcp.port') if (p:=self.get(n)).isdigit() and 0<int(p)<65536)})
        apps=self.closed(uid)
        for tool,places in zip(('iptables','ip6tables'),NO):
            for u in ('1000-1999',*apps):
                for r in [(*(('-p','tcp') if u=='1000-1999' else ()),'-d',p) for p in places]+[('-p','tcp','--dport',str(p)) for p in ports]:
                    rule=('OUTPUT','-m','owner','--uid-owner',u,*r,'-j','REJECT')
                    if self.ask('shell',tool,'-w','-C',*rule)[0]: self.ask('shell',tool,'-w','-I',*rule)
                    if self.ask('shell',tool,'-w','-C',*rule)[0]: return False
        return True
    def guard(self,quiet=False):
        uid=self.uid()
        if not uid or min(uid)<10000: fail(f'could not find {self.app} on the emulator')
        if self.get('ro.debuggable')=='1':
            root=self.ask('shell','id','-u')[1]=='0'
            try: done=(root or not self.ask('root')[0] and self.who('0')) and self.firewall(uid)
            finally: back=root or not self.ask('unroot')[0] and self.who('2000')
            if done and back: return
        elif self.get('ro.adb.secure')=='1':
            self.ask('shell','cmd','connectivity','set-chain3-enabled','true'); self.ask('shell','cmd','connectivity','set-package-networking-enabled','false',self.app)
            if self.ask('shell','cmd','connectivity','get-chain3-enabled')[1]=='chain:enabled' and self.ask('shell','cmd','connectivity','get-package-networking-enabled',self.app)[1]==f'{self.app}:deny':
                if not quiet: print('pubjail: the app runs without internet on this emulator, because its Google Play image has no other way to keep the app away from programs on your computer. For internet, use an emulator with a "Google APIs" image, or a phone',file=sys.stderr)
                return
        fail('could not keep the app on this emulator away from programs on your computer, so it was not started. Use a newer emulator with a "Google APIs" image, or a phone')
if __name__=='__main__':
    step,*rest=sys.argv[1:]; e=Emulator(*rest)
    if e.here():
        if step=='after': e.guard()
        elif e.uid(): e.ask('shell','am','force-stop',e.app); e.guard(True)
