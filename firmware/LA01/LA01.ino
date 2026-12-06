// LA01 experimental capture firmware: Arduino Pro Mini ATmega328P 5V/16MHz.
#include <Arduino.h>
#include <avr/interrupt.h>
#include <util/atomic.h>
#if F_CPU != 16000000UL || !defined(__AVR_ATmega328P__)
#error Select ATmega328P 16 MHz
#endif
constexpr uint16_t COUNT=1024;
constexpr uint16_t PERIOD_US=100;
volatile uint8_t samples[COUNT];
volatile uint16_t pos=0;
volatile bool ready=false;
static inline uint8_t readChannels() {
  const uint8_t d=PIND;
  const uint8_t b=PINB;
  return uint8_t(~((d>>2)|((b&3)<<6)));
}
ISR(TIMER1_COMPA_vect) {
  samples[pos++]=readChannels();
  if(pos==COUNT) {
    TIMSK1 &= ~_BV(OCIE1A);
    TCCR1B=0;
    ready=true;
  }
}
void setup() {
  for(uint8_t p=2;p<=9;++p) pinMode(p,INPUT); // external pull-ups required
  Serial.begin(115200);
}
void capture() {
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    TIMSK1=0; TCCR1B=0; TCCR1A=0; TCNT1=0;
    pos=0; ready=false;
    OCR1A=F_CPU/8/10000-1;
    TIFR1=_BV(OCF1A);
    TIMSK1=_BV(OCIE1A);
    TCCR1B=_BV(WGM12)|_BV(CS11);
  }
  while(!ready) {}
  const uint8_t header[]={'L','A','0','1',uint8_t(COUNT),uint8_t(COUNT>>8),uint8_t(PERIOD_US),uint8_t(PERIOD_US>>8)};
  Serial.write(header,sizeof(header));
  for(uint16_t i=0;i<COUNT;++i) Serial.write(samples[i]);
  Serial.flush();
}
void loop() {
  if(Serial.available() && Serial.read()=='C') capture();
}
