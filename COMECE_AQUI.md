# Comece aqui

**29/10/2026.** Este é o mapa de entrada do repositório. Ele diz:

- onde o TCC começa e onde termina;
- onde o código começa e onde termina;
- o que é núcleo do trabalho e o que é a mais;
- qual documento ler para cada coisa.

O resto é detalhe de um destes passos.

O TCC: **Lastrea: Base de Conhecimento com Controle de Qualidade de Dados para Mitigar Alucinações de Modelos de
Linguagem**. Ele constrói uma base de conhecimento das regras de uma corretora (fictícia), consultada por um modelo
de linguagem local. A base só entrega a resposta que passa por controles de qualidade; sem lastro numa fonte, ela
diz "Não encontrei". O trabalho mede, contra um gabarito, quanto esses controles reduzem as respostas erradas e
quanto custam.

---

## 1. O TCC, do começo ao fim

**Começa** na pergunta de pesquisa. **Termina** no PDF entregue em 17/11 e na defesa. No meio, oito etapas, cada
uma com o seu lugar:

| # | Etapa | O que é | Onde está | Situação |
|---|---|---|---|---|
| 1 | **A pergunta** | em que medida a consistência entre respostas e a validação estrutural reduzem o risco de resposta errada, e a que custo de revocação? | texto, seção 1.1 (`tcc\fonte\conteudo.txt`) | feita |
| 2 | **As fontes** | 4 sites públicos (Receita, FGC, Tesouro Direto, B3), salvos em 11/10 | `experimento\dados\landing\` | feita, congelada |
| 3 | **A base** | as fontes em camadas (bronze → silver → gold): 112 unidades, 110 publicadas | `experimento\base.py` e `experimento\dados\` | feita, congelada |
| 4 | **O gabarito** | 106 perguntas conferidas nos originais: 32 para calibrar, 74 para testar | `experimento\dados\laboratorio\perguntas.jsonl` | feita, congelada |
| 5 | **O estudo 1** | a rodada e a avaliação: o risco cai de 0,45 para 0,38, quase todo pela validação | `experimento\avaliar.py` → `experimento\dados\laboratorio\resultados_teste.json` | feita, congelada em 15/10 |
| 6 | **O estudo 2** | o controle novo (o papel do valor) em perguntas novas, seladas antes | `experimento2\` (o protocolo: `PROTOCOLO.md`) | **em andamento**: a sua conferência das 214 candidatas (até 01/11, numa janela: `python ferramentas\estudo2\conferir_janela.py`), depois o selo, a rodada única e a avaliação (02 a 05/11) |
| 7 | **O texto** | o TCC 17: 25 de 25 páginas | `tcc\fonte\conteudo.txt` → `tcc\TCC_17.pdf` | revisado; falta a seção 4.4 (o estudo 2) |
| 8 | **A entrega e a defesa** | o PDF, os slides e a demonstração | `tcc\` e `docs\16_ROTEIRO_DA_DEMONSTRACAO.md` | 17/11; os slides, quando você pedir |

As etapas 2 a 5 estão **congeladas** (tag `protocolo-congelado`, 15/10). Nada nelas muda, e os números do texto vêm
delas.

## 2. O código, do começo ao fim

São dois caminhos que não se misturam.

**A. Construir e medir** (o experimento; rodou uma vez e está congelado). Lê-se de cima para baixo:

```
os 4 sites ─► experimento\base.py ─► bronze ─► silver ─► gold (o índice)
                                                          │
       experimento\dados\laboratorio\perguntas.jsonl ─────┤ (o gabarito)
                                                          ▼
                                 experimento\avaliar.py ─► resultados_teste.json ─► os números do texto
```

**B. Responder uma pergunta** (a Lastrea em uso). **Começa** em `executar\1_preparar` e **termina** na resposta que
o usuário lê no chat:

```
executar\1 a 5 ─► sobem o chat (sistema\chat) e a API (sistema\api)
pergunta no chat ─► sistema\api\app.py ─► sistema\resposta\responder.py
   ─► sistema\busca\       (acha os trechos da base)
   ─► sistema\modelos\     (o modelo lê os trechos e responde)
   ─► sistema\controles\   (validação e consistência)
   ─► sistema\api\formato.py ─► "0,20% — fonte: B3" ou "Não encontrei"
```

A Lastrea **não reimplementa** o experimento: chama as mesmas funções de `experimento\base.py`. O
`testes\test_sistema.py` prova, nas 106 perguntas, que ela decide igual.

**C. Conferir tudo:** `python testes\verificar.py`, em 3 a 5 minutos, tem de terminar em "tudo ok".

## 3. O que é núcleo e o que é a mais

| Papel | Pastas | Por quê |
|---|---|---|
| **Núcleo: o que o texto afirma e prova** | `experimento\`, `experimento2\`, `tcc\` | sem elas não há TCC |
| **Prova de que está certo** | `testes\` (tudo de pé, nada mudou), `estudo\` (as contas do texto refeitas, com papel e lápis e em Python) e `ferramentas\linhagem\` (de onde veio cada número; a tipologia dos erros da seção 4.3) | a banca pode refazer cada número |
| **Demonstração** | `executar\` (os 5 passos) e `sistema\` (o chat, a API e o painel) | mostra a Lastrea funcionando; não é prova |
| **Além do TCC** | o resto de `ferramentas\`: o lakehouse (L1), a recaptura das fontes (R1), a Selic (R2), o Neo4j e a GPU | engenharia de dados ao redor; o texto cita na seção 5 |
| **Registro** | `docs\` (diário, decisões, revisões) e `historico\` (as versões antigas) | para saber por que algo é como é |

## 4. Qual documento ler

| Para... | Leia |
|---|---|
| subir a Lastrea | `executar\LEIA-ME.md` (os 5 passos) |
| instalar do zero (Python, Ollama, ambiente) | `COMO_EXECUTAR.md` |
| o texto: gerar, conferir as 25 páginas e entregar | `tcc\LEIA-ME.md` |
| entender o TCC para revisar ou defender | `docs\GUIA_DO_TCC_16.md` (escrito para o TCC 16; o que mudou no 17 está no `tcc\LEIA-ME.md`, seção 1) |
| o nome certo de cada coisa e de onde vem cada número | `CONTEXT.md` |
| os números e o que falta, com datas | `docs\13_ONDE_ESTAMOS.md` |
| o mapa de cada pasta e de cada arquivo | `README.md` |
| por que uma decisão foi tomada | `docs\11_PIVO_BASE_DE_CONHECIMENTO.md` (o diário) |
| o que a revisão do projeto achou, e o plano | `docs\21_REVISAO_DO_PROJETO.md` |

## 5. O que ainda vai mudar na organização

Hoje as pastas da raiz estão em ordem alfabética, e não na ordem do trabalho. A reorganização para que a raiz
mostre as seções 1 a 3 acima fica para **depois da avaliação do estudo 2 (~05/11)**. Antes disso, mover
`experimento\`, `experimento2\` ou os arquivos congelados de `sistema\` quebraria o congelamento. A proposta está
no `docs\21_REVISAO_DO_PROJETO.md`, lote 8, e espera a sua aprovação.
