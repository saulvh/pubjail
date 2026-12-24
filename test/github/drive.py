import os,pty,select,sys,time
steps=[(b'Flutter run key commands',b''),(b'',b'r'),(b'Reloaded 1 ',b'R'),(b'Restarted application',b'q')]
pid,fd=pty.fork()
if pid==0: os.execvp(sys.argv[1],sys.argv[1:])
seen=b''; start=time.monotonic()
while time.monotonic()-start<1200:
    if select.select([fd],[],[],1)[0]:
        try: d=os.read(fd,65536)
        except OSError: break
        if not d: break
        sys.stdout.buffer.write(d); sys.stdout.flush(); seen+=d
    if steps and steps[0][0] in seen:
        if not steps[0][0]:
            t=open('lib/main.dart').read(); open('lib/main.dart','w').write(t.replace('You have pushed','You pushed'))
        seen=b''; time.sleep(1); os.write(fd,steps[0][1]); steps.pop(0)
code=os.waitstatus_to_exitcode(os.waitpid(pid,0)[1]); print('\nsteps left',len(steps),'exit',code); sys.exit(code or len(steps))
