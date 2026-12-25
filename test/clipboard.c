#include <mach/mach.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef void *value;
extern value launch_data_new_string(const char *), launch_msg(value), launch_data_dict_lookup(value, const char *);
extern void launch_data_dict_iterate(value, void (*)(value, const char *, void *), void *);
extern mach_port_t launch_data_get_machport(value);
static mach_port_t set;
static void own(value v, const char *name, void *x) {
  int k = mach_port_move_member(mach_task_self(), launch_data_get_machport(v), set);
  printf("%s %s\n", k ? "MISSED" : "OWNS", name);
}
int main(void) {
  char place[4096];
  snprintf(place, sizeof place, "%s/taken", getenv("SIMULATOR_SHARED_RESOURCES_DIRECTORY"));
  if (!freopen(place, "a", stdout)) return 1;
  static union { mach_msg_header_t head; char bytes[1 << 20]; } m;
  mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_PORT_SET, &set);
  value reply = launch_msg(launch_data_new_string("CheckIn")), names = reply ? launch_data_dict_lookup(reply, "MachServices") : 0;
  if (names) launch_data_dict_iterate(names, own, 0);
  fflush(stdout);
  while (!mach_msg(&m.head, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof m, set, 60000, 0)) {
    printf("ARRIVED id %d%s\n", m.head.msgh_id, memmem(m.bytes, m.head.msgh_size, "dummy", 5) ? " with text" : "");
    fflush(stdout);
  }
}
