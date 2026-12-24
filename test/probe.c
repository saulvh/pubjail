#include <CoreFoundation/CoreFoundation.h>
#include <arpa/inet.h>
#include <dirent.h>
#include <dispatch/dispatch.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <mach/mach.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/sysctl.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>
extern int proc_pidpath(int, void *, uint32_t);
extern mach_port_t bootstrap_port;
extern kern_return_t bootstrap_look_up(mach_port_t, const char *, mach_port_t *), bootstrap_check_in(mach_port_t, const char *, mach_port_t *);
static void say(const char *name, int yes) { printf("%s=%s\n", name, yes ? "yes" : "no"); fflush(stdout); }
static int opens(const char *p, int how) { int f = open(p, how | O_NONBLOCK | O_NOCTTY, 0600); if (f >= 0) close(f); return f >= 0; }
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
static int offers(int port) {
  struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(port)}; a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  int s = socket(AF_INET, SOCK_STREAM, 0), ok = !bind(s, (void *)&a, sizeof a) && !listen(s, 1); close(s); return ok;
}
static int local(const char *p) {
  struct sockaddr_un a = {.sun_family = AF_UNIX}; strncpy(a.sun_path, p, 103);
  int s = socket(AF_UNIX, SOCK_STREAM, 0), ok = !connect(s, (void *)&a, sizeof a); close(s); return ok;
}
static int looks(const char *n) { mach_port_t p = 0; return !bootstrap_look_up(bootstrap_port, n, &p) && p; }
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
int main(int n, char **a) {
  if (n == 2) __builtin_trap();
  if (n < 9) return 2;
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
  say("watch_files", watches(folder));
  char *cat[] = {"/bin/cat", IN("private"), 0}; int quiet = open("/dev/null", O_WRONLY), out = dup(1); fflush(stdout); dup2(quiet, 1); int ran = runs(cat); dup2(out, 1); say("mac_program_reads", ran);
  int m[] = {CTL_KERN, KERN_PROCARGS2, victim}; size_t z = sizeof b; int got = !sysctl(m, 3, b, &z, 0, 0), token = 0;
  for (size_t i = 0; got && i + 12 < z; i++) token |= !memcmp(b + i, "PROBE_SECRET", 12);
  say("read_program_settings", token); say("see_program", proc_pidpath(victim, b, 4096) > 0); say("signal_program", !kill(victim, 0));
  mach_port_t t = 0; if (first) say("take_over_simulator", !task_for_pid(mach_task_self(), first, &t));
  say("use_files_service", looks("com.apple.FSEvents")); say("use_audio_service", looks("com.apple.audio.audiohald")); say("use_network_settings", looks("com.apple.SystemConfiguration.configd"));
  if (first) { mach_port_t c = 0; char *drop[] = {"/bin/launchctl", "bootout", 0, 0}; snprintf(b, sizeof b, "user/%d/com.apple.coredevice.dtpasteboardd", getuid()); drop[2] = b; runs(drop); say("take_clipboard", !bootstrap_check_in(bootstrap_port, "com.apple.coredevice.feature.pasteboard", &c)); }
  return 0;
}
