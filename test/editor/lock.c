#include <fcntl.h>
#include <stdio.h>
#include <sys/file.h>
#include <unistd.h>
static void say(const char *name, int result) { printf("%s %s\n", name, result < 0 ? "refused" : "worked"); }
int main(int count, char **given) {
  int file = open(given[1], O_RDONLY), own = open(given[2], O_CREAT | O_RDWR, 0600);
  struct flock range = {.l_type = F_RDLCK, .l_whence = SEEK_SET};
  if (count < 3 || file < 0 || own < 0) return 1;
  say("shared", flock(file, LOCK_SH | LOCK_NB));
  say("exclusive", flock(file, LOCK_EX | LOCK_NB));
  flock(file, LOCK_UN);
  say("range", fcntl(file, F_SETLK, &range));
  say("own", flock(own, LOCK_EX | LOCK_NB));
  say("extents", fcntl(file, 110, own));
  return 0;
}
