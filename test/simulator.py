import ctypes,os,plistlib,pty,re,shutil,signal,socket,subprocess,sys,tempfile,threading,time
from multiprocessing.shared_memory import SharedMemory
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(root,'lib/run')); sys.dont_write_bytecode=True; import simulator
T=os.path.realpath(tempfile.mkdtemp(dir='/private/tmp',prefix='pubjail-simulator.')); failed=0
def check(name,ok):
    global failed; print(('ok    ' if ok else 'FAIL  ')+name,flush=True); failed|=not ok
def build(sdk,target,name): subprocess.run(['/usr/bin/xcrun','--sdk',sdk,'clang','-target',target,'-framework','CoreFoundation',os.path.join(root,'test/probe.c'),'-o',os.path.join(T,name)],check=True)
F=T+'/mine'; os.makedirs(F); open(F+'/private','w').write('secret'); build('macosx','arm64-apple-macos14','mac'); build('iphonesimulator','arm64-apple-ios15.0-simulator','inside')
subprocess.run(['/usr/bin/xcrun','--sdk','macosx','clang','-x','c','-','-o',F+'/tool'],input=b'int main(void) { return 0; }',check=True)
server=socket.socket(socket.AF_INET6); server.setsockopt(41,27,0); server.bind(('::',0)); server.listen(20); port=server.getsockname()[1]
free=socket.socket(); free.bind(('127.0.0.1',0)); other=free.getsockname()[1]; free.close()
u=socket.socket(socket.AF_UNIX); os.chdir(F); u.bind('socket'); u.listen(4); os.chdir('/')
c=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); c.connect(('192.0.2.1',9)); lan=c.getsockname()[0]
shared=f'pubjail{os.getpid()}'; memory=SharedMemory(shared,True,16384); m,s=pty.openpty(); victim=subprocess.Popen(['/usr/bin/python3','-c','import time; time.sleep(600)'],env={'PATH':'/usr/bin:/bin','TOKEN':'PROBE_SECRET'}); time.sleep(.5)
st=os.stat(F+'/private'); over=[]
def busy():
    while not over: open(F+'/change','w').close(); time.sleep(.5); os.path.exists(F+'/change') and os.remove(F+'/change')
threading.Thread(target=busy,daemon=True).start()
subprocess.run(['/usr/bin/xcrun','--sdk','iphonesimulator','clang','-arch','arm64','-arch','x86_64','-mios-simulator-version-min=15.0',os.path.join(root,'test/clipboard.c'),'-o',T+'/taker'],check=True); subprocess.run(['/usr/bin/xcrun','--sdk','macosx','clang','-fobjc-arc','-framework','Foundation',os.path.join(root,'test/clipboard.m'),'-o',T+'/sender'],check=True)
def probe(command,first,mac=''): 
    if os.path.exists(F+'/new'): os.remove(F+'/new')
    r=subprocess.run([*command,F,str(port),str(other),lan,f'/.vol/{st.st_dev}/{st.st_ino}',os.ttyname(s),str(victim.pid),str(first),'/'+shared,service,mac],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=120); return dict(l.split('=',1) for l in r.stdout.split('\n') if '=' in l)
sim=None; helper=victim
try:
    service=f'com.apple.lsd.pubjail{os.getpid()}'; helper=subprocess.Popen([T+'/mac','offer',service]); time.sleep(1); free_run=probe([T+'/mac'],0); check('simulator: without the sandbox, every probe gets through '+' '.join(k for k,v in free_run.items() if v!='yes'),len(free_run)==35 and {k for k,v in free_run.items() if v!='yes'}<=({'send_to_group'} if os.environ.get('GITHUB_ACTIONS') else set()))
    os.makedirs(T+'/state'); os.makedirs(T+'/work'); sim=simulator.Simulator(*simulator.choose(''),T+'/state'); sim.boot(T+'/work')
    place=os.path.join(simulator.FOLDER,sim.udid,'incoming'); os.makedirs(place); shutil.copy(T+'/inside',place); shutil.copy(T+'/mac',place); first=simulator.programs(sim.udid)[0][0]
    r=probe(['/usr/bin/xcrun','simctl','spawn',sim.udid,place+'/inside'],first,place+'/mac')
    for k in [*free_run,'freeze_simulator','take_over_simulator','reach_mac_launchd','reach_mac_launchd_by_parent']: check('simulator: blocked inside: '+k.replace('_',' ')+('' if r.get(k)=='no' else f' (answer: {r.get(k)}, watchdog: {sim.holder.poll()})'),r.get(k)=='no')
    halves=[('com.apple.CoreSimulator','SimPasteboardInterface'),('com.apple.coredevice','feature.pasteboard')]; names=['.'.join(h) for h in halves]+['com.example.control0','com.example.control1']; data=os.path.join(simulator.FOLDER,sim.udid,'data')
    for i,(front,back) in enumerate(halves):
        taker=f'{data}/tmp/taker{i}.xpc'; os.makedirs(taker); shutil.copy(T+'/taker',taker)
        with open(taker+'/Info.plist','wb') as f: plistlib.dump({'CFBundleIdentifier':front,'CFBundleExecutable':'taker','CFBundleName':'taker','CFBundlePackageType':'XPC!','CFBundleVersion':'1','CFBundleShortVersionString':'1','XPCService':{'ServiceType':'Application','_AdditionalSubServices':{back:True},'_AdditionalServices':{f'com.example.control{i}':True}}},f)
        simulator.simctl('spawn',sim.udid,'launchctl','bootstrap',f'user/{os.getuid()}',taker,seconds=30)
    time.sleep(2); owned=[n for n,h in zip(names,halves) if re.search(r'"'+re.escape(n)+r'"',simulator.simctl('spawn',sim.udid,'launchctl','print',f'user/{os.getuid()}/{h[0]}',seconds=30)[1])]
    developer=subprocess.run(['/usr/bin/xcode-select','-p'],capture_output=True,text=True).stdout.strip()
    def heard():
        try:
            with open(data+'/taken') as f: return f.read().split('\n')
        except OSError: return []
    def listening(before):
        for i in range(4):
            try: subprocess.run([T+'/sender',developer,sim.udid,*names],capture_output=True,timeout=60)
            except subprocess.TimeoutExpired: pass
            for _ in range(150):
                missing=[k for k in (0,1) if heard().count(f'ARRIVED id 10{k+2}')<=before.count(f'ARRIVED id 10{k+2}')]
                if not missing: return True
                time.sleep(1)
            for k in missing: simulator.simctl('spawn',sim.udid,'launchctl','kickstart','-k',f'user/{os.getuid()}/{halves[k][0]}',seconds=60)
        return False
    ready=listening([]); given=[subprocess.run(['/usr/bin/xcrun','simctl',c,sim.udid],input=b'dummy',capture_output=True,timeout=60) for c in ('pbcopy','pbpaste')*5]; still=listening(heard()); taken=heard(); first=simulator.programs(sim.udid)[0]
    if not (ready and still): print('note  watchdog:',sim.holder.poll(),sim.holder.stdout.read().strip() if sim.holder.poll()==9 else '','main program:',bool(first) and simulator.alive(first[0]),flush=True)
    check('simulator: a program that owns the clipboard names gets nothing from your Mac '+' '.join(owned+taken),ready and still and len(owned)==2 and {l for l in taken if 'ARRIVED' in l}=={'ARRIVED id 102','ARRIVED id 103'})
    check('simulator: the clipboard cannot be sent in or read',all(r.returncode for r in given) and not any(b'dummy' in r.stdout for r in given))
    try: linked=simulator.host(sim.udid)
    except SystemExit: print('note  watchdog:',sim.holder.poll(),sim.holder.stdout.read().strip() if sim.holder.poll()==9 else '','main program:',simulator.alive(first[0]) if first else None,flush=True); raise
    left=linked-{'com.apple.metal.simulator','com.apple.metal.simulator.SpringBoard','com.apple.metal.simulator.backboardd','com.apple.metal.simulator.SBRendererService','com.apple.IOSurface.Remote','IndigoHIDRegistrationPort'}-set(sim.holder.args[4:])-set(names); check('simulator: no other connection to your Mac is open '+' '.join(left),not left)
    reports=os.path.expanduser('~/Library/Logs/DiagnosticReports'); quiet=place+'/pubjail-crash-test'; shutil.copy(place+'/inside',quiet)
    crash=subprocess.run(['/usr/bin/xcrun','simctl','spawn',sim.udid,quiet,'crash'],stdin=subprocess.DEVNULL,capture_output=True,timeout=60).returncode
    killed=place+'/pubjail-kill-test'; shutil.copy(quiet,killed); mine=place+'/Containers/Bundle/Application/x'; os.makedirs(mine); name=f'pubjail-app-test{os.getpid()}'; shutil.copy(quiet,mine+'/'+name)
    ended=[subprocess.run(['/usr/bin/xcrun','simctl','spawn',sim.udid,x,'killed'],stdin=subprocess.DEVNULL,capture_output=True,timeout=60).returncode for x in (killed,mine+'/'+name)]; time.sleep(15); written=[n for n in os.listdir(reports) if n.startswith(name)]; [os.remove(reports+'/'+n) for n in written]
    check('simulator: a crash inside shows no crash window on your Mac',crash==133 and not [n for n in os.listdir(reports) if n.startswith('pubjail-crash-test')])
    check('simulator: nor does a program that the simulator kills',ended[0]==137 and not [n for n in os.listdir(reports) if n.startswith('pubjail-kill-test')]); check('simulator: nor does a crash of your own app',ended[1]==137 and not written)
    begun=time.time(); app=place+'/swap.app'; os.makedirs(app); scheme=f'pubjailswap{os.getpid()}'; bundle='com.example.'+scheme; shutil.copy(T+'/mac',app+'/mac')
    for name,system,least in (('Info.plist','iPhoneSimulator','MinimumOSVersion'),('mac.plist','MacOSX','LSMinimumSystemVersion')):
        with open(app+'/'+name,'wb') as f: plistlib.dump({'CFBundleIdentifier':bundle,'CFBundleExecutable':'swap','CFBundleName':'swap','CFBundlePackageType':'APPL','CFBundleVersion':'1','CFBundleShortVersionString':'1','CFBundleSupportedPlatforms':[system],least:'14.0','CFBundleURLTypes':[{'CFBundleURLName':'x','CFBundleURLSchemes':[scheme]}]},f)
    subprocess.run(['/usr/bin/xcrun','--sdk','iphonesimulator','clang','-arch','arm64','-arch','x86_64','-mios-simulator-version-min=14.0',os.path.join(root,'test/swap.c'),'-o',app+'/swap'],check=True)
    simulator.simctl('install',sim.udid,app); inside=simulator.simctl('get_app_container',sim.udid,bundle)[1]; simulator.simctl('launch',sim.udid,bundle); time.sleep(30)
    with open(inside+'/result') as f: result=f.read().split('\n')
    check('simulator: an app cannot get its crashes reported or its files unmarked '+' '.join(result),result==['remove 0','change 0','read 1','clone 0','seen 1','lock 0','unmark 0','report 0','swap 1',''])
    bare=subprocess.run(['/usr/bin/find',inside,'!','-xattrname','com.apple.quarantine'],capture_output=True,text=True).stdout; check('simulator: everything an app writes is marked as downloaded '+bare,not bare and len(os.listdir(inside))>8)
    known=subprocess.run(['/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister','-dump'],capture_output=True).stdout; check('simulator: an app that turns into a Mac program and crashes is not registered on your Mac',scheme.encode() not in known and len(known)>9999 and not [n for n in os.listdir(reports) if 'swap' in n and '-' in n and os.path.getmtime(reports+'/'+n)>begun])
    udid=sim.udid; data=os.path.join(simulator.FOLDER,udid,'data'); logs=f'{simulator.HOME}/Library/Logs/CoreSimulator/{udid}'; os.makedirs(F+'/tmp'); open(F+'/tmp/keep','w').close()
    r=dict(l.split('=',1) for l in subprocess.run(['/usr/bin/xcrun','simctl','spawn',udid,place+'/inside','folders',data,logs,F],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=60).stdout.split('\n') if '=' in l)
    check('simulator: its folders cannot be replaced with links',r=={'make_link':'yes','swap_data':'no','swap_temporary':'no','move_temporary':'no','swap_logs':'no'})
    with open(logs+'/alive') as f: hidden=int(f.read())
    open(data+'/pubjail','w').close(); place2=os.path.join(simulator.FOLDER,udid)
    lib=ctypes.CDLL('/usr/lib/libsandbox.dylib').sandbox_check; gap=[ctypes.c_long(0)]*5 if os.uname().machine=='arm64' else []; denied=lambda p,x: lib(ctypes.c_long(p),ctypes.c_char_p(b'file-write-data'),ctypes.c_long(1),*gap,ctypes.c_char_p(x.encode()))
    every=[int(x) for x in subprocess.run(['/bin/ps','-axo','pid='],capture_output=True,text=True).stdout.split()]; hit={p for p in every if p>1 and (denied(p,data),denied(p,place2))==(0,1)}; inside=set(simulator.programs(udid)[1])
    names={p:subprocess.run(['/bin/ps','-o','command=','-p',str(p)],capture_output=True,text=True).stdout for p in hit-inside}; strange=[c.strip()[:80] for c in names.values() if c.strip() and 'SimulatorRuntime' not in c and udid not in c]
    check('simulator: only its own programs are chosen to be stopped '+str(strange),len(hit)>50 and not strange)
    subprocess.run(['/bin/mkdir','-p',F+'/rule']); subprocess.run(['/bin/chmod','+a','everyone deny delete',F+'/rule']); os.symlink(F+'/rule',logs+'/trap'); subprocess.run(['/bin/chmod','-h','+a','everyone deny delete',logs+'/trap']); os.mkdir(logs+'/kept'); open(logs+'/kept/file','w').close(); os.chflags(logs+'/kept/file',2); seen=simulator.alive(hidden) and os.path.exists(logs+'/moving')
    for base in (logs,data):
        here=os.open(base,os.O_RDONLY)
        for _ in range(8): os.mkdir('d'*200,dir_fd=here); below=os.open('d'*200,os.O_RDONLY,dir_fd=here); os.close(here); here=below
        os.fchdir(here); open('locked','w').close(); os.chflags('locked',2); os.symlink('locked','link'); subprocess.run(['/bin/chmod','-h','+a','everyone deny delete','link']); os.chdir('/'); os.close(here)
    whole=simulator.number(os.path.join(simulator.FOLDER,udid,'data')); stopped=[]; [signal.signal(n,lambda *_:stopped.append(1)) for n in (signal.SIGTERM,signal.SIGINT)]; began=len([p for p in inside if simulator.alive(p)]); quick=simulator.stop(udid); left=len([p for p in inside if simulator.alive(p)]); check(f'simulator: every program is stopped before the clean-up ({began}, then {left})',began>50 and quick and not left); threading.Timer(.4,os.kill,[os.getpid(),signal.SIGTERM]).start(); sim.close()
    check('simulator: it is deleted afterwards, also when it is stopped twice',udid not in simulator.simctl('list','devices')[1] and not os.path.exists(T+'/state/simulator') and not stopped)
    [time.sleep(1) for _ in range(20) if simulator.trash(whole)]; check('simulator: locked and deeply nested files are deleted too',whole and not simulator.trash(whole) and not os.path.lexists(place2))
    time.sleep(1); check('simulator: hidden programs inside are stopped too',seen and not simulator.alive(hidden) and not subprocess.run(['/usr/bin/pgrep','-f',udid],capture_output=True).stdout); check('simulator: no files stay behind, and linked folders are left alone',not os.path.lexists(logs) and not os.path.lexists('/private/var/tmp/com.apple.CoreSimulator.SimDevice.'+udid) and os.path.exists(F+'/tmp/keep') and os.path.exists(F+'/private') and 'deny delete' in subprocess.run(['/bin/ls','-lde',F+'/rule'],capture_output=True,text=True).stdout); subprocess.run(['/bin/chmod','-N',F+'/rule'])
    shutil.rmtree(T+'/work'); os.makedirs(T+'/work'); sim=simulator.Simulator(*simulator.choose(''),T+'/state'); sim.boot(T+'/work'); udid=sim.udid; first=simulator.programs(udid)[0][0]; calm=sim.holder.poll() is None; time.sleep(3); calm=calm and sim.holder.poll() is None and simulator.alive(first)
    check('simulator: it keeps running when nothing is wrong',calm)
    os.kill(first,signal.SIGSTOP); time.sleep(1); sim.holder.send_signal(signal.SIGSTOP); time.sleep(5); os.kill(first,signal.SIGCONT); sim.holder.send_signal(signal.SIGCONT); time.sleep(3); check('simulator: it keeps running after your Mac paused everything for a while',sim.holder.poll() is None and simulator.alive(first))
    os.kill(first,signal.SIGSTOP); began=time.monotonic(); ended=0
    while time.monotonic()-began<15 and (sim.holder.poll() is None or simulator.alive(first)): time.sleep(.1)
    check('simulator: it is stopped when its main program no longer answers',sim.holder.poll()==9 and not simulator.alive(first)); sim.close()
    shutil.rmtree(T+'/work'); os.makedirs(T+'/work'); sim=simulator.Simulator(*simulator.choose(''),T+'/state'); sim.boot(T+'/work'); udid=sim.udid; inside=simulator.programs(udid)[1]; began=len(inside); sim.holder.stdin.close(); end=time.monotonic()+15
    while time.monotonic()<end and any(simulator.alive(p) for p in inside): time.sleep(.2)
    left=len([p for p in inside if simulator.alive(p)]); check(f'simulator: it stops when pubjail is killed ({began}, then {left})',began>50 and not left); open(T+'/state/simulator','w').close(); sim.close(); check('simulator: it is deleted even when the note about it is empty',udid not in simulator.simctl('list','devices')[1])
    with open(T+'/work/rules','wb') as f: f.write(b'x'*64)
    udid=simulator.simctl('create','pubjail test',sim.kind['identifier'],sim.runtime['identifier'])[1].split('\n')[-1]
    code=simulator.simctl('boot',udid,env={'SIMCTL_CHILD_DYLD_INSERT_LIBRARIES':T+'/work/guard.dylib','SIMCTL_CHILD_PUBJAIL_RULES':T+'/work/rules'})[0]
    check('simulator: it does not start when the rules are damaged',code!=0); simulator.simctl('shutdown',udid)
    many=os.path.join(simulator.FOLDER,udid,'data/many'); os.makedirs(many)
    for i in range(3000):
        name=f'{many}/{i}'; open(name,'w').close(); os.chflags(name,2)
    with open(T+'/state/simulator','w') as f: f.write(udid)
    real=simulator.erase; given=[]; simulator.erase=lambda p,seconds=900: (given.append(p),real(p,.01 if len(given)==1 else seconds))[1]; mark=simulator.number(os.path.join(simulator.FOLDER,udid,'data')); simulator.clear(T+'/state/simulator'); simulator.erase=real
    check('simulator: it is deleted even when deleting its files takes too long',len(given)>1 and udid not in simulator.simctl('list','devices')[1] and mark and not simulator.trash(mark) and not os.path.lexists(os.path.join(simulator.FOLDER,udid)) and not os.path.exists(T+'/state/simulator')); time.sleep(5); check('simulator: nothing of it comes back later',not simulator.trash(mark)); shutil.rmtree(os.path.expanduser('~/Library/Logs/CoreSimulator/'+udid),ignore_errors=True)
finally:
    over.append(1); victim.kill(); helper.kill()
    if sim: sim.close()
    memory.close(); memory.unlink(); server.close(); shutil.rmtree(T)
sys.exit(failed)
