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

## Estado da gravação

A montagem passou pelos testes iniciais de tensão com multímetro. Para gravar cada byte, o firmware deverá selecionar o endereço, apresentar o dado e comandar o ciclo de escrita. Para verificar a gravação, deverá ler os endereços programados e comparar os bytes com a imagem de origem. As funções implementadas na imagem recuperada e o protocolo de transferência ainda precisam ser identificados. A gravação e a leitura de retorno da AT28C256 física seguem pendentes.

O destino deste backup é o ATmega328P do gravador. Para a EEPROM do computador, a imagem de boot e do sistema operacional é [rom-completa.hex](../../../simulation/circuit-2/rom-completa.hex).
