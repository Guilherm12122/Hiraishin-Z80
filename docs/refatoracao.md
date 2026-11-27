# Inventário da refatoração

O histórico existente foi preservado. A branch local `recovery/pre-refatoracao-rev1`, commit `63a92be`, conserva a árvore anterior e os sete arquivos locais da REV1. O ZIP recuperado e a pasta extraída continuam fora do repositório.

## Estrutura

```text
Anterior                           Atual
docs/                              docs/
  arquitetura/, arquivo/            arquitetura.md, reproducao.md
  componentes/, estudo/             validacao.md, refatoracao.md
  proposta/, testes/
firmware/arduino/serial-tx/         firmware/arduino/ponte-bidirecional/
firmware/testes/                   software/{bootloader,os,examples}/
hardware/rascunhos/                 hardware/bom.csv
hardware/kicad/REV1/ (local)        hardware/kicad/REV1/
scripts/montar.ps1                 tools/
simulacao/                         simulation/circuit-2/
tests/                             tests/diagnostics/ e testes Python
```

## Movidos

De `firmware/testes/` para `tests/diagnostics/`, com os mesmos fontes e imagens:

- `teste-ram.asm` e `teste-ram.hex`
- `teste-copia-ram.asm` e `teste-copia-ram.hex`

## Removidos

| Caminho | Arquivos removidos |
| --- | --- |
| `docs/` | `README-escopo.md`, `README.md` |
| `docs/arquitetura/` | `diagrama-minimo.svg`, `guia-arquitetura.html` |
| `docs/arquivo/` | `componentes-planejamento-inicial.json`, `diagrama-oficial-historico.svg`, `prompt-mapa-de-es.md`, `prompt-mapa-de-memoria.md`, `prototipo-minimo-protoboard-conceitual.png` |
| `docs/componentes/` | `README.md` |
| `docs/estudo/` | `arquitetura-para-estudo.html`, `bootloader-e-sistema-operacional.html` |
| `docs/proposta/` | `diagrama-proposta.png`, `mapa-de-es-proposta.png`, `mapa-de-memoria-proposta.png`, `proposta.pdf`, `proposta.tex`, `respostas.txt` |
| `docs/testes/` | `montador.md`, `teste-ram.md`, `teste-serial-tx.md` |
| `firmware/arduino/serial-tx/` | `serial-tx.ino`, `serial-tx.ino.hex` |
| `firmware/testes/` | `teste-serial-tx.asm`, `teste-serial-tx.hex` |
| `hardware/rascunhos/` | `design-pc16550d-historico.json` |
| `scripts/` | `montar.ps1`, sucedido pelo gerador Python de software |
| `simulacao/` | `README.md`, `hiraishin-nucleo.sim1`, `hiraishin-serial-tx.sim1`, `z80-mini-corrigido.sim1`, `z80-mini-diagnostico.sim1` |

## Modificados e adicionados

- **Raiz.** `README.md` reescrito, `.gitignore` atualizado e `.gitattributes` adicionado para registrar os artefatos de texto com LF.
- **Documentação.** `docs/arquitetura.md`, `docs/reproducao.md`, `docs/validacao.md` e este inventário.
- **Hardware.** `hardware/bom.csv` adicionado. Entraram no Git `Hiraishin-Z80-REV1.kicad_pro`, `Hiraishin-Z80-REV1.kicad_sch`, `Hiraishin-Z80-REV1.net.xml`, `gerar_esquematico.py`, `VALIDACAO.md`, `comparacao-netlist.json` e `erc.json`. Os dois arquivos editáveis foram preservados e o gerador e os relatórios passaram a usar a referência interna.
- **Simulação.** `hiraishin-integrado-cis-tudo-por-fios.sim1`, `hiraishin-mapeamento-fios.json` e `rom-completa.hex` em `simulation/circuit-2/`. A ROM embutida foi alinhada ao fonte e o caminho do Uno passou a ser relativo ao clone.
- **Software e firmware.** `software/bootloader/boot.asm`, `software/os/so.asm`, `software/examples/adivinhacao.asm` e `adivinhacao.hex`. Em `firmware/arduino/ponte-bidirecional/`, `ponte-bidirecional.ino` e `ponte-bidirecional.ino.hex`.
- **Ferramentas e testes.** `tools/gerar_software.py`, `tools/intel_hex.py`, `tools/enviar-programa.py` e `tests/test_artifacts.py` adicionados. `tests/test_architecture.py` atualizado para a janela de E/S e a netlist oficiais.

A fiação direta permite reconstruir as redes sem as variantes de túneis e seus JSON auxiliares. A [validação](validacao.md) registra as diferenças de clock, ROM e parâmetros entre as variantes. A configuração de produção física continua aberta, conforme o [relatório elétrico](../hardware/kicad/REV1/VALIDACAO.md).
