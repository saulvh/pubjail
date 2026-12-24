#import <Foundation/Foundation.h>
#import <dlfcn.h>
#import <mach/mach.h>
#import <objc/message.h>
int main(int n, char **a) { @autoreleasepool {
  if (n < 4 || !dlopen("/Library/Developer/PrivateFrameworks/CoreSimulator.framework/CoreSimulator", RTLD_NOW)) return 2;
  NSError *e = nil;
  id context = ((id (*)(id, SEL, id, NSError **))objc_msgSend)(NSClassFromString(@"SimServiceContext"), sel_registerName("sharedServiceContextForDeveloperDir:error:"), @(a[1]), &e);
  id set = ((id (*)(id, SEL, NSError **))objc_msgSend)(context, sel_registerName("defaultDeviceSetWithError:"), &e), device = nil;
  for (id d in [set valueForKey:@"devices"]) if ([[[d valueForKey:@"UDID"] UUIDString] isEqualToString:@(a[2])]) device = d;
  NSDictionary *names = [[device valueForKey:@"runtime"] valueForKey:@"requiredHostServices"];
  if (!device || ![names isKindOfClass:NSDictionary.class]) return 3;
  for (NSString *name in names) {
    ((BOOL (*)(id, SEL, id, NSError **))objc_msgSend)(device, sel_registerName("unregisterService:error:"), name, &e);
    if (((mach_port_t (*)(id, SEL, id, NSError **))objc_msgSend)(device, sel_registerName("lookup:error:"), name, &e)) { printf("%s\n", name.UTF8String); return 4; }
  }
  for (int i = 3; i < n; i++) {
    mach_port_t p = 0;
    mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &p);
    mach_port_insert_right(mach_task_self(), p, p, MACH_MSG_TYPE_MAKE_SEND);
    if (!((BOOL (*)(id, SEL, mach_port_t, id, NSError **))objc_msgSend)(device, sel_registerName("registerPort:service:error:"), p, @(a[i]), &e)) { printf("%s\n", a[i]); return 5; }
  }
  printf("ready\n"); fflush(stdout);
  char c;
  while (read(0, &c, 1) > 0);
} return 0; }
