// Bancada experimental: UART 9600 8N1 e medição do handshake.
IoPin@ tx = component.getPin("TX");
IoPin@ rx = component.getPin("RX");
IoPin@ req = component.getPin("REQ");
IoPin@ ack = component.getPin("ACK");
IoPin@ mode = component.getPin("MODE");
IoPin@ drive = component.getPin("DRIVE");
IoPort@ data = component.getPort("PORTB");
uint gap = 0;
uint getGapMs() { return gap; }
void setGapMs(uint value) { gap = value; }

array<string> records = {/* RECORDS */};
string history, sending, expected;
uint step, recordIndex, position, bitTick, received, rxAge;
uint accepted, sent, mismatches, timeoutCount, detail;
uint64 reqStarted, driveStarted, ackStarted, loadPrompt;
bool oldReq, oldAck, oldMode, oldDrive, rxLast, receiving, requestHadAck, requestHadDrive, rxRequest;

void log(string message) { print("HIRA_TRACE " + component.circTime() + " ps " + message); }
bool ends(string token)
{
    uint size = history.length();
    return size >= token.length() && history.substr(size - token.length()) == token;
}
bool has(string token) { return history.findFirst(token) >= 0; }
void send(string message)
{
    sending = message + "\r"; position = 0; bitTick = 0;
    expected += sending;
    log("TX " + message);
}
void reset()
{
    history = ""; sending = ""; expected = ""; step = 0; recordIndex = 0; mismatches = 0;
    bitTick = 0; position = 0; accepted = 0; sent = 0; timeoutCount = 0; detail = 0;
    requestHadAck = false; requestHadDrive = false; rxRequest = false; receiving = false;
    reqStarted = 0; driveStarted = 0; ackStarted = 0;
    tx.setPinMode(3); tx.setOutState(true);
    rx.setPinMode(1);
    req.setPinMode(1); ack.setPinMode(1); mode.setPinMode(1); drive.setPinMode(1);
    data.setPinMode(1);
    oldReq = false; oldAck = false; oldDrive = false; oldMode = false; rxLast = true;
    req.changeCallBack(element, true); ack.changeCallBack(element, true);
    mode.changeCallBack(element, true); drive.changeCallBack(element, true);
    log("START gap_ms=" + gap);
    component.addEvent(20833333);
}
void voltChanged()
{
    bool r = req.getInpState(), a = ack.getInpState();
    bool m = mode.getInpState(), d = drive.getInpState();
    uint64 now = component.circTime();
    if (m != oldMode && detail < 10) log(m ? "RX_MODE=1" : "RX_MODE=0");
    if (r && !oldReq)
    {
        reqStarted = now; requestHadAck = a; requestHadDrive = d; rxRequest = m;
        if (m && detail < 10) log("REQ up RX");
    }
    if (d && !oldDrive)
    {
        driveStarted = now;
        requestHadDrive = true;
        if (detail < 10) log("DRIVE_RX up");
    }
    if (a && !oldAck)
    {
        requestHadAck = true; ackStarted = now;
        if (m)
        {
            uint value = data.getInpState();
            if (accepted >= expected.length() || value != expected[accepted])
            {
                mismatches++;
                log("FAIL RX byte index=" + accepted + " observed=" + value);
            }
            accepted++;
            if (detail < 10)
                log("ACK up RX byte=" + value + " req_ps="
                    + (now - reqStarted) + " after_drive_ps=" + (now - driveStarted));
        }
    }
    if (!r && oldReq && rxRequest)
    {
        if (!requestHadAck && timeoutCount < 6)
        {
            timeoutCount++;
            log("REQ down without ACK width_ps=" + (now - reqStarted)
                + (requestHadDrive ? " DRIVE_RX asserted" : " DRIVE_RX low"));
        }
        if (requestHadAck && detail < 10) log("REQ down after_ack_ps=" + (now - ackStarted));
    }
    if (!d && oldDrive && detail < 10) log("DRIVE_RX down");
    if (!a && oldAck && detail < 10 && rxRequest) { log("ACK down"); detail++; }
    oldReq = r; oldAck = a; oldMode = m; oldDrive = d;
}
void checkTranscript()
{
    if (sending.length() != 0) return;
    if (step == 0 && ends("H> ") && has("HIRAISHIN SO 0.1"))
    { log("PASS boot"); step++; send("HELP"); }
    else if (step == 1 && ends("H> ") && has("LOAD: Intel HEX em C000h"))
    { log("PASS HELP"); step++; send("RUN"); }
    else if (step == 2 && ends("H> ") && has("Sem aplicacao valida"))
    { log("PASS RUN sem carga"); step++; history = ""; send("LOAD"); }
    else if (step == 3 && ends("Espere +.\r\n"))
    { log("PASS LOAD prompt"); loadPrompt = component.circTime(); detail = 0; step++; }
    else if (step == 4)
    {
        if (has("LOAD ERRO"))
        {
            log("FAIL LOAD before first stimulus elapsed_ps=" + (component.circTime() - loadPrompt));
            step = 99;
        }
        else if (component.circTime() - loadPrompt >= uint64(gap)*1000000000)
        { history = ""; step++; send(records[0]); }
    }
    else if (step == 5)
    {
        if (ends("+") && recordIndex + 1 < records.length())
        { log("PASS record " + recordIndex + " plus"); history = ""; recordIndex++; send(records[recordIndex]); }
        else if (ends("H> ") && has("LOAD OK"))
        { log("PASS EOF"); step++; history = ""; send("RUN"); }
        else if (has("LOAD ERRO"))
        { log("FAIL LOAD after stimulus sent=" + sent + " accepted=" + accepted); step = 99; }
    }
    else if (step == 6 && has("Adivinhe o numero") && ends("\n"))
    { log("PASS RUN"); step++; history = ""; send("3"); }
    else if (step == 7 && has("Maior!") && ends("\n"))
    { log("PASS Maior"); step++; history = ""; send("7"); }
    else if (step == 8 && has("Acertou!") && has("Retorno ao SO") && ends("H> "))
    { log("PASS retorno"); step++; history = ""; send("LOAD"); }
    else if (step == 9 && ends("Espere +.\r\n"))
    { step++; history = ""; send(records[0].substr(0, records[0].length()-2) + "41"); }
    else if (step == 10 && has("LOAD ERRO") && ends("H> "))
    {
        log("PASS checksum invalido");
        log("DONE sent=" + sent + " accepted=" + accepted + " mismatches=" + mismatches);
        step = 99;
    }
}
void runEvent()
{
    if (sending.length() != 0)
    {
        if (bitTick % 5 == 0)
        {
            uint bit = bitTick / 5;
            tx.setOutState(bit == 9 || (bit != 0 && ((sending[position] >> (bit-1)) & 1) != 0));
        }
        if (++bitTick == 50)
        { sent++; bitTick = 0; if (++position == sending.length()) sending = ""; }
    }
    bool value = rx.getInpState();
    if (!receiving && !value && rxLast)
    { receiving = true; rxAge = 0; received = 0; }
    else if (receiving)
    {
        rxAge++;
        if (rxAge >= 7 && rxAge <= 42 && (rxAge - 7) % 5 == 0 && value)
            received |= 1 << ((rxAge - 7) / 5);
        if (rxAge == 47)
        {
            if (value) { string ch = " "; ch[0] = uint8(received); history += ch; }
            else log("WARN UART stop bit low");
            receiving = false;
        }
    }
    rxLast = value;
    checkTranscript();
    if (step != 99) component.addEvent(20833333);
}
