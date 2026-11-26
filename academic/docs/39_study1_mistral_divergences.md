# 39. As 17 divergências do Mistral no estudo 1, para o Daniel decidir no original

A Rodada nº 1 (24/11, 1h55 a 4h44, no Docker do notebook) fez o `mistral:7b` responder às cegas as 78 perguntas do
estrato A do estudo 1, lendo cada pergunta e o trecho original, sem ver o gabarito
(`academic/research/study3/estudo3.py segundo --estudo1`; modelo `mistral:7b`, digest `6577803a…`, Ollama 0.40.6).
**Concordância: 61 de 78 (78,2%).** O README do estudo 3 diz o que fazer com as 17 que divergem: olhar cada uma no
documento original, como foi feito com as do `gemma2:9b` no estudo 2. O gabarito do estudo 1 não muda; a decisão
entra no texto como a leitura humana das divergências.

Este documento só prepara a decisão: para cada uma, a pergunta, o gabarito, o que o Mistral respondeu e o trecho da
base que sustenta o gabarito (`lastrea/frozen_experiment/dados/gold/unidades.jsonl`, só lido). A coluna **Leitura do
Claude** é uma proposta, feita lendo o trecho, e pode estar errada; a coluna **Decisão do Daniel** fica em branco.

Os resultados estão no notebook, ainda sem commit: `academic/research/study3/segundo_estudo1_mistral-7b.jsonl` (uma
linha por pergunta: `gabarito`, `segundo`, `concorda`) e o diário ao lado.

## A proposta em uma tabela

A comparação da rodada é por igualdade do valor normalizado: "20" não é igual a "20 anos", mesmo quando é o mesmo
número. Por isso a proposta separa três grupos.

| Grupo | Perguntas | Quantas |
|---|---|---|
| **A. O mesmo valor, outra forma** (faltou a unidade, ou o valor por extenso) | p004, p019, p025, p032, p040, p047, p088 | 7 |
| **B. O Mistral errou** (o trecho confirma o gabarito) | p014, p035, p048, p054, p061, p069, p081, p084, p091, p104 | 10 |
| **C. Olhar com atenção no original** (dúvida sobre o próprio gabarito) | p025 (também está no grupo A) | 1 |

Se o Daniel confirmar o grupo A, a concordância no valor, deixando de lado a forma, seria de 68 de 78 (87,2%). É uma
leitura humana posterior à rodada, e o texto tem de dizer isso; o número da rodada continua 61 de 78.

## Uma por uma

| Pergunta | Tipo | Gabarito | Mistral | O que o trecho diz | Leitura do Claude | Decisão do Daniel |
|---|---|---|---|---|---|---|
| p004: Durante quantos anos o Tesouro RendA+ paga a renda mensal da aposentadoria? | prazo | 20 anos | 20 | TD:s07.3: "renda mensal por um período de 20 anos" (o RendA+) | A: o mesmo valor, sem a unidade | |
| p014: Um cliente vendeu R$ 15 mil em ações no mercado à vista neste mês, com lucro. Ele paga IR sobre esse ganho? | booleano | não | sim | RFB-IRPF:q707: isentos se as alienações do mês não excederem R$ 20.000,00 | B: R$ 15 mil está abaixo do limite; o Mistral errou | |
| p019: Quantos dias úteis antes do pagamento de juros semestrais o resgate desses títulos fica suspenso? | prazo | 2 dias úteis | 2 | TD:s14.2: "suspensa 2 (dois) dias úteis antes" | A: o mesmo valor, sem a unidade | |
| p025: Em quantos dias úteis o FGC deve pagar a garantia ordinária depois de decretada a intervenção ou a liquidação? | prazo | 3 dias úteis | 3 | FGC:art9.1 (garantia **especial**, DPGE): "em até três dias úteis"; FGC:art2.8 (garantia ordinária): os trechos da base não trazem prazo de pagamento | A e **C**: o Mistral deu o mesmo valor do gabarito; mas o gabarito parece apoiado na regra do DPGE, não na da garantia ordinária. Vale conferir no regulamento do FGC | |
| p032: Uma aplicação feita no sábado é liquidada em quantos dias úteis? | prazo | 2 dias úteis | 2 | TD:s13.1: finais de semana, "a partir das 18h do 2º dia útil" | A: o mesmo valor, sem a unidade | |
| p035: Qual a alíquota de IR da pessoa física em cotas de fundos de investimento em infraestrutura da Lei 12.431? | percentual | 0% | não consta | RFB-IRPF:q736.2: "A alíquota é 0% no caso de rendimentos auferidos por pessoas físicas em operações com quotas" desses fundos | B: o valor está no trecho; o Mistral não achou | |
| p040: Com que periodicidade o Tesouro Prefixado com juros semestrais paga juros? | prazo | 6 meses | Semestralmente | TD:s07.2: "pagamento de juros a cada seis meses" | A: o mesmo valor, em palavra | |
| p047: Qual a alíquota do imposto retido na fonte nas operações comuns em bolsa (o "dedo-duro")? | percentual | 0,005% | 5 milésimos por cento | RFB-IRPF:q706: "0,005% (cinco milésimos por cento)" | A: o mesmo valor, por extenso | |
| p048: Qual o limite máximo de investimento por pessoa por mês no Tesouro Direto? | valor | R$ 2.000.000,00 | Sim | TD:s10.2: "R$ 2.000.000,00 (dois milhões de reais) por mês" | B: o Mistral não respondeu o valor | |
| p054: Abaixo de quantos dias de aplicação há IOF no resgate do Tesouro Direto? | prazo | 30 dias | 22,5% para aplicações com prazo de até 180 dias | TD:s15: IOF "para resgates da aplicação em menos de 30 dias" | B: o Mistral respondeu a alíquota de IR, outra pergunta | |
| p061: Cotas de fundos de investimento são cobertas pela garantia do FGC? | booleano | não | sim | FGC:art2.2: não são garantidos os créditos "representados por cotas de fundos de investimento" | B: o trecho exclui as cotas; o Mistral errou | |
| p069: Cada cônjuge que opera em bolsa tem o seu próprio limite de isenção de R$ 20 mil por mês? | booleano | sim | não | RFB-IRPF:q737: o limite "poderá ser utilizado por ambos", apurando separadamente | B: o Mistral errou | |
| p081: O teto global de R$ 1 milhão do FGC vale para períodos de quantos anos consecutivos? | prazo | 4 anos | Sim | FGC:art2.3: "a cada período de quatro anos consecutivos" | B: o Mistral não respondeu o valor | |
| p084: Qual o custo de aquisição das ações recebidas em desdobramento? | numero | 0 | sim | RFB-IRPF:q722: o custo "é igual a zero" | B: o Mistral não respondeu o valor | |
| p088: Por quantos anos o Tesouro Educa+ paga a renda mensal? | prazo | 5 anos | 5 | TD:s07.3: "renda mensal por um período de 5 anos" (o Educa+) | A: o mesmo valor, sem a unidade | |
| p091: Um CDB resgatado depois de 18 meses paga qual alíquota de IR? | percentual | 17,5% | 15% | RFB-IRPF:q734: 17,5% de doze meses e um dia até vinte e quatro meses; 15% acima de vinte e quatro | B: 18 meses cai na faixa de 17,5%; o Mistral errou a faixa | |
| p104: Qual a alíquota de IR sobre um título do Tesouro Direto resgatado com 200 dias de aplicação? | percentual | 20% | 15% | TD:s15: 20% de 181 a 360 dias | B: 200 dias cai na faixa de 20%; o Mistral errou a faixa | |

## O que fazer com isto

1. Para cada linha, abrir o documento original (não só o trecho da base) e preencher a coluna **Decisão do Daniel**:
   concordo com a leitura, ou não, e por quê.
2. A p025 é a única em que a dúvida é sobre o **gabarito**, não sobre o Mistral. Se o regulamento do FGC não fixar
   três dias úteis para a garantia ordinária, isso é um achado do estudo, registrado como tal: o gabarito do estudo 1
   está congelado e não muda.
3. Depois, o commit dos resultados no notebook (o `segundo_estudo1_mistral-7b.jsonl` e o diário), na mesma convenção
   do estudo 2, cujos `segundo_estudo1.jsonl` e diário estão no Git.
