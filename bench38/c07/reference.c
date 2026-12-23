// Fixture-specific Solana C reference for the local simulation suite only.
typedef unsigned char byte;
typedef unsigned long long u64;
typedef struct {
    byte *key;
    u64 *lamports, len;
    byte *data, *owner;
    u64 rent;
    byte signer, writable, executable;
} Account;
typedef struct { byte *key; byte writable, signer; } Meta;
typedef struct { byte *program; Meta *metas; u64 count; byte *data; u64 len; } Ix;
typedef struct { void *ptr; u64 len; } Slice;
extern u64 sol_invoke_signed_c(Ix *, Account *, u64, Slice *, u64);
extern u64 sol_try_find_program_address(Slice *, u64, byte *, byte *, byte *);
#define CHECK(x) do { if (!(x)) return 1; } while (0)
#define WORD(p) (*(u64 *)(p))
#define SAME(p,q) (WORD(p)==WORD(q) && WORD((p)+8)==WORD((q)+8) && \
                   WORD((p)+16)==WORD((q)+16) && WORD((p)+24)==WORD((q)+24))
#define LIMIT(x) ((x)>0 && (x)<=1000000)
#define MARKET (CASE<=4)
#define PDA (CASE!=5)
#define COUNT (MARKET?7:6)
typedef struct __attribute__((packed)) {u64 value;} Packed;
#define U64(p) (((Packed *)(p))->value)
static const byte classic[32] __attribute__((aligned(8), unused)) = {6,221,246,225,215,101,161,147,217,203,225,70,206,235,121,172,28,180,133,237,95,91,55,145,58,140,245,133,126,255,0,169};
static const byte modern[32] __attribute__((aligned(8), unused)) = {6,221,246,225,238,117,143,222,24,66,93,188,228,108,205,218,182,26,252,77,131,185,13,39,254,189,249,40,216,161,139,252};
static const byte clock_id[32] __attribute__((aligned(8), unused)) = {6,167,213,23,24,199,116,201,40,86,99,152,105,29,94,182,139,94,184,163,155,75,109,92,115,85,91,33,0,0,0,0};
static const byte sysvar[32] __attribute__((aligned(8), unused)) = {6,167,213,23,24,117,247,41,199,61,147,64,143,33,97,32,6,126,216,140,118,224,140,40,127,193,148,96,0,0,0,0};

u64 entrypoint(byte *p) {
    CHECK(WORD(p)==COUNT);
    p+=8;
    Account a[COUNT];
    #pragma clang loop unroll(full)
    for (int i=0;i<COUNT;i++) {
        CHECK(p[0]==255);
        u64 len=WORD(p+80);
        a[i]=(Account){p+8,(u64 *)(p+72),len,p+88,p+40,0,p[1],p[2],p[3]};
        p+=88+10240+((len+7)&~7ULL);
        a[i].rent=WORD(p);
        p+=8;
    }
    const int size=MARKET?24:(PDA?17:9);
    CHECK(WORD(p)==size && a[0].signer);
    byte *args=p+8, *program=a[COUNT-1].key;
    CHECK(a[COUNT-1].executable && SAME(program, (MARKET?classic:modern)));
    Slice seeds[3], group={seeds,3};
    byte bump, derived[32] __attribute__((aligned(8)));
    if (PDA) {
        seeds[0]=(Slice){"vault",5};
        seeds[1]=(Slice){a[0].key,32};
        CHECK(!sol_try_find_program_address(seeds,2,args+size,derived,&bump));
        CHECK(SAME(derived,a[1].key));
        seeds[2]=(Slice){&bump,1};
    }
    #pragma clang loop unroll(full)
    for(int i=MARKET?2:(PDA?3:2);i<COUNT-(PDA?1:2);i++){
        CHECK(a[i].writable && SAME(a[i].owner,program));
        CHECK(a[i].len==(MARKET?165:178) && a[i].data[108]==1);
        if(!MARKET) CHECK(a[i].data[165]==2 && WORD(a[i].data+160)>>48==2 &&
                          *(unsigned short *)(a[i].data+168)==8);
    }
#if CASE<=4
    byte *s=a[1].data;
    CHECK(a[1].writable && a[1].len==112 && SAME(a[1].owner,args+size));
    CHECK(WORD(args)==1 && WORD(s)==43 && SAME(s+8,a[0].key));
    CHECK(SAME(s+48,a[2].key) && SAME(s+80,a[4].key));
    for(int j=2;j<=4;j+=2){
        CHECK(SAME(a[j].data+32,a[1].key) && SAME(a[j+1].data+32,a[0].key));
        CHECK(SAME(a[j].data,a[j+1].data));
    }
    CHECK(!SAME(a[2].data,a[4].data));
    u64 v=WORD(s+40), x=WORD(a[2].data+64), y=WORD(a[4].data+64), n=WORD(args+8);
    CHECK(LIMIT(x) && LIMIT(y) && LIMIT(n) && LIMIT(v));
#if CASE==1
    u64 q=y*(997*n)/(1000*x+997*n);
    v+=n*3/1000;
#elif CASE==2
    u64 q=n*v/x;
    v+=q;
#elif CASE==3
    CHECK(n<=v);
    u64 q=n*y/v;
    v-=n;
#else
    u64 q=n/10;
    CHECK(n%10==0 && q<=v);
    v-=q;
#endif
    CHECK(q && q>=WORD(args+16) && q<=y && q<=~WORD(a[5].data+64));
    WORD(s+40)=v;
    Meta metas[]={{a[3].key,1,0},{a[2].key,1,0},{a[0].key,0,1}};
    byte data[9]={3};
    U64(data+1)=n;
    Ix ix={program,metas,3,data,9};
    CHECK(!sol_invoke_signed_c(&ix,a,COUNT,0,0));
    metas[0].key=a[4].key;
    metas[1].key=a[5].key;
    metas[2].key=a[1].key;
    U64(data+1)=q;
    return sol_invoke_signed_c(&ix,a,COUNT,&group,1);
#else
    int m=PDA?2:1;
    byte *mint=a[m].data;
    CHECK(a[m].len==278 && SAME(a[m].owner,program) && mint[45]==1 && mint[165]==1);
    CHECK(*(unsigned short *)(mint+166)==1 && *(unsigned short *)(mint+168)==108);
    CHECK(SAME(a[m+1].data,a[m].key) && SAME(a[m+2].data,a[m].key));
    CHECK(SAME(a[m+1].data+32,a[m-1].key));
    u64 n=WORD(args);
    CHECK(n>0);
#if CASE==5
    CHECK(SAME(a[4].key,clock_id) && SAME(a[4].owner,sysvar) && a[4].len==40);
    byte *schedule=mint+(WORD(a[4].data+16)>=U64(mint+260)?260:242);
    u64 rate=*(unsigned short *)(schedule+16), cap=U64(schedule+8);
    CHECK(rate<=10000);
    u64 fee=n/10000*rate+(n%10000*rate+9999)/10000;
    if(fee>cap) fee=cap;
#else
    u64 fee=U64(args+9);
#endif
    CHECK(fee<=n);
    Meta metas[]={{a[m+1].key,1,0},{a[m].key,0,0},{a[m+2].key,1,0},{a[m-1].key,0,1}};
    byte data[19]={26,1};
    U64(data+2)=n;
    data[10]=args[8];
    U64(data+11)=fee;
    Ix ix={program,metas,4,data,19};
    return sol_invoke_signed_c(&ix,a,COUNT,PDA?&group:0,PDA);
#endif
}
