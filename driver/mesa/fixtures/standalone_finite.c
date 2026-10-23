/* SPDX-License-Identifier: MIT
 * CPU reference for the native entry's actual finite-classification macro.
 * Expected values come from IEEE exponent fields, not another math classifier.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "finite_compat.h"

static unsigned calls;
static float float_once(void) { calls++; return 0.0f; }
static double double_once(void) { calls++; return INFINITY; }

int main(void)
{
   uint32_t values=0,checks=0;
   for (uint32_t sign=0;sign<2;sign++) {
      for (uint32_t exponent=0;exponent<256;exponent++) {
         for (uint32_t i=0;i<131;i++) {
            uint32_t mantissa=i==0?0:i==1?1:i==2?UINT32_C(0x7fffff):
               (i*UINT32_C(0x45d9f3b))&UINT32_C(0x7fffff);
            uint32_t bits=(sign<<31)|(exponent<<23)|mantissa;
            float value;
            memcpy(&value,&bits,sizeof(value));
            const volatile float qualified=value;
            int expected=(bits&UINT32_C(0x7f800000))!=UINT32_C(0x7f800000);
            if (!!isfinite(value)!=expected || !!isfinite(qualified)!=expected) return 2;
            values++;checks+=2;
         }
      }
      for (uint64_t exponent=0;exponent<2048;exponent++) {
         for (uint64_t i=0;i<131;i++) {
            uint64_t mantissa=i==0?0:i==1?1:i==2?UINT64_C(0xfffffffffffff):
               (i*UINT64_C(0x45d9f3b712345))&UINT64_C(0xfffffffffffff);
            uint64_t bits=((uint64_t)sign<<63)|(exponent<<52)|mantissa;
            double value;
            memcpy(&value,&bits,sizeof(value));
            const volatile double qualified=value;
            int expected=(bits&UINT64_C(0x7ff0000000000000))!=UINT64_C(0x7ff0000000000000);
            if (!!isfinite(value)!=expected || !!isfinite(qualified)!=expected) return 3;
            values++;checks+=2;
         }
      }
   }
   calls=0;
   if (!isfinite(float_once()) || calls!=1) return 4;
   calls=0;
   if (isfinite(double_once()) || calls!=1) return 5;
   printf("{\"CPU_values\":%u,\"classification_checks\":%u,\"single_evaluation_checks\":2}\n",values,checks);
   return 0;
}
