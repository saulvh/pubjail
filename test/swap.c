#include <copyfile.h>
#include <fcntl.h>
#include <mach-o/dyld.h>
#include <mach/mach.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/clonefile.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/xattr.h>
#include <unistd.h>
extern int __mac_syscall(const char *, int, void *), os_fault_with_payload(uint32_t, uint64_t, void *, uint32_t, const char *, uint64_t);
static char here[2048];
static char *at(const char *n) {
  static char b[8][3000];
  static int i;
  char *r = b[i++ % 8];
  snprintf(r, 3000, "%s/%s", here, n);
  return r;
}
int main(void) {
  uint32_t size = sizeof here;
  if (_NSGetExecutablePath(here, &size)) return 1;
  *strrchr(here, '/') = 0;
  FILE *out = fopen(at("result"), "w");
  int f = open(at("open"), O_WRONLY | O_CREAT, 0755);
  write(f, "x", 1);
  fprintf(out, "remove %d\n", !fremovexattr(f, "com.apple.quarantine", 0));
  fprintf(out, "change %d\n", !fsetxattr(f, "com.apple.quarantine", "0000;0;x;", 9, 0, 0));
  close(f);
  mkdir(at("folder"), 0755);
  f = open(at("mapped"), O_RDWR | O_CREAT, 0755);
  ftruncate(f, 4096);
  char *p = mmap(0, 4096, PROT_READ | PROT_WRITE, MAP_SHARED, f, 0);
  if (p != MAP_FAILED) p[0] = 1;
  close(f);
  clonefile(at("open"), at("clone"), 0);
  copyfile(at("open"), at("copy"), 0, COPYFILE_DATA);
  char given[3000];
  snprintf(given, sizeof given, "%s/../incoming/swap.app", getenv("SIMULATOR_SHARED_RESOURCES_DIRECTORY"));
  fprintf(out, "read %d\n", !access(given, R_OK));
  fprintf(out, "clone %d\n", !clonefile(given, at("whole"), 0));
  struct stat now;
  const char *data = getenv("SIMULATOR_SHARED_RESOURCES_DIRECTORY");
  int seen = !stat(data, &now), lock = !chmod(data, now.st_mode & 07777) + !chflags(data, now.st_flags);
  fprintf(out, "seen %d\nlock %d\n", seen, lock);
  struct { uint64_t pid; const char *name; uint64_t none; const char *title, *path; uint64_t rest[3], kind; } mark = {0, "", 0, "", "", {0}, 2};
  fprintf(out, "unmark %d\n", !__mac_syscall("Quarantine", 87, &mark));
  f = open(at("after"), O_WRONLY | O_CREAT, 0755);
  write(f, "x", 1);
  close(f);
  fprintf(out, "report %d\n", !task_set_exception_ports(mach_task_self(), EXC_MASK_CRASH, MACH_PORT_NULL, EXCEPTION_DEFAULT | MACH_EXCEPTION_CODES, THREAD_STATE_NONE));
  fprintf(out, "swap %d\n", !rename(at("mac"), at("swap")) && !rename(at("mac.plist"), at("Info.plist")));
  fclose(out);
  sleep(2);
  os_fault_with_payload(18, 7, "x", 1, "pubjail", 0);
  sleep(8);
  abort();
}
