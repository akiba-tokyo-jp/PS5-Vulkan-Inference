/* SPDX-License-Identifier: GPL-3.0-or-later */
static float hw_half_float(uint16_t half) {
    unsigned exp=(half>>10)&31, fraction=half&1023;
    uint32_t bits=(uint32_t)(half&0x8000)<<16;
    if (exp==31) bits|=0x7f800000u|((uint32_t)fraction<<13);
    else if (exp) bits|=(exp+112)<<23|(uint32_t)fraction<<13;
    else if (fraction) {
        int e=-14;
        while (!(fraction&1024)) { fraction<<=1; e--; }
        bits|=(uint32_t)(e+127)<<23|(fraction&1023)<<13;
    }
    float result; memcpy(&result,&bits,4); return result;
}

static uint32_t hw_float_bits(float value) {
    uint32_t bits; memcpy(&bits,&value,4); return bits;
}

/* Half products have at most 22 significant bits and exponent -48 through 31.
 * With a binary32 addend, a binary64 intermediate suffices for final binary32
 * rounding here. NaN payloads are not a Vulkan portability requirement. */
static float hw_mixed_reference(uint16_t a,uint16_t b,float acc) {
    volatile double product=(double)hw_half_float(a)*(double)hw_half_float(b);
    volatile double sum=product+(double)acc;
    return (float)sum;
}

static void hw_numeric_inputs(QBuffer *buffer,uint32_t n,unsigned test) {
    static const uint16_t multipliers[8]={0x3c00,0,0xbc00,0x3800,1,0x0400,0x7bff,0x3c01};
    static const uint32_t accumulators[8]={0,0x80000000,0x3f800000,0xbf800000,0x00800000,0x80800000,0x477fe000,0xc77fe000};
    for (uint32_t i=0;i<n;i++) {
        buffer->map[i]=i|((i^65535u)<<16);
        buffer->map[n+i]=multipliers[test]|((uint32_t)multipliers[(test+3)%8]<<16);
        buffer->map[2*n+i]=accumulators[test];
        buffer->map[3*n+i]=0xdeadbeef;
    }
}

static bool hw_numeric_check(QBuffer *buffer,uint32_t n,unsigned test,unsigned wave) {
    uint32_t mismatches=0,subnormal=0,nan=0,infinity=0,zeros=0,first=UINT32_MAX;
    for (uint32_t i=0;i<n;i++) {
        unsigned ah=(i^test)&1,bh=(i>>1)&1;
        uint16_t a=(uint16_t)(buffer->map[i]>>(16*ah));
        uint16_t b=(uint16_t)(buffer->map[n+i]>>(16*bh));
        uint32_t ab=buffer->map[2*n+i], actual=buffer->map[3*n+i];
        float acc; memcpy(&acc,&ab,4);
        uint32_t expected=hw_float_bits(hw_mixed_reference(a,b,acc));
        bool expected_nan=(expected&0x7fffffffu)>0x7f800000u;
        bool actual_nan=(actual&0x7fffffffu)>0x7f800000u;
        bool mismatch=expected_nan?!actual_nan:actual!=expected;
        if (mismatch && first==UINT32_MAX) first=i;
        mismatches+=mismatch;
        subnormal+=!(a&0x7c00)&&(a&1023);
        nan+=expected_nan; infinity+=(expected&0x7fffffffu)==0x7f800000u;
        zeros+=(expected&0x7fffffffu)==0;
    }
    report("HMIX wave=%u test=%u outputs=%u mismatches=%u selected_half_subnormals=%u expected_nan=%u expected_inf=%u expected_zero=%u first_mismatch=%u",
        wave,test,n,mismatches,subnormal,nan,infinity,zeros,first);
    return !mismatches;
}
