# experimento2: o estudo 2, passo a passo

**A pergunta.** O controle do papel do valor (`lastrea/gates/delivery/value_role.py`, regras R1 a R3) reduz o risco num conjunto
de perguntas **novo**, escrito sem olhar as regras? (H2: risco de RAG+V+P menor que o de RAG+V.) O protocolo completo,
pré-registrado em 24/10, é o `PROTOCOLO.md`; os desvios e reforços estão na seção 9 dele.

| Arquivo | O que é | Pode mudar? |
|---|---|---|
| `PROTOCOLO.md` | o protocolo pré-registrado | só a seção 9 (desvios e reforços) |
| `freeze.json` | SHA-256 dos 5 arquivos de `lastrea/` que decidem RAG+V e RAG+V+P | **não** |
| `estudo2.py` | geração, paráfrases, conferência, 2º conferente e selo | só depois do selo |
| `avaliar2.py` e `congelamento_avaliar2.json` | a rodada única (`responder`) e a avaliação (`avaliar`) | **não** (congelado em 26/10) |
| `candidatas.jsonl`, `filtradas.jsonl`, `segundo_*.jsonl`, `*.diario.jsonl` | o que a geração e o 2º conferente produziram (26/10) | não se editam; entram no Git |
| `conferencia.jsonl` | as suas decisões, uma linha por decisão (vale a última de cada candidata) | só pela janela (`academic/research/study2/ferramentas/conferir_janela.py`) ou pelo `estudo2.py conferir`: o mesmo formato |
| `conferencia_estudo1.jsonl` | as suas decisões nas 13 divergências do 2º conferente no gabarito do estudo 1 (o gabarito não muda) | só pela janela, com `--estudo1` |
| `perguntas.jsonl` e `selo.json` | a lista selada e o SHA-256 dela | gravados pelo `selar`; nunca à mão |
| `ambiente_rodada.json` | o ambiente da rodada (`academic/research/study2/ferramentas/preparar_rodada.py`) | gravado uma vez, logo antes do `responder` |
| `respostas.jsonl`, `resultados.json`, `linhas.jsonl` | a rodada e a avaliação | gravados pelo `avaliar2.py` |

## Onde estamos (27/10)

1. ✅ Protocolo aprovado e congelado (24/10).
2. ✅ Candidatas geradas: 214 depois das paráfrases (155 com resposta na base, 59 sem); 2º conferente (`gemma2:9b`)
   com 69% de concordância nas candidatas e 83% no gabarito do estudo 1 (65 de 78).
3. ✅ Avaliador escrito, testado e congelado; o fecho da rodada congelado (27/10).
4. **Agora:** a sua conferência, até 01/11.

## O que falta, em ordem (no notebook, na raiz do repositório)

O que cada passo faz e por quê está no `academic/history/raiz/COMO_EXECUTAR.md`, seção 9 ("O estudo 2"). Aqui, só os comandos e os
commits, em ordem.

```powershell
# 0. Uma vez, já: os dados da geração entram no Git (eles só existem no notebook)
git add academic\research\study2\candidatas.jsonl academic\research\study2\filtradas.jsonl academic\research\study2\segundo_*.jsonl academic\research\study2\*.diario.jsonl
git commit -m "estudo 2: candidatas e 2º conferente (parte 5)"
git push

# 1. A conferência, numa janela (feche quando quiser; ela volta na 1ª pendente). Critérios: botão "Como conferir"
python academic\research\study2\ferramentas\conferir_janela.py
python academic\research\study2\ferramentas\conferir_janela.py --estudo1     # as 13 divergências do 2º conferente no estudo 1
git add academic\research\study2\conferencia.jsonl academic\research\study2\conferencia_estudo1.jsonl ; git commit -m "estudo 2: conferência" ; git push

# 2. O selo. LEIA a linha que ele imprime: tem de dizer 88 com resposta e 32 sem (se for menos, avise: entra na seção 9)
python academic\research\study2\estudo2.py selar
git add academic\research\study2\perguntas.jsonl academic\research\study2\selo.json ; git commit -m "estudo 2: selo" ; git push

# 3. A rodada única: feche a API, o chat e qualquer outro uso do Ollama; não agende nada para estas horas
python academic\research\study2\ferramentas\preparar_rodada.py      # tem de dizer "Tudo conferido" e gravar o ambiente_rodada.json
python academic\research\study2\avaliar2.py responder          # ~1 a 2 h, só CPU; se cair, rode de novo (retoma, e a retomada fica marcada)
git add academic\research\study2\ambiente_rodada.json academic\research\study2\respostas.jsonl ; git commit -m "estudo 2: a rodada" ; git push

# 4. A avaliação
python academic\research\study2\avaliar2.py avaliar
git add academic\research\study2\resultados.json academic\research\study2\linhas.jsonl ; git commit -m "estudo 2: avaliação" ; git push
```

**Durante a rodada:** não rode o `verify.py`, a medição da GPU, a Lastrea (os passos 3 e 4 de `lastrea\operations\`) nem a recaptura (a ordem das
chamadas ao modelo faz parte do experimento, seção 3.3 do TCC).

**A conferência no terminal** (`python academic\research\study2\estudo2.py conferir`) continua valendo e grava no mesmo arquivo,
no mesmo formato; a janela (29/10) só mostra mais: o original inteiro com o valor marcado, a busca nas 4 fontes e,
depois da sua primeira decisão, o 2º conferente (seção 9 do protocolo). Sair do terminal com Ctrl+C mostra um erro
que assusta, mas nada se perde: cada decisão já foi gravada.
