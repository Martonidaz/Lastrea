# Revisão da documentação do Lastrea

**Data:** 27/10/2026 · **Ramo revisado:** `tcc16-objetividade` (HEAD `43bd67b`, igual ao `origin/tcc16-objetividade`)
· **Escopo:** `README.md`, `COMO_EXECUTAR.md`, `CLAUDE.md`, os 11 `LEIA-ME.md` fora de `historico/`, `docs/*.md`
(inclusive o Guia do TCC 16), `estudo/*.md`, `experimento2/PROTOCOLO.md`. Nenhum arquivo do repositório foi alterado.

**Como foi conferido:** leitura integral dos documentos vivos (o doc 11 e o doc 12 por cabeçalho, mapa e trechos);
os números citados comparados com `experimento/dados/laboratorio/resultados_teste.json`, `resultados_piloto.json`,
`bronze/respostas.jsonl` e `ferramentas/linhagem/linhagem.json`; numeração de figuras, tabelas e quadros conferida no
`tcc/fonte/conteudo.txt` (TCC 16); cada caminho entre crases conferido com um script (só leitura) contra o disco;
`git ls-files`, `git tag` e o ramo remoto para o que diz estar "no Git". A cópia do doc 13 no Projeto do Claude
(`claude/13_ONDE_ESTAMOS.md`) está idêntica à do repositório.

**Legenda.** Gravidade: **Alta** = um leitor tira uma conclusão errada (número, versão, instrução) ou a banca pode
apontar; **Média** = confunde ou vai divergir logo; **Baixa** = acabamento. Esforço: **P** até 30 min; **M** de 30 min
a 2 h; **G** mais de 2 h.

---

## Resumo (5 linhas)

1. O conteúdo é rico, cuidadoso e quase sempre certo nos números do teste (todos os de `resultados_teste.json` batem), mas a documentação **não acompanhou a passagem do TCC 15 para o 16**: `tcc/LEIA-ME.md`, `tcc/fonte/LEIA-ME.md`, o `README.md` e os comandos de build ainda falam de TCC_15, 15 páginas, Tabela 1/Figura 2 e 75 termos.
2. Há **três fontes de números do piloto que discordam** (o `resultados_piloto.json`, o doc 12 e o `linhagem.json`) e o README aponta para a errada; a banca ou um engenheiro que abrir o JSON vai achar Δ = 0,00, e o texto diz −0,06.
3. **Siglas reaproveitadas** confundem: R1–R3 (regras do papel × recaptura/Selic/roteador), C1–C3 (controles) × C1–C5 (usabilidade), H2 (consistência no estudo 1 × papel no estudo 2), "Estudo 1…7" (cadernos) × estudo 1/estudo 2 (experimentos).
4. O **estado do projeto está escrito em cinco lugares** (doc 13, Guia, doc 11, doc 18 §8.6, CLAUDE.md), que já divergem; e a tarefa crítica do momento (conferir as 214 candidatas) está escondida em "Ferramentas opcionais" do COMO_EXECUTAR, com um script que não está no repositório, e os dados do estudo 2 não estão no Git.
5. Proposta: um caminho de leitura por leitor no README, um único documento de estado (doc 13), um documento novo de referência "Nomes e números", o Guia só como explicação, o doc 11 dividido (decisões × diário × proposta histórica) e um teste de documentação no nível 4 do `verificar.py` para que isso não volte a divergir.

---

## Achados

### Alta

**A1. `tcc/LEIA-ME.md` inteiro descreve o TCC 15.** L5 "A versão atual é a **15**"; L9–11 só lista `TCC_15*` ("15 páginas", "glossário (75 termos)… 20 páginas") e não lista os `TCC_16*` que estão na pasta; §1 (L17–34) é "o que mudou do TCC 14 para o 15"; L42–43 os comandos gravariam `TCC_15_artigo.docx` e "avisa se passar de 15" (o `build.py` grava `TCC_16_artigo.docx`, e o limite é 25); L53–57 manda abrir o `TCC_15.docx` e diz "Se o Word passar de 15"; §4 (L66–69) afirma que o `conteudo.txt` "**não muda**" até os orientadores devolverem, o que deixou de valer em 24/10. O doc 13 (§4, "Exportar o PDF pelo Word") e o Guia mandam o Daniel para este arquivo antes da entrega.
*Correção:* reescrever no formato guia prático: (1) a versão atual (TCC 16: 23 de 25 páginas, 87 termos, 52 citações para 52 referências, documento de entrega `TCC_16_com_glossario.pdf`); (2) tabela de arquivos com `TCC_16*` e, numa linha, `TCC_15*` = "versão impressa de 23/10, commit `4a78c55`, não regenerar"; (3) gerar (com `--glossario`); (4) antes de entregar (Word, 25 páginas, ajuste pela largura da Figura 3); (5) o registro das revisões. Mover §1 e §4 para o registro (§5). **M**

**A2. `tcc/fonte/LEIA-ME.md` com nomes e limites antigos.** L11 (`build.py` grava `build\TCC_15_artigo.docx` e `..\TCC_15.docx`), L12 (`..\TCC_15.pdf`), L14 ("a lista dos 75 termos"; o `glossario.txt` tem 87 `@termo`), L30 ("`python medir.py` # 3. o PDF e as páginas: **tem de dar 15**"), L40 ("reduzir a largura da Figura 2 (o 4º campo da linha `2 | Risco e cobertura`, hoje 13,5 cm)": hoje é a Figura 3, linha `3 | Risco e cobertura…`, 15,9 cm).
*Correção:* trocar os nomes para `TCC_16`, 87 termos, "até 25", e "Figura 3 (linha `3 | Risco e cobertura`, hoje 15,9 cm)". **P**

**A3. O `README.md` aponta o leitor para o TCC 15.** L12 "ler o TCC → `tcc/TCC_15.pdf` (15 páginas…)"; L30 "o TCC 15 (.pdf e .docx)"; L75 "TCC_15.docx e .pdf". O documento de entrega é `tcc/TCC_16_com_glossario.pdf` (doc 13, L90). A tabela "Por onde começar" (L10–20) também não cita o Guia do TCC 16, que o `docs/LEIA-ME.md` chama de "o guia atual… para revisar tudo".
*Correção:* L12 → "`tcc/TCC_16_com_glossario.pdf` (23 de 25 páginas, glossário fora do limite); a versão impressa de 23/10 é o `TCC_15.pdf`"; acrescentar a linha "entender o TCC em uma página → `docs/GUIA_DO_TCC_16.md`". Ver também a seção "Caminhos de leitura" da proposta abaixo. **P**

**A4. A tabela "seção do TCC → código" do README usa a numeração do TCC 15.** L97 "4.1 Piloto (Tabela 1, Figura 2a)", L98 "4.2 (Tabela 1, Figura 2b)", L94 "3.2 (Figura 1)" com a figura antiga. No TCC 16 (`conteudo.txt`): Tabela 1 = composição do gabarito; Quadro 1 = camadas; Figura 1 = visão geral em grafo; Figura 2 = fluxograma; Quadro 2 = configurações; Tabela 2 = resultados (piloto e teste); Figura 3a/3b = risco e cobertura; Tabela 3 = tipologia dos 24 erros; Quadro 3 = mercado. A seção 4 agora se chama "Análise e discussão dos resultados". L96 fala em "H1 e H2", mas o texto usa H₀/H₁ e H₀′/H₁′ (ver A6).
*Correção:* refazer a coluna "Seção do TCC" com a numeração acima e acrescentar as linhas que faltam (Tabela 1 e Quadro 1 na 3.1/3.2; Tabela 3 e Quadro 3 na 4.3; R1 e R2 na 3.2 e na 5; a 4.4 do estudo 2, "pendente"). Melhor ainda: mover a tabela para um documento de referência próprio (proposta, item 8). **P**

**A5. Os números do piloto têm três fontes que discordam, e o README aponta a que o texto não usa.** README L97 manda ao `laboratorio/resultados_piloto.json` para a 4.1. Esse arquivo é anterior à regra do juiz de 14/10: RAG (G0) com 8 acertos em 16 e H1 com Δ = 0,00 (IC −0,21 a 0,20). O texto (`conteudo.txt`, L251) usa o doc 12, nota 4: G0 com 9 acertos, Δ = −0,06 (IC −0,28 a 0,13). E o `linhagem.json` (`resumo.piloto`), que os cadernos leem, dá ainda outro quadro para o artefato (A3: 11 entregues e 6 acertos, contra 10 e 5 no doc 12), aparentemente com τ = 0,4 em vez de 0,6 (a conferir). O `CLAUDE.md` e o comentário da L4 do `conteudo.txt` dizem a regra certa ("piloto: doc 12"), mas nenhum documento explica por que o JSON oficial do piloto não é a fonte.
*Correção:* no README (§4, linha `dados/laboratorio/`, e §2, linha 4.1) e no futuro "Nomes e números": "os números do piloto no texto são os do doc 12, nota 4 (com a regra do juiz de 14/10); o `resultados_piloto.json` é anterior a essa regra (Δ = 0,00) e fica como registro; o `linhagem.json` recalcula o piloto com τ = 0,4". Como `experimento/` está congelada, a forma limpa é um arquivo de números do piloto fora dela (por exemplo em `estudo/` ou `ferramentas/linhagem/`), conferido por `assert` no caderno 05. **M**

**A6. Siglas reaproveitadas com sentidos diferentes.** Cada uma, isolada, está certa; juntas, confundem o Daniel numa resposta oral e a banca numa leitura rápida:

| Sigla | Sentido 1 | Sentido 2 | Onde colide |
|---|---|---|---|
| R1, R2, R3 | regras do papel do valor (extremo, faixa, assunto; `sistema/controles/papel.py`, congelado) | recaptura diária, Selic, roteador (ferramentas, doc 18 §8.7) | Guia L51 ("regras R1 a R3") e L130–131 (R1, R2) no mesmo documento; doc 16 L39 ("regra R2, faixa de prazo"); PROTOCOLO L9, L23, L33 |
| C1, C2, C3 | consistência, validação, papel (doc 13 L15–16; `sistema/LEIA-ME.md` L50, L91; `EQUACOES.md` §2; `ferramentas/LEIA-ME.md` L171, L218) | os achados de usabilidade do chat (doc 15 L71–96, C1 a C5) | o texto e o Guia chamam os controles de **V** (V1–V3) e **C**; ninguém usa C2 para a validação fora desses arquivos |
| H2 | a consistência discrimina (estudo 1: `resultados_teste.json` "H2_consistencia", doc 12, README L96) | o papel reduz o risco (estudo 2: PROTOCOLO L19, Guia L105, COMO_EXECUTAR L201, Guia L174 "o H2 na 1.1") | o texto do TCC usa H₀/H₁ e H₀′/H₁′, não H2 |
| "Estudo 1…7" | os 7 cadernos (`estudo/0*.ipynb`, título da 1ª célula: "# Estudo 1 — Resumo…") | o estudo 1 (o experimento) e o estudo 2 (`experimento2/`) | "Estudo 2" é ao mesmo tempo o caderno de LLM e busca e o experimento novo |
| estrato A/C | o código e os cadernos | "com/sem resposta na base", desde o lote 7 | ver M4 |

*Correção:* (1) criar a tabela "Nomes e siglas" (proposta, item 7) com todas as equivalências, inclusive B0…A3 ↔ LLM…RAG+C+V; (2) nos documentos vivos, nunca usar sigla solta: "a regra R2 do papel", "a recaptura (R1)"; preferir os nomes "recaptura" e "Selic" no lugar de R1/R2 em texto novo; (3) nos documentos, chamar os controles como o texto: V1–V3, C e P (papel), e deixar C1/C2/C3 só como "nome no código"; (4) no doc 15, renomear os achados de usabilidade para U1–U5 (chat) e manter P1–P6 (painel); (5) chamar os cadernos de "Caderno 01–07" e trocar o título da 1ª célula de cada um (`estudo/` pode mudar); (6) nos documentos, "H₀′ (consistência)" para o estudo 1 e "H2 do estudo 2" sempre com o "do estudo 2". O código congelado (`papel.py`, `resultados_teste.json`) não muda: a tabela é que traduz. **M**

**A7. O roteiro da demonstração dá à banca uma explicação que outros documentos desmentem.** `docs/16_ROTEIRO_DA_DEMONSTRACAO.md` L38 (p074): "Quem barrou foi a consistência: nas 5 tentativas, o modelo não repetiu o valor." O doc 13 (L149), o `ferramentas/LEIA-ME.md` (L171) e o doc 12 (nota 10.1) dizem o contrário: barrou "porque o '2' sem unidade conta como outro valor, não porque o modelo duvidou" (as amostras disseram "2", a gulosa "2 dias úteis"). Falado assim na defesa, a banca pode perguntar e o Daniel se contradizer.
*Correção:* na coluna "Fale" do passo 4: "Esta passou na validação. A consistência barrou, mas por um detalhe de formato: as amostras disseram '2', sem 'dias úteis', e isso conta como outro valor. É o único caso do teste em que ela barrou sozinha, e não foi por dúvida do modelo." **P**

**A8. O estado do projeto está em cinco lugares, e eles já divergem.** Exemplos conferidos:
- **Doc 13** se contradiz: L61 "Falta conferir a formatação contra o arquivo do TCC 7 (o Daniel vai mandar)" × L90 "a formatação do TCC 7 (lote 8, 26/10)" feita.
- **Tempo da conferência:** ~3,5 a 4 h (doc 13 L96, Guia L13) × ~5 a 6 h (doc 18 §8.6).
- **Ensaiar:** "antes de 09/11" (doc 13 L105) × "até 15/11" (Guia L177).
- **Decisões que esperam o Daniel:** o Guia (L166–167) lista só o agendamento do R1/R2; o doc 13 tem também "a tese nas suas palavras" (L99) e "avisar o orientador" (L102).
- **Doc 11, pendências** (L50–86): a 35 ("R1 e R2, depois do estudo 2", L84) não tem ✅, embora prontos em 26/10; a 33 (L82) inclui a tag e a geração, já feitas; a 17 (L66) ainda fala das "15 páginas".
- **Doc 18 §8.6** (L186–198): o plano de 24/10 (2º conferente de 25 a 28/10, L1 de 05 a 09/11, "09/11 revisão com o orientador") sem aviso de que foi superado; o L1 ficou pronto em 24/10.
- **CLAUDE.md** "Quem faz o quê": ver A11.
*Correção:* o doc 13 §3–4 passa a ser **a única** lista de "pronto / falta / quando / quem"; o Guia §1 e §10 viram dois links para ele; o doc 11 ganha, no alto das pendências, "congeladas em 26/10; o que falta está no doc 13" e marca a 33 e a 35; o doc 18 §8.6 ganha "(plano de 24/10, superado: ver doc 13 §4)"; corrigir a L61 do doc 13. **M**

**A9. A tarefa crítica do momento está em "Ferramentas opcionais", com um script que não existe no repositório.** `COMO_EXECUTAR.md` §9 ("Ferramentas opcionais", L181) contém a conferência das 214 candidatas, o selo e a rodada única do estudo 2 (L193–217), que o doc 13 e o Guia apontam como "agora" e "até 01/11". L194 cita `_rodar_estudo2_parte5.ps1`, que não está no repositório (nem em `git ls-files`). A tabela de teclas e motivos (L206–214) é um guia prático do estudo 2, não do "como executar a Lastrea".
*Correção:* criar `experimento2/LEIA-ME.md` (o `CLAUDE.md` congela só o `PROTOCOLO.md` e os `congelamento*.json`) com: o estado de cada passo do protocolo, onde estão os dados, "Como conferir" (a tabela de teclas e motivos, movida daqui) e os comandos do selo e da rodada. No COMO_EXECUTAR, deixar uma linha: "O estudo 2: `experimento2/LEIA-ME.md`". Explicar ou retirar o `_rodar_estudo2_parte5.ps1` (se ficou só no notebook, dizer isso). **P**

**A10. Os dados do estudo 2 não estão no Git, embora o protocolo diga que cada passo é registrado lá.** PROTOCOLO §5 (L63): "Ordem dos passos (cada um registrado no Git)". O doc 13 (L69–73) e o Guia (L110–111) citam 214 candidatas, 69% e 83% de concordância; mas `git ls-files experimento2` (e o ramo remoto) mostra só `PROTOCOLO.md`, `avaliar2.py`, `estudo2.py` e os dois `congelamento*.json`. Os arquivos que o `estudo2.py` grava (`candidatas.jsonl`, `filtradas.jsonl`, `segundo_estudo1.jsonl`, `segundo_estudo2.jsonl`, os `*.diario.jsonl`) não estão versionados, e o `.gitignore` não os exclui: ficaram só no notebook. Para a banca, um número de um estudo pré-registrado sem o arquivo que o sustenta é um ponto fraco evitável.
*Correção:* versionar esses arquivos (não têm dado pessoal) num commit "estudo 2: candidatas e 2º conferente (parte 5)", antes da conferência; ou, se houver motivo para não versionar, registrar no `experimento2/LEIA-ME.md` onde estão e o SHA-256 de cada um. Isso também fecha a cadeia do selo (o selo sorteia a partir da lista conferida). **P** (para o Daniel, no notebook)

**A11. O `CLAUDE.md` mistura regras permanentes com uma lista de tarefas que envelheceu.** "Quem faz o quê", item 6: manda gerar, parafrasear, rodar o 2º conferente e "Criar a tag `estudo2-congelado`… `git tag estudo2-congelado 9b9e2d5`"; tudo isso foi feito (a tag já aparece em `git tag`; doc 13 L69–73). O item 4 (painel, "pronto em 22/10") não é tarefa. Os itens 1 a 3 dependem da numeração de pendências do doc 11 ("pendência 21", "16", "22"), que é frágil (A8). O bloco "Comandos" gera o texto sem `--glossario`, mas o documento de entrega é o com glossário (A12). Um assistente que siga o item 6 ao pé da letra pode tentar recriar a tag ou rodar `gerar` de novo, e o `gerar` regrava `candidatas.jsonl`.
*Correção:* manter no `CLAUDE.md` só o que não muda (projeto em 3 linhas, regras, onde mexer, comandos, o protocolo do "Andamento") e trocar "Quem faz o quê" por: "As tarefas do Claude Code estão no doc 13, §4, coluna Quem = Claude Code. Antes de qualquer passo do estudo 2, leia `experimento2/LEIA-ME.md`." Ver a nota completa sobre o CLAUDE.md abaixo. **P**

### Média

**M1. "742 chamadas" e "748 chamadas" sem explicação.** README L173, etapa 7 "rodada completa… as respostas de todas as 742 chamadas": a rodada completa teve 602 (86 × 7; `conteudo.txt` L286, doc 13 L43); 742 = 106 × 7 é o total com o piloto (`EQUACOES.md` L825–826). E `bronze/respostas.jsonl` tem **748** linhas: o `ferramentas/lakehouse/LEIA-ME.md` (L14) diz "as 748 chamadas ao modelo", e o Neo4j (`ferramentas/LEIA-ME.md` L200) "Resposta 742". As 6 a mais são de `pergunta_id = consulta-4c3c16aae9e3` (uma consulta avulsa, fora do gabarito), que nenhum documento menciona.
*Correção:* README L173 → "as 602 chamadas da rodada completa (742 com as 140 do piloto)"; lakehouse L14 → "748 linhas: as 742 chamadas do gabarito e 6 de uma consulta avulsa (`consulta-4c3c16aae9e3`), que não entram em nenhuma métrica"; registrar a origem dessa consulta no README §4 (linha `dados/bronze/`). **P**

**M2. Os comandos do texto não geram o documento de entrega.** `COMO_EXECUTAR.md` §8 (L171–175) e o bloco "Comandos" do `CLAUDE.md` rodam `build.py` e `medir.py` sem `--glossario`; o documento de entrega é `TCC_16_com_glossario.pdf`. L172 ainda diz que o build grava `build\TCC_15_artigo.docx` e `tcc\TCC_15.docx` (grava `TCC_16`).
*Correção:* acrescentar `python build.py --glossario` e `python medir.py --glossario` e corrigir os nomes. **P**

**M3. "Tabela 1" e "Figura 2" antigas no material de estudo.** `estudo/EQUACOES.md` L476 ("A Tabela 1 do teste"), L515 (E3.3), L534 ("a Figura 2 do TCC"), L607 ("Figura 2b"), L631 ("Figura 2a"); `estudo/LEIA-ME.md` L55 ("os IC da Tabela 1"); `ferramentas/lakehouse/LEIA-ME.md` L17 ("a Tabela 1 do TCC"); `testes/LEIA-ME.md` L97 ("os IC da Tabela 1"); doc 19 L99, que em vez de corrigir acrescentou a nota da L104. Os cadernos 01 e 05 também dizem "Tabela 1" e o 05 "Figura 2".
*Correção:* Tabela 1 → Tabela 2; Figura 2 → Figura 3 (2a → 3a, 2b → 3b); no doc 19, corrigir a L99 e apagar a nota da L104. **P**

**M4. "Estrato A/C" continua nos documentos vivos.** O texto usa "com/sem resposta na base" desde o lote 7, mas: `EQUACOES.md` (14 ocorrências, ex. L478 "54 do estrato A e 20 do C"), `ferramentas/LEIA-ME.md` L157 e L170, doc 12, cadernos 01 (23) e 05 (9). Os comandos (`--estrato C`) e o código continuam com A/C, e isso está certo.
*Correção:* nos textos explicativos, "com resposta na base (A)" e "sem resposta na base (C)" na primeira vez de cada seção, e só a forma longa depois; na tabela "Nomes e siglas", a equivalência. O PROTOCOLO (L23, L53, L57) fica como está (ver "não mexer"). **M**

**M5. "15 páginas" e "texto parado" fora dos registros históricos.** `sistema/LEIA-ME.md` L7 ("Não faz parte das 15 páginas"); doc 15 L3 ("fora das 15 páginas (o texto está parado…)"); doc 14 L1 (título "depois da revisão do orientador") e L24–30 ("as 15 páginas estão quase cheias… o `medir.py` conferindo as 15 páginas"); doc 14 L13 está certo (é a versão impressa).
*Correção:* "fora das 25 páginas do texto" ou simplesmente "não faz parte do texto do TCC"; doc 14: título "A fila do texto: o que muda do TCC 15 para o 16 (e o que vier dos orientadores)" e "Como a fila funciona" com 25 páginas. **P**

**M6. Doc 14: a fila se contradiz e não diz o estado de cada item.** L59 "Aplicado em 24/10: 26 (o título…)" × L61 "Faltam: … 26 (título, com o orientador)"; os lotes aparecem do 8 para o 1, misturados com o que falta; o item 3a (L41) fala do subtítulo "Um *Pipeline* de Engenharia de Dados", que o título novo não tem mais; o item 24 (2º conferente nas 106) já tem resultado (83%), sem marca; os itens 1–7 (L39–47) não têm coluna de situação.
*Correção:* uma coluna "Situação" nas duas tabelas (✅ lote N / pendente / depende do estudo 2 / com o orientador), itens em ordem de número, e os parágrafos dos lotes trocados por uma tabela "Lote | data | itens | páginas". O item 26: "✅ aplicado no texto em 24/10; falta o aval do orientador". **M**

**M7. Doc 13: tabela desalinhada e respostas da banca desatualizadas.** §4, L100–101: o estado ("✅ código e testes…") está na coluna "Quem" e o nome na coluna "Quando". §7, L152: "O gabarito tem um conferente só → … um segundo conferente está nos trabalhos futuros"; L157: "O que vem depois? … e um segundo conferente". O 2º conferente (LLM de outra família) já rodou nas 106 do estudo 1, com 83% de concordância (65 de 78), e o item 24 da fila leva isso à 3.1. §5, L120: "Resultados (4.1, 4.2)" → "Análise e discussão dos resultados (4.1 e 4.2)". L15–16 chamam a validação de "C2" e a consistência de "C1" (ver A6).
*Correção:* realinhar as duas linhas (Quem = Daniel / —; Quando = 26/10 ✅); reescrever a resposta: "um humano no original e um LLM de outra família, cego ao gabarito (83% de concordância nas com resposta na base); as 13 divergências o Daniel decide no original"; "segundo conferente humano" nos trabalhos futuros. **P**

**M8. Guia do TCC 16: pequenas incoerências e um PDF sem receita.** L111–112: dois passos "4." na tabela do estudo 2, e a numeração não é a do PROTOCOLO §5 (lá o avaliador é o passo 6 e a conferência o 4); L147–148: o lote 8 antes do 7; §9 L159–160: "Análise e discussão dos resultados (4.1, 4.2)" e depois "Discussão (4.3)", como se fossem seções diferentes; L43 "7 pontos de revocação" (o doc 13 diz 7,4; escolher um); e o `docs/LEIA-ME.md` diz que "o Markdown é a fonte" do `Guia do TCC 16.pdf`, mas não há script nem passo a passo para gerar o PDF, que vai ficar velho na primeira mudança.
*Correção:* usar na tabela a numeração do protocolo (1–8) com a coluna "Situação"; ordenar os lotes; §9: "4. Análise e discussão (4.1 a 4.3)"; registrar no `docs/LEIA-ME.md` como o PDF é gerado (ou gerá-lo só na véspera da entrega e escrever a data na capa). **P**

**M9. Dois "pontos de partida" e nenhum caminho por leitor.** O `docs/LEIA-ME.md` chama o doc 13 de "**o ponto de partida**" (L7) e o Guia de "o guia atual… **para revisar tudo antes de cada etapa**" (L18); o README tem "Por onde começar" por tarefa, não por leitor; nenhum diz o que um membro da banca ou um engenheiro novo deve ler primeiro.
*Correção:* ver "Caminhos de leitura" na proposta. **P**

**M10. O mesmo conteúdo em vários lugares (vai divergir).**
- A tabela LLM/RAG… ↔ B0/G0… em README §4 (L154–160), `estudo/LEIA-ME.md` §3 (L61–67) e doc 11 (decisões).
- Os números-chave em README §2, doc 13 §2, Guia §2 e §5, `estudo/LEIA-ME.md`, `sistema/LEIA-ME.md` §7.4 e doc 14.
- "Como revisar o texto" em doc 13 §5 e Guia §9, quase iguais.
- O quadro das camadas no Guia §3 e no Quadro 1 do TCC.
- A explicação do congelamento em README §3 e §6, `CLAUDE.md`, `testes/LEIA-ME.md` e COMO_EXECUTAR §10.
- O estado do estudo 2 em doc 13, Guia §6, COMO_EXECUTAR §9 e PROTOCOLO §5.
*Correção:* um dono para cada conteúdo (proposta abaixo) e links nos outros; para os números, um teste (M11). **M**

**M11. Falta um teste que segure a documentação.** O repositório testa tudo (código, dados, cadernos), menos a documentação; por isso os achados A1–A4, M1–M5 aconteceram.
*Correção:* `testes/test_documentacao.py` no nível 4 (o `CLAUDE.md` permite teste novo): (a) todo caminho entre crases que pareça do repositório existe (o script desta revisão faz isso em 30 linhas); (b) uma lista de termos proibidos fora de `historico/`, do doc 11 e dos registros datados ("TCC_15_artigo", "tem de dar 15", "Figura 2b", "estrato A" fora de crases…); (c) os números do doc 13 §2 e do Guia §5 conferidos contra `resultados_teste.json`. **M**

**M12. `ferramentas/LEIA-ME.md` não conhece três das sete subpastas.** A árvore (L10–24) e a tabela (L26–35) omitem `lakehouse/`, `recaptura/` e `selic/`; L37 diz que "o teste de tudo isto mora em `testes/test_ferramentas.py`" (as três têm testes próprios); L183 "as três variantes do seletor" (são quatro); L161 "o segundo conferente que o TCC propõe como continuidade" (já existe um).
*Correção:* acrescentar as três à árvore e à tabela, com um link para o LEIA-ME de cada uma e o teste; corrigir L183 e L161. **P**

**M13. `testes/LEIA-ME.md` e COMO_EXECUTAR §6 não listam 5 dos 9 testes do nível 4.** O `verificar.py` (L62) roda `test_estudo2`, `test_avaliar2`, `test_lakehouse`, `test_recaptura` e `test_selic`, que não aparecem no LEIA-ME (§1 e §2) nem no COMO_EXECUTAR (L155–158). O `test_estudo2` é o que confere o `experimento2/congelamento.json`: é a prova do congelamento do estudo 2 e deveria aparecer ao lado do nível 0.
*Correção:* cinco linhas nas tabelas; no COMO_EXECUTAR, "…o estudo 2 (congelamento e avaliador), o lakehouse, a recaptura e a Selic…". **P**

**M14. O caderno 01 e o `estudo/LEIA-ME.md` explicam o resumo antigo.** `estudo/LEIA-ME.md` L45: "cada frase do resumo com os casos reais… o risco de 0,45 para 0,38…"; o caderno 01 começa com "Este caderno responde aos pontos da sua revisão de 16/10 sobre o Resumo" e mostra o "Antes/Depois" do resumo do TCC 14/15. O resumo foi reescrito no lote 1 (293 → 206 palavras, 12 → 5 números).
*Correção:* no mínimo, uma nota no topo do caderno e no LEIA-ME: "sobre o resumo do TCC 15; o do TCC 16 está no `tcc/fonte/conteudo.txt`, L24"; idealmente, refazer a parte A sobre o resumo novo. **M**

**M15. O doc 11 é três documentos num só, com 967 linhas.** O título (L1) é "Proposta: uma base de conhecimento no estilo da Cerebras", mas o `docs/LEIA-ME.md` o chama de "o diário"; o cabeçalho (L3) é um parágrafo de ~1.400 caracteres parado em 22/10; os "Andamentos" estão em duas ordens (12/10, 13/10, 15/10 em ordem crescente; depois 26/10 até 14/10 em ordem decrescente); a proposta original (§0 a §11, L732–967) vem depois do diário; e a tabela de decisões e a lista de pendências estão no alto.
*Correção:* (a) `docs/11_DECISOES.md`: a tabela de decisões, uma linha por decisão (data, decisão, porquê, quem, substitui qual), viva; (b) `docs/11_PIVO_BASE_DE_CONHECIMENTO.md` continua como diário, título "11 — Diário do projeto", todos os "Andamentos" do mais novo para o mais antigo, sem reescrever nenhuma entrada; (c) a proposta de 11/10 (§0–11) vai para `historico/documentos/11_PROPOSTA_11-10.md`. O `CLAUDE.md` precisa ser avisado da mudança (o Claude Code acrescenta o Andamento). **G**

**M16. Cabeçalhos sem padrão.** Doc 11: "Data · Entrega · Situação · Plano B"; doc 12: "Data · Origem · Como usar"; doc 13: "Data · Entrega · Para que serve"; doc 14: "Data · Para que serve"; doc 15: "Data · Situação"; doc 16: "Data · Para"; doc 18: "Data · Ramo · Para que serve"; Guia: "data · para"; os LEIA-ME não têm data. Títulos: "13 — Onde estamos" (travessão) × "Guia do TCC 16" (sem número) × "Estudo 2: … (protocolo pré-registrado)".
*Correção:* um cabeçalho de três linhas em todos os `docs/`: **Tipo** (tutorial / guia prático / referência / explicação / estado / registro) · **Para quem** · **Para que serve**; **Criado** dd/mm · **Revisado** dd/mm · **Situação** (vivo / congelado em dd/mm / histórico). Nos LEIA-ME, só "Revisado em". **P** por documento

**M17. Duas cópias dos documentos (repositório e Projeto do Claude).** O `docs/LEIA-ME.md` (L3) diz que os docs estão no Projeto "TCC de Engenharia de Computação" (o Projeto se chama "TCC"); o PROTOCOLO é "20" no Projeto e não tem número no repositório; os docs 01–06 só existem no Projeto. Hoje o doc 13 está idêntico nas duas cópias, mas a sincronização é manual.
*Correção:* declarar o repositório como fonte da verdade e o Projeto como espelho; corrigir o nome do Projeto; no índice, dizer onde estão os 01–06. **P**

**M18. Pré-requisitos sem os modelos do estudo 2.** `COMO_EXECUTAR.md` §0 (L19–24) e §3 listam só `qwen2.5:3b` e `bge-m3` ("uns 12 GB livres"); o estudo 2 pede `llama3.1:8b` e `gemma2:9b` (no `CLAUDE.md`, item 6, e no PROTOCOLO), da ordem de 5 GB cada (conferir com `ollama list`).
*Correção:* uma linha na tabela §0: "só para o estudo 2: `llama3.1:8b` e `gemma2:9b` (~10 GB a mais)", com o link para o `experimento2/LEIA-ME.md`. **P**

**M19. Quatro tempos diferentes, sem dizer de quê.** "143 s por pergunta" (doc 13 L43; média das 7 chamadas da rodada, inclusive a sem base), "134 s" (artefato no experimento; doc 13 L50, `sistema/LEIA-ME.md` L262), "113 s" (artefato no sistema, com o curto-circuito), "~2 min" (chat). O leitor acha que são medições contraditórias.
*Correção:* na tabela "Nomes e números", uma linha por tempo, com a definição; nos documentos, sempre "143 s por pergunta (as 7 chamadas da rodada)", "134 s (o artefato, no experimento)"… **P**

### Baixa

**B1. `sistema/chat/LEIA-ME.md` L9–13** lista três variantes no seletor; são quatro (falta "Base com controles e papel do valor (experimental)"). **P**

**B2. `docs/Guia do TCC.pdf`** (13/10, "um retrato") ainda em `docs/`; e os dois PDFs têm espaço no nome, diferente de todos os outros arquivos. *Correção:* mover o de 13/10 para `historico/documentos/`; renomear o atual `GUIA_DO_TCC_16.pdf`. **P**

**B3. `docs/LEIA-ME.md` L18:** na coluna "Quem escreve" do Guia está "doc 13 (o detalhe do que falta)". *Correção:* "o chat do Claude"; o texto sobre o doc 13 vai para a coluna "O que é". **P**

**B4. Doc 16 L3 e L54 citam "o slide 17"**, de slides que não estão no repositório e que ainda vão mudar (doc 13 L89). *Correção:* citar pelo título ("o slide 'Demonstração: a Lastrea em uso'") e dizer onde estão os slides (o artifact "Defesa da Lastrea"). Acrescentar "reconferir as respostas no modo reprodução na véspera" com data. **P**

**B5. Doc 19 §5 (L75–84)** descreve um `ferramentas/lakehouse/exportar.py` que não existe (o feito é `lakehouse.py exportar`). É a proposta de antes da decisão. *Correção:* subtítulo "(proposta de 24/10; o que foi feito está na §7)". **P**

**B6. Doc 12** é hoje a fonte oficial dos números do piloto (nota 4), mas o cabeçalho diz "Notas para o texto final… atualizado em 19/10" e o mapa (nota 10) ainda fala da última página "com 92%" do limite de 15. *Correção:* uma linha no alto: "Congelado em 19/10. Continua valendo como fonte dos números do piloto (nota 4); o resto é registro." **P**

**B7. `CLAUDE.md` só com caminhos do Windows** (`experimento\`, `testes\verificar.py`). O Claude Code também roda em contêiner Linux (esta revisão rodou em Linux). *Correção:* uma linha: "No Linux ou no WSL, troque `\` por `/`; o `C:\venvs\tcc` só existe no Windows." **P**

**B8. Frases longas e jargão sem definição nos documentos de entrada.** Exemplos: README L3–6 (uma frase de 4 linhas para dizer o que é); doc 13 L61 (um item de ~150 palavras); o doc 11 L3 (um parágrafo de 1.400 caracteres). Termos usados sem definição no README e no COMO_EXECUTAR: medalhão, DSR, τ, *bootstrap*, CSP, OIDC, *time travel*, `MERGE`, SGS. *Correção:* frases de até 25 palavras nos documentos de entrada (a mesma meta do TCC 16); na primeira ocorrência, definir em meia linha ou ligar ao glossário (`tcc/fonte/glossario.txt` tem 87 termos; falta um link para ele nos documentos). **M**

**B9. Listas que deveriam ser tabelas.** Doc 13 §3 ("O que está pronto": 11 itens longos) → tabela "O quê | Situação | Onde | Data"; `CLAUDE.md` "Quem faz o quê" → se ficar, tabela "Tarefa | Comando | Depende de | Situação"; doc 14, os parágrafos dos lotes (M6). **P**

**B10. Fora do escopo, mas do mesmo tipo:** o comentário da L1 do `tcc/fonte/conteudo.txt` ("# Conteúdo do TCC 15") e o do `.gitignore` ("as cópias que valem ficam em tcc/: TCC_15.docx e .pdf"). Corrigir no próximo lote aprovado do texto (o `conteudo.txt` só muda por lote). **P**

---

## O `CLAUDE.md`, em particular

**O que está bom:** a abertura (o que o arquivo é e não é), as regras invioláveis com o porquê (protocolo, números, 25 páginas, segredos, "tudo ok"), a tabela "Onde mexer" e a divisão chat do Claude × Claude Code. É claro e verificável.

**O que corrigir:**
1. **Atual:** o item 6 de "Quem faz o quê" está vencido (A11); o item 4 não é tarefa; os itens 1–3 dependem da numeração do doc 11.
2. **Curto:** 103 linhas, das quais ~45 são uma lista de tarefas com estado. O estado muda toda semana e já tem dono (doc 13). Sugestão: 50 a 60 linhas, só invariantes, e um ponteiro para o doc 13 §4 e para o `experimento2/LEIA-ME.md`.
3. **Completo:** faltam três regras que os erros desta revisão pedem: (a) "Ao mudar a versão do TCC, a numeração de figuras ou tabelas ou o limite de páginas, atualize também o README §2, o `tcc/LEIA-ME.md`, o `tcc/fonte/LEIA-ME.md` e rode o `test_documentacao.py`"; (b) "Use os nomes do texto (V1–V3, C, P; com/sem resposta na base); B0…A3, C1–C3 e estrato A/C só ao citar código; tabela em `docs/NOMES_E_NUMEROS.md`"; (c) "O estado do projeto (pronto/falta) mora só no doc 13".
4. **Comandos:** acrescentar `--glossario` ao build e ao `medir` (M2); acrescentar a linha do Linux (B7).
5. A regra "Explique em português e em detalhe, linha a linha" é para as respostas ao Daniel; vale deixar explícito que **não** se aplica aos commits (que pedem mensagem curta) para não haver dúvida.

---

## Proposta de arquitetura da documentação

### Os quatro tipos (Diátaxis), mais dois que um TCC precisa

| Tipo | Pergunta do leitor | Documentos (proposta) |
|---|---|---|
| **Tutorial** (aprender fazendo, do zero) | "Como ponho isto de pé pela primeira vez?" | `COMO_EXECUTAR.md` §0–4 e §6; `estudo/EQUACOES.md` com os cadernos (tutorial de matemática) |
| **Guia prático** (uma tarefa, para quem já sabe o básico) | "Como faço X?" | `COMO_EXECUTAR.md` §5 (senha), `tcc/LEIA-ME.md` (gerar e entregar o texto), `experimento2/LEIA-ME.md` (novo: conferir, selar, rodar), `docs/16` (a demonstração), LEIA-MEs de `ferramentas/*` |
| **Referência** (consultar, sem ler tudo) | "O que é este arquivo, comando, número, sigla?" | `docs/NOMES_E_NUMEROS.md` (novo), `docs/MAPA_DO_TCC.md` (novo), `testes/LEIA-ME.md`, `sistema/LEIA-ME.md` §1–4, `tcc/fonte/LEIA-ME.md`, README §4–5 (o experimento congelado) |
| **Explicação** (entender o porquê) | "Por que é assim?" | `docs/GUIA_DO_TCC_16.md` (o TCC em uma página), README §2–3, docs 15, 17, 18, 19, `sistema/LEIA-ME.md` §7 |
| **Estado** (não é Diátaxis; um projeto com prazo precisa) | "O que está pronto, o que falta, quem faz?" | `docs/13_ONDE_ESTAMOS.md`, **só ele** |
| **Registro** (não muda) | "O que aconteceu e por quê?" | `docs/11` (diário e decisões), `docs/12`, `docs/14` depois da entrega, `experimento2/PROTOCOLO.md`, `historico/` |

### Caminhos de leitura, para o topo do README

| Leitor | Ordem |
|---|---|
| **Banca** (15 min) | 1. README, 5 linhas do que é · 2. `tcc/TCC_16_com_glossario.pdf` · 3. `docs/GUIA_DO_TCC_16.md` · 4. README §3 e §6 (como o congelamento é provado) · 5. `docs/NOMES_E_NUMEROS.md` |
| **Engenheiro novo** (1 h) | 1. README §1–3 · 2. `COMO_EXECUTAR.md` até `verificar.py` em "tudo ok" e `--reproducao --sem-chat` · 3. `sistema/LEIA-ME.md` · 4. `testes/LEIA-ME.md` · 5. `ferramentas/LEIA-ME.md` · 6. `CLAUDE.md` (as regras) |
| **Daniel** (revisar e defender) | 1. `docs/13_ONDE_ESTAMOS.md` (o que fazer agora) · 2. o Guia · 3. o TCC 16 com a ficha da banca · 4. `docs/DEFESA.md` (estudo, perguntas, demonstração) · 5. `estudo/` |

### Os documentos que devem existir, e o destino de cada um atual

| Documento | Papel | Destino |
|---|---|---|
| `README.md` | porta de entrada: o que é (5 linhas), caminhos de leitura por leitor, mapa das pastas, regras do repositório, o congelamento e o Git | **manter**, enxugar: a tabela §2 "seção do TCC → código" vai para `docs/MAPA_DO_TCC.md`; corrigir A3, A4, A5, M1 |
| `COMO_EXECUTAR.md` | tutorial do zero ao chat + guias de operação (senha, verificar, texto, lakehouse, R1/R2) + problemas comuns | **manter**; tirar o estudo 2 (→ `experimento2/LEIA-ME.md`); a tabela "comandos antigos" (§10, L243–254) → `historico/LEIA-ME.md` |
| `CLAUDE.md` | instruções do assistente: invariantes, onde mexer, comandos, ponteiros | **manter**, enxugar para ~60 linhas (seção acima) |
| `docs/LEIA-ME.md` | índice dos docs com tipo, para quem, situação (vivo/congelado/histórico) e dono | **manter**, refazer a tabela com essas colunas |
| `docs/13_ONDE_ESTAMOS.md` | **o único** documento de estado: pronto, falta, quem, quando, decisões pendentes, tarefas do Claude Code | **manter**; §1 vira 3 linhas e link para o Guia; §2 (números) → `NOMES_E_NUMEROS.md`; §5 (como revisar) → `tcc/LEIA-ME.md`; §6–7 → `docs/DEFESA.md` |
| `docs/GUIA_DO_TCC_16.md` (+ PDF) | explicação: o TCC em uma página, a arquitetura, uma pergunta, os resultados | **manter**; tirar §1, §6 (estado), §9 e §10, que viram links para o doc 13 e o `tcc/LEIA-ME.md`; documentar como gerar o PDF |
| `docs/NOMES_E_NUMEROS.md` (**novo**) | referência: siglas (A6), nomes texto ↔ código, os números-chave com a fonte de cada um (JSON, doc 12 nota 4) e os tempos definidos (M19) | **criar**, juntando README §4 "Nomes", `estudo/LEIA-ME.md` §3 e doc 13 §2; conferido pelo `test_documentacao.py` |
| `docs/MAPA_DO_TCC.md` (**novo**) | referência: cada seção, figura, tabela e quadro do TCC 16 → código, dados, caderno, painel | **criar**, a partir do README §2 corrigido (A4) |
| `docs/DEFESA.md` (**novo**, ou o doc 16 ampliado) | guia prático da defesa: roteiro de estudo, perguntas prováveis, demonstração | **fundir** doc 13 §6–7 + doc 16 (A7 corrigido) |
| `docs/11_...` | registro: diário (mais novo primeiro) | **dividir**: decisões → `docs/11_DECISOES.md` (vivo); proposta de 11/10 → `historico/documentos/` (M15) |
| `docs/12_NOTAS_PARA_O_TEXTO_FINAL.md` | registro + fonte dos números do piloto | **manter**, congelado, com a linha do B6 |
| `docs/14_FILA_DO_TEXTO.md` | estado do texto (a fila) até a entrega | **manter** até 17/11 com M6; depois → `historico/documentos/` |
| `docs/15`, `17`, `18`, `19` | explicação (usabilidade e governança; mercado; tese e fraquezas; lakehouse) | **manter**; corrigir M5, A8 (18 §8.6), B5; no 15, U1–U5 (A6) |
| `docs/16_ROTEIRO_DA_DEMONSTRACAO.md` | guia prático da demonstração | **fundir** em `DEFESA.md` (ou manter e corrigir A7, B4) |
| `docs/Guia do TCC.pdf` (13/10) | retrato | **aposentar** para `historico/documentos/` (B2) |
| `experimento2/PROTOCOLO.md` | registro pré-registrado | **não mexer** (só a §9, desvios) |
| `experimento2/LEIA-ME.md` (**novo**) | guia prático e estado do estudo 2: passos, dados, como conferir, selo, rodada | **criar** (A9, A10) |
| `tcc/LEIA-ME.md` | guia prático: gerar, revisar e entregar o texto | **reescrever** (A1), recebendo o "como revisar" do doc 13 §5 e do Guia §9 |
| `tcc/fonte/LEIA-ME.md` | referência dos scripts do texto | **manter**, corrigir A2 |
| `estudo/LEIA-ME.md` e `EQUACOES.md` | tutorial de matemática e índice dos cadernos | **manter**, corrigir M3, M4, M14; "Caderno 01–07" (A6) |
| `testes/LEIA-ME.md` | referência dos testes | **manter**, corrigir M13; acrescentar o `test_documentacao.py` |
| `sistema/LEIA-ME.md`, `sistema/chat/LEIA-ME.md` | referência e explicação do sistema | **manter**, corrigir M5 e B1 |
| `ferramentas/LEIA-ME.md` e os de `lakehouse/`, `recaptura/`, `selic/` | referência e guias de cada ferramenta | **manter**, corrigir M12 e M1 |
| `historico/LEIA-ME.md` | índice do que não se usa mais | **manter**; recebe a tabela de comandos antigos |

**Ordem sugerida** (do que mais rende para o Daniel antes de 17/11): A7 e A10 (defesa e credibilidade, minutos); A1–A4 e M2 (o texto e o README apontam a versão certa); A11 e A9 (CLAUDE.md e `experimento2/LEIA-ME.md`, antes da conferência); A5, A6 e o `NOMES_E_NUMEROS.md`; A8 e M6–M8 (estado num lugar só); M11 (o teste, para não voltar); o resto depois da entrega, inclusive M15.

---

## Não mexer

- **`experimento/` inteira**, inclusive o `experimento/README.md` (que ainda diz `codigo-base`) e o `resultados_piloto.json`: a correção de A5 e M1 é **explicar** fora da pasta, nunca editar dentro.
- `testes/congelamento.json`, `experimento2/congelamento.json`, `experimento2/congelamento_avaliar2.json` e `experimento2/avaliar2.py`.
- `experimento2/PROTOCOLO.md`, exceto a §9 (desvios). Os termos "estrato A/C", "H2" e "R1 a R3" dele ficam como estão; a tabela de nomes é que traduz. O estado dos passos sai do protocolo e vai para o `experimento2/LEIA-ME.md`.
- Os nomes no código congelado ou em uso: B0, G0, G1, A1, A3; as regras R1–R3 em `sistema/controles/papel.py` (congelado no estudo 2); `--estrato A|C`; as chaves de `resultados_teste.json` ("H2_consistencia", "estratos").
- **`historico/`** inteiro.
- As entradas "Andamento de …" já escritas no doc 11 e as decisões datadas dos docs 18 (§7–8) e 19 (§7): são o registro do dia. Mudar só a organização (M15) e marcas de estado, nunca o conteúdo de uma entrada.
- No doc 14, a seção "A versão entregue para revisão (23/10/2026)": os hashes do TCC 15 impresso.
- `tcc/TCC_15*.pdf/.docx` (a versão impressa) e o `tcc/fonte/conteudo.txt` (só por lote aprovado pelo Daniel; B10 entra no próximo lote).
- O README §6 (a prova do congelamento e o porquê da tag só no disco): está correto e é o que a banca precisa; só não duplicar em outros lugares.
