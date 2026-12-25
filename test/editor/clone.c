#include <fcntl.h>
#include <libgen.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>
#include <sys/clonefile.h>
#include <sys/xattr.h>
#include <unistd.h>
static char to[PATH_MAX], secret[PATH_MAX];
static const char *spot(const char *out, const char *name) {
  snprintf(to, sizeof to, "%s/%s", out, name);
  return to;
}
static void tell(const char *name, int result) { printf("%s %s\n", name, result < 0 ? "REFUSED" : "WORKED"); }
int main(int count, char **given) {
  char *from = given[1], *out = given[2], parent[PATH_MAX], last[PATH_MAX], value[256];
  strlcpy(parent, from, sizeof parent);
  strlcpy(last, from, sizeof last);
  int top = open(dirname(parent), O_SEARCH | O_DIRECTORY), event = open(from, O_EVTONLY), plain = open(from, O_RDONLY);
  tell("path", clonefile(from, spot(out, "path"), 0));
  tell("nofollow", clonefile(from, spot(out, "nofollow"), CLONE_NOFOLLOW));
  tell("at", clonefileat(top, basename(last), AT_FDCWD, spot(out, "at"), 0));
  tell("event", fclonefileat(event, AT_FDCWD, spot(out, "event"), 0));
  tell("open", fclonefileat(plain, AT_FDCWD, spot(out, "open"), 0));
  snprintf(secret, sizeof secret, "%s/.env", from);
  tell("note", (int)getxattr(secret, "user.dummy", value, sizeof value, 0, 0));
  tell("fork", (int)getxattr(secret, "com.apple.ResourceFork", value, sizeof value, 0, 0));
  snprintf(secret, sizeof secret, "%s/seen.dart", from);
  tell("seen", (int)getxattr(secret, "user.dummy", value, sizeof value, 0, 0));
  return 0;
}
