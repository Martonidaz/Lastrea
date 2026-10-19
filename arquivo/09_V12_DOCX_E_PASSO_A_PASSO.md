# 09 — TCC v12 em .docx/.pdf e o passo a passo da execução

**Data:** 10/10/2026 · **Arquivos:** `TCC_12_artigo_completo.docx` e `.pdf` (32 p.) na pasta do TCC · **Fonte para regenerar:** `tcc12-fonte/`

---

## O que foi gerado

O .docx foi montado sobre o próprio pacote do TCC 11 (estilos, margens, cabeçalho com número de página, numeração de listas), com o texto integral da v12 (doc 08, versão com a transição assessoria → corretora). As caixas "Para você" do doc 08 **não** entram no TCC.

| Elemento | Padrão seguido |
|---|---|
| Página, margens, fonte | TCC 11: A4; 3 cm em cima e à esquerda, 2 cm embaixo e à direita; Times New Roman 12 |
| 1ª página | TCC 7: título em versalete, negrito, 14 pt, à esquerda; autores à direita; resumo, palavras-chave e *abstract* em 11 pt, espaço simples |
| Introdução | TCC 7: começa na página 2 |
| Corpo | TCC 11: entrelinha 1,5, recuo de 1,25 cm na primeira linha, justificado (o TCC 7 usa recuo de bloco à esquerda, fora do padrão ABNT) |
| Equações | TCC 11: "**Equação X:** título" acima, imagem LaTeX/mathptmx a 600 dpi, "**Fonte:**" abaixo. A da entropia semântica é a mesma imagem do TCC 11 |
| Tabelas e quadros | TCC 11: tabela com bordas horizontais e cabeçalho cinza; quadro com bordas fechadas; texto 10 pt |
| Referências | TCC 11: 10 pt, espaço simples, alinhadas à esquerda |

**Diferenças deliberadas em relação ao TCC 11** (pequenas e reversíveis):
- seções sem ponto após o número ("1 INTRODUÇÃO"), como pede a NBR 6024;
- títulos marcados como nível de estrutura (o painel de navegação do Word funciona) e "manter com o próximo" em títulos e legendas (nenhuma legenda fica sozinha no pé da página);
- idioma do documento declarado como português (o *abstract* como inglês), para a revisão ortográfica funcionar.

**Novo:** Figura 1 (arquitetura do artefato e do laboratório), desenhada em tons de cinza; o TCC 11 não tinha figura.

## Correções feitas ao montar (em relação ao doc 08)

| Onde | Mudança | Motivo |
|---|---|---|
| 3.5 | o laboratório "retroalimenta o artefato por um único canal declarado: o limiar τ" | o texto anterior dizia que não havia retorno nenhum, o que contradiz a calibração de τ na validação |
| 2.2 e referências | LeNER-Br citado como (ARAUJO et al., 2018) | NBR 6023: entrada pelo último sobrenome |
| Referências | ELMASRI; NAVATHE, 6. ed., Pearson, 2011 | edição brasileira conferida em catálogo de biblioteca; a 7. ed. não foi confirmada |
| Referências | ARNER et al., p. 371-414 | conferido no repositório da Universidade de Hong Kong |
| Referências | ZHU et al. citado pela versão arXiv v4 (2024) | o volume na *World Wide Web* não foi confirmado; a versão arXiv é verificável |
| 3.5 | Figura 1 depois do parágrafo do modelo | evitava um terço de página em branco |

Conferências automáticas: todas as citações têm referência e todas as referências são citadas (50 × 50); as 9 equações, 4 tabelas, 3 quadros e 2 figuras são citadas no texto; o .docx passa na validação de esquema OOXML.

## O que está em amarelo no documento

- `[VALOR]` / `[VALUE]`: preenchidos com `resultados_teste.json` depois da execução confirmatória.
- Ementas das Resoluções CVM 30, 35, 50, 178 e 245: copie a ementa oficial ao baixar cada norma.
- Versões de software (Ollama, Neo4j, bibliotecas), *digest* do modelo e `PROMPT_SHA`: preenchidos no passo 1.
- Trecho do segundo anotador (3.4): fica só se houver segundo anotador.
- Frase sobre a arquitetura em implantação na empresa (4.6): confirmar com o gestor.

## Como regenerar (se o texto mudar)

Na pasta `tcc12-fonte/`: editar `conteudo.txt` (marcação no cabeçalho do arquivo) e rodar `python build.py`. Equações: `python equacoes.py` (exige LaTeX). Figura: `python fig/figura1.py`. Citações: `python conferir_citacoes.py`.

O PDF desta versão foi gerado pelo LibreOffice com Liberation Serif, que tem as mesmas medidas da Times New Roman (mesmas quebras de linha e de página). Para a entrega, exporte o PDF pelo Word (Arquivo → Salvar como → PDF), que usa a Times New Roman de verdade.

---

## Passo a passo até 30/11

Cada passo só começa quando o anterior fecha com o seu entregável.

| # | Passo | Quando | Entregável que fecha o passo |
|---|---|---|---|
| 0 | v12 em .docx/.pdf | 10/10 ✅ | este documento |
| 1 | Ambiente: Python, autoteste, Ollama, modelo | 10/10 | `test_grafo.py` = "tudo ok"; `ollama --version`; `requirements-lock.txt` |
| 2 | Piloto: Res. CVM 50 → bronze, silver, regex, extração de 15 artigos | 10–11/10 | saída do `silver` (nº de artigos, "CQ da silver: ok") e tempo por artigo |
| 3 | Gabarito do piloto: 15 artigos conferidos → `avaliar --conjunto piloto` | 11–12/10 | tabela G0 × A3 do piloto (Portão 0) |
| 4 | E-mail ao orientador com os números do piloto | 12–13/10 | aprovação (Portão 1) |
| 5 | Corpus completo (Res. CVM 30, 35, 50) + silver íntegra | 13–18/10 | `dispositivos.jsonl` sem lacunas |
| 6 | Gabarito completo + `avaliar.py dividir` | 19–25/10 | gabarito `==` + `divisao.json` (Portão 2) |
| 7 | Extração completa + `calibrar` + congelamento (tag) | 26/10–01/11 | `tau.json` + tag `protocolo-congelado` (Portão 3) |
| 8 | Avaliação confirmatória (uma vez) + grafo no Neo4j | 02–08/11 | `resultados_teste.md`, figura, prints |
| 9 | Seção 4 e 5 com números; resumo final | 09–15/11 | texto completo |
| 10 | Revisão ABNT final + envio ao orientador | até 18/11 | PDF enviado (Portão 4) |
| 11 | Correções do orientador + apresentação | 19–29/11 | slides + 3 ensaios |
