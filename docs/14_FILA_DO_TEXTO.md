# 14 — A fila do texto: o que mudar no TCC depois da revisão do orientador

**Data:** 23/10/2026 · **Para que serve:** o texto está **parado** enquanto o orientador e o coorientador revisam a
versão impressa. Tudo o que for achado até lá entra nesta fila, com a frase atual, a proposta e o motivo, e é
aplicado de uma vez, junto com as correções deles. Assim, ninguém revisa uma versão que já não existe.

## A versão entregue para revisão (23/10/2026)

| O quê | Valor |
|---|---|
| Versão | TCC 15, 15 páginas do título às referências (a última com 92% no LibreOffice) |
| Commit do repositório Lastrea | `4a78c55` ("TCC 15: o texto com o nome Lastrea, em 15 páginas") |
| SHA-256 do `tcc/TCC_15.pdf` | `40e60107f9beec7910a2630ffd4245b24d834fd0f4f7bd13193220d182333e28` |
| SHA-256 do `tcc/TCC_15.docx` | `10172fddd27f0f68764a6e6038651a5f85e675ef4135317ef651b5d28228c7f6` |
| SHA-256 do `tcc/fonte/conteudo.txt` | `b3c1dda7635b9fad7c973c6af573f009ef6cef15366f1e1b65540f684d0924ee` |

Para ver exatamente o que foi impresso: `git show 4a78c55:tcc/fonte/conteudo.txt`. Para conferir que um PDF é o
impresso: `Get-FileHash tcc\TCC_15.pdf` (PowerShell) tem de dar o hash acima.

## Como a fila funciona

- Cada item tem um número, a seção, a frase atual, a proposta, o motivo e o custo em linhas (as 15 páginas estão
  quase cheias: a última tem 92%, e um parágrafo que termina rente ao fim da linha ganha uma linha inteira com uma
  palavra a mais).
- **Prioridade:** A = corrige algo que a banca pode marcar como erro; B = melhora a leitura ou a argumentação; C =
  opcional, só se sobrar espaço.
- Quando a revisão voltar, as correções do orientador entram aqui também, e tudo é aplicado no
  `tcc/fonte/conteudo.txt` de uma vez, com o `medir.py` conferindo as 15 páginas.

## Os itens (revisão de 23/10, contra a ficha de avaliação da banca)

A ficha da banca avalia o texto em nove critérios (1.1 a 1.9: tema, coesão, objetivos, revisão bibliográfica,
metodologia, resultados e discussão, conclusões, normas e referências) e a apresentação em cinco (2.1 a 2.5).

| # | Critério | Seção | Frase atual | Proposta | Motivo | Custo | Prior. |
|---|---|---|---|---|---|---|---|
| 1 | 1.6 Resultados | Resumo e *Abstract* | "(IC 95% da diferença: 0,00 a 0,16)" / "(95% CI of the difference: 0.00 to 0.16)" | "(IC 95% da diferença: 0,002 a 0,165)" / "(95% CI of the difference: 0.002 to 0.165)" | arredondado para 0,00, o intervalo **parece incluir o zero**, e o leitor do resumo conclui que o efeito não é significativo, o contrário do que a 4.2 diz (o limite inferior é 0,002 > 0) | ~0 | **A** |
| 2 | 1.2 Coesão | 3.2 e 3.4 | 3.2: "V1 [...] (número sem 'R$' não vale como reais)"; 3.4: "a regra [...] pela qual um número sem 'R$' conta como reais no avaliador" | na 3.4, acrescentar o porquê: "...conta como reais no avaliador, para que o formato seja julgado só pelo controle" | as duas frases parecem se contradizer: o controle barra o que o avaliador aceita. A diferença é de propósito (o avaliador mede o valor; a V1, o formato), mas o texto não diz | +1 linha | **A** |
| 3a | 1.2 / 1.7 | Resumo | "desenvolveu-se a Lastrea, um *pipeline* em cinco camadas que divide" | "desenvolveu-se a Lastrea, base de conhecimento construída por um *pipeline* em cinco camadas que divide" | pela DSR (HEVNER et al., 2004), o *pipeline* é o **método**, e a Lastrea, a **instanciação** dele: a base de conhecimento que ele constrói e serve. O subtítulo ("Um *Pipeline* de Engenharia de Dados") continua, porque a contribuição de engenharia de dados é o método. **Decidido pelo Daniel em 22/10** | nenhum | **A** |
| 3b | idem | *Abstract* | "Lastrea, a five-layer pipeline, was developed." | "Lastrea, a knowledge base built by a five-layer pipeline, was developed." | o mesmo | nenhum | **A** |
| 3c | idem | 5 Considerações finais | "As contribuições são a Lastrea, um *pipeline* reprodutível em cinco camadas, que trata" | "As contribuições são o *pipeline* reprodutível em cinco camadas e a sua instanciação, a Lastrea, que trata" | o mesmo | nenhum | **A** |
| 4 | 1.7 Conclusões | 5 | (não há) | uma frase: "A Lastrea também foi posta em uso, com consulta por chat com login, painel do administrador e o registro de cada consulta, e um teste confirma que ela decide como o artefato avaliado." | na DSR (Peffers et al., 2007, a etapa de demonstração), pôr o artefato em uso é parte do resultado; hoje o texto não diz que ele existe fora do experimento | +2 linhas | B |
| 5 | 1.4 Revisão bibliográfica | 2.2 ou 2.5 | (não há) | citar a avaliação de RAG por atribuição: GAO, T. et al. *Enabling large language models to generate text with citations* (EMNLP, 2023) e/ou ES, S. et al. *RAGAS* (EACL, 2024), dizendo por que o TCC preferiu respostas curtas com gabarito a métricas por LLM | a banca pode perguntar por que não usar as métricas de RAG conhecidas; a resposta já está no TCC (juiz exato, sem LLM), mas sem a literatura que ela contrapõe | +2 a 3 linhas | C |
| 6 | 1.1 / 1.4 | 1 ou 3.1 | "em ambientes regulados, a procedência precisa ser rastreável" | ancorar o "regulado" numa norma: a LGPD (Lei nº 13.709/2018) para o registro das consultas, ou a regulação da CVM sobre intermediação | o texto fala de ambiente regulado sem citar uma regra | +1 linha | C |
| 7 | 1.6 | 4.3 | (não há) | se couber, a tipologia dos erros em números relativos: "14 dos 24 erros (58%)" | facilita a leitura; hoje só há os números absolutos | ~0 | C |

Os itens 3a, 3b e 3c foram medidos juntos numa cópia do texto em 22/10: continuam 15 páginas, a última com
92%. Antes de citar qualquer referência nova (itens 5 e 6), conferir autor, ano, título e páginas na fonte original, como
foi feito em 19/10 com a WANG et al.

## Perguntas para levar ao orientador

1. **O glossário conta nas 15 páginas?** (pendência 17). Se não contar, entrega-se a versão com o glossário.
2. **Apêndices contam?** Se não contarem, cabem num apêndice, sem tirar nada do texto: a avaliação de usabilidade
   pelas heurísticas de Nielsen, a governança e a observabilidade da Lastrea em uso (feitas em 23/10, fora das 15
   páginas, em `docs/15_USABILIDADE_GOVERNANCA_OBSERVABILIDADE.md`).
3. A frase do item 4 (a Lastrea em uso) entra no texto, ou fica só na apresentação?

## O que já está pronto para a defesa e não muda o texto

O que foi feito no sistema depois da versão impressa (observabilidade, governança, usabilidade, o retorno dos
usuários) não muda nenhum número do TCC: o `testes/test_sistema.py` confere, nas 106 perguntas, que a Lastrea decide
igual ao experimento. Isso entra na apresentação e no painel da demonstração.
