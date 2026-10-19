// =====================================================================================================
// Consultas prontas sobre a linhagem do experimento, depois do `python carregar.py --senha ...`.
// No Neo4j Browser: cole uma consulta por vez e rode com Ctrl+Enter. As que devolvem `caminho`
// aparecem como grafo, e as outras, como tabela. "Esperado" é o resultado no experimento congelado.
// =====================================================================================================

// 1. O que há no banco: nós por rótulo.
//    Esperado: Resposta 742 · Unidade 112 · Pergunta 106 · Arquivo 14 · Camada 6 · Configuracao 5 · Controle 4 · Fonte 4
MATCH (n)
RETURN labels(n)[0] AS rotulo, count(*) AS nos
ORDER BY nos DESC, rotulo;

// 2. A linhagem dos arquivos, como a de tabelas do Databricks: cada seta é uma etapa (veja r.comando).
MATCH caminho = (:Arquivo)-[:ALIMENTA]->(:Arquivo)
RETURN caminho;

// 3. De onde vem o resultado do teste: tudo o que está antes dele na linhagem, a qualquer distância.
//    Esperado: 11 arquivos. Ficam de fora gold/quarentena.jsonl e gold/indice.json, que não alimentam nada.
MATCH (a:Arquivo)-[:ALIMENTA*]->(:Arquivo {id: 'laboratorio/resultados_teste.json'})
RETURN DISTINCT a.id AS arquivo, a.camada AS camada
ORDER BY camada, arquivo;

// 4. Análise de impacto: se o regulamento do FGC mudar, quais perguntas leram trechos dele?
//    São as respostas a refazer. Troque 'FGC' por 'TD', 'B3-TD' ou 'RFB-IRPF'.
MATCH (:Fonte {id: 'FGC'})-[:GEROU]->(u:Unidade)<-[r:RECUPEROU]-(q:Pergunta)
WHERE r.no_contexto
RETURN q.id AS pergunta, q.conjunto AS conjunto, collect(r.rotulo + ' ' + u.id) AS trechos
ORDER BY pergunta;

// 5. O caminho de uma resposta: do arquivo da landing até a pergunta, passando pelo trecho citado.
MATCH caminho = (:Arquivo {id: 'landing'})<-[:VEIO_DE]-(:Fonte)-[:GEROU]->(:Unidade)<-[:CITOU]-(:Resposta {execucao: 'rag', amostra: -1})<-[:TEVE_RESPOSTA]-(:Pergunta {id: 'p076'})
RETURN caminho;

// 6. A mesma pergunta por dentro: a gulosa, as 5 amostras e a sem base, na ordem em que foram feitas,
//    com o trecho que cada uma citou. Esperado (p076): a gulosa e as amostras 1, 2 e 5 dizem 9h30 citando T2,
//    a amostra 3 diz 13h e a amostra 4 diz 9h30 citando T1.
MATCH (q:Pergunta {id: 'p076'})-[:TEVE_RESPOSTA]->(r:Resposta)
OPTIONAL MATCH (r)-[c:CITOU]->(u:Unidade)
RETURN CASE WHEN r.execucao = 'sem_base' THEN 'sem base (B0)' WHEN r.amostra = -1 THEN 'gulosa'
            ELSE 'amostra ' + toString(r.amostra + 1) END AS chamada,
       r.semente AS semente, r.resposta AS resposta, c.rotulo AS citou, u.id AS unidade, r.igual_gulosa AS igual_a_gulosa
ORDER BY r.ordem_no_registro;

// 7. As contas do teste por configuração: a tabela da seção 4.2 do TCC.
//    Esperado (entregues/certas): A1 52/29 · A3 40/25 · B0 28/3 · G0 53/29 · G1 41/25
MATCH (q:Pergunta {conjunto: 'teste'})-[e:ENTREGUE_POR]->(c:Configuracao)
RETURN c.id AS config, count(*) AS entregues,
       sum(CASE WHEN e.acerto THEN 1 ELSE 0 END) AS certas,
       round(100.0 * sum(CASE WHEN e.acerto THEN 0 ELSE 1 END) / count(*)) / 100.0 AS risco
ORDER BY config;

// 8. A tipologia dos erros de G0 no teste (seção 4.3).
//    Esperado: valor_de_outra_pergunta 14 · barrado_V3 4 · barrado_V1 3 · sim_nao_invertido 2 · barrado_V2 1
MATCH (q:Pergunta {conjunto: 'teste'})
WHERE q.erro_g0 IS NOT NULL
RETURN q.erro_g0 AS erro, count(*) AS perguntas
ORDER BY perguntas DESC, erro;

// 9. O que o artefato evitou: os erros de G0 que A3 não entregou, e o controle que barrou cada um.
//    Esperado: 9 perguntas.
MATCH (q:Pergunta {conjunto: 'teste'})-[e:ENTREGUE_POR]->(:Configuracao {id: 'G0'})
WHERE NOT e.acerto AND NOT (q)-[:ENTREGUE_POR]->(:Configuracao {id: 'A3'})
OPTIONAL MATCH (q)-[:BARRADA_POR]->(c:Controle)
RETURN q.id AS pergunta, q.estrato AS estrato, q.valor_gulosa AS resposta_errada, collect(c.id) AS barrada_por
ORDER BY pergunta;

// 10. O custo: os acertos de G0 que A3 deixou de entregar.
//     Esperado: 4 perguntas (2,25 erros evitados por acerto perdido).
MATCH (q:Pergunta {conjunto: 'teste'})-[e:ENTREGUE_POR]->(:Configuracao {id: 'G0'})
WHERE e.acerto AND NOT (q)-[:ENTREGUE_POR]->(:Configuracao {id: 'A3'})
OPTIONAL MATCH (q)-[:BARRADA_POR]->(c:Controle)
RETURN q.id AS pergunta, q.s AS s, collect(c.id) AS barrada_por
ORDER BY pergunta;

// 11. O erro sistemático: em quantos erros de G0 as 5 amostras concordaram com a gulosa (s = 1)?
//     Esperado: s = 1,0 em 15 dos 24 erros.
MATCH (q:Pergunta {conjunto: 'teste'})-[e:ENTREGUE_POR]->(:Configuracao {id: 'G0'})
WHERE NOT e.acerto
RETURN q.s AS consistencia, count(*) AS erros
ORDER BY consistencia DESC;

// 12. A busca achou a evidência? O recall@5 de cada lista nas perguntas do estrato A do teste.
//     Esperado: 54 perguntas, com BM25 0,98 · densa 0,96 · híbrida 0,98
MATCH (q:Pergunta {conjunto: 'teste', estrato: 'A'})
OPTIONAL MATCH (q)-[:TEM_EVIDENCIA]->(u:Unidade)<-[r:RECUPEROU]-(q)
WITH q, min(r.pos_bm25) AS bm25, min(r.pos_densa) AS densa, min(r.pos_hibrida) AS hibrida
RETURN count(q) AS perguntas,
       round(100.0 * sum(CASE WHEN bm25 <= 5 THEN 1 ELSE 0 END) / count(q)) / 100.0 AS recall5_bm25,
       round(100.0 * sum(CASE WHEN densa <= 5 THEN 1 ELSE 0 END) / count(q)) / 100.0 AS recall5_densa,
       round(100.0 * sum(CASE WHEN hibrida <= 5 THEN 1 ELSE 0 END) / count(q)) / 100.0 AS recall5_hibrida;

// 13. As unidades mais citadas pela resposta gulosa, nas 106 perguntas.
MATCH (r:Resposta {execucao: 'rag', amostra: -1})-[:CITOU]->(u:Unidade)
RETURN u.id AS unidade, u.secao AS secao, count(*) AS citacoes
ORDER BY citacoes DESC, unidade
LIMIT 10;

// 14. Unidades publicadas que nenhuma pergunta levou ao contexto: o conteúdo que a busca nunca usou.
MATCH (u:Unidade {camada: 'gold'})
WHERE NOT (u)<-[:RECUPEROU {no_contexto: true}]-(:Pergunta)
RETURN u.fonte AS fonte, u.id AS unidade, u.secao AS secao
ORDER BY fonte, unidade;

// 15. A quarentena: o que ficou retido na gold, de qual fonte e por quê.
//     Esperado: B3-TD:s04 (curta) e FGC:art11 (revogada).
MATCH (f:Fonte)-[:GEROU]->(u:Unidade {camada: 'quarentena'})
RETURN f.nome AS fonte, u.id AS unidade, u.motivo AS motivo, u.conteudo AS texto
ORDER BY unidade;

// 16. O cache em números: a leitura da gulosa e a das amostras, que reaproveitam a mesma mensagem.
MATCH (r:Resposta {execucao: 'rag'})
WITH CASE WHEN r.amostra = -1 THEN 'gulosa' ELSE 'amostras' END AS chamada, r
RETURN chamada, count(*) AS chamadas,
       round(10.0 * avg(r.leitura_s)) / 10.0 AS leitura_media_s,
       round(10.0 * avg(r.geracao_s)) / 10.0 AS geracao_media_s
ORDER BY chamada DESC;
