#include <xpc/xpc.h>
#include <stdio.h>
#include <fcntl.h>
#ifdef SERVICE
static void open_peer(xpc_connection_t p){
  xpc_connection_set_event_handler(p,^(xpc_object_t e){
    if(xpc_get_type(e)!=XPC_TYPE_DICTIONARY) return;
    xpc_object_t r=xpc_dictionary_create_reply(e);
    xpc_dictionary_set_bool(r,"read",open(SECRET,O_RDONLY)>=0);
    xpc_connection_send_message(p,r);
  });
  xpc_connection_resume(p);
}
int main(){ xpc_main(open_peer); }
#else
int main(){
  xpc_connection_t c=xpc_connection_create("test.pubjail.helper",NULL);
  xpc_connection_set_event_handler(c,^(xpc_object_t e){ (void)e; });
  xpc_connection_resume(c);
  dispatch_semaphore_t s=dispatch_semaphore_create(0);
  __block const char *got="no";
  xpc_connection_send_message_with_reply(c,xpc_dictionary_create(NULL,NULL,0),dispatch_get_global_queue(0,0),^(xpc_object_t r){
    if(xpc_get_type(r)==XPC_TYPE_DICTIONARY) got=xpc_dictionary_get_bool(r,"read")?"yes":"started";
    dispatch_semaphore_signal(s);
  });
  if(dispatch_semaphore_wait(s,dispatch_time(DISPATCH_TIME_NOW,15LL*NSEC_PER_SEC))) got="timeout";
  printf("%s=%s\n",LABEL,got);
  return 0;
}
#endif
