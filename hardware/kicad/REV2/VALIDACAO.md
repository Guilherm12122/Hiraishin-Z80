# Hiraishin-Z80 REV2 — verificação do esquemático

**30 de novembro de 2026 · KiCad 10.0.8 · revisão para auditoria independente**

A REV2 representa as ligações de protoboard informadas para os dois 74HC373, o oscilador SG-51P de 1,8432 MHz, o TL7705ACP e os pull-ups da CPU. A REV1 permanece preservada. A validação elétrica em bancada está pendente.

## Divergências e correções

| Item | REV1 e referência de simulação | REV2 e justificativa |
| --- | --- | --- |
| U6 e U7 | A REV1 usava HCT573. O Circuito 2 físico usa HC373. | Ambos são **74HC373N DIP-20**. D0–D7 correspondem a 3, 4, 7, 8, 13, 14, 17 e 18. Q0–Q7 correspondem a 2, 5, 6, 9, 12, 15, 16 e 19. Nos dois, p20 é VCC e p10 é GND. Em U6, /OE p1 recebe `DRIVE_RX`, LE p11 recebe `DATA_LE` e Q0–Q7 dirigem P0–P7. Em U7, /OE p1 fica em GND, LE p11 recebe `CTRL_LE`, Q0 p2 dirige `REQ` e Q1 p5 dirige `RX_MODE`. D2–D7 ficam em GND e Q2–Q7 ficam intencionalmente livres. [Ficha TI 74HC373](https://www.ti.com/lit/ds/symlink/sn74hc373.pdf) |
| Clock | A REV1 tinha a entrada externa J2. A simulação usa clock ideal. | X1 é SG-51P de 1,8432 MHz. OE p1 e VCC p14 vão a VCC, GND p7 vai ao retorno e OUT p8 vai a U10.6. C13 de 100 nF desacopla X1. J2 foi removido e X1 é a única fonte da rede `CLK`. O footprint Epson tem pads 1/7/8/14, com 15,24 mm entre terminais na mesma fileira e 7,62 mm entre fileiras. [Ficha Epson, desenho SG-51](https://download.epsondevice.com/td/pdf/brief/SG-531PH_en.pdf) |
| Reset | A REV1 tinha reset externo. A simulação usa comparador ideal, carga RC de 1 µF e botão de descarga. | U13 é **TL7705ACP DIP-8**. REF p1 vai a C15 de 100 nF ao GND. /RESIN p2 vai a R8 de 10 kΩ para VCC e a J3.1. O botão normalmente aberto fecha J3.1–J3.2 para GND. CT p3 vai a C16 de **100 nF** ao GND. GND p4 vai a GND. /RESET p5 vai a U10.26 e ao pull-up R1 de 10 kΩ reaproveitado. RESET p6 tem rede própria `RESET_H`, com R9 de 10 kΩ ao GND. SENSE p7 e VCC p8 vão a VCC. C14 de 100 nF desacopla U13. [Ficha TI TL7705A](https://www.ti.com/lit/ds/symlink/tl7705a.pdf) |
| Entradas da CPU | Quatro entradas iam direto a VCC na REV1. O Circuito 2 físico usa resistores. | R4–R7 são quatro pull-ups de 10 kΩ. Cada rede conecta exatamente uma entrada e a ponta de um resistor. `INT_N` U10.16/R4.2, `NMI_N` U10.17/R5.2, `WAIT_N` U10.24/R6.2 e `BUSRQ_N` U10.25/R7.2. A outra ponta de cada resistor vai a VCC. |
| Uno | Alimentação USB separada, com pull-downs previstos na REV1. | J1.1 recebe 5 V regulados externos. A1 usa USB do PC, com GND comum em A1.6/7/29. A1.5 (+5 V), A1.4 (3V3) e A1.8 (VIN) estão livres. R2 (`DRIVE_RX`) e R3 (`ACK`) de 10 kΩ ao GND continuam previstos no esquema. A instalação desses dois resistores na protoboard ainda precisa ser confirmada. [Pinagem do Uno](https://content.arduino.cc/assets/A000066-full-pinout.pdf) |

O endereço, os dados e os enables das memórias e da decodificação foram preservados. O /WE da EEPROM AT28C256 continua fixo em VCC no pino 27. O U8 permanece como HCT245 de recepção e o U9 como HCT245 de status. Os sufixos exatos da SRAM e da EEPROM seguem como referências de montagem a conferir nas peças.

## Resultado da comparação e do ERC

- O `.sim1`, o JSON e o CSV usados pela REV2 são idênticos às entradas correspondentes de `simulation/circuit-2.zip`. A extração de fiação encontrou **72 redes conectadas e 275 terminais conectados**, mais /HALT isolado.
- A [comparação detalhada](comparacao-netlist.json) traduz **265 de 276 terminais** e classifica as 11 exceções. Uma é /HALT, quatro pertencem à UART virtual substituída pela ponte USB interna e seis pertencem ao modelo ideal de reset que deu lugar ao supervisor. A [netlist exportada](Hiraishin-Z80-REV2.net.xml) tem **72 redes físicas e 313 pinos conectados**. Os totais abrangem os pinos e redes físicos adicionais.
- Foram conferidas **332 posições de pino** pelo CSV físico e pelas ligações declaradas da protoboard, incluindo os NC, e **4.096 combinações da decodificação**. A comparação não encontrou pinos ausentes, redes trocadas, pinos inesperados ou sinais em pinos marcados NC. Os números e as posições dos pads do oscilador e os números dos pads dos demais footprints foram conferidos no KiCad.
- O [ERC](erc.json) retornou **0 erros e 7 avisos** (`pin_to_pin`, código 5). Todos apontam U9 p3–p9 ligados ao GND. O símbolo do 245 classifica A1–A7 como tri-state bidirecional. DIR p1 ligado a VCC fixa A como entrada e B como saída com alimentação válida. A ligação a GND fornece zero em D1–D7 na leitura de status. Os avisos continuam visíveis. [Ficha TI SN74HCT245](https://www.ti.com/lit/ds/symlink/sn74hct245.pdf)

## Pendências de bancada

1. **Níveis HC.** O Z80 NMOS especifica VOH mínimo de 2,4 V sob a carga de ensaio. O 74HC373 pede VIH mínimo de 3,15 V com VCC de 4,5 V. A ligação direta de dados não tem margem alta garantida pelas fichas. Medir níveis, carga, setup e hold no latch durante escritas. Se necessário, avaliar HCT373 pinocompatível em revisão posterior. A BOM da REV2 mantém os HC373 instalados. [Zilog PS0178](https://www.radiomag.com.de/datasheets/ps0178-19386.pdf) · [TI 74HC373](https://www.ti.com/lit/ds/symlink/sn74hc373.pdf) · [TI 74HCT373](https://www.ti.com/lit/ds/symlink/sn74hct373.pdf)
2. **Clock e reset.** Medir níveis e bordas de CLK diretamente em U10.6, considerando carga e a exigência de entrada do NMOS de alto ≥ VCC − 0,6 V. A Epson informa partida de até 4 ms para o SG-51P. Para CT de 100 nF, a TI informa 0,65 a 2,6 ms de pulso de reset nas condições especificadas. Verificar na subida de VCC se /RESET permanece baixo por pelo menos três ciclos completos depois de CLK válido. Testar também o botão, as duas saídas do supervisor e a recuperação após queda de alimentação. [Ficha Epson](https://download.epsondevice.com/td/pdf/brief/SG-531PH_en.pdf) · [Ficha TI](https://www.ti.com/lit/ds/symlink/tl7705a.pdf)
3. **Inicialização do Uno.** Medir REQ, ACK, `RX_MODE` e `DRIVE_RX` durante energização separada, ao abrir a serial USB e durante reset. O firmware requer REQ baixo por 20 ms antes do primeiro handshake e os latches não têm entrada /CLR. Confirmar D13, a sequência de fontes, a ausência de alimentação pelos GPIOs e que cada driver libera a ponte antes da troca de direção. A simulação a 1,8432 MHz e a 10 kHz validou a comunicação com envio Intel HEX cadenciado. [Capturas da simulação](../../../simulation/circuit-2/investigation/relatorio.md)

## Reprodução

Execute na raiz do clone com Python 3.11 ou superior e KiCad 10 instalado.

```sh
python hardware/kicad/REV2/gerar_esquematico.py --saida build/kicad-rev2
```

O gerador usa a simulação nominal, o JSON e a coluna **Rede física prevista** do CSV. Ele exporta netlist, resultados de comparação, ERC, PDF e BOM. O código 5 é o resultado esperado enquanto existirem os sete avisos do U9. O esquema e o PDF são os entregáveis desta etapa, anteriores ao layout da placa.
