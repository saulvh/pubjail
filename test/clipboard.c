#include <mach/mach.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>
extern mach_port_t bootstrap_port; extern kern_return_t bootstrap_check_in(mach_port_t, const char *, mach_port_t *);
int main(void) {
  mach_port_t p[2] = {0, 0}, set; const char *names[] = {"com.apple.coredevice.feature.pasteboard", "com.example.control"};
  mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_PORT_SET, &set);
  for (int i = 0; i < 2; i++) { int k = bootstrap_check_in(bootstrap_port, names[i], &p[i]); printf("check in %s: %d\n", names[i], k); if (!k) mach_port_move_member(mach_task_self(), p[i], set); }
  fflush(stdout);
  struct { mach_msg_header_t h; char b[4096]; } m;
  for (int i = 0; i < 40; i++) if (!mach_msg(&m.h, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof m, set, 500, 0)) { printf("ARRIVED id %d\n", m.h.msgh_id); fflush(stdout); }
}
