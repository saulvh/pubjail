#include <IOKit/IOKitLib.h>
#include <net/route.h>
#include <pwd.h>
#include <stdio.h>
#include <sys/socket.h>
#include <sys/sysctl.h>
static void entry(const char *name, const char *path, const char *key) {
  io_registry_entry_t e = path ? IORegistryEntryFromPath(kIOMainPortDefault, path) : IOServiceGetMatchingService(kIOMainPortDefault, IOServiceMatching("IOPlatformExpertDevice"));
  CFStringRef k = key ? CFStringCreateWithCString(NULL, key, kCFStringEncodingUTF8) : NULL;
  CFMutableDictionaryRef all = NULL;
  CFTypeRef one = k ? IORegistryEntryCreateCFProperty(e, k, NULL, 0) : NULL;
  if (one || (!k && !IORegistryEntryCreateCFProperties(e, &all, NULL, 0) && all && CFDictionaryGetCount(all))) puts(name);
}
static void net(const char *name, int family, int what, int flags) {
  int mib[] = {CTL_NET, PF_ROUTE, 0, family, what, flags};
  size_t size = 0;
  if (!sysctl(mib, 6, NULL, &size, NULL, 0) && size) puts(name);
}
int main(void) {
  entry("serial", NULL, "IOPlatformSerialNumber");
  entry("identity", NULL, "IOPlatformUUID");
  entry("firmware", "IODeviceTree:/options", NULL);
  net("routes", 0, NET_RT_DUMP, 0);
  net("interfaces", 0, NET_RT_IFLIST, 0);
  int users = 0;
  for (struct passwd *p; (p = getpwent());) users += p->pw_uid > 500;
  if (users) puts("users");
  return 0;
}
