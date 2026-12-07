#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <functional>
#include <vector>
#define F_CPU 16000000UL
#define __AVR_ATmega328P__ 1
#define INPUT 0
#define CHANGE 1 // Mirror the actual Arduino core interrupt-mode macro.
#define _BV(x) (1U<<(x))
constexpr uint8_t OCIE1A=1,OCF1A=1,WGM12=3,CS11=1;
inline uint8_t PIND=0,PINB=0,TIMSK1=0,TCCR1A=0,TCCR1B=0,TIFR1=0;
inline uint16_t TCNT1=0,OCR1A=0;
inline void pinMode(uint8_t,uint8_t){}
struct FakeSerial {
    std::vector<uint8_t> bytes;
    std::function<int()> availableHook;
    std::function<void()> advance;
    void begin(unsigned long){}
    void setTimeout(unsigned long){}
    int available(){return availableHook?availableHook():0;}
    int read(){return 'S';}
    int availableForWrite(){if(advance)advance();return 64;}
    size_t readBytes(char*,size_t){return 0;}
    size_t write(const uint8_t* p,size_t n){bytes.insert(bytes.end(),p,p+n);return n;}
    size_t write(const char* p,size_t n){return write(reinterpret_cast<const uint8_t*>(p),n);}
    size_t write(uint8_t b){bytes.push_back(b);return 1;}
    void flush(){}
};
inline FakeSerial Serial;
