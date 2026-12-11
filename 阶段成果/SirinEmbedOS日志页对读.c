/* Compile with the upstream blackbox_ring.c and CRC32.c at 7458c3af.
   This example replaces only NOR access with a byte array; no USB device is used. */
#include "blackbox_ring.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned char flash[3 * 4096];
static uint32_t interrupted_address;
static size_t offset(uint32_t address, size_t bytes) {
    assert(address >= SRNOS_BLACKBOX_PARTITION_BASE);
    size_t start = address - SRNOS_BLACKBOX_PARTITION_BASE;
    assert(start <= sizeof flash && bytes <= sizeof flash - start);
    return start;
}
static bool read_page(void *ctx, uint32_t address, void *dst, size_t n) {
    memcpy(dst, flash + offset(address,n), n);
    return true;
}
static bool program(void *ctx, uint32_t address, const void *src, size_t n) {
    unsigned char *dst = flash + offset(address,n);
    const unsigned char *data = src;
    assert(n && (address >> 8) == ((address+n-1) >> 8));
    if (address == interrupted_address && n == 4) return false;
    for (size_t i=0; i<n; i++) dst[i] &= data[i];
    return true;
}
static bool erase(void *ctx, uint32_t address) {
    assert(address % 4096 == 0);
    memset(flash + offset(address,4096), 255, 4096);
    return true;
}
int main(void) {
    SRNOS_BlackboxRing ring = {0};
    SRNOS_BlackboxRingIO io = {NULL, read_page, program, erase, NULL};
    SRNOS_BlackboxRingConfig cfg = {SRNOS_BLACKBOX_PARTITION_BASE, sizeof flash};
    SRNOS_BlackboxRecord record = {0};
    uint64_t sequence = 0;
    const unsigned char data[] = {0x12,0x34,0xab};
    memset(flash,255,sizeof flash);
    assert(SRNOS_BlackboxRingMount(&ring,&io,&cfg)==SRNOS_BLACKBOX_OK);
    for (unsigned i=1; i<=16; i++) {
        assert(SRNOS_BlackboxRingAppend(&ring,7,1000+i,data,sizeof data,&sequence)==SRNOS_BLACKBOX_OK);
        assert(sequence==i);
    }
    assert(SRNOS_BlackboxRingReadAfter(&ring,15,&record)==SRNOS_BLACKBOX_OK);
    assert(record.sequence==16 && record.timestamp_us==1016 && record.type==7);
    assert(record.length==sizeof data && !memcmp(record.data,data,sizeof data));
    unsigned char *page = flash + offset(0x102100,256);
    assert(!memcmp(page,"SBR1",4) && !memcmp(page+32,record.data,record.length));
    for (unsigned i=0;i<35;i++) printf("%02X%s",page[i],i==34?"\n":" ");
    page[32] ^= 1;
    assert(SRNOS_BlackboxRingReadAfter(&ring,15,&record)==SRNOS_BLACKBOX_EMPTY);
    puts("cursor=15 sequence=16 timestamp_us=1016 type=7 length=3; changed payload rejected");
    /* Restore the earlier test byte in the simulated fixture. Leave record 17
       programmed except for its commit word, then mount a fresh reader. */
    page[32] ^= 1;
    const uint32_t next_page = 0x102200;
    interrupted_address = next_page + 28;
    assert(SRNOS_BlackboxRingAppend(&ring,7,1017,data,sizeof data,&sequence)
           == SRNOS_BLACKBOX_IO_ERROR);
    assert(sequence == 0);
    const unsigned char *partial = flash + offset(next_page,256);
    assert(!memcmp(partial, "SBR1", 4) && !memcmp(partial+32, data, sizeof data));
    assert(!memcmp(partial+28, "\xff\xff\xff\xff", 4));
    SRNOS_BlackboxRing remounted = {0};
    assert(SRNOS_BlackboxRingMount(&remounted,&io,&cfg) == SRNOS_BLACKBOX_OK);
    assert(SRNOS_BlackboxRingReadAfter(&remounted,15,&record) == SRNOS_BLACKBOX_OK);
    assert(record.sequence == 16 && record.timestamp_us == 1016);
    assert(SRNOS_BlackboxRingReadAfter(&remounted,16,&record) == SRNOS_BLACKBOX_EMPTY);
    puts("record 17 body present, commit FF FF FF FF; after remount: cursor 15 -> 16, cursor 16 -> EMPTY");
    /* Continue on a copy so the service test can reuse the original fixture. */
    static unsigned char saved[sizeof flash], damaged[sizeof flash];
    memcpy(saved,flash,sizeof flash);
    interrupted_address = 0;
    for (unsigned i=18; i<=31; ++i) {
        assert(SRNOS_BlackboxRingAppend(&remounted,7,1000+i,data,sizeof data,&sequence)==SRNOS_BLACKBOX_OK);
        assert(sequence==i);
        if (i==18) {
            assert(SRNOS_BlackboxRingReadAfter(&remounted,16,&record)==SRNOS_BLACKBOX_OK);
            assert(record.sequence==18 && record.timestamp_us==1018);
        }
        if (i==30) {
            assert(SRNOS_BlackboxRingReadAfter(&remounted,0,&record)==SRNOS_BLACKBOX_OK);
            assert(record.sequence==1 && record.timestamp_us==1001);
        }
    }
    SRNOS_BlackboxRing recycled = {0};
    assert(SRNOS_BlackboxRingMount(&recycled,&io,&cfg)==SRNOS_BLACKBOX_OK);
    assert(SRNOS_BlackboxRingReadAfter(&recycled,0,&record)==SRNOS_BLACKBOX_OK);
    assert(record.sequence==16 && record.timestamp_us==1016);
    assert(SRNOS_BlackboxRingReadAfter(&recycled,30,&record)==SRNOS_BLACKBOX_OK);
    assert(record.sequence==31 && record.timestamp_us==1031);
    const unsigned char *latest=flash+offset(0x101100,256);
    assert(!memcmp(latest,"SBR1",4) && latest[4]==31 && !memcmp(latest+32,data,sizeof data));
    puts("cursor 16 -> 18; cursor 0 before recycling -> 1, after remount -> 16; cursor 30 -> 31 at 0x101100");
    /* Clear one set bit of the newest sector header only. */
    unsigned char *header=flash+offset(0x101000,256);
    assert(header[0]);
    header[0] &= header[0]-1;
    memcpy(damaged,flash,sizeof flash);
    SRNOS_BlackboxRing broken = {0};
    assert(SRNOS_BlackboxRingMount(&broken,&io,&cfg)==SRNOS_BLACKBOX_CORRUPT);
    assert(!memcmp(damaged,flash,sizeof flash));
    puts("newest header damaged: CORRUPT; all 12288 bytes unchanged by mount");
    memcpy(flash,saved,sizeof flash);
    interrupted_address = next_page+28;
    return 0;
}
