# Checklist funcional

## Executado no SimulIDE 1.1.0-SR2

| Teste | Perfil de diagnóstico a 10 kHz |
| --- | --- |
| Abertura do circuito e carga do HEX do Uno por caminho relativo | Firmware carregado. A nova cópia abriu sem os erros de fio vistos no arquivo direto original. |
| Partida e boot ROM→RAM | Apareceram `HIRAISHIN SO 0.1`, `HELP LOAD RUN` e `H>`. O resultado confirma que o boot chegou à execução do SO no modelo. |
| `HELP` | Respondeu com a faixa do LOAD e as instruções de RUN/reset. |
| `RUN` antes de `LOAD` | Respondeu `Sem aplicacao valida. Use LOAD.` |
| `LOAD` e handshake bidirecional | Os 11 registros de dados receberam `+`, um a um. O EOF recebeu `LOAD OK`. A troca de dados foi observada pelo terminal. As formas de onda de REQ/ACK ainda não foram capturadas. |
| `RUN` e retorno | A adivinhação respondeu `Maior!` para `3` e `Acertou!` para `7`, exibiu `Retorno ao SO` e voltou a `H>`. |
| Intel HEX inválido | O primeiro registro com checksum alterado de `40h` para `41h` recebeu `LOAD ERRO` e voltou ao prompt. |

Os **12 testes Python** passaram. Estão cobertos a fiação direta e a equivalência das duas frequências, o remapeamento 373, os pull-ups, a ROM oficial e as 4.096 combinações lógicas a partir dos pinos físicos.

No perfil nominal de **1,8432 MHz**, o SimulIDE também carregou o HEX do Uno, chegou ao prompt após o boot e respondeu a `HELP`. Com o terminal ocioso, o SO mostrou `Timeout serial` e retornou ao prompt repetidamente. Em um ensaio de `LOAD`, o SO mostrou `Espere +.`, mas retornou `LOAD ERRO` antes de confirmar o primeiro registro válido. O `RUN` após uma carga válida não foi exercitado nesse perfil. O ensaio demonstra a falha no envio usado, sem isolar sua causa entre cadência, timeout e tráfego serial.

## Reprodução do ensaio

1. Abra o [perfil de 10 kHz](hiraishin-integrado-cis-fisico-diagnostico.sim1), ligue a simulação e aguarde `H>` em `SerialTerm-70`.
2. Habilite `CR` no terminal. Envie `HELP` e `RUN` com Enter. A ajuda deve responder e `RUN` deve recusar carga ausente.
3. Envie `LOAD` e aguarde `Espere +.`. Cole cada linha de [adivinhacao.hex](../../../software/examples/adivinhacao.hex) no campo de envio. Aguarde `+` antes de enviar a próxima linha de dados. Após o EOF, espere `LOAD OK` e `H>`.
4. Envie `RUN`, `3` e `7` nessa ordem, aguardando a resposta de cada envio. Confira o retorno ao SO.
5. Execute novamente `LOAD` e envie o primeiro registro com checksum incorreto. Confira `LOAD ERRO`.

## A confirmar

- [ ] Medir /RESET, CLK, REQ, ACK, DRIVE_RX e /OE dos 245 na partida. Confirmar exclusão dos drivers nas trocas de direção e nas transições de leitura e escrita.
- [ ] Medir o timeout por ausência de byte e confirmar o reset manual isolado e a recuperação com REQ ativo. Testar também a rejeição de RUN depois de apagar uma carga válida por reset.
- [ ] Repetir `LOAD` com envio cadenciado a 1,8432 MHz, medindo o intervalo entre o prompt de carga e o primeiro byte. Confirmar `RUN` somente após `LOAD OK`. Esse perfil usa a mesma ROM, com timeouts que expiram mais rápido.
- [ ] Na protoboard, concluir a continuidade e o isolamento, fechar a compatibilidade NMOS→HC, identificar a variante TL77xx, medir o SG-51P sob carga, integrar EEPROM/Uno e registrar o primeiro boot.

O [relatório de equivalência](EQUIVALENCIA.md) descreve o estado de montagem e o [relatório de limitações](LIMITACOES.md) descreve a cobertura aproximada do modelo.
