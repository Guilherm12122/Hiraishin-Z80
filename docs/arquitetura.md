# Arquitetura do Circuito 2

O Z80 acessa a EEPROM e a SRAM por A0–A14 e D0–D7. A15 seleciona o banco. A lógica qualifica os acessos com `MREQ_N` e bloqueia refresh com `RFSH_N`. As memórias recebem `RD_N` em /OE. A SRAM recebe `WR_N` em /WE. A EEPROM tem /WE fixo em nível alto e é gravada fora do circuito.

## Mapa de memória

| Faixa | Uso oficial |
| --- | --- |
| `0000h–3FFFh` | Boot e vetores na EEPROM |
| `4000h–7FFFh` | Imagem do SO na EEPROM |
| `8000h–BFFFh` | SO em execução na SRAM |
| `C000h–EFFFh` | Aplicação carregada |
| `F000h–FFFFh` | Estado do SO, linha de comando, buffer de registro e pilha |

Em `0000h`, o boot desabilita interrupções, inicializa SP em `FFFEh`, grava zero no latch de controle e copia a imagem do SO de `4000h` para `8000h`. O tamanho vem dos bytes montados em vez de uma constante manual. O SO inicia em `8000h`. A validade da aplicação fica em `F000h`, a linha em `F100h` e o buffer temporário em `F200h`. No retorno da aplicação, o SO retoma o prompt.

| Vetor | Serviço para a aplicação |
| --- | --- |
| `0008h` | `PUTCHAR` envia o caractere de A |
| `0010h` | `GETCHAR` recebe o caractere em A |
| `0018h` | `PUTS` envia a cadeia terminada por zero apontada por HL |

Os serviços seriais indicam timeout pelo carry. A aplicação começa em `C000h`, retorna por `RET` e deve preservar as áreas de trabalho e pilha.

## Mapa de E/S

O 74x138 usa A7–A5 e habilita a janela `00h–1Fh` somente com `IORQ_N=0` e `M1_N=1`. A qualificação por /M1 bloqueia reconhecimento de interrupção. O byte alto do endereço de E/S é ignorado. As demais saídas do decodificador ficam livres.

| Endereço canônico | Espelhos | Escrita | Leitura |
| --- | --- | --- | --- |
| `00h` | Pares até `1Eh` | Captura D0–D7 no latch TX | Retorno do Uno em D0–D7 quando `DRIVE_RX=1` |
| `01h` | Ímpares até `1Fh` | Bit 0 `REQ`, bit 1 `RX_MODE` | Bit 0 `ACK`, bits 1–7 em zero pelo buffer de estado |

## Ponte Arduino e handshake

| Pino do Uno | Sinal |
| --- | --- |
| D2–D9 | P0–P7 do barramento da ponte |
| D10 | `REQ` do latch de controle |
| D11 | `ACK` do firmware |
| D12 | `RX_MODE` do latch de controle |
| D13 | `DRIVE_RX`, desabilita o latch TX durante RX |
| D0/D1 | UART do terminal em simulação. No Uno físico, ligada à ponte USB do módulo |

Em TX, a CPU grava o byte em `00h`, escreve `01h` no controle e espera ACK alto. Então escreve `00h` no controle e espera ACK baixo. Em RX, a CPU escreve `02h`, espera ACK baixo, escreve `03h` e espera ACK alto. Lê `00h`, volta o controle para `02h`, aguarda ACK baixo e restaura `00h`.

O Uno só atende um pedido por vez. Ele eleva `DRIVE_RX` antes de usar D2–D9 como saídas e volta esses pinos a entradas antes de desabilitar `DRIVE_RX`. Os buffers de RX e ACK têm enables separados e devem soltar o barramento da CPU ao fim da leitura. O SO cancela o pedido em timeout. Em caso de reset durante a transferência, reinicie a carga desde o primeiro registro.

## Carregador

`HELP` mostra os comandos e `RUN` exige uma carga válida. `LOAD` recebe registros Intel HEX dos tipos 00 e 01, com dados contíguos desde `C000h` e limite exclusivo em `F000h`. Cada registro de dados aceita até 16 bytes. O SO verifica checksum, tamanho e endereço antes de copiar o registro. `+` libera o próximo registro e um EOF válido termina a carga com `LOAD OK`. Uma carga incompleta ou rejeitada invalida `RUN`, mesmo que registros anteriores já tenham sido copiados.
