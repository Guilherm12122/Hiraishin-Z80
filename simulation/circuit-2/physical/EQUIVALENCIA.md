# Circuito 2 físico no SimulIDE

Esta cópia representa a **montagem prevista**. O circuito oficial anterior, o KiCad REV1 e os fontes e binários do Z80 e do Uno foram preservados. A referência de fiação é o JSON oficial do Circuito 2, conferido contra os fios salvos. Para o estado de bancada foram consultados os registros de pinagem da CPU, RAM e primeiro HCT32 e a auditoria complementar Rev. 01 de 25/11/2026. A auditoria contém pontos a medir e campos de resultado em branco.

| Perfil | Arquivo | Frequência do Z80 |
| --- | --- | --- |
| Frequência física prevista | [Circuito físico](hiraishin-integrado-cis-fisico.sim1) | 1,8432 MHz |
| Diagnóstico funcional | [Circuito de diagnóstico](hiraishin-integrado-cis-fisico-diagnostico.sim1) | 10 kHz |

As duas cópias têm a mesma fiação, ROM, firmware do Uno e parâmetros dos demais componentes. O Arduino roda a 16 MHz e o terminal a 9600 baud, 8N1. Os 10 kHz são exclusivos da simulação. A frequência de 1,8432 MHz representa o valor nominal do SG-51P informado.

## Protoboard, KiCad e simulação

| Subsistema | Registros da protoboard | Equivalência ou divergência na nova cópia |
| --- | --- | --- |
| Z80 e entradas inativas | Z80 e alimentação registrados. A0–A14 e D0–D7 ligados à RAM. Pinos 16, 17, 24 e 25 com pull-ups individuais de 10 kΩ. A gravação do código completo da peça ainda deve ser conferida. | U10 usa o Z80 nativo em modo NMOS. O KiCad liga as quatro entradas diretamente a VCC. A cópia física usa `INT_N`, `NMI_N`, `WAIT_N` e `BUSRQ_N` com um resistor cada. /HALT e /BUSACK seguem sem fio. |
| SRAM e EEPROM | SRAM DIP-28 e seus barramentos registrados. A folha inicial marcava /CS, /OE e /WE pendentes. A auditoria posterior já lista /CS e /WR reparado para reteste, sem resultado preenchido. EEPROM ainda sem integração no registro consultado. | U12 representa a KM62256 DIP; sufixo do CI ainda incerto. U11 representa a AT28C256 DIP; o KiCad usa -15PU como candidata. As duas memórias genéricas têm 32 KiB × 8, /OE em `RD_N`, /CS individual e /WE respectivamente em `WR_N` e VCC. |
| Decodificação | Ligações iniciais do HCT138, do HCT04 e do primeiro HCT32 registradas. Os HCT32 adicionais entram na auditoria de conexões novas. | U1 é rotulado SN74HCT138N conforme a referência atual. A REV1 registra MM74HCT138N, com a mesma pinagem. U2–U5 preservam as redes, comparadas com a REV1 pelos números dos pinos. A ordem da auditoria chama o HCT32 de E/S de CI 1 e o de memória de CI 2. Na REV1 e nesta cópia eles são U3 e U2, respectivamente. |
| Latches e transceptores | Os dois HC373 e os dois HCT245 constam no bloco de ligações novas, com continuidade a medir. A montagem de P0–P7 depende de confirmação. | U6 e U7 usam o modelo nativo 74HC373. A REV1 usa 74HCT573. As redes foram conservadas com remapeamento das entradas D e saídas Q. U8 e U9 preservam DIR em VCC e os /OEs separados. |
| Oscilador e reset | SG-51P de 1,8432 MHz informado. Supervisor TL77xx previsto, variante e valores do circuito físico em aberto. Clock e reset seguem pendentes de integração no registro consultado. | Saída de clock ideal e reset funcional supervisionado, descritos em [limitações](LIMITACOES.md). A REV1 tem conectores externos J2/J3. |
| Uno e alimentação | Uno disponível e desconectado na auditoria. O primeiro boot físico continua pendente. | O Uno nativo usa a ponte recuperada e compartilha GND pelo cabeçalho digital. No KiCad o GND comum consta nos pads 6 e 7 do conector de alimentação do Uno. Na cópia, o terminal interno ocupa D0/D1 como no original; no Uno real a UART é ligada à ponte USB. |

### Pinagem conferida

A [tabela de conexões](conexoes-fisicas.csv) lista pino físico, função, rede, terminal no SimulIDE e pino/rede na REV1. Todos os pinos dos 12 CIs do núcleo constam da tabela. As linhas `SUP1` são um **referencial TL7705A**, com a variante da bancada em aberto. Numeração de A1 refere-se aos pads do módulo KiCad.

| Função | 74HC373 físico | 74HCT573 na REV1 |
| --- | --- | --- |
| D0–D7, na ordem dos bits | 3, 4, 7, 8, 13, 14, 17, 18 | 2, 3, 4, 5, 6, 7, 8, 9 |
| Q0–Q7, na ordem dos bits | 2, 5, 6, 9, 12, 15, 16, 19 | 19, 18, 17, 16, 15, 14, 13, 12 |
| /OE, LE, GND, VCC | 1, 11, 10, 20 | 1, 11, 10, 20 |

Para o restante da lógica, foram conferidos os enables do 138, a ordem A/B/Y do 32, a ordem A/Y do 04, a direção A→B e a ordem de A/B do 245. No 245, as folhas da TI numeram os canais de 1–8 e as redes do projeto usam 0–7. Para as memórias, compararam-se A0–A14, D0–D7, /CE ou /CS, /OE, /WE e alimentação. [TI SN74HC373](https://www.ti.com/lit/ds/symlink/sn74hc373.pdf) · [TI SN74HCT573](https://www.ti.com/lit/ds/symlink/sn74hct573.pdf) · [TI SN74HCT138](https://www.ti.com/lit/ds/symlink/sn74hct138.pdf) · [TI SN74HCT32](https://www.ti.com/lit/ds/symlink/sn74hct32.pdf) · [TI SN74HCT04](https://www.ti.com/lit/ds/symlink/sn74hct04.pdf) · [TI SN74HCT245](https://www.ti.com/lit/ds/symlink/sn74hct245.pdf) · [Samsung KM62256D](https://www.knjn.com/datasheets/KM62256D.pdf) · [Microchip AT28C256](https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/AT28C256-Industrial-Grade-256-Kbit-Paged-Parallel-EEPROM-Data-Sheet-DS20006386.pdf) · [Zilog PS0178](https://www.radiomag.com.de/datasheets/ps0178-19386.pdf) · [Arduino Uno R3](https://content.arduino.cc/assets/A000066-full-pinout.pdf)

## Comparação das conexões

O [mapeamento físico](hiraishin-mapeamento-fisico.json) é a netlist extraída do arquivo gerado. Há **73 grupos nomeados**. São os **67** grupos de origem, incluindo /HALT sem fio, mais quatro entradas polarizadas e duas redes auxiliares de reset. Foram comparados os **229 terminais** da referência. Somente as adaptações de alimentação, reset, pull-ups do Z80, pinos do 373 e GND do Uno mudaram a implementação. A0–A15, D0–D7, P0–P7, decodificação, controles e handshake mantêm a conectividade lógica.

O arquivo direto anterior usa alguns pinos de componente como se fossem pontos de derivação. Ao abri-lo no SimulIDE instalado, o log mostrou o descarte de fios com `null startpin`. A nova cópia coloca as derivações em junções `Node` e reserva um conector por pino. Ela abriu no SimulIDE com o HEX do Uno carregado e sem esses erros de conexão. A verificação das redes considera os identificadores dos fios e as junções, independentemente do cruzamento visual de linhas.

Os testes voltaram a exercitar **4.096 combinações lógicas** após traduzir as conexões físicas para os pinos da REV1. Em ciclos legais e estáveis, /MREQ e /IORQ qualificam os domínios e A0 separa RX de ACK. `DRIVE_RX` desabilita o latch TX e o firmware retira os GPIOs do modo saída antes de voltar a habilitá-lo. Permanecem sem medição as transições, os atrasos de desabilitação e uma eventual sobreposição momentânea de drivers. Consulte o [checklist](CHECKLIST.md).

## Regeneração

Na raiz do repositório, com Python 3.11 ou superior:

```powershell
python tools/gerar_simulacao_fisica.py --modelos "..\SimulIDE_1.1.0-SR2_Win64\data"
python -m unittest discover -s tests -v
```

O gerador lê a simulação oficial, o JSON e os relatórios da REV1. Ele confere a presença dos modelos usados na instalação e escreve somente a família de arquivos físicos nesta pasta.
