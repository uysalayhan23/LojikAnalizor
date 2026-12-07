#include <cassert>
#include <iostream>
#include "LA04.ino"
static void setState(uint8_t value){
    uint8_t v=uint8_t(~value);PIND=uint8_t((v&63)<<2);PINB=uint8_t(v>>6);
}
static void step(uint8_t state){setState(state);TIMER1_COMPA_vect();}
static void mapping(){for(unsigned i=0;i<256;++i){setState(i);assert(readChannels()==i);}}
static void snapshotModel(){startTimer(false);for(unsigned i=0;i<1024;++i)step(uint8_t(i));assert(pos==1024&&ready&&TIMSK1==0);for(unsigned i=0;i<1024;++i)assert(storage.samples[i]==uint8_t(i));}
static void triggers(){for(unsigned ch=0;ch<8;++ch){uint8_t v=uint8_t(1U<<ch);startTimer(true,1,ch);step(v);assert(!triggered);step(0);assert(!triggered);step(v);assert(triggered&&head==1&&storage.events[0].kind==BASE&&storage.events[0].tick==3);startTimer(true,2,ch);step(0);assert(!triggered);step(v);assert(!triggered);step(0);assert(triggered&&head==1&&storage.events[0].tick==3);}}
static void timeoutModel(){startTimer(true,1,0);for(unsigned i=0;i<100000;++i)step(0);assert(ready&&terminal==TIMEOUT&&tick==100000&&head==tail);}
static void overflowModel(){startTimer(true);for(unsigned i=0;i<63;++i)step(i&1);assert(!ready&&head==63&&tail==0);step(1);assert(ready&&terminal==LOST&&tick==64&&head==63);}
static void ringWrap(){startTimer(true);for(unsigned i=0;i<63;++i)step(i&1);tail=32;for(unsigned i=63;i<95;++i)step(i&1);assert(!ready&&head==31);step(1);assert(ready&&terminal==LOST&&head==31);}
static void limits(){startTimer(true);step(0);tick=9999;step(0);assert(storage.events[1].kind==HEART&&storage.events[1].tick==10000);tick=5999999;step(0);assert(ready&&terminal==LIMIT&&tick==6000000);}
static void packets(bool seq){Serial.bytes.clear();Serial.availableHook=[](){return tick>=3&&!ready?1:0;};Serial.advance=[](){if(!ready)step(tick==0?0:tick==1?1:3);};record(0,0,seq);Serial.availableHook={};Serial.advance={};auto &b=Serial.bytes;unsigned n=seq?12:8;assert(b.size()==4+4*n);assert(std::memcmp(b.data(),seq?"LA04":"LA03",4)==0);uint8_t kinds[]={BASE,EVENT_CHANGE,EVENT_CHANGE,STOP};uint8_t states[]={0,1,3,3};for(unsigned i=0;i<4;++i){const uint8_t* p=&b[4+i*n];assert(p[0]==(seq?0xa4:0xa3)&&p[1]==kinds[i]&&p[6]==states[i]);assert(p[2]==(i<3?i+1:3)&&p[3]==0&&p[4]==0&&p[5]==0);if(seq)assert(p[7]==i&&p[8]==0&&p[9]==0&&p[10]==0);assert(crc8(p,n-1)==p[n-1]);}}
int main(){mapping();snapshotModel();triggers();timeoutModel();overflowModel();ringWrap();limits();assert(crc8(reinterpret_cast<const uint8_t*>("123456789"),9)==0xf4);packets(false);packets(true);std::cout<<"10/10 native firmware model groups PASS\n";}
