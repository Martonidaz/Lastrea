# 11 — Proposta: uma base de conhecimento no estilo da Cerebras, com controle de alucinação

**Data:** 11/10/2026, atualizado em 22/10 · **Entrega da documentação:** até 17/11/2026 · **Situação:** piloto rodado em 13/10 (portão 0 cumprido); protocolo ajustado em 14/10; gabarito completo conferido em 15/10 (106 perguntas); CPU fixada na requisição e TCC 14 entregue em 15/10; rodada completa, congelamento (tag `protocolo-congelado`) e teste em 15/10; TCC 14 preenchido em 16/10; extras (explorador, Neo4j e medição da GPU) em 16/10; plataforma de demonstração (chat com login e API sobre o código congelado) em 17/10; revisão 2 do texto e as ideias da Cerebras avaliadas em 17/10 (noite); revisão 3 (PO e computabilidade), o controle do papel do valor (TDD) e a divisão de trabalho com o Claude Code em 18/10; o nome **Lastrea**, o painel do administrador (só leitura) e o repositório no GitHub em 18/10 (noite); a prova do congelamento no Lastrea, a referência WANG corrigida, o fluxograma, o doc 13 e os slides em 19/10; o repositório reorganizado (pastas com nomes claros e um LEIA-ME em cada), o comando único, o "esqueci a senha", o painel do administrador completo, o guia de execução, as equações para lápis e papel e o TCC 15 em 22/10 · **Plano B:** o grafo de remissões (docs 07 a 10) fica arquivado, porque o critério do portão foi cumprido

---

## Decisões de 11/10 e onde estamos

| Decisão | Escolha |
|---|---|
| Caminho | base de conhecimento (este documento) |
| Corpus | tributação + operação, em 4 fontes públicas de 4 instituições (§ 6, opção 3) |
| Orientador | conhece só o TCC 7. Segundo o Daniel, não vetaria a mudança se a entrega cumprir todos os requisitos da documentação. O e-mail (§ 11, versão final enviada no chat) apresenta a mudança como evolução do TCC 7 |
| Glossário | completado: 26 termos novos, o RegTech preenchido e sugestões de troca de referência no fim. Nada do que o Daniel escreveu foi apagado |
| Entrega dos arquivos (16/10) | só os arquivos novos ou alterados em cada interação, gravados direto na pasta TCC quando o computador estiver ligado à conversa; nada de reenviar tudo |
| Plataforma (17/10) | demonstração na defesa: o TCC e as 15 páginas não mudam. O chat do usuário comum primeiro (Open WebUI com senha bcrypt, Google e Microsoft, falando com uma API sobre o código congelado); pacote novo `plataforma\` em módulos; Databricks e interface do administrador depois da defesa |
| Nomes das configurações (17/10) | no texto, pelo que cada uma usa: LLM, RAG, RAG+V, RAG+C e RAG+C+V (o artefato); no código congelado, nos resultados e nos cadernos, B0, G0, G1, A1 e A3. A tabela de correspondência está no README da raiz, seção 4 |
| Ideias da Cerebras (17/10) | nenhuma entra no experimento: o protocolo está congelado e o teste já foi usado. Viram hipóteses para depois da defesa, medidas num conjunto novo de perguntas (análise e ordem em "Andamento de 17/10 (noite)") |
| Limite de páginas (23/10) | **25**, do título às referências (dois professores); o glossário fica depois das referências, fora delas (24/10). Substitui as 15 páginas das decisões e entradas anteriores |
| Revisão de objetividade (23 e 24/10) | um professor apontou falta de objetividade; foco na **opção A**: qualidade de dados aplicada na entrega (pilar 7 no pilar 5). Feita no ramo `tcc16-objetividade` (TCC 16); o `main` fica igual ao TCC 15 impresso até a revisão dos orientadores voltar. Tese de trabalho no doc 18, seção 8.1 (o Daniel vai reescrever) |
| Estudo 2 (24/10) | **aprovado**: o papel do valor fora da amostra, ~120 perguntas novas, protocolo em `experimento2\PROTOCOLO.md`, congelado no `experimento2\congelamento.json` (commit `9b9e2d5`); gerador `llama3.1:8b`, 2º conferente `gemma2:9b`; no Windows, não no WSL |
| Segundo conferente (24/10) | um LLM de outra família, cego ao gabarito (o Claude escreveu as perguntas do estudo 1, então não é independente); nas 106 do estudo 1 e nas do estudo 2 |
| Lakehouse (24/10) | **L1** (tabelas Delta + DuckDB, `ferramentas\lakehouse\`), feito; L2 (Databricks Free Edition) e dbt × Lakeflow depois da entrega (doc 19) |
| Fontes e APIs (24/10) | as regras continuam vindo dos documentos; depois do estudo 2, **R1** (recaptura diária com SHA-256 e quarentena) e **R2** (a Selic do SGS numa tabela Delta, consultada sem LLM); R3 depois da entrega (doc 18, seção 8.7) |
| Ensino (23/10) | Cypher, revisão socrática e projeto de estudo ficam **por último**, com o TCC 100% construído e validado |
| Nome do sistema (18/10) | **Lastrea**, de *lastrear* (dar lastro): cada resposta entregue tem lastro numa fonte citada; sem lastro, "Não encontrei". Escolha do Daniel. Aparece na API, no topo do chat ("Lastrea (Open WebUI)"), no painel do administrador, nos READMEs e no `CLAUDE.md`. O título do TCC não muda |
| Repositório (18/10) | github.com/Martonidaz/Lastrea, privado, ramo `main`, começando do estado da pasta TCC em 18/10. A história anterior e a tag `protocolo-congelado` (commit `d14863c`) ficam no repositório Faculdade, e a tag só no disco: o GitHub recusa o histórico dela (19/10), e a prova do congelamento está em `testes\congelamento.json` (até 22/10, `extras\`), conferida pelo nível 0 do `testes\verificar.py`. A pasta oficial é `C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea`. Fora do Git: `.env`, `sistema\dados\`, `pacotes\`, os caches e a saída do build do texto |
| Organização da pasta TCC (17/10) | README na raiz com o mapa e `verificar.py`; documentos em `docs\`; pivôs e versões antigas em `arquivo\` (nada apagado). Substituída em 22/10 (a linha abaixo) |
| Organização do repositório (22/10) | cada pasta com um nome que diz o que ela é: `tcc\` (o texto), `experimento\` (era `codigo-base`; os bytes são os da tag), `sistema\` (era `plataforma`), `ferramentas\` (era `extras`), `estudo\` (só os cadernos e o `EQUACOES.md`), `testes\` (o `verificar.py` e todos os testes), `docs\` e `historico\` (era `arquivo`). Um `LEIA-ME.md` em cada pasta diz o que é cada arquivo, quem o chama e se deve ser rodado; o mapa e "como tudo se conecta" estão no `README.md`, e o passo a passo, no `COMO_EXECUTAR.md`. As entradas de antes de 22/10 usam os nomes antigos, como foram; a tabela de nomes e comandos antigos e novos está no `COMO_EXECUTAR.md`, seção 10 |
| Esqueci a senha e o painel (22/10) | quem esqueceu a senha do chat recebe do administrador uma senha provisória, pelo painel; o próprio administrador redefine a sua pelo terminal (`python -m sistema.acesso.senha`). O painel do administrador junta o sistema agora (o que está de pé, o fluxo de cada pergunta com os números, as consultas ao vivo, os usuários) com a base e o experimento (o explorador e a linhagem), numa página servida pela API, que sobe junto com o chat (`python -m sistema.iniciar`). Escolha do Daniel |

**Requisitos da documentação (formulário da banca).** Os critérios textuais são: relevância e atualidade do tema, coesão, objetivos, revisão bibliográfica, metodologia, resultados e discussão, conclusões, normas e referências. Nada no formulário impede trocar o artefato; o critério 3.2 (evolução do trabalho e qualidade das entregas) pesa a favor de manter o orientador informado. O limite de 15 páginas continua valendo.

**Fontes escolhidas** (o Daniel salva em `codigo-base\dados\landing\`):

| Fonte | Arquivo | Formato | Conector |
|---|---|---|---|
| Receita Federal, *Perguntas e Respostas IRPF 2026*, só o capítulo de aplicações financeiras (perguntas 704 a 745) | `pr-irpf-2026.pdf` | perguntas numeradas | `pdf_qa` |
| FGC, Regulamento (atualizado pela Res. CMN 5.279/2026) | `fgc-regulamento.pdf` | artigos | `pdf_artigos` |
| Tesouro Direto, Regras e Regulamento | `td-regras.htm` | página com 16 regras | `html` |
| B3, Tarifas do Tesouro Direto | `b3-tarifas-tesouro-direto.htm` | página com tabelas | `html` |

**Código:** `codigo-base\` (na pasta TCC). O autoteste termina em "tudo ok":
- os 3 conectores gravam no mesmo esquema;
- a quarentena pega a unidade curta e a regra duplicada entre fontes;
- a busca híbrida (BM25 + densa + RRF) e a expansão para a unidade vizinha funcionam;
- o laboratório confere, com 9 perguntas plantadas, que cada controle pega exatamente o que deve. A validação barra o valor sem âncora e a citação inexistente; a consistência barra a resposta ancorada, mas errada (o equivalente da armadilha do anexo no grafo). A calibração escolhe τ na validação.

**Próximos passos** (atualizados em 13/10):
1. ✅ o Daniel salvou as 4 fontes (11/10);
2. ✅ o Claude ajustou os conectores à estrutura real e definiu o filtro da Receita (12/10, abaixo);
3. ✅ perguntas candidatas + página de conferência (12/10, abaixo); o Daniel conferiu as 20 do piloto (13/10);
4. ✅ bronze → silver → gold no notebook (12/10);
5. ✅ piloto com as 20 perguntas conferidas (13/10, abaixo);
6. ✅ portão 0 cumprido em 13/10: o piloto rodou de ponta a ponta;
7. ✅ regra do juiz para o R$ e trava de CPU aplicadas (14/10, abaixo); as notas para o texto final estão no doc 12;
8. ✅ CPU fixada na própria requisição (`num_gpu = 0`, 15/10) e conferida com `ollama ps` (100% CPU);
9. ✅ o Daniel conferiu as 106 perguntas (15/10);
10. ✅ o Claude gravou o `perguntas.jsonl` completo e repetiu a checagem automática nos originais (`conferir.py`, 15/10, abaixo);
11. ✅ rodada completa: `dividir` → `responder` (3,45 h) → `calibrar` (τ = 0,4) → tag `protocolo-congelado` → teste uma vez (15/10);
12. ✅ TCC 14 entregue (15/10) e preenchido com o teste (16/10), em 15 páginas;
13. ✅ post da Cerebras conferido (16/10);
14. ✅ extras: explorador no estilo do BoscoGraph, linhagem no Neo4j e ferramenta de medição da GPU (16/10, abaixo);
15. ✅ o Daniel revisou o TCC 14 inteiro (17/10); a revisão 2 foi aplicada (17/10, noite, abaixo);
16. opcional: medir a GPU no notebook (~1 h com o controle na CPU) e carregar o grafo no Neo4j Desktop;
17. o orientador confirmar se os elementos pós-textuais (o glossário) contam nas 15 páginas;
18. ✅ (23/10) o TCC 15 impresso e entregue ao orientador e ao coorientador (commit `4a78c55`, hashes no doc 14); enquanto revisam, o texto fica parado e o que for achado entra na fila (`docs\14_FILA_DO_TEXTO.md`); a documentação é entregue até 17/11;
19. ✅ (19/10) apresentação: a 1ª versão dos slides, com notas do apresentador; falta o Daniel revisar e ensaiar (o explorador serve para a demonstração).
20. ✅ plataforma de demonstração: chat com login, API, equivalência com o experimento e teste de ponta a ponta com o Open WebUI (17/10, abaixo);
21. ✅ (18/10): a plataforma no Windows de ponta a ponta: pacotes, teste ok, chave, API em reprodução e o chat (Open WebUI 0.12.3 em 127.0.0.1:3000) respondendo com a fonte. Desde 22/10, um comando sobe tudo (`python -m sistema.iniciar`, com o Ollama ao vivo ou `--reproducao`); rodado no Windows na estrutura nova em 02/11 (os cinco passos de `executar\`, em `C:\Lastrea`, com o Ollama ao vivo: uma pergunta pelo chat, barrada pela V3, registrada no painel); falta, se quiser, o OAuth do Google e da Microsoft;
22. ✅ (22/10) o painel do administrador: o sistema agora, o fluxo de cada pergunta, as consultas, os usuários (com a senha provisória), a linhagem, as fontes, o passo a passo do experimento e o resultado, em `/admin` (`sistema\painel\`), com testes pela API e num navegador. Para depois da defesa: o grafo no painel, o login por Google ou Microsoft e as fontes pelo painel (`sistema\LEIA-ME.md`, seção 6);
23. começado (18/10): o controle do papel do valor (`sistema\controles\papel.py`, experimental); as outras ideias da Cerebras, na ordem do "Andamento de 17/10 (noite)", e a medição de todas num conjunto novo de perguntas, selado antes de rodar;
24. ✅ (19/10) a apresentação, no caminho crítico até a defesa: a 1ª versão dos slides está pronta (ver 19);
25. ✅ o nome do sistema (Lastrea) e o repositório privado no GitHub, com o primeiro commit (18/10, noite, abaixo); falta o Daniel corrigir o push do Faculdade e ligar a pasta TCC ao repositório (comandos na entrada de 19/10; a tag não sobe: fica só no disco);
26. ✅ (19/10) a prova do congelamento no Lastrea (nível 0 do `verificar.py`), a referência WANG et al. corrigida, o fluxograma e o doc 13 (Onde estamos);
27. ✅ (22/10) o repositório reorganizado, com um LEIA-ME por pasta, o `COMO_EXECUTAR.md`, o `requirements.txt` da raiz, o "esqueci a senha", o `estudo\EQUACOES.md` e o TCC 15 (abaixo);
28. o Daniel puxar a estrutura nova na pasta oficial e rodar `python -m sistema.iniciar` no Windows (os comandos da conversa de 22/10).
29. ✅ (23/10) a Lastrea em uso, mais perto da Cerebras: observabilidade (o tempo de cada etapa, o log de eventos, `/metrics`, os alertas), governança dos dados (a política como arquivo, a ficha das fontes, 9 verificações por camada, LGPD, auditoria), os 👍/👎 do chat ligados à consulta, a variante experimental do papel do valor e a avaliação pelas heurísticas de Nielsen (docs 15 e 16; abaixo);
30. opcional, o Daniel, antes da defesa: o teste de usabilidade com 3 a 5 colegas e o SUS (`docs\15_...`, seção 3), e ensaiar a demonstração (`docs\16_ROTEIRO_DA_DEMONSTRACAO.md`);
31. quando a revisão voltar: aplicar as correções do orientador sobre o TCC 16 (ramo `tcc16-objetividade`), conferindo as 25 páginas;
32. (24/10) a revisão de objetividade do texto, itens 8 a 26 do doc 14, frase a frase com a aprovação do Daniel;
33. (24/10) o estudo 2: tag `estudo2-congelado` no Windows, gerar, paráfrases, 2º conferente, conferência do Daniel, selo, rodada única, a 4.4;
34. ✅ (24/10) o L1: o lakehouse local, com 8 restrições em SQL e a Tabela 1 refeita;
35. (24/10) R1 e R2, depois do estudo 2;
36. (24/10) atualizar os slides com o estudo 2 e o L1;
37. (24/10) avisar o orientador do estudo 2 e das 25 páginas, e perguntar sobre apêndices e o título (doc 14).

---

## Andamento de 12/10

**Das fontes reais à silver.** Com os arquivos do Daniel, a silver tem **112 unidades**:

| Fonte | Encontradas | Aproveitadas | Unidades (com as partes) |
|---|---|---|---|
| Receita (RFB-IRPF) | 745 perguntas | 42 (704 a 745) | 53 |
| Tesouro Direto (TD) | 18 seções | 18 | 31 |
| FGC | 13 artigos | 13 | 23 |
| B3 (B3-TD) | 4 seções | 4 | 5 |

A gold deve publicar 110 e pôr 2 na quarentena: o Art. 11 do FGC (`revogada`) e a seção "Saiba mais" da B3 (`curta`).

**No notebook do Daniel (12/10, noite):** a bronze e a silver rodaram com os mesmos 4 arquivos e deram exatamente as mesmas 112 unidades, o que mostra que o pipeline se reproduz em outra máquina. O `gold` parou num bug do código: o Ollama guarda o modelo como `bge-m3:latest`, e a busca pelo nome exigia `bge-m3`. Corrigido (`nome_completo`), com teste. O caminho inteiro (gold → perguntar) foi conferido contra um Ollama simulado que devolve os nomes como o de verdade.

**O que mudou no código, e por quê:**

| Onde | Mudança | Por quê |
|---|---|---|
| Bronze, PDF | `--margem 120` separa as notas da margem esquerda do corpo | o FGC põe o título do capítulo ao lado do artigo, e o pdfplumber juntava as duas colunas na mesma linha |
| Bronze, manifesto | virou um registro: mudar o filtro, o nome ou a vigência acrescenta uma linha, e a silver usa a mais recente de cada fonte; o texto do arquivo é guardado uma vez só | corrigir um filtro sem apagar a bronze |
| Silver, FGC | o dispositivo revogado sai do texto e fica a marca `[revogado pela ...]`; o artigo inteiro revogado vai para a quarentena | a Res. CMN 5.279/2026 revogou o Art. 11 e o § 5º do Art. 2. O código antigo apagava só a nota "(Revogado...)" e servia a regra como se valesse |
| Silver, Receita | filtro pelo número da pergunta; título de seção em duas linhas vira um; o pontilhado das tabelas de exemplo some | o título "MERCADO À VISTA – CUSTO DE AÇÕES ... EM DIFERENTES / INSTITUIÇÕES" virava só "INSTITUIÇÕES" |
| Silver, HTML | os botões deixaram de ser ignorados; a trilha "Home > ..." e tudo o que vem antes do `<h1>` ficam de fora; a 1ª linha de uma tabela de `<td>` curtos vira cabeçalho; o parágrafo curto antes da tabela vira o nome de cada linha | no Tesouro, o título de cada regra é um botão de acordeão; a B3 usa `<td>` no cabeçalho, e "Tesouro Renda+" só aparecia antes da tabela |
| Silver, todas | a unidade com mais de 1.200 caracteres vira partes (`FGC:art2.1`, `art2.2`...), cortadas no fim de um bloco ou de uma frase, cada uma com o título e a seção da unidade | estrutura primeiro, tamanho depois, como a Cerebras faz |
| Busca | cabeçalho de contexto (fonte · seção) no texto indexado e no que o modelo lê; o contexto de cada pergunta tem teto de 6.000 caracteres | a parte 3 de um artigo não diz que é do FGC; o teto cabe no `num_ctx` de 4096 |
| Validação V3 | número por extenso vira algarismo ("três dias úteis" → 3), e "15 (quinze) dias" e "2º dia útil" são reconhecidos | as fontes escrevem prazos por extenso; sem isso, a V3 barraria respostas certas |

**Achados para o texto (qualidade de dados, seção de discussão):**
1. **A revogação é dado, não ruído.** Apagar a nota de revogação e manter o texto faz a base servir uma regra que não vale mais (o Art. 11 do FGC e o § 5º do Art. 2).
2. **A própria Receita se contradiz.** A pergunta 734 dá 20% para aplicações de 6 meses e 1 dia a 12 meses; a 736 (fundos de longo prazo) dá 22% para a mesma faixa. A lei (Lei 11.033/2004, art. 1º) diz 20%. A base herda o erro, e nenhum dos dois controles o pega: eles medem fidelidade à fonte, não a verdade. Esse ponto fica fora do gabarito e entra nas limitações.
3. **Fontes oficiais divergem na fronteira.** O Tesouro escreve "15% para aplicações com prazo acima de 721 dias"; a Receita, "acima de vinte e quatro meses" (720 dias). O gabarito evita perguntas exatamente na fronteira.
4. **Uma fonte cobre a outra.** A tabela de custódia do Educa+ e do RendA+ é imagem no site do Tesouro (o conector não lê imagem), mas está em texto na página da B3.
5. **A busca precisa das duas metades.** Com só o BM25, "A partir de que horas posso aplicar no Tesouro Direto?" não acha a regra do horário ("horas" × "9h30"); é o caso típico que a busca densa resolve. Vale medir no piloto com o recall@k de cada lista.

**Gabarito proposto: 106 perguntas, 78 do estrato A e 28 do estrato C.**
- Estrato A: em todas, o valor esperado foi conferido automaticamente na unidade de evidência, pela mesma normalização que a V3 usa. Tipos: booleano 24 (12 "sim" e 12 "não"), percentual 17, prazo 15, valor 10, número 7, horário 5.
- Estrato C: 28 perguntas do mesmo domínio cuja resposta a base não tem. Os termos de cada uma foram conferidos como ausentes da base. Várias são quase-acertos de propósito, por exemplo "Qual a taxa de custódia que a B3 cobra sobre ações?", quando a base só tem a custódia do Tesouro.
- A ordem foi pensada para o piloto: as 20 primeiras têm 15 do estrato A e 5 do C, todos os tipos e as 4 fontes.
- Conferência: página "Conferência do gabarito" (https://claude.ai/artifact/JyAHMH8BhEi4qXYr1irjd8). Cada decisão fica salva na página, e o Claude lê as decisões direto de lá para gravar o `perguntas.jsonl` só com as conferidas.
- A proposta original fica registrada em `codigo-base\dados\laboratorio\perguntas_candidatas.jsonl`.

---

## Andamento de 13/10: o piloto

**Portão 0 cumprido.** O critério era o piloto rodar de ponta a ponta, e ele rodou: 20 perguntas (15 do estrato A, 5 do C), 140 chamadas e nenhuma falha técnica, em 45 min no notebook. O gabarito das 20 foi conferido pelo Daniel no documento original. Uma checagem automática, feita direto nos arquivos da landing e sem passar pela base, achou o valor das 10 perguntas de valor nas 14 evidências.

| Config. | Entregues | Acertos | Risco | Revocação | Respondeu o que a base não tem (de 5) |
|---|---|---|---|---|---|
| B0, modelo sem a base | 6 | 0 | 1,00 | 0,00 | 4 |
| G0, base sem controle | 16 | 8 | 0,50 | 0,53 | 4 |
| G1, + validação | 11 | 6 | 0,45 | 0,40 | 2 |
| A1, + consistência (τ = 0,6) | 15 | 7 | 0,53 | 0,47 | 4 |
| A3, o artefato | 10 | 5 | 0,50 | 0,33 | 2 |

- **H1** (risco de A3 < G0): Δ = 0,00, IC 95% de −0,21 a 0,20. Não rejeitada.
- **H2** (a consistência separa certas de erradas): G = −0,28, IC 95% de −0,71 a 0,00. O sinal saiu ao contrário.
- **Valor da base** (G0 − B0): +0,50 de precisão, IC 95% de 0,26 a 0,75 (p < 0,001). É o único efeito claro do piloto.
- **Busca:** recall@5 de 1,00 no BM25, 0,93 na densa e 0,93 na híbrida. A única perda (p014) foi da híbrida: a pergunta 707 ficou em 1º no BM25, em 17º na densa e em 7º na fusão. Isso relativiza o achado 5 de 12/10. Fica para medir na validação e no teste, sem mudar a busca agora.

**Diagnóstico pergunta a pergunta** (vai para a discussão):

| Perguntas | O que aconteceu | s | Barrada por |
|---|---|---|---|
| p001, p009, p016, p019, p020 | certas, com a citação certa | 0,8 a 1,0 | ninguém |
| p002 | certa (22,5%), mas 3 das 5 amostras deram 17,5%, a linha vizinha da tabela de IR | 0,4 | consistência |
| p004, p008 | certas, mas citaram o trecho errado (T2 em vez de T1) | 1,0 | validação (V3) |
| p005 | valor certo sem "R$" ("1.000.000,00") | 1,0 | validação (V1); o juiz contou erro |
| p006 | "sim" em vez de "não": o trecho da Receita começa com "Sim." (responde à pergunta original, sobre perdas em geral) e a exceção do *day trade* vem depois | 1,0 | ninguém |
| p010 | "9h30" em vez de "5h": pegou o fim do intervalo "das 5h às 9h30" | 1,0 | ninguém |
| p012, p013, p017 | abstenção com a resposta no 1º trecho; na p013, o trecho começa com "Não." | 1,0 | perda de cobertura |
| p014 | a busca deixou a pergunta 707 de fora, e o modelo respondeu "sim" com outro trecho | 1,0 | ninguém |
| p003, p018 (C) | respondeu com um valor de outro assunto que estava no contexto: 17,5% da tabela do Tesouro e 9h30 do horário do Tesouro | 1,0 | ninguém, porque o valor está no trecho citado |
| p007, p011 (C) | o mesmo: R$ 250 mil do FGC para o FGCoop e 17,5% para imóvel | 0,6 e 1,0 | validação (V1 e V3) |
| p015 (C) | abstenção (o certo) | 1,0 | — |

**O que isso diz:**
1. **A base funciona como fonte.** Sem ela, o modelo não acerta nenhuma; com ela, acerta 8 de 15.
2. **O elo fraco é o modelo de 3B.** Em 14 perguntas ele tinha o trecho certo no contexto: acertou 8, errou 3 e se absteve em 3.
3. **Os erros são confiantes.** Em 7 dos 8 erros entregues, as 5 amostras concordaram (s = 1,0). O valor errado está no contexto, e o modelo o escolhe toda vez. É o limite previsto por Farquhar et al. (2024): a entropia semântica pega a confabulação, o erro que muda de amostra para amostra, e não o erro sistemático. Aqui o erro sistemático é induzido pelo contexto. As únicas respostas com s < 1 entre as validadas eram certas (p002, p019), por isso G < 0.
4. **A validação ajuda no estrato C e atrapalha no A.** Das 4 alucinações em perguntas sem resposta, barrou 2. No estrato A, barrou 2 respostas certas por citação errada e 1 por formato. A V3 não pega o valor que está no trecho mas responde a outra coisa (p003, p010, p018).
5. **Para o texto:** reportar o risco também por estrato (benefício no C, custo no A), porque o risco agregado depende da proporção A:C escolhida no gabarito.

**Propostas antes da rodada completa** (decisão do Daniel):
1. **Regra do juiz para o R$:** numa pergunta de valor, um número sem "R$" conta como reais, só no juiz. A V1 da base continua exigindo o R$: o juiz mede se o valor está certo, e a V1 decide se o formato é confiável. No piloto, o G0 passa a 9 acertos (precisão 0,56; revocação 0,60) e o H1 a Δ = −0,06. A correção piora o artefato em relação ao G0, o que afasta a suspeita de ajuste a favor da hipótese.
2. **Nada mais muda:** modelo, instrução (prompt_sha `8eb10e33893d`), busca e τ ficam como estão. Mudar a instrução ou a busca olhando 20 perguntas seria ajustar ao piloto. O τ é calibrado na validação, como previsto, e as 20 do piloto vão para a validação, nunca para o teste.
3. **Processador fixo em CPU:** decidido em 13/10 (ver "GPU", abaixo).
4. **Já feito:** o eixo x da figura risco–cobertura dizia "arestas candidatas", resto do grafo. Agora diz "respostas validadas" (`grafico.py`).

**Tempos medidos no piloto** (substituem as estimativas do § 7):

| Chamada | Tempo médio | Do quê |
|---|---|---|
| gulosa | 92 s | 83,5 s lendo ~1.900 *tokens* (~23 *tokens*/s) + 5,8 s gerando ~30 *tokens* (~5 *tokens*/s) |
| cada amostra | 8,1 s | a leitura é reaproveitada (0,2 s) |
| B0 | 7,6 s | contexto curto |
| **por pergunta** | **140 s** | 60% do tempo é a leitura do contexto na gulosa |

As 86 que faltam levam ~3,4 h.

**GPU (GeForce 940MX, 2 GB).**
- **É possível?** Sim. O Ollama aceita placas NVIDIA a partir da *compute capability* 5.0 (a 940MX é Maxwell, 5.0); as de 5.0 a 6.2 pedem driver 570 ou mais novo. No Windows, a série R580 é a última com suporte a Maxwell (só correções de segurança até 2028).
- **Como seria?** Com 2 GB, o modelo (~1,9 GB, mais o contexto) não cabe inteiro, e o Ollama divide sozinho as camadas entre a GPU e a CPU.
- **Quanto ganha?** Pelas contas da nota 1 do doc 12 (Lei de Amdahl com as medições do piloto, `codigo-base\tempos.py`): ~1,4 vez com a memória DDR3, de 3,35 h para ~2,3 h nas 86. A leitura do contexto é conta de matriz × matriz e ganha com os núcleos da GPU. A geração lê o modelo inteiro a cada *token* e depende da velocidade da memória, e a da 940MX costuma ser lenta.
- **Decisão (13/10): só CPU.** Confirmado no notebook: o `ollama ps` mostra PROCESSOR = 100% CPU, e o `nvidia-smi` não existe (não há driver da NVIDIA). Trocar o processador no meio mudaria a ordem das somas em ponto flutuante e, com ela, algumas respostas, além de separar a calibração do τ (validação, em CPU) do teste. Para fixar contra uma instalação futura do driver: `$env:CUDA_VISIBLE_DEVICES="-1"` antes de `ollama serve`, conferindo com `ollama ps`. Justificativa completa, com fórmulas e referências da Elsevier, na nota 1 do doc 12.

---

## Andamento de 15/10: gabarito completo

- **Conferência concluída:** as 106 perguntas foram aprovadas (78 do estrato A, 28 do C), nenhuma corrigida ou descartada. O `perguntas.jsonl` completo está na pasta (`sha256` começando em `69998be340d4`); as 20 do piloto ficaram idênticas, e as do C ganharam o campo `termos`.
- **`conferir.py`:** a busca nos 4 originais que o Daniel sugeriu, agora como ferramenta e como segunda checagem do gabarito, independente da base.
  - `python conferir.py buscar PGBL "regime regressivo"` mostra onde cada termo aparece, separando o recorte da base (■) do resto (□);
  - `python conferir.py gabarito` confere tudo de uma vez.
- **Resultado da checagem automática:** valor achado no original nas 54 perguntas de valor do estrato A; as 24 de sim/não ficam com o juízo humano; termos ausentes do recorte nas 28 do C. Concordância total com a conferência humana nas 82 checáveis.
- **Dois achados para o texto** (doc 12):
  - em 9 perguntas do C, o assunto existe nos originais fora do recorte (PGBL nas perguntas 187 e 286 da Receita, por exemplo), e o certo continua sendo a abstenção (nota 3.8);
  - a p025 depende de uma remissão (Art. 2º, § 12 → Art. 9º, § 2º), o fenômeno do grafo de remissões (nota 5.8).
- **Divisão esperada:** validação com 32 perguntas (as 20 do piloto + 12 sorteadas; 24 do A e 8 do C) e teste com 74 (54 do A e 20 do C). O `dividir` deve mostrar o *hash* do teste começando em `1dd3681b6c9c`: é a conferência de que o sorteio se reproduziu.

---

## Andamento de 29/12 (Claude): as versões anteriores, a licença e os prazos das fontes

- **Histórico e licença.** Os repositórios `multi-agent-rag-builder`, `tcc-rag-multiagente` e `TCC` foram unidos ao histórico, sem mudar arquivos (`academic/history/README.md`, seção 0). O código passa a AGPL-3.0; o texto, a CC BY-NC-ND 4.0.
- **Prazos das fontes.** FGC, TD e B3-TD vencem a revisão em 09/01/2027, e o painel avisa desde 25/12. O `test_panel_browser.py` usava a data do computador e falhou por isso; agora a data é fixa. Os prazos têm teste próprio, o `test_source_review.py`.
- **Defeito achado ao simular as fontes vencidas:** no celular (375 px), o endereço da fonte no alerta fazia a página rolar de lado. Corrigido no `panel.css`; o `test_flow_3d.py` roda sempre com as fontes vencidas.
- **pip-audit.** O CVE-2026-137940 (pillow) não tem versão corrigida. A exceção vale só enquanto o código não usar o `ImageMath`, e a rotina confere isso.
- **Resultado:** `python tests/verify.py` em Linux, com o navegador: 86 passaram, 5 pulados, "tudo ok".
- **Falta o Daniel (até 09/01):** conferir a vigência de FGC, TD e B3-TD nos sites. A recaptura diária não serve de prova para todas: em 29/12, TD e RFB-IRPF não foram baixadas, e a B3-TD mudou sem alterar nenhuma unidade.

## Andamento de 29/11, noite (chat do Claude): os materiais da defesa e os slides revisados

**O que entrou:** a pasta `academic/defesa/`, com os slides revisados (`slides_defesa_v2.pptx`, 26 + 2 de apoio), o documento de estudo das rodadas de perguntas e respostas, o repositório consolidado na analogia da oficina e as anotações de apoio sobre a validação. Nada de código, dos dados ou do texto do TCC mudou.

**Achados registrados para a banca (detalhes no `repositorio_consolidado.pdf`):** a errata conta **dois** portões da entrega (V, com três regras, e C); o gabarito pode ter um erro na p025 (doc 39); a tag `protocolo-congelado` não está neste repositório, e a prova aqui é o SHA-256 do `tests/freeze.json`; o slide 6 da versão 1 citava Vaswani et al. (2017), que não está no TCC 24 (corrigido na versão 2); a branch do Dependabot que sobe o DuckDB para a 2.x não deve entrar (o bloqueio da DLL de 22/11).

**Conferido no código:** a validação é a função congelada `validar`, com expressões regulares e a forma canônica dos valores ("vinte por cento" e "20%" viram `pct:20`; "um quinto" falha na V1); o tipo pedido vem da pergunta (`serving/answer/requested_type.py`), e a resposta tem no máximo 60 caracteres pelo esquema JSON enviado ao Ollama.

## Andamento de 29/11 (Claude Code): o ensaio final, o curioso que clica em tudo e a CPU do Ollama

Pedido do Daniel, na véspera da defesa: testar como um usuário (e como um curioso que clica em tudo), corrigindo só
defeito, com teste antes. Feito no notebook, das 19h20 às 23h; o Daniel rodou os comandos no PowerShell e o Claude
Code conferiu as saídas, leu o código e usou o painel pelo navegador do app do Claude.
- **Unitários e de integração** (`tcc18-plataforma`, Ollama desligado): o verify deu "tudo ok" (82 passaram, 5
  pulados, 7 min 58 s), com o `PYTEST_DEBUG_TEMPROOT` em `C:\Lastrea\pytest-tmp`.
- **Fumaça com o modelo de verdade:** o Ollama 0.40.6 subiu em 1 min 39 s; os digests do qwen2.5:3b (`357c53fb659c`)
  e do bge-m3 (`790764642607`) são os do experimento; a p076 foi barrada pela V3, como no gravado, em 90,3 s.
- **Roteiro no `apresentacao`** (`python -m lastrea`): as 13 partes sem erro no console (52 pedidos, todos 200). Pela
  aba Serviços, o Ollama ficou no ar em 10,5 s e o chat em cerca de 74 s; o modo execução entrou em 2 s e o
  demonstração em 1,5 s. No modo demonstração: "Taxa de custódia" 0,20% (B3-TD:s02), entregue; "Juros semestrais",
  barrada pela consistência; "Cooperativas de crédito", barrada pela V1. No modo execução: "Taxa de custódia" 0,20%,
  entregue, com a consistência em 5 de 5, em cerca de 2 min. Também: a Linhagem (Expandir e Recolher tudo, o cartão
  das 10 peças, o Analytics com "não foram medidas" no modo demonstração, o Ao vivo com a consulta em andamento), o
  tema claro, o celular (390 px, sem rolagem lateral nas 13 partes nem na Linhagem) e o teclado (14 de 14 Tabs com o
  foco visível).
- **As combinações** (o curioso): 169 de 169 passagens entre as 13 partes e 10 de 10 sub-abas lembradas; 4 filtros de
  domínio; 48 de 48 filtros das Consultas, coerentes; 742 cenas da Linhagem (106 perguntas × 7 variantes) sem erro;
  126 perguntas pelo chat (7 variantes × 18 perguntas: as 4 sugestões, 3 digitadas da base e 11 de outros assuntos,
  com injeção, HTML e um texto de 10 mil caracteres), todas 200 e com a recusa certa; 8 consultas no console SQL. O
  HTML de uma pergunta e de uma consulta SQL saiu como texto. A URL copiada para uma aba nova não dá acesso: a sessão
  fica no `sessionStorage` e vai no cabeçalho; sem ela, 401.
- **Um defeito, corrigido com teste antes** (`tests/test_analytics.py`, commit `03241f9`; no `apresentacao`,
  `4ebe25f`): no modo execução, o Analytics mostrava a CPU e a memória do Ollama quase zeradas (0% a 2%, 52 MB numa
  resposta de 90 s). No Ollama 0.40.6 do Windows o modelo roda num filho chamado `llama-server.exe` (2.329 MB), e o
  `medir_ollama()` só aceitava nomes que começam com "ollama". Agora entram os processos "ollama" e todos os filhos
  deles, cada um uma vez só (opção 2 do Daniel). O teste falhou com 82 MB e passa com 2.411 MB; o verify, de novo,
  "tudo ok" (82 passaram, 5 pulados, 6 min 40 s).
- **Dois alarmes falsos, sem mudança no código:** (1) na Linhagem, a RAG+C+V+P e o automático pareciam "barrados" em
  todas as perguntas; era o teste escolhendo por JavaScript opções que a página já desabilita ("sem dados do
  experimento"), e um link com elas volta para a RAG+C+V; (2) a dica do topo que não fechava era o foco do teclado
  do próprio teste.
- **O que pede atenção na defesa:** a variante escolhida no chat continua nas conversas novas (voltar para "Lastrea
  (automático)" depois de mostrar outra); no modo demonstração, uma pergunta fora das 106, ou o "Adicionar detalhes"
  do Open WebUI, responde que não há resposta gravada; o primeiro verify depois de fechar a API pode falhar no
  `test_panel_browser` se o chat ainda estiver fechando (a porta 3000 ocupada): esperar e rodar de novo.
- **Para o Daniel decidir (depois da defesa):** a lista do que incomoda um usuário e das melhorias de QA e de
  desenvolvimento, com a causa e a correção de cada uma, está no documento entregue no chat nesta data; o Início
  conta as consultas sem o automático (32 contra 44 na lista), sem dizer isso na tela.

## Andamento de 28/11 (Claude Code): a revisão geral e os testes para a defesa

Pedido do Daniel: revisar o código e testar tudo como um usuário, corrigindo o que precisar.
- **Unitários e de integração:** o verify deu "tudo ok" (82 passaram, 5 pulados, 6 min 17 s, com o Ollama desligado).
- **Fumaça com o modelo de verdade** (`python -m lastrea.operations.smoke`, 16h27 às 16h29): os pesos do qwen2.5:3b
  (`357c53fb659c`) e do bge-m3 (`790764642607`) são os do experimento. A p076 foi barrada pela V3, como no experimento,
  em 92,6 s.
- **Roteiro de usuário no navegador**, com a API subida como no `start.py`: as 13 partes do painel abriram sem erro no
  console nem no servidor. Pela aba Serviços, o Ollama ficou no ar em 109 s, o chat em 61 s, e o modo execução entrou
  em 13 s. Também funcionaram a página de entrada do chat ("Lastrea (Open WebUI)"), a Linhagem (Expandir tudo com 20
  peças, o cartão abrindo e fechando, o Analytics, o Ao vivo e o tema claro), o celular (390 px) sem rolagem lateral e
  o teclado (8 de 8 Tabs com o foco visível).
- **Um defeito, corrigido com teste antes** (`tests/test_analytics.py`): no modo demonstração, com o Ollama aberto,
  o Analytics mostrava a CPU e a memória do Ollama parado (por exemplo, "147 MB") em respostas que vieram gravadas.
  Agora a API não mede nada no modo demonstração, e o painel diz "não foram medidas", como deve. Isso também tira do
  `test_flow_3d` a dependência do Ollama desligado.
- **Para o Daniel decidir:** o console SQL mostra a tabela `lab_gulosa`. É o nome técnico de uma tabela Delta, mas
  a palavra "gulosa" não devia aparecer no painel. Renomear muda o lakehouse e os testes; ficou como está.

## Andamento de 27/11 (Claude Code): a atualização, os arquivos do Mistral, o chat bloqueado de novo e o ensaio

Feito no notebook do Daniel, pelo doc 40, com o horário de Brasília.

**A atualização.** `python -m lastrea atualizar` trouxe os 6 commits do GitHub (a correção do `rede.py` e o
`CLAUDE.md` da raiz). O primeiro verify parou antes dos testes: a pasta temporária do pytest
(`%LOCALAPPDATA%\Temp\pytest-of-zakin`, criada em 24/11 à 1h11) recusa até o próprio usuário ("Acesso negado"). Não
é do código: com `PYTEST_DEBUG_TEMPROOT` apontando outra pasta, o verify deu **"tudo ok"** (82 passaram, 5 pulados,
6 min 54 s), com o `test_panel_browser` passando. A pasta é para o Daniel apagar num PowerShell como administrador.

**Os arquivos do Mistral (estudo 1).** Conferidos sem alterar: 78 perguntas, 61 concordam (78,2%), como na entrada
de 26/11. Commit `e4bce9a`, só os dois (`segundo_estudo1_mistral-7b.jsonl` e o diário); os `.docx` de
`academic/text/` e o `gerar.diario.jsonl` ficaram fora.

**O chat bloqueado de novo (WinError 4551).** No ensaio, às 17h32, "Ligar o chat" falhou: o Controle Inteligente de
Aplicativos do Windows 11 bloqueou o `venv\Scripts\python.exe` do ambiente do chat (eventos 3033 e 3077 do Code
Integrity). É o lançador de 46 KB, sem assinatura, que substituiu o atalho `open-webui.exe` em 21/11 (entrada de
21/11, 23h15). O Python de verdade do ambiente (o `home` do `pyvenv.cfg`, do uv) abre. A correção, opção 1 do
Daniel, commit `1d04217`: `open_webui.abrir()` abre por esse Python com a variável `__PYVENV_LAUNCHER__`, que é o
que o lançador faz por dentro; o teste está no `tests/test_system.py`. Verify em "tudo ok" (82 passaram, 5
pulados, 5 min 55 s). Achado no caminho: o `test_flow_3d` falha com o Ollama ligado (ele mede a CPU e a memória do
Ollama de verdade); com o Ollama desligado, passa. O verify, então, roda com o Ollama desligado, como diz o
cabeçalho do teste.

**O ensaio (27/11, à noite; o doc 40 previa 26/11).** Portas 8000 e 3000 livres, sem Docker.
- 17h48: o Ollama ligou e respondeu em 9 s (na primeira vez do dia, às 17h16, levou cerca de 1 min 30 s).
- 17h49: `python -m lastrea` subiu a API em menos de 20 s, no modo demonstração.
- 18h02: "Ligar o chat"; o Open WebUI começou a subir às 18h03 (cerca de 1 min 47 s depois do clique).
- 18h03: modo execução. A "Taxa de custódia" respondeu **0,20%**, fonte **B3-TD:s02**, entregue, com a validação
  aprovada e a consistência em 5 de 5; **6 chamadas ao modelo, 125 s** (consulta 3).
- 18h07: modo demonstração. Pelas sugestões: "Juros semestrais", barrada pela consistência (0,12 s); "Taxa de
  custódia", 0,20% com B3-TD:s02, entregue (0,07 s); "Cooperativas de crédito", não entregue, motivo
  `validacao:formato` (0,02 s).
- Nenhum erro depois da correção. O que demorou: a resposta no modo execução (125 s) e a subida do chat.

**Expandir e recolher as peças da Linhagem (pedido do Daniel, opção 2).** Exceção à regra de nada novo até a defesa,
decidida pelo Daniel às 18h25. Na cena da Linhagem, clicar de novo na peça escolhida recolhe as peças de dentro e
fecha o cartão (antes, só o Esc ou o botão do cartão fechavam). Um botão novo, "Expandir tudo", ao lado do + e do −,
abre as peças de dentro de todos os grupos de uma vez (API, Busca, Validação, Consistência e Base de dados) e vira
"Recolher tudo". O teste está no `tests/test_flow_3d.py`; os dois testes do navegador passaram.

**O tema claro (pedido do Daniel, 27/11, 21h).** Outra exceção pedida por ele. Um botão "Tema claro" no topo do
painel e da Linhagem troca as cores; a escolha fica guardada no navegador (`tema.js`), e o escuro continua o padrão.
As cores claras estão no `panel.css` e no `flow_3d.css`, em `:root[data-tema="claro"]`, e cada cor de texto tem pelo
menos 4,5:1 com cada fundo (a mesma conta da WCAG do `tests/test_panel_browser.py`, que agora confere os dois
temas). A cena 3D redesenha os blocos com as cores novas. O chat (Open WebUI) tem o tema dele, escolhido nas
configurações de cada conta.

**Para o Daniel decidir:** apagar a pasta `pytest-of-zakin`; na apresentação, ligar o chat e o Ollama alguns minutos
antes e, se for mostrar o modo execução, avisar que a resposta leva cerca de 2 minutos; o pull request do
`tcc18-plataforma` para o `main`.

## Andamento de 26/11 (chat do Claude): o Docker no notebook, a Rodada do Mistral e o Chromium do Windows

**O Docker no notebook do Daniel (24/11).** `python -m lastrea docker` subiu tudo às 1h46, 27 minutos depois de
começar, quase todos baixando as imagens (o Open WebUI, 1,6 GB; o Ollama 0.40.6, 3,8 GB) e construindo a da Lastrea.
A `/saude` respondeu no modo demonstração, com as 110 unidades e o Ollama do contêiner enxergando o qwen2.5:3b e o
bge-m3 vindos da pasta de modelos do Windows (nada baixado: os mesmos pesos). O chat pediu login, ou seja, usou a pasta
de dados de sempre e a conta de administrador continuou. Pela sugestão "Taxa de custódia", a resposta foi 0,20% ao
ano, com a fonte "Tarifas do Tesouro Direto (B3), Taxa de custódia (B3-TD:s02)", conferida pela validação e pela
consistência (5 de 5). Uma pergunta escrita de outro jeito voltou "sem resposta gravada", como o modo demonstração
promete. Próximas subidas não foram medidas.

**A Rodada do estudo 1 com o Mistral (24/11, no Docker).** Iniciada à 1h55 pelo painel (Operação › Rodadas), retomou
das 25 respostas do diário e terminou às 4h44, na primeira passada, sem erro: **concordância de 61 de 78 (78,2%)**;
as 17 divergências, para o Daniel decidir no original: p004, p014, p019, p025, p032, p035, p040, p047, p048, p054,
p061, p069, p081, p084, p088, p091 e p104. A primeira chamada ao modelo levou uns 30 minutos, porque o Ollama do
contêiner carregou os 4 GB do mistral:7b pela pasta do Windows; depois, cerca de 3 minutos por pergunta. Os arquivos
(`academic/research/study3/segundo_estudo1_mistral-7b.jsonl` e o diário) estão no notebook, sem commit: o commit é do
Daniel. Lição para a demonstração: no Windows, o caminho nativo (`python -m lastrea`) é o rápido.

**O material para decidir as 17 divergências (doc 39).** Cada uma com a pergunta, o gabarito, a resposta do Mistral
e o trecho da base, e uma proposta de leitura: 7 dão o mesmo valor em outra forma (sem a unidade ou por extenso), 10
são erros do Mistral que o trecho confirma, e uma, a p025, levanta dúvida sobre o próprio gabarito (os três dias
úteis vêm do artigo do DPGE, a garantia especial, e a pergunta é sobre a garantia ordinária). A decisão é do Daniel.

**O Chromium do Windows no CI (26/11).** Depois da opção 1, o verify do Windows continuou vermelho, e eu não tinha
conferido: ao tirar a instalação do Chromium daquele job, supus que só os dois testes do navegador o usavam, mas o
`test_sharing` também abre o navegador (e passava no Windows). Falhou três vezes por "Executable doesn't exist". A
instalação voltou, e o `test_ci` agora deriva a regra do código: qualquer teste fora do job navegador que usa o
Playwright obriga o Windows a instalar o Chromium.

## Andamento de 24/11, 1h (chat do Claude): o navegador em Linux no CI

O Daniel escolheu a opção 1 (doc 38, seção 9): os dois testes do navegador rodam num job próprio em Linux
(`navegador`), e o Windows do GitHub roda o resto. Motivo: no Windows do GitHub esses dois testes falhavam a cada
execução num ponto novo, por tempo (cinco corrigidos em 23/11), enquanto no Linux passam sempre. O navegador no Windows
é conferido pelo verify do notebook. Também: o Daniel decidiu ficar no GitHub gratuito (1h39), então a proteção do
`main` fica desligada no Terraform; a Rodada do estudo 1 com o Mistral fica para 24/11, 14h.

## Andamento de 23/11, 20h30 (chat do Claude): o DataOps, etapas E3 a E9 (doc 38)

O pedido de antes ("Execute tudo o que não precisar de minha aprovação"): as etapas que faltavam, cada uma com o teste
escrito antes, o `verify` em "tudo ok" e o push no `tcc18-plataforma`. Nada foi para o `main`.

**E3, as Rodadas** (`e4c5f3f`). Operação › Rodadas: uma etapa de estudo (o estudo 1 com outro modelo, as do estudo 3,
a recaptura, a Selic) começa no painel e vai até o fim num processo separado, com o Ollama ligado, os modelos baixados,
o notebook acordado e a repetição do que "fica para a próxima execução". Uma de cada vez; o cancelar fecha tudo.

**E4, `python -m lastrea atualizar`** (`6a63e71`): o `git pull`, a instalação (só se as dependências mudaram) e o
`verify`, parando antes se houver mudança local não salva.

**E5, o pytest** (`69713ea`). O `verify.py` chama o pytest e continua terminando em "tudo ok"; os testes antigos
(scripts) viram itens do pytest pelo `conftest.py`, e os novos são funções `def test_`. Numa falha, o relatório separa o
stdout do stderr: foi o que mostrou a causa verdadeira das falhas no Windows do GitHub, antes escondida pelo erro do
servidor ao fechar.

**E6, o Docker** (`39a2775`). `python -m lastrea docker` sobe quatro contêineres (o `compose.yaml`): o Ollama 0.40.6
(a versão que o estudo 2 registrou), um que baixa só o modelo que falta, a API e o painel com o mesmo comando do
`python -m lastrea` (na rede do Ollama, por causa do `localhost` do código congelado) e o chat (Open WebUI 0.12.3).
Usa os modelos do Ollama do Windows (os mesmos *digests*) e a pasta do chat de hoje (a conta continua); portas só em
127.0.0.1; a API aceita o nome `lastrea` sem abrir mão da defesa contra DNS rebinding (`LASTREA_HOSTS`). Enquanto o
comando fica aberto, o notebook não suspende. O job `docker` do Actions sobe os três contêineres de verdade (sem os
modelos) e confere o chat chamando a API.

**E7 e E8, o GitHub Actions além da qualidade** (`8a16ecc`, `ee71201`, `108ba7d`).
- `texto.yml`: a cada mudança em `academic/text`, o .docx, o PDF (até 30 páginas) e as citações; o PDF como artefato;
  uma tag `tcc-v*` cria um release. **Achado:** o `ubuntu-latest` já é o Ubuntu 26.04, com o LibreOffice 26.2, que
  pagina o mesmo .docx em **31** páginas (o 24.2 dá 30). O runner ficou fixo no 24.04; o PDF de entrega continua sendo
  o do Word, mas vale saber que outro LibreOffice mede diferente.
- `seguranca.yml`: o pip-audit (nenhuma vulnerabilidade), o gitleaks no histórico inteiro (97 commits; a única
  ocorrência é o identificador público das contas pessoais da Microsoft, liberado no `.gitleaks.toml` com a explicação)
  e o trivy (o Dockerfile passou; a imagem tinha três vulnerabilidades altas já corrigidas no Debian, o apt e a zlib:
  a imagem passou a aplicar as correções).
- `recaptura.yml`: o R1 todo dia (o agendamento vale a partir do `main`). Na primeira execução, a B3-TD mudou o arquivo
  sem mudar nenhuma unidade, o FGC estava igual, e a Receita e o Tesouro Direto **recusaram a conexão vinda do GitHub**
  (403 e conexão recusada): a issue #24 foi aberta. A recaptura completa continua sendo a do notebook.
- `fumaca.yml` e `operations/smoke.py`: toda semana, numa máquina limpa, com o Ollama 0.40.6. Na primeira execução, os
  *digests* baixados são exatamente os do experimento (qwen2.5:3b `357c53fb659c`, bge-m3 `790764642607`), e a p076 ao
  vivo teve a mesma decisão gravada pelo experimento (barrada pela V3, sem ancoragem), em 140,5 s na CPU do GitHub.
- `dependabot.yml`: as bibliotecas, as actions e a imagem do Python, em pull requests para o ramo de trabalho (vale a
  partir do `main`); as imagens do Ollama e do Open WebUI ficam fixas de propósito.

**E9, o Terraform** (`1b0ea6a`, `infra/github`). Só as actions do próprio GitHub, o rótulo da recaptura e a proteção do
`main` (pull request com os três jobs verdes). **Bloqueio:** num repositório privado, o GitHub só oferece a proteção de
ramo no plano Pro (a API respondeu 403); a proteção ficou escrita e desligada (`proteger_main = false`). O Pro é
gratuito para estudantes (GitHub Student Developer Pack): é decisão do Daniel. Validado com o OpenTofu 1.8.5 e o
provedor 6.4.0; o `apply` é dele, com um token dele.

**O que o Windows do GitHub ensinou** (cada caso reproduzido no Linux antes de corrigir):
- os indicadores do cabeçalho lidos antes da resposta (o teste agora espera);
- a troca de modelo perguntava ao Ollama três vezes, e no Windows cada pergunta a um Ollama desligado leva ~2 s:
  agora é uma (melhora o painel do notebook também);
- a medida da rolagem lateral no meio do preenchimento da aba (espera o layout, e o detector aponta o culpado certo);
- o runner sem espaço em disco para a imagem do chat (o job libera antes).
Também a retomada do estudo 3 falhava quando as duas execuções caíam em segundos diferentes (o campo `origem.em`).

**Para o Daniel:** a lista do que só ele pode fazer está na resposta desta sessão (e no doc 38, seção 9).

## Andamento de 23/11, noite (chat do Claude): o DataOps, etapas E0 a E2 (doc 38)

O Daniel pediu para automatizar o que ele fazia à mão, com o que fosse preciso (GitHub Actions, Terraform, Docker,
pytest, ruff), sem gambiarra, reescrevendo se desse mais qualidade. A apresentação é **30/11, 21h**. O desenho e o
calendário estão no doc 38 (E0 a E9; código congelado de 27 a 29/11); o plano da E0, no 38b.

**E0, o layout `src`** (`e8b7d87`). O pacote foi para `src/lastrea` e é instalado (`pip install -e .`); `lastrea.paths`
é o único módulo que sabe a raiz; a Lastrea sobe com `python -m lastrea`, de qualquer pasta. Os congelados não mudaram
nem saíram do lugar: o estudo 3 importa os módulos pelos mesmos nomes. Fora deles e do histórico, nenhum `sys.path`
nem contagem de pastas; a ponte para o congelado é o único lugar que põe a pasta congelada no caminho (ela é uma pasta
de scripts, não um pacote, e virar pacote mudaria o SHA-256). O `chat/.env` vira `.env.chat` (migração automática); o
lakehouse e a recaptura gravam em `data/`. O texto do TCC não cita caminhos: a errata não muda.

**E1, o ruff** (`11982b4`, `35981c9`). Formatação e correções em todo o código fora dos congelados; o pre-commit. A
reordenação dos imports revelou duas dependências escondidas (o `avaliar` importado contando com outro import ter posto
a pasta congelada no caminho), agora explícitas.

**E2, o GitHub Actions** (`78c075c`). O ruff e o `verify` a cada push e pull request, num Windows limpo; o
`test_ci.py` amarra o workflow ao `pyproject.toml`.

**Achados de passagem:** o `schedule.ps1` apontava para um `rodar.ps1` que não existia desde a reorganização (corrigido);
o Playwright não estava declarado (entrou no extra `[dev]`).

## Andamento de 23/11, 14h (chat do Claude): as telas para aprovar, a cena que encolhia e a Linhagem como aba

**As telas.** O Daniel pediu imagens da interface para aprovar. Tiradas no modo demonstração (sem o Ollama), em
1366×768: a entrada, Dados (com o Console SQL), os modelos de cada papel, Usuários, Ajuda, a Linhagem e o Analytics.

**Um defeito achado nelas** (`0e6f12d`). Com a Observabilidade recolhida, a cena caía para 70 px de altura. A página da
Linhagem é uma grade de cinco linhas; com o aviso do topo escondido, ele sai da grade, e o meio caía na linha "do
tamanho do conteúdo". O meio e o tocador ficaram presos às linhas 4 e 5; o `test_flow_3d` confere a altura.

**A Linhagem como aba** (`3092b67`, pedido do Daniel). O botão Linhagem do alto virou uma aba, logo depois de Dados. A
página "A linhagem dos dados" saiu do painel. O Daniel escolheu levar o que ela mostrava para o cartão da Base de dados,
na Linhagem: o retrato da base, as camadas uma a uma (com os arquivos, o tamanho, o SHA-256 e quem gravou; a quarentena
com os motivos) e os portões (10 de 10). O alerta dos portões e o passo da base no Fluxo da consulta levam para
`/admin/fluxo#cartao=base`. O roteiro (doc 16), passos 10 e 11, segue o caminho novo.

**Uma pendência** perguntada ao Daniel: no Console SQL, os números com todas as casas e os títulos longe dos valores.

## Andamento de 22/11, 22h (chat do Claude): a pasta achatada, o login de volta, o painel enxuto, a Linhagem, o Analytics, o console SQL, os papéis dos modelos e o estudo 3

Pedidos do Daniel ao longo do dia. Cada um entrou num commit, com o teste antes e o `verify` em "tudo ok". Ramo
`tcc18-plataforma`; o push ainda espera o "pode" do Daniel.

**A pasta achatada** (madrugada; `bd63bf7`, `f1f5257`, `5728929`). `C:\Lastrea\lastrea` é o repositório, com o venv
dentro; `academic/text` só com o TCC 24, a errata, a revisão e as notas; o README reescrito para o TCC 24. Na máquina
do Daniel: a mudança terminou à tarde. O `verify` parou no lakehouse, porque o Controle Inteligente de Aplicativos do
Windows bloqueou a DLL da duckdb 2.0.1 (nova, sem reputação); com a 1.5.6, passou. O `requirements.txt` ganhou o teto
`<2`, e o venv passou a se chamar só `venv` (`dee39d5`).

**O chat volta a pedir login** (`ce733fd`). A página do chat mostrava "Backend Open WebUI necessário": o cookie da
conta de antes (assinado com a mesma chave do `chat\.env`) apontava para uma conta que não existia na pasta nova, e o
Open WebUI 0.12.3 respondia 401 no `/api/config`. O Daniel decidiu voltar ao login, o padrão. Na máquina dele: trocar
de volta as pastas `dados` e `dados-com-login-20261122-171617` (comandos na conversa).

**O painel enxuto** (`e646893`, `38194d9`). Sai o `/metrics` (nada no TCC o usava). Consultas vira sub-aba de Dados;
as sub-abas Camadas e Portões saem, e os cartões vão para a Linhagem dos dados; a Ajuda explica só como usar; Usuários
e acesso, só a tabela e uma nota.

**A Linhagem** (o antigo Fluxo 3D; `89381de`). A coluna da direita é a Observabilidade, que recolhe e expande; saem as
visões "Da resposta à fonte" e "Como o modelo responde"; aumentar, diminuir, centralizar e arrastar; o clique no bloco
abre o cartão; a peça escolhida se abre nas peças de dentro (a Busca: BM25, densa e RRF); o duplo clique tira as
peças anteriores; com mais peças, a cena cresce e rola, sem diminuir as letras.

**O Analytics** (as antigas medidas; `e97a517`, `a31c77b`, `ffc81ee`, `ac88bde`). Para o engenheiro, com gráficos no
lugar do texto: as amostras e o *s* contra o τ; o tempo de cada chamada (142,6 s = 81,1 de leitura, 57%, + 35,0 de
escrita + 26,5 de outros, 25,9 deles de conexão; medido nas chamadas gravadas, `observability/timing.py` e o caderno
07, Parte G); ao vivo, a CPU e a memória do Ollama em cada chamada (psutil, a partir de agora); a curva e o AURC das
quatro ordens; P, R e F1 com IC; o custo; o recall@k das três buscas; as equações; os algoritmos registrados. Cada
gráfico se baixa em CSV, XLSX ou PDF. Um erro do `ffc81ee` (duas colunas da tabela das chamadas deslocadas) foi achado
pelo gráfico e corrigido no `ac88bde`, com o teste conferindo os números da p074.

**O console SQL** (`2b50eeb`). Dados › Console SQL: as tabelas Delta do lakehouse em SQL, como num notebook, só para
consultar (uma instrução, só SELECT, DESCRIBE, SHOW, SUMMARIZE e EXPLAIN; sem arquivos do disco; 500 linhas; 10 s);
o time travel; exportar as tabelas pelo painel; baixar o resultado.

**Os modelos de cada papel** (`b164278`). Operação › Configuração: quem responde (qwen2.5:3b, o do experimento; com
outro, a consulta fica fora do experimento), quem gera as perguntas de um estudo (gemma2:9b) e quem confere às cegas
(mistral:7b); a troca na trilha de auditoria.

**O estudo 3** (`44d7d9c`, `d6b85f6`). O ponto mais delicado do texto é "as perguntas foram propostas por um LLM
distinto do avaliado". Protocolo aprovado pelo Daniel em 22/11 (`academic/research/study3/PROTOCOLO.md`): o gemma2:9b
propõe 120 perguntas novas, o mistral:7b confere às cegas e o Daniel confere no original; H3 (primária): a validação
reduz o risco, risco(RAG+V) < risco(RAG); secundária: a réplica da H2 do estudo 2. O mistral:7b também confere às
cegas as 106 do estudo 1. O `estudo3.py` e o `avaliar3.py` estão testados com dublês e congelados
(`study3/congelamento.json`, conferido pelo `tests/test_estudo3.py`). Nada rodou com modelo: os comandos estão no
`study3/README.md`.

**O que espera o Daniel:** o "pode" do push; trocar as pastas do chat; `git pull`, `pip install -r requirements.txt`
(psutil e openpyxl) e o `verify` no notebook; depois, o Mistral nas 106 do estudo 1 e o `estudo3.py gerar`.

## Andamento de 22/11, 03h (chat do Claude): a cena limpa, o cartão da peça, as amostras ao vivo e os textos didáticos

Os pedidos do Daniel de 01h08, com as três decisões dele (agrupar e recolher; cartão no próprio Fluxo; o container
depois). Um commit por item, testes antes; `verify.py`: tudo ok a cada commit; doc 32, linhas 47 a 51.

1. **A cena limpa** (`3383a47`): 10 peças em vez de 25 (Chat, API, Busca, Contexto, Modelo, Validação, Consistência,
   Resposta, Registro e a Base de dados ao lado da Busca); o rótulo só com o ícone e o nome. O teste confere que nenhum
   rótulo cobre outro em 1280 × 600 (o Windows com 150%), 1366 × 768, 1920 × 1080 e de 375 a 1366 px, sem zoom. O
   resumo mostra cada peça e, embaixo, as peças de dentro, com o estado.
2. **O cartão da peça** (`c58f5ab`): o clique abre ao lado o que a peça faz, um exemplo do dia a dia e o que
   aconteceu nesta consulta, com os números; os nomes técnicos numa nota; os detalhes do painel num link.
3. **As amostras ao vivo** (`9b7b47c`): as 5 amostras de cada consulta (do analítico, gravado nos dois modos), com a
   semente, o texto, o valor lido e se repete a resposta, e as contas do s e das duas entropias passo a passo. **Sobre
   o "2 em tudo":** é real; na p074, as 5 amostras disseram "2", sem unidade, e a resposta, "2 dias úteis" (o gabarito
   é 4): as amostras concordam entre si (entropia 0), nenhuma repete a resposta (s = 0), e a consistência barrou.
4. **AURC, G e o PROV para quem não é da área** (`ced557a`): "Em palavras simples" com a fila, como ler o gráfico, a
   conta do G e um exemplo de 4 respostas calculado na tela; o PROV como história, sem identificadores nem inglês à
   vista.

**Para o próximo lote:** o container (Docker Compose com a API e o painel, o Ollama e o chat), como o Daniel decidiu.
O executável `.exe` não foi recomendado: o Windows dele bloqueia programas sem assinatura (WinError 4551).

## Andamento de 22/11, 00h50 (chat do Claude): a Lastrea (automático), o chat sem login, o ao vivo, as medidas, o PROV e o site responsivo

Os pedidos do Daniel depois do primeiro teste ao vivo (21/11, 23h33, e 22/11, até 00h13), um commit por item, cada um
com os testes antes; `verify.py`: tudo ok a cada commit. As linhas 37 a 46 do doc 32 dizem o que mudou em código que já
existia e como desfazer.

1. **A Lastrea (automático)** (`69d4548`; ADR-0019 revista). No teste, "Como está o clima em Lorena?" saiu na conversa
   livre como achada na base, com uma fonte do Tesouro sem relação: o modelo escreveu que o clima não estava nos
   trechos, citou um, e nada conferiu. Agora o modelo padrão do chat é a "Lastrea (automático)": toda pergunta passa
   pela RAG+C+V. Sem a resposta, "Não encontrei na fonte uma resposta para essa pergunta.": do assunto da base, os links
   das fontes dos 3 trechos mais próximos e a internet como segunda opção; fora do assunto, só "Quer que eu procure na
   internet?". A fronteira do assunto é a nota BM25 mais alta ≥ 6, uma heurística medida nas 106 perguntas (a menor,
   4,76; a mediana, 15,8) e em 16 de fora (de 0 a 6,58); a nota vai para o registro. O aviso diz "analisando se algum
   deles responde". **Melhoria futura** (pedido do Daniel): um classificador que decide se o Qwen busca na base ou na
   internet (`lastrea/README.md`, seção 6).
2. **O chat sem login** (`a684350`). `WEBUI_AUTH=False`: o Open WebUI entra sozinho com uma conta automática
   (`admin@localhost`, senha `admin` no código dele), que nunca entra no painel e cuja consulta fica anônima. O Open
   WebUI recusa o modo sem login com contas no banco: na primeira partida, a pasta `dados` vira
   `dados-com-login-AAAAMMDD-HHMMSS`, sem apagar nada (o `chat/README.md`, seção 4, diz como voltar). A entrada do
   painel abre na chave da API; o link do `start.py` entra sozinho. **Cuidado:** sem login, o chat só neste computador.
3. **O ao vivo do Fluxo** (`a0e9c20`). "A plataforma agora": a API e o modo, o modelo, o chat e a internet, a cada 3 s;
   "O chat está esperando uma pergunta" ou "Respondendo agora: …"; a consulta nova aparece sozinha (ou num botão, para
   quem olha uma antiga); sem consulta, a cena mostra a plataforma esperando.
4. **O detalhe das peças** (`d5ea2cb`). O "Fluxo da consulta" e a "Linhagem dos dados" saíram do menu do painel: o
   clique numa peça do Fluxo abre o detalhe no painel (a etapa, a camada ou as fontes), e "Voltar ao Fluxo" volta ao
   mesmo lugar. O roteiro da demonstração (doc 16) segue o caminho novo.
5. **As medidas** (`8a2949f`), a 4ª visão do Fluxo (tecla 4): a pergunta (as entropias de Shannon e semântica, o escore
   s, o portão C), a predição seletiva das 41 respostas validadas do teste (a curva em quatro ordens: consistência,
   entropia, aleatória e ideal; AURC 0,377, AURC* 0,093, G 0,046, IC −0,229 a 0,340, p 0,322; a fila com a pergunta
   marcada) e a entrega (P, R e F1 com IC; Δ 0,078 da H1, p 0,023; os IC num gráfico; B = 10.000; o custo com c_FP e
   c_FN num controle deslizante; o recall@k). O teste confere que a conta do navegador dá os números do
   `resultados_teste.json`. **Um desvio, para o Daniel decidir:** a curva é em 2D (SVG), e não em 3D como a opção que
   ele escolheu dizia: lida pela altura, uma curva em perspectiva perde a precisão.
6. **O PROV** (`e8538af`), no detalhe da consulta: entidades, atividades e agentes do W3C, com used, wasGeneratedBy,
   wasDerivedFrom, wasAssociatedWith e wasAttributedTo, montados do registro (`lineage/prov.py`, `test_prov.py`).
7. **O site responsivo** (`344f591`), de 375 a 1366 px: nenhuma página rola de lado; abaixo de 1280 px, o Fluxo põe o
   texto embaixo da cena; a cena precisa de 960 × 640 px para os rótulos não se cobrirem, e numa caixa menor rola por
   dentro; no celular, botões de 44 px.

**Não testado aqui:** o qwen2.5:3b e o DuckDuckGo de verdade, e o Open WebUI sem login no Windows. A primeira prova é no
computador do Daniel, com `python start.py`.

## Andamento de 21/11, 23h15 (chat do Claude): o chat bloqueado pelo Windows (WinError 4551)

**No primeiro teste ao vivo do Daniel**, o Ollama ligou pelo painel, mas o chat não: "não abriu: [WinError 4551] Uma
política de Controle de Aplicativo bloqueou este arquivo". O Controle Inteligente de Aplicativos do Windows 11 bloqueia
executáveis sem assinatura digital. O ambiente do chat (criado em 19/10 pelo uv, com o Python 3.12 que o uv baixou)
abria até 21/10 pelo atalho `Scripts\open-webui.exe` que o pip gera, e esse atalho foi bloqueado. O Daniel conferiu no
PowerShell que o `python.exe` do ambiente e o do uv abrem. **A correção:** o chat abre pelo `python.exe` do ambiente,
com o ponto de entrada do Open WebUI (`python -c "from open_webui import app; app()" serve ...`, o mesmo `open_webui:app`
que o atalho chamava; o Open WebUI não tem `__main__.py`). O `test_system.py` confere o comando; o `chat/README.md` tem
o erro na lista dos problemas comuns. `verify.py`: tudo ok.

## Andamento de 21/11, 23h30 (chat do Claude): o botão do Fluxo no painel e a conversa livre com o LLM (ADR-0019)

**O botão "Fluxo 3D"** no cabeçalho do painel (pedido do Daniel antes do teste ao vivo) leva ao `/admin/fluxo` na mesma
aba, porque a sessão vale por aba. Ao mexer na regra do link só de leitura, **um defeito de 18/11** apareceu: a regra
que escondia os botões dos serviços escondia também os quatro indicadores do cabeçalho; corrigido, e o teste separa os
dois (doc 32, linhas 28 e 29). **A conversa livre** (pedido do Daniel, 21h49: "a ideia é mostrar que de fato tem um LLM
na máquina"): até aqui, as 6 variantes respondiam sempre no formato do experimento (um valor de até 60 caracteres e a
citação), e uma pergunta de fora do TCC recebia "não consta". Agora há uma variante a mais no chat, **Conversa livre
(qwen2.5:3b)**, que passa pela Lastrea inteira, como o Daniel decidiu: a busca híbrida na base e o modelo, que responde
em texto livre e cita o trecho; se a base não tem a resposta, o modelo não inventa e pergunta "Quer que eu procure na
internet?"; "sim" busca no DuckDuckGo (com a internet ligada no painel; desligada por padrão, e cada ligar fica na
auditoria) e a resposta cita os links; "só o modelo" responde sem fonte (para "escreva uma poesia"). O prompt diz o dia
e a hora de hoje. A conversa livre não é do experimento: fica fora do Fluxo do ato 1, da equivalência e das métricas do
painel, mas fica no registro. As 6 variantes do TCC não mudam e nunca usam a internet. **Testes:** o
`test_conversation.py` (o modelo e a busca são dublês: a etapa pelo histórico, a base, a pergunta da internet, o
"sim" com a internet desligada e ligada, o "só o modelo", a API, o registro e a auditoria); o `test_panel_browser.py`
clica no botão da internet. **Não testado aqui:** o qwen2.5:3b e o DuckDuckGo de verdade; a primeira prova é no
computador do Daniel. ADR-0019; doc 32, linhas 30 a 36. `verify.py`: tudo ok.

## Andamento de 21/11, 22h (chat do Claude): o Fluxo 3D, etapa 4, a chave do RAG, a gulosa e as amostras

**O pedido do Daniel (21h03):** pôr na visão geral o RAG e a gulosa. As duas escolhas dele: **a chave R·A·G**, um
colchete à esquerda do caminho, com R nas buscas e na híbrida (recuperação), A no contexto (aumento: os trechos entram
no prompt) e G na gulosa (geração); os portões ficam fora do RAG. **As amostras na ordem em que rodam:** o "Modelo"
virou **Gulosa (T = 0)**, a resposta (semente 2026; o modelo escolhe sempre a palavra mais provável), e as **5
amostras (T = 0,7)** entraram no caminho logo antes do C, depois dos portões que olham só a gulosa (V1, V2, V3 e P),
porque é assim no `respond.py`: as amostras só são sorteadas se esses aprovaram. Na p076, a V3 barrou, e as amostras e o
C "não rodaram"; na RAG+C, as amostras responderam "9h30 ×4 · 13h do 1º dia útil após ×1", e o C diz "4 de 5 amostras
repetem a gulosa: s = 0,8 e τ = 0,4". O desenho com a gulosa e as amostras lado a lado (o primeiro que propus) cruzava a
coluna das camadas ou encolhia a cena em ~25%; o Daniel escolheu a ordem do sistema. **Uma linha nova na API:**
`temperatura_amostras` no `/admin/estado`, lida do `respond.TEMPERATURA` (doc 32, linha 27). **Dois ajustes pegos
pelo teste:** a chave encolheu a cena, e o rótulo da lexical voltou a cobrir a Serving (a coluna das camadas foi para
7,4); o "Resposta gulosa (T = 0) ● respondeu" cobria a Bronze (o título ficou "Gulosa (T = 0)", e a dica diz "a
resposta gulosa"). `verify.py`: tudo ok.

## Andamento de 20/11, 16h30 (chat do Claude): o Fluxo 3D, etapa 4, as linhas das buscas, os verbos e a pergunta do RAG

**As linhas das buscas** (pedido do Daniel, 15h44): as duas buscas ficam numa moldura "Busca", com a **Serving entre
elas**; cada busca tem uma linha até a Serving, uma linha só sai da moldura para a híbrida (a fusão), e a híbrida
alimenta o contexto. Saiu a ligação do contexto com a Serving. Com a Serving de fora (à direita da densa), alguma linha
sempre cruzava outra; com ela entre as buscas, nenhuma cruza. **Um verbo para cada peça** (opção 2 do Daniel): o
chat recebeu, a API conferiu, as buscas buscaram, a híbrida fundiu, o contexto montou, o modelo respondeu (ou
absteve-se), o portão aprovou ou barrou, o registro gravou; as camadas no particípio (consultada, consolidada,
padronizada, convertida, extraída), porque já estavam prontas. **A pergunta do Daniel** ("a Serving é criada a cada
consulta, um RAG dinâmico, adaptativo ou agêntico?"): não. O índice da Serving é feito uma vez, quando as fontes mudam;
cada consulta só o lê, por um caminho fixo (as duas buscas, a fusão, o contexto, uma resposta e os portões). Um RAG
adaptativo escolhe a estratégia de busca pela pergunta, e um agêntico planeja e busca de novo; a Lastrea é um RAG com
recuperação híbrida e verificação depois da resposta, e o caminho fixo é o que torna o experimento reproduzível. Para a
cena não sugerir o contrário, a moldura diz "o índice da Serving é feito antes, uma vez; a consulta só lê o índice", e
a dica de cada camada, "feita antes, uma vez, quando as fontes mudam". **Um defeito pego na captura:** os rótulos
"fora da variante" cobriam os blocos da coluna ao lado; no rótulo ficou "fora" (inteiro na dica e no resumo), e o
teste confere que nenhum rótulo cobre outro rótulo nem o bloco de outra peça. `verify.py`: tudo ok.

## Andamento de 20/11, 15h40 (chat do Claude): o Fluxo 3D, etapa 4, as três buscas e a câmera ortográfica

**As buscas** (pedido do Daniel, 15h07): a peça "Busca" virou três. A **Busca lexical (BM25)** e a **Busca densa
(vetores)** ficam lado a lado, porque rodam juntas; as duas saem da fila e procuram no índice da Serving. A **Busca
híbrida (RRF)** fica abaixo e funde as duas listas: cada trecho soma 1/(60 + posição) em cada uma (o `rrf_k` = 60 vem do
`lineage.json`). O detalhe de cada uma diz em que posição ficou o trecho citado (p076: 1º no BM25, 5º na densa, 2º na
fundida). **A câmera ortográfica:** com a densa mais à direita, a perspectiva a desenhava mais baixa que a lexical;
com a projeção ortográfica (a dos desenhos técnicos), cada linha da cena fica reta, e os blocos, girados, ainda
mostram a lateral. O teste confere: as duas buscas na mesma altura, nenhum rótulo encavalado, as ligações (fila →
lexical e densa → híbrida → contexto; as duas buscas → Serving) e a fórmula da RRF no detalhe. Doc 31, seção 4.1.

## Andamento de 20/11, 14h45 (chat do Claude): o Fluxo 3D, etapa 4, dois ajustes pedidos pelo Daniel

**A camada Serving**, que faltava na cena, entrou no topo da coluna das camadas, entre a busca e o contexto. Ela é
**a única camada de consumo** (decisão do Daniel, 14h46: "fica mais intuitivo"): a busca procura nela (o índice: BM25
e os vetores do bge-m3) e o contexto sai dela (os trechos publicados); a Gold só a alimenta. As ligações: busca →
Serving ← contexto, e Serving → Gold → Silver → Bronze → Landing → fontes; saiu a ligação do contexto direto com a
Gold. No modelo sozinho, a Serving fica "fora". **A barrada em vermelho** (o `--erro`), no bloco, no rótulo e no resumo: é a cor que o
painel já usava (`.veredito.nao`). O erro de sistema também é vermelho; o ícone e a palavra separam os dois (! barrada,
✕ erro). O doc 31 registra as duas mudanças (seções 4.1 e 11). **Um defeito pego na captura:** a busca e o contexto
tinham a camada "serving" e foram parar na coluna das camadas. O teste agora confere a posição: a busca e o contexto
no caminho, a Serving entre os dois, e as ligações (o palco as lista em `data-ligacoes`). Com o defeito reposto de
propósito, o teste falha.
`verify.py`: tudo ok.

## Andamento de 19/11, 22h (chat do Claude): o Fluxo 3D, etapa 4 (a página e a visão geral)

**O que existe agora:** a página `http://127.0.0.1:8000/admin/fluxo`, com a sessão do painel (sem ela, um aviso com o
link para o `/admin`). No alto, a faixa do ato. No ato 1 (o experimento), você escolhe uma das 106 perguntas e a
variante; a RAG+C+V+P aparece desabilitada, porque o experimento não a tem. No ato 2 (ao vivo), as consultas do
registro, a mais nova primeiro. A **visão geral** mostra a cena em 3D: o caminho numa coluna (chat, API, fila, busca,
contexto, modelo, os portões V1, V2, V3, C e P, resposta e registro); as camadas numa segunda (Gold a Landing); as
fontes numa terceira. Cada peça tem um rótulo com o ícone e a palavra: ● passou, ✓ aprovou ou entregue, ! barrada,
✕ erro, – não rodou ou fora da variante. Ao lado, o resumo: a pergunta, a decisão, o valor, o motivo, o trecho citado
com a posição em cada busca, as chamadas ao modelo, a origem dos números ("no experimento" ou "desta consulta", com
data e hora) e a lista das peças. As teclas 1, 2 e 3 trocam a visão e o H esconde o texto. As visões 2 e 3 são as
etapas 5 e 6.

**Como a página decide o estado de cada portão:** os portões da variante rodam na ordem do `respond.py`: primeiro os
que não precisam de amostras (V, P), depois o C. Depois de um que barrou, os seguintes "não rodam"; numa abstenção do
modelo, nenhum roda. O teste confere que essa regra dá a decisão gravada no experimento nas 106 perguntas × 5
variantes, sem nenhuma diferença. **O Three.js 0.170.0** foi copiado do pacote do npm, com o SHA-256 conferido pelo
teste, e é servido pela API: nada vem da internet. **Os testes** estão no `test_flow_3d.py`, seção 3: a página, os
arquivos, a CSP e o navegador em 1366 × 768 (a p076, a p074 e a p032 em várias variantes, as teclas, o ato ao vivo e
a sessão vencida). **Ajustes feitos olhando as capturas:** a lista das peças se desmontava em duas colunas, o rótulo
da Landing encostava na primeira fonte, a margem do `main` do painel deslocava o lado e a cor da "barrada" no resumo
era sobrescrita. Doc 32, linha 26. `verify.py`: tudo ok.

## Andamento de 18/11, 21h45 (chat do Claude): um script só (`python start.py`), e o painel liga o Ollama, o chat e o modo

**O pedido do Daniel (19h23):** um script que abre o painel do administrador, e o painel ligando o chat, o Ollama com o
modelo e o modo da API. O desenho (ADR-0018) foi aprovado às 21h. **O que mudou:** na raiz, o `start.py` confere as
bibliotecas e as chaves (o antigo passo 1, hoje `lastrea/operations/prepare.py`), sobe a API no modo demonstração com
`--servicos` e abre o painel já dentro. Em **Operação › Serviços**, os cartões ganharam botões: "Ligar o Ollama",
"Ligar o chat" e "Passar para o modo execução" (e os de desligar e voltar). As ações estão em
`lastrea/operations/services.py`, numa lista fechada: ninguém de fora passa um comando ou um caminho. A rota `POST
/admin/servicos/{nome}/{acao}` só existe com `--servicos`; a sessão só de leitura recebe 403, e o link público nem deixa
passar o POST; cada ação vai para a auditoria. **Desligar só fecha o que o painel abriu**: um Ollama aberto como
aplicativo é aproveitado e nunca fechado. A troca de modo exige o Ollama com os dois modelos e espera a consulta em
andamento (a trava da fila). O Ctrl+C no terminal do `start.py` fecha a API, e ela fecha o que o painel abriu. Os
cinco passos foram para `academic/history/operations_steps/`. Com eles saíram o `--rede` e o `--publico` do chat;
`python start.py --share` faz o painel só de leitura pela internet. **Testes primeiro:** o `test_operations.py`
reescrito, com dublês do Ollama e do chat, cobre as ações, as travas e o `start.py` de ponta a ponta. O
`test_panel_browser.py` clica nos botões, e o `test_sharing.py` confere que o link só de leitura não mostra os botões.
**Um defeito que a verificação pegou:** o `/metrics` tratava cada item de `/admin/componentes` como um componente, e o
`servicos` o quebrava; ele passou a contar só o que tem o campo `ok`. As mudanças em código que já existia estão no
doc 32, linhas 15 a 25. O roteiro (doc 16) e a Ajuda do painel trazem o comando novo. `verify.py`: tudo ok.

**Para o Daniel, no `C:\Lastrea`, depois do `git pull`:** `python start.py`. Na primeira vez, "Ligar o chat" instala
o Open WebUI (alguns minutos). Para o modo execução: "Ligar o Ollama", esperar "no ar" e "Passar para o modo execução".

## Andamento de 18/11, 20h30 (chat do Claude): os nomes em inglês (snake_case) e a raiz com `lastrea/` e `academic/`

**Os pedidos do Daniel (19h23 e 19h27, "vamos fazer tudo isso agora"):** na raiz, só o que a apresentação usa; o
`dominio` dentro da plataforma; um script só, que abre o painel, e o painel ligando o resto; e os nomes das pastas e dos
arquivos em en-us, com snake_case. A tabela de todos os nomes (440 arquivos) foi aprovada às 19h32 e está em
`academic/docs/37_en_us_reorganization.md`. **O que mudou:** a plataforma se chama `lastrea/` (não `platform/`: é o nome
de um módulo da biblioteca padrão do Python, e o conflito quebraria o Uvicorn); dentro dela ficaram o experimento
congelado (`frozen_experiment/`, com os mesmos bytes), o domínio (`domain/brokerage/`), os passos (`operations/`) e os
testes (`tests/`, com o `verify.py`). O resto foi para `academic/` (`text/`, `docs/`, `research/notebooks/`,
`research/study2/`, `tools/`, `history/`). `LEIA-ME.md` virou `README.md`; a pasta dos dados de execução, `lastrea/data/`
(`queries.sqlite`, `events.jsonl`, `analytics.jsonl`). Os imports viram `from lastrea.serving import analytics as
analitico`: só os nomes de pastas e arquivos mudaram, e os nomes de dentro do código (funções, variáveis, rotas, campos)
continuam em português. **As exceções:** os arquivos de dentro do experimento congelado (o código se importa pelo nome
e o congelamento confere cada arquivo), o estudo 2 e o histórico; a pasta do chat em `%LOCALAPPDATA%\tcc-open-webui\dados`
(as contas do chat do Daniel estão lá). O `content.txt` do TCC mudou só nos nomes dos arquivos das figuras, na
marcação; o texto gerado é o mesmo. **O roteiro (`docs/16`)** cita os comandos novos e a pasta `C:\Lastrea` (a decisão 4),
e o `test_script.py` recusa os caminhos antigos e a pasta do OneDrive. **Erros que a conferência pegou na troca
automática** (todos corrigidos antes do commit): a palavra "plataforma" no meio do texto trocada por "lastrea" (desfeito:
uma pasta de um nome só só é trocada como caminho), a barra invertida dobrada dos `.py`, um `\t` virando tabulação num
caderno, os endereços `/admin/estatico/painel.js`, o `.gitignore` do lakehouse e os nomes das figuras do texto. As
capturas das conversas (`visao/`, `painel/`) vão para `academic/captures/`, fora do Git. **As 15 conferências do estudo
2 se perderam:** a pasta antiga do `C:\Lastrea` foi apagada e a Lixeira esvaziada antes da cópia; o `conferencia.jsonl`
está vazio, como no GitHub, e quem rodar o estudo 2 refaz a conferência. `verify.py`: tudo ok.

## Andamento de 18/11, 18h50 (chat do Claude): o Fluxo 3D, etapa 3 (o analítico de cada consulta)

**O que entrou:** `plataforma/servico/analitico.py`. No modo execução, a chamada ao modelo é a do experimento com
`logprobs` e `top_logprobs` = 20 a mais (o Ollama devolve a probabilidade de cada palavra e das 20 mais prováveis
naquela posição); a decisão continua lendo só o texto. Um `Gravador` guarda, de cada chamada, o texto, as
probabilidades (ou `null`, se o Ollama não as devolver), os tokens lidos e gerados e os tempos. Depois do registro, a
API calcula o BM25 termo a termo, a densa, a RRF e o cosseno da pergunta com as 110 unidades da Gold, **com os mesmos
campos do `linhagem.json`**, e grava uma linha em `plataforma/dados/analitico.jsonl`, sem a pergunta e sem o e-mail.
Rotas: `GET /admin/fluxo/analitico?consulta=N` e, para o ato 1, `?pergunta=pNNN` (calculado na hora). Apagar as
consultas de uma pessoa (LGPD) e a retenção levam junto o analítico delas (`registro.py`). **O teste veio antes**
(seção 2 do `test_fluxo3d.py`; falhou no `ImportError`). **O que ele confere:** num Ollama de mentira, o pedido é
igual ao do `base.montar_chamada` mais os dois campos; as probabilidades no formato do Ollama, e `null` sem elas; o
BM25, a densa e a RRF da p076 e da p032 **iguais aos do experimento** (`linhagem.json`); o cosseno com os vetores de
verdade; pela API, as 6 chamadas da RAG+C+V com as probabilidades, o modelo sozinho sem busca, o arquivo sem e-mail nem
pergunta, e a LGPD e a retenção apagando o analítico. Três linhas no `docs/32`. `verificar.py`: tudo ok. **Fica para o
Daniel:** uma consulta ao vivo da p076 no `C:\Lastrea`, que responde às três perguntas da seção 7 do doc 31.

## Andamento de 18/11, 18h05 (chat do Claude): o Fluxo 3D, etapa 2 (a consulta em andamento)

**O que entrou:** `plataforma/servico/andamento.py`, a consulta que o modelo está respondendo, na memória da API. O
`responder.py` não mudou: a API anota as frases que ele já mandava ao chat ("Buscando a pergunta", "Achei",
"Tentativa", "O modelo respondeu", "Perguntando de novo", "Conferindo", "Comparando"), mais a do modelo sozinho e a da
reserva, cada uma com a etapa e a hora. Cada consulta atendida tem a sua **vez**: só a dona da vez anota e encerra,
então uma consulta recusada na fila não apaga o andamento da que está sendo respondida. A rota `GET
/admin/fluxo/andamento` (com a sessão do painel, sem cache) devolve a consulta em andamento, o número da última
registrada e quantas esperam na fila. **O teste veio antes** (`testes/test_fluxo3d.py`, seção 1, novo no nível 4 do
`verificar.py`; falhou no `ImportError` do módulo). **O que ele confere:** as 16 frases do caminho de resposta, em
todas as variantes, caem cada uma numa das 7 etapas (uma frase mudada faz o teste falhar e dizer qual); com o modelo
"preso" num `Event`, a rota mostra a pergunta, a variante, a busca e o modelo, com a hora; depois, nada, e `ultima` é o
número da consulta no registro; com o Ollama caindo no meio, a etapa "reserva" fica anotada e o andamento não fica
preso. Três linhas no `docs/32`. **Uma correção:** as linhas da etapa 1 no `docs/32` e os comentários do código
diziam as datas planejadas (19/11); o trabalho foi feito em 18/11. `verificar.py`: tudo ok.

## Andamento de 18/11, 17h55 (chat do Claude): o Fluxo 3D, etapa 1 (as cinco variantes no chat; a P5)

**As decisões do Daniel (17h34, "aprovo com as suas recomendações"):** 1 A (o painel lê as variantes da API), 2 A (o
`fluxo.html` carrega o `painel.css`), 3 (a RAG+C não se degrada) e 4 (a pasta da apresentação é `C:\Lastrea`, com o
`venv` dentro). **O que entrou:** "Modelo sozinho (LLM)" (`modelo-sozinho`) e "Base só com consistência (RAG+C)"
(`base-so-consistencia`), no fim de `VARIANTES`. O modelo sozinho tem um caminho próprio,
`plataforma/servico/resposta/sem_base.py`: uma chamada com o `PROMPT_SEM_BASE`, sem busca nem portão, e a decisão do
B0 do experimento (entrega se o modelo disse RESPONDE). O chat diz "Fonte: nenhuma. O modelo respondeu com o que sabe,
sem a base: nada liga esta resposta a uma fonte." O `responder.py` não mudou. A gravação lê também as respostas "sem a
base", para o modo demonstração e a reserva. Com a fila longa, só se degrada a variante que ainda tem a validação. No
painel, o Fluxo da consulta lê o modelo puro da API (a variante sem busca), e os botões de comparação "fora do chat"
só aparecem se a API não tiver as variantes. **Os testes vieram antes** e falharam pelo motivo certo
(`ModuleNotFoundError` do `sem_base`; `StopIteration` da variante que não existia; o botão `modelo-sozinho` que não
aparecia). **O que eles conferem:** o B0 decide igual ao experimento nas 106 e lê a mesma saída gravada (entrega 39); a
p032 responde "2 dias úteis" nas cinco variantes; a RAG+C barra a p074 pelo C; o modelo sozinho sai da gravação quando o
Ollama cai; a RAG+C mantém o C com a fila longa. Oito linhas no `docs/32`. `verificar.py`: tudo ok. **Fica para o
Daniel:** a p032 no "Modelo sozinho (LLM)" pelo chat, com o Ollama, no `C:\Lastrea` (o passo 7 da etapa 1).

## Andamento de 18/11, 17h50 (chat do Claude): a raiz só com o que a plataforma precisa; o resto em `academico/`

**O pedido do Daniel (17h38), antes do primeiro commit da etapa 1 do Fluxo 3D:** na raiz, só o que é necessário para a
plataforma funcionar; o resto numa pasta separada, com todas as subpastas. **As escolhas dele (17h40):** ficam na
raiz `plataforma/`, `pesquisa/estudo1/` (o código congelado que a plataforma importa e os dados que ela lê),
`dominio/`, `operacao/` (os passos) e `testes/` (o `verificar.py` é a regra de cada commit, e a API lê o
`testes/congelamento.json` na subida); a pasta separada se chama **`academico/`**; e a mudança é feita agora. **O que
mudou de lugar** (`git mv`, nenhum byte mudou): `docs/`, `texto/`, `historico/`, `pesquisa/contas/`, `pesquisa/estudo2/`
e `operacao/ferramentas/` (que virou `academico/ferramentas/`). **O que acompanhou:** os caminhos nos testes
(`verificar.py`, `test_roteiro.py`, `test_texto.py`, `test_ferramentas.py`, `test_fila.py` e os do estudo 2, que neste
ramo são pulados), nos cadernos (procuram a raiz um nível mais acima), nas figuras do texto, nas ferramentas do estudo 2,
no `.gitignore` e em todos os LEIA-ME, comentários e mensagens que citavam os caminhos; o `README.md` ganhou a árvore
nova, o `academico/LEIA-ME.md` e a tabela dos nomes antigos e novos (seção 9). Na troca, corrigi também quatro
caminhos que já estavam velhos desde 05/11 (o `selic`, o `lakehouse`, o `recaptura` e a `linhagem` ainda apareciam em
`operacao/ferramentas/`). **Ficam como estavam, de propósito:** os documentos numerados, os ADRs, os diagramas e o
`academico/historico/` (são o registro, com os caminhos de quando foram escritos); o texto do TCC 24 (ele cita
`pesquisa/contas/EQUACOES.md` e `operacao/ferramentas/fila/simulacao.json`, e a seção 9 do README é a ponte); e os
arquivos congelados do estudo 2. `verificar.py`: tudo ok, antes e depois.

## Andamento de 18/11, 17h (chat do Claude): o Fluxo 3D, etapa 0 (ler, conferir e planejar); o PR #22 no main

**As decisões de 18/11 (16h40, `claude/36` do Projeto):** as três combinações de skills de UI (doc 34 do Projeto) e as de
documentação foram descartadas sem deixar nada no repositório; o Fluxo 3D usa **a identidade do painel** (doc 27, seção
6.1), e não o design system de 18/11; o trabalho é o Fluxo 3D com a P5 (o LLM puro e a RAG+C no chat) e a documentação,
em dez etapas, até 26/11. **O PR #22 entrou no `main`** (merge `d1d9f78`, a pedido do Daniel, depois do `verificar.py`
em "tudo ok" no `072545c`); o `main` e o `tcc18-plataforma` ficaram iguais. **A etapa 0:** o repositório lido, o
`verificar.py` em "tudo ok" antes de qualquer mudança, e três documentos novos: o `docs/31_FLUXO_3D_DESENHO.md` (a
especificação, versão 5, com a seção 11 do painel), o `docs/32_FLUXO_3D_MODIFICACOES.md` (vazio, com o cabeçalho) e o
`docs/33_PLANO_FLUXO_3D.md` (o plano das etapas 1 a 9). **O que a leitura achou:** acrescentar a RAG+C ao chat quebra o
`test_painel_navegador.py` (conferido: o Fluxo da consulta do painel inventa os botões `llm` e `rag-c` "fora do chat"),
e nem ele nem o `painel.js` podiam mudar; os 17 arquivos do fecho do estudo 2 só existem congelados no ramo
`tcc16-objetividade`, e o teste deles é pulado neste ramo; o `responder.py` sempre busca, então o LLM puro ganha um
caminho próprio; a frase da consistência começa por "Comparando", e não por "Conferindo"; com a fila longa, a RAG+C
viraria a RAG sem portão nenhum. As quatro decisões que isso pede estão no doc 33, "Decisões pendentes". Nenhum código
mudou.

## Andamento de 13/11, 23h50 (chat do Claude): a P4, o roteiro da apresentação (e o pull request #22)

**O pull request #22** leva ao `main` tudo o que estava no `tcc18-plataforma` desde o #21: as etapas 0 a 2d do
`docs/27` e a P1, a P2 e a P3 do `docs/28`. **A P4:** o `docs/16` refeito para o painel novo e para 30/11. O de 23/10
citava a pasta antiga dos comandos (hoje `operacao\`), as partes numeradas do painel antigo, o "Passo a passo" do
experimento (que saiu do painel) e "9 de 9" verificações (hoje são 10). **Nada foi copiado do roteiro antigo sem
conferir:** as respostas de cada variante saíram da API no modo demonstração (uma sonda com as 106 perguntas na
RAG+C+V deu um exemplo real de cada destino: liberada, a p016; sem base, a p015; barrada nas validações, a p076;
barrada na consistência, a p074), e as 5 amostras da p074 foram lidas nas respostas gravadas (todas "2", sem "dias
úteis"). Duas correções que a sonda trouxe: a sugestão "Cooperativas de crédito" (p007) não cai em "sem base", mas é
barrada pela V1 (o formato); e o erro sistemático do roteiro é a p104 (a RAG+C+V entrega 17,5% "conferido"; o certo é
20%). **O roteiro virou contrato:** `testes/test_roteiro.py` (novo, no nível 4 do `verificar.py`) lê o `docs/16` e
confere as perguntas contra o gabarito, cada resposta prometida contra a API, as sugestões contra o chat, cada comando
contra os arquivos e cada lugar do painel em negrito contra as abas; trocar de propósito uma resposta ou um comando faz
o teste falhar. O roteiro tem a lista da véspera (o `verificar.py`, uma pergunta de cada destino, o ensaio
cronometrado, as telas gravadas como plano C), os 12 passos com o que falar, o caminho curto (3 min) e o plano B.
**De passagem, um termo de dentro:** Governança › Auditoria dizia "p90 do artefato"; agora "9 em cada 10 respostas
da RAG+C+V". O teste do navegador ganhou uma varredura de **todas** as partes do painel atrás de "artefato", "gulosa"
e "gabarito" (fica de fora só o texto bruto do `/metrics`, que é para o Prometheus). `verificar.py`: tudo ok.

## Andamento de 13/11, 23h (chat do Claude): a P3, a 2e (a ergonomia do Início e das Fontes)

**As decisões do Daniel:** o livro da estante inteiro na cor da situação (e não a faixa no pé, que era a
recomendação); o domínio como campo novo, que agrupa e filtra. **Item por item:** (1) **seções recolhíveis e títulos
presos ao rolar:** O que fazer, A estante e Os números do dia no Início, Por fonte e Por frescor nas Fontes; cada
título é um `<summary>` preso logo abaixo do topo fixo (`--alto`), e a escolha fica guardada no navegador. (2a) **a
estante na cor da situação:** verde (✓ em dia), âmbar (! revisar), vermelho (✕ vencida) e cinza (– sem prazo), com
o ícone e a palavra no pé; as cores são *tokens* novos (`--livro-*`), e o teste confere que o texto tem pelo menos
4,5:1 sobre elas. (2b) **o domínio:** o campo `dominio` entrou na política de dados (`dominio/corretora/
politica_de_dados.json`: Imposto de renda, Garantia de depósitos e Tesouro Direto) e na ficha
(`governanca.ficha_das_fontes`); a estante agrupa os livros por domínio, e os chips filtram a estante e as duas fichas
das Fontes (o filtro fica guardado). (2c) **o formato** ("PDF" ou "página da web") em cada livro. (3) **a ficha das
fontes em cartões no celular:** cada linha vira um cartão, com o rótulo de cada campo (`data-rotulo`), só com CSS.
(4) **as datas por extenso:** "dom 11/10"; a captura com a hora ("dom 11/10, 22h24"); **o ano aparece quando não é o
de agora**, o que corrigiu um erro: o IRPF dizia "em dia até seg 11/10", que parecia passado e era 11/10/2027. A
vigência conferida é só um dia no registro, e a tela não inventa a hora. (5) "gabarito" e "gulosa" já não apareciam;
o teste agora proíbe os dois no Início e nas Fontes. **O teste veio antes** (falhou na falta do `dominio`). Na
captura, três defeitos corrigidos: as seções ganharam a moldura dos detalhes comuns, o título ficou apagado e, sob
"Detalhes técnicos" (fechado), apareceu uma linha (a regra `details[open] summary` pegava os detalhes de dentro de
uma seção aberta). Uma armadilha nova: o evento `toggle` de um `<details>` chega logo depois do clique; o teste espera
a escolha aparecer no `localStorage` antes de recarregar. `verificar.py`: tudo ok.

## Andamento de 13/11, 22h (chat do Claude): a P2, a Linhagem dos dados (a 2f reduzida)

**Antes, uma correção aprovada em 12/11, 22h13:** a descrição da variante RAG+C+V+P e as descrições dos três controles
em Operação › Configuração ainda diziam "artefato", "C3 (experimental)", "C1", "C2" e "resposta gulosa"; agora,
Validação (V), Consistência (C) e Papel do valor (P), no texto de quem lê (o teste veio antes).

**A P2, com o desenho aprovado pelo Daniel** (um protótipo clicável com os dados reais, em 12/11; aprovado em 13/11,
com as duas recomendações: as respostas gravadas do modo demonstração ficam fora da Serving, e o nó final "Consultas"
leva ao Fluxo da consulta). Consultas › Linhagem dos dados é agora só a linhagem dos dados: as camadas em fluxo, com
a função de cada uma (os nomes de Dados › Camadas) e o que cada seta faz com o dado; a Silver se divide em Gold (o
caminho) e Quarentena (os retidos, ao lado; no celular, antes da Gold e recuada). Ao clicar numa camada (ou Enter
nela), os arquivos dela, ao lado (no celular, logo abaixo): o tamanho, o SHA-256 (com o botão de copiar), quem o
gravou e de onde veio; os 4 originais com "✓ confere com o original" e a hora da captura no fuso de quem olha; o que
não existe nesta cópia aparece tracejado ("fica fora desta cópia dos dados", "sem SHA-256 registrado"). No alto, o
retrato da base ("sex 16/10, 00h59"). Tudo sai do `/admin/linhagem`; o servidor não mudou. **Saíram:** o fluxograma
em SVG das etapas da consulta, o seletor de variante, o "Acompanhar uma consulta" e o tocador (estão no Fluxo da
consulta), os termos de dentro e os comandos `python base.py ...`, que a tela antiga mostrava no detalhe de cada
camada (contra a regra 9). O `painel.js` perdeu cerca de 370 linhas de código morto (o `blocosDaConsulta`, que o Fluxo
da consulta usa, ficou). **O teste:** a seção 3 do `test_painel_navegador.py` reescrita como o contrato novo e a parte
do celular (os arquivos abaixo da camada, a largura de 390 px); falhou antes do código (nenhuma camada na tela). Na
primeira captura, dois defeitos de desenho, corrigidos: o rótulo "↳ retidos" espremido sob o texto da seta (saiu: a
seta e o cartão já dizem) e, no celular, a seta para a Serving saindo da Quarentena. `verificar.py`: tudo ok.

## Andamento de 12/11, 22h (chat do Claude): a etapa 0 do docs/28 e a P1 (as correções pequenas)

**A apresentação passou para 30/11** (antes, 17/11). A etapa 0 foi feita como o `docs/28` pede: o repositório lido, o
`verificar.py` em "tudo ok" antes de qualquer mudança e o plano refeito até 30/11 (o `docs/27`, seção 6.5, no fim). O
Daniel decidiu: a variante experimental vira **RAG+C+V+P** agora (só o nome), e o modelo puro entra no chat numa
etapa própria (a P5, de 21 a 24/11, se as anteriores fecharem no prazo); a mensagem do chat no modo demonstração pode
mudar, com a linha 316 do `test_sistema.py` junto.

**A P1, com os testes antes do código.** (1) **"Consultas por dia" no fuso de quem olha:** o registro grava em UTC, e
a conta pegava os 10 primeiros caracteres do texto; às 21h40 de 12/11 em Brasília, as consultas do teste apareciam em
13/11. Agora o painel manda `?fuso=-03:00` (`fusoLocal()`, em `painel.js`) em todo pedido de `/admin/metricas`, e a
API (`metricas.ler_fuso` e `calcular(..., fuso=)`) converte cada instante para esse fuso antes de tirar o dia. Sem o
fuso, continua em UTC; um fuso mal escrito recebe 400. (2) **O nome da variante:** "Base com controles e papel do
valor (RAG+C+V+P)"; o id `base-com-papel` não muda, e o que o sistema responde também não. (3) **A mensagem do chat:**
"Modo demonstração: ... suba a API no modo execução". **Os testes:** `testes/test_metricas.py` (novo, no nível 4 do
`verificar.py`); no `test_painel_navegador.py`, a rota com o fuso, os pedidos do painel com o fuso, a tabela dos dias
no dia de Brasília e o nome RAG+C+V+P no seletor e na Configuração; as telas gravadas com o dobro de pixels.
**Os três falharam antes do código**, cada um pelo motivo certo. `verificar.py`: tudo ok. **Fica para o Daniel:** a
descrição da variante (a que aparece em Operação › Configuração) ainda diz "O artefato mais o controle do papel do
valor (C3) ... Experimental."

## Andamento de 08/11, 21h (chat do Claude): a etapa 2d, quarta rodada (o fluxograma da consulta)

O Daniel apontou que o Fluxo da consulta não tinha o fluxograma pedido. **Agora tem**: pergunta do usuário,
recepção, fila (com "várias máquinas" tracejado, desligado nesta fase), recuperação (BM25 e vetores fundidos pela
RRF, com a base de conhecimento ao lado e os trechos por fonte), contextualização (com a base externa tracejada),
geração (temperatura 0; "não consta" vai direto para retida), as validações V1 → V2 → V3 em sequência, a
consistência ("passa com 2 de 5") e o destino em dois: **liberada** ou **retida**, cada uma com o seu registro e a
retida com os motivos. O seletor acende o caminho de cada variante (modelo puro, RAG, RAG+V, RAG+C, RAG+C+V; as duas
que o chat não oferece aparecem sem números). A explicação fica ao lado, parada sob o topo enquanto a página rola (no
celular, logo abaixo da etapa), com os detalhes técnicos recolhidos. "Acompanhar uma consulta" e os exemplos mostram
onde uma consulta passou e onde parou; clicar numa linha de Consultas › Todas abre aqui. O gráfico da consistência
virou uma tabela dentro da etapa ("k de 5 repetiram"). **Os outros ajustes:** título mais perto do alerta, cartão
Consultas estreito, notas enxutas ("média de 3 por consulta", "modo demonstração"), o modo se chama demonstração ou
execução e aparece no Modelo do topo, "Por fonte" antes de "Por frescor", as camadas com as funções novas (Extração,
Conversão, Padronização, Validação, Consolidação, Disponibilização) e os números em trechos, a coluna "resposta", o
p90 explicado no cabeçalho, sem o máximo, e "Onde o tempo vai" refeito com as etapas do fluxograma. **Ficou para
decidir:** o "experimental" → "modelo puro" (a variante experimental é a RAG+C+V com o papel do valor, e não o modelo
puro). Achado de passagem: "Consultas por dia" agrupa pelo dia em UTC (depois das 21h de Brasília, a consulta cai no
dia seguinte). `verificar.py`: tudo ok.

## Andamento de 08/11, 20h30 (chat do Claude): a etapa 2d, terceira rodada (as abas reorganizadas)

O Daniel pediu a Visão geral enxuta e cada cartão na sua aba. **A Visão geral** ficou com os números ("Consultas"
sem nota, "Respostas entregues com a fonte"), as consultas por dia e a avaliação dos usuários. **Para onde foram os
outros:** "Por que não foi entregue" para Consultas › Todas; o tempo por variante e por etapa para Operação › Fila e
recursos (a sub-aba do desenho aprovado, com "A fila agora" tirada dos dados que o topo já usava); a consistência s
e "Dentro da Serving" para Consultas › Fluxo da consulta, uma aba nova. **Dados** ficou com três sub-abas: Fontes e
frescor (o "Por fonte" juntou-se aos cartões por fonte, que repetiam os mesmos dados, e recolhe como as camadas),
Camadas (cada camada e a quarentena recolhem e expandem na ordem do fluxo, e a escolha fica guardada) e Portões. Os
subtítulos pedidos saíram. No servidor, só o `onde` da verificação que falha (agora "portoes"), com o teste antes.
**A próxima é a 2f**: o fluxograma do Fluxo da consulta, desenhado primeiro. `verificar.py`: tudo ok.

## Andamento de 08/11, 18h (chat do Claude): a etapa 2d, segunda rodada

O Daniel aprovou trocar o título do alerta para "respostas lentas" (a linha do `test_sistema.py` que confere a
palavra mudou junto; as 106 perguntas não foram tocadas) e pediu mais dez ajustes. **O comando de terminal saiu de
todas as telas**, inclusive de dentro das sugestões do catálogo de diagnóstico: o terminal vai ser um console de
verdade no painel, como o do Databricks (etapa 12, com uma ADR antes, porque executar comandos pela web exige só o
administrador, uma lista fechada e a auditoria). A média de chamadas virou inteiro. **"Por que não foi entregue"**:
cada motivo diz o que barrou ("Barrada na consistência (C): as amostras discordaram da resposta"), porque "C ·
consistência entre amostras" parecia dizer que a consistência foi o problema. "Avaliação dos usuários", sem emojis.
A bronze diz que as 350 páginas são a soma dos 4 arquivos. **Um cartão novo, "Dentro da Serving"**: as dez etapas de
uma pergunta, da pergunta no chat ao registro, cada uma com o que faz e para quê, com os dois destinos (entregue com
a fonte, retida com o motivo); a versão interativa vem na 2f. O registro diz armazenamento, banco e nome (o caminho
só no mouse). Saiu o mapa das 112 unidades de Fontes e frescor. `verificar.py`: tudo ok.

## Andamento de 08/11, 17h (chat do Claude): o painel, etapa 2d (textos profissionais e cartões assertivos)

**O Daniel revisou as telas e listou cerca de 30 pontos.** Viraram três etapas: a 2d (textos e cartões, esta), a
2e (a ergonomia do Início e das Fontes) e a 2f (a Linhagem dos dados redesenhada, com o desenho primeiro). Decisões:
o https dos serviços locais vira uma etapa própria (até lá, "Endereço: http://… (só nesta máquina)", porque
escrever https num serviço que roda em http seria mostrar um endereço que não funciona); o registro em duas tabelas
(a 2g); o monitoramento com Prometheus + Grafana; o botão que inicia o chat pelo painel na etapa 13, com a ADR.

**O que mudou.** A entrada perdeu as dicas que soavam como falha de segurança (de onde vem a conta, onde fica o
segredo, o comando que lista as contas). Os alertas ganharam três partes: o que aconteceu, o impacto e como
resolver, com o botão "Verificar novamente" e o comando de terminal para copiar. "De pé" virou "em execução". Na
Visão geral, "Entregues" mostra o percentual e a divisão do resto, somando 100% pelo método dos maiores restos
(arredondar cada parte para baixo e dar os pontos que faltam às de maior sobra); as chamadas ao modelo explicam as
evitadas; saiu o "tempo do artefato"; as barras de cada dia ficaram lado a lado. Em Dados › Camadas, um fluxo da
captura à consulta, com a quarentena entre a silver e a gold (112 − 2 = 110) e as unidades retidas em frases.

**No servidor**, com o teste antes: os alertas com `impacto` e `comando`; o catálogo de diagnóstico completo (as
falhas técnicas, as avaliações negativas e a integridade não tinham entrada); a quarentena com a fonte, o título e o
texto; o resumo do portão da quarentena. **Dois testes antigos pegaram mudanças minhas**: o `test_robustez.py`
confere "congelad" no título do alerta de integridade (o título ficou "o código ou os modelos diferem da versão
congelada"), e o `test_sistema.py`, o protegido, confere que o alerta de lentidão começa com "artefato". O título
"artefato lento" ficou como estava, e trocá-lo depende do Daniel. `verificar.py`: tudo ok.

## Andamento de 08/11, 2h30 (chat do Claude): o painel, a identidade aprovada (só escuro) e o Início

**O que o Daniel apontou nas telas da etapa 2**, com razão: faltava a casa do Início, e as telas misturavam as abas
novas com a cara antiga, como se o trabalho do desenho tivesse se perdido. Não se perdeu: o desenho estava no Claude
Design e na seção 6 do `docs/27`, mas eu tinha deixado a identidade para a "2c" e adiado a aba do Início junto com a
página. Também tinha invertido os nomes das abas (o aprovado é só os ícones, com os nomes no Início). A etapa 2c veio
antes da 2b, junto com o Início, e o Daniel decidiu: **só o tema escuro**.

**A identidade, no painel inteiro.** As cores da seção 6.1 como variáveis do CSS (uma paleta só); Newsreader nos
títulos e Public Sans no resto, servidas pela própria API (licença OFL, com a licença ao lado em
`estatico/fontes-OFL.txt`); a medalha como símbolo; cartões com cantos de 16 px; o conteúdo centralizado. O cabeçalho
do desenho: o símbolo leva ao Início, a cápsula de API, Modelo, Chat e Fila fica no centro e, à direita, só a inicial,
que abre o cartão da conta (nome, e-mail, papel, Sair). Os títulos das partes viraram frases ("O que está de pé"), em
vez de repetir o nome da sub-aba.

**O Início** é a primeira tela depois da entrada: a data e a hora, o título que conta as consultas de hoje e as coisas
para conferir, o resumo em prosa, "O que fazer, em ordem" (os alertas da origem para a entrega, com a ação e os
"Detalhes técnicos"), a estante das fontes, os números do dia e os atalhos. **"Hoje" é o dia de quem olha**: o
registro grava em UTC, e às 22h de Brasília já é o dia seguinte em UTC. Por isso o navegador manda à API a 0h00 do
seu fuso (`/admin/metricas?desde=2026-11-08T00:00:00-03:00`), e a API compara instantes, não textos.

**No servidor**, com o teste antes: as fontes na lista fechada dos estáticos; o `?desde=` (sem o fuso, 400); a
mediana do tempo e o número de pessoas no resumo; os alertas do modelo, do chat e da integridade apontando para
Operação › Serviços; e dois textos do catálogo de diagnóstico que falavam do experimento e da Governança.

**Os testes novos**: o painel escuro com o sistema pedindo o claro; as duas fontes carregadas; o **contraste** de
cada cor de texto com cada fundo pela fórmula da WCAG 2 (a luminância relativa de cada cor e a razão
(L₁ + 0,05)/(L₂ + 0,05); o pior par ficou em 5,55:1, e o mínimo é 4,5:1); a cápsula no centro; o cartão da conta
pelo teclado; a casa; os nomes das abas; o Início inteiro; o "hoje" no fuso de Brasília (a consulta de 9h00 em
Brasília entra "desde 9h00" e sai "desde 9h00min01s"). `verificar.py`: tudo ok. **Fica para a etapa 6**: o botão de
período e o texto de cada alerta na linguagem de quem lê (hoje ele vem do servidor, com termos técnicos).

## Andamento de 07/11, 22h40 (chat do Claude): o painel, etapa 2 (as abas, a saída do experimento e "O caminho")

**As abas.** A barra lateral saiu. No alto, sob o cabeçalho, ficam seis abas, do geral ao detalhe: Visão geral,
Dados, Consultas, Operação, Governança e Ajuda (o mapa da seção 6.4 do `docs/27`; o Início vem na etapa 6 e a "Fila e
recursos", na 9). Cada aba tem o ícone e o nome. O botão ao lado (as setas) deixa só os ícones; o nome continua no
`aria-label` (leitor de tela) e no `title` (dica), e a escolha fica guardada no navegador. As sub-abas aparecem só nas
abas que têm mais de uma, e cada aba volta à última sub-aba aberta. A aba atual tem a cor, o negrito e um traço
embaixo, nunca só a cor. No celular, a barra rola de lado e abre com a aba atual à vista.

**O que mudou de lugar.** Os serviços de pé e as métricas para o Prometheus: Operação › Serviços (os estados do
cabeçalho levam para lá). As camadas e as verificações de cada uma: Dados › Camadas e portões. A ficha das fontes
(dono, vigência): Dados › Fontes e frescor, com os cartões e as 112 unidades. A antiga "Governança e observabilidade"
virou Governança › Usuários e acesso, Dados pessoais (a LGPD e a retenção) e Auditoria (a trilha e a política). **No
servidor mudou uma coisa só**, e o Daniel precisa saber: o campo `onde` de três alertas
(`plataforma/observabilidade/__init__.py`), que dizia "governanca", uma parte que não existe mais. A fonte vencida e a
fonte a revisar apontam para "fontes"; a verificação que falhou, para "camadas". O teste veio antes (seção 4 do
`testes/test_diagnostico.py`: cada alerta aponta para uma parte que existe no painel).

**O experimento saiu do painel** (commit `581e2fd`): o passo a passo, as perguntas e o resultado e as conferências.
Continuam em `pesquisa/` e no `python plataforma/linhagem/explorar.py`. Saíram também o código e o CSS que só eles
usavam, e os textos de Serviços que diziam "do experimento".

**"O caminho"** (a opção A): a tela separada da linhagem saiu, e o fluxograma é a tela única, da fonte à resposta.
Clicar numa camada (ou Enter nela) mostra, no painel ao lado, os arquivos dela: o que guarda, o tamanho, os campos, o
SHA-256 e a etapa que o gravou. Os arquivos do laboratório (o gabarito, a divisão, o τ e o teste) não aparecem.

**Os testes** (escritos antes, vistos falhando): as seis abas na ordem, com ícone e nome; as sub-abas de cada uma;
uma parte visível por vez; a volta à última sub-aba; o botão dos nomes, guardado depois de recarregar; o estado do
cabeçalho levando a Serviços; o botão "Dados" de uma conta levando a Dados pessoais; os arquivos de cada camada, pelo
mouse e pelo teclado; nenhuma página que role de lado no celular; a aba atual à vista no celular. O
`test_compartilhar.py` (o link só de leitura) navega pelas abas novas. `verificar.py`: tudo ok. Commits: `581e2fd`,
`b8c3193`, `25f35b4` e `06c1499`, no ramo `tcc18-plataforma`.

## Andamento de 07/11, 22h10 (chat do Claude): a interface aprovada

Depois da etapa 1, o Daniel achou o visual do painel "artificial" e pediu cinco direções a partir de sites de
referência (Linear, Vercel, Stripe, Stripe Press, Tableau, Tremor, Apple, Cuberto e outros). Das cinco (Trilho,
Medalhão, Painel analítico, Relatório do dia e Calmo e grande), ele escolheu o melhor de cada uma, e a combinação foi
revista três vezes: as abas horizontais com ícones e a casa do Início; a data sempre com a hora; os gráficos que
mostram os números ao passar o mouse e filtram a página ao clicar; o período com "Personalizado"; a exportação em CSV,
XLSX e PDF; uma tela própria para a fila; o processador e a memória de cada consulta; "Usuários atendidos" em
percentuais que somam 100%. **Aprovada às 22h10.** O desenho está no Claude Design ("Lastrea: cinco direções
visuais", página "A interface combinada"); a identidade, os princípios novos, o mapa do menu e a ordem revista das
etapas estão na seção 6 do `docs/27`. Fica para outra conversa: testar ao vivo as cinco variantes.

## Andamento de 07/11, 17h (chat do Claude): o painel, etapa 1 (o cabeçalho e os textos que sobravam)

**O cabeçalho** mostra só API, Modelo, Chat e Fila. Cada um é um botão com o ponto de cor e um ícone (✓, ✗, ! ou –),
nunca só a cor, e com a palavra da situação para o leitor de tela. O detalhe fica numa dica (`role="tooltip"`, a
descrição do botão): desde quando a API está no ar, o modo, a hora da última atualização, os modelos do Ollama, o
endereço e as contas do chat, quantos esperam na fila e em quanto tempo ela esvazia (o que resta da consulta em
andamento somado ao custo estimado de cada uma na fila). A dica aparece com o mouse e com o foco do teclado, e o Esc a
fecha (WCAG 1.4.13). O clique leva aos cartões da visão geral. Os botões ficam fixos no HTML, e o JS só troca o
conteúdo, para que a atualização de 20 em 20 s não tire o foco de ninguém. **Saíram** "Administração", a caixa "ao
vivo" (o painel atualiza sempre e para com a aba escondida) e a pílula do número de consultas. **As referências ao
texto do TCC saíram** da entrada, da Ajuda, da explicação do *s*, do "No TCC: seção…" de cada caixa do fluxo e das
descrições de duas variantes (`plataforma/configuracao.py`; o chat mostra as mesmas frases). As partes do experimento
saem inteiras na etapa 2.

**A falha intermitente do teste do navegador**, reproduzida: com `/admin/metricas` atrasada 1,5 s, o "atualizado às"
vinha vazio todas as vezes. O painel mostra a tela antes de as métricas chegarem, e o teste lia na hora. O teste
agora espera (`expect`); com o mesmo atraso, passa. **Os testes** (escritos antes, vistos falhando): os quatro
estados, a dica no mouse, no teclado e no Esc, nada de "ao vivo" e nenhuma citação do texto do TCC na entrada, no
cabeçalho, na visão geral, na configuração, no fluxo, nas consultas, nos usuários e na governança. `verificar.py`:
tudo ok.

## Andamento de 07/11, 16h45 (chat do Claude): o painel como produto final, etapa 0 (o inventário e o plano)

O Daniel colou o prompt do doc 26 numa conversa nova e pediu a etapa 0. Os três ramos foram conferidos pela data: o
`tcc18-plataforma` é o mais atual; o `main` tem o mesmo conteúdo; os dois commits do `tcc16-objetividade` fora dele
já estão aplicados. `verificar.py`: tudo ok. Achados: o desenho de 07/11 nunca foi implementado (os textos que a
etapa 1 manda tirar estão só nele); quatro coisas da API sem tela (o frescor, a fila inteira, todas as violações e as
falhas na ordem de correção); e a causa da falha intermitente do teste do navegador (ele lê o "atualizado às" sem
esperar). **Aprovado às 16h41:** o mapa novo do menu, a ordem das etapas com a 2b (a divisão do CSS e do JS em
arquivos, adiantada da etapa 7) e o painel sempre ao vivo. Tudo em `docs/27_PAINEL_PRODUTO_FINAL.md`. Falta saber a
data da defesa, que decide o que vai ao `main` antes dela.

## Andamento de 07/11, madrugada (chat do Claude): o guia de estudo, a raiz organizada e a proposta do painel

**O guia de estudo do TCC 24** (Claude Docs, "Guia de estudo do TCC 24"), pedido do Daniel às 00h08: o TCC em 2
minutos; cada seção (1 a 5) explicada, com os números e as perguntas que a banca pode fazer; as contas passo a passo
(RRF, entropia, *s*, precisão e risco, *G*, *bootstrap*, permutação, custo, poder e a sequência H1 → H2), cada uma com
os números da p076 ou do teste; onde está cada coisa (do texto ao arquivo); e 14 perguntas difíceis com a resposta
honesta.

**A raiz organizada** (pedido das 00h10; resposta: "Tudo, inclusive CLAUDE.md"): o `CLAUDE.md`, o `COMECE_AQUI.md`,
o `COMO_EXECUTAR.md`, o `CONTEXT.md` e os dez `_rodar_estudo2*` foram para `historico/raiz/`, sem mudar uma linha; na
raiz ficaram o `README.md`, o `requirements.txt`, o `.gitignore` e o `.gitattributes`. O `README.md` foi reescrito como
porta de entrada (o TCC 24 entregue, o estudo 2 como trabalho futuro, os ramos, cada seção do TCC 24 no repositório, a
instalação e as regras que estavam no `CLAUDE.md`). As referências aos arquivos movidos foram atualizadas; o
`texto/LEIA-ME.md` registra o TCC 23 e o TCC 24. `verificar.py`: tudo ok. PR #20 no `main`. **Consequência:** o Claude
Code não lê mais as instruções sozinho ao abrir a pasta (ele lê o `CLAUDE.md` da raiz); as regras estão no README,
seção 5.

**O painel: a revisão de usabilidade e a proposta** (pedido das 00h12; "Revise e proponha": nada muda no código antes
da aprovação). As telas foram gravadas pelo `testes/test_painel_navegador.py` (`LASTREA_TELAS`) e comparadas com o TCC 24.
A proposta está num desenho (Claude Design, "Painel da Lastrea: proposta de redesenho"), com três telas: a visão geral
pelo caminho dos dados, uma consulta com o quê, quando e onde, e os dados das fontes à Gold. Os achados, em ordem de
gravidade:

1. o menu não segue os conceitos do TCC 24 (camadas, portões, linhagem, governança): "a base de conhecimento" e
   "controles" são nomes do TCC 15 a 17;
2. o que foi feito no TCC 20 quase não aparece: o frescor das fontes (`/admin/frescor`) não tem tela; da fila, só o
   número de quem espera (sem a ordem, o custo estimado nem as respostas degradadas); e todas as violações só aparecem
   no detalhe de uma consulta;
3. a visão geral responde "está de pé?", e não "o que falhou, quando e onde": os alertas não vêm na ordem de correção;
4. no fluxo, o seletor de variante e a consulta acompanhada podem discordar (a pílula RAG marcada com uma consulta
   RAG+C+V), e "T = 0,7" (a temperatura) confunde com o τ;
5. a governança mistura texto do Prometheus e a política com as tabelas do dia a dia;
6. o teste do navegador falhou uma vez com a máquina ocupada (o "atualizado às" ainda vazio): uma espera a acrescentar.

O que espera o Daniel: aprovar, mudar ou recusar cada tela; depois, o código com teste antes.

## Andamento de 06/11, 23h55 (chat do Claude): o TCC 24 entregue à banca; o estudo 2 vira trabalho futuro

**O Daniel entregou o TCC 24 à banca em 06/11, às 23h55** (ramo `tcc18-plataforma`, commit do TCC 24; `texto/TCC_24.pdf`,
30 páginas). As versões 21 a 24, da mesma noite, seguiram as correções dele, frase a frase: linguagem simples, H1 e
H2, a Figura 1 redesenhada (com a quarentena da resposta reprovada), os quadros dos erros, das três medidas, das
medidas da avaliação e do que a Lastrea registra, e o Resumo com contagens. Para caber nas 30 páginas, a seção da
fila (2.7 e 4.3 do TCC 20) saiu do texto; o código dela continua (`plataforma/servico/fila.py`, `test_fila.py`).

**Decisão do Daniel (23h55): o foco agora é entender todo o TCC, organizar os diretórios e os arquivos e melhorar o
painel do administrador. O estudo 2 fica para melhorias futuras** (não roda antes da defesa). Pendentes do texto,
para uma versão depois da banca: as figuras do PROV (2.3), dos conceitos do LLM (2.4), das métricas (2.6) e do
desenho das avaliações (3.5), e exemplos do Quadro 2 para um leitor sem base em matemática.

## Andamento de 06/11, tarde (chat do Claude): o TCC 20, a fila, a degradação graciosa, o frescor e todas as violações

O Daniel pediu (00h48, reenviado às 10h33) o estudo do que os clássicos e o estado da arte fazem para a fila com
prioridade e para a degradação graciosa num computador só, o código do que não depende da análise dele nem do estudo
2, e o TCC 20 já começado. Tudo em `docs/25_TCC20_FILA_DEGRADACAO_FRESCOR.md`.

**O código** (testes antes; `test_sistema.py` igual nas 106; `verificar.py` em "tudo ok"):
- todas as violações no relatório, com a decisão do `base.validar`; a V3 "não conferida" quando depende da V1 ou da
  V2; o diagnóstico na ordem de correção (`test_violacoes.py`). Nas 106 perguntas, nenhuma resposta teve duas
  violações independentes;
- a fila com prioridade (`plataforma/servico/fila.py`): custo estimado pelo contexto (26,1 s + 0,0119 s por
  caractere, *r* = 0,75), chave `custo + 0,1 × chegada`, recusa antecipada; os degraus da degradação (só a validação
  com fila longa; a gravação com o modelo fora do ar; o disjuntor) (`test_fila.py`; o `test_sistema.py` e o
  `test_robustez.py` mudaram no trecho do Ollama fora do ar e da desistência na fila, de propósito);
- o GET condicional na recaptura e o frescor por fonte no painel (`/admin/frescor`); o aviso de mudança por webhook
  (`POST /admin/fontes/{fonte}/avisar`) (`test_recaptura.py`);
- a simulação da fila (`operacao/ferramentas/fila/simular.py` → `simulacao.json`): a prioridade rende 3% de espera
  média com a banca junta; sem envelhecimento, a espera máxima chega a 9 h numa sessão longa; só com a validação, a
  espera da banca cai 24%.

**O TCC 20** (`texto/LEIA-ME.md`, registro de 06/11, tarde): 2.7 Filas e Degradação Graciosa; o frescor em 2.3; a
fila, os degraus e todas as violações em 3.2; 4.3 Operação, com a Tabela 3; 9 referências novas, conferidas na fonte.
Para caber nas 30 páginas, saíram três figuras, três quadros e a tabela do gabarito, com o conteúdo no texto. **30
páginas, a última com 86%.** Espera a análise do Daniel e o estudo 2.

## Andamento de 06/11, 1h (chat do Claude): o TCC 19, 30 páginas e sem glossário

O Daniel soube que o documento **pode ter até 30 páginas** e **não pode ter glossário**, e pediu o TCC 19: revisão
completa como leitor da banca, texto mais fluido, mais figuras e tabelas e os conceitos difíceis explicados no
próprio texto. Pediu também (00h10) para **não pôr a tela do painel**, que vai ser refeita. Avaliado o risco de mostrar
uma "versão anterior", a tela ficou de fora: a Figura 5 (a linhagem PROV) já mostra o mesmo caminho, sem depender da
interface, e o texto descreve o painel pelo que ele faz.

**O TCC 19** (ramo `tcc18-plataforma`; `texto/LEIA-ME.md`, registro de 06/11): cada termo definido na primeira vez
em que aparece; exemplos resolvidos (RRF, entropia semântica, *s*(*x*), AURC e *G*, ponto flutuante, tamanho da
amostra e poder, variação do custo); 11 quadros (6 novos), a figura das buscas de volta, a Equação do custo na 2.6
(a 4.2 a citava antes da hora) e a seção 4.4, Limitações e Ameaças à Validade. Os exemplos do Quadro 10 (p021, p104,
p072 e p074) vêm da `linhagem.json`; as nove verificações do Quadro 7, de `plataforma/portoes/dados.py`; o poder e o
*n* ≈ 314, do `pesquisa/contas/EQUACOES.md`, seção 8. **30 páginas, a última com 84%** (LibreOffice); 60 citações para
60 referências. O `painel.js` ganhou o rótulo "Diagnóstico" e a explicação com maiúscula (o `test_painel_navegador`
passa).

**Para o TCC 20** (pedidos do Daniel em 06/11, 00h17 e 00h28; ainda não aplicados):
1. **Barrar com todas as violações.** Hoje a validação da entrega reprova pela primeira regra violada (V1 → V2 → V3) e
   registra um motivo só. No exemplo do Daniel (um domínio de software, com o banco vazio e o proxy reverso errado),
   o segundo problema só apareceria na pergunta seguinte. Proposta: conferir todas as regras, registrar todas as
   violações e dar no diagnóstico a causa e a sugestão de cada uma, em ordem de prioridade (a que bloqueia as outras
   primeiro), perguntando ao engenheiro qual resolver antes. A decisão não muda (uma violação já barra); o
   `test_sistema.py` tem de continuar igual nas 106 perguntas.
2. **Frescor das fontes.** As fontes do experimento são arquivos fixos de 11/10 (e assim ficam: é a base avaliada). Para
   a Lastrea na internet, com a banca perguntando na defesa: uma base *operacional* separada, atualizada pela
   recaptura diária (R1, com GET condicional e SHA-256) e por API onde houver (R2, o Banco Central); webhook só onde a
   fonte oferecer (as quatro de hoje não oferecem). O painel mostra a data da última captura, o frescor e as unidades
   em reconferência. Riscos: na CPU, de 1,5 a 2,5 min por pergunta, com fila se várias pessoas perguntarem juntas; a
   exposição pede HTTPS e login, e as contas da banca quem cria é o Daniel.
3. **A Lastrea ao vivo na defesa, com fila** (decisão do Daniel em 06/11, 00h40): a banca pergunta de verdade, e, se
   demorar, os usuários entram numa fila em que as perguntas "mais leves" têm prioridade, pensando em alta
   disponibilidade. Notas para o desenho: (a) o custo de uma pergunta só se conhece em parte antes de rodar; a
   estimativa barata é o tamanho do contexto que a busca monta (57% do tempo é a leitura do contexto) e se a pergunta
   já foi feita (resposta em cache, com a mesma base); (b) "a mais curta primeiro" deixa a pergunta pesada esperando
   para sempre, então a prioridade precisa de envelhecimento (quem espera ganha prioridade); (c) o Ollama na CPU
   atende uma geração por vez, então a fila é a forma honesta de dar a cada um a sua posição e o tempo estimado;
   (d) alta disponibilidade, num notebook só, não existe no sentido estrito (não há segunda máquina); o que dá para
   ter é degradação graciosa: verificação de saúde, tempo-limite e, se o modelo cair, o aviso claro e o modo de
   reprodução para as perguntas já gravadas.
4. **O que não coube no TCC 19** volta como candidato: o quadro do ambiente de execução, o dos pontos de extensão e
   a coluna de exemplos da Tabela 1 (`texto/LEIA-ME.md`, registro de 06/11).
5. **A avaliação minuciosa do TCC 19 pelo Daniel** (06/11): as anotações dele entram no TCC 20, frase a frase.

## Andamento de 05/11, 23h (chat do Claude): o TCC 18 e a reorganização pelos conceitos

O Daniel aprovou o doc 24 (a Lastrea como **plataforma de qualidade de dados com rastreabilidade**; a corretora como
domínio de aplicação) e pediu o TCC 18 para entregar em 06/11, e o código reorganizado num ramo.

**O TCC 18** (ramo `tcc16-objetividade`, commit `3ef8de9`; `tcc/LEIA-ME.md`, registro de 05/11):
- título, pergunta, objetivos e seções 1 a 5 reescritos (doc 24, seções 4 a 6); H₁ e H₁′ sem mudança;
- quatro figuras novas (o mapa da plataforma, o ciclo de DataOps, a linhagem PROV da p076 e a matriz de detecção),
  o Quadro 4 (os portões, a natureza, a ação e a sugestão do catálogo) e o Quadro 3 refeito (plataformas de dados e
  barreiras de LLM); saem a figura das buscas, o fluxograma, o quadro do ambiente e a Tabela 4 (vira a Figura 6);
- a rastreabilidade, descritiva (`rastreabilidade.py`, só leitura da linhagem congelada): 106 de 106 perguntas e
  742 chamadas com a cadeia completa; os 24 erros de RAG no teste localizados (15 na leitura do modelo, 9 sem base,
  0 na busca); 9 barrados (V3 4, V1 3, V2 1, C 1);
- 8 referências novas, conferidas na fonte; 25 páginas, a última com 91% (LibreOffice); 53 citações para 53
  referências; glossário com 99 termos. O `.pdf` e o `.docx` foram para a pasta do Daniel e para a conversa.
- **O Google Drive não recebeu os arquivos:** a ferramenta do Drive da conversa só aceita o conteúdo dentro da
  chamada, e o PDF de 1,7 MB não cabe. O Daniel sobe à mão.

**A reorganização** (ramo `tcc18-plataforma`, a partir do `3ef8de9`): `sistema/` → `plataforma/`, por conceito
(`camadas/`, `portoes/dados.py` e `portoes/entrega/`, `linhagem/`, `observabilidade/`, `diagnostico/`, `governanca/`,
`servico/`, `api/`, `chat/`, `painel/`); `dominio/corretora/` (a política e a Selic); `experimento/` →
`pesquisa/estudo1/` (34 arquivos, só renomeados: o nível 0 confere os mesmos SHA-256); `experimento2/` →
`pesquisa/estudo2/`; `estudo/` → `pesquisa/contas/`; `tcc/` → `texto/`; `executar/` → `operacao/`. As importações
viraram absolutas (`plataforma.*`), e o `governanca.verificacoes` mora em `portoes/dados.py` (a governança o
reexporta). Novo: o **catálogo de diagnóstico** (`plataforma/diagnostico/`), com a causa, a sugestão e a evidência de
cada falha, no painel (alertas, verificações e o "Não encontrei" do passo a passo), e o `testes/test_diagnostico.py`.
O passo 1 leva sozinho, uma vez, `sistema\.env`, `sistema\chat\.env` e `sistema\dados` para `plataforma\`.
O `verificar.py` termina em "tudo ok" na nuvem, com os cinco testes do estudo 2 pulados: o estudo 2 roda no
`tcc16-objetividade` até a rodada única (doc 24, seção 11.1).

**Pendências do Daniel:** exportar o PDF pelo Word e conferir as 25 páginas; subir ao Drive; a conferência e a rodada
do estudo 2 no `tcc16-objetividade`; depois, rodar o `verificar.py` no `tcc18-plataforma` em `C:\Lastrea` e decidir o
*pull request* para o `main`.

## Andamento de 02/11, 19h (chat do Claude): a Lastrea de pé em C:\Lastrea, com o modelo de verdade

O Daniel rodou no notebook, no ambiente novo (`C:\Lastrea\venv`, Python 3.13.14):
- **o `verificar.py`:** tudo ok, inclusive o teste do Ctrl+C no Windows. O teste do navegador foi pulado, porque o
  Playwright não está no ambiente novo; é opcional;
- **os cinco passos:** chaves, Ollama (qwen2.5:3b e bge-m3, mais os dois modelos do estudo 2), API, chat e navegador;
- **uma pergunta pelo chat, de ponta a ponta:** `consulta 1 · base-com-controles · validacao:sem_ancoragem ·
  pessoa:… · 1 chamadas · 102 s`. A V3 barrou a resposta gulosa, e o curto-circuito poupou as 5 amostras. Os 102 s
  incluem carregar o modelo na memória, o que só acontece na primeira pergunta. O log já sai sem a pergunta e sem o
  e-mail (lote 6).

A pendência 21 fica feita. Próximo, do Daniel: a conferência do estudo 2.

## Andamento de 01/11, 22h (chat do Claude): a mudança para C:\Lastrea, feita

O Daniel rodou o `mudar_de_pasta.ps1` várias vezes, e cada parada foi um defeito do script, não do computador dele:
1. a faxina do Git no OneDrive;
2. o ramo `main` aberto, comparado com o ramo de trabalho;
3. o Python sem o lançador `py` (é o 3.13 da Microsoft Store);
4. a chamada de dentro de `C:\Lastrea`.

Resultado: `C:\Lastrea` clonado, os dois `.env` e `sistema\dados` copiados e conferidos byte a byte, e o `.venv` criado e
instalado. O `verificar` passou em 22 de 23; o 23º era o código de saída do Ctrl+C no Windows, que varia com o Python
instalado mesmo com a API fechando certo. O teste agora aceita, no Windows, o registro "Finished server process".

**Lição:** para uma tarefa de uma vez só, o caminho manual curto, de seis comandos, teria sido melhor que o script com
conferências. O `COMO_EXECUTAR.md`, seção 1, agora traz o caminho curto. A pedido do Daniel, o `mudar_de_pasta.ps1` saiu do repositório (fica no histórico do Git).

## Andamento de 30/10, 23h (chat do Claude): a Equação 8, a mudança para C:\Lastrea e a Lastrea pela internet

O Daniel aprovou (19h41) as duas propostas do texto e pediu a mudança de pasta e o compartilhamento pela internet.

1. **Texto (TCC 17).**
   - **4.3:** a troca entre os dois erros virou a Equação 8, o custo *C*(*k*, τ) = *c*~FP~·FP + *c*~FN~·FN, minimizado
     sobre a configuração e o limiar (pesquisa operacional; Chow, 1970, nova referência). O "4/9" que já estava no texto
     agora é deduzido: de RAG para RAG+C+V, FP 24 → 15 e FN 25 → 29. Com FN, e não com as "abstenções indevidas" da
     calibração, o 4/9 fica certo, e o τ não muda, porque na validação o FP é constante. A conta está no
     `estudo/EQUACOES.md`, 9.2.
   - **Seção 5:** a frase de generalidade (os controles não dependem do mercado financeiro).
   - **Para caber nas 25 páginas:** o parágrafo das bases de mercado ficou mais curto, saiu da seção 5 a frase da
     recaptura (já está na 3.2) e a Tabela 4 tem colunas equilibradas. Resultado: 25 páginas, a última com 99%;
     54 citações para 54 referências.
   - **Glossário (90 termos):** o τ explicado (o que é e de onde vem), o custo da decisão e a pesquisa operacional.
2. **A mudança de pasta.** `executar/0_mudar_de_pasta/mudar_de_pasta.ps1` muda a pasta oficial para `C:\Lastrea`, com o
   ambiente em `C:\Lastrea\.venv`. Antes de copiar, confere que tudo está no GitHub. Depois clona, copia o que o Git
   não guarda (os `.env`, `sistema\dados`), cria o ambiente, instala e roda o `verificar`. Só apaga o `C:\venvs\tcc` e a
   pasta antiga com "tudo ok" e um "s" do Daniel. A sintaxe foi conferida no PowerShell 7. A documentação foi
   atualizada para o caminho novo. PROTOCOLO, seção 9: uma linha de 30/10 (o ambiente muda antes do selo).
3. **A Lastrea pela internet.** Um túnel gratuito da Cloudflare (Quick Tunnel, sem conta): `subir_chat.py --publico` e
   `executar/6_compartilhar/compartilhar_painel.py`. O painel público só lê, com três travas:
   - a vitrine da porta 8010, que recusa a senha e a chave;
   - a sessão de papel "leitor", com 403 nas ações;
   - a máscara dos e-mails.

   Testado em `testes/test_compartilhar.py` (nível 4), inclusive num Chromium.
4. Um teste instável corrigido: o `test_painel_navegador.py` apertava as teclas antes de o passo a passo carregar
   (falhou uma vez no verificar das 20h; agora espera, com até 10 tentativas).

`verificar.py`: tudo ok.

## Andamento de 30/10, 22h (chat do Claude): os ramos no main e o lote 6 (segurança, LGPD e robustez)

**Ramos.** O Daniel pediu (18h53) para levar ao `main` o que estivesse certo. O `main` não tinha conteúdo próprio
(só os merges dos PRs #1 a #3), então o PR #4 levou todo o `tcc16-objetividade` para lá; os dois ficaram iguais. O
ramo `estudo2-desvio3-proposta` já estava inteiro no de trabalho (a proposta do desvio 3 foi aceita em 25/10).
O stash antigo do notebook (`tempo=10` no `comum.py`, já substituído pelo commit f5a4d12) foi apagado. O TCC 15
impresso (commit `4a78c55`, doc 14) não estava em ramo nenhum: ganhou a tag `tcc15-impresso` no notebook. Ficam com
o Daniel duas ações que o acesso da nuvem ao GitHub não permite: enviar a tag e apagar o ramo velho no site. O
CLAUDE.md agora diz que o `main` recebe o ramo de trabalho por PR a cada lote.

**Lote 6.** A parte livre, adiantada (doc 21, lote 6, com a tabela do que mudou). Os 17 arquivos do fecho do estudo
2 não foram tocados e não importam nenhum dos arquivos alterados. `testes/test_robustez.py` (novo, no nível 4)
escrito antes das correções. `verificar.py`: tudo ok.

## Andamento de 30/10, noite (chat do Claude): o lote 5, os ADRs e os diagramas

Adiantado para não disputar a CPU com a rodada: 17 ADRs em `docs/adr/` e seis diagramas Mermaid em
`docs/diagramas/` (componentes, uma pergunta em sequência, fluxo de dados, os estados do estudo 2, a implantação no
notebook e o modelo de domínio). Só descrevem o que existe; nenhuma decisão mudou. Detalhe no doc 21, lote 5.
Nada no texto do TCC, no experimento ou no código mudou; `verificar.py`: tudo ok.

Duas perguntas do Daniel (30/10, 18h17), respondidas no chat: **não** mudar o domínio para *pipelines* de engenharia
de dados nem reescrever o TCC como Pesquisa Operacional (o experimento, o gabarito e o congelamento são do domínio
atual; mudar agora invalida o que está medido). Propostas no lugar, esperando a aprovação dele: uma frase de
generalidade na seção 5 e um parágrafo com uma equação que formaliza a entrega como decisão de custo mínimo
(c_e · erradas + c_a · abstenções indevidas, sobre τ e a configuração).

## Andamento de 30/10, 1h (chat do Claude): o lote 4, o CONTEXT.md e os nomes do texto na tela

O `CONTEXT.md` (na raiz) é agora a fonte única dos nomes e dos números: o nome do texto × a chave do código, os 10
grupos de termos, os nomes que não usar e de onde vem cada número (com os quatro tempos definidos). O painel, o
explorador, as ferramentas e o chat passaram a mostrar os nomes do texto (V, C, P; LLM a RAG+C+V; com/sem resposta na
base); as chaves dos dados não mudaram. Detalhe no doc 21, lote 4. `verificar.py`: tudo ok.

## Andamento de 29/10, 23h (chat do Claude): o lote 3, a documentação aponta para o TCC 17

O Daniel aplicou à mão as duas frases no Google Doc (conferido pelo conector: as duas estão lá, sem comentários
ainda). Em seguida, o lote 3 do doc 21, já para o TCC 17: o detalhe está no doc 21, na seção do lote 3. Nada no
texto do TCC, no experimento ou no código mudou; `verificar.py`: tudo ok.

## Andamento de 29/10, 19h (chat do Claude): as três decisões aplicadas (texto, rede, painel)

O Daniel aprovou às 18h23 as três propostas do doc 23 e do andamento anterior:

1. **Texto (TCC 17):** o Quadro 4 diz "143 s em média (57% leitura; 18% conexão local)". **Correção do número
   sugerido antes:** os "~14 s" valiam só para o piloto; o Quadro 4 é das 106 perguntas, em que a conexão foi 25,9 s
   de 142,6 s (18%), conferido na bronze (`segundos` − `total_duration`) e explicado no `estudo/EQUACOES.md`, 6.1
   (os "outros" 26,5 s da decomposição eram isso). Uma 1ª forma, mais longa, quebrava a célula em duas linhas e
   levava a Figura 6 para a página seguinte (26 páginas); a forma curta deixa 25, a última com 91%. Na seção 5,
   uma frase: as camadas já são tabelas Delta, portáveis para o Spark, e a recaptura, para uma ingestão orientada a
   eventos de mudança. 53 citações para 53 referências.
2. **O chat na rede local:** `python executar\4_chat\subir_chat.py --rede` sobe o Open WebUI em `0.0.0.0`, acha o
   IPv4 do notebook na rede (sem internet), põe esse endereço no `WEBUI_URL` e no `CORS_ALLOW_ORIGIN` e mostra o
   comando do firewall (só rede privada), que o Daniel roda uma vez. A API e o painel continuam em 127.0.0.1.
   Testado no `test_executar.py`; o passo a passo está no `executar/4_chat/LEIA-ME.md`.
3. **O painel, redesenhado no código atual** (caminho A do doc 23): uma família de letra (a do sistema), uma cor de
   destaque, o menu claro com ícones e sem números, o topo e o menu fixos, indicadores com rótulo curto e nota, os
   textos de abertura mais curtos, uma parte nova, "Configuração" (as camadas, os parâmetros, as variantes e os
   algoritmos, que alongavam a visão geral), e o celular com indicadores em duas colunas. Os testes de navegador
   (CSP, XSS, teclado, celular no escuro) passam, agora com as 12 partes.

`verificar.py`: tudo ok.

## Andamento de 29/10, 18h (chat do Claude): o Ollama sem janelas, a API pronta, e um achado sobre o tempo

**Os dois defeitos que o Daniel achou ao subir a Lastrea** (commit `f5a4d12`):

- **Um monte de janelas de cmd:** o passo 2 abria o `ollama serve` sem console nenhum (`DETACHED_PROCESS`). Ao
  subir, o Ollama abre programas por dentro (um para cada placa de vídeo que testa, um por modelo carregado), e cada
  um, sem console para herdar, ganhava uma janela nova. Agora o Ollama sobe com um console invisível
  (`CREATE_NO_WINDOW`), que os filhos herdam. O passo espera até 3 min: no notebook, o teste das placas de vídeo
  levou 2 min em 29/10 (`ollama.log`). Abrir o Ollama à mão antes do passo 2 também funciona.
- **"ainda subindo" sem fim:** a `/saude` da API pergunta ao Ollama por `http://localhost:11434`. No Windows,
  `localhost` tenta primeiro o IPv6 (`::1`), que o Ollama não escuta, e o Windows só desiste depois de ~2 s; aí vem
  o IPv4. A `/saude` levava mais de 2 s, e o passo 3 esperava só 2 s por resposta. O Daniel resolveu subindo a
  espera para 10 s; a causa foi corrigida trocando `localhost` por `127.0.0.1` nos passos (`executar/comum.py`,
  `local` e `carregar`; o passo 3 passa `LASTREA_OLLAMA` à API). A espera ficou em 5 s. A mudança local do Daniel
  ficou guardada no notebook (`git stash list`). Nada congelado mudou: o padrão continua `localhost` em
  `sistema/configuracao.py`, e a rodada do estudo 2 usa o mesmo endereço do estudo 1.

**O achado, para o texto (precisa de aprovação):** o mesmo atraso estava no experimento. Na bronze
(`respostas.jsonl`, 748 chamadas), a diferença entre o tempo de parede (`segundos`) e o tempo do Ollama
(`total_duration`) nunca fica abaixo de 2,0 s: em 14/10 (piloto), ~2 s por chamada (10% do tempo); de 15/10 em
diante, ~4 s (20%), porque cada chamada passou a consultar também o processador (`/api/ps`). Os acertos e os erros
não mudam (o modelo recebe o mesmo pedido); só o tempo medido inclui a conexão. Sugestão para o Quadro 4: "143 s
em média, dos quais ~14 s de conexão local no Windows". Para confirmar no notebook, com o Ollama aberto:
`python -c "import time,urllib.request as u;[print(h, round((lambda t:(u.urlopen(f'http://{h}:11434/api/tags').read(), time.time()-t)[1])(time.time()),2)) for h in ('localhost','127.0.0.1')]"`.

**Os modelos do estudo 2 na documentação:** `llama3.1:8b` (o gerador) e `gemma2:9b` (o 2º conferente), com a
família, o papel, o tamanho e por que não precisam ser baixados de novo (`COMO_EXECUTAR.md`, seções 0 e 3); o passo
2 mostra se estão baixados, sem exigir.

**Os commits 895a987 e 8bc7652 (perguntados pelo Daniel):** são dele, de 26 e 27/10, e já estão juntos no histórico
(o `7a741e0` os juntou). O primeiro trouxe os dados da geração do estudo 2 (as candidatas, as filtradas, o 2º
conferente e os diários), que o protocolo exige no Git. Nada a apagar nem a juntar.

**O OneDrive:** não causou os dois defeitos acima, mas um repositório Git dentro dele corre riscos (o OneDrive
trava um arquivo enquanto sincroniza e o Git falha; conflitos viram cópias duplicadas; durante a rodada única, ele
sincronizaria o `respostas.jsonl` a cada gravação). Recomendação: mover para `C:\dev\Lastrea` antes da rodada
(02/11), mantendo uma cópia das duas pastas fora do Git e sem como regenerar (`ferramentas\lakehouse\historico` e
`ferramentas\recaptura\capturas`) no OneDrive.

**As análises pedidas** (Spark, Iceberg, Kafka, *streaming*, o chat na rede local, o design do painel): doc 23.

## Andamento de 29/10, 14h40 (chat do Claude): a conferência do estudo 2 numa janela

O Daniel pediu o caminho crítico primeiro, e a conferência "em tkinter mesmo", como a página de conferência do
estudo 1. Feito, sem tocar em nada congelado:

- `ferramentas/estudo2/conferir_janela.py`: uma janela (tkinter, Python puro, vem com o Python do Windows). Mostra a
  pergunta, a resposta proposta, o original inteiro (pelo extrator do `experimento/conferir.py`, não pela base) com o
  segmento que tem o valor marcado (98 de 98 candidatas com valor), a busca nas 4 fontes e, no estrato C, onde os
  termos-chave aparecem (■ no recorte, □ fora). Um botão por decisão e por motivo padronizado (`COMO_EXECUTAR.md`,
  seção 9). Grava no `experimento2/conferencia.jsonl`, no formato do `estudo2.py conferir`.
- **O 2º conferente fica oculto até a primeira decisão** de cada candidata, para as duas conferências serem
  independentes; ao rever, ele aparece, e o filtro "divergências" lista as 48 em que ele discordou da resposta
  proposta. Trocar uma decisão acrescenta uma linha (vale a última, como no `selar`).
- `--estudo1`: as 13 divergências do 2º conferente no gabarito do estudo 1, em `experimento2/conferencia_estudo1.jsonl`
  (o gabarito congelado não muda). Observação, para o Daniel conferir: as 13 são do tipo prazo, e em 12 o 2º
  conferente respondeu o número sem a unidade ("20" para "20 anos"); a 13ª é "semestralmente" para "6 meses".
- `testes/test_conferir_janela.py` (nível 4 do `verificar.py`): o formato, as recusas (correção sem valor do tipo,
  correção no estrato C, descarte sem motivo), a troca de decisão, a marca do valor, o modo do estudo 1 e o `selar`
  de ponta a ponta numa pasta temporária (88 A + 32 C, com as correções). A janela foi aberta num Linux sem tela
  (Xvfb): teclas, filtros, aviso e fim conferidos.
- Registrado na seção 9 do `PROTOCOLO.md` como reforço da ferramenta, não do método (o `conferencia.jsonl` estava
  vazio). Atualizados: `experimento2/LEIA-ME.md`, `ferramentas/estudo2/LEIA-ME.md`, `COMO_EXECUTAR.md` (seção 9),
  doc 13 e o `verificar.py`.

## Andamento de 29/10, 15h (chat do Claude): o TCC 17 aplicado

- **O que entrou.** O doc 22 aplicado com as escolhas do Daniel:
  - tudo aprovado;
  - o Quadro 1 dividido;
  - as Figuras 1 e 2 de antes **mantidas** na 3.2, mais a da gulosa;
  - o TCC 17 no Google Docs.

  Novo ao longo do trabalho: a decodificação gulosa definida na 2.1, a pedido do Daniel às 13h56. O nome vem dos
  algoritmos gulosos (Prim e Dijkstra em grafos), com Cormen et al. (2009), referência nova conferida pelo ISBN
  978-0-262-03384-8. O verbete do glossário foi refeito, e o glossário ganhou o termo "Poder do teste (1 − β)".
- **Para caber em 25 páginas:**
  - figuras comprimidas na altura, com a letra mantida em 12 pt:
    - a visão geral, de 10,9 para 8,9 cm;
    - o fluxograma, de 12,4 para 10,9 cm;
    - o risco e a cobertura, de 15 para 12,8 cm;
  - a figura da gulosa redesenhada mais baixa, com 8,6 cm;
  - as Tabelas 1 e 2 e as Figuras 3 e 4 postas logo antes do parágrafo que as cita;
  - a nota da Tabela 2 encurtada: o que ela repetia está agora no Quadro 2 e na 2.5;
  - o trecho do tamanho da amostra passou da 3.1 para a 3.4, ao lado da Equação 7.

- **A tabela da 4.2** (pedido das 14h06). A Tabela 3 reúne os seis testes do conjunto de teste:
  - os dois controles (H~1~);
  - o custo em revocação;
  - a validação;
  - a consistência;
  - o *G* (H~1~′);
  - o valor da base.

  Cada linha tem a diferença, o IC 95%, o *p* e o resultado, tirados do `resultados_teste.json`. Os IC que a tabela já
  mostra saíram de dois parágrafos. A tipologia dos erros passou a ser a Tabela 4.

  **25 páginas, a última com 83%** (LibreOffice). Com o glossário, 31. São 53 citações para 53 referências.
  - Antes, no TCC 16: frases com 17,1 palavras em média, 2 acima de 40.
  - Agora: 17,9 em média, 2 acima de 40: a pergunta de pesquisa, que já existia, e a frase da Lei de Amdahl, em que a fórmula conta como palavras.
- **O Google Docs** (decisão do Daniel). O `CLAUDE.md` passou a permitir o texto do TCC no Drive. O envio direto não
  deu: o conector do Drive exige que o arquivo inteiro (3,5 MB) passe pela conversa. Ficou proposto ao Daniel:
  - ele sobe o `tcc\TCC_17_com_glossario.docx` uma vez;
  - ou conecta a pasta do Google Drive para computador a esta sessão, e a cópia passa a ser automática.

## Andamento de 29/10, 14h (chat do Claude): o Git sincronizado e a proposta do TCC 17

- **Git (pedido do Daniel: "faça conforme for necessário sem que eu precise fazer").** A pasta do notebook tinha dois
  commits que o GitHub não tinha:
  - `895a987`: os dados da geração do estudo 2, isto é, o CR3, que ainda não estava no GitHub;
  - `8bc7652`: um merge de 27/10.

  Faltavam a ela os três commits da nuvem.

  Como a ponte com o notebook não tem as credenciais do GitHub, os commits viajaram por pacotes do Git (`git bundle`):
  1. a nuvem juntou tudo (`7a741e0`);
  2. o `verificar.py` deu "tudo ok";
  3. o resultado foi enviado ao GitHub;
  4. o notebook avançou por *fast-forward*.

  Os três ficaram no mesmo commit. Os `_rodar_estudo2*.ps1` e `.log` estão na raiz do repositório (vieram do commit
  do Daniel); as cópias versionadas dos `.ps1` estão em `ferramentas/estudo2/scripts/`.
- **Proposta do TCC 17** (`docs/22_PROPOSTA_TCC17.md`), em resposta ao pedido das 13h24:
  - três figuras novas, com dados reais (`tcc/fonte/fig/figura_conceitos.py`): as buscas e a RRF da p040, a
    qualidade de dados, e a gulosa com as amostras da p016;
  - o Quadro 1 dividido (o genérico na 2.4);
  - um quadro de classificação na 2.5, no lugar de mover a Tabela 1;
  - o IC, o valor-*p* e 17 termos definidos;
  - um quadro na 3.3;
  - a origem das 106 perguntas (o custo de execução, sem cálculo de poder) e a Equação 7 do tamanho da amostra (33% de
    poder com 74; ~314 para 5 pontos);
  - a seção 2.6 com o Quadro 3;
  - as Figuras 1 e 2 de hoje mantidas no método (a 2 trocada pela da gulosa).

  **Nada aplicado ao `conteudo.txt`: espera a aprovação.**

## Andamento de 29/10 (chat do Claude): cinco passos no lugar do comando único, e o COMECE_AQUI

- **Pedido do Daniel (12h36):** os documentos de guia e de onde estamos estão confusos; não dá para dizer onde o TCC e o código começam e terminam. Ele pediu um comando para cada passo de subir a Lastrea, cada um na sua pasta. Escolhas dele: uma pasta por passo; **remover** o `python -m sistema.iniciar`; o mapa de entrada agora e a reorganização das pastas da raiz depois do estudo 2.
- **`executar/`** (novo), uma pasta por passo, cada uma com um script e um LEIA-ME:
  - `1_preparar/preparar.py`: as bibliotecas e as chaves;
  - `2_ollama/conferir_ollama.py`: o Ollama e os modelos; `--parar` fecha o Ollama que ele abriu;
  - `3_api/subir_api.py`: a API, que fica aberta; `--reproducao` dispensa o Ollama;
  - `4_chat/subir_chat.py`: o chat, que fica aberto;
  - `5_abrir/abrir_navegador.py`: o navegador.

  Cada passo confere o anterior e diz qual passo resolve o que falta. O link de uso único do painel passa do passo 3 ao 5 por `sistema/dados/painel_link.txt` e é apagado ao ser usado. O que os cinco dividem está em `executar/comum.py`.
- **Saíram:**
  - `sistema/iniciar.py`;
  - `sistema/chat/iniciar_chat.py`, que virou `sistema/chat/open_webui.py`, só com o ambiente, a configuração e o comando do chat.

  A gravação da chave foi para o `acesso/chave_api.py` (`chaves_existem`, `gravar_chave_nova`): é a primeira parte do B9 do doc 21.
- **Fica para depois de 05/11:** o `sistema/__init__.py` ainda cita o comando único, porque está no fecho congelado do estudo 2.
- **`COMECE_AQUI.md`** (novo, na raiz):
  - o TCC em 8 etapas, da pergunta à defesa, cada uma com pasta e situação;
  - o código em dois caminhos (construir e medir; responder uma pergunta), cada um com começo e fim;
  - o que é núcleo, prova, demonstração e "além do TCC";
  - qual documento ler para cada coisa.

  O README, o `docs/LEIA-ME`, o Guia (e o PDF dele) e o doc 13 apontam para ele.
- **Referências atualizadas:** o `COMO_EXECUTAR` (seção 4 reescrita), o README, o CLAUDE.md, os LEIA-ME do `sistema` e do chat, os docs 13, 15 e 16, a ajuda do painel e as mensagens da API.
- **Doc 21, lote 8:** a proposta de reorganização das pastas da raiz (`pesquisa/`, `texto/`, `lastrea/`...), com o custo e o risco. **Espera a aprovação do Daniel até 06/11.**
- **Testes:** `testes/test_executar.py`, no nível 4. Usa dublês do Ollama, das portas e do navegador. De ponta a ponta, o passo 3 sobe a API em modo reprodução, o passo 5 a acha e gasta o link, e o Ctrl+C a fecha; no Windows, o teste manda um Ctrl+Break a um grupo de processos próprio.

## Andamento de 27/10, 20h10 (chat do Claude): lote 2 da revisão, defeitos baratos

- **R1 (A1, M16, M23):** uma página de bloqueio no lugar do PDF não derruba mais a recaptura: a fonte inteira vai para a quarentena ("ilegível"); o script sai com 0 (igual), 1 (erro) ou 2 (quarentena), e o `rodar.ps1` repassa o código ao Agendador. O `agendar.ps1` usa `RemoteSigned` e o Python do `C:\venvs\tcc`.
- **Painel (M5):** a V2 do detalhe da consulta usa a mesma leitura de citação do experimento (`test_painel_citacao.py`, 8 formas).
- **Chat (M4):** as sugestões da tela vazia têm uma fonte só, o `SUGESTOES` do `iniciar_chat.py`: os quatro casos da demonstração (p016, p074, p076, p007). A linha `DEFAULT_PROMPT_SUGGESTIONS` saiu do `.env.exemplo`; um `.env` antigo que ainda a tenha vence o código, com os mesmos textos.
- **Lakehouse (M11, B17):** o histórico do R1 e do R2 ganhou pasta própria, `ferramentas/lakehouse/historico/`, porque não se regenera; o `conectar` lê as duas pastas. O R2 recusa uma resposta de erro da API (dicionário) e trata um 404 num intervalo curto como "nada novo". `TRY_CAST` no SQL da V2.
- **Achado novo:** a leitura pelo deltalake (`to_pyarrow_table`) às vezes deixava o processo parado no fim, depois de terminar o trabalho (uma trava entre as threads do Arrow e o Python desligando; vista aqui com deltalake 1.1 a 1.6 e pyarrow 21 a 26). O `ferramentas/lakehouse/tabela_delta.py` lê os Parquet da versão pelo próprio pyarrow; o resultado é o mesmo.
- **Ferramentas (B13, B14, M14, M15):** `conferir_gabarito` aceita linhas em branco e uma última linha cortada, e normaliza os termos como o `base.normalizar`; o `comparar` da GPU grava o resumo sempre em `medicoes/`; `explorar --so-erros` mostra o RAG; o `linhagem.json` gravado é conferido contra o recalculado.
- **Documentos (A6):** doc 16, passo 4 (a p074 caiu por formato, "2" contra "2 dias úteis"); doc 13 §7 (o 2º conferente automático já rodou: 83% no estudo 1, 69% no estudo 2). O texto do TCC já falava em "segundo conferente humano": não muda.
- **Testes:** `test_painel_citacao.py` e `test_texto.py` entraram no nível 4 do `verificar.py`.

## Andamento de 27/10, 19h40 (chat do Claude): lote 1 da revisão, proteger o estudo 2

- **CR1:** `testes/congelamento_fecho_estudo2.json` congela os 12 arquivos de `sistema/` que a rodada carrega e não estavam congelados; `testes/test_fecho_estudo2.py` recalcula o fecho (21 arquivos) a cada execução.
- **CR2:** `ferramentas/estudo2/preparar_rodada.py` recusa a rodada com GPU, outro modelo, digest diferente do estudo 1, modelo na memória, porta 8000 ocupada ou mudança sem commit, e grava `experimento2/ambiente_rodada.json` (versão do Ollama, digests, Python, NumPy, SHA-256 do fecho); teste com Ollama falso.
- **E5:** os `_rodar_estudo2*.ps1` versionados em `ferramentas/estudo2/scripts/`. **E7:** CLAUDE.md (item 6 feito; os 17 do fecho em "Onde mexer"). `experimento2/LEIA-ME.md` com o passo a passo e os commits. Linha de 27/10 na seção 9 do protocolo (reforço do registro, não de método).
- **CR3 (o Daniel, no notebook):** o commit dos dados da geração (`experimento2/LEIA-ME.md`, passo 0).
- Decisão do Daniel (19h37): "se o uso de JavaScript for opcional, refatore para Python".

## Andamento de 27/10 (chat do Claude): a revisão do projeto inteiro

- Pedido do Daniel: revisar todo o projeto e deixar documentação e código mais intuitivos e profissionais; escolheu relatório antes e lotes depois, nomes em português e três entregáveis visuais (mapa interativo do código, diagramas, CONTEXT.md com ADRs).
- Cinco revisões só de leitura (sistema; ferramentas, estudo 2 e testes; documentação; arquitetura e domínio; segurança e operação) e um relatório consolidado: `docs/21_REVISAO_DO_PROJETO.md` (notas em `docs/revisao_27-10/`). 3 críticos, todos do registro do estudo 2 e com conserto só antes de 02/11: o congelamento não cobre 12 arquivos de `sistema/` usados pela rodada nem o `sistema/.env`; o ambiente da rodada (versão do Ollama, digest dos embeddings, NumPy) não é gravado; os dados do estudo 2 não estão no Git. Plano em 10 lotes; nenhum começa sem a aprovação do Daniel.

## Andamento de 26/10, 23h50 (chat do Claude): o Guia do TCC 16 e o lote 8 (formatação do TCC 7)

- **Guia do TCC 16** (`docs/GUIA_DO_TCC_16.md` e o PDF) no lugar do de 13/10; doc 13, `COMO_EXECUTAR` (seção 9), doc 19, README e `docs/LEIA-ME` em dia.
- **Lote 8**, com o TCC 7 anexado pelo Daniel (agora em `tcc/fonte/modelo/TCC_7.pdf`): títulos de seção com ponto, a seção 4 "ANÁLISE E DISCUSSÃO DOS RESULTADOS", palavras-chave separadas por ponto com uma linha em branco antes, parágrafos sem recuo na 1ª linha (`build.py`); o item 27 (R1 e R2 na 3.2 e na 5) com a referência do Banco Central (série 432). 23 páginas; 52 citações para 52 referências; `verificar.py`: tudo ok.
- O próprio TCC 7 não é uniforme no recuo de bloco (as seções 1 e 2 têm o corpo recuado à esquerda; da 3 em diante, não): seguiu-se o corpo na margem, sem recuo, que é o da maior parte do texto dele.

## Andamento de 26/10, 7h30 (chat do Claude): a parte 5 do estudo 2 terminou

- Terminou às 3h15, sem falhas: 214 candidatas depois das paráfrases (155 com resposta na base, 59 sem; 30 tiradas por paráfrase). 2º conferente nas com resposta: **107 de 155 (69%)**, contra 46% antes do desvio 3; 48 divergências (18 com "não consta"); 1 resposta cortada. No estudo 1: 65 de 78 (83%), 13 divergências.
- Próximo passo (o Daniel): `python experimento2\estudo2.py conferir`, as 214 (~3,5 a 4 h, em sessões); depois `selar`, o commit do selo e `avaliar2.py responder`. Os arquivos gerados (candidatas, filtradas, diários, segundo_*) estão no notebook e entram no Git com o selo.

## Andamento de 26/10, madrugada (chat do Claude): avaliar2.py congelado, R1 e R2 prontos

- **Pedido do Daniel (0h51):** "avance como aprovado até a parte do lakehouse L1". Lido como: seguir sem pedir aprovação a cada passo no que já estava no plano (o passo 6 do estudo 2, o R1 e o R2, que estendem o L1); o texto do TCC continua só com aprovação.
- **Estudo 2, passo 6 (commit `c1ed8e9`):** `experimento2/avaliar2.py`, com `responder` (a rodada única: só a gulosa, na ordem selada, modelo recém-carregado, retomável com a retomada marcada, e recusa se a lista não for a selada) e `avaliar` (RAG, RAG+V e RAG+V+P sobre a mesma gulosa, com o juiz e o *bootstrap* do estudo 1; H2, relevância prática, custo de revocação, por regra e por grupo). `testes/test_avaliar2.py`: perguntas plantadas e o juiz novo **igual ao do estudo 1 pergunta por pergunta nas 74 do teste** (RAG+V: 25 certas e 16 erradas). Congelado em `experimento2/congelamento_avaliar2.json`.
- **R1 e R2 (commit `1dfee19`):** `ferramentas/recaptura` (baixa as 4 fontes; se o SHA-256 mudou, refaz Bronze e Silver da fonte com os extratores congelados e compara unidade por unidade; tabelas Delta `recaptura_fontes` e `recaptura_quarentena`; alerta de frescor; `agendar.ps1` para o Agendador de Tarefas, que o Daniel decide rodar) e `ferramentas/selic` (série 432 do SGS em `fonte_selic`, incremental, consulta SQL com citação, *time travel*). Testes sem rede; a reconstrução das 4 fontes com os arquivos originais dá a Silver congelada idêntica (sem alarme falso). Falta a 1ª execução de verdade no notebook.
- **Notebook:** a parte 5 seguia nas perguntas sem resposta (19 rodadas às 2h); depois, paráfrases e o 2º conferente nas novas.
- **Fila do texto:** item 27 (proposta) — R1 numa oração da 3.2 e R1/R2 como feitos na seção 5.

## Andamento de 25/10, 9h30 (chat do Claude): estudo 2, desvio 3 (aprovado)

- A noite (parte 4) gerou 122 candidatas com resposta na base e só 1 sem resposta; o 2º conferente (`gemma2:9b`) concordou em 52 de 114 (46%), porque o gerador rotulou 38 perguntas abertas como "sim ou não" e escreveu perguntas que não se sustentam sozinhas. No estudo 1, o 2º conferente concordou com o gabarito em **65 de 78 (83%)**: 13 divergências para o Daniel decidir no original.
- **Desvio 3** (commit `e37ae71`, `PROTOCOLO.md` seção 9): a pergunta de sim ou não não começa por palavra interrogativa; 2ª passada nas 110 unidades (outra semente); as sem resposta sem a lista de seções (o filtro de termos decide); o 2º conferente com 150 tokens e o diário indexado pelo texto da pergunta (109 respostas migradas; cópia em `segundo_estudo2.diario.antes_do_desvio3.jsonl`).
- No notebook: `_rodar_estudo2_parte5.ps1`, cerca de 6 h. Depois, a conferência do Daniel (`estudo2.py conferir`).
- O ramo `estudo2-desvio3-proposta` ficou no GitHub (o proxy não apaga ramos); pode ser apagado pela página do repositório.

## Andamento de 25/10, 01h (chat do Claude): a geração do estudo 2 caiu e ficou retomável

- A parte 2 gerou as 110 unidades (122 candidatas com resposta na base), mas a 1ª chamada das sem resposta passou de 30 min (a lista de seções e as 15 perguntas estouravam a janela de 4.096 tokens, sem limite de resposta), e o programa caiu antes de gravar: as 122 se perderam. Nada tinha sido conferido nem selado.
- Correção (commit `29ef66f`): diário de retomada em cada chamada (`experimento2/*.diario.jsonl`), `num_predict` em todas, a lista de seções agrupada por fonte (~1.000 tokens) e 8 perguntas por rodada; teste da retomada no `test_estudo2.py`; **desvio 2** no `PROTOCOLO.md`, seção 9.
- No notebook: `_rodar_estudo2_parte4.ps1` (git pull, teste, geração, paráfrases e 2º conferente nas candidatas e nas 106), cerca de 7 h; se cair, roda-se de novo e ele retoma.

## Andamento de 24/10, 22h50 (chat do Claude): lote 7 do texto

- **Pedidos do Daniel:** a figura da arquitetura em duas mais simples (grafo e fluxograma); letra de 12 pt como padrão; formatação do TCC 7 sem mudanças; figura ou tabela onde facilitar a leitura, sem encher de imagens; termos mais intuitivos que "estrato A" e "estrato C".
- **Feito (commit `bac92d4`, ramo `tcc16-objetividade`):** Figura 1 (visão geral em grafo) e Figura 2 (fluxograma), por `tcc/fonte/fig/figura_grafos.py` (Graphviz, posições fixas); risco e cobertura vira Figura 3 (`figura3.py`, painéis empilhados); Tabela 1 (gabarito por grupo, tipo e conjunto, com exemplos reais), Quadro 1 (camadas × ciclo de vida × controle), Quadro 2 (configurações), Tabela 3 (tipologia dos 24 erros); tabelas em 12 pt (`build.py`); "com/sem resposta na base" no texto e no glossário. 23 páginas; citações ok; `verificar.py`: tudo ok.
- **Ordem dos blocos na 3.2** escolhida medindo as páginas (no Word, figuras e tabelas não flutuam nem se dividem): ainda há páginas pela metade antes de blocos grandes (p. 11 e 14).
- **Pendente:** conferir a formatação contra o arquivo do TCC 7 (no Project só há o texto extraído). Pelo texto, três diferenças: títulos de seção com ponto ("1. INTRODUÇÃO"), a seção 4 chamada "ANÁLISE E DISCUSSÃO DOS RESULTADOS" e palavras-chave separadas por ponto. Estudo 2: a geração das candidatas ainda rodava às 22h41.

## Andamento de 24/10 (chat do Claude): objetividade, mercado, estudo 2 e o lakehouse

**O pedido (23/10, noite).** Um professor que não é o orientador apontou falta de objetividade, já no resumo. Dois
professores autorizaram até 25 páginas. O pedido: tornar o texto objetivo em torno de 1 ou 2 dos 11 pilares da
engenharia de dados (Reis e Housley, 2022), sem mudar a pesquisa, e sanar as pendências antes da entrega.

**O que foi feito (ramo `tcc16-objetividade`, no GitHub):**
- **A versão certa.** A pasta conectada ao chat ainda era a antiga (`tcc14-fonte`); o texto de verdade é o TCC 15 do
  repositório (o `conteudo.txt` com o SHA-256 da versão impressa). Tudo passou a ser feito num ramo, para o `main`
  continuar igual ao que os orientadores estão revisando.
- **Conferências na fonte.** O "22%" da pergunta 736 está no original (p. 335) e contradiz a lei que a própria pergunta
  cita (Lei 11.033, art. 1º, II: 20% de 181 a 360 dias); a 734 trata de aplicações em geral, e a 736, de fundos de longo
  prazo. O post da Cerebras foi lido no original pelo navegador do app: seis listas de busca em paralelo (uma de
  grafo), RRF com k = 60, um reranqueador LLM e as seções vizinhas; o comentário de terceiros de que ela "evitou o
  grafo" não se sustenta.
- **O mercado (doc 17).** Cerebras, Morgan Stanley, DoorDash, Uber, LinkedIn, Dropbox, Glean e Anthropic, cada um
  conferido no original: o desenho converge com o da Lastrea, o controle da resposta na indústria é feito por outro
  modelo, e nenhum publica uma taxa de alucinação contra gabarito; Stanford (Magesh et al., 2025) mede 17% a 33% em
  ferramentas comerciais com citação, e o erro dominante da Lastrea é o *misgrounded* deles.
- **A tese, as forças e as fraquezas (doc 18).** Tese de trabalho: controles determinísticos de qualidade de dados,
  aplicados à resposta antes da entrega, reduzem o risco quase sem custo computacional (RAG e RAG+V levam os mesmos
  86,3 s), e a consistência do próprio modelo (+55% de tempo) não. Medição de objetividade do TCC 15: resumo com 293
  palavras e 12 números; média de 37 a 57 palavras por frase nas seções. As críticas do Daniel (o LLM parece um
  *chatbot* comum; as fontes são estáticas; falta banco de dados, Power BI e lakehouse; e se fosse uma API?) estão
  respondidas nas seções 8.2 a 8.7.
- **O estudo 2 (`experimento2\`).** Protocolo pré-registrado e aprovado; os arquivos que decidem estão no
  `congelamento.json`, conferido pelo `testes\test_estudo2.py`; o script `estudo2.py` gera, filtra paráfrases (bge-m3),
  confere, roda o 2º conferente e sela, e está testado com um LLM falso (nada em `experimento\` muda). O proxy da nuvem
  não envia tags: a `estudo2-congelado` o Daniel cria no Windows.
- **O L1 (`ferramentas\lakehouse\`, doc 19).** 10 tabelas Delta, a Tabela 1 refeita em SQL e igual à oficial, 8
  restrições de qualidade em SQL, todas vazias (entre elas o V2 como integridade referencial, que acha exatamente a
  p068), *time travel* e Parquet para o Power BI; `testes\test_lakehouse.py` no nível 4.
- **O alinhamento.** `CLAUDE.md`, `README.md`, `COMO_EXECUTAR.md`, `tcc\LEIA-ME.md`, `tcc\fonte\LEIA-ME.md`,
  `tcc\fonte\medir.py` (o limite em 25), `docs\LEIA-ME.md` e os docs 13 e 14 atualizados com as decisões acima.

**À noite: o TCC 16 inteiro revisado (aprovado lote a lote pelo Daniel).** Resumo, *Abstract* e Introdução num só fio
(o LLM prevê palavras → a alucinação não se elimina → a engenharia de dados valida antes de publicar → a resposta é um
registro, e a alucinação, um defeito de exatidão); 1.1 e seções 2 a 5 em frases curtas (média de 16,7 a 21,3 palavras
por frase, contra 35 a 57 antes), com o ciclo de vida de Reis e Housley abrindo a 2.4, RAGAS e ALCE na 2.5, a vigência,
o grão, a fronteira de confiança, a orquestração e o lakehouse no Método, e na Discussão o ponto de equilíbrio 4/9, o
erro *misgrounded* (58%), o "22%" como defeito do sistema de origem e o **Quadro 1** (Cerebras, Morgan Stanley,
DoorDash, Uber e Lastrea). Regra de termos: "precisão" na narrativa, "risco" só na hipótese e no teste. 8 referências
novas, todas conferidas na fonte. **19 páginas** (limite 25), 51 citações para 51 referências; glossário com 87 termos
(versão com glossário: 25 páginas, o glossário fora do limite). Os scripts geram `TCC_16`.

**Os slides "Defesa da Lastrea" (versão 12):** 20 slides; dois novos (a tese e o mercado) e o problema, o artefato,
os controles, o teste, o efeito (marcado como exploratório), a tipologia, o sistema de origem, a conclusão e o futuro
(o estudo 2) alinhados ao TCC 16.

**O estudo 2:** marca `estudo2-congelado` no GitHub (criada no Windows), modelos baixados, geração das candidatas
rodando desde 19h43; desvio 1 registrado (Ollama 0.40.6).

**O que falta:** doc 13, seção 4.

## Andamento de 23/10 (chat do Claude): o texto parado, a Lastrea observável e governada, Nielsen e a demonstração

**O pedido.** O Daniel imprimiu o TCC 15 para o orientador e o coorientador e perguntou o que dá para fazer sem a
revisão deles: revisar, testar e implementar; se "*pipeline*" é o termo certo para a Lastrea; e melhorar o TCC, mais
perto da referência (a Cerebras), com UI/UX por Nielsen, qualidade, observabilidade e governança de dados.

**O termo.** Pela DSR, o *pipeline* em cinco camadas é o **método**, e a Lastrea, a **instanciação** dele (a base que ele
constrói e serve). O Daniel decidiu trocar (22/10): "a Lastrea, base de conhecimento construída por um *pipeline* em
cinco camadas", no resumo, no *abstract* e na conclusão, medido em 15 páginas. Entra depois da revisão (doc 14, 3a a 3c).

**O texto parado.** `docs\14_FILA_DO_TEXTO.md`: a versão impressa (commit `4a78c55`, SHA-256 do PDF, do DOCX e do
`conteudo.txt`), a fila revisada contra a ficha da banca (o item 1, prioridade A: o resumo diz "IC 0,00 a 0,16", que
parece incluir o zero; o certo é 0,002 a 0,165) e as perguntas para o orientador.

**O que mudou no sistema** (nada no `experimento\`; o `test_sistema.py` continua provando a equivalência nas 106):

| Frente | O quê | Onde |
|---|---|---|
| Observabilidade | o tempo de cada etapa (busca, gulosa, amostras, controles) e a execução (modo, modelo, τ, M, k) em cada consulta; um log JSON por consulta, só com pseudônimo; `/metrics` no formato do Prometheus; alertas com os limites escritos | `sistema\observabilidade.py`; painel › Visão geral |
| Governança | a política de dados como arquivo versionado; a ficha das fontes (dono, prazo de revisão, situação); 9 verificações de dados por camada (o SHA-256 da landing, a reconciliação 112 = 110 + 2, a proveniência, a integridade das citações...) | `sistema\politica_de_dados.json`, `sistema\governanca.py`; painel › 5. Governança |
| LGPD | exportar e apagar as consultas de uma pessoa (com confirmação; sem ela, a API só conta), a retenção de 180 dias, a trilha de auditoria; ao apagar, o e-mail vira pseudônimo também na trilha | `sistema\registro.py`; painel › Usuários › Dados |
| Cerebras | os 👍/👎 do chat lidos do banco do Open WebUI (só leitura) e ligados à consulta pelo texto lido (sem o bloco de andamento que o chat guarda junto) | `sistema\retorno.py`; painel › Visão geral |
| Papel do valor | a 4ª variante do chat, "Base com controles e papel do valor (experimental)", fora do protocolo: na p104 o artefato entrega 17,5% (errado) e ela barra pela regra R2 | `sistema\configuracao.py` |
| UX | as 10 heurísticas de Nielsen no chat e no painel, com severidade: 13 problemas, os 5 de severidade 3 corrigidos (o escopo e os exemplos na tela vazia do chat; os alertas; a confirmação das ações que não se desfazem...) | `docs\15_USABILIDADE_GOVERNANCA_OBSERVABILIDADE.md` |

**A defesa.** Slides 4 (a Lastrea como instanciação), 16 (o protótipo do papel já está no chat) e 17 (a demonstração
nova) atualizados; o fluxograma publicado, com os caminhos novos e a 4ª variante; o roteiro da demonstração, passo a
passo, com as respostas conferidas no modo reprodução (`docs\16_ROTEIRO_DA_DEMONSTRACAO.md`).

**Os limites, ditos no doc 15:** o pseudônimo é um SHA-256 sem chave (pseudonimização, não anonimização); as
verificações conferem a forma dos dados, não se a regra ainda vale; a avaliação heurística teve um avaliador só (pelo
modelo de Nielsen e Landauer, ~31% dos problemas), por isso o teste com colegas e o SUS (seção 3).

**Testes:** `test_sistema.py` (observabilidade, governança, LGPD, retorno, a 4ª variante) e
`test_painel_navegador.py` (os alertas, a Governança, exportar e apagar com confirmação, sem violação da CSP);
`python testes\verificar.py` em "tudo ok". Commits `2569441`, `de69bff` e o desta entrada.

**Para o Claude Code:** nada novo que precise do Windows além da pendência 28; ao subir o chat numa instalação que já
existe, o aviso do escopo e os exemplos não aparecem sozinhos (o Open WebUI só os lê na primeira partida): ver
`sistema\LEIA-ME.md`, seção 7.6.

---

## Andamento de 22/10 (chat do Claude): o repositório reorganizado, um comando para tudo, o painel completo, as equações e o TCC 15

**O pedido.** Todo nome de pasta e de arquivo tem de dizer o que é, com a explicação de cada um, de onde é chamado e se
deve ser rodado; o "esqueci a senha"; um guia único de execução (Ollama, Open WebUI, uv, ambiente, pip), com os
comandos certos e o porquê de não usar outros, no lugar de `docs\Comandos`; um `requirements.txt` na raiz; a pasta
`estudo` só com cadernos `.ipynb` e um markdown com todas as equações e contas do TCC para fazer com lápis e papel;
como tudo se conecta, inclusive o TCC 15; e o explorador e o fluxograma rodando no computador, sem o Claude Code.
**As escolhas do Daniel:** a estrutura proposta, com os nomes propostos; o TCC 15 já com o nome Lastrea; a senha
redefinida pelo administrador; e um painel do administrador mais intuitivo, que junte o explorador, o fluxograma e a
linhagem e mostre o comportamento do sistema, do modelo e dos usuários, subindo junto com o chat.

**O que mudou**, commit por commit (github.com/Martonidaz/Lastrea):

1. **A reorganização** (`9d71f84`). `codigo-base` → `experimento` (só o nome da pasta: os bytes de cada arquivo são
   os da tag, e o `congelamento.json` passou a guardar os caminhos relativos a ela); `plataforma` → `sistema`, com
   `api\`, `resposta\`, `busca\`, `controles\`, `modelos\`, `acesso\`, `painel\` e `chat\`; `extras` →
   `ferramentas\` (linhagem, fluxograma, Neo4j e GPU); `tcc14-fonte` → `tcc\fonte`; `arquivo` → `historico\`;
   todos os testes em `testes\`; os `.py` duplicados de `estudo\` saíram (ficaram os `.ipynb`). As variáveis de
   ambiente passaram de `PLATAFORMA_*` a `LASTREA_*`, e as antigas ainda valem.
2. **Um comando sobe tudo, e o "esqueci a senha"** (`af5fc4e`). `python -m sistema.iniciar` confere as bibliotecas e
   o Ollama, cria as chaves na primeira vez, sobe a API, o chat e o painel, abre o navegador e, com Ctrl+C, fecha tudo;
   os logs ficam em `sistema\dados\`. O `iniciar_webui.ps1` virou `sistema\chat\iniciar_chat.py`: o `uv` cria um
   Python 3.12 só para o chat (o Open WebUI 0.12.3 não roda no 3.13) em `%LOCALAPPDATA%\tcc-open-webui`. O
   `python -m sistema.acesso.senha` copia o banco do chat, grava o hash bcrypt da senha nova, troca o
   `session_stamp` (derruba as sessões abertas) e limpa os desafios de MFA. Conferido contra um Open WebUI 0.12.3 de
   verdade: o *token* antigo passou a receber 401, a senha antiga 400, a nova 200, e a outra conta ficou intacta.
3. **O painel do administrador** (`6f39648`). Dez partes numa página: a visão geral (o que está de pé, os números,
   os gráficos), o fluxo de uma pergunta (o fluxograma com o número de consultas em cada caixa e o caminho de cada
   consulta, passo a passo, até o valor barrado e o texto que o usuário leu), as consultas ao vivo, os usuários (e a
   senha provisória), a linhagem dos arquivos, as fontes e unidades, o passo a passo do experimento, o resultado e as
   conferências. Entrada com a conta de administrador do chat (bcrypt, no banco do Open WebUI), com a chave da API ou
   pelo link de uso único que o `iniciar` abre; 5 erros em um minuto travam a entrada; a sessão dura 12 horas. A
   página só roda o script servido pela API (a política de conteúdo barra script embutido e `eval`) e escreve como
   texto tudo o que vem do registro. Conferido pela API (`testes\test_sistema.py`) e num Chromium
   (`testes\test_painel_navegador.py`): as 10 partes, nenhum erro no console, nenhum XSS, o celular sem rolar de lado.
4. **A documentação** (`d1924fd`). O `COMO_EXECUTAR.md` (do zero ao chat, ao painel, à senha e aos testes, com o que
   não usar e por quê, e a tabela dos comandos antigos e novos); o `requirements.txt` da raiz, conferido num ambiente
   novo, só com ele, até o "tudo ok"; o `README.md` com as pastas, como tudo se conecta e cada seção do TCC no código,
   nos dados, nos cadernos e no painel; o `CLAUDE.md` com os caminhos novos e a entrega em 17/11; um `LEIA-ME.md` em
   cada pasta. O teste do painel no navegador deixou de usar o `wait_for_function` do Playwright, que a política de
   conteúdo do painel barrava de vez em quando (ele avalia o texto com `eval`).
5. **As equações** (`6c8248f`). O `estudo\EQUACOES.md`: as seis equações numeradas e as contas sem número (BM25,
   cosseno, temperatura, Amdahl, ponto flutuante, fila M/M/1, *bootstrap*, permutação, tamanho da amostra, Pareto e
   custo esperado), cada uma com os símbolos, um exemplo à mão, a mesma conta com os números do TCC, o porquê da
   engenharia e exercícios com as respostas, e tabelas de ln e da normal para fazer sem computador. Os números foram
   conferidos com os cadernos (o AURC de 0,3765 refeito bloco a bloco, por exemplo). O caderno 07 foi rodado de novo.
6. **O TCC 15** (`4a78c55`). O nome Lastrea no resumo, no *abstract*, na introdução, na 3.2 (com a origem do nome),
   na legenda da Figura 1 e nas considerações finais; o título não muda. Para não passar de 15 páginas, "voltada à
   construção e à avaliação de" virou "que constrói e avalia" (aquele parágrafo terminava rente ao fim da linha, e uma
   linha a mais empurrava o texto até a 16ª página). Continuam 15 páginas, a última com 92%, e 43 citações para 43
   referências. Os arquivos estão em `tcc\` (`TCC_15.docx`, `TCC_15.pdf` e a versão com o glossário, de 20 páginas).

**Resultado:** `python testes\verificar.py` termina em "tudo ok" (os níveis 0 a 4, com o painel no navegador), e
também num ambiente novo do Python 3.13 instalado só com o `requirements.txt`.

**O que falta.** Do Daniel: puxar a estrutura nova na pasta oficial (os comandos da conversa de 22/10) e rodar
`python -m sistema.iniciar` no Windows (na primeira vez, ele instala o chat; a conta de administrador é a primeira que
se cria); revisar o TCC 15, exportando o PDF pelo Word para conferir as 15 páginas; a pendência 17 e o envio (18);
estudar com o `EQUACOES.md`. Opcionais: a 16 (GPU e Neo4j, `CLAUDE.md`) e o OAuth. Depois da defesa: a 23.

## Andamento de 19/10: o Git do Faculdade, a prova do congelamento, a referência corrigida, o fluxograma e os slides

**O push do Faculdade.** Com `git push origin --tags`, o GitHub recusou a tag: o histórico dela, que nunca tinha subido, tem três `.zip` do BoscoGraph (Teoria dos Grafos) acima do limite, de 274 MB, 126 MB e 63 MB. O diagnóstico, lendo o repositório sem gravar nada:
- o `main` tinha 4 commits locais (05/10 a 15/10), e o último é o próprio `d14863c`;
- os `.zip` entraram em 05/10 e 08/10;
- o `origin/main` está todo dentro do `main`.

Tirar os `.zip` reescrevendo o histórico mudaria o hash `d14863c`, que os documentos de 15/10 citam. Por isso a correção junta os 4 commits num só, sem os `.zip` grandes (que ficam no disco) e sem a pasta TCC (1.117 arquivos, 17,8 MB, o maior com 0,9 MB). A tag continua no `d14863c` original, só no disco e no OneDrive, e no Faculdade nunca mais se roda `git push --tags`. Os comandos foram passados na conversa de 19/10.

```powershell
cd "C:\Users\zakin\OneDrive\Documentos\GitHub\Faculdade"
git fetch origin
git status -sb | Select-Object -First 1        # ## main...origin/main [ahead 4]
git reset --soft origin/main
git rm --cached -q "8º Periodo/Teoria dos Grafos/BoscoGraph_v7_3 (2).zip" "8º Periodo/Teoria dos Grafos/BoscoGraph v5.zip" "8º Periodo/Teoria dos Grafos/BoscoGraph.zip" "8º Periodo/Teoria dos Grafos/BoscoGraph v5/BoscoGraph.zip"
git rm -r --cached -q "8º Periodo/TCC"
Set-Content -Encoding ascii "8º Periodo\Teoria dos Grafos\.gitignore" "/BoscoGraph_v7_3 (2).zip","/BoscoGraph v5.zip","/BoscoGraph.zip","/BoscoGraph v5/BoscoGraph.zip"
Set-Content -Encoding ascii "8º Periodo\.gitignore" "/TCC/"
git add "8º Periodo/.gitignore" "8º Periodo/Teoria dos Grafos/.gitignore"
git commit -m "Commits de 05 a 15/10 num so, sem os .zip acima do limite do GitHub; o TCC passa ao repositorio Lastrea"
git push
```

**O `git diff` da tag.** Saiu só `__pycache__/grafico.cpython-313.pyc`: o *bytecode* que o Python regera, versionado por engano no Faculdade. O código e os dados não mudaram.

**A prova do congelamento, agora no Lastrea.** Cada arquivo do `codigo-base` na tag (lido com `git ls-tree`) foi comparado com o do Lastrea pelo hash do Git. Os 31 batem: 16 byte a byte e 15 depois de trocar CRLF por LF, porque o Git do Windows gravou no Faculdade os arquivos de texto com LF. Os 3 arquivos que não estão na tag são os do teste (`resultados_teste.json`, `.md` e o gráfico), gerados depois dela. O resultado está em `extras\congelamento.json`, com o SHA-256 de cada arquivo, e o `extras\conferir_congelamento.py` o confere como nível 0 do `verificar.py`; com `--faculdade <pasta>`, refaz a comparação com a própria tag. O teste foi feito nos dois sentidos: um byte a mais no `base.py` ou um arquivo novo nos dados faz falhar, e `desktop.ini` e `__pycache__` não.

**A referência corrigida.** A WANG et al. (2025) estava com os prenomes errados ("Ruiyang", "Zhiyuan", "Lei", "Shaohui", "Ziyang"). Os autores são Rui Wang, Zhiyong Gao, Liuyang Zhang, Shuaibing Yue e Ziyi Gao, conferidos na prévia (ChinaXiv 202411.00258), na página do primeiro autor na USTB e nos registros do periódico. As notas de 13/10 tinham só as iniciais, e os prenomes foram completados errado depois. As outras referências com prenome pouco conhecido também foram conferidas: Giebler et al. (2020), Alansari e Luqman (2026) e a da Cerebras (já em 16/10). O texto continua com 15 páginas, a última com 92%, e 43 citações para 43 referências. As duas pendências do doc 12, seção 8, foram resolvidas sem mudar mais nada no texto, e a frase opcional da nota 10.1 ficou fora, porque não cabe, e vai para a apresentação.

**Os documentos novos.**
- O fluxograma da Lastrea, de cima para baixo, da pergunta no chat à engenharia de dados (`docs\fluxograma_lastrea.html`, também publicado como página).
- O doc 13, "Onde estamos": os números, o que está pronto, o que falta e de quem, o roteiro de revisão do texto e de estudo, e as perguntas prováveis da banca.
- A 1ª versão dos slides da defesa: 18 slides, "Defesa da Lastrea", com notas do apresentador (pendências 19 e 24).

**O que falta.** Do Daniel: corrigir o Faculdade e ligar a pasta TCC ao Lastrea (README, seção 8), revisar o texto e os slides, a pendência 17 com o orientador e o envio (18). Opcionais, no PC: a 16 (GPU e Neo4j) e a 21 (Ollama ao vivo e OAuth). Depois da defesa: a 22 e a 23.

## Andamento de 18/10 (noite): o nome Lastrea, o painel do administrador e o repositório

**O nome.** O sistema passa a se chamar **Lastrea**, de *lastrear*, dar lastro: a resposta entregue tem lastro numa fonte citada, e o que não tem lastro vira "Não encontrei". O nome está no título e na raiz (`/`) da API, no topo do chat, no painel do administrador, nos READMEs e no `CLAUDE.md`. No chat aparece "Lastrea (Open WebUI)": o Open WebUI acrescenta o nome dele quando o nome muda, como pede a licença. O padrão `WEBUI_NAME=Lastrea` está no `iniciar_webui.ps1` e no `docker-compose.yml` (conferido com `docker compose config`); um `WEBUI_NAME` no `.env` vence. O título do TCC não muda.

**O painel do administrador (pendência 22, primeira parte).** Com a API no ar, `http://127.0.0.1:8000/admin`, com a chave da API (a `OPENAI_API_KEY` do `.env` da interface). Mostra os parâmetros congelados, as variantes, as buscas e os controles registrados, as camadas (110 publicadas e 2 na quarentena, com o motivo), as fontes e as últimas consultas, inclusive o valor que um controle barrou, que o usuário comum nunca vê. É só leitura. A segurança: a página em si não traz dado nenhum; os dados vêm de `/admin/estado` e `/admin/consultas`, que exigem a chave; a chave fica só na aba do navegador (`sessionStorage`); as perguntas, digitadas por usuários, aparecem como texto (`textContent`), e uma política de conteúdo (CSP) com o hash SHA-256 do script impede que um script injetado rode. Os testes: no `test_plataforma.py` (a página sem dados e com a CSP; 401 sem a chave; o estado com as 110 publicadas; o valor barrado só ali) e num Chromium de verdade (a CSP deixa o script da página rodar; uma pergunta com `<img onerror>` aparece como texto e não executa; sem rolagem lateral no celular).

**O repositório.** github.com/Martonidaz/Lastrea, privado, ramo `main`. O primeiro commit é a pasta TCC de 18/10, sem os segredos (`.env`), o registro de consultas (`plataforma\dados\`, com e-mails), os pacotes offline (`plataforma\pacotes\`) e os caches. O `.gitattributes` desliga a conversão de fim de linha, porque o manifesto da bronze guarda o SHA-256 de cada original. A tag `protocolo-congelado` (commit `d14863c`) continua no repositório Faculdade, onde está a história até aqui. O que falta, do lado do Daniel: conferir no Faculdade que o `codigo-base` não mudou desde a tag, dar push do Faculdade com as tags e ligar a pasta TCC ao repositório novo. No PowerShell, na ordem (no primeiro `git fetch`, o Git pede o login do GitHub no navegador):

(19/10: os passos 1 e 2 abaixo foram substituídos pelos da entrada de 19/10, porque o GitHub recusa a tag; o passo 3 continua valendo.)

```powershell
# 1. no Faculdade, de dentro da pasta TCC: o congelamento continua valendo? e a tag vai para o GitHub
cd "<a pasta TCC>"
git diff --stat protocolo-congelado -- codigo-base   # tem de sair vazio
git push origin --tags                               # se o Faculdade tiver remoto

# 2. o Faculdade deixa de acompanhar a pasta TCC (os arquivos ficam no disco; a história até hoje fica lá)
cd ..
git rm -r --cached TCC
Add-Content .gitignore "`nTCC/"
git commit -m "TCC passa a ter repositorio proprio (Martonidaz/Lastrea)"
git push

# 3. a pasta TCC vira o repositório Lastrea, sem mudar nenhum arquivo do disco
cd TCC
git init -b main
git remote add origin https://github.com/Martonidaz/Lastrea.git
git fetch origin
git reset origin/main          # só o índice passa a ser o do commit; o disco fica como está
git branch -u origin/main
git status                     # tem de dizer "nothing to commit, working tree clean"
```

## Andamento de 18/10: revisão 3, PO, TDD, cálculo lambda, Turing e os recursos do Claude

**Instalação no Windows (pendência 21).** O "from versions: none" do `pip` foi da rede: não há `pip.ini`, e na segunda tentativa o PyPI respondeu. Pacotes instalados, `test_plataforma.py` ok no Windows, chave gerada, API no ar em modo reprodução. A API agora responde na raiz (`/`) com os endereços (`/saude`, o chat), em vez de 404. O `iniciar_webui.ps1` ganhou um plano B: sem o `py`, instala o `uv` no ambiente do TCC, e o `uv` baixa um Python 3.12 só para o chat. A pasta `plataforma\pacotes\` (Python 3.13, Windows) instala sem internet.

**Revisão 3 do texto (aplicando o que PO e computabilidade trazem):**
- 4.2: análise de sensibilidade do τ. Minimizando o custo esperado, com a resposta errada valendo de 1 a 10 abstenções, o limiar seria o mesmo, porque na validação nenhum limiar barrou resposta errada.
- 4.3: por que regras não bastam em geral: decidir se um enunciado de primeira ordem decorre de premissas é indecidível (CHURCH, 1936; TURING, 1937), e a alucinação de um LLM não pode ser eliminada (XU; JAIN; KANKANHALLI, 2024); daí as respostas curtas, de conferência decidível. Três referências novas, conferidas na fonte.
- Para caber: Figura 1 com 15,2 cm, Figura 2 com 13,5 cm e frases enxugadas (a revocação@5 de cada busca saiu da 4.2). 15 páginas, a última com 92%; 43 citações e 43 referências. Glossário com 75 termos (análise de sensibilidade, cálculo lambda e problema da decisão).

**Pesquisa operacional, com os dados gravados (estudo 07):**
- Fronteira de Pareto (risco, revocação, tempo) no teste: RAG+V tem risco 0,390 em 86 s por pergunta; RAG+C+V, 0,375 em 134 s (113 s com o curto-circuito da plataforma). A consistência compra 0,015 de risco, não significativo, por 31% a 55% mais tempo: na produção, a configuração eficiente seria RAG+V.
- Filas (M/M/1): um notebook atende ~42 perguntas por hora com RAG+V e ~27 com RAG+C+V; com 30 por hora, a fila do artefato completo cresce sem limite. Escalar pede mais processadores ou menos trabalho por pergunta.
- Teoria da decisão: a escolha do τ resiste ao custo esperado (a frase da 4.2).

**TDD: o controle do papel do valor (pendências 22 e 23).** Os testes vieram antes (`plataforma\testes\test_papel.py`), a partir dos erros reais; o controle (`papel.py`, C3, experimental, fora das variantes do TCC) tem três regras auditáveis: R1 extremo (início ou fim, mínimo ou máximo), R2 faixa de prazo e R3 assunto. Nas 106 perguntas, barra 16 dos 20 erros "valor de outra pergunta" e nenhuma das 34 respostas certas. Efeito exploratório no teste, que agora é material de desenvolvimento: RAG+V com o papel teria risco 0,138 (contra 0,390), com a mesma revocação. É otimista, porque as regras foram escritas olhando esses erros: o efeito de verdade só se mede num conjunto novo (~315 perguntas, estudo 06). Duas correções vieram da regressão: "operações em bolsa" é o mesmo assunto que "ações", e "salário mínimo" não pede um mínimo. Os quatro erros que passam (p055, p074, p085, p095) pedem mais contexto do que regras alcançam.

**Cálculo lambda e Turing: veredito.** Não melhoram a precisão diretamente; dão o fundamento de duas escolhas do TCC. Turing (e Church, com o cálculo lambda) explica por que não há detector geral de alucinação, o que justifica respostas curtas e abstenção (entrou na 4.3). O cálculo lambda explica o desenho do código: camadas e controles como funções puras (o que permite conferir pelo conteúdo) e o "e" preguiçoso dos controles, que faz a plataforma chamar o LLM 396 vezes em vez de 636 com as mesmas decisões. Material de defesa, no estudo 07.

**Os recursos do Claude no TCC (decisões):**
| Recurso | Para o TCC |
|---|---|
| Claude Code | sim: as tarefas que precisam do Windows, do Ollama, da GPU, do Neo4j e do Git (pendências 16, 21 e 22). `CLAUDE.md` na raiz com as regras e a divisão |
| Habilidades (Skills) | sim: o procedimento de revisar o texto (editar, regenerar, conferir 15 páginas e citações, registrar) virou proposta de habilidade |
| Conectores | só o do GitHub, se o repositório estiver lá; o Drive continua fora |
| Extensões e Desenvolvedor (MCP local) | depois da defesa: expor a base como ferramenta MCP para o Claude consultar com os controles (a ideia da Cerebras) |
| Plugins | não: servem para empacotar várias habilidades e servidores para uma equipe |
| Design System | só se for útil para os slides da defesa |

---

## Andamento de 17/10 (noite): revisão 2 do texto e as ideias da Cerebras

**Revisão 2, a pedido do Daniel (19:46).**
- As configurações ganharam nomes que dizem o que entra: LLM (B0), RAG (G0), RAG+V (G1), RAG+C (A1) e RAG+C+V (A3), o artefato. Os códigos continuam no código congelado, nos resultados e nos cadernos de `estudo\`; a tabela de correspondência foi para o README da raiz (seção 3) e o LEIA-ME do `estudo\`. Na plataforma, o seletor do chat mostra "Base com controles (RAG+C+V)", "Base só com validação (RAG+V)" e "Base sem controle (RAG)", e as três telas do LEIA-ME foram refeitas.
- Tabela 1 nova, com o piloto e o teste: por configuração, entregues certas e erradas, abstenções corretas (estrato C) e indevidas (estrato A), risco e revocação. Saiu o "n", que confundia.
- τ explicado onde aparece ("ao menos duas das cinco amostras iguais à gulosa", na 2.3 e na 4.2); *s* e *G* repetidos na 4.1; a "rodada completa" explicada na 4.2 (as 86 perguntas restantes × 7 chamadas = 602 chamadas, em 3,4 h); "181 a 360 dias" é o prazo da aplicação, da compra ao resgate.
- Referência da OpenAI com a data do artigo do Morgan Stanley (3 dez. 2024). Saiu a frase da revocação@5 do piloto; a do teste fica na 4.2.
- 15 páginas no LibreOffice, a última com 88%: conferir no Word antes de entregar (o LEIA-ME do `tcc14-fonte` diz o que ajustar se passar).

**As seis ideias para aproximar da Cerebras.** Regra geral: nenhuma entra no experimento. O protocolo está congelado, e o teste foi usado uma vez; medir uma mudança nas mesmas 74 perguntas seria desenvolver olhando o teste, e o resultado sairia otimista. Cada ideia vira hipótese para depois da defesa, medida num conjunto novo, selado por hash antes de rodar, como o atual. Tamanho: o erro padrão da diferença de risco hoje é cerca de 0,163 ÷ 3,92 ≈ 0,042, com 74 perguntas; para detectar 5 pontos (a diferença mínima de interesse do TCC) com 80% de poder, num teste unilateral a 5%, ele precisa cair para 0,05 ÷ (1,645 + 0,842) ≈ 0,020; como cai com a raiz de *n*, são 74 × (0,042 ÷ 0,020)² ≈ 315 perguntas, pareadas como no TCC (sem pareamento, seriam ~2.000 por grupo; seis ideias testadas juntas, com Bonferroni, ~530). Com 74, o TCC tinha cerca de 1 chance em 3 de detectar 5 pontos. A conta, à mão, em Python e conferida por simulação, está em `estudo\06_tamanho_da_amostra` (fontes: NIST e-Handbook 7.2.2.2; Montgomery e Runger, 2012, cap. 9; Efron e Tibshirani, 1993; Card et al., 2020).

Os dados que decidem, todos do teste: a evidência esteve nos 5 primeiros trechos em 98% das 54 perguntas respondíveis (nos 10 primeiros, em 100%; nos 3 primeiros, em 96%); a 1ª unidade recuperada já era da fonte certa em 52 das 54 (96%); em todas as respondíveis erradas, a evidência estava no contexto; 14 dos 24 erros de RAG usaram um valor do trecho citado que responde a outra pergunta (8 com resposta na base e 6 sem); metade dos contextos misturou fontes (1,54 fonte em média); cada pergunta levou 143 s, 57% lendo o contexto.

| Ideia | O que mudaria | Efeito esperado, pelos dados | Custo e risco | Veredito |
|---|---|---|---|---|
| Postgres no lugar do SQLite | o artefato não usa SQLite: a Gold é JSONL + NumPy (110 unidades, ~0,45 MB de vetores). O SQLite só guarda o registro de consultas da plataforma | nenhum na precisão. O índice de texto do Postgres (`ts_rank`) não é BM25 (não usa a raridade do termo no corpus), e o índice HNSW do pgvector é aproximado: os dois mudariam a ordem dos trechos | servidor para instalar e manter | plataforma, quando houver vários usuários: registro de consultas e banco do Open WebUI (`DATABASE_URL`) no Postgres; a Gold só com busca exata, conferida pelo teste de equivalência da plataforma |
| LLM destilando as fontes | a Cerebras destila conversas do Slack, bagunçadas; as fontes do TCC já vêm destiladas (pergunta e resposta oficiais, artigos). O que ajudaria é destilar em fatos atômicos: assunto, atributo, condição, valor e a frase de origem | ataca o erro dominante: o papel do valor fica explícito ("início: 5h; fim: 9h30"), e fatos com a mesma chave e valores diferentes denunciam contradições como a da Receita (20% na 734, 22% na 736) | o LLM pode errar na destilação, e o erro ficaria permanente na base: cada fato passa por uma conferência (o valor está na frase de origem), quarentena e revisão humana; roda uma vez por versão da fonte, então pode usar um modelo maior, ainda local | 1º da fila, junto com o controle do papel do valor, que a conclusão do TCC já propõe |
| LLM escolhendo as ferramentas | um passo antes da busca decide qual fonte ou ferramenta usar | quase nenhum hoje: a 1ª unidade já é da fonte certa em 96%, e só 2 dos 24 erros citaram outra fonte | uma chamada a mais por pergunta, uma fonte de erro nova e uma escolha a auditar; modelo de 3B é pouco confiável nisso | só quando houver ferramentas de cálculo (IR de um resgate, prazo em dias úteis); antes, um roteador por regras, como o `tipo_pedido` (105 de 106) |
| Reclassificador na GPU (nota 0–10, top 10) | um modelo pequeno reordena os candidatos da busca | revocação: no máximo +1 pergunta de 54 (de 98% para 100% nos 5 primeiros). Pode servir para encurtar o contexto: com 60% do tamanho, o tempo cai para cerca de 143 × (0,43 + 0,57 × 0,6) ≈ 110 s, mais o tempo do reclassificador | só compensa se custar menos de ~33 s por pergunta; nota de LLM pequeno empata muito (prefira um *cross-encoder*, como o bge-reranker-v2-m3); conferir se a 940MX (Maxwell, de 2014) ainda é suportada; CPU e GPU somam em ordens diferentes, então calibração e teste na mesma máquina | módulo opcional da plataforma, medido pela velocidade, não pela precisão |
| Síntese livre em vez de JSON | resposta em parágrafo, como a do Claude | o JSON é o que permite V1, V2, V3, a consistência por valor normalizado e o juiz exato, sem juiz automático; texto livre perde os três | um juiz por LLM também alucina | redigir depois de aprovar: o parágrafo nasce só do JSON aprovado e do trecho citado e é conferido (contém o valor aprovado e nenhum número fora do trecho); se reprovar, fica o modelo de hoje |
| Agentes especialistas por área (TCC 7) | um orquestrador distribui a pergunta a agentes por fonte ou área, e um agregador junta | roteamento ajuda em no máximo 2 de 54; o erro dominante (ler o papel do valor) continua, porque o especialista é o mesmo modelo de 3B | no mínimo duas chamadas a mais por pergunta, e a consistência repetida em cada especialista; erros de roteamento e de agregação somam-se; auditoria mais difícil | não para a precisão. Faz sentido para governança, quando a base tiver muitas áreas com donos diferentes; antes disso, uma ficha de escopo por fonte e o controle do papel do valor |

**Ordem sugerida para depois da defesa:** (1) controle do papel do valor e destilação em fatos atômicos conferidos; (2) síntese redigida depois da aprovação; (3) Postgres na plataforma; (4) reclassificador, pela velocidade; (5) roteador por regras e, se faltar, por LLM; (6) agentes, só se a base crescer para muitas áreas.

---

## Andamento de 17/10 (dia): a plataforma de demonstração

- **Pedido do Daniel:** login seguro (senha com hash; Google e Microsoft), um chat para a pessoa das regras de negócio,
  uma interface para o administrador (linhagem, fluxos, grafo, testes, fontes, modelos, algoritmos de busca, camadas;
  Databricks opcional) e o código em pastas por módulo. **Escolhas:** demonstração na defesa (o experimento e as 15
  páginas não mudam); o chat primeiro; um pacote novo em módulos sobre o código congelado; o Databricks depois da
  defesa.
- **`plataforma\`** (README próprio): `nucleo` (o código congelado e os contratos), `fontes`, `algoritmos` (3 buscas, 2
  controles e o tipo pedido), `modelos` (o Ollama e o modo reprodução), `pipelines` (o caminho de uma pergunta), `banco`
  (as camadas atrás de uma interface pronta para o Databricks; o registro das consultas em SQLite), `autenticacao` (a
  chave da API, guardada só como hash SHA-256), `servico` (a API no padrão OpenAI, em FastAPI) e `interface_usuario`
  (Open WebUI 0.12.3: senhas em bcrypt, OAuth, contas pendentes até a aprovação, nada sai do computador).
- **Equivalência com o experimento:** as 106 perguntas passam pelo pipeline da plataforma com as respostas gravadas;
  mesmo contexto, mesma mensagem e mesma decisão em G0, G1, A1 e A3. O pipeline pula as amostras quando a decisão já
  está tomada (abstenção ou validação barrada): o artefato faz 396 chamadas em vez de 636, com as mesmas decisões.
- **Achado:** no chat não há gabarito, e tirar o tipo do valor da própria resposta esvaziava a V1 (98 de 106 decisões
  iguais ao experimento; 7 entregas que o experimento barrou, 2 delas inventadas para perguntas do estrato C). Com
  regras sobre a pergunta (`algoritmos\tipo_pedido.py`: a palavra interrogativa e o substantivo depois dela), 105 de
  106; a exceção é a p084 ("qual o CUSTO de aquisição", cujo gabarito é o número 0). O número é otimista: as regras
  foram escritas olhando as mesmas perguntas.
- **Teste de ponta a ponta na nuvem, com o Open WebUI 0.12.3 de verdade:** o cadastro fecha depois do administrador;
  pendente não vê nem pergunta; aprovado vê as três variantes; streaming com sinal de vida e a resposta gravada na
  conversa; tarefas de fundo desligadas; o e-mail de quem pergunta chega ao registro; senhas em `$2b$12$`. Três telas
  em `plataforma\interface_usuario\telas\` (servem aos slides).
- **Para a defesa:** as sugestões da tela inicial são os quatro casos (p016 entregue com a fonte; p074, a consistência
  barra o que a validação aprovou; p076, a V3 barra; p007, a V1 barra o FGCoop inventado); duas variantes lado a lado
  pelo endereço `?models=...`; plano B sem Ollama: a API em `--reproducao`. Ao vivo, na CPU, o artefato leva ~2 min
  por pergunta.
- **`verificar.py`** ganhou o nível 4 (o teste da plataforma; a parte da API precisa do `requirements.txt` e, sem ele,
  é pulada com aviso). Os quatro níveis passaram em ~20 s.
- **Entrega:** o computador estava desligado da conversa; foi tudo num zip pela conversa (a pasta `plataforma`, o
  README da raiz, o `verificar.py` e este doc). O `TCC_14_com_glossario.docx` da revisão 1 continua para regravar.

## Andamento de 17/10 (madrugada): scripts no lugar dos artefatos e a pasta reorganizada

- **Neo4j Desktop:** `python test_extras.py --neo4j-senha ...` deu "tudo ok" no Neo4j 2026.09.0 (carga duas vezes, sem
  duplicar, e as 16 consultas). Era só iniciar a instância.
- **Pedido do Daniel:** o explorador e a conferência do gabarito como scripts Python, e não como artefatos; e entender a
  arquitetura do código, dos testes e das etapas.
- **Scripts novos em `extras\`:**
  - `explorar.py`: resumo, etapas (a linhagem por arquivo, com os comandos), fontes, o caminho de uma pergunta (busca,
    contexto, 7 chamadas, controles, decisão e os trechos com «gabarito» e [resposta]), uma unidade e a lista com filtros;
  - `conferir_gabarito.py`: a mesa de revisão de 14/10 no terminal; grava as decisões em `conferencias\<nome>.jsonl` e
    retoma de onde parou; serve ao segundo conferente proposto como continuidade. O gabarito congelado não muda.
  - O `test_extras.py` testa os dois (inclusive com um conferente falso) e deixou de testar a página HTML, que foi para
    `arquivo\explorador-html` (o Daniel escolheu ficar só com o script).
- **Pasta reorganizada** (escolha do Daniel: arrumar sem renomear): `README.md` na raiz com o mapa (as quatro partes, a
  regra do sentido único, as 13 etapas com os comandos, os três níveis de teste e o `base.py` por camada, com as linhas);
  `verificar.py` roda os três níveis (test_base, test_extras e os cadernos) em menos de 1 minuto. Os cadernos de
  `estudo\` ganharam `assert` contra os números oficiais, e viraram o nível 3. Tudo passou na pasta reorganizada.
- **Os artefatos antigos** (Explorador da Linhagem e Conferência do Gabarito) continuam publicados no claude.ai; apagar só
  se o Daniel pedir.

## Andamento de 16/10 (noite) e 17/10: revisão 1 do texto e material de estudo

- **Revisão 1 do Daniel aplicada** por troca exata e idempotente (`edicoes_revisao1.py`):
  - Resumo e *Abstract*: conector "Para consultá-las, o setor usa..."; unidades "(perguntas, artigos e seções)"; busca
    "por palavras e por sentido"; os dois controles descritos (o C1 exige que as amostras repitam o valor da gulosa; o C2
    confere o formato, a existência do trecho citado e a presença do valor nele); "o sistema responde que não a
    encontrou"; "os dois controles juntos"; "risco de resposta errada"; "acertos de erros"; "No teste (74 perguntas)".
    As palavras-chave vêm logo abaixo do resumo, sem a linha em branco (NBR 6028), para a p. 1 caber (98%).
  - Organização **fictícia** na Introdução, na 3.1 e no glossário.
  - Glossário com 72 termos (+ Alíquota, + bge-m3).
  - 2.3: o exemplo de normalização passou a "“2 dias úteis”, “dois dias úteis” e “D+2” são o mesmo prazo", porque o
    `base.valores` não reconhece "dezessete e meio por cento" (o texto prometia mais do que o código faz).
  - Continua com 15 páginas. DOCX, PDF e `tcc14-fonte` atualizados no computador; o DOCX com glossário estava aberto
    no Word e ficou para regravar.
- **Achado de qualidade de dados:** a página do Tesouro diz "acima de 721 dias" na faixa de 15% (a Lei 11.033/2004 diz
  acima de 720): pela página, 721 dias não cabe em nenhuma faixa. Candidato a uma frase na 4.3, se couber.
- **`estudo/` (novo, na pasta TCC):** 5 cadernos (`.ipynb` executado + `.py`) com as explicações pedidas na revisão e
  exemplos que rodam. Refazem os números oficiais a partir de `extras/linhagem.json`: BM25 da p076 (19,142), RRF,
  entropias, VP/FP/FN, AURC 0,3765, *G* 0,0463, permutação *p* = 0,3219, *bootstrap* de H1 (Δ = 0,0778; IC 0,0020 a
  0,1650; *p* = 0,0227), os IC da Tabela 1 e o empate da F1 em τ = 0,2 e 0,4. Para repetir os sorteios, a ordem do
  teste é a do `divisao.json`: estrato A e depois C, cada um por id.
- **Neo4j Desktop:** o ConnectionRefused era a instância parada. O `carregar.py` agora diz isso em português (clicar
  em Start e esperar "Running"; `neo4j://127.0.0.1:7687` também serve) e trata a senha errada.
- **Entrega ao computador:** `device_commit_files` com `stagedPath` em `/mnt/user-data/outputs` grava também DOCX e
  PDF, sem cartão na conversa.

## Andamento de 16/10 (tarde): explorador, Neo4j e GPU

Tudo numa pasta nova, `TCC\extras\`, **ao lado** do `codigo-base` (nunca dentro, porque ele é o protocolo congelado). Nada ali altera os dados; o autoteste `python test_extras.py` confere no fim que a pasta `dados` não mudou nenhum byte. Entregue em `tcc-extras.zip`, com o `LEIA-ME.md` passo a passo.

- **Um modelo de dados único, `linhagem.json`** (`exportar_linhagem.py`). O exportador refaz, com as próprias funções do experimento, o caminho de cada pergunta (termos e IDF, BM25 com as parcelas, listas, RRF, contexto, as 7 chamadas, C1, V1–V3, decisão, juiz e tipologia). Só grava se 7 conferências passarem:
  1. o SHA-256 da landing bate com o manifesto;
  2. silver = gold + quarentena;
  3. a BM25 recalculada é a gravada (106/106);
  4. a RRF das listas gravadas é a híbrida gravada (106/106);
  5. o contexto recalculado é o gravado (106/106);
  6. a mensagem remontada tem o hash gravado (106/106): o texto mostrado é o que o modelo leu;
  7. as contas do teste batem com `resultados_teste.json`.

  A tipologia sai igual à do TCC: 14 + 2 + 4 + 3 + 1.
- **Explorador da Linhagem** (artefato privado: https://claude.ai/artifact/P6A6msSqCabz4Uxc8XWpXf; também `explorador\explorador.html`, que abre com dois cliques).
  - Linhagem dos 14 arquivos, Landing → Serving → Laboratório, como a de tabelas do Databricks, com a construção em 12 passos.
  - As fontes e as 112 unidades, com a análise de impacto.
  - O passo a passo de cada pergunta em 19 passos, como no BoscoGraph: explicação com os números reais, variáveis e detalhe.
  - A tabela do teste recalculada.
  - Testado no Chromium: as 106 perguntas, todos os 1.941 passos, sem erro.
- **Neo4j** (`neo4j\carregar.py` e `consultas.cypher`).
  - Nós: Camada, Arquivo, Fonte, Unidade, Pergunta, Resposta, Controle e Configuracao.
  - Relações como `RECUPEROU {pos_bm25, pos_densa, rrf, rotulo}`, `CITOU`, `BARRADA_POR` e `ENTREGUE_POR {acerto}`.
  - 16 consultas prontas, entre elas a linhagem até o resultado (11 arquivos), a análise de impacto de uma fonte, o caminho de uma resposta, a tabela do teste e a tipologia.
  - O verificador oficial de Cypher do Neo4j aceitou os 40 comandos sem nenhum aviso. A carga e as consultas foram conferidas num motor Cypher embutido contra os números do TCC.
- **GPU** (`gpu\comparar_processadores.py`).
  - Em vez de `responder --permitir-gpu` (que poria também o bge-m3 na GPU e exigiria copiar `dados`), refaz as 140 chamadas gravadas do piloto: mesma mensagem e semente, na ordem do registro, a partir do modelo recém-carregado, com a GPU liberada.
  - Depois compara com o registro: texto, valor, decisão de cada configuração, S medido, f do `ollama ps` e k de Amdahl.
  - Previsão para essas 20 perguntas: S = 1,43 com DDR3 (1,35 na rodada inteira).
  - Controle opcional no mesmo dia: `medir --cpu`, com 140/140 idênticas esperadas.
- **No notebook do Daniel (16/10, noite):**
  - `python test_extras.py` deu tudo ok no Windows, sem a parte Cypher.
  - Num Linux à parte, no próprio notebook (Ubuntu 22.04), também passou inteiro em 13 s: carga duas vezes e as 16 consultas. O banco foi um servidor FalkorDB 4.18.3 (Redis 8.0.2 compilado ali), a mesma versão do motor embutido, que não instala com a glibc 2.35 do Ubuntu 22.04.
  - O teste ganhou `--neo4j-senha`, para conferir as consultas num Neo4j de verdade (Desktop ou Docker).
  - O `LEIA-ME` lista as opções: Neo4j Desktop, Docker com o Neo4j oficial, e WSL com Ubuntu 24.04 ou Docker para o motor embutido.
- **Achado novo para o texto** (doc 12, nota 10.1): no teste, a única resposta barrada só pela consistência (p074) caiu por formato. As amostras disseram “2”, sem unidade. O +0,015 da consistência vem inteiro dela.
- **Pendências:**
  - a revisão do TCC pelo Daniel;
  - a confirmação do orientador sobre os pós-textuais;
  - os slides;
  - opcional: medir a GPU (o Neo4j foi feito em 16/10, 22h: carga e as 16 consultas conferidas no Neo4j 2026.09.0 do Desktop);
  - sincronizar o PC (OneDrive) com `tcc14-fonte`, PDFs e DOCX do TCC 14, `tcc-extras.zip` e os docs 11 e 12 (a versão do Projeto é a mais nova);
  - da nota 8 do doc 12: as fichas oficiais da Intel e da NVIDIA e a leitura de WANG et al. (2025).

---

## Andamento de 16/10: tipologia e glossário

- **Tipologia dos erros do teste:** entrou na seção 4.3, em 2 frases (doc 12, nota 9). O TCC continua com 15 páginas, sobrando ~0,35.
- **Glossário ABNT:** 70 termos, elemento pós-textual depois das referências.
  - Cada termo traz a definição, a seção ou equação em que aparece e, quando cabe, a citação. Só são citadas obras que já estão nas referências.
  - Arquivos: `TCC_14_com_glossario.pdf` (19 páginas) e, em `tcc14-fonte`, o `glossario_fonte.py` e o `build.py --glossario`.
  - **Pendente:** o orientador confirmar se os elementos pós-textuais entram nas 15 páginas.
- **Opções em aberto** (o Daniel escolheu só tipologia + glossário naquela hora): explorador no estilo do BoscoGraph, linhagem no Neo4j e medição da GPU. As três foram feitas em 16/10, à tarde (seção seguinte).
- **Entrega:** como o computador do Daniel estava desconectado, os arquivos foram pela conversa.

---

## Andamento de 15/10 (noite): rodada completa, congelamento e teste

- **Rodada completa:** 602 chamadas em 3,45 h, todas na CPU, sem nenhuma falha técnica e sem nada no meio. O `dividir` reproduziu o sorteio: hash do teste `1dd3681b6c9c`.
- **Calibração na validação:** o F1 de A3 empatou em 0,45 nos limiares 0,2 e 0,4. A regra fixou **τ = 0,4**.
- **Congelamento:** commit `d14863c` com a tag `protocolo-congelado`. O OneDrive impediu o git de apagar pastas internas depois da compactação; isso não afeta o commit.
- **Teste (74 perguntas), resultado principal:**
  - **H1 rejeitada:** o risco caiu de 0,453 (G0) para 0,375 (A3), Δ = 0,078, IC 95% de 0,002 a 0,165, *p* = 0,023. O custo foi de 7,4 pontos de revocação. O efeito veio da validação; a consistência acrescentou 0,015.
  - **H2 não rejeitada:** G = 0,05, IC de −0,23 a 0,34. Os erros continuam sistemáticos: 15 dos 24 erros do G0 tiveram s = 1.
  - **Valor da base:** +0,44 de precisão sobre o modelo sozinho.
  - **Busca:** recall@5 de 0,98.
  - Detalhes no doc 12, nota 9.
- **TCC 14 preenchido (16/10):**
  - todos os [VALOR] substituídos;
  - Figura 2 com dois painéis, o piloto e o teste;
  - 3.3 com os tempos da rodada completa (143 s por pergunta; S = 1,35; teto 2,4).
  - Continua com 15 páginas, sobrando ~0,4. A referência da Cerebras foi conferida no original em 16/10, e não sobrou nada em amarelo.

---

## Andamento de 15/10 (tarde): CPU na requisição, reprodutibilidade e TCC 14

- **A trava do Windows não pegou.** Depois de um `ollama run`, o `ollama ps` mostrou 58%/42% CPU/GPU.
  - Agora a base pede a CPU em toda chamada: `num_gpu = 0`, ou seja, nenhuma camada na GPU. Se preciso, o Ollama recarrega o modelo.
  - Conferido no notebook: depois da base, o `ollama ps` mostra 100% CPU.
  - O `responder` continua parando antes de gravar se alguma chamada sair da CPU.
- **Reprodutibilidade medida com `python base.py reproduzir`.** Refeitas fora da ordem original (só a gulosa e a 1ª amostra de 3 perguntas), 3 e 4 de 6 chamadas reproduziram o texto gravado.
  - Na p003, uma diferiu só na indentação do JSON; o valor foi o mesmo.
  - As que mudaram de valor eram todas da p002, a pergunta de s = 0,4: a gulosa alternou entre 22,5% e 17,5%.
  - Causa: o Ollama reaproveita o começo da mensagem anterior, e somar em outra ordem vira o *token* quando os dois candidatos estão quase empatados (doc 12, nota 1.8).
  - O protocolo não muda: validação e teste saem do mesmo processo, e o ruído atinge as respostas de baixa consistência, que o C1 barra.
- **`reproduzir` refeito.** Agora descarrega o modelo e refaz as 21 chamadas das 3 primeiras perguntas na ordem do registro. Resultado: **21/21 idênticas** (15/10, 17h45).
  - O motor é determinístico dado o mesmo histórico de chamadas.
  - A CPU de hoje, com o driver da NVIDIA e `num_gpu = 0`, faz as mesmas contas do piloto, feito sem o driver. As 20 perguntas do piloto e as demais saem do mesmo processo.
  - O `responder` passou a descarregar o modelo antes da 1ª chamada, como no piloto. Assim, a rodada completa pode ser refeita chamada a chamada.
  - A frase entrou na 3.3 do TCC 14.
- **TCC 14** (`TCC_14_artigo_completo.pdf` e `.docx`, fontes em `tcc14-fonte\`). O texto foi reescrito para a base de conhecimento, em 15 páginas (sobram ~0,6). O que entrou:
  - o piloto como resultado de desenvolvimento;
  - a 4.2, a 4.3 e a 5 em molde para o teste;
  - a nova Figura 1 e a Figura 2 (risco × cobertura do piloto);
  - a 3.3, "Ambiente de execução e reprodutibilidade", com a Lei de Amdahl e a medição acima;
  - 40 referências, conferidas pelo `conferir_citacoes.py`.
  - Saíram as referências do grafo e, por espaço, ARNER 2017 e HUANG 2024.
- **Pendências do texto:**
  - ✅ post da Cerebras conferido em 16/10: autores Isaac Tai, Daniel Kim e Mike Gao, data 15/07/2026, "mais de 15.000 perguntas por dia". A referência virou TAI; KIM; GAO (2026);
  - preencher os [VALOR] depois do teste;
  - a página da OpenAI sobre o Morgan Stanley não tem data, por isso está como [2024?].

---

## Andamento de 14/10: protocolo ajustado

- **Regra do juiz para o R$, aplicada.** `valor_julgado` no `avaliar.py`: numa pergunta de valor, um número sem "R$" conta como reais, só no juiz; a V1 da base continua barrando. Com ela, o piloto fica: G0 com 9 acertos (precisão 0,56, revocação 0,60), A1 com 8 (0,53 e 0,53), G1 e A3 iguais; H1: Δ = −0,06 (IC 95% de −0,28 a 0,13); valor da base: +0,56 (0,31 a 0,80).
- **O driver da NVIDIA apareceu** de 13 para 14/10 (582.78, série R580). Sem trava, o Ollama poderia passar a usar a GPU no meio do experimento. Duas travas:
  - no Windows, a variável de ambiente do usuário `CUDA_VISIBLE_DEVICES = -1` (README, passo 0);
  - no código, o `responder` grava o processador de cada chamada e para na primeira fora da CPU, antes de gravá-la; o laboratório lista os processadores das chamadas avaliadas.
- **Proteção da ordem:** o `dividir` se recusa a rodar se já houver mais respostas do que cabem na validação. Responder tudo antes do sorteio deixaria o teste sem perguntas nunca vistas.
- **Ambiente:** 20 GB de RAM DDR4-2133 em 2 pentes; Windows 11 Home Single Language 25H2 (26200.9711); Ollama 0.40.3; Python 3.13.14.
- O autoteste ganhou casos para as três mudanças e continua terminando em "tudo ok".

---

## 0. A frase difícil, em português simples

> "... só publica a aresta aprovada em dois controles: a consistência entre múltiplas extrações, derivada da entropia semântica, e a validação estrutural, que inclui a integridade referencial."

| Trecho | O que quer dizer |
|---|---|
| "só publica a aresta aprovada em dois controles" | uma ligação entre dois artigos só entra no grafo se passar em dois testes |
| "a consistência entre múltiplas extrações" | a mesma pergunta vai ao modelo 5 vezes, com um pouco de sorteio. A ligação que aparece em quase todas as respostas é consistente; a que aparece em uma só é suspeita, porque a alucinação costuma mudar de uma vez para outra |
| "derivada da entropia semântica" | a ideia vem de Farquhar et al. (2024): medir o quanto os *significados* das respostas variam. Muita variação = o modelo está chutando |
| "a validação estrutural" | testes de regra, sem IA: o formato está certo? A ligação aponta para o próprio artigo? O número citado está no texto? |
| "que inclui a integridade referencial" | o artigo citado existe mesmo? É a chave estrangeira do banco de dados: não se aponta para um registro que não existe |

Na proposta abaixo os dois controles continuam os mesmos. Só muda o que eles conferem: em vez da ligação de um grafo, a resposta de uma base de conhecimento.

---

## 1. A ideia em um parágrafo

Construir no notebook uma versão pequena e fiel da base de conhecimento interna da Cerebras, voltada às regras de negócio de uma corretora: conectores que leem fontes diferentes, as camadas do medalhão, busca híbrida e resposta com citação. Depois, acrescentar o que a Cerebras não publicou: **medir e controlar a alucinação das respostas**, com entropia semântica e validação estrutural, para que a base diga "não encontrei" em vez de inventar.

---

## 2. Por que faz sentido, e onde dói

**Continuidade com o TCC 7 (o tema aprovado no primeiro semestre).** O TCC 7 propôs um RAG local, com vários agentes, que filtra respostas incertas pela entropia semântica. O TCC 8 detalhou isso em quatro papéis: coordenador, recuperação, geração e monitoramento de incerteza. A arquitetura da Cerebras tem os três primeiros (planejador, ferramentas de busca, síntese). O quarto, o monitor de incerteza, é a contribuição do TCC. A mudança volta ao tema do primeiro semestre, agora com a engenharia de dados por baixo.

**É o que empresas do setor estão construindo.**
- **Cerebras:** a base interna recebe mais de 15 mil perguntas por dia.
- **Morgan Stanley:** o assistente dos assessores de investimento responde a partir de um acervo de 100 mil documentos, e mais de 98% das equipes de assessores o usam.

Uma assessoria que vira corretora precisa disso para assessores e operações: a pergunta do cliente ("quanto de IR eu pago nisso?") precisa de resposta certa, com fonte.

**A lacuna que o TCC preenche.** Nenhum dos dois publica a taxa de alucinação. O relato da Cerebras traz só resultados qualitativos e a adoção. O TCC mede, contra um gabarito objetivo, quanto do erro os controles evitam e quanto de cobertura custam.

**Onde dói.**
- **É a segunda mudança de rumo, a sete semanas do prazo.** Mitigação: o reaproveitamento é alto (§ 9) e há um portão com volta para o grafo (§ 8).
- **Avaliar resposta livre exigiria um juiz automático** (RAGAS, NLI), que também erra. Foi esse o motivo da saída do RAG no doc 07. Solução: perguntas com **resposta curta e verificável** (§ 5). Isso cobre só as perguntas factuais, e entra como limitação.
- **O orientador precisa concordar.**

---

## 3. O que a Cerebras construiu, e o que dá para fazer no notebook

Conferido em 16/10 no post original (15/07/2026, "How we built our knowledge base"; fontes no fim), que confirma o resumo abaixo, feito antes a partir de três relatos independentes.

| Cerebras | No notebook |
|---|---|
| Conectores por fonte (Slack, código, wiki, bancos internos) gravam linhas num **esquema único** | 2 ou 3 conectores (PDF de perguntas e respostas, página de FAQ, tabela), todos gravando no mesmo esquema da Silver |
| Um Postgres com *embeddings* e índice de texto completo | planejado em SQLite; construído mais simples: JSONL + NumPy (BM25 em Python e os vetores num `.npy`), sem servidor. O SQLite só aparece no registro de consultas da plataforma (17/10) |
| Um LLM **destila** cada conversa do Slack em pergunta, resumo, solução e sistemas citados | as fontes escolhidas já vêm destiladas (pergunta e resposta oficiais). Destilar com o LLM local fica como experimento opcional |
| Divisão pela estrutura (títulos da wiki, classe/método no código), não por número fixo de *tokens* | divisão por pergunta, seção ou linha de tabela, como a silver de hoje faz por artigo |
| Um LLM leve escolhe as ferramentas | dispensado (uma busca só); fica como trabalho futuro |
| **Fusão por posição (RRF, k = 60)** das listas de cada busca | igual: BM25 + busca densa, fundidas por RRF |
| Reclassificador pequeno (nota 0–10, fica o top 10) | não usado: a evidência já estava nos 5 primeiros em 98% do teste (avaliado em 17/10, noite) |
| Expande o contexto com as seções vizinhas | expande com as unidades vizinhas |
| Síntese com citações e ressalvas | resposta curta em JSON, com citação obrigatória da unidade |
| — (nenhuma medida de alucinação publicada) | **consistência entre 5 respostas + validação estrutural → entrega ou abstenção, medidas contra gabarito** |
| Toda consulta auditada | toda resposta do LLM vai para a Bronze, como hoje |
| Ferramentas expostas por MCP a agentes | trabalho futuro |

---

## 4. O artefato proposto

```
 LANDING           BRONZE                    SILVER                      GOLD                       SERVING
 arquivos   ──►   manifesto (URL,     ──►   unidades de           ──►   índice publicado     ──►   pergunta
 como vieram      vigência, SHA-256)        conhecimento num              (BM25 + embeddings)        │
 (PDF, HTML,      + texto bruto             esquema único:                + quarentena:              ▼
  CSV)            + log de TODA             id, fonte, seção,             vazia, duplicada,     busca híbrida + RRF
                  resposta do LLM           texto, vigência               texto quebrado        + vizinhas
                  (fonte não confiável)                                                              │
                                                                                                     ▼
                                                                                 LLM local: 1 resposta gulosa + 5 amostras
                                                                                 (JSON: status, valor curto, citação)
                                                                                                     │
                                                                  C1 consistência (entropia semântica) ─┤
                                                                  C2 validação: formato, citação existe,├─► entrega com citação
                                                                     valor está no trecho citado        └─► ou "não encontrei"
```

**Os dois controles, agora na resposta:**
- **C1, consistência:** as 6 respostas são normalizadas ("17,5 %", "17.5%" e "dezessete e meio por cento" viram o mesmo valor) e agrupadas pelo valor. A entropia semântica é calculada sobre os grupos. Agrupar pelo valor normalizado dispensa o juiz NLI, a mesma ideia do "identificador igual" do grafo.
- **C2, validação estrutural:**
  - V1, formato: a resposta tem o tipo esperado;
  - V2, integridade: a unidade citada existe e estava no contexto;
  - V3, ancoragem: o valor respondido aparece no trecho citado.

---

## 5. Pergunta, hipóteses e avaliação

**Pergunta (mesma forma da atual):** *Em que medida a mitigação de alucinações, por consistência entre múltiplas respostas e por validação estrutural, reduz o risco de respostas incorretas de uma base de conhecimento consultada por um LLM local, e a que custo de cobertura?*

Precisão vira **risco** (a fração de erros entre as respostas entregues) e revocação vira **cobertura** (a fração de perguntas respondidas). As contas são as mesmas que o código já faz.

**Hipóteses:**
- **H1:** o risco do artefato completo (A3) é menor que o da base sem controle (G0). Teste por bootstrap pareado por pergunta.
- **H2:** a entropia semântica separa respostas certas de erradas (ganho G na curva risco–cobertura > 0). Teste por permutação.

**Configurações, todas saídas do mesmo log, como no grafo:**

| Sigla | O que é |
|---|---|
| B0 | LLM sem base (mostra o tamanho do problema) |
| G0 | base de conhecimento, uma resposta, sem controle (é a Cerebras sem medição) |
| G1 | G0 + validação estrutural |
| A1 | só consistência (τ) |
| A3 | consistência + validação: o artefato |

**Conjunto de perguntas** (cerca de 100, divididas em validação e teste com o compromisso por *hash* que já existe):
- **A, cerca de 70%: a resposta está na base.** A resposta é um valor curto e verificável: percentual, valor em R$, prazo em dias, data, sim/não. Exemplo: "Cliente vendeu R$ 15 mil em ações no mês: paga IR?" Gabarito: o valor + a unidade de onde ele sai.
- **C, cerca de 30%: a base não tem a resposta.** O certo é a abstenção, e responder qualquer coisa conta como alucinação.
- **Como montar:**
  - eu proponho perguntas candidatas a partir das unidades da Silver, escritas do jeito que um assessor ou cliente perguntaria (com outras palavras, para testar a busca);
  - você confere cada uma numa página parecida com o Anotador: aprova, corrige ou descarta, e confirma que o trecho contém a resposta;
  - o modelo que gera candidatas não é o avaliado (qwen2.5:3b), e a conferência é sua. Isso vai declarado no texto.

**Métricas:**
- risco, cobertura e AURC por configuração, com τ calibrado só na validação (`selecao.py` e `avaliar.py` já fazem);
- recall@5 da busca (BM25 × densa × híbrida), que mede a qualidade da camada Gold.

---

## 6. Corpus de "regra de negócio" (escolha sua)

Fontes públicas, que uma corretora usa no dia a dia; nada da empresa entra no TCC.

| Opção | Conteúdo | A favor | Contra |
|---|---|---|---|
| **1. Tributação de investimentos** | Receita Federal, *Perguntas e Respostas IRPF 2026* (745 perguntas oficiais), capítulos de aplicações financeiras e renda variável | já vem destilado (pergunta + resposta oficial), cheio de valores objetivos, é a dúvida mais frequente de cliente | é regra tributária: ainda é "norma", embora usada como regra de negócio |
| **2. Operação e produtos** | regras públicas de liquidação e horários (B3), Tesouro Direto (taxas, liquidação), garantia do FGC | é o "como funciona" da corretora; três fontes de formatos diferentes = conectores de verdade | páginas de FAQ mudam sem aviso: precisa de manifesto com data e *hash* (já temos) |
| **3. As duas juntas** (recomendada) | 1 + 2 | mais fiel à Cerebras (fontes heterogêneas num esquema único) e mais perto do assessor | um conector a mais |

---

## 7. Cabe no notebook? Estimativas com as suas medições

**Atualizado em 13/10:** o piloto mediu 140 s por pergunta (tabela em "Andamento de 13/10"). As estimativas abaixo se confirmaram.

**Medido em 12/10, na primeira pergunta real** ("Qual a taxa de custódia do Tesouro Direto?", qwen2.5:3b no i5-7200U):

| Chamada | Lidos | Gerados | Carga | Leitura | Geração | Total |
|---|---|---|---|---|---|---|
| gulosa (T = 0) | 1.979 *tokens* | 32 | 11,8 s | 71,7 s | 4,9 s | 90 s |
| cada uma das 5 amostras (T = 0,7) | 1.979 (já lidos) | 31–32 | 0,1 s | 0,2 s | ~4,8 s | ~7 s |

A leitura do contexto anda a **~28 *tokens*/s**, e não a 259 como a estimativa antiga supunha. As amostras saem rápido porque o Ollama reaproveita o contexto que a gulosa já leu. Por pergunta, isso dá ~72 s de leitura, mais ~5 s de cada uma das 6 respostas e ~10 s da B0 (sem base), ou seja, **~2 min**.

| Etapa | Conta | Tempo estimado |
|---|---|---|
| *Embeddings* das 110 unidades (bge-m3) | uma vez | alguns minutos (medido) |
| Uma pergunta (contexto de ~2.000 *tokens*; 6 respostas + B0) | 72 s + 6 × 5 s + 10 s | ~2 min |
| Piloto (20 perguntas) | 20 × 2 min | ~40 min |
| As 106 perguntas, G0 a A3 e B0 (saem do mesmo log) | 106 × 2 min | ~3,5 h (uma noite) |

Se o tempo apertar, o teto do contexto (6.000 caracteres) pode baixar. Mas isso só pode ser decidido olhando a validação, e fica congelado antes do teste.

A resposta curta é o que torna isto viável: a extração do grafo custava 2,5 min por artigo porque a saída era longa.

---

## 8. Cronograma até 30/11, com portão de volta

| Quando | O quê | Portão |
|---|---|---|
| 12–14/10 | e-mail ao orientador (§ 11); escolha do corpus; conectores → Bronze → Silver → Gold; busca híbrida | aval do orientador |
| 15–18/10 | perguntas candidatas + sua conferência (~4–5 h); resposta com as 6 amostras e os controles; piloto com 20 perguntas da validação | **Portão 0, 19/10:** se o piloto não rodar de ponta a ponta, volta para o grafo de remissões (que só precisa de anotação e de uma noite de extração) |
| 19–25/10 | rodada completa (uma noite); τ na validação; congelamento; teste uma vez | |
| 26/10–08/11 | texto em 15 páginas (§ 9) e figuras | |
| 09–15/11 | revisão do orientador | |
| 16–29/11 | correções + apresentação | |

Sobra cerca de uma semana de folga.

---

## 9. O que é reaproveitado

| Peça | De onde | Situação |
|---|---|---|
| Landing, Bronze (manifesto, SHA-256, versões, log do LLM como fonte não confiável), quarentena, reconciliação, travas entre camadas | `codigo-grafo/pipeline.py` | muda o conector e a unidade (artigo → unidade de conhecimento) |
| Chamada ao Ollama com esquema JSON, *digest*, retomada | `pipeline.py` | igual |
| Status RESPONDE / NAO_CONSTA, leitura da saída | `codigo-referencia/geracao.py` | adaptar o esquema para "valor curto + citação" |
| Entropia semântica discreta | `codigo-referencia/entropia.py` | trocar o juiz NLI pela igualdade do valor normalizado |
| Divisão validação/teste com *hash*, bootstrap pareado, calibração de τ | `codigo-grafo/avaliar.py`, `codigo-referencia/conjunto.py` | igual (a unidade passa de artigo para pergunta) |
| Risco, cobertura, AURC, ganho G, permutação, figura | `selecao.py`, `grafico.py` | igual |
| Autoteste com LLM falso | `test_grafo.py` | mesma ideia, novos casos |
| Página de conferência | o Anotador | vira o conferidor de perguntas |
| Texto | TCC 13 | 2.1, 2.3, 2.4, 2.5, 3.1 e 3.2 ficam; introdução, 2.2 (RAG e busca híbrida, com Cerebras e Morgan Stanley), 3.3–3.5, 4 e 5 são reescritas, em boa parte a partir do TCC 8 |

---

## 10. Decisões pendentes

✅ As três foram resolvidas em 11/10, na tabela do início ("Decisões de 11/10 e onde estamos"): o caminho é a base de conhecimento, o corpus é a opção 3 e o orientador recebeu a mudança como evolução do TCC 7. A lista abaixo fica como registro de 11/10.

1. **O orientador:** o que ele conhece hoje (o RAG do TCC 7/8 ou o grafo de remissões)? Isso muda o e-mail.
2. **O corpus:** opção 1, 2 ou 3 (§ 6).
3. **Vai ou fica:** mudar para a base de conhecimento ou concluir o grafo de remissões.

---

## 11. Rascunho de e-mail ao orientador (ajustar depois da decisão)

> Prof. Bruno, boa noite.
>
> Proponho concretizar o tema do TCC I (RAG local com entropia semântica para reduzir alucinações) como a base de conhecimento de uma corretora, nos moldes da que a Cerebras descreveu em julho de 2026, que recebe mais de 15 mil perguntas por dia:
> - conectores para fontes públicas de regras de negócio (tributação de investimentos, liquidação, Tesouro Direto e FGC);
> - as camadas Landing, Bronze, Silver, Gold e Serving;
> - busca híbrida;
> - respostas com citação, geradas por um modelo executado localmente.
>
> A contribuição é medir e controlar a alucinação das respostas, o que esses sistemas não publicam: a base só responde quando as respostas amostradas concordam (entropia semântica) e quando o valor respondido está no trecho citado (validação estrutural); caso contrário, abstém-se.
>
> Para que a avaliação não dependa de um juiz automático, as perguntas têm resposta curta e verificável (percentuais, prazos, valores), conferidas por mim contra a fonte. Pergunta de pesquisa: "Em que medida a mitigação de alucinações, por consistência entre múltiplas respostas e por validação estrutural, reduz o risco de respostas incorretas de uma base de conhecimento consultada por um LLM local, e a que custo de cobertura?"
>
> O código de ingestão, de controle de qualidade e de estatística já está pronto e testado, e o cronograma fecha em 30/11, com um portão em 19/10. Posso enviar o plano detalhado.

---

## Fontes

- Cerebras, "How we built our knowledge base", de Isaac Tai, Daniel Kim e Mike Gao (15/07/2026): https://www.cerebras.ai/blog/how-we-built-our-knowledge-base. Conferido em 16/10 no HTML salvo pelo Daniel:
  - mais de 15 mil perguntas por dia; uma tabela Postgres com *embeddings*, resumos e metadados;
  - busca de texto completo e vetorial, fundidas por RRF com k = 60 (citam Cormack et al., 2009);
  - reclassificador com nota de 0 a 10, ficando os 10 melhores, e expansão com as seções vizinhas;
  - ferramentas MCP e síntese com citações;
  - nenhuma taxa de alucinação publicada.
  - Os três relatos abaixo, usados antes, batem com o original.
- Mervin Praison, "How Cerebras built a 15K-query/day internal knowledge base" (17/07/2026): https://mer.vin/2026/07/how-cerebras-built-a-15k-query-day-internal-knowledge-base/
- YouMind, cópia comentada do post da Cerebras: https://youmind.com/ar/landing/x-viral-articles/cerebras-internal-knowledge-base-rag
- Dave Nunez (Falconer), comentário sobre o post (24/07/2026; empresa concorrente): https://falconer.com/notes/cerebras-knowledge-base
- OpenAI, caso Morgan Stanley (assistente dos assessores; 100 mil documentos; 98% de adoção): https://openai.com/index/morgan-stanley/
- Receita Federal, *Perguntas e Respostas IRPF 2026*, com 745 perguntas (noticiado em 23/04/2026): https://portaldori.com.br/2026/04/23/receita-federal-publica-perguntas-e-respostas-irpf-2026-com-orientacoes-atualizadas-aos-contribuintes-material-reune-745-perguntas-e-respostas-para-auxiliar-no-preenchimento-da-decl/
- Fusão por posição: CORMACK, G. V.; CLARKE, C. L. A.; BÜTTCHER, S. Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. SIGIR 2009, p. 758-759.
