/* SPDX-License-Identifier: MIT
 * Deterministic host services for unchanged Mesa timeline functions.
 * The generated fixture prepends the complete original Intel notice.
 */
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <inttypes.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"timeline:%d: %s\n",__LINE__,#x); exit(1); } } while(0)
#define container_of(p,t,m) ((t *)((char *)(p)-offsetof(t,m)))
#define unlikely(x) (x)
#define ASSERTED
#define p_atomic_inc(p) (++*(p))
#define p_atomic_read(p) (*(p))
#define p_atomic_set(p,v) (*(p)=(v))
#define p_atomic_dec_return(p) (--*(p))
#define VK_SUCCESS 0
#define VK_NOT_READY 1
#define VK_TIMEOUT 2
#define VK_ERROR_OUT_OF_HOST_MEMORY (-1)
#define VK_ERROR_DEVICE_LOST (-4)
#define VK_ERROR_UNKNOWN (-13)
#define VK_SYSTEM_ALLOCATION_SCOPE_DEVICE 1
enum vk_sync_features { VK_SYNC_FEATURE_BINARY=1, VK_SYNC_FEATURE_GPU_WAIT=2,
 VK_SYNC_FEATURE_GPU_MULTI_WAIT=4, VK_SYNC_FEATURE_CPU_WAIT=8, VK_SYNC_FEATURE_CPU_RESET=16 };
enum vk_sync_wait_flags { VK_SYNC_WAIT_COMPLETE=1, VK_SYNC_WAIT_PENDING=2 };
enum {thrd_success=0,thrd_error=1,thrd_timedout=2,mtx_plain=0};
typedef int VkResult;
typedef struct { bool held,live; } mtx_t;
struct u_cnd_monotonic { bool live; };
struct vk_device { int alloc; };
struct vk_sync;
struct vk_sync_type { size_t size; unsigned features;
 VkResult (*init)(struct vk_device *,struct vk_sync *,uint64_t);
 VkResult (*reset)(struct vk_device *,struct vk_sync *); };
struct vk_sync { const struct vk_sync_type *type; uint64_t payload; };
struct list_head { struct list_head *prev,*next; };
static void list_inithead(struct list_head *h) {h->next=h->prev=h;}
static bool list_is_empty(const struct list_head *h) {return h->next==h;}
static void list_add(struct list_head *e,struct list_head *h) { e->next=h->next;e->prev=h;h->next->prev=e;h->next=e; }
static void list_addtail(struct list_head *e,struct list_head *h) {list_add(e,h->prev);}
static void list_del(struct list_head *e) {e->prev->next=e->next;e->next->prev=e->prev;e->next=e->prev=NULL;}
#define list_first_entry(h,t,m) container_of((h)->next,t,m)
#define list_for_each_entry(t,p,h,m) \
 for(struct list_head *_n=(h)->next;_n!=(h);_n=_n->next) \
 for(t *p=container_of(_n,t,m);p;p=NULL)
#define list_for_each_entry_safe(t,p,h,m) \
 for(struct list_head *_n=(h)->next,*_after;_n!=(h) && ((_after=_n->next),1);_n=_after) \
 for(t *p=container_of(_n,t,m);p;p=NULL)
struct vk_sync_timeline_state {mtx_t mutex;struct u_cnd_monotonic cond;
 uint64_t highest_past,highest_pending;uint32_t refcount;struct list_head pending_points,free_points;};
struct vk_sync_timeline_point {struct vk_sync_timeline_state *timeline_state;struct list_head link;
 uint64_t value;int refcount;bool pending;struct vk_sync sync;};
struct vk_sync_timeline_type {struct vk_sync_type sync;const struct vk_sync_type *point_sync_type;};
struct vk_sync_timeline {struct vk_sync sync;struct vk_sync_timeline_state *state;};
VkResult vk_sync_timeline_init(struct vk_device *,struct vk_sync *,uint64_t);
static struct {uint64_t allocs,frees,live,finishes,waits,resets,destroys,broadcasts;
 bool fail_alloc,fail_init,fail_reset,fail_mutex,fail_cond,fail_broadcast,fail_timedwait;
 VkResult wait_error;void (*condition_hook)(void);void (*wait_hook)(void);} svc;
static int mtx_init(mtx_t *m,int kind) {CHECK(kind==mtx_plain);if(svc.fail_mutex)return thrd_error;*m=(mtx_t){.live=true};return thrd_success;}
static void mtx_lock(mtx_t *m) {CHECK(m->live && !m->held);m->held=true;}
static void mtx_unlock(mtx_t *m) {CHECK(m->live && m->held);m->held=false;}
static void mtx_destroy(mtx_t *m) {CHECK(m->live && !m->held);m->live=false;svc.destroys++;}
static int u_cnd_monotonic_init(struct u_cnd_monotonic *c) {if(svc.fail_cond)return thrd_error;c->live=true;return thrd_success;}
static void u_cnd_monotonic_destroy(struct u_cnd_monotonic *c) {CHECK(c->live);c->live=false;}
static int u_cnd_monotonic_broadcast(struct u_cnd_monotonic *c) {CHECK(c->live);svc.broadcasts++;return svc.fail_broadcast?thrd_error:thrd_success;}
static int u_cnd_monotonic_timedwait(struct u_cnd_monotonic *c,mtx_t *m,const struct timespec *ts) {
 CHECK(c->live && ts);mtx_unlock(m);void (*hook)(void)=svc.condition_hook;svc.condition_hook=NULL;
 if(hook)hook();mtx_lock(m);return svc.fail_timedwait?thrd_error:(hook?thrd_success:thrd_timedout);
}
static void timespec_from_nsec(struct timespec *ts,uint64_t n) {ts->tv_sec=n/1000000000;ts->tv_nsec=n%1000000000;}
static void *vk_zalloc(int *a,size_t size,size_t align,int scope) {CHECK(a && align==8 && scope==1);if(svc.fail_alloc)return NULL;void *p=calloc(1,size);CHECK(p);svc.allocs++;svc.live++;return p;}
static void vk_free(int *a,void *p) {CHECK(a && p && svc.live);svc.live--;svc.frees++;free(p);}
static VkResult vk_error(struct vk_device *d,VkResult r) {CHECK(d);return r;}
static VkResult vk_errorf(struct vk_device *d,VkResult r,const char *s,...) {CHECK(d && s);return r;}
static VkResult vk_device_set_lost(struct vk_device *d,const char *s) {CHECK(d && s);return VK_ERROR_DEVICE_LOST;}
static VkResult binary_reset(struct vk_device *d,struct vk_sync *s) {CHECK(d);svc.resets++;if(svc.fail_reset)return VK_ERROR_DEVICE_LOST;s->payload=0;return VK_SUCCESS;}
static VkResult vk_sync_init(struct vk_device *d,struct vk_sync *s,const struct vk_sync_type *t,unsigned f,uint64_t v) {CHECK(d && !f);if(svc.fail_init)return VK_ERROR_UNKNOWN;s->type=t;s->payload=v;return VK_SUCCESS;}
static VkResult vk_sync_reset(struct vk_device *d,struct vk_sync *s) {return s->type->reset(d,s);}
static void vk_sync_finish(struct vk_device *d,struct vk_sync *s) {CHECK(d && s->type);svc.finishes++;}
static VkResult vk_sync_wait(struct vk_device *d,struct vk_sync *s,uint64_t v,enum vk_sync_wait_flags f,uint64_t timeout) {
 CHECK(d && !v && f==VK_SYNC_WAIT_COMPLETE);svc.waits++;
 if(timeout && svc.wait_hook) {void (*hook)(void)=svc.wait_hook;svc.wait_hook=NULL;hook();}
 if(svc.wait_error)return svc.wait_error;return s->payload?VK_SUCCESS:VK_TIMEOUT;
}
