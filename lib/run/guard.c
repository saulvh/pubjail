#include <dispatch/dispatch.h>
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
extern mach_msg_header_t *dispatch_mach_msg_get_msg(void *, size_t *);
static const char *CLOSED[] = {"com.apple.CoreSimulator.SimPasteboardInterface", "com.apple.coredevice.feature.pasteboard"}, *CLOSE = "com.example.pubjail.close";
static int watching;
static volatile int closed;
static int holds(char *p, size_t n, const char *name, int spoil) {
  int found = 0;
  size_t length = strlen(name);
  for (char *end = p + n; (p = memmem(p, (size_t)(end - p), name, length)); p += length) { found = 1; for (size_t i = 0; spoil && i < length; i++) p[i] = (char)('a' + arc4random_uniform(26)); }
  return found;
}
static int holds_apart(void *address, size_t size, const char *name, int spoil) {
  vm_offset_t copy = 0;
  mach_msg_type_number_t n = 0;
  if (vm_read(mach_task_self(), (vm_address_t)address, size, &copy, &n)) return 0;
  int found = holds((char *)copy, n, name, spoil);
  if (found && spoil) vm_write(mach_task_self(), (vm_address_t)address, copy, n);
  vm_deallocate(mach_task_self(), copy, n);
  return found;
}
static int holds_message(mach_msg_header_t *m, const char *name, int spoil) {
  int found = holds((char *)(m + 1), m->msgh_size - sizeof *m, name, spoil);
  if (!(m->msgh_bits & MACH_MSGH_BITS_COMPLEX)) return found;
  char *p = (char *)(m + 1) + sizeof(mach_msg_body_t), *end = (char *)m + m->msgh_size;
  for (mach_msg_size_t i = 0, n = ((mach_msg_body_t *)(m + 1))->msgh_descriptor_count; i < n && p + sizeof(mach_msg_type_descriptor_t) <= end; i++) {
    int type = ((mach_msg_type_descriptor_t *)p)->type;
    if (type == MACH_MSG_PORT_DESCRIPTOR) { p += sizeof(mach_msg_port_descriptor_t); continue; }
    if (type == MACH_MSG_GUARDED_PORT_DESCRIPTOR) { p += sizeof(mach_msg_guarded_port_descriptor_t); continue; }
    mach_msg_ool_descriptor_t *d = (void *)p;
    if ((type == MACH_MSG_OOL_DESCRIPTOR || type == MACH_MSG_OOL_VOLATILE_DESCRIPTOR) && d->address && d->size) found |= holds_apart(d->address, d->size, name, spoil);
    p += sizeof *d;
  }
  return found;
}
static mach_msg_header_t *receive(void *message, size_t *size) {
  mach_msg_header_t *m = dispatch_mach_msg_get_msg(message, size);
  if (!watching || !m || m->msgh_size < sizeof *m) return m;
  if (!closed) closed = holds_message(m, CLOSE, 0);
  else for (int i = 0; i < 2; i++) holds_message(m, CLOSED[i], 1);
  return m;
}
__attribute__((used, section("__DATA,__interpose"))) static const struct { const void *mine, *theirs; } swaps[] = {{receive, dispatch_mach_msg_get_msg}};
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
  if (mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &crashes) || mach_port_insert_right(mach_task_self(), crashes, crashes, MACH_MSG_TYPE_MAKE_SEND) || pthread_create(&t, 0, quiet, 0)) _exit(97);
  pthread_detach(t);
  if (task_set_exception_ports(mach_task_self(), EXC_MASK_CRASH | EXC_MASK_GUARD | EXC_MASK_RESOURCE | EXC_MASK_CORPSE_NOTIFY, crashes, EXCEPTION_DEFAULT | MACH_EXCEPTION_CODES, THREAD_STATE_NONE)) _exit(97);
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
    catch_crashes();
    struct { uint64_t pid; const char *name; uint64_t none; const char *title, *path; uint64_t rest[3], kind; } mark = {0, "pubjail", 0, "", "", {0}, 1};
    if (__mac_syscall("Quarantine", 87, &mark)) _exit(97);
    if (n <= 0 || n == sizeof rules || __mac_syscall("Sandbox", 0, &p)) _exit(97);
    close(f);
    watching = 1;
  } else if (strstr(path, "/Containers/Bundle/Application/")) {
    int f = log ? open(log, O_WRONLY | O_NOCTTY) : -1;
    if (f >= 0) { dup2(f, 1); dup2(f, 2); if (f > 2) close(f); }
  } else {
    int all[] = {SIGABRT, SIGTRAP, SIGILL, SIGSEGV, SIGBUS, SIGFPE, SIGSYS};
    for (int i = 0; i < 7; i++) signal(all[i], leave);
  }
}
