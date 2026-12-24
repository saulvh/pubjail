#include <fcntl.h>
#include <mach-o/dyld.h>
#include <mach/mach.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/sysctl.h>
#include <unistd.h>
extern int __mac_syscall(const char *, int, void *);
static void leave(int n) { _exit(128 + n); }
static mach_port_t crashes;
static void *quiet(void *unused) {
  for (;;) {
    struct { mach_msg_header_t head; char rest[8192]; } in;
    if (mach_msg(&in.head, MACH_RCV_MSG, 0, sizeof in, crashes, 0, 0)) continue;
    struct { mach_msg_header_t head; NDR_record_t order; kern_return_t result; } out = {{MACH_MSGH_BITS(MACH_MSGH_BITS_REMOTE(in.head.msgh_bits), 0), sizeof out, in.head.msgh_remote_port, 0, 0, in.head.msgh_id + 100}, NDR_record, 0};
    in.head.msgh_remote_port = 0;
    mach_msg_destroy(&in.head);
    if (mach_msg(&out.head, MACH_SEND_MSG | MACH_SEND_TIMEOUT, sizeof out, 0, 0, 1000, 0)) mach_msg_destroy(&out.head);
  }
}
static void catch_crashes(void) {
  pthread_t t;
  if (mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &crashes) || mach_port_insert_right(mach_task_self(), crashes, crashes, MACH_MSG_TYPE_MAKE_SEND)) return;
  if (pthread_create(&t, 0, quiet, 0)) return;
  pthread_detach(t);
  task_set_exception_ports(mach_task_self(), EXC_MASK_CRASH, crashes, EXCEPTION_DEFAULT | MACH_EXCEPTION_CODES, THREAD_STATE_NONE);
}
__attribute__((constructor)) static void guard(void) {
  static unsigned char rules[1 << 20];
  char path[4096];
  uint32_t size = sizeof path;
  if (_NSGetExecutablePath(path, &size)) _exit(97);
  const char *name = strrchr(path, '/'), *log = getenv("PUBJAIL_LOG"), *source = getenv("PUBJAIL_RULES");
  if (name && !strcmp(name, "/launchd_sim")) {
    int f = source ? open(source, O_RDONLY) : -1;
    ssize_t n = f < 0 ? -1 : read(f, rules, sizeof rules);
    struct { const void *data; uint64_t size, rest[6]; } p = {rules, (uint64_t)n, {0}};
    int most = 0; size_t wide = sizeof most; struct rlimit limit;
    if (sysctlbyname("kern.maxprocperuid", &most, &wide, 0, 0) || getrlimit(RLIMIT_NPROC, &limit)) _exit(97);
    if (limit.rlim_cur < (rlim_t)most) most = (int)limit.rlim_cur;
    if (most > 1000) limit.rlim_cur = limit.rlim_max = (rlim_t)most - 300;
    if (setrlimit(RLIMIT_NPROC, &limit)) _exit(97);
    if (n <= 0 || n == sizeof rules || __mac_syscall("Sandbox", 0, &p)) _exit(97);
    close(f);
    catch_crashes();
  } else if (strstr(path, "/Containers/Bundle/Application/")) {
    task_set_exception_ports(mach_task_self(), EXC_MASK_CRASH, MACH_PORT_NULL, EXCEPTION_DEFAULT | MACH_EXCEPTION_CODES, THREAD_STATE_NONE);
    int f = log ? open(log, O_WRONLY | O_NOCTTY) : -1;
    if (f >= 0) { dup2(f, 1); dup2(f, 2); if (f > 2) close(f); }
  } else {
    int all[] = {SIGABRT, SIGTRAP, SIGILL, SIGSEGV, SIGBUS, SIGFPE, SIGSYS};
    for (int i = 0; i < 7; i++) signal(all[i], leave);
  }
}
