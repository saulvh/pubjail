import ctypes,os,stat,struct,subprocess,sys
libc=ctypes.CDLL(None); libc.setattrlist.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t,ctypes.c_uint]
ACCESS=struct.pack('=HHIIIII',5,0,0x400000,0,0,0,0); NONE=struct.pack('=iII32xII',8,44,0x012cc16d,0xffffffff,0)
def unlock(name):
    try: os.lchflags(name,0)
    except OSError: pass
    libc.setattrlist(os.fsencode(name),ACCESS,NONE,len(NONE),1)
def number(name): s=os.lstat(name); return s.st_dev,s.st_ino
def gone(path):
    try: os.lstat(path)
    except FileNotFoundError: return True
    except OSError: pass
    return False
def folder(name):
    try: return stat.S_ISDIR(os.lstat(name).st_mode)
    except OSError: return None
def enter(name):
    if folder(name) is None: unlock(name)
    if not folder(name): return None
    unlock(name)
    try: os.chmod(name,0o700,follow_symlinks=False); kept=number(name); os.chdir(name)
    except OSError: return None
    if number('.')!=kept: sys.exit(1)
    try: return kept,os.listdir('.')
    except OSError: os.chdir('..'); return None
def clear(path):
    top,name=os.path.split(path); os.chdir(top); stack=[(number('.'),[name],None)]; moved=0
    while True:
        here,names,own=stack[-1]
        if names:
            name=names.pop()
            if not folder(name):
                try: os.unlink(name); continue
                except OSError: pass
            if len(stack)>9 and folder(name) is not False:
                unlock(name); moved+=1; short=f'.pubjail-{os.getpid()}-{moved}'
                try: os.chmod(name,0o700,follow_symlinks=False); os.rename(name,path+'/'+short); stack[1][1].append(short); continue
                except OSError: pass
            found=enter(name)
            if found: stack.append((*found,name)); continue
            unlock(name)
            try: os.unlink(name)
            except OSError: pass
        else:
            stack.pop()
            if not stack: return
            os.chdir('..')
            if number('.')!=stack[-1][0]: sys.exit(1)
            try: os.rmdir(own)
            except OSError: pass
path=sys.argv[1]
if not os.path.isabs(path) or os.path.normpath(path)!=path or path.count('/')<3: sys.exit('pubjail: refused to delete '+ascii(path))
try: subprocess.run(['/bin/rm','-rf',path],stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5)
except subprocess.TimeoutExpired: pass
for i in range(3):
    if gone(path): sys.exit(0)
    clear(path)
sys.exit(not gone(path))
