// Hiraishin v1: barramento compartilhado D2..D9. Incompativel com circuito TX antigo.
// D10 REQ, D11 ACK, D12 RX_MODE (latch controle bit1), D13 DRIVE_RX.
// DRIVE_RX=1 desabilita /OE do latch TX ANTES de tornar D2..D9 saidas.
const uint8_t REQ_PIN=10, ACK_PIN=11, MODE_PIN=12, DRIVE_PIN=13;
enum State { SYNC, READY, WAIT_TX, WAIT_RX, HOLD };
State state=SYNC;
unsigned long lowSince=0;
bool lowSeen=false;
uint8_t txByte=0;

void releaseBus() {
  // Primeiro retirar os drivers do AVR. Depois permitir a saida do latch.
  for(uint8_t p=2;p<=9;++p) { pinMode(p,INPUT); digitalWrite(p,LOW); }
  digitalWrite(DRIVE_PIN,LOW);
}
void setup() {
  digitalWrite(ACK_PIN,LOW); pinMode(ACK_PIN,OUTPUT);
  digitalWrite(DRIVE_PIN,LOW); pinMode(DRIVE_PIN,OUTPUT);
  releaseBus(); pinMode(REQ_PIN,INPUT); pinMode(MODE_PIN,INPUT);
  Serial.begin(9600);
}
void loop() {
  bool req=digitalRead(REQ_PIN)==HIGH;
  switch(state) {
    case SYNC:
      if(req) lowSeen=false;
      else if(!lowSeen) { lowSeen=true; lowSince=millis(); }
      else if(millis()-lowSince>=20) state=READY;
      break;
    case READY:
      if(req) {
        if(digitalRead(MODE_PIN)==HIGH) state=WAIT_RX;
        else {
          txByte=0;
          for(uint8_t bit=0;bit<8;++bit)
            if(digitalRead(2+bit)==HIGH) txByte|=(1U<<bit);
          state=WAIT_TX;
        }
      }
      break;
    case WAIT_TX:
      if(!req) state=READY;
      else if(Serial.availableForWrite()>0) {
        Serial.write(txByte); digitalWrite(ACK_PIN,HIGH); state=HOLD;
      }
      break;
    case WAIT_RX:
      if(!req) state=READY;
      else if(Serial.available()>0) {
        uint8_t value=Serial.read();
        digitalWrite(DRIVE_PIN,HIGH);
        // Latch desabilitado. Preparar valores antes de habilitar os drivers.
        for(uint8_t bit=0;bit<8;++bit) digitalWrite(2+bit,(value>>bit)&1);
        for(uint8_t p=2;p<=9;++p) pinMode(p,OUTPUT);
        digitalWrite(ACK_PIN,HIGH); state=HOLD;
      }
      break;
    case HOLD:
      if(!req) {
        releaseBus(); digitalWrite(ACK_PIN,LOW); state=READY;
      }
      // ACK persiste: REQ alto nunca causa reenvio. Reset da CPU baixa REQ.
      break;
  }
}
