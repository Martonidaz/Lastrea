# 10 — TCC 13: código em cinco camadas e texto em 15 páginas

**Data:** 10–11/10/2026 · **Arquivos:** `TCC_13_artigo_completo.docx` e `.pdf` (15 páginas, do título às referências) · **Código:** `codigo-grafo/` (autoteste "tudo ok") · **Fonte para regenerar o documento:** `tcc13-fonte/`

---

## 1. O código agora anda pelas camadas Landing → Bronze → Silver → Gold → Serving

Cada camada é uma pasta dentro de `dados\`. O dado só anda para a frente, e cada etapa é um comando:

| Camada | O que guarda | Comando que escreve nela | Função em `pipeline.py` |
|---|---|---|---|
| `landing\` | os PDFs exatamente como baixados da CVM | `landing URL` (ou salvar à mão) | `baixar` |
| `bronze\` | `manifesto.jsonl` (URL, captura, vigência, SHA-256), `paginas.jsonl` (texto bruto por página) e `extracoes.jsonl` (respostas brutas do LLM) | `bronze ARQUIVO ...` e `extrair` | `ingerir`, `extrair` |
| `silver\` | `dispositivos.jsonl` (um registro por artigo) e `candidatas.jsonl` (remissões normalizadas, com frequência e V1–V4) | `silver` | `construir_silver` |
| `gold\` | `arestas.jsonl` (publicadas) e `quarentena.jsonl` (o resto, com o motivo) | `gold --tau` | `publicar_gold` |
| `serving\` | CSVs + `carregar.cypher` para o Neo4j | `serving` | `exportar_serving` |
| `laboratorio\` | gabarito, regras, divisão, τ, resultados, figura | `regex` e `avaliar.py ...` | `linha_de_base`, `avaliar.py` |

**A decisão de projeto que mais vale para a banca:** a resposta do LLM entra na **Bronze**, como uma segunda fonte de dados, não confiável. É a tese do TCC escrita na arquitetura: a saída de um modelo recebe o mesmo tratamento de qualquer fonte externa (guardada bruta, conformada na Silver, publicada na Gold só se passar no controle).

Por isso a `silver` roda duas vezes no fluxo:

```
landing → bronze → silver → regex → extrair → silver → (anotação, dividir, calibrar) → gold --tau → serving
```

A primeira `silver` gera os artigos que o LLM vai ler; a segunda conforma as respostas do LLM em remissões candidatas.

**Travas novas (a mesma lógica do `make`):**
- a `gold` se recusa a publicar se `silver\candidatas.jsonl` for mais velho que `bronze\extracoes.jsonl` (você esqueceu de rodar a `silver` depois de `extrair`);
- o `serving` se recusa a exportar se a `gold` for mais velha que a `silver`;
- o `regex` nunca reescreve o gabarito: quando entra uma norma nova, ele só **acrescenta no fim** os artigos que ainda não estão lá (antes, ele mantinha o arquivo e os artigos novos ficavam sem rascunho).

**O que o autoteste confere agora** (`python test_grafo.py`): ingestão idempotente (o mesmo PDF não entra duas vezes); `silver` determinística (rodar duas vezes dá o mesmo arquivo); o gabarito ganha só o artigo que faltava e não gruda na última linha anotada; a `gold` recusa silver desatualizada; publicadas + quarentena = candidatas; **a gold é exatamente a configuração A3 que o laboratório avalia**; o serving recusa gold ausente. Os números calculados à mão continuam os mesmos (G0 = 8 VP / 4 FP, A3 = 7 VP / 0 FP / 1 FN).

O `avaliar.py` passou a ler e gravar tudo em `dados\laboratorio\`, e a variável do gabarito deixou de se chamar `gold` (agora `gab`), para não confundir com a camada Gold.

---

## 2. O texto: de 32 para 15 páginas

Contei as 15 páginas com tudo incluído: página de título e resumos, corpo e referências. No PDF gerado aqui, as referências terminam a 29% da página 15, o que deixa cerca de **0,7 página de folga** para os resultados reais e para pequenas diferenças de paginação do Word.

### O que saiu, o que foi fundido

| Antes (v12) | TCC 13 | Por quê |
|---|---|---|
| 1.1 a 1.6 (problema, pergunta, objetivo geral, específicos, hipóteses, estrutura) | 1.1 "Pergunta, Objetivos e Hipóteses"; o problema ficou na introdução; a 1.6 saiu | as quatro coisas que a banca procura (pergunta, objetivos, hipóteses, justificativa) continuam explícitas |
| 7 objetivos específicos | 5 | os de calibração e avaliação viraram um só, como no desenho experimental |
| 9 equações | 5 (Shannon, entropia semântica, escore de consistência, P/R/F1, AURC + AURC\* + G) | cobertura, risco e a entropia binária foram para o texto, em uma linha cada |
| Quadro 1 (requisitos), Quadro 2 (regras V1–V4), Tabela 1 (configurações), Tabela 2 (parâmetros), Quadro 3 (aplicações), Tabela 4 (taxonomia) | todos viraram texto | as informações continuam lá; tabelas ocupam o dobro do espaço e geram buracos de página |
| Tabela 3 (resultados) | Tabela 1, sem a coluna "Descrição" e com o rótulo da configuração mais explicativo | cabe em uma linha por configuração mesmo com os intervalos de confiança preenchidos |
| Histórico dos LLMs (Markov, Bengio, Brown, Touvron), termodinâmica (Clausius), RAG, GraphRAG, LeNER-Br | fora | não sustentam a pergunta de pesquisa |
| 50 referências | 37 | todas citadas, todas com citação (conferido automaticamente) |

**Referências retiradas:** ARAUJO 2018, BENGIO 2003, BRASIL 2018 (LGPD), BRECK 2019, BROWN 2020, CLAUSIUS 1865, DANG 2026, EDGE 2024, LEWIS 2020, MARKOV 2006, MIAO 2025, NYAMSUREN 2025, TOUVRON 2023, VASWANI 2017, ZHU 2024.

**Referências novas (conferidas na fonte):**
- **DATABRICKS (2026)**, *What is the medallion lakehouse architecture?* (atualizada em 11/09/2026): é ela que define Bronze ("raw, unvalidated data"), Silver ("validated, cleaned, and enriched") e Gold ("highly refined views").
- **GIEBLER et al. (2020)**, *A zone reference model for enterprise-grade data lake management*, EDOC 2020, p. 57-66: fundamenta a camada *Landing* (zona de pouso).
- **MARZ; WARREN (2015)**, *Big data*, Manning, cap. 10 "Serving layer": fundamenta a camada *Serving*.

**Correção de citação:** a v12 citava ARMBRUST et al. (2021) para a "arquitetura medalhão", mas o artigo do *lakehouse* não usa esse termo nem fala em bronze/silver/gold. Agora Armbrust sustenta só o *lakehouse*, e a medalhão é atribuída à documentação da Databricks.

**Outras correções:** CVM definida por extenso na primeira ocorrência; espaços não separáveis dentro das expressões matemáticas (nada de "1" no fim de uma linha e "− *P*" no começo da seguinte); a Equação 2 foi refeita no mesmo padrão das demais (a imagem herdada do TCC 11 saía mais clara e em outra fonte); o tipo de aresta no texto e na figura agora é CONTEM, igual ao código Cypher.

### Figura 1 redesenhada

As cinco camadas em linha; o LLM aparece **acima**, lendo os artigos da Silver e devolvendo respostas brutas para a Bronze; a quarentena sai da Gold; o quadro "Controle de qualidade" lista V1–V4 e a regra s(k) ≥ τ; embaixo, o laboratório, ligado ao artefato só pela seta tracejada "τ congelado". Em tons de cinza, 15,8 × 9,0 cm.

---

## 3. Como preencher os resultados sem passar de 15 páginas

A seção 4 já está escrita no formato final, com `[VALOR]` e alternativas entre colchetes. Ao preencher:

1. troque cada `[VALOR]` pelo número (vírgula decimal) e escolha uma das alternativas `[a / b]`;
2. apague as instruções em amarelo (a primeira frase da seção 4, "Seção em molde...", sai inteira);
3. a Figura 2 entra com **12 cm de largura** (o espaço já está reservado com a altura certa);
4. as consultas Cypher e a captura do Neo4j Browser **não** entram como figura: o resultado delas já tem frase pronta na 4.3; se quiser mostrar a captura, mostre na apresentação;
5. depois de preencher, exporte o PDF **pelo Word** (Arquivo → Salvar como → PDF) e confira o número de páginas.

Se no seu curso as referências não entrarem na contagem das 15 páginas, me avise: dá para devolver o Quadro de regras V1–V4, a Tabela de configurações e as equações de cobertura e risco.

---

## 4. Passo a passo até 30/11 (atualizado)

| # | Passo | Quando | Entregável que fecha o passo |
|---|---|---|---|
| 0 | TCC 13 em .docx/.pdf (15 p.) + código em camadas | 10/10 ✅ | este documento |
| 1 | Ambiente: Python, autoteste, Ollama, modelo | 10/10 ✅ | `test_grafo.py` = "tudo ok" em `C:\venvs\tcc`; Ollama 0.40.2; `requirements-lock.txt` |
| 2 | Piloto: Res. CVM 50 → `landing` → `bronze` → `silver` → `regex` → `extrair --limite 15` → `silver` (v1 e v2) | 10/10 ✅ | saída da `silver` (nº de artigos, "CQ da silver: ok", falhas técnicas) e tempo por artigo |
| 2c | Texto limpo (tachado, títulos) + V3 com intervalos → nova extração do piloto | 11/10 | `silver` com 32 artigos, "CQ ok" e as 90 respostas novas |
| 3 | Gabarito no Anotador: artigos 1 a 15 primeiro, depois 16 a 31 → `avaliar.py avaliar --conjunto piloto --tau 0.6` | 11–12/10 | `gabarito.txt` baixado do Anotador + tabela G0 × A3 do piloto (Portão 0) |
| 4 | E-mail ao orientador com os números do piloto | 12–13/10 | aprovação (Portão 1) |
| 5 | Corpus completo (Res. CVM 30, 35, 50): `landing` + `bronze` de cada uma, `silver`, `regex` | 13–18/10 | `silver\dispositivos.jsonl` sem lacunas |
| 6 | Gabarito completo + `avaliar.py dividir` | 19–25/10 | gabarito `==` + `laboratorio\divisao.json` (Portão 2) |
| 7 | `extrair` (todos) + `silver` + `calibrar` + congelamento (tag) | 26/10–01/11 | `laboratorio\tau.json` + tag `protocolo-congelado` (Portão 3) |
| 8 | Avaliação confirmatória (uma vez) + `gold --tau` + `serving` + Neo4j | 02–08/11 | `laboratorio\resultados_teste.md`, figura, consultas |
| 9 | Seção 4 e 5 com números; resumo final (regras da parte 3 deste documento) | 09–15/11 | texto completo, 15 páginas no PDF do Word |
| 10 | Revisão ABNT final + envio ao orientador | até 18/11 | PDF enviado (Portão 4) |
| 11 | Correções do orientador + apresentação | 19–29/11 | slides + 3 ensaios |

### Passo 1 — concluído em 10/10

| Item | Resultado |
|---|---|
| Ambiente | `C:\venvs\tcc`, Python 3.13.14, fora do OneDrive |
| Bibliotecas (`requirements-lock.txt`) | numpy 2.5.3 · scipy 1.18.1 · matplotlib 3.11.2 · pypdf 6.20.0 |
| Autoteste | "tudo ok" no ambiente novo |
| Ollama | 0.40.2, instalado pelo script oficial (`irm https://ollama.com/install.ps1 \| iex`) |
| Modelo | `qwen2.5:3b` (1,9 GB) |
| Tempo de uma resposta curta | 8,5 s e 6,4 s (modelo já carregado) |

O `requirements-lock.txt` tinha sido gravado em UTF-16 (é o que o `>` do PowerShell 5 faz); converti para UTF-8. Para gerar de novo: `python -m pip freeze | Out-File -Encoding ascii requirements-lock.txt`.

### Passo 2 — piloto v1 (10/10): o que os dados mostraram

| Medida | Resultado |
|---|---|
| Silver | 32 artigos (1 a 31 e 17-A), numeração sem lacunas, anexos A a C fora |
| Extração | 90 chamadas (15 artigos × 6) em 2 h 06 min (15h57 → 18h03): 82 s por chamada, **8,4 min por artigo** |
| Meta do Portão 0 | ≤ 3 min por artigo e < 5% de falhas técnicas |
| Falhas técnicas | **34 de 90 (38%)**, todas por estouro do limite de 768 *tokens*: 6 de 15 na extração gulosa, 28 de 75 nas amostras |
| Onde foi o tempo | as 34 chamadas cortadas levaram 134 s em média (76 dos 123 min); as válidas, 50 s |
| Modelo e versão da instrução | `qwen2.5:3b`, *digest* `357c53fb659c…`; instrução v1 `ae7d6769c011` |

**Causa.** Nos artigos longos (arts. 2, 3, 4, 5, 7, 8 e 13), o modelo listava as partes do **próprio** artigo como se fossem remissões e copiava cada inciso no campo `trecho`, até estourar o limite. No art. 4, por exemplo, a saída repetia "Resolução CVM nº 50, art. 4" com um inciso diferente em cada item. É uma autorremissão em série, que a regra V2 barraria, mas a saída cortada nem chegava a ser JSON válido. O tempo e as falhas eram o mesmo problema.

**Segundo achado.** No consolidado da CVM, as notas de alteração vêm em linha própria ("• Inciso I com redação dada pela Resolução CVM nº 245, de 1º de julho de 2026."), e não entre parênteses. Elas ficavam no texto de 5 artigos: o LLM e as regras viam a Res. 245 como remissão, e o `ALTERADO_POR` ficava vazio.

**O que mudou (instrução v2 `eef4a349c76a`, decidida no piloto, antes de qualquer anotação ou divisão, por falha técnica e não por desempenho):**
- o esquema perdeu o campo `trecho` (só norma e artigo) e ganhou limites (até 25 itens; norma com até 80 caracteres), que o Ollama transforma em gramática: a saída não cresce sem limite;
- a instrução diz que o texto recebido não é uma lista de remissões e traz um exemplo **inventado**, com identificadores que não existem no corpus (art. 99, "Lei Exemplo nº 1.234"): se o modelo copiar o exemplo, a validação barra;
- limite de saída de 1.024 *tokens*;
- a bronze guarda as respostas de todas as versões; a `silver` usa a mais recente (as 90 respostas da v1 ficam como histórico);
- cada resposta passa a registrar os *tokens* e os tempos do Ollama (custo computacional, para o TCC);
- as notas no formato da CVM saem do texto e viram `ALTERADO_POR`: arts. 3, 6 e 7 (Res. CVM 179/2023) e arts. 16 e 17-A (Res. CVM 245/2026); a assinatura saiu do art. 31.

### Passo 2b, agora: piloto com a instrução v2 (PowerShell, dentro de `codigo-grafo`)

```powershell
C:\venvs\tcc\Scripts\Activate.ps1               # se o prompt não começar com (tcc)
$env:PYTHONUTF8 = "1"
python test_grafo.py                            # "tudo ok" (agora com as notas no formato da CVM)
Remove-Item dados\laboratorio\gabarito.txt      # rascunho feito com as notas no texto; nada foi anotado ainda
python pipeline.py silver                       # artigos sem as notas; ALTERADO_POR preenchido
python pipeline.py regex                        # rascunho novo do gabarito
python pipeline.py extrair --limite 15          # instrução nova: refaz os 15 artigos
python pipeline.py silver                       # remissões candidatas da v2
```

Estimativa: 30 a 40 min (a confirmar). Opcional, durante o `extrair`, em outro terminal: `ollama ps`; a coluna PROCESSOR mostra se a 940MX ajuda (ex.: "40%/60% CPU/GPU") ou se é 100% CPU.

Para medir a duração de cada comando no PowerShell, ponha a duração antes do comando (senão a coluna sai da tela):
`Get-History | Format-Table Id, @{N="Duração";E={$_.EndExecutionTime - $_.StartExecutionTime}}, CommandLine -AutoSize`

### Passo 2 — piloto v2 (10/10): tempo e formato aprovados no Portão 0

| Medida | v1 (`ae7d6769c011`) | v2 (`eef4a349c76a`) |
|---|---|---|
| Tempo dos 15 artigos | 2 h 06 min | **38 min** (18h53 → 19h31) |
| Tempo por artigo | 8,4 min | **2,5 min** (o mais longo, art. 13, levou 9,0 min) |
| Falhas técnicas | 34 de 90 (38%) | **0 de 90** |
| Saída por chamada | cortada em 768 *tokens* em 38% das chamadas | 102 *tokens* em média (máx. 666) |
| Leitura da entrada × geração | não medido | 259 *tokens*/s × **5,2 *tokens*/s**: o tempo depende quase só do tamanho da saída |

Processador medido: **Intel Core i5-7200U (2 núcleos, 4 *threads*)**, 20 GB de memória.

**Prévia da qualidade da v2** (substituída pela do passo 2c, abaixo): contra as regras puras, G0 tinha 86 arestas (29 coincidiam) e A3 com τ = 0,6 tinha 28 (27 coincidiam). O exemplo inventado da instrução vazou 4 vezes ("Lei Exemplo nº 1.234" e "art. 99") e foi barrado nas 4. No art. 13, a sequência inventada 21, 22, …, 38 foi barrada pela ancoragem (V3); a única que passou nela (art. 13 → art. 25, porque o 25 aparece no texto por outro motivo) estava só na gulosa (0 de 5 amostras), e a consistência a tirou da A3.

### Passo 2c — três sujeiras no texto e um ajuste na V3 (10–11/10)

| Achado | Onde | O que mudou no código | Teste |
|---|---|---|---|
| A redação revogada aparece **tachada** no consolidado, e o leitor antigo (pypdf) extraía as duas versões | arts. com alteração (Res. 179 e 245) | novo leitor `pdfplumber-sem-tachado-v1`: tira os caracteres cortados por um traço horizontal fino; o manifesto registra o leitor, e a bronze guarda as duas versões | PDF gerado com uma linha riscada |
| Títulos de capítulo e seção grudados no fim do artigo de cima | **15 dos 32 artigos** (ex.: o art. 16 terminava com "Subseção I – … Incisos I a III do art. 3º") | a silver corta do título até o próximo "Art."; só conta como título a linha que começa com CAPÍTULO/Seção/Subseção + romano + travessão, então "conforme Seção II do Capítulo IV" no meio do texto fica | texto com título e com remissão a seção |
| Candidatas velhas pareciam atuais | `silver` depois de mudar o texto | sem resposta vigente, a silver grava candidatas vazias e avisa para rodar `extrair` | reingestão simulada |
| A V3 barrava artigo interno a intervalo | art. 9: "arts. 4º a 7º" → art. 5 e art. 6 (5 de 5 amostras, corretos) | a ancoragem expande intervalos de até 50 números | "4º a 7º" aceita o 5 e recusa o 8 |

As quatro mudanças foram decididas com os artigos do piloto, que vão para a validação; o teste continua intocado. Como o texto mudou, a linhagem (`texto_sha`) descarta as 90 respostas da v2 e o piloto é extraído de novo (cerca de 40 min).

**Prévia com a régua provisória** (dados da v2, texto antigo; régua = as regras da anotação, com as armadilhas já descontadas; **não é o gabarito**):

| | Arestas publicadas | Coincidem com a régua | Sem apoio na régua | Precisão | Revocação |
|---|---|---|---|---|---|
| G0 (extração única, sem controle) | 86 | 27 | 59 | 31% | 73% |
| A3 (artefato, τ = 0,6) | 30 | 27 | 3 | 90% | 73% |

- A A3 manteve a revocação da G0 e quase triplicou a precisão: as amostras recuperam arestas que a gulosa perdeu, e o controle tira as inventadas. Com o gabarito, os números mudam; a forma do resultado é a que a hipótese principal prevê.
- As 3 que passaram: art. 11 → art. 2 e art. 13 → art. 1 caem na **armadilha do anexo** ("inciso II do art. 2º do Anexo B"), a mesma que engana as regras; art. 3 → art. 2 apareceu em 3 de 5 amostras. A armadilha do anexo é boa para a seção 4 ou 5: um erro que nem a validação estrutural nem a consistência pegam, porque o número está no texto e o modelo o repete.
- O grafo interativo ("Grafo do Piloto CVM 50") mostra tudo isso: acima do eixo o que foi publicado, abaixo o que foi barrado, cor pelo que a régua diz, com τ ajustável. Ele é atualizado com a nova extração e, depois, com o gabarito.

### Passo 3, agora: o gabarito no Anotador de remissões

O gabarito não pode ser feito pelo LLM nem pelas regras: ele é a régua da avaliação, e uma régua escrita por um dos sistemas avaliados mediria o sistema contra ele mesmo. O que dá para automatizar é a parte mecânica, e o Anotador faz isso:

- mostra o texto do artigo com as menções destacadas (artigo, outra norma, anexo, parte de artigo, capítulo/seção, a própria norma);
- lista cada candidata das regras (113 nos 32 artigos) com o trecho de onde saiu, uma sugestão e as armadilhas apontadas: artigo de anexo (5 casos), norma no fim de uma coordenação (1), intervalo e lista (cada artigo conta), parte de artigo (vira o artigo);
- exige uma decisão por candidata ("é remissão" ou "não é"); "Marcar como conferido" só libera quando todas estão decididas, e mudar uma decisão depois desfaz o conferido;
- "ver alvo" abre o artigo citado, com o inciso ou o parágrafo marcado; "Faltou alguma?" acrescenta o que as regras não acharam (com aviso se o artigo não existe);
- salva cada decisão na conta do Daniel e gera o `gabarito.txt` no formato do `avaliar.py` (conferido: o arquivo exportado é lido sem erro pelo `ler_gabarito`).

Exemplo resolvido, o art. 2: as regras sugeriram `RCVM50:1 | RCVM50:3`, isto é, duas candidatas. "Pessoas mencionadas no art. 3º desta Resolução" é remissão; "incisos II a V do art. 1º do Anexo B" é artigo de anexo e não entra. Linha final: `== RCVM50:3`.

O caso difícil é o art. 27: "no inciso II do art. 2º e no § 2º do art. 31 da Lei nº 13.810". As regras leem RCVM50:2, mas o inciso II do art. 2º da Resolução é "autoridade central estrangeira", e o trecho fala de indisponibilidade de ativos, que é o inciso II do art. 2º da Lei 13.810. A leitura correta é `LEI13810:2`; o Anotador oferece a troca com um clique.

**Para o texto (3.1, método do gabarito):** pré-anotação por regras, com decisão humana obrigatória por candidata. O risco é o gabarito herdar os erros das regras e favorecer a configuração REGEX; a mitigação é que toda menção a artigo ou norma do texto aparece e exige decisão (nos 32 artigos, todas viraram candidatas), e que as armadilhas conhecidas são apontadas. Se der, peça a um colega da área de *compliance* que anote 8 artigos com o mesmo Anotador (cada pessoa tem a sua cópia, e uma não vê a da outra): a concordância entre os dois (κ de Cohen sobre as decisões por candidata, ou o `avaliar.py concordancia`) vira uma frase na seção 3.1.

### Por que não há RAG (pergunta provável da banca)

- RAG busca, num acervo grande, o trecho certo para uma pergunta e o põe no prompt (LEWIS et al., 2020). Resolve falta de conhecimento e não saber qual documento tem a resposta.
- Na extração, o texto-fonte é conhecido: a silver divide a norma em artigos e cada chamada recebe o artigo inteiro. O pipeline já faz o "aumentar" e o "gerar"; a "recuperação" é determinística e não erra. O medalhão não é um RAG: é a arquitetura de dados em volta dessa geração.
- As alucinações do piloto aconteceram com o texto à vista (exemplo copiado 4 vezes, sequência 21–38 no art. 13): são de fidelidade à fonte, que o RAG não corrige. Ferramentas jurídicas comerciais com RAG alucinaram em 17% a 33% das consultas (MAGESH et al., 2025).
- Os TCC 7 e 8 eram um RAG de perguntas e respostas; saiu na reorientação (doc 07) porque medir alucinação em resposta livre exige um juiz automático que também erra, e porque não cabia no prazo. Remissão tem verdade objetiva.
- O RAG entra depois da Serving: um GraphRAG sobre o Neo4j responderia perguntas de impacto, e herdaria cada aresta inventada. Medir e controlar a precisão do grafo vem antes (PAN et al., 2024).

Inserções propostas (próxima revisão, sem passar de 15 páginas):
- **2.1, depois da frase de Ji et al.:** "A Geração Aumentada por Recuperação reduz a alucinação que decorre da falta de conhecimento, ao inserir no contexto trechos recuperados de um acervo externo (LEWIS et al., 2020), mas não impede que o modelo se afaste do contexto recebido: ferramentas comerciais de pesquisa jurídica baseadas nela alucinaram em 17% a 33% das consultas (MAGESH et al., 2025). Na extração de remissões, o texto-fonte é conhecido de antemão, pois cada chamada recebe o artigo inteiro; a recuperação torna-se dispensável, e a alucinação passa a ser verificável contra a própria fonte."
- **5, trabalhos futuros:** "Um RAG sobre o grafo publicado, que responda a perguntas de impacto percorrendo-o, é o uso natural do artefato, e sua confiabilidade depende da precisão das arestas que este trabalho mede e controla (PAN et al., 2024)."
- **Referências:** LEWIS, Patrick *et al.* Retrieval-augmented generation for knowledge-intensive NLP tasks. *In*: ADVANCES IN NEURAL INFORMATION PROCESSING SYSTEMS, 33., 2020. **Proceedings** […], p. 9459-9474 (volta da v12) · MAGESH, Varun; SURANI, Faiz; DAHL, Matthew; SUZGUN, Mirac; MANNING, Christopher D.; HO, Daniel E. Hallucination-free? Assessing the reliability of leading AI legal research tools. **Journal of Empirical Legal Studies**, v. 22, n. 2, p. 216-242, 2025. DOI: 10.1111/jels.12413.

### Achado para o texto e a apresentação: o modelo alucinou no primeiro teste

Em 10/10/2026, com Ollama 0.40.2 e `qwen2.5:3b` (parâmetros padrão do `ollama run`), à pergunta "Em uma frase: o que é liquidação em D+2?" o modelo respondeu:

> "Em D+2, uma liquidação é uma promoção ou desconto especial aplicado a um produto ou serviço que termina no dia seguinte da data inicialmente programada."

A resposta é fluente, confiante e errada. Na B3, a liquidação de ações em D+2 é a entrega dos ativos e do dinheiro dois dias úteis depois do pregão (a migração para D+1 está prevista para fevereiro de 2028, segundo a própria B3); o modelo trocou a liquidação financeira pela "liquidação" do varejo e ainda se contradisse ("dia seguinte" não é D+2). É a definição de alucinação do TCC em um exemplo do próprio domínio. Bom para abrir a apresentação e, se couber, em uma frase da Introdução. A ressalva para a banca: a pergunta foi feita sem texto de apoio, e no experimento o modelo extrai remissões de um texto que recebe, o que muda o tipo de erro (aresta inventada, e não definição inventada).

### Pendências do texto (entram juntas na próxima revisão do documento)

- referência OLLAMA: versão 0.40.2;
- seção 3.2: Python 3.13.14, numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2 e **pdfplumber** (versão do novo `requirements-lock.txt`; o pypdf saiu);
- seção 3.2: *digest* do modelo (12 primeiros caracteres), que o piloto grava em `bronze\extracoes.jsonl`;
- referência NEO4J: versão do banco, quando o DBMS for criado no Neo4j Desktop;
- seção 3.2: processador Intel Core i5-7200U (2 núcleos, 4 *threads*);
- seção 3.1: a regra de anotação exclui também os anexos;
- seção 3.2 ou 4: o exemplo inventado vazou 4 vezes no piloto e foi barrado nas 4 (prova de que o desenho funciona);
- seção 3.2: o modelo devolve só norma e artigo (sem trecho); o esquema limita a lista e os campos; a instrução traz um exemplo inventado com identificadores inexistentes no corpus; as notas de alteração da CVM vêm em linha própria (atualizar o exemplo citado);
- seção 4 ou 5: o piloto v1 (38% de saídas cortadas, 8,4 min por artigo) como evidência de que um modelo de 3B confunde o artigo com a lista de remissões, e de que o controle de formato também é controle de custo;
- opcional: o exemplo de D+2 na Introdução (cerca de 45 palavras; cabe na folga de 0,7 página);
- seção 3.2: a silver tira a redação tachada e os títulos de capítulo e seção; a V3 aceita o número que está dentro de um intervalo citado ("arts. 4º a 7º");
- seção 3.1: pré-anotação por regras com decisão humana por candidata, as armadilhas apontadas e, se houver, a concordância com um segundo anotador;
- seção 4 ou 5: a armadilha do anexo engana o modelo e as regras (o número está no texto, então V3 e consistência não pegam);
- seções 2.1 e 5 + referências: o parágrafo sobre RAG e o GraphRAG como trabalho futuro (texto pronto acima).

---

## Como regenerar o documento

Na pasta `tcc13-fonte/`: editar `conteudo.txt` e rodar `python build.py` (gera `build/TCC_13_artigo.docx`). Equações: `python equacoes.py` (exige LaTeX). Figura: `python fig/figura1.py` (confere sozinho se algum texto saiu da caixa). Citações × referências: `python conferir_citacoes.py`. Páginas e ocupação de cada página: `python medir.py` (exige LibreOffice).
