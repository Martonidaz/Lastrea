# Lastrea: a plataforma

**Lastrea** é o nome do sistema (de *lastrear*, dar lastro: cada resposta entregue tem lastro numa fonte
citada; sem lastro, a resposta é "Não encontrei"). É a base do TCC servida a quem vai usá-la: o usuário comum
pergunta num chat (Open WebUI, com login) e recebe a resposta com a fonte, ou "Não encontrei" com o motivo. A
plataforma **não reimplementa nada do experimento**: chama as funções congeladas do `codigo-base` (busca,
mensagem, controles), e um teste prova, pergunta por pergunta, que ela decide igual ao experimento. Não faz
parte das 15 páginas; é a demonstração da defesa e o começo do que vem depois dela (seção 7).

```
navegador ──► Open WebUI (contas: senha bcrypt, Google, Microsoft; aprovação do administrador)
                 │  pedido no padrão OpenAI + chave da API
                 ▼
              servico/app.py (FastAPI, 127.0.0.1:8000) ── confere a chave (só o hash fica gravado)
                 │
                 ▼
              pipelines/consulta.py: busca ─► contexto ─► LLM ─► controles ─► decisão ──► registro (SQLite)
                 │                    │                    │        │
          algoritmos/recuperacao   banco/camadas    modelos/ollama  algoritmos/controles
                 └─────────── todos chamam o código congelado (nucleo/congelado.py ─► codigo-base/base.py)

navegador ──► /admin (servico/admin.py): o painel do administrador, só leitura, com a chave da API
```

## 1. Mapa: uma pasta por módulo

| Pasta | Arquivo | Papel |
|---|---|---|
| `nucleo/` | `congelado.py` | importa o `codigo-base/base.py` sem copiar nada |
| | `contratos.py` | o que uma busca e um controle precisam ter para entrar na plataforma |
| `configuracao.py` | | os padrões (os do experimento), o `.env` e as três variantes do chat |
| `fontes/` | `catalogo.py` | o que a base cobre: a última ingestão de cada fonte e quantas unidades ela tem |
| `algoritmos/recuperacao/` | `hibrida_rrf.py`, `bm25.py`, `densa.py` | as buscas, uma por arquivo, e o `REGISTRO` |
| `algoritmos/controles/` | `validacao.py`, `consistencia.py`, `papel.py` | os controles C2 e C1 do TCC, o C3 experimental (papel do valor) e o `REGISTRO` |
| `algoritmos/` | `tipo_pedido.py` | que tipo de valor a pergunta pede (no chat não há gabarito) |
| `modelos/` | `ollama.py` | o LLM e o modelo de embeddings, com as opções do experimento (só CPU) |
| | `gravado.py` | o modo reprodução: as respostas que o experimento gravou, sem Ollama |
| `pipelines/` | `consulta.py` | o caminho de uma pergunta, do texto à decisão |
| `banco/` | `camadas.py` | a leitura das camadas, atrás de uma interface (pronta para o Databricks) |
| | `registro.py` | o registro das consultas (SQLite em `dados/`, fora do Git) |
| `autenticacao/` | `chave_api.py`, `__main__.py` | a chave da API: gerada, guardada como hash, conferida |
| `servico/` | `app.py`, `formato.py`, `__main__.py` | a API no padrão OpenAI e o texto que o usuário lê |
| | `admin.py`, `admin.html` | o painel do administrador em `/admin`: parâmetros, camadas, quarentena, fontes e as últimas consultas (só leitura) |
| `interface_usuario/` | `LEIA-ME.md` e configuração | o chat (Open WebUI): como subir, contas, OAuth, defesa |
| `testes/` | `test_plataforma.py` | a equivalência com o experimento, os contratos, a chave e a API |
| | `test_papel.py` | o controle experimental do papel do valor, com os erros reais do TCC (escrito antes do controle) |

A regra das dependências é a mesma do repositório: as setas só descem. A API conhece o pipeline; o pipeline
conhece os contratos, não os algoritmos; os algoritmos conhecem o código congelado; ninguém importa a API.

## 2. Como rodar (na pasta TCC)

```powershell
pip install -r plataforma\requirements.txt          # uma vez: FastAPI, Uvicorn e httpx
python -m plataforma.autenticacao                   # uma vez (e sempre que quiser trocar a chave)
python -m plataforma.servico                        # a API, com o Ollama aberto (qwen2.5:3b e bge-m3)
python -m plataforma.servico --reproducao           # ou: sem Ollama, com as respostas gravadas
```

Se o `pip` responder "Could not find a version that satisfies the requirement fastapi (from versions: none)", ele
não está enxergando o PyPI: ou um `pip.ini` aponta para outro índice, ou a rede bloqueia. Primeiro, force o PyPI e
ignore as configurações; se a rede for o problema, instale da pasta `pacotes\` (Python 3.13, Windows), sem internet:

```powershell
python -m pip install --isolated --index-url https://pypi.org/simple -r plataforma\requirements.txt
python -m pip install --no-index --find-links plataforma\pacotes -r plataforma\requirements.txt
python -m pip config debug                          # mostra qual pip.ini está valendo
```

Depois, o chat: `plataforma\interface_usuario\LEIA-ME.md`. Sem o chat, a API também responde em JSON, com os
detalhes dos controles, em `POST /perguntar` (`{"pergunta": "...", "variante": "base-com-controles"}`, com o
cabeçalho `Authorization: Bearer <chave>`; exemplos no teste). `GET /saude` mostra, sem chave, se a API e o
Ollama estão de pé.

**O painel do administrador:** com a API no ar, abra `http://127.0.0.1:8000/admin` e entre com a chave da API
(a `OPENAI_API_KEY` de `plataforma\interface_usuario\.env`). Ele mostra os parâmetros congelados, as variantes,
as buscas e os controles registrados, as camadas (110 publicadas e 2 na quarentena, com o motivo), as fontes e
as últimas consultas, inclusive o valor que um controle barrou (o usuário comum nunca o vê). É só leitura: não
muda nada na base. A chave fica só na aba do navegador (some ao fechá-la), e a página tem uma política de
conteúdo (CSP) que só deixa rodar o script dela.

A pasta `pacotes\` não vai para o Git (é grande e baixável de novo). Para recriá-la, com internet:
`python -m pip download -r plataforma\requirements.txt -d plataforma\pacotes`.

## 3. O caminho de uma pergunta

`pipelines/consulta.py`, em seis passos: (1) a busca da variante devolve até 20 unidades; (2) as 5 primeiras e
as vizinhas da mesma seção formam o contexto (até 6.000 caracteres, `Indice.expandir`); (3) a resposta gulosa
(T = 0, semente 2026); (4) os controles que só olham a gulosa (a validação), e se um barrar, a decisão está
tomada; (5) só se algum controle ligado precisar delas, as 5 amostras (T = 0,7, sementes 2027 a 2031); (6)
entrega se a gulosa respondeu e todos os controles ligados aprovaram.

É a regra do `base.decidir`. A diferença é só de custo: o experimento fazia sempre as 6 chamadas, porque
media tudo; aqui, uma abstenção ou uma resposta já barrada pela validação não espera as amostras. Nas 106
perguntas, o artefato faz 396 chamadas em vez de 636.

**O tipo pedido.** A V1 confere se a resposta é um valor do tipo que a pergunta pede ("1.000.000,00" sem "R$"
não é um valor em reais). No experimento, o tipo vinha do gabarito; no chat, vem das regras de
`algoritmos/tipo_pedido.py` sobre a pergunta (a palavra interrogativa e o substantivo depois dela: "qual a
ALÍQUOTA", "quantos DIAS"). Sem elas, tirando o tipo da própria resposta, a V1 ficaria quase vazia: o chat teria
entregado 7 respostas que o experimento barrou, 2 delas inventadas para perguntas que a base não cobre.

## 4. Como acrescentar uma busca ou um controle

Uma busca nova (um reranqueador, por exemplo) é um arquivo em `algoritmos/recuperacao/` com uma classe que
recebe o índice e tem `nome`, `descricao` e `buscar(pergunta, n)`:

```python
class Reranqueada:
    nome = "hibrida-reranqueada"
    descricao = "híbrida + reordenação das 20 primeiras por um cross-encoder"

    def __init__(self, indice):
        self.indice = indice

    def buscar(self, pergunta, n=20):
        candidatas = self.indice.buscar(pergunta, n=n)["hibrida"]
        return sorted(candidatas, key=lambda i: -nota_do_cross_encoder(pergunta, i))   # a sua função
```

Depois, uma linha no `REGISTRO` de `algoritmos/recuperacao/__init__.py` e uma variante em `configuracao.py`
(`Variante("base-reranqueada", "Base reranqueada", "...", recuperador="hibrida-reranqueada")`): ela aparece no
seletor do chat. Um controle novo segue o contrato `Controle` (`nucleo/contratos.py`): `avaliar(gulosa,
amostras, tipo, contexto, tau)` devolve `(aprovou, detalhes)`, e `detalhes["explicacao"]` é a frase que o
usuário lê. O pipeline não muda em nenhum dos dois casos (o teste tem uma busca de brinquedo que prova isso).

## 5. O teste

`python plataforma\testes\test_plataforma.py` (nível 4 do `verificar.py`, menos de 5 s, sem Ollama):

1. **Equivalência.** As 106 perguntas passam pelo pipeline da plataforma com as respostas gravadas do modelo
   (`modelos/gravado.py`): a plataforma tem de montar exatamente o contexto e a mensagem gravados (senão não há
   resposta gravada para devolver) e decidir igual ao `avaliar.julgar` do experimento, nas quatro combinações
   de controles (RAG, RAG+V, RAG+C e RAG+C+V; no código do experimento, G0, G1, A1 e A3). Sem o gabarito, com o tipo tirado da pergunta como no chat, o artefato
   decide igual em 105 de 106 (a exceção é a p084, "qual o CUSTO de aquisição", em que as regras pedem um
   valor em reais e o gabarito, o número 0). As regras foram escritas olhando estas mesmas perguntas: o número
   é otimista e serve para notar se uma mudança nelas piora algo.
2. **Contratos** das buscas e dos controles; uma busca nova entra sem mudar o pipeline.
3. **Chave:** aleatória, guardada só como hash, comparada em tempo constante; os dois `.env` gravados e
   regravados sem perder as outras linhas.
4. **API:** a chave é exigida; a resposta vem com a fonte; o "não encontrei" não mostra o valor barrado; o
   streaming manda sinais de vida enquanto o modelo pensa; as tarefas de fundo do Open WebUI não chamam o
   modelo; o Ollama fora do ar vira uma mensagem clara; tudo fica no registro.
5. **Painel do administrador:** a página abre sem chave e não traz dado nenhum; `/admin/estado` e
   `/admin/consultas` exigem a chave; o valor barrado aparece só ali. A página foi aberta também num Chromium
   de verdade: a CSP deixa o script dela rodar, e uma pergunta com HTML aparece como texto (sem XSS).

No fim, o teste confere que a pasta `dados` do experimento não mudou. O Open WebUI foi testado à parte, de
ponta a ponta (roteiro na seção 9 do LEIA-ME da interface).

## 6. Limites (o que dizer se perguntarem)

- **Tempo:** na CPU, o artefato leva ~2 min por pergunta (6 chamadas); a variante só com validação, ~20 s. Uma
  consulta roda por vez (uma trava na API), porque o Ollama na CPU atende uma chamada por vez.
- **Ao vivo ≠ gravado:** com a mesma mensagem, temperatura e semente, o Ollama pode devolver um texto diferente
  do gravado (o cache e a ordem das somas em ponto flutuante: doc 12, nota 1). A regra de decisão é a mesma; a
  resposta pode não ser.
- **Uma pergunta por vez, sem histórico:** a base responde à última mensagem; "e no Tesouro Selic?" não
  funciona sozinha.
- **Perguntas de resposta curta:** percentual, valor em reais, prazo, horário, número ou sim/não, sobre as
  quatro fontes. "Como funciona o come-cotas?" tende a acabar em "Não encontrei".
- **Os controles são os do TCC**, com as mesmas falhas: a V3 confere a presença do valor no trecho citado, não o
  papel dele (a p074 lado a lado mostra isso).

## 7. Depois da defesa: onde entra cada ideia

| Ideia | Onde entra |
|---|---|
| Interface do administrador: linhagem, fluxos, grafo, testes | **começada (18/10):** `servico/admin.py`, só leitura (parâmetros, camadas, quarentena, fontes e as últimas consultas). Depois: a linhagem (`extras/linhagem.json`), o grafo (Neo4j, `extras/neo4j`) e os testes, com login por OIDC (Google ou Microsoft) no lugar da chave |
| Ver, incluir e retirar fontes | `fontes/` chamando as etapas `bronze`, `silver` e `gold` do `codigo-base` |
| Criar, alterar e excluir camadas | `pipelines/camadas.py` (novo), com as camadas como etapas declaradas |
| Escolher os algoritmos de busca | um arquivo por busca em `algoritmos/recuperacao/` (reranqueador cross-encoder, SPLADE, ColBERT) e uma variante em `configuracao.py` |
| Um controle melhor | **começado (18/10):** `algoritmos/controles/papel.py`, o papel do valor da conclusão do TCC, com três regras auditáveis (extremo, faixa e assunto) e os testes escritos antes (`testes/test_papel.py`). Nas 106 perguntas, que agora são material de desenvolvimento, barra 16 dos 20 erros do tipo "valor de outra pergunta" sem barrar nenhuma das 34 respostas certas; o efeito de verdade só se mede num conjunto novo (`estudo/06_tamanho_da_amostra`). Depois: um modelo de NLI para os casos que as regras não pegam. Para mostrar no chat, uma variante em `configuracao.py` com `controles=("validacao", "papel", "consistencia")` |
| Databricks | `banco/camadas.py`: uma classe com os mesmos cinco métodos lendo tabelas Delta no Unity Catalog, num workspace pessoal (Free Edition), nunca no da empresa |
