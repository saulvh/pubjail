import ipaddress,re,subprocess,sys,time
NO=('10.0.2.0/24',),('fe80::/10','fec0::/10')
SYSTEM,APPS='1000-1999','10000-4294967294'
def fail(m): sys.exit('pubjail: '+''.join(c for c in m if c.isprintable()))
def warn(m): print('pubjail: '+m,file=sys.stderr,flush=True)
def own():
    text=''
    for c in (['/sbin/ifconfig','-a'],['ip','addr']):
        try: text=subprocess.run(c,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=20).stdout
        except (OSError,subprocess.TimeoutExpired): continue
        if text: break
    else: fail("could not read this computer's network addresses, so the app was not started")
    found=[ipaddress.ip_address(a) for a in re.findall(r'\binet6? ([0-9A-Fa-f.:]+)',text)]; found=[a for a in found if not a.is_loopback and not a.is_link_local]
    return sorted({str(a) for a in found if a.version==4}),sorted({str(ipaddress.ip_network((a,64),strict=False)) for a in found if a.version==6})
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
    def who(self,want):
        for _ in range(40):
            if self.ask('shell','id','-u',seconds=5)==(0,want): return True
            time.sleep(.5)
        return False
    def firewall(self):
        ports=sorted({5555,*(int(p) for n in ('service.adb.tcp.port','persist.adb.tcp.port') if (p:=self.get(n)).isdigit() and 0<int(p)<65536)}); mine=own()
        for tool,places,near,here in zip(('iptables','ip6tables'),NO,(('10.0.2.2','67'),('fec0::/10','53')),mine):
            both=[('-d',p) for p in here]+[('-p','tcp','--dport',str(p)) for p in ports]
            for u,rules in ((APPS,[('-d',p) for p in places]+both),(SYSTEM,[('-p','tcp','-d',p) for p in places]+[('-p','udp','-d',near[0],'!','--dport',near[1])]+both)):
                for r in rules:
                    rule=('OUTPUT','-m','owner','--uid-owner',u,*r,'-j','REJECT')
                    if self.ask('shell',tool,'-w','-C',*rule)[0]: self.ask('shell',tool,'-w','-I',*rule)
                    if self.ask('shell',tool,'-w','-C',*rule)[0]: return False
        return True
    def guard(self):
        uid=self.uid()
        if not uid or min(uid)<10000: fail(f'could not find {self.app} on the emulator')
        if self.get('ro.debuggable')!='1': fail('this emulator has a "Google Play" image, and pubjail cannot keep an app there away from programs on your computer. The app was not started. In Android Studio, make an emulator with a "Google APIs" image, or use a phone')
        root=self.ask('shell','id','-u')[1]=='0'
        try: done=(root or not self.ask('root')[0] and self.who('0')) and self.firewall()
        finally: back=root or not self.ask('unroot')[0] and self.who('2000')
        if not done or not back: fail('could not keep the app on this emulator away from programs on your computer, so it was not started. Use another emulator with a "Google APIs" image, or a phone')
        if self.ask('reverse','--list')[1]: warn('ports that you opened with adb reverse can be used by the app')
    def switch(self,on): return not self.ask('shell','pm','enable' if on else 'disable-user','--user','0',self.app)[0]
if __name__=='__main__':
    step,*rest=sys.argv[1:]; e=Emulator(*rest)
    if e.here():
        if step=='off':
            e.ask('shell','am','force-stop',e.app)
            if e.switch(False): warn(f'{e.app} is switched off on the emulator until the next pubjail flutter run, because it is only closed off from your computer until the emulator restarts')
            else: warn(f'could not switch {e.app} off on the emulator. Delete it there before you restart the emulator')
        elif step=='after':
            try: e.guard()
            except SystemExit: e.switch(False); raise
            if not e.switch(True): fail(f'could not switch {e.app} on')
        elif e.uid(): e.ask('shell','am','force-stop',e.app); e.guard()
