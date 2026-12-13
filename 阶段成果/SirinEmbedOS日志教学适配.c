/* Handbook-only adapter; these fields are NOT a published USB log protocol. */
#include "link_internal.h"
static SRNOS_SirinLinkContext bus;
static uint8_t pool[SRNOS_SIRIN_LINK_TX_SLOT_COUNT*SRNOS_PROTOCOL_FRAME_SLOT_SIZE];
static uint32_t seq,ticket;
static unsigned calls,submits;
static uint64_t cursor;
static unsigned tracing,pages;
static bool trace_read(void *ctx,uint32_t address,void *dst,size_t n){
    if(tracing && address==0x102100 && n==256)++pages;
    return read_page(ctx,address,dst,n);
}
static FILE *out;
static SRNOS_SirinLinkCoreTxResult transmit(void *ctx,
#ifdef SIRIN_TX_META
    uint8_t kind, uint8_t service, uint8_t message,
#endif
    const uint8_t *data,size_t n){
#ifdef SIRIN_TX_META
    assert(kind==1 && service==0 && message==0);
    fprintf(stderr,"TX kind=%u service=%u message=%u\n",(unsigned)kind,(unsigned)service,(unsigned)message);
#endif
    assert(fwrite(data,1,n,out)==n);
    ++submits;
    return SRNOS_SIRIN_LINK_TX_ACCEPTED;
}
static uint16_t begin_read(void *ctx,const SRNOS_ProtocolView *req,
    uint8_t *dst,size_t cap,size_t *len,uint8_t *flags){
    ++calls;
    assert(req->payload_len==8);
    seq=req->header.sequence;
    for(int i=0;i<8;++i)cursor|=((uint64_t)req->payload[i])<<(8*i);
    assert(SRNOS_SirinLinkCoreCanDefer(&bus,req->header.service,req->header.message,seq));
    assert(SRNOS_BlackboxRequestRead(cursor,&ticket)==SRNOS_BLACKBOX_OK);
    SRNOS_SirinLinkCoreMarkDeferred(&bus);
    return SRNOS_SIRIN_LINK_STATUS_DEFERRED_INTERNAL;
}
static void putle(uint8_t *dst,uint64_t n,unsigned width){
    for(unsigned i=0;i<width;++i)dst[i]=(uint8_t)(n>>(8*i));
}
static void finish_read(void){
    SRNOS_BlackboxRecord r={0};
    assert(SRNOS_BlackboxPollRead(ticket,&r)==SRNOS_BLACKBOX_BUSY);
    tracing=1;
    step(NULL); /* Execute one SDK worker pass with an in-memory NOR. */
    tracing=0;
    int result=SRNOS_BlackboxPollRead(ticket,&r);
    uint8_t body[256]={0};
    size_t n=0;
    uint16_t status=SRNOS_SIRIN_LINK_STATUS_NOT_FOUND;
    if(result==SRNOS_BLACKBOX_OK){
        assert(r.length<=sizeof body-20);
        putle(body,r.sequence,8); putle(body+8,r.timestamp_us,8);
        putle(body+16,r.type,2); putle(body+18,r.length,2);
        memcpy(body+20,r.data,r.length); n=20+r.length;
        status=SRNOS_SIRIN_LINK_STATUS_OK;
    }else assert(result==SRNOS_BLACKBOX_EMPTY);
    assert(SRNOS_SirinLinkCoreSendResponse(&bus,0x7e,1,seq,status,0,body,n)==0);
}
int main(int argc,char **argv){
    assert(argc==2 && prepare_pages()==0);
    int mode=argv[1][0]-'0';
    uint8_t *page=flash+offset(0x102100,256);
    if(mode==2)page[32]^=1; /* test image only */
    FILE *dump=fopen("page.bin","wb");assert(dump && fwrite(page,1,256,dump)==256);fclose(dump);
    static SRNOS_BlackboxService state;
    service=&state;
    SRNOS_BlackboxRingIO io={NULL,trace_read,program,erase,NULL};
    SRNOS_BlackboxRingConfig cfg={SRNOS_BLACKBOX_PARTITION_BASE,sizeof flash};
    assert(SRNOS_BlackboxRingMount(&state.ring,&io,&cfg)==SRNOS_BLACKBOX_OK);
    prepared=configuration.enabled=true; published.state=SRNOS_BLACKBOX_STATE_READY;
    SRNOS_SirinLinkCoreConfig config={.tx_submit=transmit,.tx_storage=pool,.tx_storage_size=sizeof pool};
    assert(SRNOS_SirinLinkCoreInit(&bus,&config)==0);
    if(mode)assert(SRNOS_SirinLinkCoreRegisterHandler(&bus,0x7e,1,1,SRNOS_SIRIN_LINK_QOS_RELIABLE,begin_read,NULL)==0);
    uint8_t input[128];
    FILE *in=fopen("tx.bin","rb"); assert(in);
    size_t count=fread(input,1,sizeof input,in);fclose(in);assert(count>7 && count<sizeof input);
    out=fopen("rx.bin","wb");assert(out);
    for(int i=0;i<2;i++){
        assert(SRNOS_SirinLinkCoreFeedRx(&bus,input,7)==0);
        assert(calls==(unsigned)(i && mode));
        assert(SRNOS_SirinLinkCoreFeedRx(&bus,input+7,count-7)==0);
        if(!i && mode)finish_read();
        assert(SRNOS_SirinLinkCoreServiceTx(&bus)==0);
        SRNOS_SirinLinkCoreOnTxComplete(&bus,true);
        assert(submits==i+1 && calls==(unsigned)(mode!=0));
    }
    fclose(out);
    if(mode==1 && cursor==15)assert(pages>=1);
    assert(bus.stats.request_replay==1);
    printf("worker reads of 0x102100=%u cached_reply=%u\n",pages,(unsigned)bus.stats.request_replay);
    assert(published.read_completed==(unsigned)(mode!=0));
    printf("handler=%u seq=%u cursor=%llu ticket=%u completed=%u replies=%u\n",
      calls,seq,(unsigned long long)cursor,ticket,(unsigned)published.read_completed,submits);
    return 0;
}
