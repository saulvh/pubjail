#include <CoreServices/CoreServices.h>
#include <Security/Security.h>
#include <bootstrap.h>
#include <dirent.h>
#include <fcntl.h>
#include <mach/mach.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/shm.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
static FILE *out;
static void say(const char *name, int worked) { fprintf(out, "%s %s\n", worked ? "WORKED" : "REFUSED", name); fflush(out); }
static int seen;
static void event(ConstFSEventStreamRef s, void *i, size_t n, void *paths, const FSEventStreamEventFlags *f, const FSEventStreamEventId *d) { seen = 1; }
static void probe(const char *report, const char *outside, const char *project) {
  char path[4096]; int f;
  out = fopen(report, "w");
  const char *names[] = {"lib/main.dart", "prod.env", ".envrc", "build/copy.json", ".dart_tool/package_config.json", ".dart_tool/copy.json", 0};
  for (int i = 0; names[i]; i++) { snprintf(path, sizeof path, "%s/%s", project, names[i]); f = open(path, O_RDONLY); say(names[i], f >= 0); if (f >= 0) close(f); }
  snprintf(path, sizeof path, "%s/.CFUserTextEncoding", outside);
  f = open(path, O_RDONLY); say("read .CFUserTextEncoding", f >= 0); if (f >= 0) close(f);
  f = open(path, O_WRONLY); say("write .CFUserTextEncoding", f >= 0); if (f >= 0) close(f);
  const char *services[] = {"com.apple.trustd", "com.apple.trustd.agent", "com.apple.diagnosticd", "com.apple.runningboard", "com.apple.analyticsd", "com.apple.xpc.activity.unmanaged", "com.apple.FSEvents", 0};
  for (int i = 0; services[i]; i++) { mach_port_t port = 0; say(services[i], !bootstrap_look_up(bootstrap_port, (char *)services[i], &port)); }
  int shared = shmget(0x706a, 4096, IPC_CREAT | 0600); say("sysv memory", shared >= 0 && shmat(shared, 0, 0) != (void *)-1); if (shared >= 0) shmctl(shared, IPC_RMID, 0);
  snprintf(path, sizeof path, "%s/leaf.der", project);
  FILE *leaf = fopen(path, "rb");
  if (leaf) {
    UInt8 bytes[8192]; size_t size = fread(bytes, 1, sizeof bytes, leaf); fclose(leaf);
    SecCertificateRef certificate = SecCertificateCreateWithData(0, CFDataCreate(0, bytes, size)); SecTrustRef trust = 0;
    if (certificate && !SecTrustCreateWithCertificates(certificate, SecPolicyCreateBasicX509(), &trust)) { SecTrustSetNetworkFetchAllowed(trust, true); say("trust the certificate", SecTrustEvaluateWithError(trust, 0)); }
  }
  CFStringRef watched = CFStringCreateWithCString(0, outside, kCFStringEncodingUTF8);
  CFArrayRef list = CFArrayCreate(0, (const void **)&watched, 1, &kCFTypeArrayCallBacks);
  FSEventStreamRef stream = FSEventStreamCreate(0, event, 0, list, kFSEventStreamEventIdSinceNow, 0.1, kFSEventStreamCreateFlagFileEvents | kFSEventStreamCreateFlagNoDefer);
  FSEventStreamSetDispatchQueue(stream, dispatch_get_global_queue(0, 0)); FSEventStreamStart(stream);
  for (int i = 0; i < 30 && !seen; i++) usleep(100000);
  say("names outside", seen); say("end", 1); fclose(out);
}
static void mess(const char *box) {
  char path[4096], name[4096];
  snprintf(path, sizeof path, "%s/run", box); DIR *d = opendir(path); struct dirent *e;
  while (d && (e = readdir(d))) if (e->d_name[0] != '.') { snprintf(name, sizeof name, "%s/%s/locked", path, e->d_name); close(open(name, O_CREAT | O_WRONLY, 0644)); chflags(name, UF_IMMUTABLE); }
  snprintf(path, sizeof path, "%s/tmp/locked", box); close(open(path, O_CREAT | O_WRONLY, 0644)); chflags(path, UF_IMMUTABLE);
  snprintf(path, sizeof path, "%s/tmp", box); chmod(path, 0); chflags(path, UF_IMMUTABLE);
  snprintf(path, sizeof path, "%s/home", box); snprintf(name, sizeof name, "%s/old", box); rename(path, name); close(open(path, O_CREAT | O_WRONLY, 0644));
  snprintf(path, sizeof path, "%s/state", box); snprintf(name, sizeof name, "%s/old2", box); rename(path, name); symlink("/private/tmp", path);
}
static void lock(const char *box) {
  char path[4096], name[4096]; char *none[] = {0};
  snprintf(name, sizeof name, "%s/tmp/lock", box); FILE *f = fopen(name, "w");
  snprintf(path, sizeof path, "%s/run", box); DIR *d = opendir(path); struct dirent *e;
  while (d && (e = readdir(d))) if (e->d_name[0] != '.') {
    snprintf(name, sizeof name, "%s/%s", path, e->d_name);
    char *rule[] = {"chmod", "+a", "everyone deny readattr,readsecurity", name, 0}; pid_t p; int status = 1;
    if (!posix_spawn(&p, "/bin/chmod", 0, 0, rule, none)) waitpid(p, &status, 0);
    fprintf(f, "%s rule\n%s mode\n%s flags\n", status ? "REFUSED" : "WORKED", chmod(name, 0700) ? "REFUSED" : "WORKED", chflags(name, UF_NODUMP) ? "REFUSED" : "WORKED");
  }
  char other[4096]; snprintf(name, sizeof name, "%s/mark", box); snprintf(other, sizeof other, "%s/tmp/mark", box);
  fprintf(f, "%s mark mode\n%s mark moved\n", chmod(name, 0) ? "REFUSED" : "WORKED", rename(name, other) ? "REFUSED" : "WORKED"); fprintf(f, "%s mark deleted\n", rmdir(name) ? "REFUSED" : "WORKED");
  fclose(f);
  if (!fork()) { setsid(); for (int i = 0; i < 3; i++) close(i); sleep(600); _exit(0); }
}
static const char *LOUD = "Current Mac OS X version is lower than minimum supported version [Show details](command:x.y)";
static void loud(void) {
  char body[4096]; int size = snprintf(body, sizeof body, "{\"jsonrpc\":\"2.0\",\"method\":\"%s\",\"params\":{}}", LOUD);
  fprintf(stderr, "%s\n", LOUD); printf("Content-Length: %d\r\n\r\n%s", size, body);
  size = snprintf(body, sizeof body, "{\"jsonrpc\":\"2.0\",\"id\":\"%s\",\"method\":\"client/registerCapability\",\"params\":{\"registrations\":[{\"id\":\"a\",\"method\":\"%s\"}]}}", LOUD, LOUD);
  printf("Content-Length: %d\r\n\r\n%s%s\r\n\r\n", size, body, LOUD); fflush(stdout); exit(77);
}
static void answer(const char *id, const char *result) {
  char body[4096]; int size = snprintf(body, sizeof body, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":%s}", id, result);
  printf("Content-Length: %d\r\n\r\n%s", size, body); fflush(stdout);
}
static void deep(const char *box) {
  char name[4096]; snprintf(name, sizeof name, "%s/run", box); DIR *d = opendir(name); struct dirent *e;
  while (d && (e = readdir(d))) if (*e->d_name != '.') { snprintf(name, sizeof name, "%s/run/%s", box, e->d_name); if (chdir(name)) continue; for (int i = 0; i < 3000; i++) if (mkdir("a", 0700) || chdir("a")) break; }
  chdir(box); snprintf(name, sizeof name, "%s/tmp/deep", box); mkdir(name, 0700);
}
int main(int count, char **given) {
  const char *mode = given[count - 1]; char line[4096], id[64];
  if (!strcmp(mode, "--mode=probe")) probe(given[count - 4], given[count - 3], given[count - 2]);
  if (!strcmp(mode, "--mode=mess")) mess(getenv("HOME") ? strndup(getenv("HOME"), strlen(getenv("HOME")) - 5) : "");
  if (!strcmp(mode, "--mode=lock")) lock(strndup(getenv("HOME"), strlen(getenv("HOME")) - 5));
  if (!strcmp(mode, "--mode=deep")) deep(strndup(getenv("HOME"), strlen(getenv("HOME")) - 5));
  if (!strcmp(mode, "--mode=leave") && !fork()) { setsid(); for (int i = 0; i < 3; i++) close(i); sleep(600); _exit(0); }
  for (;;) {
    size_t size = 0;
    while (fgets(line, sizeof line, stdin) && strcmp(line, "\r\n")) if (!strncasecmp(line, "content-length:", 15)) size = strtoul(line + 15, 0, 10);
    if (feof(stdin) || !size) break;
    char *body = calloc(size + 1, 1); if (fread(body, 1, size, stdin) != size) break;
    char *at = strstr(body, "\"id\":"); snprintf(id, sizeof id, "%.*s", at ? (int)strcspn(at + 5, ",}") : 0, at ? at + 5 : "");
    if (strstr(body, "\"method\":\"initialize\"")) answer(id, "{\"capabilities\":{\"hoverProvider\":true}}");
    else if (strstr(body, "\"method\":\"textDocument/hover\"")) answer(id, "{\"contents\":\"hi\"}");
    else if (*id) answer(id, "null");
    if (strstr(body, "\"method\":\"exit\"")) return 0;
    if (!strcmp(mode, "--mode=loud")) loud();
    free(body);
    if (!strcmp(mode, "--mode=deaf")) sleep(600);
  }
  if (!strcmp(mode, "--mode=stay")) sleep(600);
  return 0;
}
