import os,shutil,subprocess,sys,tempfile
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T=tempfile.mkdtemp(); failed=0; A='com.example.app'
def check(name,ok):
    global failed; print(('ok    ' if ok else 'FAIL  ')+name,flush=True); failed|=not ok
with open(T+'/adb','w') as f: f.write(f'''#!/bin/sh
D={T}; echo "$*" >> $D/calls; shift 2; [ "$1" = shell ] && shift
case "$*" in
  "getprop "*) [ ! -e $D/unsure ] || exit 1; sed -n "s/^$2=//p" $D/props ;;
  *"list packages -3 -U"*) printf "package:{A} uid:10123\npackage:com.example.mine uid:10125\n" ;;
  *"list packages -s -U"*) printf "package:android uid:1000\npackage:com.android.providers.downloads uid:10060\n" ;;
  *"list packages -U"*) [ ! -e $D/unsure ] || exit 1; echo "package:{A} uid:$(cat $D/uids)" ;;
  root) [ -e $D/noroot ] || echo 0 > $D/id ;;
  unroot) echo 2000 > $D/id ;;
  "id -u") cat $D/id ;;
  *"tables -w -I "*) [ "$(cat $D/id)" = 0 ] && [ ! -e $D/broken ] && echo "$*" | sed 's/ -I / /' >> $D/rules ;;
  *"tables -w -C "*) grep -qxF -e "$(echo "$*" | sed 's/ -C / /')" $D/rules ;;
  "cmd connectivity set-chain3-enabled true") echo enabled > $D/chain ;;
  "cmd connectivity set-package-networking-enabled false {A}") echo deny > $D/net ;;
  "cmd connectivity get-chain3-enabled") echo "chain:$(cat $D/chain)" ;;
  "cmd connectivity get-package-networking-enabled {A}") echo "{A}:$(cat $D/net)" ;;
esac
''')
os.chmod(T+'/adb',0o755)
def go(step='after',device='emulator-5554',props='ro.debuggable=1\n',*marks):
    for n in ('calls','rules','noroot','broken','unsure','props','id','uids','chain','net'): open(T+'/'+n,'w').close()
    for n in ('noroot','broken','unsure'): n in marks or os.remove(T+'/'+n)
    for n,t in (('props',props),('id','2000\n'),('uids','10123,1010123' if 'two' in marks else '10123'),('chain','disabled\n' if 'old' not in marks else '')):
        with open(T+'/'+n,'w') as f: f.write(t)
    r=subprocess.run(['/usr/bin/python3','-I',root+'/lib/run/emulator.py',step,T+'/adb',device,A],capture_output=True,text=True); return r.returncode,open(T+'/calls').read(),open(T+'/rules').read().split('\n')[:-1],open(T+'/id').read().strip(),r.stderr
try:
    code,calls,rules,now,_=go(); wanted={f'{t} -w OUTPUT -m owner --uid-owner {u} {r} -j REJECT' for t,places in (('iptables',('10.0.2.0/24',)),('ip6tables',('fe80::/10','fec0::/10'))) for u in ('1000-1999','10000-10124','10126-4294967294') for r in [*(('-p tcp ' if u=='1000-1999' else '')+'-d '+p for p in places),'-p tcp --dport 5555']}
    check('emulator: the app and Android\'s own services cannot reach your computer or adb',code==0 and set(rules)==wanted and now=='2000')
    check('emulator: an adb on another port is closed too','iptables -w OUTPUT -m owner --uid-owner 10000-10124 -p tcp --dport 6000 -j REJECT' in go('after','emulator-5554','ro.debuggable=1\nservice.adb.tcp.port=6000\n')[2])
    code,calls,*_=go('after','phone1',''); check('emulator: a real phone is left as it is',code==0 and 'root' not in calls and 'tables' not in calls)
    check('emulator: one with another name is recognised',all(go('after','192.168.1.5:5555',f'ro.debuggable=1\n{p}\n')[2] for p in ('ro.kernel.qemu=1','ro.boot.qemu=1','ro.hardware=ranchu')))
    check('emulator: the app is refused when the block fails',go('after','emulator-5554','ro.debuggable=1\n','broken')[0]==1 and go('after','emulator-5554','ro.debuggable=1\n','noroot')[0]==1)
    code,calls,_,_,text=go('after','emulator-5554','ro.debuggable=0\nro.adb.secure=1\n'); check('emulator: with a Google Play image the app runs without internet',code==0 and 'without internet' in text and 'set-package-networking-enabled false' in calls)
    check('emulator: a Google Play image without that block is refused',go('after','emulator-5554','ro.debuggable=0\n')[0]==1)
    code,calls,rules,*_=go('before'); check('emulator: an older copy of the app is stopped and blocked before the install',code==0 and f'am force-stop {A}' in calls and set(rules)==wanted)
    code,calls,rules,*_=go('before','emulator-5554','ro.debuggable=1\n','two'); check('emulator: an app installed for two users is blocked too',code==0 and 'am force-stop' in calls and set(rules)==wanted)
    check('emulator: the app is refused when pubjail cannot tell what the device is',go('after','127.0.0.1:5555','ro.kernel.qemu=1\n','unsure')[0]==1 and go('before','emulator-5554','ro.debuggable=1\n','unsure')[0]==1)
finally: shutil.rmtree(T)
sys.exit(failed)
