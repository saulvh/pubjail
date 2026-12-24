import os,shutil,subprocess,sys,tempfile
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode=True; sys.path.insert(0,root+'/lib/run'); import emulator; T=tempfile.mkdtemp(); failed=0; A='com.example.app'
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
  "pm enable --user 0 {A}") echo on > $D/state ;;
  "pm disable-user --user 0 {A}") [ ! -e $D/stuck ] && echo off > $D/state ;;
  "reverse --list") cat $D/reversed ;;
esac
''')
os.chmod(T+'/adb',0o755)
def go(step='after',device='emulator-5554',props='ro.debuggable=1\n',*marks):
    for n in ('calls','rules','noroot','broken','unsure','stuck','props','id','uids','state','reversed','chain','net'): open(T+'/'+n,'w').close()
    for n in ('noroot','broken','unsure','stuck'): n in marks or os.remove(T+'/'+n)
    for n,t in (('props',props),('id','2000\n'),('reversed','host-5 tcp:8080 tcp:8080\n' if 'reversed' in marks else ''),('uids','10123,1010123' if 'two' in marks else '10123')):
        with open(T+'/'+n,'w') as f: f.write(t)
    r=subprocess.run(['/usr/bin/python3','-I',root+'/lib/run/emulator.py',step,T+'/adb',device,A],capture_output=True,text=True); return r.returncode,open(T+'/calls').read(),open(T+'/rules').read().split('\n')[:-1],open(T+'/id').read().strip(),r.stderr
try:
    code,calls,rules,now,_=go(); near={'iptables':'10.0.2.2 ! --dport 67','ip6tables':'fec0::/10 ! --dport 53'}; everyone='-m owner --uid-owner 10000-4294967294'; system='-m owner --uid-owner 1000-1999'
    wanted={f'{t} -w OUTPUT {r} -j REJECT' for t,places,mine in zip(('iptables','ip6tables'),(('10.0.2.0/24',),('fe80::/10','fec0::/10')),emulator.own()) for r in [*(f'{everyone} -d {p}' for p in (*places,*mine)),*(f'{system} -p tcp -d {p}' for p in places),*(f'{system} -d {p}' for p in mine),f'{system} -p udp -d {near[t]}',f'{everyone} -p tcp --dport 5555',f'{system} -p tcp --dport 5555']}
    state=lambda: open(T+'/state').read().strip()
    check('emulator: no app and no Android service can reach your computer or adb',code==0 and set(rules)==wanted and now=='2000'); check('emulator: the app is switched on only after the block',state()=='on' and calls.rindex('tables') < calls.index('pm enable'))
    check('emulator: an adb on another port is closed too','iptables -w OUTPUT -m owner --uid-owner 10000-4294967294 -p tcp --dport 6000 -j REJECT' in go('after','emulator-5554','ro.debuggable=1\nservice.adb.tcp.port=6000\n')[2])
    code,calls,*_=go('after','phone1',''); check('emulator: a real phone is left as it is',code==0 and 'root' not in calls and 'tables' not in calls)
    check('emulator: one with another name is recognised',all(go('after','192.168.1.5:5555',f'ro.debuggable=1\n{p}\n')[2] for p in ('ro.kernel.qemu=1','ro.boot.qemu=1','ro.hardware=ranchu')))
    check('emulator: the app is refused and switched off when the block fails',all(go('after','emulator-5554','ro.debuggable=1\n',m)[0]==1 and state()=='off' for m in ('broken','noroot')))
    code,_,_,_,text=go('after','emulator-5554','ro.debuggable=0\n'); check('emulator: a Google Play image is refused',code==1 and 'Google APIs' in text and state()=='off')
    check('emulator: ports opened with adb reverse are named','adb reverse' in go('after','emulator-5554','ro.debuggable=1\n','reversed')[4])
    code,_,_,_,text=go('off'); check('emulator: the app is switched off when you quit',code==0 and state()=='off' and 'switched off' in text); check('emulator: you are told when that fails','could not switch' in go('off','emulator-5554','ro.debuggable=1\n','stuck')[4])
    code,calls,*_=go('off','phone1',''); check('emulator: an app on a real phone stays on',code==0 and 'pm' not in calls)
    code,calls,rules,*_=go('before'); check('emulator: an older copy of the app is stopped and blocked before the install',code==0 and f'am force-stop {A}' in calls and set(rules)==wanted)
    code,calls,rules,*_=go('before','emulator-5554','ro.debuggable=1\n','two'); check('emulator: an app installed for two users is blocked too',code==0 and 'am force-stop' in calls and set(rules)==wanted)
    check('emulator: the app is refused when pubjail cannot tell what the device is',go('after','127.0.0.1:5555','ro.kernel.qemu=1\n','unsure')[0]==1 and go('before','emulator-5554','ro.debuggable=1\n','unsure')[0]==1)
finally: shutil.rmtree(T)
sys.exit(failed)
