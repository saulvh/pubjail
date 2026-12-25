#import <Foundation/Foundation.h>
#import <libproc.h>
#import <dlfcn.h>
#import <mach/mach.h>
#import <objc/message.h>
#import <poll.h>
#import <pthread.h>
#import <signal.h>
static mach_port_t held;
static pid_t first;
static struct proc_bsdinfo started;
static void stop(void) {
  struct proc_bsdinfo now;
  if (proc_pidinfo(first, PROC_PIDTBSDINFO, 0, &now, sizeof now) == sizeof now && now.pbi_start_tvsec == started.pbi_start_tvsec && now.pbi_start_tvusec == started.pbi_start_tvusec) kill(first, SIGKILL);
}
static _Atomic int waited;
static const char *_Atomic asked = "";
static void *watch(void *x) {
  for (;; usleep(200000)) if (++waited > 15) { stop(); printf("%s\n", asked); fflush(stdout); _exit(9); }
}
static void *refuse(void *x) {
  static union { mach_msg_header_t head; char bytes[1 << 20]; } m;
  for (;;) if (mach_msg(&m.head, MACH_RCV_MSG, 0, sizeof m, held, MACH_MSG_TIMEOUT_NONE, MACH_PORT_NULL) == KERN_SUCCESS) mach_msg_destroy(&m.head);
}
static BOOL gone_soon(id device, NSString *name) {
  NSError *e = nil;
  for (int i = 0; i < 100; i++) {
    mach_port_t p = ((mach_port_t (*)(id, SEL, id, NSError **))objc_msgSend)(device, sel_registerName("lookup:error:"), name, &e);
    if (!p) return YES;
    mach_port_deallocate(mach_task_self(), p);
    usleep(200000);
  }
  return NO;
}
int main(int n, char **a) { @autoreleasepool {
  if (n < 5 || !dlopen("/Library/Developer/PrivateFrameworks/CoreSimulator.framework/CoreSimulator", RTLD_NOW)) return 2;
  NSError *e = nil;
  id context = ((id (*)(id, SEL, id, NSError **))objc_msgSend)(NSClassFromString(@"SimServiceContext"), sel_registerName("sharedServiceContextForDeveloperDir:error:"), @(a[1]), &e);
  id set = ((id (*)(id, SEL, NSError **))objc_msgSend)(context, sel_registerName("defaultDeviceSetWithError:"), &e), device = nil;
  for (id d in [set valueForKey:@"devices"]) if ([[[d valueForKey:@"UDID"] UUIDString] isEqualToString:@(a[2])]) device = d;
  NSDictionary *names = [[device valueForKey:@"runtime"] valueForKey:@"requiredHostServices"];
  if (!device || ![names isKindOfClass:NSDictionary.class]) return 3;
  NSMutableArray *gone = [names.allKeys mutableCopy];
  for (int i = 4; i < n; i++) [gone addObject:@(a[i])];
  for (NSString *name in gone) {
    ((BOOL (*)(id, SEL, id, NSError **))objc_msgSend)(device, sel_registerName("unregisterService:error:"), name, &e);
    if (!gone_soon(device, name)) { printf("%s\n", name.UTF8String); return 4; }
  }
  mach_port_t own[n];
  mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_PORT_SET, &held);
  for (int i = 4; i < n; i++) {
    mach_port_t p = 0;
    mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &p);
    mach_port_insert_right(mach_task_self(), p, p, MACH_MSG_TYPE_MAKE_SEND);
    mach_port_insert_member(mach_task_self(), p, held);
    own[i] = p;
    if (!((BOOL (*)(id, SEL, mach_port_t, id, NSError **))objc_msgSend)(device, sel_registerName("registerPort:service:error:"), p, @(a[i]), &e)) { printf("%s\n", a[i]); return 5; }
  }
  pthread_t t;
  if (pthread_create(&t, 0, refuse, 0)) return 6;
  first = atoi(a[3]);
  if (proc_pidinfo(first, PROC_PIDTBSDINFO, 0, &started, sizeof started) != sizeof started) return 6;
  NSArray *clipboard = @[@"com.apple.CoreSimulator.SimPasteboardInterface", @"com.apple.coredevice.feature.pasteboard"];
  for (NSString *name in clipboard) {
    ((BOOL (*)(id, SEL, id, NSError **))objc_msgSend)(device, sel_registerName("unregisterService:error:"), name, &e);
    if (!((BOOL (*)(id, SEL, mach_port_t, id, NSError **))objc_msgSend)(device, sel_registerName("registerPort:service:error:"), own[4], name, &e) || ((mach_port_t (*)(id, SEL, id, NSError **))objc_msgSend)(device, sel_registerName("lookup:error:"), name, &e) != own[4]) { printf("%s\n", name.UTF8String); return 5; }
  }
  ((mach_port_t (*)(id, SEL, id, NSError **))objc_msgSend)(device, sel_registerName("lookup:error:"), @"com.example.pubjail.close", &e);
  for (NSString *name in clipboard) if (!gone_soon(device, name)) { printf("%s\n", name.UTF8String); return 8; }
  if (pthread_create(&t, 0, watch, 0)) return 6;
  printf("ready\n"); fflush(stdout);
  struct pollfd end = {0, POLLIN, 0};
  for (; !poll(&end, 1, 500);) @autoreleasepool {
    waited = 0;
    for (int i = 4; i < n; i++) {
      asked = a[i];
      mach_port_t p = ((mach_port_t (*)(id, SEL, id, NSError **))objc_msgSend)(device, sel_registerName("lookup:error:"), @(a[i]), &e);
      if (p == own[i]) { mach_port_deallocate(mach_task_self(), p); continue; }
      stop();
      return 7;
    }
  }
  stop();
} return 0; }
