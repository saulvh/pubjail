import ctypes,os,sys
libc=ctypes.CDLL(None)
task=ctypes.c_uint.in_dll(libc,'mach_task_self_')
if libc.task_set_special_port(task,4,0): sys.exit('pubjail: could not cut the build off from launchd')
os.execv(sys.argv[1],sys.argv[1:])
