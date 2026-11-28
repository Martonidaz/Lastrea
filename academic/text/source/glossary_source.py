"""Gera glossary.txt (elemento pós-textual da NBR 14724) em ordem alfabética, ignorando acentos e a
marcação de itálico. Cada termo: definição curta, a seção ou equação do TCC em que aparece e, quando a
definição vem de uma obra, a citação (só obras que já estão nas REFERÊNCIAS do TCC).
Uso: python glossary_source.py  ->  glossary.txt;  python build.py --glossario  ->  TCC com glossário."""

import unicodedata
from pathlib import Path

TERMOS = [
    (
        "Plataforma de qualidade de dados",
        "sistema em funcionamento que oferece, por interfaces, serviços de qualidade de dados: ingestão em camadas, portões de qualidade, linhagem, observabilidade e governança. A Lastrea é uma. Seções 1 e 3.2.",
    ),
    (
        "Arquitetura de referência",
        "modelo que descreve como as peças de uma classe de sistemas se relacionam, sem depender de um domínio; na DSR, um artefato do tipo modelo (MARCH; SMITH, 1995). Aqui, camadas, portões de qualidade e linhagem. Seções 1 e 3.2.",
    ),
    (
        "Instanciação",
        "na DSR, o artefato em funcionamento que realiza um modelo (MARCH; SMITH, 1995). Aqui, a Lastrea, que realiza a arquitetura de referência. Seção 1.",
    ),
    (
        "Portão de qualidade (*quality gate*)",
        "ponto de controle entre duas etapas, com três partes: uma medida, um limiar e uma ação para o reprovado. É determinístico se aplica uma regra fixa, e estatístico se a medida tem incerteza e o limiar é calibrado em dados. Seções 2.1 e 3.2.",
    ),
    (
        "Expectativa (*expectation*)",
        "asserção verificável sobre os dados, como num teste unitário (GREAT EXPECTATIONS, 2026); no Databricks, uma restrição em SQL cujo registro reprovado é mantido com aviso, descartado ou interrompe a atualização (DATABRICKS, 2026b). Seção 2.1.",
    ),
    (
        "DataOps",
        "prática que automatiza a coleta, a validação e a verificação dos dados para encurtar o ciclo de entrega sem perder qualidade (MUNAPPY et al., 2020). Aqui, o ciclo detectar, localizar, diagnosticar, sugerir, corrigir e verificar. Seções 2.2 e 3.2.",
    ),
    (
        "Arquitetura de dados",
        "corrente do ciclo de vida que decide onde cada dado mora e como passa de uma etapa à seguinte (REIS; HOUSLEY, 2022). Aqui, as camadas do medalhão e os portões entre elas. Seção 2.2.",
    ),
    (
        "Modelo PROV",
        "modelo de proveniência do W3C, com três tipos de nó: a entidade, a atividade e o agente (MOREAU; MISSIER, 2013). Responde o quê (entidade), onde e quando (atividade) e por quem (agente). Seções 2.3 e 3.2.",
    ),
    (
        "Observabilidade",
        "acompanhamento do estado dos dados ao longo do tempo, por eventos, métricas e alertas, como o frescor, o volume e o esquema de uma tabela (DATAHUB, 2026). Seções 2.3 e 3.2.",
    ),
    (
        "Governança de dados",
        "as regras e os responsáveis pelos dados: a política, os donos das fontes, a vigência, a retenção e a auditoria. Seções 2.3 e 3.2.",
    ),
    (
        "Rastreabilidade",
        "capacidade de localizar, pela linhagem, o quê, quando e em que etapa um dado perdeu qualidade. Aqui, medida pela cobertura da linhagem, pela localização dos erros e pela detecção por portão. Seções 3.5 e 4.1.",
    ),
    (
        "Catálogo de diagnóstico",
        "arquivo que associa cada falha detectada a uma causa provável e a uma sugestão de correção. Sugere, e não corrige: a correção é do engenheiro e passa pelos mesmos portões. Seção 3.2.",
    ),
    (
        "Ponto de extensão",
        "parte da plataforma que muda ao trocar de domínio: as fontes e os conectores, a política de dados, os tipos de valor da V1 e o gabarito. Seção 3.2.",
    ),
    (
        "Matriz de detecção",
        "tabela que cruza cada tipo de erro com a etapa onde nasceu e com o portão que o barrou. Seção 4.1.",
    ),
    (
        "*Lakehouse*",
        "plataforma de dados que guarda os dados em formato aberto, em arquivos, e oferece sobre eles transações, esquema e consultas SQL, unindo o lago de dados e o *data warehouse* (ARMBRUST et al., 2021). Seção 2.2.",
    ),
    (
        "Ciclo de vida da engenharia de dados",
        "as cinco etapas do dado (geração, armazenamento, ingestão, transformação e disponibilização) e as seis correntes que as atravessam (segurança, gestão de dados, DataOps, arquitetura, orquestração e engenharia de software), segundo Reis e Housley (2022). Este trabalho se concentra na qualidade de dados, parte da gestão de dados, aplicada na disponibilização. Seção 2.2.",
    ),
    (
        "Completude",
        "dimensão de qualidade de dados que diz se o dado necessário está presente (WANG; STRONG, 1996). Aqui, falha na abstenção indevida e é medida pela revocação. Seções 2.1 e 2.6.",
    ),
    (
        "Exatidão",
        "dimensão de qualidade de dados (*accuracy*) que diz se o dado representa corretamente o valor real (WANG; STRONG, 1996). Aqui, a resposta errada é um defeito de exatidão, medido pela precisão das respostas entregues. Não confundir com a acurácia do aprendizado de máquina, que conta os acertos sobre o total. Seções 1, 2.1 e 2.6.",
    ),
    (
        "Fronteira de confiança",
        "limite entre o que o sistema controla e o que não controla. A saída do LLM atravessa essa fronteira e, por isso, é tratada como dado não confiável, registrada e verificada antes da entrega. Seção 3.2.",
    ),
    (
        "Grão",
        "o que uma linha de uma tabela representa. Na Silver, o grão é a unidade de conhecimento: uma pergunta oficial, um artigo ou uma seção, com chave estável no formato fonte:local. Seção 3.2.",
    ),
    (
        "Orquestração",
        "a coordenação da ordem e das dependências das etapas de um *pipeline* (REIS; HOUSLEY, 2022). Na Lastrea, a ordem das chamadas ao modelo faz parte do experimento: refeitas fora da ordem, algumas respostas mudam. Seção 3.4.",
    ),
    (
        "Resposta mal fundamentada (*misgrounded*)",
        "resposta que cita uma fonte real que não sustenta o que afirma (MAGESH et al., 2025). É o erro dominante da Lastrea: 14 dos 24 erros de RAG trouxeram um valor do trecho citado que responde a outra pergunta. Seção 4.3.",
    ),
    (
        "Sistema de origem",
        "o sistema que produz o dado antes de ele entrar no *pipeline*; aqui, os documentos da Receita, do FGC, do Tesouro Direto e da B3. Seus defeitos, como o texto revogado conservado e a alíquota contraditória, independem do modelo. Seção 4.3.",
    ),
    (
        "Tabela Delta",
        "formato aberto de tabela sobre arquivos Parquet, com um registro de transações que garante atomicidade, impõe o esquema e guarda versões consultáveis (*time travel*). As camadas da Lastrea foram exportadas para tabelas Delta e consultadas em SQL. Seção 3.2.",
    ),
    (
        "Tempo de transação e tempo de validade",
        "os dois tempos de um dado. O de transação diz quando o sistema registrou o fato; o de validade, quando o fato vale no mundo. Na Lastrea, a data de captura das fontes é o tempo de transação, e a vigência e a marca de revogação de cada regra, o tempo de validade. Seção 3.3.",
    ),
    (
        "Alíquota",
        "percentual aplicado sobre a base de cálculo de um tributo para obter o valor devido. No imposto de renda das aplicações de renda fixa, cai com o prazo: 22,5% até 180 dias, 20% de 181 a 360, 17,5% de 361 a 720 e 15% acima de 720 dias, sobre o rendimento. A alíquota errada entregue com citação é o exemplo de alucinação grave da introdução. Seção 1.",
    ),
    (
        "bge-m3",
        "modelo de *embeddings* multilíngue (CHEN et al., 2024) que transforma um texto num vetor de 1.024 números, de modo que textos de sentido parecido fiquem próximos. O nome indica três capacidades: *multi-linguality*, *multi-functionality* e *multi-granularity*. Neste trabalho, executado no Ollama, gera os vetores da busca densa. Seções 2.4 e 3.2.",
    ),
    (
        "Abstenção",
        "resposta “não encontrei”, dada pela base quando a resposta do modelo não passa nos controles ou quando o próprio modelo declara que os trechos não a contêm. Nas perguntas sem resposta na base, é a resposta correta. Seções 1.1 e 3.2.",
    ),
    (
        "Alucinação",
        "saída fluente e aparentemente confiável que veicula informação falsa ou não sustentada pela fonte (JI et al., 2023; ALANSARI; LUQMAN, 2026). É intrínseca quando contradiz a fonte e extrínseca quando acrescenta o que a fonte não permite verificar. Neste trabalho, é a resposta entregue que a base não sustenta, inclusive a dada a uma pergunta cuja resposta a base não contém. Seção 2.4.",
    ),
    (
        "Análise de sensibilidade",
        "verificação de que uma decisão não muda quando muda uma premissa. Aqui, o τ escolhido pela maior F1 é o mesmo que minimiza o custo da Equação 8 com uma resposta errada valendo de 1 a 10 respostas certas perdidas (λ de 1 a 10). Seção 4.2.",
    ),
    (
        "Custo da decisão (*C*; λ)",
        "soma ponderada dos dois erros de uma configuração *k* com o limiar τ: *c*~FP~ vezes as respostas erradas entregues mais *c*~FN~ vezes as respostas certas não entregues. A decisão de entregar escolhe o par (*k*, τ) de menor custo, à maneira da pesquisa operacional e da opção de rejeição de Chow (1970). Só a razão λ = *c*~FP~/*c*~FN~ importa: de RAG para RAG+C+V, o custo cai sempre que λ > 4/9. Equação 8 e seção 4.3.",
    ),
    (
        "Pesquisa operacional",
        "área que modela uma decisão como a escolha, entre alternativas possíveis, da que otimiza um objetivo sob restrições. Aqui, as alternativas são as configurações e os limiares, e o objetivo é o custo dos erros (Equação 8). Seção 4.3.",
    ),
    (
        "Amostra",
        "cada uma das *M* = 5 respostas geradas com temperatura 0,7 para a mesma pergunta, com sementes registradas; servem para medir a consistência da resposta gulosa. Seções 2.5 e 3.2.",
    ),
    (
        "Ancoragem (V3)",
        "regra da validação estrutural que exige que o valor respondido, já normalizado, figure no trecho citado. Confere a presença do valor, e não o seu papel; por isso não barra o valor que está no trecho, mas responde a outra pergunta. Não se aplica às respostas de sim ou não. Seções 3.2 e 4.3.",
    ),
    (
        "Arquitetura medalhão",
        "organização de um *pipeline* em camadas de qualidade crescente: dados brutos (*Bronze*), validados e enriquecidos (*Silver*) e visões refinadas para aplicações (*Gold*) (DATABRICKS, 2026). Neste trabalho, acrescida da *Landing* e da *Serving*. Seção 2.2.",
    ),
    (
        "AURC",
        "área sob a curva de risco e cobertura: a média dos riscos esperados entre as *k* respostas de maior escore, para *k* = 1, …, *n* (GEIFMAN; UZIEL; EL-YANIV, 2019). Quanto menor, melhor o escore separa acertos de erros. Equação 6.",
    ),
    (
        "Base de conhecimento",
        "sistema que reúne o conhecimento de uma organização, disperso em fontes diferentes, e responde a perguntas sobre ele citando a fonte, como as do Morgan Stanley e da Cerebras (OPENAI, 2024; TAI; KIM; GAO, 2026). Aqui, a base da corretora é uma instanciação da plataforma, e não o objeto da pesquisa. Seções 1 e 3.3.",
    ),
    (
        "BM25",
        "função de pontuação da busca lexical: o trecho pontua mais quando contém os termos da pergunta, sobretudo os raros na coleção, com correção pelo tamanho do trecho (ROBERTSON; ZARAGOZA, 2009). Acerta termos exatos, como “come-cotas”. Seção 2.4.",
    ),
    (
        "*Bootstrap*",
        "método que estima a incerteza de uma métrica reamostrando os dados com reposição milhares de vezes e recalculando-a (EFRON; TIBSHIRANI, 1993). No *bootstrap* pareado, as duas configurações comparadas são recalculadas sobre as mesmas perguntas sorteadas, o que dá o intervalo de confiança da diferença. Seções 2.6 e 3.5.",
    ),
    (
        "*Bronze*",
        "camada que guarda os dados brutos e só é acrescida: o manifesto de cada fonte, o texto extraído e o registro de toda busca e de toda resposta do modelo, tratadas como dado de origem não confiável. Seção 3.2.",
    ),
    (
        "Busca densa",
        "recuperação que representa pergunta e trechos como vetores (*embeddings*) e os ordena pela similaridade do cosseno; acha o mesmo sentido escrito com outras palavras (KARPUKHIN et al., 2020). Seção 2.4.",
    ),
    (
        "Busca híbrida",
        "combinação da busca lexical (BM25) com a densa, cujas listas são fundidas pela posição de cada trecho, pela fusão recíproca de posições. Seção 2.4.",
    ),
    (
        "Calibração",
        "escolha do limiar τ olhando só o subconjunto de validação: o valor que maximiza a F1 do artefato, com o maior escolhido no empate. Neste trabalho, τ = 0,4. Seções 3.5 e 4.2.",
    ),
    (
        "Cobertura",
        "fração das perguntas, ou das respostas candidatas, que o sistema entrega. Abster-se mais reduz a cobertura e, em geral, o risco. Seção 2.6.",
    ),
    (
        "Confabulação",
        "subconjunto das alucinações formado por erros arbitrários, que mudam quando a pergunta é repetida e, por isso, são detectáveis pela dispersão entre amostras (FARQUHAR et al., 2024). Opõe-se ao erro sistemático. Seções 2.4 e 4.3.",
    ),
    (
        "Configurações (LLM, RAG, RAG+V, RAG+C e RAG+C+V)",
        "as cinco variantes comparadas, todas derivadas do mesmo registro de respostas, cujos nomes dizem o que cada uma usa: LLM, o modelo sem a base; RAG, a base com a resposta gulosa, sem controle; RAG+V, com a validação estrutural; RAG+C, com a consistência; e RAG+C+V, com os dois portões da entrega da Lastrea. No código e nos dados do experimento, B0, G0, G1, A1 e A3. Seção 3.5.",
    ),
    (
        "Congelamento do protocolo",
        "fixação de instrução, modelo, busca, fontes e limiar τ antes de qualquer acesso ao teste, registrada por uma marca (*tag*) no controle de versões, para que o teste avalie um sistema que não foi ajustado a ele. Seção 3.5.",
    ),
    (
        "Consistência (C; escore *s*)",
        "fração das *M* amostras cujo valor normalizado é igual ao da resposta gulosa. A resposta só é entregue se *s*(*x*) ≥ τ. Com o limiar τ, é o portão estatístico C. Mede estabilidade, e não veracidade. Seção 2.5 e Equação 4.",
    ),
    (
        "Controle de qualidade de dados",
        "verificação sistemática, antes do uso, de que os dados atendem a requisitos declarados, com retenção do que falha (WANG; STRONG, 1996; SCHELTER et al., 2018). Neste trabalho, feito por portões de qualidade em cada camada e na resposta do modelo. Seções 1 e 2.1.",
    ),
    (
        "Corretora de valores",
        "instituição financeira autorizada a intermediar as operações de seus clientes nos mercados financeiro e de capitais, como a compra e a venda de títulos e valores mobiliários. Seção 1.",
    ),
    (
        "Decodificação gulosa",
        "geração em que se escolhe, a cada passo, o *token* mais provável, o que equivale à temperatura zero. O nome vem dos algoritmos gulosos, que tomam a melhor decisão local em cada passo sem rever as anteriores (como os de Prim e Dijkstra em grafos); a sequência gulosa é repetível, mas não é necessariamente a mais provável como um todo. Produz a resposta gulosa, a única que a base pode entregar. Seções 2.4 e 3.2.",
    ),
    (
        "*Design Science Research* (DSR)",
        "paradigma de pesquisa que constrói um artefato para resolver um problema prático e o avalia com rigor (HEVNER et al., 2004; DRESCH; LACERDA; MIGUEL, 2015). Seção 3.1.",
    ),
    (
        "*Embedding*",
        "vetor de números que representa o significado de um texto; textos de sentido parecido ficam com vetores próximos. Neste trabalho, gerado pelo modelo bge-m3 (CHEN et al., 2024). Seção 2.4.",
    ),
    (
        "Entropia de Shannon",
        "medida da incerteza de uma variável aleatória discreta: zero quando um resultado tem toda a probabilidade e máxima quando todos são igualmente prováveis (SHANNON, 1948). Equação 2.",
    ),
    (
        "Entropia semântica",
        "entropia calculada sobre os significados das respostas amostradas, e não sobre as palavras: respostas equivalentes formam um só agrupamento (KUHN; GAL; FARQUHAR, 2023; FARQUHAR et al., 2024). Equação 3.",
    ),
    (
        "Erro sistemático",
        "erro que se repete em todas as amostras, com consistência máxima. Neste trabalho, induzido pelo contexto recuperado: o modelo escolhe, com convicção, um valor do trecho que responde a outra pergunta. É invisível à consistência entre amostras. Seção 4.3.",
    ),
    (
        "Esquema JSON",
        "formato imposto pelo motor à saída do modelo, com os campos estado (responde ou não consta), resposta, com até 60 caracteres, e rótulo do trecho citado; a saída fora do esquema conta como falha técnica. Seção 3.2.",
    ),
    (
        "Grupos de perguntas",
        "as perguntas do gabarito se dividem em dois grupos: com resposta na base (78), em que o correto é o valor da fonte, e sem resposta na base (28), em que o correto é a abstenção. O segundo grupo é definido em relação à base, e não ao mundo: 9 dessas perguntas tratam de assuntos que estão nos originais, mas fora do recorte. A divisão entre validação e teste é estratificada, isto é, mantém a proporção dos dois grupos. Seção 3.3 e Tabela 1.",
    ),
    (
        "F1",
        "média harmônica da precisão e da revocação, 2*PR*/(*P* + *R*) (MANNING; RAGHAVAN; SCHÜTZE, 2008); usada para calibrar τ. Equação 5.",
    ),
    (
        "Formato (V1)",
        "regra da validação estrutural que exige que a resposta expresse um valor do tipo da pergunta, como um percentual, um prazo ou um valor em reais; um número sem “R$” não vale como valor em reais. Seção 3.2.",
    ),
    (
        "Fusão recíproca de posições (RRF)",
        "combinação de listas ordenadas em que cada trecho soma 1/(*k* + posição) em cada lista, com *k* = 60 (CORMACK; CLARKE; BÜTTCHER, 2009). Usa a posição, e não a nota, porque as notas dos métodos têm escalas diferentes. Equação 1.",
    ),
    (
        "Gabarito",
        "conjunto de 106 perguntas de resposta curta, com a resposta correta e o trecho de evidência, conferido pelo autor no documento original e, em segunda conferência, por extratores automáticos independentes da base. Seção 3.3.",
    ),
    (
        "Ganho normalizado (*G*)",
        "medida de quanto um escore ordena as respostas melhor que o acaso: vale 0 no acaso, 1 no ordenador ideal e é negativo quando ordena pior que o acaso. Equação 6.",
    ),
    (
        "*Gold*",
        "camada das visões prontas para uso: as unidades aprovadas no controle de qualidade, publicadas e indexadas para a busca; neste trabalho, 110 das 112. Seção 3.2.",
    ),
    (
        "GPU",
        "processador gráfico, com muitos núcleos para cálculo em paralelo. Não foi usado no experimento: o ganho estimado da divisão do modelo entre CPU e GPU (1,35 vez) não compensaria a mudança do processo numérico. Seção 3.4.",
    ),
    (
        "Integridade referencial (V2)",
        "regra de banco de dados que exige que toda chave estrangeira aponte para uma chave primária existente (ELMASRI; NAVATHE, 2011). Na validação estrutural, a citação da resposta precisa apontar para um trecho que estava no contexto. Seções 2.1 e 3.2.",
    ),
    (
        "Intervalo de confiança (IC 95%)",
        "faixa entre os percentis 2,5 e 97,5 da métrica nas reamostras do *bootstrap*; indica a incerteza da estimativa. Seção 2.6.",
    ),
    (
        "*Landing*",
        "zona de pouso: camada que guarda os arquivos exatamente como foram salvos da fonte (GIEBLER et al., 2020). Seção 3.2.",
    ),
    (
        "Limiar τ (tau)",
        "τ é a letra grega tau, que a estatística usa para limiares. É o valor mínimo do escore de consistência *s*(*x*) (Equação 4) para a resposta ser entregue: entrega-se se *s*(*x*) ≥ τ, e abstém-se se não. A ideia vem da predição seletiva (EL-YANIV; WIENER, 2010): quem prevê pode se abster quando a confiança fica abaixo de um limiar, e cada τ dá uma cobertura *c*(τ), a fração entregue, e um risco *r*(τ), a fração de erradas entre as entregues (seção 2.6 e Figura 6). O τ não é estimado do modelo nem dos dados do teste: com *M* = 5 amostras, os valores possíveis são 1/5 a 5/5 (0,2, 0,4, 0,6, 0,8 e 1,0); escolheu-se na validação o de maior F1 do artefato, o maior no empate, conferido pelo custo da Equação 8, e ele foi congelado antes do teste. Neste trabalho, τ = 0,4 = 2/5: ao menos duas das cinco amostras precisam repetir o valor da resposta gulosa. Seções 2.5, 2.6, 3.5 e 4.2.",
    ),
    (
        "Linhagem de dados",
        "registro de onde cada dado veio e por quais transformações passou, que permite refazer o caminho e auditá-lo; também chamada proveniência (BUNEMAN; KHANNA; TAN, 2001). Seção 2.3.",
    ),
    (
        "LLM",
        "Modelo de Linguagem de Grande Escala (*Large Language Model*): rede neural treinada em grandes volumes de texto, que gera texto *token* a *token*. Neste trabalho, o Qwen2.5-3B-Instruct (YANG et al., 2024). Seção 2.4.",
    ),
    (
        "Mitigação",
        "redução de um risco ou de um dano; aqui, a redução das alucinações que chegam ao usuário, uma das tarefas dos portões da entrega. Seção 1.",
    ),
    (
        "Normalização de valores",
        "conversão de respostas escritas de formas diferentes para um mesmo valor: “17,5 %”, “17.5%” e “dezessete e meio por cento” viram o mesmo percentual, e números por extenso viram algarismos. É a base da consistência e da ancoragem. Seção 2.5.",
    ),
    (
        "Ollama",
        "motor de inferência que executa LLMs em equipamento pessoal, com pesos quantizados (OLLAMA, 2026). Seção 2.4.",
    ),
    (
        "*Pipeline* de engenharia de dados",
        "sequência automatizada de etapas que coleta dados de fontes diferentes, transforma-os, valida-os e os entrega em formato utilizável; neste trabalho, as camadas da *Landing* à *Serving*. Seções 1 e 3.2.",
    ),
    (
        "Poder do teste (1 − β)",
        "probabilidade de o teste detectar uma diferença quando ela de fato existe. Com as 74 perguntas do teste, o poder para uma redução de cinco pontos no risco era de cerca de 33%; para 80%, seriam precisas cerca de 314 perguntas pareadas (Equação 7). Seção 3.5.",
    ),
    (
        "Ponto flutuante",
        "representação de números reais com precisão finita. A soma em ponto flutuante não é associativa: (0,1 + 0,2) + 0,3 difere de 0,1 + (0,2 + 0,3); por isso, somar os mesmos termos em outra ordem pode mudar o resultado (COLLANGE et al., 2015). Seção 3.4.",
    ),
    (
        "Precisão",
        "fração de respostas corretas entre as entregues, *P* = VP/(VP + FP). Mede a exatidão do que é entregue; o risco é 1 − *P*. Seção 2.6 e Equação 5.",
    ),
    (
        "Predição seletiva",
        "esquema em que o sistema pode se abster, trocando cobertura por risco menor (EL-YANIV; WIENER, 2010). Seção 2.6.",
    ),
    (
        "Quantização",
        "armazenamento dos pesos do modelo com menos *bits*, cerca de quatro em vez de 16, para caber na memória de um computador comum, com perda controlada de acurácia. Seção 2.4.",
    ),
    (
        "Quarentena",
        "área que retém os registros reprovados num controle de qualidade, com o motivo, em vez de apagá-los; neste trabalho, o artigo revogado do FGC e uma seção curta da B3. Seções 2.1 e 3.2.",
    ),
    (
        "RAG",
        "geração aumentada por recuperação (*Retrieval-Augmented Generation*): trechos recuperados de uma base externa são acrescentados à entrada do modelo, que responde a partir deles e pode citá-los (LEWIS et al., 2020). Seção 2.4.",
    ),
    (
        "*Recall*@5",
        "fração das perguntas respondíveis cuja evidência ficou entre os cinco primeiros trechos de uma busca; mede a qualidade da recuperação. Seções 3.5 e 4.2.",
    ),
    (
        "Reconciliação",
        "conferência de que todo registro que entra numa camada sai publicado ou retido em quarentena, sem perdas silenciosas. Seção 2.1.",
    ),
    (
        "Reprodutibilidade",
        "obtenção do mesmo resultado ao repetir o procedimento. Neste trabalho, as respostas foram idênticas, caractere a caractere, quando refeitas na mesma ordem de chamadas a partir do modelo recém-carregado; fora dessa ordem, mudaram as de candidatos quase empatados. Seção 3.4.",
    ),
    (
        "Revocação",
        "fração das perguntas respondíveis que receberam a resposta correta, *R* = VP/(VP + FN). Mede a completude. Equação 5.",
    ),
    (
        "Risco",
        "fração de respostas erradas entre as entregues, 1 − *P*. É a medida das hipóteses e do teste estatístico. Seções 1.1 e 4.2.",
    ),
    (
        "Semente",
        "número que inicializa o sorteio das amostras; registrada, permite repetir o mesmo sorteio. Seção 3.2.",
    ),
    (
        "*Serving*",
        "camada de servimento, que indexa as visões para consulta (MARZ; WARREN, 2015). Neste trabalho, recebe a pergunta, faz a busca híbrida e monta o contexto do modelo. Seção 3.2.",
    ),
    (
        "SHA-256",
        "função de *hash* que produz uma impressão digital de 256 *bits* de um arquivo; qualquer alteração no arquivo muda o valor. Registrada na captura, prova qual versão foi processada; também selou a lista do teste. Seções 2.3 e 3.3.",
    ),
    (
        "*Silver*",
        "camada dos dados validados e padronizados: as 112 unidades de conhecimento, num esquema único. Seção 3.2.",
    ),
    (
        "Temperatura",
        "parâmetro que controla a dispersão do sorteio do próximo *token*: zero equivale à escolha gulosa, e 0,7 produz as amostras variadas usadas na consistência. Seção 2.4.",
    ),
    (
        "Teste de hipóteses",
        "procedimento que decide, com erro controlado, aqui de 5%, se os dados permitem rejeitar a hipótese nula H~0~ em favor da alternativa H~1~ (MONTGOMERY; RUNGER, 2012). No teste unilateral, só uma direção conta como evidência. Seções 1.1 e 3.5.",
    ),
    (
        "Teste de permutação",
        "teste em que os rótulos, certa ou errada, são embaralhados muitas vezes, para ver com que frequência o acaso produz um resultado tão bom quanto o observado. Seção 3.5.",
    ),
    ("*Token*", "unidade de texto que o modelo lê e gera, em geral um pedaço de palavra. Seções 2.4 e 3.4."),
    (
        "Unidade de conhecimento",
        "registro da *Silver*, num esquema único (identificador, fonte, seção, título e texto), que corresponde a uma pergunta oficial, a um artigo ou a uma seção de página; as com mais de 1.200 caracteres são divididas em partes. Seção 3.2.",
    ),
    (
        "Validação e teste",
        "subconjuntos disjuntos do gabarito: a validação, com 32 perguntas, serve ao desenvolvimento e à calibração; o teste, com 74 e selado por SHA-256, é avaliado uma única vez, com tudo congelado. Seção 3.3.",
    ),
    (
        "Validação estrutural (V)",
        "portão determinístico, de regras fixas, sem IA, que reprova a resposta pela primeira regra violada: V1, formato; V2, integridade referencial; e V3, ancoragem. Seção 3.2.",
    ),
    (
        "Valor-*p*",
        "probabilidade, sob a hipótese nula, de um resultado ao menos tão favorável à alternativa quanto o observado; abaixo de 0,05, rejeita-se H~0~. No *bootstrap*, é a fração das reamostras com diferença menor ou igual a zero. Seção 4.2.",
    ),
]


def chave(termo: str) -> str:
    t = termo.replace("*", "")
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def gerar() -> str:
    """O glossary.txt, na marcação do content.txt, a partir de TERMOS (o teste lastrea/tests/test_text.py compara os dois)."""
    nomes = [t for t, _ in TERMOS]
    assert len(nomes) == len(set(nomes)), "termo repetido"
    linhas = [
        "# Glossário do TCC 17 (gerado por glossary_source.py; edite lá, não aqui).",
        "",
        "@secao-nova-pagina",
        "GLOSSÁRIO",
        "",
        "@p",
        "Termos e siglas usados no trabalho, em ordem alfabética, com a seção ou a equação em que aparecem.",
        "",
    ]
    for termo, definicao in sorted(TERMOS, key=lambda x: chave(x[0])):
        for op in ("=", "≥", "≤", "≈", "<", "−", "+"):  # expressão matemática não quebra no fim da linha
            definicao = definicao.replace(f" {op} ", f"\u00a0{op}\u00a0")
        linhas += ["@termo", f"{termo} | {definicao}", ""]
    return "\n".join(linhas)


if __name__ == "__main__":
    Path(__file__).with_name("glossary.txt").write_text(gerar(), encoding="utf-8")
    print(len(TERMOS), "termos")
