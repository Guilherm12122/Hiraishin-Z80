#include <Arduino.h>
#include <util/atomic.h>
#include <string.h>

#if !defined(__AVR_ATmega328P__) || F_CPU != 16000000UL
#error Este firmware requer ATmega328P a 16 MHz
#endif
unsigned long lastWriteActivity;
const unsigned long ARM_TIMEOUT_MS = 5000;

const uint8_t PIN_DATA  = 2;
const uint8_t PIN_CLOCK = 3;
const uint8_t PIN_LATCH = 4;

const uint8_t DATA_PINS[8] = {
    5, 6, 7, 8, 9, 10, 11, 12
};

const uint8_t CE = A0;
const uint8_t OE = A1;
const uint8_t WE = A2;

bool armed = false;

void idle() {
    digitalWrite(WE, HIGH);
    digitalWrite(OE, HIGH);
    digitalWrite(CE, HIGH);

    for (uint8_t i = 0; i < 8; i++) {
        pinMode(DATA_PINS[i], INPUT);
        digitalWrite(DATA_PINS[i], LOW);
    }
}

void setAddress(uint16_t address) {
    address &= 0x7FFF;

    digitalWrite(PIN_LATCH, LOW);

    shiftOut(PIN_DATA, PIN_CLOCK,
             MSBFIRST, highByte(address));

    shiftOut(PIN_DATA, PIN_CLOCK,
             MSBFIRST, lowByte(address));

    digitalWrite(PIN_LATCH, HIGH);
    digitalWrite(PIN_LATCH, LOW);
}

void setData(uint8_t value) {
    for (uint8_t i = 0; i < 8; i++) {
        digitalWrite(DATA_PINS[i], bitRead(value, i));
        pinMode(DATA_PINS[i], OUTPUT);
    }
}

uint8_t readByte(uint16_t address) {
    idle();
    setAddress(address);

    digitalWrite(CE, LOW);
    digitalWrite(OE, LOW);

    delayMicroseconds(2);

    uint8_t value = 0;

    for (uint8_t i = 0; i < 8; i++) {
        bitWrite(value, i,
                 digitalRead(DATA_PINS[i]));
    }

    idle();

    return value;
}

// Implementacao especifica para ATmega328P.
// Acesso direto aos registradores para reduzir
// o intervalo entre pulsos da sequencia SDP.
void writePulse(uint16_t address, uint8_t value) {
    PORTC |= 0x07;

    PORTD &= ~0x18;

    for (uint8_t i = 0; i < 16; ++i) {
        if (address & 0x8000) {
            PORTD |= 0x04;
        } else {
            PORTD &= ~0x04;
        }

        address <<= 1;
        PORTD |= 0x08;
        PORTD &= ~0x08;
    }

    PORTD |= 0x10;
    PORTD &= ~0x10;

    PORTD = (PORTD & 0x1F) |
            ((value & 0x07) << 5);

    PORTB = (PORTB & 0xE0) |
            (value >> 3);

    DDRD |= 0xE0;
    DDRB |= 0x1F;

    PORTC &= ~0x01;
    __builtin_avr_delay_cycles(16);

    PORTC &= ~0x04;
    __builtin_avr_delay_cycles(16);

    PORTC |= 0x04;
    __builtin_avr_delay_cycles(16);

    PORTC |= 0x01;
}

bool writeByte(uint16_t address,
               uint8_t value,
               bool protectedMode) {

    idle();

    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
        if (protectedMode) {
            writePulse(0x5555, 0xAA);
            writePulse(0x2AAA, 0x55);
            writePulse(0x5555, 0xA0);
        }
        writePulse(address, value);
    }

    idle();
    delay(12);

    return readByte(address) == value;
}

void setup() {
    digitalWrite(CE, HIGH);
    digitalWrite(OE, HIGH);
    digitalWrite(WE, HIGH);

    pinMode(CE, OUTPUT);
    pinMode(OE, OUTPUT);
    pinMode(WE, OUTPUT);

    idle();

    pinMode(PIN_DATA, OUTPUT);
    pinMode(PIN_CLOCK, OUTPUT);
    pinMode(PIN_LATCH, OUTPUT);

    digitalWrite(PIN_CLOCK, LOW);
    digitalWrite(PIN_LATCH, LOW);

    setAddress(0);

    Serial.begin(115200);
    Serial.println(F("READY"));
}

void disarm() {
    idle();
    armed = false;
}

void reject() {
    disarm();
    Serial.println(F("ERR COMMAND"));
}

// Campos de largura fixa impedem truncamento e overflow no AVR de 16 bits.
bool hexField(const char *text, uint8_t digits, uint16_t &value) {
    value = 0;
    for (uint8_t i = 0; i < digits; ++i) {
        char c = text[i];
        if (c >= 'a' && c <= 'f') c -= ('a' - 'A');
        if (c >= '0' && c <= '9') value = (value << 4) | (c - '0');
        else if (c >= 'A' && c <= 'F') value = (value << 4) | (c - 'A' + 10);
        else return false;
    }
    return true;
}

void execute(const char *line) {
    const size_t n = strlen(line);
    const char op = line[0];
    uint16_t addr, data;
    if (n == 1 && (op == 'I' || op == 'E')) {
        disarm();
        armed = op == 'E';
        lastWriteActivity = millis();
    } else if (n == 4 && op == 'D' && line[1] == ' ' && hexField(line+2, 2, data)) {
        disarm();
        setData(data);
    } else if ((n == 6 || n == 9) && line[1] == ' ' &&
               hexField(line+2, 4, addr) && addr <= 0x7FFF) {
        if (op == 'A' && n == 6) {
            disarm();
            setAddress(addr);
        } else if (op == 'R' && n == 6) {
            const uint8_t result = readByte(addr);
            if (result < 16) Serial.print('0');
            Serial.println(result, HEX);
            return;
        } else if ((op == 'W' || op == 'P') && n == 9 && armed &&
                   line[6] == ' ' && hexField(line+7, 2, data)) {
            if (!writeByte(addr, data, op == 'P')) {
                disarm();
                Serial.println(F("ERR VERIFY"));
                return;
            }
            lastWriteActivity = millis();
        } else { reject(); return; }
    } else { reject(); return; }
    Serial.println(F("OK"));
}

void loop() {
    static char line[16];
    static uint8_t used;
    static bool discard;
    static unsigned long lastChar;
    const unsigned long now = millis();
    if (armed && now - lastWriteActivity >= ARM_TIMEOUT_MS) disarm();
    if (used && now - lastChar >= 1000) {
        reject();
        used = 0;
        discard = true;
    }
    if (!Serial.available()) return;
    const char c = Serial.read();
    lastChar = now;
    if (c == '\n') {
        if (!discard) {
            if (used && line[used-1] == '\r') --used;
            line[used] = 0;
            execute(line);
        }
        used = 0;
        discard = false;
    } else if (!discard) {
        if ((!isPrintable(c) && c != '\r') || used >= sizeof(line)-1) {
            reject();
            used = 0;
            discard = true;
        } else {
            line[used++] = c;
        }
    }
}
