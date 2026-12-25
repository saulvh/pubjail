#include <fcntl.h>
#include <stdio.h>
#include <sys/mman.h>
#include <unistd.h>
int main(int count, char **given) {
  for (int i = 1; i < count; i++) {
    int f = open(given[i], O_EXEC);
    char *m = f < 0 ? MAP_FAILED : mmap(0, 16384, PROT_NONE, MAP_PRIVATE, f, 0);
    if (m != MAP_FAILED && !mprotect(m, 16384, PROT_READ) && m[0] == '#') printf("mapped %d\n", i);
    if (!access(given[i], F_OK)) printf("exists %d\n", i);
  }
  return 0;
}
