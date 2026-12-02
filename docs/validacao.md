# Validação da revisão

## Circuito oficial de 1,8432 MHz e KiCad REV2

A ROM embutida no perfil nominal e no diagnóstico de 10 kHz coincide em todos os endereços da janela de 32 KiB com `rom-completa.hex`. O SjASMPlus 1.24.0 reproduziu os 993 bytes programados da ROM, a aplicação e os dois diagnósticos. O SHA-256 da janela de 32 KiB é `0793a2472edee3ab4a1d64cc2d410dafc457d4ee77751c384a90287ceb1cdaa5`.

A comparação com a versão direta original da pasta externa `Circuito-2` encontrou exatamente quatro diferenças. Os endereços `421Ch`, `4235h`, `4267h` e `4291h` passam de `08h` para `50h`. São os bytes altos de `LD BC,0800h` para `LD BC,5000h`, mudando de 2.048 para 20.480 consultas. A versão tudo-por-fios histórica já consolidada no Git tinha a ROM alinhada ao fonte e coincide com a imagem nominal atual.

O Arduino CLI 1.5.0 compilou o sketch para `arduino:avr:uno` com o núcleo Arduino AVR 1.8.6 e avr-gcc 7.3.0-atmel3.6.1-arduino7. O HEX sem bootloader coincidiu nos 2.436 bytes e no arquivo inteiro, com SHA-256 `6610cc15e846fc450bff13392186b0e1ecee568851baf723304c6aaa456b3a2b`.

O [ensaio SimulIDE](../simulation/circuit-2/investigation/relatorio.md) passou com envio cadenciado nas duas frequências. A [auditoria do KiCad REV2](../hardware/kicad/REV2/VALIDACAO.md) descreve a comparação com o CSV, a pinagem da protoboard, o ERC e as pendências de bancada.

## Proveniência da imagem na consolidação anterior

O ZIP recuperado foi comparado com a pasta extraída `Circuito-2`. As três variantes tinham as mesmas 67 redes e 229 terminais de origem. As duas variantes de 10 kHz usavam a mesma ROM embutida com contadores de 2.048 consultas. A variante denominada `-timeouts` estava a 1 kHz e sua ROM coincidia com ambos os arquivos `rom-completa*.hex`. Esses dois HEX eram iguais e correspondiam à configuração de 20.480 no fonte do SO. A variante `-timeouts` omitia, ainda, os parâmetros explícitos de níveis e atrasos em nove CIs que constam do circuito por fios. A RAM de todas as variantes estava sem imagem persistente. A variante comum por túneis tinha o monitor serial marcado para abrir, enquanto a versão por fios exige abri-lo pelo menu.

Para a simulação oficial foi conservada a fiação direta de 10 kHz, com os parâmetros dos componentes e o clock originais. A ROM usa os **20.480** do fonte e do HEX recuperados. Em relação à ROM embutida na versão direta original, os bytes em `421Ch`, `4235h`, `4267h` e `4291h` passam de `08h` para `50h`. São os bytes altos do operando `0800h → 5000h` de `LD BC`. A configuração compensa na contagem a passagem de 1 kHz para 10 kHz em relação a um contador de 2.048 a 1 kHz. O tempo efetivo e a recuperação de timeout ainda precisam ser medidos no motor do SimulIDE.

O caminho do HEX do Uno foi atualizado para o arquivo versionado no clone. O restante do circuito por fios, os fontes funcionais e os HEX de aplicação e do Arduino foram preservados. Os arquivos descartados do pacote permanecem na origem.

## Verificações registradas na consolidação anterior

| Verificação | Resultado |
| --- | --- |
| Python 3.11 | 9 testes passaram. Mapa de memória, seleção de E/S, espelhos, conexões do SimulIDE, lógica pela netlist e validação Intel HEX. |
| Imagens | ROM com 993 bytes programados idênticos à imagem embutida em toda a janela de 32 KiB, aplicação de 161 bytes compatível com o LOAD e firmware AVR de 2.436 bytes dentro da faixa de aplicação do Uno. |
| Fontes Assembly | Conferência independente por codificação de instruções e resolução de endereços reproduziu os 993 bytes da ROM, os 161 da aplicação e os dois diagnósticos de 23 e 65 bytes. |
| KiCad 10.0.8 | Esquema regenerado byte a byte. 224 terminais traduzidos, cinco exceções declaradas, 64 redes físicas e 282 pinos conectados. Foram verificadas 4.096 combinações de controle. |
| ERC | 0 erros e 7 avisos, como na REV1 anterior. Os avisos são os pinos de entrada aterrados do 245 de ACK, modelado como bidirecional. |
| Compiladores de referência | SjASMPlus e Arduino CLI não estavam instalados. A tentativa de baixar as ferramentas recebeu acesso negado. A execução do fluxo de build com SjASMPlus e a equivalência do sketch com o HEX por recompilação AVR seguem pendentes. |
| SimulIDE integrado | Pendente nesta revisão. O [roteiro manual](reproducao.md) inclui boot, carga, execução, reset e timeout. |
| Protótipo físico | Primeiro boot e integração do Arduino pendentes. Consulte [os pontos de bancada](../hardware/kicad/REV1/VALIDACAO.md). |

## Diagnósticos de bancada

Use as ROMs de diagnóstico com uma EEPROM de teste separada e sem a aplicação carregada. Elas sobrescrevem os endereços de RAM indicados nos fontes.

- [Teste pontual de RAM](../tests/diagnostics/teste-ram.asm) grava padrões em quatro endereços. A e `8001h` recebem `00h` em sucesso e `FFh` em falha. O histórico registra a checagem desses resultados e uma falha provocada na simulação antiga.
- [Teste de cópia ROM→RAM](../tests/diagnostics/teste-copia-ram.asm) copia oito bytes de `4000h` para `8000h` e executa a rotina em RAM. Os resultados esperados são `A=42h`, `9000h=42h` e `PC=8006h` em HALT. A execução continua pendente no Circuito 2.
- O teste de comunicação usa o próprio SO e o exemplo para cobrir TX, RX e recuperação. Se o prompt não aparecer, observe a atividade do Z80 e os sinais do [handshake](arquitetura.md) antes de iniciar um `LOAD`.

## Atualização da bancada em 2 de dezembro de 2026

- **Alimentação e botão.** Foram medidos cerca de 5 V na RAM. Com a ponta preta no pino 4 do TL7705, o pino 2 apresentou 5 V com o botão solto e 0 V com o botão pressionado.
- **Reset automático pendente.** Com o botão solto, o pino 5 do TL7705 apresentou cerca de 1,5 V com o jumper do pino 26 do Z80 desconectado e aproximadamente 0 V ao reconectá-lo. A causa permanece em investigação. A liberação manual com o Z80 conectado, o clock físico e o primeiro boot ainda precisam ser validados.
- **Gravador de EEPROM.** O [backup da Flash do Uno](../firmware/arduino/gravador-eeprom/README.md) foi conferido contra uma segunda extração. A gravação da ROM na AT28C256 e a comparação por leitura de retorno permanecem pendentes.
