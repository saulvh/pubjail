import os,pty,shutil,socket,subprocess,sys,tempfile,threading,time
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(root,'lib/run')); sys.dont_write_bytecode=True; import simulator
T=os.path.realpath(tempfile.mkdtemp(dir='/private/tmp',prefix='pubjail-simulator.')); failed=0
def check(name,ok):
    global failed; print(('ok    ' if ok else 'FAIL  ')+name,flush=True); failed|=not ok
def build(sdk,target,name): subprocess.run(['/usr/bin/xcrun','--sdk',sdk,'clang','-target',target,'-framework','CoreFoundation',os.path.join(root,'test/probe.c'),'-o',os.path.join(T,name)],check=True)
F=T+'/mine'; os.makedirs(F); open(F+'/private','w').write('secret'); build('macosx','arm64-apple-macos14','mac'); build('iphonesimulator','arm64-apple-ios15.0-simulator','inside')
server=socket.socket(); server.bind(('0.0.0.0',0)); server.listen(20); port=server.getsockname()[1]
free=socket.socket(); free.bind(('127.0.0.1',0)); other=free.getsockname()[1]; free.close()
u=socket.socket(socket.AF_UNIX); os.chdir(F); u.bind('socket'); u.listen(4); os.chdir('/')
c=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); c.connect(('192.0.2.1',9)); lan=c.getsockname()[0]
m,s=pty.openpty(); victim=subprocess.Popen(['/usr/bin/python3','-c','import time; time.sleep(600)'],env={'PATH':'/usr/bin:/bin','TOKEN':'PROBE_SECRET'}); time.sleep(.5)
st=os.stat(F+'/private'); over=[]
def busy():
    while not over: open(F+'/change','w').close(); time.sleep(.5); os.path.exists(F+'/change') and os.remove(F+'/change')
threading.Thread(target=busy,daemon=True).start()
def probe(command,first): 
    if os.path.exists(F+'/new'): os.remove(F+'/new')
    r=subprocess.run([*command,F,str(port),str(other),lan,f'/.vol/{st.st_dev}/{st.st_ino}',os.ttyname(s),str(victim.pid),str(first)],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=120); return dict(l.split('=',1) for l in r.stdout.split('\n') if '=' in l)
sim=None
try:
    free_run=probe([T+'/mac'],0); check('simulator: without the sandbox, every probe gets through '+' '.join(k for k,v in free_run.items() if v!='yes'),len(free_run)>=18 and set(free_run.values())=={'yes'})
    os.makedirs(T+'/state'); os.makedirs(T+'/work'); sim=simulator.Simulator(*simulator.choose(''),T+'/state'); sim.boot(T+'/work')
    place=os.path.join(simulator.FOLDER,sim.udid,'incoming'); os.makedirs(place); shutil.copy(T+'/inside',place); first=simulator.programs(sim.udid)[0][0]
    r=probe(['/usr/bin/xcrun','simctl','spawn',sim.udid,place+'/inside'],first)
    for k in [*free_run,'take_over_simulator','take_clipboard']: check('simulator: blocked inside: '+k.replace('_',' '),r.get(k)=='no')
    reports=os.path.expanduser('~/Library/Logs/DiagnosticReports'); quiet=place+'/pubjail-crash-test'; shutil.copy(place+'/inside',quiet)
    crash=subprocess.run(['/usr/bin/xcrun','simctl','spawn',sim.udid,quiet,'crash'],stdin=subprocess.DEVNULL,capture_output=True,timeout=60).returncode; time.sleep(15)
    check('simulator: a crash inside shows no crash window on your Mac',crash==133 and not [n for n in os.listdir(reports) if n.startswith('pubjail-crash-test')])
    udid=sim.udid; sim.close(); check('simulator: it is deleted afterwards',udid not in simulator.simctl('list','devices')[1] and not os.path.exists(T+'/state/simulator'))
    with open(T+'/work/rules','wb') as f: f.write(b'x'*64)
    udid=simulator.simctl('create','pubjail test',sim.kind['identifier'],sim.runtime['identifier'])[1].split('\n')[-1]
    code=simulator.simctl('boot',udid,env={'SIMCTL_CHILD_DYLD_INSERT_LIBRARIES':T+'/work/guard.dylib','SIMCTL_CHILD_PUBJAIL_RULES':T+'/work/rules'})[0]
    check('simulator: it does not start when the rules are damaged',code!=0); simulator.simctl('shutdown',udid); simulator.simctl('delete',udid)
finally:
    over.append(1); victim.kill()
    if sim: sim.close()
    server.close(); shutil.rmtree(T)
sys.exit(failed)
