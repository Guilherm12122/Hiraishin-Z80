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
| Simulador | SimulIDE 1.1.0-SR2, Z80 a 10 kHz e Uno a 16 MHz. ROM embutida e HEX do Uno incluído no repositório |

O Assembly, o sketch e a fiação estão implementados. Nesta revisão passaram os testes Python, a comparação de imagens e redes e o ERC do KiCad, com zero erros e sete avisos documentados. A execução integrada desta cópia no SimulIDE está pendente. O protótipo físico ainda aguarda o primeiro boot e a integração do Uno. Consulte o [registro de validação](docs/validacao.md) e as [pendências elétricas](hardware/kicad/REV1/VALIDACAO.md).

## Reproduzir

1. Abra o [Circuito 2](simulation/circuit-2/hiraishin-integrado-cis-tudo-por-fios.sim1) no SimulIDE 1.1.0-SR2, confira o firmware do Uno e abra o terminal. Inicie a simulação e aguarde `HIRAISHIN SO 0.1` e `H>`.
2. Digite `HELP`. Para testar a aplicação, digite `LOAD` e envie o [HEX de adivinhação](software/examples/adivinhacao.hex) linha a linha. Espere `+` entre os registros de dados e `LOAD OK` após o EOF. Digite `RUN`.
3. Para verificar os arquivos e a arquitetura, execute na raiz do repositório com Python 3.11 ou superior:

   ```sh
   python -m unittest discover -s tests -v
   python tools/gerar_software.py --verificar
   ```

4. Para montar bootloader, SO, exemplo e diagnósticos, use `python tools/gerar_software.py` com o SjASMPlus 1.24.0 disponível. Para compilar o Uno use Arduino CLI com o núcleo `arduino:avr@1.8.6`. O [guia de reprodução](docs/reproducao.md) traz os comandos, a recuperação de falhas e o teste de reset.
5. Abra o [projeto KiCad REV1](hardware/kicad/REV1/Hiraishin-Z80-REV1.kicad_pro) com o KiCad 10. A [BOM](hardware/bom.csv) distingue as peças previstas no esquema e as referências do protótipo.

## Organização

| Diretório | Conteúdo |
| --- | --- |
| `hardware/kicad/REV1/` | Esquemático, gerador e relatórios |
| `software/` | Bootloader, SO e aplicação |
| `firmware/arduino/` | Fonte e HEX da ponte bidirecional |
| `simulation/circuit-2/` | Simulação oficial, mapeamento dos fios e HEX da ROM |
| `tools/` | Montagem, validação de imagens e envio serial |
| `tests/` | Testes Python e diagnósticos de bancada |
| `docs/` | [Arquitetura](docs/arquitetura.md), [reprodução](docs/reproducao.md), [validação](docs/validacao.md) e [inventário da refatoração](docs/refatoracao.md) |

A licença do repositório está pendente de decisão do autor.
