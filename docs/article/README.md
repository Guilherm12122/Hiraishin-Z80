# Artigo científico do Hiraishin-Z80

**Projeto e Desenvolvimento de um Computador Didático de 8 Bits Baseado no Z80: Arquitetura, Simulação e Prototipagem Física**

Guilherme de Oliveira Ribeiro · Instituto Federal de Educação, Ciência e Tecnologia de São Paulo (IFSP), Campus Guarulhos.

A [versão 0.2.0 em formato IEEE](Hiraishin_Z80_Artigo_IEEE.pdf) foi revisada em 5 de dezembro de 2026. O [histórico de revisões](CHANGELOG.md) dá acesso à edição anterior.

## Evidência experimental

O gravador passou por testes de escrita e leitura em 16 endereços. A comparação da EEPROM com a imagem do projeto confirmou 32.768 bytes idênticos e voltou a passar depois de um ciclo de alimentação. O primeiro boot físico integrado do Z80 segue pendente. A quantidade de CIs 74HCT32 ainda requer conciliação entre o inventário físico e a documentação anterior.

## Fontes e compilação

O pacote editável original é identificado como `Hiraishin_Z80_Fontes_LaTeX.zip`. A integração do TeX e dos recursos gráficos aguarda a recuperação desse pacote. O PDF distribuído tem cinco páginas, inclui as duas fotografias na página 4 e identifica pdfTeX 1.40.26 e hyperref nos metadados. SHA-256 do arquivo distribuído: `e5d1d39ffb0c67d13dc9c2d8dceac856540ffde00402a07bac64ceb6b75c99de`.

Quando os fontes forem integrados, conferir a classe, os pacotes e as referências a arquivos gráficos no preâmbulo. Com TeX Live ou MiKTeX, pdfLaTeX e latexmk disponíveis, o comando previsto a partir desta pasta é:

```sh
latexmk -pdf -interaction=nonstopmode -halt-on-error Hiraishin_Z80_Artigo_IEEE.tex
```

A recompilação, a validação das dependências e a comparação do resultado com o PDF fornecido permanecem pendentes.
