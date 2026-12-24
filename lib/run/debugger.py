import sys
sys.path.append(sys.argv.pop(1))
import lldb,os,time
sys.path[:]=[p for p in sys.path if p not in ('','.')]
phone,pid,app,program,mode=sys.argv[1:6]
def say(t): print('pubjail-debugger: '+''.join(c for c in t if c.isprintable()),flush=True)
def stop(t): say('failed: '+t); os._exit(1)
d=lldb.SBDebugger.Create(False); d.SetAsync(True); commands=d.GetCommandInterpreter()
def command(t):
    r=lldb.SBCommandReturnObject(); commands.HandleCommand(t,r); return (r.GetError() or '').strip()
for t in ('target.load-script-from-symbol-file false','symbols.enable-external-lookup false','target.memory-module-load-level minimal',f'target.exec-search-paths "{app}/Frameworks" "{app}"'):
    if command('settings set '+t): stop('this Xcode does not have a safety setting that pubjail needs')
target=d.CreateTarget(os.path.join(app,program))
if not target.IsValid(): stop('could not read the app')
target.BreakpointCreateByRegex('^NOTIFY_DEBUGGER_ABOUT_RX_PAGES$')
command('device select '+phone); trouble=command('device process attach --pid '+pid)
listener=d.GetListener(); event=lldb.SBEvent(); end=time.monotonic()+90
def changed(seconds):
    if not listener.WaitForEvent(seconds,event) or not lldb.SBProcess.EventIsProcessEvent(event): return None,None
    return lldb.SBProcess.GetProcessFromEvent(event),lldb.SBProcess.GetStateFromEvent(event)
while True:
    process,state=changed(1)
    if state==lldb.eStateStopped: break
    if time.monotonic()>end: stop(trouble or 'no answer from the phone')
say('attached')
if mode=='quick':
    e=process.Detach()
    if e.Fail(): stop(e.GetCString() or 'could not start the app')
    say('started'); os._exit(0)
def helped(frame):
    page=frame.register['x0'].GetValueAsAddress(); size=frame.register['x1'].GetValueAsUnsigned(); e=lldb.SBError()
    if not 8<=size<=1<<26: return False
    process.WriteMemory(page,b'IHELPED!'+bytes(size-8),e); return e.Success()
process.Continue(); say('started')
while True:
    p,state=changed(5)
    if state in (lldb.eStateExited,lldb.eStateDetached,lldb.eStateCrashed): break
    if state!=lldb.eStateStopped or lldb.SBProcess.GetRestartedFromEvent(event): continue
    reasons=[t for t in process if t.GetStopReason() not in (lldb.eStopReasonNone,lldb.eStopReasonInvalid)]
    hits=[t for t in reasons if t.GetStopReason()==lldb.eStopReasonBreakpoint]
    if hits:
        if not all(helped(t.GetFrameAtIndex(0)) for t in hits): stop('the app asked for memory in an unexpected way')
    elif any(t.GetStopReason()==lldb.eStopReasonException for t in reasons): stop('the app crashed: '+(reasons[0].GetStopDescription(200) or ''))
    process.Continue()
say('ended'); os._exit(0)
