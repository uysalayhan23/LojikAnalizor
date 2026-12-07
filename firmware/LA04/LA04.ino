// LA04 experimental event acquisition; LA01 C and LA03 E compatible.
#include <Arduino.h>
#include <avr/interrupt.h>
#include <util/atomic.h>
#if F_CPU != 16000000UL || !defined(__AVR_ATmega328P__)
#error Select ATmega328P 16 MHz
#endif
constexpr uint16_t COUNT=1024;
constexpr uint8_t N=64;
enum Kind : uint8_t { BASE=1, EVENT_CHANGE=2, HEART=3, STOP=4, LOST=5, TIMEOUT=6, LIMIT=7 };
struct __attribute__((packed)) Event { uint32_t tick; uint8_t state, kind; };
static_assert(sizeof(Event)==6,"event layout");
union Storage { uint8_t samples[COUNT]; Event events[N]; };
volatile Storage storage;
volatile uint16_t pos;
volatile uint32_t tick;
volatile uint8_t head,tail,previous,terminal,mode,mask;
volatile bool eventMode,ready,triggered;
static inline uint8_t readChannels() {
  uint8_t d=PIND,b=PINB;
  return uint8_t(~((d>>2)|((b&3)<<6)));
}
static inline void halt(uint8_t why) {
  TIMSK1=0; TCCR1B=0; terminal=why; ready=true;
}
static inline bool enqueue(uint8_t kind,uint8_t state) {
  uint8_t next=(head+1)&(N-1);
  if(next==tail){halt(LOST);return false;}
  storage.events[head].tick=tick;
  storage.events[head].state=state;
  storage.events[head].kind=kind;
  head=next; return true;
}
ISR(TIMER1_COMPA_vect) {
  uint8_t state=readChannels();
  if(!eventMode){
    storage.samples[pos++]=state;
    if(pos==COUNT)halt(STOP);
    return;
  }
  ++tick;
  if(!triggered){
    bool fire=mode==0 || (tick>1 &&
       ((mode==1 && !(previous&mask) && (state&mask)) ||
        (mode==2 && (previous&mask) && !(state&mask))));
    previous=state;
    if(fire){triggered=true; if(!enqueue(BASE,state))return;}
    else if(tick>=100000UL){halt(TIMEOUT);return;}
  } else {
    bool changed=state!=previous;
    previous=state;
    if(changed){if(!enqueue(EVENT_CHANGE,state))return;}
    else if(tick%10000UL==0){if(!enqueue(HEART,state))return;}
  }
  if(tick>=6000000UL)halt(LIMIT);
}
static void startTimer(bool events,uint8_t m=0,uint8_t ch=0) {
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE){
    TIMSK1=0;TCCR1B=0;TCCR1A=0;TCNT1=0;
    eventMode=events;pos=0;tick=0;head=tail=0;previous=0;
    terminal=0;ready=false;triggered=false;mode=m;mask=uint8_t(1U<<ch);
    OCR1A=199;TIFR1=_BV(OCF1A);TIMSK1=_BV(OCIE1A);
    TCCR1B=_BV(WGM12)|_BV(CS11);
  }
}
static uint8_t crc8(const uint8_t* p,uint8_t n){
  uint8_t crc=0;
  while(n--){crc^=*p++;for(uint8_t i=0;i<8;++i)crc=(crc&0x80)?uint8_t((crc<<1)^7):uint8_t(crc<<1);}
  return crc;
}
static void sendEvent(uint8_t kind,uint32_t t,uint8_t state){
  uint8_t p[]={0xA3,kind,uint8_t(t),uint8_t(t>>8),uint8_t(t>>16),uint8_t(t>>24),state,0};
  p[7]=crc8(p,7);Serial.write(p,8);
}
static void snapshot(){
  startTimer(false);while(!ready){}
  const uint8_t header[]={'L','A','0','1',0,4,100,0};
  Serial.write(header,8);
  for(uint16_t i=0;i<COUNT;++i)Serial.write(storage.samples[i]);
  Serial.flush();
}
static void record(uint8_t m,uint8_t ch,bool sequenced){
  Serial.write(sequenced?"LA04":"LA03",4);
  uint32_t sequence=0;
  startTimer(true,m,ch);
  while(true){
    if(Serial.available() && Serial.read()=='S'){
      ATOMIC_BLOCK(ATOMIC_RESTORESTATE){if(!ready)halt(STOP);}
    }
    if(Serial.availableForWrite()>=(sequenced?12:8)){
      Event e;bool have=false,done=false;
      ATOMIC_BLOCK(ATOMIC_RESTORESTATE){
        if(tail!=head){
          e.tick=storage.events[tail].tick;e.state=storage.events[tail].state;
          e.kind=storage.events[tail].kind;tail=(tail+1)&(N-1);have=true;
        }else if(ready){
          e.tick=tick;e.state=previous;e.kind=terminal;have=true;done=true;
        }
      }
      if(have){
        if(sequenced){
          uint8_t p[]={0xA4,e.kind,uint8_t(e.tick),uint8_t(e.tick>>8),uint8_t(e.tick>>16),uint8_t(e.tick>>24),e.state,uint8_t(sequence),uint8_t(sequence>>8),uint8_t(sequence>>16),uint8_t(sequence>>24),0};
          p[11]=crc8(p,11);Serial.write(p,12);++sequence;
        }else sendEvent(e.kind,e.tick,e.state);
      }
      if(done)break;
    }
  }
  Serial.flush();
}
void setup(){
  for(uint8_t p=2;p<=9;++p)pinMode(p,INPUT);
  Serial.begin(115200);Serial.setTimeout(250);
}
void loop(){
  if(!Serial.available())return;
  int cmd=Serial.read();
  if(cmd=='C')snapshot();
  else if(cmd=='E'||cmd=='Q'){
    char args[2];
    if(Serial.readBytes(args,2)==2 && uint8_t(args[0])<=2 && uint8_t(args[1])<8)
      record(uint8_t(args[0]),uint8_t(args[1]),cmd=='Q');
    else Serial.write(cmd=='Q'?"ERR4":"ERR3",4);
  }
}
