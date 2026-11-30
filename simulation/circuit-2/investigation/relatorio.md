# Hiraishin-Z80 — investigação da comunicação serial

Ensaio realizado em 27 de novembro de 2026 no SimulIDE 1.1.0-SR2 para Windows, com cópias instrumentadas do Circuito 2 físico. Os ensaios usaram a ROM, o HEX do Arduino Uno e a aplicação existentes. Os tempos abaixo são do motor de simulação.

## Causa reproduzida

A 1,8432 MHz, adiar o início do primeiro registro para 900 ms depois da instrução `Espere +.` fez o Z80 encerrar a solicitação RX após **566,685 ms com REQ alto, ACK baixo e DRIVE_RX baixo**. A bancada recebeu `LOAD ERRO` **540,583 ms** depois de decodificar o fim de `Espere +.`, antes de transmitir o primeiro caractere Intel HEX. A espera do Z80 já começa enquanto o Uno ainda escoa os caracteres da mensagem pela UART. Por isso o prazo contado do terminal é menor que a largura do pulso.

O `LOAD` chama `getc` antes de validar o primeiro `:`. O esgotamento do laço faz `getc` devolver carry, e esse caminho acaba em `LOAD ERRO`. O mesmo texto também serve para erros do formato, checksum e faixa de endereços. No controle ocioso, a mesma espera em `getc` vence no leitor de comandos e o SO imprime `Timeout serial` seguido de outro prompt. O `+` é o reconhecimento de um registro pelo SO e vem depois dos ACKs elétricos dos bytes individuais.

Com o primeiro registro enviado imediatamente e os demais enviados somente após cada `+`, a carga completa passou à frequência nominal. A pausa idêntica de 900 ms também passou a 10 kHz. Esse contraste controlado demonstra o mecanismo que reproduz os sintomas. O ensaio manual original antecedeu a instrumentação, portanto falta a medição do instante do primeiro byte daquele ensaio específico.

## Ciclos do Z80

Em [`software/os/so.asm`](../../../software/os/so.asm), `tx_idle`, `tx_ack`, `rx_ack` e `low_poll` usam o contador BC iniciado em 20.480. Um T-state corresponde a um período do clock do Z80. A contagem da tabela pressupõe que a condição aguardada nunca ocorre e que não há T-states adicionais de `/WAIT`. [Manual do Z80 da Zilog, UM008011-0816](https://zany80.github.io/documentation/Z80/UserManual.html).

| Laço | Caminho sem resposta por iteração | Total até sair do laço | 10 kHz | 1,8432 MHz |
| --- | --- | ---: | ---: | ---: |
| `tx_idle`, `tx_ack`, `rx_ack` | `IN` 11 + `AND` 7 + `JR cc` 7 + `DEC BC` 6 + `LD A,B` 4 + `OR C` 4 + `JR NZ` 12 T | 1.044.475 T | 104,4475 s | 566,664 ms |
| `low_poll` | `IN` 11 + `AND` 7 + `RET Z` 5 + `DEC BC` 6 + `LD A,B` 4 + `OR C` 4 + `JR NZ` 12 T | 1.003.515 T | 100,3515 s | 544,442 ms |

O último `JR NZ` leva 7 T em vez de 12. A borda de descida de REQ após falha de RX inclui também `LD BC` (10 T), `JR rx_fail` (12 T), `XOR A` (4 T) e `OUT` (11 T). A previsão entre as bordas é de 1.044.512 T. Com o terminal ocioso após a bateria, o SimulIDE mediu **104,4512 s a 10 kHz** e **566,685 ms a 1,8432 MHz**, ambos sem ACK nem DRIVE_RX. O mesmo contador dá um prazo 184,32 vezes menor na frequência nominal. A largura observada no SimulIDE inclui a resolução do relógio e os atrasos das portas do modelo.

O [bootloader](../../../software/bootloader/boot.asm) baixa o controle e executa 64 iterações de `DJNZ` (827 T). A cópia dos 956 bytes do SO por `LDIR` toma 20.071 T. Juntos, os dois trechos dão aproximadamente 11,34 ms no clock nominal e 2,09 s no diagnóstico. O firmware do Uno exige REQ baixo por 20 ms antes de aceitar solicitações. Esses 20 ms e os dois trechos do bootloader têm origens de tempo diferentes, pois o circuito também aplica reset. A passagem do banner e de `HELP` confirma o funcionamento da inicialização nos ensaios, com as condições de reset dos modelos utilizados.

## Arduino, UART e barramento

O [firmware](../../../firmware/arduino/ponte-bidirecional/ponte-bidirecional.ino) usa `Serial.begin(9600)`, cujo modo padrão no Arduino AVR é 8N1. A taxa dá 104,167 µs por bit e 1,0417 ms por byte no fio. Um registro de 16 bytes tem 43 caracteres ASCII, mais o CR, e leva aproximadamente 45,83 ms. A pausa de 900 ms foi aplicada **antes** do início dessa transmissão. O núcleo Arduino AVR de referência configura um buffer RX de 64 posições no Uno, com 63 disponíveis para fila. Uma linha de 44 caracteres cabe nas condições ensaiadas. Enviar várias linhas sem esperar `+` pode exceder o buffer, sobretudo a 10 kHz, e ficou fora da bateria. [Configuração da UART](https://github.com/arduino/ArduinoCore-avr/blob/1.8.6/cores/arduino/HardwareSerial.h), [rotina de recepção](https://github.com/arduino/ArduinoCore-avr/blob/1.8.6/cores/arduino/HardwareSerial_private.h).

O SO seleciona `RX_MODE=1` antes da subida de REQ. O Uno entra em `WAIT_RX` e só prossegue quando `Serial.available()` indica um byte. Ele sobe `DRIVE_RX` para desabilitar a saída do latch TX, coloca o byte em D2–D9 e sobe ACK. Depois de ler o byte, o Z80 baixa REQ, o Uno devolve D2–D9 a entradas, baixa `DRIVE_RX` e baixa ACK. No exemplo nominal para o byte `H`, `DRIVE_RX` subiu em 74,046563 ms, ACK em 74,144375 ms e REQ caiu em 74,189089 ms. O intervalo `DRIVE_RX↑ → ACK↑` foi de 97,813 µs nesse byte. A captura mede os sinais D10–D13 e o valor lógico de D2–D9 na subida de ACK. Ela verifica a ordem digital de habilitação, sem medir corrente de contenção ou margem elétrica.

## Correção de procedimento e resultados

A correção validada foi automatizar o envio. O emissor aguarda `Espere +.\r\n`, envia a primeira linha imediatamente, aguarda `+` para cada registro de dados, envia o EOF e aguarda `LOAD OK` e o prompt. O uso da mesma UART a 9600 baud nas duas frequências confirma que não foi necessário mudar o timeout do SO para carregar arquivos. O limite nominal ainda afeta a digitação manual e a mensagem durante ociosidade. A política de espera do SO continua a mesma. O [emissor Linux do repositório](../../../tools/enviar-programa.py) implementa a cadência por registro com LF. O ensaio do Windows utilizou o componente de teste com CR.

| Ensaio | Boot, HELP e RUN sem carga | LOAD e EOF | RUN, jogo e retorno | Checksum inválido |
| --- | --- | --- | --- | --- |
| 1,8432 MHz, envio imediato | Passaram | 11 `+`, `LOAD OK` e prompt | `3 → Maior!`, `7 → Acertou!`, `Retorno ao SO` e prompt | Rejeitado com `LOAD ERRO` e prompt |
| 1,8432 MHz, pausa de 900 ms | Passaram | `LOAD ERRO` antes de chamar o envio do primeiro registro | — | — |
| 10 kHz, envio imediato | Passaram | 11 `+`, `LOAD OK` e prompt | `3 → Maior!`, `7 → Acertou!`, `Retorno ao SO` e prompt | Rejeitado com `LOAD ERRO` e prompt |
| 10 kHz, pausa de 900 ms | Passaram | 11 `+`, `LOAD OK` e prompt | `3 → Maior!`, `7 → Acertou!`, `Retorno ao SO` e prompt | Rejeitado com `LOAD ERRO` e prompt |

Em cada bateria de envio imediato, os 537 bytes emitidos foram comparados em ordem com os 537 valores lidos em D2–D9 nas subidas de ACK em modo RX. Houve zero divergências. O primeiro `+` chegou 46,833 ms depois da chamada de envio do primeiro registro a 1,8432 MHz e 2,189 s a 10 kHz. A captura de 10 kHz com pausa vem da primeira execução da bancada, que já contava bytes, mas ainda não comparava o valor de cada um.

## Reproduzir e consultar as capturas

Execute `python simulation/circuit-2/investigation/gerar_ensaios.py` na raiz. Abra as cópias `nominal-pronto.sim1`, `nominal-pausa-900ms.sim1`, `diagnostico-pronto.sim1` e `diagnostico-pausa-900ms.sim1` em `build/investigacao/` e inicie cada circuito. O componente [`HiraTrace`](trace.as) substitui exclusivamente o transmissor do terminal por uma fonte UART programada. O terminal original continua ligado à saída do Uno para observação. O script registra bordas por callback e agenda a UART em tempo simulado a cada 20,833 µs, em cinco passos por bit. Os registros Intel HEX vêm de [`adivinhacao.hex`](../../../software/examples/adivinhacao.hex).

- [1,8432 MHz, envio imediato](nominal-pronto.txt) e [1,8432 MHz, pausa de 900 ms](nominal-pausa-900ms.txt).
- [10 kHz, envio imediato](diagnostico-pronto.txt) e [10 kHz, pausa de 900 ms](diagnostico-pausa-900ms.txt).

As capturas são os eventos `HIRA_TRACE` extraídos do console. Os tempos em ps referem-se à simulação, e o tempo de execução no Windows depende da carga do motor. O controle com envio imediato manteve a mesma frequência, circuito lógico, firmware e ROM da reprodução da falha nominal. Nenhum defeito do motor foi necessário para obter o erro. A bancada exercita a UART modelada do Arduino e evita a latência da interface gráfica. O envio interativo no Windows, o despejo contínuo do arquivo sem esperar `+`, níveis e tempos analógicos na protoboard e o emissor Linux por uma porta real ficaram fora da medição. [Documentação de componentes programáveis do SimulIDE](https://simulide.com/p/scripted/).

Os 12 testes estáticos do repositório também passaram. As mudanças desta investigação estão no diretório de ensaios. As cópias geradas permanecem em `build/`, sem promoção a perfil oficial.
