/* SPDX-License-Identifier: MIT */
static struct vk_device dev;
static struct vk_sync_type binary={.size=sizeof(struct vk_sync),.features=31,.reset=binary_reset};
static struct vk_sync_timeline_type type={.sync={.init=vk_sync_timeline_init},.point_sync_type=&binary};
static struct vk_sync_timeline tl;
static uint64_t cases,cycles,interleavings;
static void setup(void) {CHECK(!svc.live);memset(&svc,0,sizeof(svc));tl=(struct vk_sync_timeline){.sync={.type=&type.sync}};CHECK(vk_sync_timeline_init(&dev,&tl.sync,0)==VK_SUCCESS);}
static struct vk_sync_timeline_point *point(uint64_t v) {struct vk_sync_timeline_point *p=NULL;CHECK(vk_sync_timeline_alloc_point(&dev,&tl,v,&p)==VK_SUCCESS);return p;}
static void install(struct vk_sync_timeline_point *p) {CHECK(vk_sync_timeline_point_install(&dev,p)==VK_SUCCESS);}
static void finish(void) {vk_sync_timeline_finish(&dev,&tl.sync);CHECK(!svc.live && svc.allocs==svc.frees);}
static VkResult gc(bool drain) {mtx_lock(&tl.state->mutex);VkResult r=vk_sync_timeline_gc_locked(&dev,tl.state,drain);mtx_unlock(&tl.state->mutex);return r;}
static void install_hook(void) {CHECK(!tl.state->mutex.held);struct vk_sync_timeline_point *p=point(7);p->sync.payload=1;install(p);interleavings++;}
static struct vk_sync_timeline_point *waiting;
static void waiter_hook(void) {
 CHECK(!tl.state->mutex.held && waiting->refcount==2 && waiting->pending);
 uint64_t waits=svc.waits;CHECK(gc(false)==VK_SUCCESS && svc.waits==waits && waiting->pending);
 /* Another waiter drains completion while the first waiter still owns its reference. */
 waiting->sync.payload=1;CHECK(gc(true)==VK_SUCCESS && !waiting->pending && waiting->refcount==1);
 CHECK(tl.state->highest_past==waiting->value);interleavings++;
}
static void lifecycle(void) {
 setup();struct vk_sync_timeline_point *a=point(1),*b=point(2);install(a);install(b);
 b->sync.payload=1;CHECK(gc(false)==VK_SUCCESS && tl.state->highest_past==0);cases++;
 struct vk_sync_timeline_point *wait=NULL;CHECK(vk_sync_timeline_get_point(&dev,&tl,1,&wait)==VK_SUCCESS && wait==a);
 a->sync.payload=1;uint64_t waits=svc.waits;CHECK(gc(false)==VK_SUCCESS && svc.waits==waits && a->pending);cases++;
 CHECK(gc(true)==VK_SUCCESS && tl.state->highest_past==2 && a->refcount==1 && !a->pending);cases++;
 vk_sync_timeline_point_unref(&dev,wait);CHECK(tl.state->refcount==1);
 wait=(void *)(uintptr_t)1;CHECK(vk_sync_timeline_get_point(&dev,&tl,2,&wait)==VK_SUCCESS && !wait);cases++;
 CHECK(vk_sync_timeline_get_point(&dev,&tl,3,&wait)==VK_NOT_READY);cases++;
 uint64_t value=0;CHECK(vk_sync_timeline_get_value(&dev,&tl.sync,&value)==VK_SUCCESS && value==2);finish();
 setup();CHECK(vk_sync_timeline_wait(&dev,&tl.sync,0,VK_SYNC_WAIT_COMPLETE,1)==VK_SUCCESS);cases++;
 CHECK(vk_sync_timeline_wait(&dev,&tl.sync,7,VK_SYNC_WAIT_COMPLETE,1)==VK_TIMEOUT);cases++;
 svc.condition_hook=install_hook;CHECK(vk_sync_timeline_wait(&dev,&tl.sync,7,VK_SYNC_WAIT_PENDING,1)==VK_SUCCESS && tl.state->highest_past==0);cases++;
 CHECK(vk_sync_timeline_wait(&dev,&tl.sync,7,VK_SYNC_WAIT_COMPLETE,1)==VK_SUCCESS);finish();
 setup();waiting=point(1);install(waiting);svc.wait_hook=waiter_hook;
 CHECK(vk_sync_timeline_wait(&dev,&tl.sync,1,VK_SYNC_WAIT_COMPLETE,1)==VK_SUCCESS && tl.state->refcount==1);cases++;finish();
 /* Finish drains pending ownership but a point reference keeps state alive. */
 setup();a=point(1);install(a);CHECK(vk_sync_timeline_get_point(&dev,&tl,1,&wait)==VK_SUCCESS);
 a->sync.payload=1;vk_sync_timeline_finish(&dev,&tl.sync);CHECK(svc.live==2 && !svc.destroys);
 vk_sync_timeline_point_unref(&dev,wait);CHECK(!svc.live && svc.destroys==1);cases++;
}
static void failures(void) {
 for(unsigned mode=0;mode<3;mode++) {CHECK(!svc.live);memset(&svc,0,sizeof(svc));tl=(struct vk_sync_timeline){.sync={.type=&type.sync}};
 svc.fail_alloc=mode==0;svc.fail_mutex=mode==1;svc.fail_cond=mode==2;
 CHECK(vk_sync_timeline_init(&dev,&tl.sync,0)!=VK_SUCCESS && !svc.live && !tl.state);cases++;}
 setup();struct vk_sync_timeline_point *a=point(1);install(a);svc.wait_error=VK_ERROR_DEVICE_LOST;
 CHECK(gc(false)==VK_ERROR_DEVICE_LOST && a->pending && tl.state->highest_past==0);cases++;
 CHECK(vk_sync_timeline_wait(&dev,&tl.sync,1,VK_SYNC_WAIT_COMPLETE,1)==VK_ERROR_DEVICE_LOST && a->refcount==1);cases++;
 svc.wait_error=0;a->sync.payload=1;finish();
 setup();svc.fail_timedwait=true;CHECK(vk_sync_timeline_wait(&dev,&tl.sync,5,VK_SYNC_WAIT_COMPLETE,1)==VK_ERROR_UNKNOWN);svc.fail_timedwait=false;cases++;
 CHECK(vk_sync_timeline_signal(&dev,&tl.sync,5)==VK_SUCCESS);CHECK(vk_sync_timeline_signal(&dev,&tl.sync,5)==VK_ERROR_DEVICE_LOST);cases++;
 svc.fail_broadcast=true;a=point(6);CHECK(vk_sync_timeline_point_install(&dev,a)==VK_ERROR_UNKNOWN && a->pending && tl.state->highest_pending==6);cases++;
 svc.fail_broadcast=false;a->sync.payload=1;finish();
}
static void warm(void) {
 setup();uint64_t initial_allocs=0;
 for(uint64_t i=1;i<=10000;i++) {struct vk_sync_timeline_point *p=point(i);install(p);
  CHECK(gc(false)==VK_SUCCESS && tl.state->highest_past==i-1);p->sync.payload=1;
  CHECK(gc(false)==VK_SUCCESS && tl.state->highest_past==i && tl.state->refcount==1);
  if(i==1)initial_allocs=svc.allocs;CHECK(svc.allocs==initial_allocs);cycles++;}
 CHECK(svc.resets==9999);finish();
}
int main(void) {lifecycle();failures();warm();printf("{\"lifecycle_failure_cases\":%"PRIu64",\"warm_pending_gc_cycles\":%"PRIu64",\"lock_drop_interleavings\":%"PRIu64",\"leaked_objects\":0}\n",cases,cycles,interleavings);return 0;}
