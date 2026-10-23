/* SPDX-License-Identifier: MIT
 * Offline frozen-publication candidate. Cache operations use fixture recorders.
 */
struct pc_flush_span {uintptr_t at;size_t bytes;unsigned owner,generation,publication;bool frozen;};
static bool pc_batch_flush(const struct pc_flush_span *spans,unsigned count) {
 if(count>16)return false;
 uintptr_t seen[128];unsigned seen_count=0;
 /* Entire plan admission precedes the first fence or line operation. */
 for(unsigned i=0;i<count;i++) {
  const struct pc_flush_span *s=&spans[i];
  if(!s->frozen || s->owner!=spans[0].owner || s->generation!=spans[0].generation ||
     s->publication!=spans[0].publication || s->bytes>UINTPTR_MAX-s->at ||
     s->at>=(UINT64_C(1)<<47) || s->bytes>(UINT64_C(1)<<47)-s->at ||
     (s->bytes && (s->bytes>4096 || (s->at%64+s->bytes+63)/64>128)))return false;
 }
 for(unsigned i=0;i<count;i++) {
  if(!spans[i].bytes)continue;
  uintptr_t at=spans[i].at&~(uintptr_t)63,end=spans[i].at+spans[i].bytes;
  pc_fence();
  for(;at<end;at+=64) {
   bool found=false;for(unsigned n=0;n<seen_count;n++)if(seen[n]==at)found=true;
   if(!found) {
    /* Conservative bounded fallback: never drop an uncovered line. */
    pc_line(at);if(seen_count<128)seen[seen_count++]=at;
   }
  }
  pc_fence();
 }
 return true;
}
