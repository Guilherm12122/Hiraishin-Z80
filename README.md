# Hiraishin-Z80

Computador didático de 8 bits desenvolvido para o Projeto Garagem do IFSP. O projeto reúne um núcleo Z80, um bootloader e um sistema operacional em Assembly, com um Arduino Uno fazendo a ponte para um terminal serial. O Circuito 2 é a arquitetura oficial desta revisão.

## Especificações e software

| Subsistema | Implementação |
| --- | --- |
| Núcleo | Z80 com barramentos de endereço de 16 bits e dados de 8 bits, lógica de 5 V no esquemático REV1 |
| Memória | EEPROM de 32 KiB em `0000h–7FFFh` e SRAM de 32 KiB em `8000h–FFFFh` |
| E/S | Decodificação por 74x138, portas OR e inversores. Porta `00h` para dados e `01h` para estado/controle, com espelhos até `1Fh` |
| Terminal | Arduino Uno, ponte paralela bidirecional, 9600 baud, 8N1 |
| Software | Boot ROM→RAM, Hiraishin SO 0.1, comandos `HELP`, `LOAD` e `RUN`, carregador Intel HEX e aplicação de adivinhação |
| Simulador | SimulIDE 1.1.0-SR2, Z80 a 1,8432 MHz no circuito oficial e Uno a 16 MHz. Perfil de 10 kHz reservado ao diagnóstico |

As imagens Z80 e AVR foram reproduzidas a partir dos fontes. A bateria integrada passou no SimulIDE nas duas frequências com envio Intel HEX cadenciado. A REV2 passou pela comparação de pinagem e pelo ERC, com zero erros e sete avisos documentados. A bancada já confirmou a alimentação da RAM e o acionamento do botão de reset. A liberação automática do reset e o primeiro boot seguem pendentes. Consulte o [registro de validação](docs/validacao.md) e as [pendências elétricas da REV2](hardware/kicad/REV2/VALIDACAO.md).

## Reproduzir

1. Abra o [Circuito 2 oficial de 1,8432 MHz](simulation/circuit-2/physical/hiraishin-integrado-cis-fisico.sim1) no SimulIDE 1.1.0-SR2.
2. Para testar a aplicação no clock nominal, use o [envio automatizado da bancada](simulation/circuit-2/investigation/relatorio.md). Ele envia o primeiro registro ao receber `Espere +.` e aguarda `+` entre os registros. Para digitação manual, use o [perfil de diagnóstico de 10 kHz](simulation/circuit-2/physical/hiraishin-integrado-cis-fisico-diagnostico.sim1).
3. Para verificar os arquivos e a arquitetura, execute na raiz do repositório com Python 3.11 ou superior:

   ```sh
   python -m unittest discover -s tests -v
   python tools/gerar_software.py --verificar
   ```

4. Para montar bootloader, SO, exemplo e diagnósticos, use `python tools/gerar_software.py` com o SjASMPlus 1.24.0 disponível. Para compilar o Uno use Arduino CLI com o núcleo `arduino:avr@1.8.6`. O [guia de reprodução](docs/reproducao.md) traz os comandos, a recuperação de falhas e o teste de reset.
5. Abra o [projeto KiCad REV2](hardware/kicad/REV2/Hiraishin-Z80-REV2.kicad_pro) com o KiCad 10. Confira a [BOM da REV2](hardware/kicad/REV2/bom.csv) e o [relatório de verificação](hardware/kicad/REV2/VALIDACAO.md).

## Artigo científico

A [revisão 0.2.0 em PDF](docs/article/Hiraishin_Z80_Artigo_IEEE.pdf) documenta a arquitetura e a validação física do gravador de EEPROM. Consulte o [histórico de revisões](docs/article/CHANGELOG.md) e a [situação dos fontes e instruções de compilação](docs/article/README.md#fontes-e-compilação).

## Organização

| Diretório | Conteúdo |
| --- | --- |
| `hardware/kicad/REV1/` | Esquemático, gerador e relatórios |
| `software/` | Bootloader, SO e aplicação |
| `firmware/arduino/` | Ponte bidirecional e [gravador da AT28C256 com utilitário de programação](firmware/arduino/gravador-eeprom/README.md) |
| `hardware/kicad/REV2/` | Projeto atual da protoboard, esquema, PDF, BOM e validação |
| `simulation/circuit-2/` | ROM, fiação histórica usada pelo gerador e simulação oficial em `physical/` |
| `tools/` | Montagem, validação de imagens e envio serial |
| `tests/` | Testes Python e diagnósticos de bancada |
| `docs/` | [Arquitetura](docs/arquitetura.md), [reprodução](docs/reproducao.md), [validação](docs/validacao.md) e [inventário da refatoração](docs/refatoracao.md) |

A licença do repositório está pendente de decisão do autor.

O [mapeamento físico](simulation/circuit-2/physical/hiraishin-mapeamento-fisico.json) acompanha o circuito oficial. O [relatório original de equivalência](simulation/circuit-2/physical/EQUIVALENCIA.md) documenta a transição da REV1.
