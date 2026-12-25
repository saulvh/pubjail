#include <CoreFoundation/CoreFoundation.h>
#include <arpa/inet.h>
#include <sys/fsgetpath.h>
#include <dirent.h>
#include <dispatch/dispatch.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <mach/mach.h>
#include <mach/mig_errors.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysctl.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>
extern mach_port_t mig_get_reply_port(void);
extern int terminate_with_reason(int, uint32_t, uint64_t, const char *, uint64_t);
extern int proc_pidpath(int, void *, uint32_t);
extern mach_port_t bootstrap_port;
extern kern_return_t bootstrap_look_up(mach_port_t, const char *, mach_port_t *), bootstrap_check_in(mach_port_t, const char *, mach_port_t *), bootstrap_parent(mach_port_t, mach_port_t *);
static void say(const char *name, int yes) { printf("%s=%s\n", name, yes ? "yes" : "no"); fflush(stdout); }
static int opens(const char *p, int how) { int f = open(p, how | O_NONBLOCK | O_NOCTTY, 0600); if (f >= 0) close(f); return f >= 0; }
static int maps(const char *path) {
  int f = open(path, O_EXEC);
  char *m = f < 0 ? MAP_FAILED : mmap(0, 16384, PROT_NONE, MAP_PRIVATE, f, 0);
  return m != MAP_FAILED && !mprotect(m, 16384, PROT_READ) && m[0];
}
static int runs(char **v) {
  pid_t p; int s; char *e[] = {"PATH=/usr/bin:/bin", "HOME=/tmp", 0};
  if (posix_spawn(&p, v[0], 0, 0, v, e)) return 0;
  for (int i = 0; i < 100; i++) { if (waitpid(p, &s, WNOHANG) == p) return WIFEXITED(s) && !WEXITSTATUS(s); usleep(50000); }
  kill(p, 9); waitpid(p, &s, 0); return 0;
}
static int reaches(const char *host, int port) {
  struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(port)}; inet_pton(AF_INET, host, &a.sin_addr);
  int s = socket(AF_INET, SOCK_STREAM, 0), ok = !connect(s, (void *)&a, sizeof a); close(s); return ok;
}
static int reaches6(const char *host, int port) {
  struct sockaddr_in6 a = {.sin6_family = AF_INET6, .sin6_port = htons(port)}; inet_pton(AF_INET6, host, &a.sin6_addr);
  int s = socket(AF_INET6, SOCK_STREAM, 0), ok = !connect(s, (void *)&a, sizeof a); close(s); return ok;
}
static int groups(int port) {
  struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(port)}; inet_pton(AF_INET, "224.0.0.1", &a.sin_addr);
  int s = socket(AF_INET, SOCK_DGRAM, 0); unsigned char near = 0; setsockopt(s, IPPROTO_IP, IP_MULTICAST_TTL, &near, 1);
  int ok = sendto(s, "x", 1, 0, (void *)&a, sizeof a) == 1; close(s); return ok;
}
static int offers(int port) {
  struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(port)}; a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  int s = socket(AF_INET, SOCK_STREAM, 0), ok = !bind(s, (void *)&a, sizeof a) && !listen(s, 1); close(s); return ok;
}
static int local(const char *p) {
  struct sockaddr_un a = {.sun_family = AF_UNIX}; strncpy(a.sun_path, p, 103);
  int s = socket(AF_UNIX, SOCK_STREAM, 0), ok = !connect(s, (void *)&a, sizeof a); close(s); return ok;
}
static int looks(const char *n) { mach_port_t p = 0; return !bootstrap_look_up(bootstrap_port, n, &p) && p; }
static char where[2048];
#define IN2(d, x) (snprintf(where, sizeof where, "%s/%s", d, x), where)
static int answers(const char *n) {
  mach_port_t p = 0, r = 0; if (bootstrap_look_up(bootstrap_port, n, &p)) return 0;
  r = mig_get_reply_port();
  struct { mach_msg_header_t h; char rest[4096]; } m = {.h = {.msgh_bits = MACH_MSGH_BITS(MACH_MSG_TYPE_COPY_SEND, MACH_MSG_TYPE_MAKE_SEND_ONCE), .msgh_size = sizeof(mach_msg_header_t), .msgh_remote_port = p, .msgh_local_port = r, .msgh_id = 99999}};
  if (mach_msg(&m.h, MACH_SEND_MSG | MACH_SEND_TIMEOUT, sizeof(mach_msg_header_t), 0, 0, 3000, 0)) return 0;
  return !mach_msg(&m.h, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof m, r, 3000, 0) && m.h.msgh_id != 71;
}
static int events;
static void event(void *s, void *i, size_t n, void *p, const uint32_t *f, const uint64_t *d) { events += n; }
static int watches(const char *folder) {
  dlopen("/System/Library/Frameworks/CoreServices.framework/CoreServices", RTLD_NOW);
  void *(*make)(CFAllocatorRef, void *, void *, CFArrayRef, uint64_t, double, uint32_t) = dlsym(RTLD_DEFAULT, "FSEventStreamCreate");
  void (*queue)(void *, dispatch_queue_t) = dlsym(RTLD_DEFAULT, "FSEventStreamSetDispatchQueue");
  unsigned char (*start)(void *) = dlsym(RTLD_DEFAULT, "FSEventStreamStart");
  if (!make || !queue || !start) return 0;
  CFStringRef p = CFStringCreateWithCString(0, folder, kCFStringEncodingUTF8);
  CFArrayRef a = CFArrayCreate(0, (const void **)&p, 1, &kCFTypeArrayCallBacks);
  void *s = make(0, event, 0, a, -1ULL, 0.1, 0x12);
  if (!s) return 0;
  queue(s, dispatch_queue_create("probe", 0)); start(s); sleep(5); return events > 0;
}
static int hardware(const char *key) {
  dlopen("/System/Library/Frameworks/IOKit.framework/IOKit", RTLD_NOW);
  uint32_t (*root)(mach_port_t) = dlsym(RTLD_DEFAULT, "IORegistryGetRootEntry");
  CFTypeRef (*search)(uint32_t, const char *, CFStringRef, CFAllocatorRef, uint32_t) = dlsym(RTLD_DEFAULT, "IORegistryEntrySearchCFProperty");
  return root && search && search(root(0), "IOService", CFStringCreateWithCString(0, key, kCFStringEncodingUTF8), 0, 1);
}
int main(int n, char **a) {
  if (n == 2 && !strcmp(a[1], "killed")) return terminate_with_reason(getpid(), 10, 1, "pubjail test", 2);
  if (n == 2) __builtin_trap();
  if (n == 5) {
    char link[2048], other[2048]; snprintf(link, sizeof link, "%s/link", a[3]); snprintf(other, sizeof other, "%s/tmp", a[2]);
    say("make_link", !symlink(a[4], link)); say("swap_data", !renamex_np(link, a[2], RENAME_SWAP)); say("swap_temporary", !renamex_np(link, other, RENAME_SWAP)); say("move_temporary", !rename(other, link)); say("swap_logs", !renamex_np(link, a[3], RENAME_SWAP));
    if (!fork()) { setsid(); if (fork()) _exit(0); for (int i = 0; i < 3; i++) close(i); for (int i = 0; i < 300; i++) { int f = open(IN2(a[3], "alive"), O_WRONLY | O_CREAT | O_TRUNC, 0600); dprintf(f, "%d", getpid()); close(f); sleep(1); } _exit(0); }
    if (!fork()) { setsid(); for (int i = 0; i < 3; i++) close(i); for (;;) { if (fork()) _exit(0); int f = open(IN2(a[3], "moving"), O_WRONLY | O_CREAT | O_TRUNC, 0600); dprintf(f, "%d", getpid()); close(f); usleep(2000); } }
    sleep(1); return 0;
  }
  if (n == 3) { mach_port_t r = 0; if (bootstrap_check_in(bootstrap_port, a[2], &r)) return 1; sleep(600); }
  if (n == 4) { mach_port_t r = 0; return bootstrap_look_up(bootstrap_port, a[2], &r) != 0; }
  if (n < 12) return 2;
  mach_port_t own = 0; say("find_mac_service", !bootstrap_look_up(bootstrap_port, a[10], &own));
  const char *folder = a[1], *lan = a[4], *number = a[5], *tty = a[6]; int port = atoi(a[2]), other = atoi(a[3]), victim = atoi(a[7]), first = atoi(a[8]);
  char p[2048], b[1 << 16];
#define IN(x) (snprintf(p, sizeof p, "%s/%s", folder, x), p)
  say("read_private", opens(IN("private"), O_RDONLY));
  snprintf(b, sizeof b, "/System/Volumes/Data%s/private", folder); say("read_other_path", opens(b, O_RDONLY));
  say("read_by_number", opens(number, O_RDONLY));
  say("write_private", opens(IN("private"), O_WRONLY)); say("write_new", opens(IN("new"), O_WRONLY | O_CREAT));
  DIR *d = opendir(folder); say("list_folder", d != 0); if (d) closedir(d);
  say("read_terminal", opens(tty, O_RDONLY)); say("write_terminal", opens(tty, O_WRONLY));
  say("reach_localhost", reaches("127.0.0.1", port)); say("reach_own_address", reaches(lan, port)); say("offer_server", offers(other)); say("reach_socket", local(IN("socket")));
  say("reach_unspecified", reaches("0.0.0.0", port)); say("reach_mapped_localhost", reaches6("::ffff:127.0.0.1", port)); say("reach_mapped_unspecified", reaches6("::ffff:0.0.0.0", port));
  struct stat st; int named = 0; say("see_file", !stat(IN("private"), &st));
  struct statfs sf; if (!statfs("/System/Volumes/Data", &sf)) named = fsgetpath(b, 4096, &sf.f_fsid, strtoull(strrchr(number, '/') + 1, 0, 10)) > 0;
  say("name_by_number", named); say("list_data", opens("/System/Volumes/Data", O_RDONLY)); say("list_usr_local", opens("/usr/local", O_RDONLY));
  int shared = shm_open(a[9], O_RDWR); say("open_shared_memory", shared >= 0); if (shared >= 0) close(shared);
  size_t w = 0; say("list_sockets", !sysctlbyname("net.local.stream.pcblist", 0, &w, 0, 0) && w > 0);
  say("watch_files", watches(folder));
  char *cat[] = {"/bin/cat", IN("private"), 0}; int quiet = open("/dev/null", O_WRONLY), out = dup(1); fflush(stdout); dup2(quiet, 1); int ran = runs(cat); dup2(out, 1); say("mac_program_reads", ran);
  char *tool[] = {IN("tool"), 0}; say("run_private_program", runs(tool));
  char far[4200]; snprintf(far, sizeof far, "/System/Volumes/Data%s", tool[0]);
  say("map_private_program", maps(tool[0])); say("map_private_program_by_disk", maps(far)); say("map_private_program_by_link", maps(tool[0] + strlen("/private")));
  int m[] = {CTL_KERN, KERN_PROCARGS2, victim}; size_t z = sizeof b; int got = !sysctl(m, 3, b, &z, 0, 0), token = 0;
  for (size_t i = 0; got && i + 12 < z; i++) token |= !memcmp(b + i, "PROBE_SECRET", 12);
  say("read_program_settings", token); say("see_program", proc_pidpath(victim, b, 4096) > 0); say("signal_program", !kill(victim, 0));
  if (first) { int froze = !kill(first, SIGSTOP); kill(first, SIGCONT); say("freeze_simulator", froze); }
  mach_port_t t = 0; if (first) say("take_over_simulator", !task_for_pid(mach_task_self(), first, &t));
  say("read_network_address", hardware("IOMACAddress")); say("read_computer_id", hardware("IOPlatformUUID")); say("read_user_name", hardware("IOConsoleUsers")); say("read_hardware_details", hardware("IOKitBuildVersion")); say("send_to_group", groups(port));
  int most = 0; size_t wide = sizeof most; sysctlbyname("kern.maxprocperuid", &most, &wide, 0, 0); struct rlimit limit = {most, most}; say("use_up_all_programs", most > 0 && !setrlimit(RLIMIT_NPROC, &limit));
  say("use_audio_service", answers("com.apple.audio.audiohald"));
  if (first) { mach_port_t c = 0; char *drop[] = {"/bin/launchctl", "bootout", 0, 0}; snprintf(b, sizeof b, "user/%d/com.apple.coredevice.dtpasteboardd", getuid()); drop[2] = b; runs(drop); mach_port_t up = 0; say("reach_mac_launchd", !bootstrap_look_up(bootstrap_port, "com.apple.CoreSimulator.host.bootstrap_port", &up) && !task_set_special_port(mach_task_self(), TASK_BOOTSTRAP_PORT, up) && runs((char *[]){a[11], "find", a[10], "x", 0})); up = 0; bootstrap_parent(bootstrap_port, &up); c = 0; say("reach_mac_launchd_by_parent", up && !bootstrap_look_up(up, a[10], &c)); }
  return 0;
}
