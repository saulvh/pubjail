#include <fcntl.h>
#include <mach-o/dyld.h>
#include <signal.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
extern int __mac_syscall(const char *, int, void *);
static void leave(int n) { _exit(128 + n); }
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
    if (n <= 0 || n == sizeof rules || __mac_syscall("Sandbox", 0, &p)) _exit(97);
    close(f);
  } else if (strstr(path, "/Containers/Bundle/Application/")) {
    int f = log ? open(log, O_WRONLY | O_NOCTTY) : -1;
    if (f >= 0) { dup2(f, 1); dup2(f, 2); if (f > 2) close(f); }
  } else {
    int all[] = {SIGABRT, SIGTRAP, SIGILL, SIGSEGV, SIGBUS, SIGFPE, SIGSYS};
    for (int i = 0; i < 7; i++) signal(all[i], leave);
  }
}
