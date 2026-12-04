# Firmware do gravador de EEPROM

O gravador de bancada usa um Arduino Uno com ATmega328P e dois registradores de deslocamento 74HC595N em cascata para programar a AT28C256. Pelo projeto, três pinos digitais do Arduino comandam os registradores, cujas saídas fornecem as 15 linhas de endereço da EEPROM. O Arduino controla diretamente o barramento de dados de oito bits e os sinais de seleção, leitura e escrita (`/CE`, `/OE` e `/WE`).

## Backup do Arduino

O arquivo [gravador-backup-01.hex](gravador-backup-01.hex) preserva a imagem compilada que estava na Flash do Uno durante os testes elétricos do gravador. Duas leituras independentes com AVRDUDE produziram arquivos Intel HEX idênticos. O repositório guarda uma das cópias com os bytes originais, inclusive as quebras de linha.

| Verificação | Resultado |
| --- | --- |
| Tamanho do arquivo Intel HEX | 78.861 bytes |
| SHA-256 do arquivo | `8eabdfd28bd7c540869db26a1c36748d1395b1e25e75417dced3569aaf459799` |
| Intervalo de Flash extraído | `0x0000–0x7FFF` (32.768 bytes) |
| Integridade do formato | Checksums válidos, endereços sem sobreposição e registro de fim presente |

A leitura preserva a Flash inteira, incluindo a região reservada ao bootloader. Para conferir o arquivo no PowerShell, execute `Get-FileHash .\gravador-backup-01.hex -Algorithm SHA256` nesta pasta.

## Firmware atual e imagem do Z80

O [sketch do gravador](gravador-eeprom.ino) lê, grava e verifica cada byte. A [ferramenta do PC](programar_rom.py) faz backup antes de habilitar a escrita e compara a leitura final de todos os endereços com a [imagem do Z80](../../../simulation/circuit-2/rom-completa.hex). A continuidade, o isolamento e os três pull-ups de aproximadamente 10 kΩ foram conferidos pelo montador. Upload, ensaio deste sketch, transferência da EEPROM e boot físico seguem pendentes.

## Pinagem de bancada

### Arduino

| Pino | Função |
|---|---|
| D2 | DATA dos registradores |
| D3 | CLOCK dos registradores |
| D4 | LATCH dos registradores |
| D5 | EEPROM D0 |
| D6 | EEPROM D1 |
| D7 | EEPROM D2 |
| D8 | EEPROM D3 |
| D9 | EEPROM D4 |
| D10 | EEPROM D5 |
| D11 | EEPROM D6 |
| D12 | EEPROM D7 |
| A0 | /CE |
| A1 | /OE |
| A2 | /WE |

### Registradores 74HC595N

CI1 é o registrador conectado diretamente ao Arduino pelo sinal DATA. CI2 é o registrador seguinte da cascata.

- Arduino D2 → CI1 pino 14.
- Arduino D3 → ambos os pinos 11.
- Arduino D4 → ambos os pinos 12.
- CI1 pino 9 → CI2 pino 14.
- Ambos os pinos 16 → +5 V.
- Ambos os pinos 8 → GND.
- Ambos os pinos 10 → +5 V.
- Ambos os pinos 13 → GND.

### Barramento de endereços

| Endereço | Origem | Pino AT28C256 |
|---|---|---|
| A0 | CI1 p15 | 10 |
| A1 | CI1 p1 | 9 |
| A2 | CI1 p2 | 8 |
| A3 | CI1 p3 | 7 |
| A4 | CI1 p4 | 6 |
| A5 | CI1 p5 | 5 |
| A6 | CI1 p6 | 4 |
| A7 | CI1 p7 | 3 |
| A8 | CI2 p15 | 25 |
| A9 | CI2 p1 | 24 |
| A10 | CI2 p2 | 21 |
| A11 | CI2 p3 | 23 |
| A12 | CI2 p4 | 2 |
| A13 | CI2 p5 | 26 |
| A14 | CI2 p6 | 1 |

### Barramento de dados

| Arduino | AT28C256 |
|---|---|
| D5 | p11 |
| D6 | p12 |
| D7 | p13 |
| D8 | p15 |
| D9 | p16 |
| D10 | p17 |
| D11 | p18 |
| D12 | p19 |

### Controle e alimentação

- Arduino A0 → EEPROM p20 (/CE).
- Arduino A1 → EEPROM p22 (/OE).
- Arduino A2 → EEPROM p27 (/WE).
- Cada sinal de controle possui um resistor independente de 10 kΩ para +5 V.
- EEPROM p28 → +5 V.
- EEPROM p14 → GND.
- Capacitor de 100 nF entre VCC e GND.


## Comunicação e temporização

115200 baud, comandos ASCII em maiúsculas, terminador LF ou CRLF, um comando por resposta. Endereços têm quatro dígitos hex e dados dois. O Uno envia READY ao iniciar. I desarma e deixa os dados como entradas; E arma; A aaaa apresenta o endereço e desarma; D dd apresenta o dado com os controles inativos e desarma (ensaio exclusivamente sem EEPROM); R aaaa devolve dois dígitos hex. W aaaa dd e P aaaa dd exigem E prévio. Respostas OK ou ERR com motivo. Um comando inválido, falha de verificação ou cinco segundos sem atividade de escrita desarmam o gravador. Uma linha parcial expira em um segundo e seu restante é descartado até LF.

O byte alto sai primeiro, MSB primeiro, atravessa CI1 e fica em CI2; o baixo permanece em CI1. O pulso de latch atualiza as duas saídas juntas. No ATmega328P, PD2–PD4 comandam os registradores, PD5–PD7 e PB0–PB4 formam os dados e PC0–PC2 controlam /CE, /OE e /WE. Na partida, os pull-ups externos inibem a memória enquanto os pinos são entradas. O sketch inicializa os latches de controle em HIGH antes de habilitar as saídas. Na leitura, libera os oito dados antes de baixar /CE e /OE. Durante toda escrita mantém /OE alto.

Para o Uno de 16 MHz, o pulso de /WE e as guardas antes/depois usam 16 ciclos de atraso cada (1 µs). A AT28C256 especifica tAS ≥ 0 ns, tAH e tDS ≥ 50 ns, tDH ≥ 0 ns, tWP ≥ 100 ns e tWPH ≥ 50 ns. O acesso de leitura usa 2 µs. O firmware aguarda 12 ms antes da leitura de confirmação, acima do ciclo interno máximo de 10 ms da versão padrão. Confira a identificação do chip antes de usar com outra variante. [Datasheet Microchip, seções 6.2–6.11](https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/AT28C256-Industrial-Grade-256-Kbit-Paged-Parallel-EEPROM-Data-Sheet-DS20006386.pdf)

P transmite AA@5555, 55@2AAA, A0@5555 e o byte solicitado em um bloco com interrupções suspensas. A sequência pode **ativar a proteção persistente**; use-a apenas por escolha explícita. Nenhuma rotina desabilita SDP automaticamente. Auditoria estática do ELF (core AVR 1.8.8): o pior caminho do laço de endereço custa até 16 ciclos por bit, 256 ciclos no total. Os laços fixos de preparação de dados custam até 40 ciclos; os três atrasos somam 48 ciclos. Incluindo controle, chamada, retorno e preparação da chamada seguinte, a distância entre bordas equivalentes consecutivas fica abaixo de 512 ciclos (32 µs), inferior ao limite tBLC de 150 µs. Esta verificação de código não mede bordas na protoboard; a operação SDP está pendente de bancada.

## Preparar no Windows

Na raiz do repositório, com Python 3.11+ e Arduino CLI no PATH:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -r firmware/arduino/gravador-eeprom/requirements.txt
$py = '.\.venv\Scripts\python.exe'
$cli = "$env:LOCALAPPDATA\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"
$grav = '.\firmware\arduino\gravador-eeprom'
$script = "$grav\programar_rom.py"
$rom = '.\simulation\circuit-2\rom-completa.hex'
& $cli compile --fqbn arduino:avr:uno --build-path build/eeprom-uno $grav
& $py $script --dry-run $rom
& $py -m unittest discover -s "$grav\tests" -v
```

A imagem contém 993 bytes explícitos. O projeto compara a ROM embutida no SimulIDE preenchendo lacunas com **00** em `tools/gerar_software.py`. A expansão física usa o mesmo valor em 0000–7FFF. SHA-256 dos 32 KiB: `0793a2472edee3ab4a1d64cc2d410dafc457d4ee77751c384a90287ceb1cdaa5`. O vetor C3 00 01 salta para 0100h. O boot usa LDIR para copiar o SO a partir da ROM em 4000h para a RAM em 8000h e salta para 8000h. Consulte [boot.asm](../../../software/bootloader/boot.asm) e o [gerador](../../../tools/gerar_software.py).

## Ensaio posterior sem a EEPROM

Primeiro confirme com o montador que a EEPROM está fora do gravador e que é o Uno do gravador. Identifique a porta com `& $cli board list`. **Somente após autorização para o upload**, use `& $cli upload --fqbn arduino:avr:uno --port COM5 --input-dir build/eeprom-uno $grav`, substituindo COM5 pela porta real. No monitor serial, selecione 115200 e final de linha LF. Envie I e confira +5 V nos três controles em relação a GND. Nos ensaios A e D, meça nos pontos que receberão os pinos da EEPROM. Faça cada leitura antes de enviar o próximo comando.

| Ensaio | Comandos na ordem | Resultado esperado |
|---|---|---|
| Endereços extremos | A 0000, A 7FFF | Todos baixos e depois todos altos |
| Um endereço por vez (A0–A14) | A 0001, A 0002, A 0004, A 0008, A 0010, A 0020, A 0040, A 0080, A 0100, A 0200, A 0400, A 0800, A 1000, A 2000, A 4000 | Só a linha correspondente sobe. Em **A 0400**, confira A10 no **pino 21**, vindo de CI2 p2 |
| Dados extremos | D 00, D FF | Oito baixos e depois oito altos |
| Um dado por vez (D0–D7) | D 01, D 02, D 04, D 08, D 10, D 20, D 40, D 80 | Só o bit correspondente sobe |
| Encerramento | I | Controles altos e dados liberados |

## Operação posterior com EEPROM instalada

Após aprovação elétrica, desligue as duas montagens e transfira a EEPROM respeitando o pino 1. Feche o monitor serial antes de abrir a porta pelo Python. Os comandos abaixo são operações independentes. Confira a porta e use o modo desejado.

```powershell
& $py $script COM5 --backup-only
& $py $script COM5 $rom --verify-only
& $py $script COM5 $rom
# Alternativa explicitamente protegida, após avaliar SDP:
& $py $script COM5 $rom --sdp
```

O backup exclusivo lê os 32 KiB sem armar o Uno. Preserve esse arquivo. Antes da programação integral, em bancada autorizada, teste endereços com um único bit diferente (por exemplo 0000 e 0400 para A10). Guarde os bytes originais; escreva padrões distintos com E e W, desarme com I, leia ambos com R, confira independência e restaure os originais. Repita para os demais bits. Uma falha em W exige diagnóstico antes de decidir sobre SDP. Uma escrita manual exige E explícito e deve ser feita somente após decidir endereço e dado.

A programação pelo PC salva um backup completo, solicita a palavra GRAVAR e envia somente os bytes diferentes. A comparação final lê todos os 32.768 bytes e salva o dump mesmo se a comparação divergir. Após desligar e religar o gravador, repita --verify-only para testar persistência. Desligue antes de reinstalar o CI no Hiraishin. Em caso de timeout ou desconexão, preserve o backup inicial, reabra a sessão e use verificação antes de decidir retomar.
