# tcc: o texto do TCC

**Lastrea: Base de Conhecimento com Controle de Qualidade de Dados para Mitigar Alucinações de Modelos de Linguagem**
(Daniel Marton Barbosa; orientador: Prof. Dr. Bruno Bustamante Ferreira Leonor; coorientador: Prof. Dr. Benedito
Manoel de Almeida). A versão atual é a **17**, de 29/10/2026, no ramo `tcc16-objetividade`. A documentação é entregue até **17/11/2026**.

| Arquivo | O que é | Para quê |
|---|---|---|
| `TCC_17_com_glossario.docx` e `.pdf` | **o documento de entrega**: as 25 páginas do título às referências e, depois delas, o glossário (88 termos), que não conta no limite; 31 páginas ao todo | abrir no Word e exportar o PDF da entrega (seção 3) |
| `TCC_17.docx` e `.pdf` | o mesmo texto sem o glossário: 25 páginas, a última com 99% (no LibreOffice) | conferir o limite de páginas |
| `TCC_16*` e `TCC_15*` | as versões anteriores: o TCC 16 (24/10, 23 páginas) e o TCC 15, **impresso e entregue aos orientadores em 23/10** (15 páginas; os hashes estão no doc 14) | comparar; o TCC 15 é o que os orientadores estão lendo |
| `glossario_referencia.md` | definições de termos do trabalho, cada uma com a referência de onde veio, em texto livre | material de apoio; não entra no TCC |
| `fonte/` | tudo o que gera os arquivos acima: o texto (`conteudo.txt`), as figuras, as equações e os scripts | `fonte/LEIA-ME.md` |

**Nunca edite o `.docx` nem o `.pdf` à mão:** a próxima geração apaga a mudança. Edite só o `fonte/conteudo.txt`.
As versões 12 a 14 estão em `historico/textos/`. No Google Docs há uma cópia do `TCC_17_com_glossario` para ler e
comentar (o link está no doc 13); os comentários voltam à mão para o `conteudo.txt`.

## 1. O que o TCC 17 tem (e o que mudou desde o 15 impresso)

| | TCC 15 (impresso, 23/10) | TCC 17 (29/10) |
|---|---|---|
| Páginas (título às referências) | 15 (o limite era 15) | 25, a última com 99% (o limite passou a 25 em 23/10) |
| Figuras | 2 | 6: as duas buscas e a RRF (2.2), a qualidade de dados (2.4), a visão geral da Lastrea e o fluxograma de uma pergunta (3.2), a gulosa e as amostras (3.2) e o risco e a cobertura (4.1 e 4.2) |
| Tabelas e quadros | 1 tabela | 4 tabelas (o gabarito, os resultados, os testes da 4.2 e a tipologia dos erros) e 5 quadros (o medalhão, a classificação das respostas, o mercado, o ambiente e as configurações) |
| Equações | 6 | 7 (a 7ª: o tamanho da amostra, na 3.4) |
| Glossário | 75 termos, contava nas páginas | 88 termos, depois das referências e fora do limite |
| Citações e referências | 43 e 43 | 53 e 53 |

Como cada mudança foi decidida: a revisão de objetividade nos docs 14 e 18 (TCC 16) e a proposta aprovada do TCC 17
no doc 22. A linha a linha está no registro (seção 5).

## 2. Como gerar de novo

Edite só o `fonte/conteudo.txt` (a marcação está na primeira linha dele) e, com o ambiente do TCC ativo:

```powershell
cd texto\fonte
python glossario_fonte.py       # só se mudou um termo do glossário
python build.py                 # conteudo.txt -> build\TCC_17_artigo.docx e a cópia texto\TCC_17.docx
python medir.py                 # o PDF pelo LibreOffice (texto\TCC_17.pdf) e quanto cada página ocupa; avisa se passar de 25
python conferir_citacoes.py     # toda citação tem referência, e toda referência é citada: "nenhuma" nas duas listas
python build.py --glossario     # o documento de entrega, com o glossário (texto\TCC_17_com_glossario.docx)
python medir.py --glossario     # o PDF dele
cd ..\..
```

O passo a passo de cada script, das figuras e das equações: `fonte/LEIA-ME.md`. O `python testes\test_texto.py`
(no `verificar.py`) confere as citações, as seções, as figuras até 16 cm, a numeração e o glossário.

## 3. Antes de entregar

1. Abra o `TCC_17_com_glossario.docx` no Word e exporte o PDF (Arquivo › Exportar › Criar PDF).
2. Confira as **25 páginas**, do título às referências (o glossário vem depois e não conta). O LibreOffice e o Word
   quebram as linhas quase igual, mas não exatamente; no LibreOffice, a última página ocupa 99% (desde 30/10:
   a margem é pequena, então confira no Word; se passar, o item 3 diz o que fazer).
3. Se o Word passar de 25, o ajuste mais barato é liberar uma ou duas linhas antes de uma figura ou tabela que tenha
   pulado para a página seguinte (o `python medir.py` mostra onde cada página termina). A largura de cada figura é o
   4º campo da linha dela no `conteudo.txt` (a Figura 6, por exemplo, começa com `6 | Risco e cobertura`).

## 4. O texto durante a revisão dos orientadores

O TCC 15 foi impresso e entregue ao orientador e ao coorientador em 23/10/2026 (commit `4a78c55`; os hashes estão no
doc 14). O `main` continua igual a ele até a revisão voltar. A revisão de objetividade (doc 18), o TCC 16 e o TCC 17
estão no ramo `tcc16-objetividade`. Quando as anotações dos orientadores voltarem, elas são aplicadas sobre o TCC 17;
as que tocarem frases que já mudaram são conferidas uma a uma, contra o TCC 15 impresso.

## 5. Registro das revisões

| Data | O que mudou |
|---|---|
| 16/10 | os valores do teste entram no texto, tirados de `pesquisa/estudo1/dados/laboratorio/resultados_teste.json` (gerado uma vez, depois da tag `protocolo-congelado`); a Figura 2 ganha dois painéis, o piloto e o teste |
| 17/10 | as configurações passam a se chamar LLM, RAG, RAG+V, RAG+C e RAG+C+V (B0, G0, G1, A1 e A3 no código; a tabela está no README da raiz, seção 4); a Tabela 1 mostra, por configuração, as entregues certas e erradas e as abstenções corretas e indevidas; τ, *s* e *G* são explicados onde aparecem; a referência da OpenAI ganha a data (3 dez. 2024) |
| 18/10 | na 4.2, a análise de sensibilidade do τ (com a resposta errada valendo de 1 a 10 abstenções, o limiar seria o mesmo); na 4.3, por que regras não bastam em geral (Church, 1936; Turing, 1937; Xu, Jain e Kankanhalli, 2024) e daí as respostas curtas, de conferência decidível. Para caber, a Figura 1 passa a 15,2 cm e a Figura 2 a 13,5 cm. Três termos novos no glossário: análise de sensibilidade, cálculo lambda e problema da decisão |
| 19/10 | a referência WANG et al. (2025) estava com os prenomes errados; os autores são Rui Wang, Zhiyong Gao, Liuyang Zhang, Shuaibing Yue e Ziyi Gao (conferidos na prévia do ChinaXiv, 202411.00258, na página do primeiro autor na USTB e nos registros do periódico). As outras referências com prenome por extenso pouco conhecido foram conferidas também (Giebler et al., 2020; Alansari e Luqman, 2026; Cerebras, já em 16/10) |
| 22/10 | **TCC 15**: o nome Lastrea (seção 1 deste arquivo); os arquivos passam a se chamar `TCC_15` e ficam nesta pasta |
| 23 e 24/10 | o limite passa a **25 páginas** (dois professores) e o glossário fica fora delas; começa, no ramo `tcc16-objetividade`, a revisão de objetividade (docs 17 a 20) |
| 24/10 | **TCC 16, lote 1** (aprovado pelo Daniel): Resumo e *Abstract* reescritos (293 → 206 palavras; 12 → 5 números; média de 36,6 → 18,7 palavras por frase) e Introdução reescrita num só fio (o problema, por que o LLM alucina, por que não se elimina, a resposta da engenharia de dados, a Lastrea). Quatro referências novas, conferidas na fonte: Banerjee, Agarwal e Singla (2024), Kalai et al. (2025), Magesh et al. (2025) e Reis e Housley (2022). Os scripts passam a gerar `TCC_16`. **16 páginas, a última com 99%** (LibreOffice); 47 citações para 47 referências |
| 24/10 | **TCC 16, lotes 2 e 3** (aprovados): 1.1 e seção 2 em frases curtas, com o ciclo de vida de Reis e Housley abrindo a 2.4, a precisão ligada à exatidão e a revocação à completude, e as métricas de RAG sem gabarito (RAGAS; Gao et al., 2023) contrapostas ao juiz exato; seção 3 com a data de captura separada da vigência, o grão da Silver, a saída do LLM numa fronteira de confiança, o achado de orquestração, a razão da regra do R$ e as camadas exportadas para tabelas Delta (a V2 como integridade referencial em SQL). **18 páginas, a última com 15%**; 49 citações para 49 referências |
| 24/10 | **TCC 16, lotes 4 a 6** (aprovados): Resultados, Discussão e Considerações finais em frases curtas, cada parágrafo abrindo com o seu ponto; precisão e risco lado a lado no teste (0,547 → 0,625); a atribuição à validação marcada como exploratória; na Discussão, o ponto de equilíbrio da troca (4/9) e por que a F1 não é o critério, o erro dominante nomeado (*misgrounded*, 58%), o "22%" como defeito do sistema de origem, o **Quadro 1** (Cerebras, Morgan Stanley, DoorDash, Uber e Lastrea) e RAG+V como a configuração eficiente; nas Considerações finais, as três contribuições, a Lastrea em uso e os trabalhos futuros. Duas referências novas (DoorDash, 2024; Uber, 2025). **19 páginas, a última com 69%**; 51 citações para 51 referências; média de 16,7 a 21,3 palavras por frase em todas as seções |
| 24/10 | **Glossário do TCC 16** (aprovado): 12 termos novos (*lakehouse*, ciclo de vida da engenharia de dados, completude, exatidão, fronteira de confiança, grão, orquestração, RAGAS, resposta mal fundamentada, sistema de origem, tabela Delta, tempo de transação e de validade) e 3 ajustados (precisão, revocação e risco, com a regra "precisão na narrativa, risco na hipótese"). 87 termos; `TCC_16_com_glossario`: 25 páginas (19 de texto + 6 de glossário, fora do limite) |
| 24/10 | **Título novo** (escolha do Daniel): "Lastrea: Base de Conhecimento com Controle de Qualidade de Dados para Mitigar Alucinações de Modelos de Linguagem" (15 palavras; antes, 30). O orientador recebe a versão final impressa para a última avaliação |
| 24/10 | **TCC 16, lote 7** (aprovado): (1) os grupos de perguntas com nomes que dizem o que são, "com resposta na base" e "sem resposta na base", no lugar de "estrato A" e "estrato C" (o termo técnico fica só em "divisão estratificada"); (2) a figura da arquitetura vira duas, a **Figura 1** (visão geral em grafo) e a **Figura 2** (fluxograma de uma pergunta), e a de risco e cobertura passa a **Figura 3**, com um painel embaixo do outro; (3) **Tabela 1** (composição do gabarito, com um exemplo por tipo), **Quadro 1** (as camadas, com a etapa do ciclo de vida e o controle de qualidade de cada uma), **Quadro 2** (as cinco configurações) e **Tabela 3** (tipologia dos 24 erros); a antiga Tabela 1 vira 2, e o antigo Quadro 1, 3; (4) **letra de 12 pt** nas figuras (desenhadas na largura em que entram) e nas tabelas e quadros (antes, 10 pt); na Tabela 2, os rótulos curtos (o Quadro 2 os explica) e o IC inteiro na 2ª linha. Glossário: "Estrato" vira "Grupos de perguntas". **23 páginas, a última com 52%**; 51 citações para 51 referências
| 26/10 | **TCC 16, lote 8** (pedido do Daniel, com o TCC 7 anexado): a formatação do TCC 7 — títulos de seção com ponto ("1. INTRODUÇÃO"), a seção 4 chamada "ANÁLISE E DISCUSSÃO DOS RESULTADOS", palavras-chave e *keywords* separadas por ponto e com maiúscula, uma linha em branco antes delas e os parágrafos sem recuo na 1ª linha (`build.py`); e o que já foi feito: na 3.2, a recaptura diária das fontes (R1) e a Selic por SQL, sem LLM (R2); na 5, R1 e R2 como feitos, e o roteador entre regra e número do dia como trabalho futuro. Uma referência nova, conferida na fonte: Banco Central do Brasil (2026), série 432. **23 páginas, a última com 65%**; 52 citações para 52 referências
| 29/10 | **TCC 17** (aprovado pelo Daniel, doc 22):<br>• **figuras:** três novas, com dados reais do experimento (`fig/figura_conceitos.py`): as duas buscas e a RRF na 2.2, a qualidade de dados na 2.4, e a gulosa com as amostras na 3.2. As Figuras 1 e 2 de antes ficam na 3.2 (agora 3 e 4); a de risco e cobertura passa a ser a 6;<br>• **quadros:** o Quadro 1 dividido (as camadas do medalhão, segundo a literatura, na 2.4; os números da Lastrea viram texto na 3.2); um Quadro 2 com a classificação VP/FP/FN na 2.5; a seção 2.6 com o Quadro 3 do mercado; o Quadro 4 com o ambiente na 3.3;<br>• **definições:** IC, valor-*p*, percentil e 17 termos e siglas, mais a decodificação gulosa explicada na 2.1, com Cormen et al. (2009), referência nova conferida na fonte;<br>• **tamanho da amostra:** o tamanho do gabarito explicado (o custo de execução, sem cálculo de poder) e a Equação 7, com 33% de poder com 74 perguntas e cerca de 314 para 5 pontos;<br>• **ajustes para caber:** as alturas das Figuras 3, 4 e 6 comprimidas, com a letra mantida em 12 pt, e figuras e tabelas reposicionadas.<br>• **tabela na 4.2** (pedido das 14h06): a Tabela 3 reúne os seis testes do teste (diferença, IC 95%, *p* e resultado), com os números do `resultados_teste.json`; a tipologia passa a ser a Tabela 4.<br>**25 páginas, a última com 83%** (LibreOffice); com o glossário (88 termos), 31; 53 citações para 53 referências. Os scripts geram `TCC_17` |
| 29/10, 18h30 | **TCC 17, duas frases** (aprovadas pelo Daniel, doc 23 e doc 11): (1) Quadro 4, "Tempo por pergunta": "143 s em média (57% leitura; 18% conexão local)" — os 25,9 s de conexão local ao Ollama por `localhost` no Windows, medidos na bronze (`segundos` − `total_duration`; `pesquisa/contas/EQUACOES.md`, 6.1); a sugestão de "~14 s" do doc 11 era só do piloto, e o Quadro 4 vale para as 106 perguntas; (2) seção 5, no fim: as camadas já são tabelas Delta, portáveis para o Spark, e a recaptura, para uma ingestão orientada a eventos de mudança. A 1ª forma da linha do Quadro 4, mais longa, quebrava em duas linhas e empurrava a Figura 6 para a página seguinte (26 páginas). **25 páginas, a última com 91%**; 53 citações para 53 referências |
| 30/10, 20h | **TCC 17, a equação de custo e a frase de generalidade** (aprovadas pelo Daniel, 30/10 19h41): (1) seção 4.3: a troca entre os dois erros vira a **Equação 8**, o custo *C*(*k*, τ) = *c*~FP~·FP + *c*~FN~·FN minimizado sobre a configuração e o limiar (pesquisa operacional; a opção de rejeição de Chow, 1970, nova referência); o "4/9" é o mesmo de antes, agora deduzido (de RAG para RAG+C+V, FP 24 → 15 e FN 25 → 29: o custo cai se 9*c*~FP~ > 4*c*~FN~); (2) seção 4.2: "o custo da Equação 8" no lugar de "o custo esperado"; (3) seção 5: "Nada nos controles depende do mercado financeiro: eles pedem só respostas curtas e uma fonte versionada que as contenha, como o dicionário de dados e as regras de qualidade de um *pipeline*." **Para caber em 25 páginas:** o parágrafo das bases de mercado (4.3) ficou mais curto, sem perder nenhuma das quatro diferenças; na seção 5, saiu a frase da recaptura diária e da Selic (já está na 3.2) e encurtaram-se duas outras; a Tabela 4 ganhou colunas mais equilibradas (3770, 2100 e 3200). Glossário: o τ explicado (o que é e de onde vem), o custo da decisão e a pesquisa operacional (90 termos). **25 páginas, a última com 99%**; 54 citações para 54 referências |
| 05/11, 22h | **TCC 18** (doc 24, aprovado pelo Daniel em 05/11): a Lastrea passa a ser uma **plataforma de qualidade de dados com rastreabilidade**, e não uma base de conhecimento; a corretora é o domínio de aplicação.<br>• **título:** "Lastrea: Plataforma de Qualidade de Dados com Rastreabilidade da Fonte à Resposta de um Modelo de Linguagem";<br>• **pergunta e objetivos:** a localização (o quê, quando, onde) e a eficácia dos portões; H₁ e H₁′ sem mudança; a rastreabilidade, descritiva;<br>• **seções novas:** 2.1 qualidade e portões; 2.2 arquitetura de dados e DataOps; 2.3 linhagem, observabilidade e governança; 2.7 trabalhos relacionados (plataformas de dados e barreiras de LLM); 3.2 a plataforma; 3.3 a instanciação; 3.5 as duas avaliações; 4.1 a rastreabilidade (`plataforma/linhagem/rastreabilidade.py`);<br>• **figuras:** quatro novas (`fig/figura_plataforma.py`): o mapa da plataforma (1), o ciclo de DataOps (3), a linhagem PROV da p076 (4) e a matriz de detecção (6); saem a das buscas e o fluxograma; a de risco e cobertura passa a 9,4 cm de altura;<br>• **quadros:** 4 (os portões, a natureza, a ação e a sugestão do catálogo) e 3 refeito; sai o do ambiente (vira texto); a Tabela 1 sem os exemplos (um por grupo, no texto); a Tabela 4 vira a Figura 6;<br>• **referências:** 8 novas, conferidas na fonte em 05/11 (March e Smith, 1995; Moreau e Missier, 2013; Munappy et al., 2020; OpenLineage; Databricks 2026a e 2026b; Great Expectations; DataHub); saem Amdahl, Church, Turing, Cormen, Es et al., Gao et al., Manakul et al., Wang et al. (2025) e o Banco Central; a da Databricks de 2026 passa a 2026c.<br>**25 páginas, a última com 91%** (LibreOffice); com o glossário (99 termos), 32; 53 citações para 53 referências. Os scripts geram `TCC_18` |
