# academico/texto/fonte: o que gera o TCC

O texto inteiro mora num arquivo de texto, o `conteudo.txt`. O `build.py` o transforma no `.docx`, copiando a
formatação do TCC 11 (o modelo que a faculdade aceitou), e o `medir.py` gera o PDF e confere as 25 páginas. Por isso
**nunca se edita o `.docx` à mão**: a próxima geração apagaria a mudança. Rode tudo **nesta pasta** (`cd academico\texto\fonte`),
com o ambiente do TCC ativo.

| Arquivo ou pasta | O que é | Rodar? |
|---|---|---|
| `conteudo.txt` | **o texto do TCC**, do título às referências, numa marcação simples (descrita na 1ª linha: `**negrito**`, `*itálico*`, `~subscrito~`, `^sobrescrito^`; cada bloco começa com `@`, como `@p`, `@subsecao`, `@equacao`, `@figura`, `@tabela`, `@ref`) | é o único que se edita |
| `build.py` | monta o `.docx`: lê o `conteudo.txt`, põe cada bloco no estilo do TCC 11, as equações e as figuras, e grava `build\TCC_17_artigo.docx` e a cópia `..\TCC_17.docx`. Com `--glossario`, acrescenta o glossário depois das referências (`..\TCC_17_com_glossario.docx`, o documento de entrega). A versão é a constante `VERSAO` no início do arquivo | `python build.py` |
| `medir.py` | gera o PDF pelo LibreOffice e mede quanto de cada página está ocupado; grava a cópia `..\TCC_17.pdf` (com `--glossario`, a do documento de entrega) e avisa se passar de 25 páginas | `python medir.py` (depois do build) |
| `conferir_citacoes.py` | confere que toda citação do texto tem referência e toda referência é citada | `python conferir_citacoes.py` |
| `glossario_fonte.py` | a lista dos 88 termos do glossário (edite os termos aqui) | `python glossario_fonte.py` regrava o `glossario.txt` |
| `glossario.txt` | o glossário na marcação do `conteudo.txt`, gerado pelo script acima | não edite |
| `equacoes.py` | gera as imagens das 7 equações (`eq\eq1.png` a `eq7.png`) com LaTeX, no padrão do TCC 11 | só se mudar uma equação; precisa do `pdflatex` e do `pdftoppm` |
| `eq\` | as imagens das equações e o `equacoes.tex` com as sete | — |
| `fig\figura_conceitos.py`, `fig\figura_grafos.py` e `fig\figura3.py` | as seis figuras do TCC 17. O primeiro gera as três de conceito, com dados reais do experimento: a Figura 1 (as duas buscas e a RRF, `conceito_busca.png`), a 2 (a qualidade de dados, `conceito_qualidade.png`) e a 5 (a gulosa e as amostras, `conceito_resposta.png`). O segundo, a Figura 3 (visão geral da Lastrea, `fig1.png`) e a 4 (fluxograma de uma pergunta, `fig2.png`), com o Graphviz (`neato`). O terceiro, a Figura 6 (risco e cobertura do piloto e do teste, `fig3.png`), com o matplotlib. Todas são desenhadas na largura em que entram na página (até 16,0 cm), para a letra ficar em **12 pt**: a largura no `conteudo.txt` é a que o script imprime. Os nomes dos arquivos são os da versão em que cada figura nasceu; vale o número da legenda | só se mudar uma figura |
| `fig\` | as figuras prontas (os `.png` acima e os PDFs vetoriais) | — |
| `modelo\TCC_11_artigo_completo.docx` | o TCC 11, de onde vêm a formatação, as margens e o cabeçalho | — |
| `modelo11\` | o mesmo `.docx` desempacotado, criado pelo `build.py` na primeira vez (fora do Git) | — |
| `build\` | a saída dos scripts (fora do Git); as cópias que valem ficam em `academico\texto\` | — |

## O ciclo de uma correção

```powershell
cd academico\texto\fonte
# 1. edite o conteudo.txt (no VS Code, por exemplo)
python build.py                 # 2. o .docx
python medir.py                 # 3. o PDF e as páginas: até 25
python conferir_citacoes.py     # 4. citações = referências
cd ..\..
python testes\verificar.py      # 5. o resto do repositório continua "tudo ok"
```

Se o `medir.py` disser que passou de 25 páginas, o `p1: 98% | p2: 100% | ...` mostra onde cada página termina.
Um parágrafo que termina rente ao fim da linha ganha uma linha inteira com uma palavra a mais, e uma linha a mais
numa página cheia pode empurrar um título ou uma figura para a página seguinte. Foi o que aconteceu em 29/10: uma
célula do Quadro 4 que passou a ocupar duas linhas levou a Figura 6 para a página seguinte, e o texto foi a 26
páginas (`academico\texto\LEIA-ME.md`, registro). O ajuste mais barato costuma ser trocar uma expressão longa por uma curta no
mesmo parágrafo ou célula, ou reduzir a largura de uma figura (o 4º campo da linha dela, como `6 | Risco e
cobertura`, hoje 15,9 cm).

**Os números do texto** vêm de `pesquisa\estudo1\dados\laboratorio\resultados_teste.json` (o teste) e do doc 12, nota 4
(o piloto); os cadernos de `academico\pesquisa\contas\` os refazem. **Os sinais matemáticos** no `conteudo.txt` têm espaço não separável
em volta (para não quebrar a linha entre o número e o sinal): ao editar perto deles, copie um que já existe.

**O glossário** é elemento pós-textual (NBR 14724): as citações dele usam só obras que já estão nas referências. Desde
24/10 ele fica **depois das referências e fora das 25 páginas**, para o leitor que quiser se aprofundar: a versão
entregue é a com glossário (`python build.py --glossario` e `python medir.py --glossario`).
