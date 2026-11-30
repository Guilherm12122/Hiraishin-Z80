# Guia de reprodução

Execute os comandos na raiz do repositório com Python 3.11 ou superior. Os scripts Python usam a biblioteca padrão. No Windows, o Python 3.11 incluído no KiCad 10 também atende aos comandos de validação.

## SimulIDE

O [Circuito 2 oficial](../simulation/circuit-2/physical/hiraishin-integrado-cis-fisico.sim1) usa 1,8432 MHz. Para a bateria automatizada de carga e execução nas duas frequências, siga o [relatório da bancada instrumentada](../simulation/circuit-2/investigation/relatorio.md). O timeout nominal é de cerca de 567 ms em tempo simulado.

1. Para o roteiro manual, abra o [perfil de diagnóstico de 10 kHz](../simulation/circuit-2/physical/hiraishin-integrado-cis-fisico-diagnostico.sim1) no SimulIDE 1.1.0-SR2. Confira Uno a 16 MHz. Se o programa do Uno não carregar automaticamente, selecione [ponte-bidirecional.ino.hex](../firmware/arduino/ponte-bidirecional/ponte-bidirecional.ino.hex) nas propriedades do módulo. A ROM já está embutida.
2. Abra o monitor de `SerialTerm-70` pelo menu de contexto. Configure 9600 baud, 8 bits, sem paridade, um bit de parada e envio CR ou CRLF. Inicie a simulação e aguarde `HIRAISHIN SO 0.1`, `HELP LOAD RUN` e `H>`.
3. Confira que `HELP` responde e que `RUN` antes de `LOAD` informa que falta uma aplicação válida.
4. Digite `LOAD` e espere `Espere +.`. Abra [adivinhacao.hex](../software/examples/adivinhacao.hex) em um editor. Envie uma linha de cada vez e espere `+` após cada registro de dados. Após `:00000001FF`, aguarde `LOAD OK` e o prompt.
5. Digite `RUN`, depois `3` e `7`. Espere `Maior!`, `Acertou!`, `Retorno ao SO` e o prompt. `Q` encerra a aplicação.
6. Com o clock e o Uno funcionando, acione o botão `RESET CPU` do modelo e confirme que `RESET_N` fica baixo por pelo menos três ciclos completos. O banner deve reaparecer e `RUN` deve rejeitar a carga anterior. Repita durante um pedido ativo e confira a recuperação do handshake.
7. Em nova carga, provoque checksum incorreto em um registro e confirme `LOAD ERRO` e `RUN` indisponível. Para validar temporização, observe `REQ`, `ACK`, `DRIVE_RX` e os enables de TX/RX/ACK nas trocas de direção.

Para uma tty Linux já conectada ao terminal do Hiraishin, use `python3 tools/enviar-programa.py /dev/ttyUSB0 software/examples/adivinhacao.hex`, substituindo o dispositivo pelo seu. O script espera o prompt, envia `LOAD` e aguarda a confirmação de cada registro. Digite `RUN` no terminal após o envio. Para o terminal interno do SimulIDE, use o envio manual. [SimulIDE 1.1.0-SR2](https://simulide.com/p/download110/)

## Montagem do software Z80

Instale o SjASMPlus 1.24.0 no PATH ou informe seu executável em `--sjasmplus`. A versão indicada suporta a opção `--hex` usada no script. O montador gera os segmentos de boot e SO separadamente. O script calcula `SO_SIZE`, reloca os endereços da imagem do SO de `8000h` para `4000h` na ROM e confere os bytes por endereço. A aplicação e os diagnósticos também são montados e comparados. Os resultados ficam em `build/software/`. [SjASMPlus](https://github.com/z00m128/sjasmplus/releases/tag/v1.24.0)

```sh
python tools/gerar_software.py
```

Para validar os HEX que já estão no repositório e a ROM embutida, sem ferramentas externas:

```sh
python tools/gerar_software.py --verificar
```

## Compilação do Arduino Uno

Use Arduino CLI e o núcleo AVR 1.8.6 referenciado no histórico técnico do pacote. Compare o HEX da compilação, sem bootloader, com o arquivo recuperado por endereço. O script usa `build/arduino/` e conserva o HEX oficial. [Instalação do Arduino CLI](https://arduino.github.io/arduino-cli/1.5/installation/)

```sh
arduino-cli core update-index
arduino-cli core install arduino:avr@1.8.6
python tools/gerar_software.py --verificar --arduino-cli arduino-cli
```

## KiCad

Instale o KiCad 10 com as bibliotecas oficiais. A revisão foi conferida com o KiCad 10.0.8. Passe `--kicad-cli` e `--bibliotecas` se a disposição da instalação for diferente. Gere em uma pasta de build para comparar com o esquema versionado. O gerador lê a simulação oficial e seu mapeamento dentro do clone.

```sh
python hardware/kicad/REV2/gerar_esquematico.py --saida build/kicad-rev2
```

O código de saída 5 indica violações no ERC, inclusive avisos. Nesta revisão são esperados sete avisos do buffer de ACK e zero erros. [Validação do KiCad](../hardware/kicad/REV2/VALIDACAO.md)
