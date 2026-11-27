# Hiraishin-Z80 REV1 | Validação elétrica

**27 de novembro de 2026 · KiCad 10.0.8 · esquema para revisão de bancada**

O esquema reproduz a lógica do Circuito 2 com CIs físicos de 5 V e traz interfaces de bancada para alimentação, clock e reset. O núcleo está conectado e editável. A operação em bancada depende da qualificação do clock externo, da sequência de energização e do ensaio com a ROM e o firmware do Uno. O projeto KiCad recém-criado continha folhas de esquema e PCB vazias. Seu arquivo `.kicad_pro` foi copiado para esta pasta do repositório com o mesmo nome e conteúdo. Os arquivos da pasta original e os circuitos do SimulIDE foram preservados.

## Divergências do protótipo físico

O protótipo ainda aguarda o primeiro boot e a integração do Arduino. O esquemático e a configuração do projeto foram preservados nesta reorganização.

| Item | REV1 | Protótipo e pendência |
| --- | --- | --- |
| Latches | U6/U7 SN74HCT573N | O protótipo usa 74HC373. /OE (1) e LE (11) coincidem, mas os pinos D e Q são diferentes. No canal inicial, por exemplo, D/Q são 2/19 no 573 e 3/2 no 373. É necessário rever a fiação e os níveis antes de qualquer alteração no KiCad. [TI 74HC373](https://www.ti.com/lit/ds/symlink/sn74hc373.pdf) · [TI 74HCT573](https://www.ti.com/lit/ds/symlink/sn74hct573.pdf) |
| Níveis dos latches | HCT com entrada TTL | HC a 4,5 V requer alto de pelo menos 3,15 V. A referência Z80 NMOS especifica alto mínimo de 2,4 V na condição de teste. Portanto a ligação direta a HC não tem margem alta garantida pelas folhas. Confirmar a CPU e as condições reais do circuito. [TI 74HC373](https://www.ti.com/lit/ds/symlink/sn74hc373.pdf) · [Zilog PS0178](https://www.radiomag.com.de/datasheets/ps0178-19386.pdf) |
| Clock | Entrada externa J2, com alvo de 1 MHz no esquema | O clock adquirido é de **1,8432 MHz**. Confirmar modelo, alimentação, carga, níveis e bordas em U10.6 e rever temporização do software nessa frequência. Os 10 kHz das simulações ficam fora do limite do Z80 NMOS físico. |
| Reset | J3 e R1 para reset externo da CPU | O protótipo prevê supervisor **TL77xx**. Confirmar modelo, limiar, polaridade, saída, duração do pulso e ligação ao clock e à alimentação. [Família TI TL77xxA](https://www.ti.com/lit/ds/symlink/tl7705a.pdf) |
| Arduino | A1 Uno R3 com USB e GND comum | O Uno físico ainda não foi integrado ao protótipo. Ensaiar alimentação e handshake com o firmware oficial antes de depender de `LOAD` e `RUN`. |

## Referência e arquitetura

O pacote recuperado trouxe a integração bidirecional ao repositório. A fonte vigente fica em [simulation/circuit-2](../../../simulation/circuit-2) e a lógica está descrita em [Arquitetura](../../../docs/arquitetura.md). Os dados anteriores à consolidação permanecem disponíveis no histórico.

| Fonte | Resultado da conferência |
| --- | --- |
| `hiraishin-mapeamento-fios.json` | 67 redes e 229 terminais. Referência usada pelo gerador. |
| `hiraishin-integrado-cis-tudo-por-fios.sim1` | Os grupos de pinos e as contagens de fios correspondem ao JSON. `HALT_N` é um terminal isolado. A combinação oficial é 10 kHz com a ROM de 20.480 consultas. Veja a [comparação com as variantes recuperadas](../../../docs/validacao.md). |

O Z80 endereça a EEPROM em `0000h–7FFFh` e a SRAM em `8000h–FFFFh`. O boot copia a imagem do SO de `4000h` para `8000h`. A aplicação começa em `C000h` e a área de trabalho e pilha começa em `F000h`. O decodificador U1 usa A7–A5, `IORQ_N` e `M1_N` para selecionar `00h–1Fh`, exceto no reconhecimento de interrupção. A0 separa dados em `00h` (espelhos pares) de estado/controle em `01h` (espelhos ímpares). A8–A15 ficam fora da seleção de E/S.

- **Memória.** U2 e U5 qualificam a seleção por A15, `MREQ_N` e `RFSH_N`. As duas memórias recebem `RD_N` em /OE. A SRAM recebe `WR_N` em /WE. O /WE da EEPROM permanece em VCC e a programação é externa, com o CI removível do soquete.
- **Escrita de E/S.** U3 e U5 geram `DATA_LE` e `CTRL_LE` nos ciclos de escrita. U6 é o latch de dados TX. U7 guarda `REQ` e `RX_MODE` nos bits 0 e 1.
- **Leitura de E/S.** Nas leituras de dados, U8 só dirige o barramento se `DRIVE_RX` estiver alto. Esse sinal desabilita U6 e o firmware do Uno o aciona antes de habilitar D2–D9 como saídas. Nas leituras de estado, U9 devolve `ACK` em D0 e zero em D1–D7, conforme o original. U8 e U9 têm enables separados e DIR ligado a VCC.

## Pinagem e encapsulamentos

Os números abaixo são os pinos dos encapsulamentos ou os pads da biblioteca KiCad, no caso do Uno. O gerador confere a presença de todos os pinos e a correspondência dos pads com os footprints instalados. Os campos de valor trazem os modelos físicos. Os símbolos equivalentes da biblioteca KiCad usam identificadores diferentes em U6–U12 e nas portas OR, com a função e a pinagem aplicáveis aos componentes listados.

| Ref. | Peça e montagem | Conferência |
| --- | --- | --- |
| U1 | Fairchild MM74HCT138N, soquete DIP-16 de 7,62 mm | A/B/C em 1/2/3, enables ativos baixos em 4/5, enable alto em 6, Y0 em 15 e alimentação 16/8. O símbolo numera a partir de E0, enquanto a folha usa G1/G2. Os dois enables ativos baixos têm a mesma função. [Folha Fairchild](https://www.mouser.com/datasheet/2/149/MM74HCT138-356223.pdf) |
| U2–U4 | TI SN74HCT32N, três soquetes DIP-14 de 7,62 mm | Entradas A/B e saída Y por porta em `1/2/3`, `4/5/6`, `9/10/8`, `12/13/11`. VCC/GND em 14/7. A última porta de U4 tem as entradas aterradas e a saída livre. [Folha TI](https://www.ti.com/lit/ds/symlink/sn74hct32.pdf) |
| U5 | TI SN74HCT04N, soquete DIP-14 de 7,62 mm | Entrada/saída em `1/2`, `3/4`, `5/6`, `9/8`, `11/10`, `13/12`. VCC/GND em 14/7. [Folha TI](https://www.ti.com/lit/ds/symlink/sn74hct04.pdf) |
| U6–U7 | TI SN74HCT573N, dois soquetes DIP-20 de 7,62 mm | /OE em 1, LE em 11, entradas em 2–9 e saídas na ordem 19–12. VCC/GND em 20/10. As entradas livres do latch de controle vão a GND. O 573 é transparente durante LE alto e armazena quando LE cai. [Folha TI](https://www.ti.com/lit/ds/symlink/sn74hct573.pdf) |
| U8–U9 | TI SN74HCT245N, dois soquetes DIP-20 de 7,62 mm | DIR em 1, A em 2–9, B na ordem 18–11, /OE em 19, VCC/GND em 20/10. A numeração TI começa em A1/B1 e a KiCad em A0/B0. [Folha TI](https://www.ti.com/lit/ds/symlink/sn74hct245.pdf) |
| U10 | Zilog Z0840006PSC, referência provisória NMOS, soquete DIP-40 de 15,24 mm | A0–A15 em `30–40, 1–5`, D0–D7 em `14, 15, 12, 8, 7, 9, 10, 13`, CLK em 6, /RESET em 26, VCC/GND em 11/29. A família Z84C00 em DIP tem a mesma pinagem do núcleo. [Especificação Zilog PS0178](https://www.radiomag.com.de/datasheets/ps0178-19386.pdf) |
| U11 | Microchip AT28C256-15PU, candidata, soquete DIP-28 de 15,24 mm | /CE em 20, /OE em 22 e /WE em 27, alimentação em 28/14. A0–A14 em `10, 9, 8, 7, 6, 5, 4, 3, 25, 24, 21, 23, 2, 26, 1`, D0–D7 em `11, 12, 13, 15, 16, 17, 18, 19`. [Folha Microchip](https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/AT28C256-Industrial-Grade-256-Kbit-Paged-Parallel-EEPROM-Data-Sheet-DS20006386.pdf) |
| U12 | Samsung KM62256DLP-7L, referência provisória, soquete DIP-28 de 15,24 mm | A0–A14 e dados nos mesmos números de U11. /CS, /OE, /WE, VCC e GND em 20, 22, 27, 28 e 14. A Samsung identifica `P` como DIP e `G` como SOP. Foi aplicado o DIP que o usuário confirmou, com o código completo da peça pendente. [Folha Samsung, pinagem e dimensões](https://www.knjn.com/datasheets/KM62256D.pdf) · [Tabela Samsung de variantes](https://datasheet.octopart.com/KM62256CLP-7-Samsung-datasheet-181235286.pdf) |
| A1 | Arduino Uno R3, módulo com footprint de encaixe `Module:Arduino_UNO_R3` | D2–D9 correspondem aos pads 17–24, D10–D13 aos pads 25–28; os pads 6 e 7 são GND. D0/D1 permanecem livres no encaixe e a comunicação serial passa pela ponte USB interna. Confirmar revisão e mecânica do Uno do usuário. [Pinagem Arduino](https://content.arduino.cc/assets/A000066-full-pinout.pdf) · [Esquema Arduino](https://docs.arduino.cc/resources/schematics/A000066-schematics.pdf) |

## Adaptações físicas e pendências

| Local | Decisão aplicada | Validação física pendente |
| --- | --- | --- |
| Alimentação | J1 recebe 5 V regulados no pino 1 e GND no 2. VCC e GND foram conectados aos 12 CIs. C1–C12 são 100 nF THT, um por CI, com passo provisório de 2,50 mm. Os dois `PWR_FLAG` informam o ERC sobre a fonte externa. | Medir polaridade da fonte P4 e tensão sob carga. Verificar o chicote do adaptador P4 para J1, o passo dos capacitores comprados e a necessidade de capacitância de reserva pela resposta do trilho. |
| Clock | J2 recebe CLK no pino 1 e GND no pino 2. Mantém o ponto de injeção da fonte ideal do SimulIDE. A fonte de bancada e o driver ficam externos. | Confirmar a marcação de U10. Para a referência NMOS de 6 MHz, alto ≥ VCC − 0,6 V, baixo ≤ 0,45 V, subida/descida ≤ 20 ns e largura de cada nível ≤ 2 µs. 1 kHz e 10 kHz da simulação ficam fora do limite de largura NMOS. Usar 1 MHz como alvo do guia e medir amplitude, bordas e overshoot em U10.6. Um clock que só garante nível alto TTL comum é insuficiente. [Zilog PS0178](https://www.radiomag.com.de/datasheets/ps0178-19386.pdf) |
| Reset | R1 de 10 kΩ mantém `RESET_N` alto. J3 aceita botão externo de contato seco ou saída de dreno aberto entre sinal (1) e GND (2). Age somente em U10, como no SimulIDE. | A partida depende de manter o reset baixo por pelo menos três ciclos completos com o clock e a alimentação estáveis. Fechar a solução automática se a placa precisar iniciar sozinha. Testar reset em repouso e durante REQ ativo. [Zilog PS0178](https://www.radiomag.com.de/datasheets/ps0178-19386.pdf) |
| Uno e startup | R2 e R3 de 10 kΩ mantêm `DRIVE_RX` e `ACK` baixos enquanto os GPIOs estão em alta impedância. A1 é alimentado pelo USB e compartilha GND com a PCB. Seu +5 V fica desconectado de VCC. | Validar a sequência de alimentação para evitar corrente pelos pinos de um circuito desenergizado. Conferir nível alto recebido e medir com o Uno instalado. Verificar D13 durante bootloader e reset do Uno, inclusive se a abertura da porta USB provocar reset. Também verificar o estado inicial dos latches, que não têm /CLR. |
| Conectores e soquetes | J1–J3 usam a referência JST XH B2B-XH-A de 2 vias. Os footprints DIP incluem a geometria do soquete. | Conferir peças disponíveis, diâmetro dos terminais, montagem do Uno e acesso aos conectores. A variante comercial exata dos capacitores, resistores e soquetes segue a peça selecionada na bancada. |

**Temporização a medir.** A exclusão lógica entre leituras é válida para ciclos estáveis e legais do Z80. Atrasos diferentes nas cadeias OR/inversor podem gerar pulsos transitórios. Medir `ROM_CS_N`, `RAM_CS_N`, `STATUS_OE_N`, `RX_OE_N`, `DATA_LE`, `CTRL_LE` e D0–D7 nos ciclos de transição. Conferir a liberação dos drivers, a duração da escrita na SRAM, o setup/hold dos 573 e a margem de leitura da EEPROM de 150 ns. Os CIs HCT têm limiares de entrada TTL, adequados às saídas previstas do NMOS. A carga capacitiva real e as margens de nível entre fontes distintas continuam sujeitas a medição.

**Imagem da ROM.** A imagem oficial é reproduzida no arquivo por fios para 10 kHz. Antes de gravar U11 para a frequência de bancada, conferir a duração dos timeouts e executar boot, HELP, carga, execução e retorno ao prompt. [Validação da imagem](../../../docs/validacao.md)

## Comparação da netlist

A netlist XML exportada pelo `kicad-cli` contém **64 redes físicas**. O script conferiu **282 pinos conectados**, dos quais **224** traduzem **229 terminais** de origem. Não houve pino ausente, troca de rede, pino inesperado ou sinal em pino marcado NC. As três redes restantes são `HALT_N`, que já tinha só a saída da CPU, e `UART_RX`/`UART_TX` em D0/D1 entre o Uno e o terminal virtual. No hardware, o terminal roda pela ponte USB interna do Uno. As cinco exceções, todos os pinos traduzidos e as adições de alimentação, desacoplamento e polarização constam de [comparacao-netlist.json](comparacao-netlist.json).

Foram conferidas **4.096 combinações lógicas** usando as conexões exportadas pelo KiCad e os modelos booleanos das portas físicas. A cobertura inclui A15, A0, A5–A7, refresh, /M1, /MREQ, /IORQ, /RD, /WR e `DRIVE_RX`. Passaram os nove testes Python da revisão. Esses resultados estabelecem conectividade e lógica estática. O hardware e a execução integrada no SimulIDE permanecem sem ensaio nesta etapa.

## ERC do KiCad

O ERC com `--severity-all --exit-code-violations` relatou **0 erros e 7 avisos**, código de saída **5**. Todos os avisos `pin_to_pin` apontam U9 pinos 3–9 no GND. A biblioteca classifica o lado A do 245 como tri-state bidirecional. DIR de U9 está ligado a VCC e, com alimentação válida, fixa A como entrada e B como saída. O aterramento de A1–A7 faz o retorno de estado dirigir zeros em D1–D7. Os avisos foram mantidos para deixar essa decisão visível. Confirmar DIR, alimentação e atuação do /OE durante a partida e medir contendas nos ciclos reais. [Relatório ERC](erc.json)

## Reprodução

Na raiz do repositório:

```sh
python hardware/kicad/REV1/gerar_esquematico.py --saida build/kicad
```

O gerador usa Python 3.11 e as bibliotecas oficiais do KiCad 10. Se necessário, use `--kicad-cli` e `--bibliotecas` para indicar a instalação. A simulação oficial e o mapa de fios são lidos do clone. O script protege um esquema de destino criado ou salvo pelo editor. Ele exporta a netlist, executa a comparação e o ERC e devolve o código do ERC. O código 5 desta revisão indica os sete avisos registrados.
