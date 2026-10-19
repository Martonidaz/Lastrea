# %% [markdown]
# # Estudo 4 — *Lakehouse*, camadas, quarentena e reconciliação (Seção 2.4)
#
# Responde aos pontos da revisão sobre: "em plataformas *lakehouse*" (definições e exemplos); a arquitetura medalhão
# com *Landing* e *Serving*; o SHA-256 como prova de versão; as verificações antes da publicação; a integridade
# referencial; e a quarentena, a reconciliação e as "falhas silenciosas", em detalhe.
#
# Só usa a biblioteca padrão do Python.

# %%
import hashlib
import json
from datetime import date
from pathlib import Path


def carregar_linhagem():
    """Procura extras/linhagem.json subindo a partir da pasta deste arquivo (ou da pasta atual, no caderno)."""
    base = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
    for pasta in (base, base.parent, Path.cwd(), Path.cwd().parent):
        arquivo = pasta / "extras" / "linhagem.json"
        if arquivo.exists():
            return json.loads(arquivo.read_text(encoding="utf-8"))
    raise FileNotFoundError("Não achei extras/linhagem.json: rode este arquivo de dentro da pasta TCC/estudo.")


LIN = carregar_linhagem()
PERG = {q["id"]: q for q in LIN["perguntas"]}
UNID = {u["id"]: u for u in LIN["unidades"]}

# %% [markdown]
# ---
# # Parte A — "Em plataformas *lakehouse*": as definições
#
# Três gerações de lugar para guardar dados de análise:
#
# | | O que é | Pontos fortes | Pontos fracos | Exemplos |
# |---|---|---|---|---|
# | ***Data warehouse*** (armazém de dados) | banco de dados central com tabelas já limpas e estruturadas, para relatórios e SQL | consultas rápidas, dados confiáveis, transações | caro; só dado estruturado; esquema rígido | Teradata, Oracle Exadata, Amazon Redshift |
# | ***Data lake*** (lago de dados) | armazenamento barato de **arquivos** de qualquer formato (CSV, JSON, PDF, Parquet), sem exigir esquema | barato, aceita tudo, escala | sem transações nem garantia de qualidade; vira "pântano" sem governança | Amazon S3, Azure Data Lake Storage, HDFS |
# | ***Lakehouse*** | o lago (arquivos baratos) com recursos do *warehouse* por cima: tabelas com esquema, transações ACID, histórico de versões e SQL | um lugar só para BI, ciência de dados e IA | mais peças para administrar | Databricks (Delta Lake), Apache Iceberg, Apache Hudi |
#
# Armbrust et al. (2021) propuseram o nome e a ideia: em vez de copiar dados do lago para um *warehouse*, pôr uma
# camada de metadados sobre os arquivos do lago, que dá a eles comportamento de tabela de banco.
#
# **Arquitetura medalhão** (Databricks): a forma usual de organizar um *lakehouse*, em camadas de qualidade crescente:
# - **Bronze**: os dados **como chegaram**, só acrescentados, nunca editados (se der problema, dá para reprocessar);
# - **Silver**: limpos, com tipos corretos, validados, sem duplicatas, num esquema comum;
# - **Gold**: prontos para o uso de negócio (agregados, indicadores, índices).
#
# Os outros dois nomes do TCC vêm de outras referências:
# - **Landing** (zona de pouso; Giebler et al., 2020): onde o arquivo fica **exatamente** como foi baixado, antes de
#   qualquer leitura;
# - **Serving** (camada de servimento; Marz e Warren, 2015): a que **indexa** os dados prontos para consulta rápida.
#
# | Camada | No TCC | Num exemplo de corretora |
# |---|---|---|
# | Landing | os 4 arquivos (PDF e HTML) como salvos | o arquivo diário de posições enviado pelo custodiante |
# | Bronze | manifesto (endereço, data, SHA-256), texto bruto e o registro de toda busca e resposta do LLM | as linhas do arquivo, como texto, com nome do arquivo e hora da carga |
# | Silver | 112 unidades de conhecimento, esquema único | posições com tipos (data, valor numérico), validadas e sem duplicatas |
# | Gold | 110 unidades publicadas + 2 em quarentena + índices BM25 e vetorial | posição consolidada por cliente |
# | Serving | a busca híbrida | a API que o *app* do assessor consulta |
#
# ---
# # Parte B — Um *pipeline* em miniatura, camada por camada
#
# Um arquivo fictício de aplicações, com os defeitos que aparecem na vida real: valor vazio, valor negativo, linha
# duplicada e cliente que não existe no cadastro.

# %%
LANDING = """data;cliente;produto;valor
2026-10-01;C001;CDB;1000,00
2026-10-01;C002;LCI;
2026-10-02;C001;TESOURO;2500,50
2026-10-02;C003;CDB;-300,00
2026-10-02;C001;TESOURO;2500,50
2026-10-03;C009;FUNDO;700,00
2026-10-03;C002;CDB;1200,00"""

CLIENTES = {"C001", "C002", "C003"}                       # o cadastro: a tabela "pai" (chave primária = cliente)
PRODUTOS = {"CDB", "LCI", "TESOURO", "FUNDO"}

# BRONZE: guarda cada linha como texto, mais a procedência (arquivo, SHA-256, número da linha). Não interpreta nada.
sha = hashlib.sha256(LANDING.encode("utf-8")).hexdigest()
linhas = LANDING.split("\n")
cabecalho, corpo = linhas[0].split(";"), linhas[1:]
bronze = [{"arquivo": "aplicacoes_20261003.csv", "sha256": sha, "linha": i, **dict(zip(cabecalho, texto.split(";")))}
          for i, texto in enumerate(corpo, start=2)]
print("SHA-256 do arquivo:", sha[:16], "...")
print("Bronze:", len(bronze), "registros; exemplo:", bronze[1])

# %% [markdown]
# **Silver**: converte os tipos e aplica as verificações. Cada verificação é uma regra **declarada** (nome + teste),
# no espírito dos "testes unitários de dados" de Schelter et al. (2018). O registro que falha **não é apagado**: vai
# para a **quarentena** com o motivo. A duplicata exata também é retida (com motivo), e não descartada em silêncio.

# %%
def valor_br(texto):
    """'2500,50' -> 2500.5; vazio -> None."""
    return float(texto.replace(".", "").replace(",", ".")) if texto.strip() else None


REGRAS = [                                                 # (motivo, teste que o registro precisa PASSAR)
    ("valor vazio",           lambda r: r["valor"] is not None),
    ("valor não positivo",    lambda r: r["valor"] > 0),
    ("produto desconhecido",  lambda r: r["produto"] in PRODUTOS),
    ("cliente inexistente",   lambda r: r["cliente"] in CLIENTES),          # integridade referencial (Parte D)
]

silver, quarentena, vistos = [], [], set()
for b in bronze:
    r = {"data": date.fromisoformat(b["data"]), "cliente": b["cliente"], "produto": b["produto"],
         "valor": valor_br(b["valor"]), "linha": b["linha"]}
    motivo = next((m for m, teste in REGRAS if not teste(r)), None)          # a 1ª regra violada, ou None
    chave = (b["data"], b["cliente"], b["produto"], b["valor"])
    if motivo is None and chave in vistos:
        motivo = "duplicata"
    if motivo:
        quarentena.append({**r, "motivo": motivo})       # retido, com o motivo, para alguém olhar
    else:
        vistos.add(chave)
        silver.append(r)

print("Silver publicada:")
for r in silver:
    print(f"   linha {r['linha']}: {r['data']} {r['cliente']} {r['produto']:8} valor {r['valor']:9.2f}")
print("Quarentena (retidos, com o motivo):")
for r in quarentena:
    print(f"   linha {r['linha']}: {r['cliente']} {r['produto']:8} valor {r['valor']!s:>9}  motivo: {r['motivo']}")

# %% [markdown]
# **Gold** e **Serving**: a visão de negócio (posição por cliente) e o índice para consulta.

# %%
gold = {}
for r in silver:
    gold[r["cliente"]] = gold.get(r["cliente"], 0.0) + r["valor"]     # soma das aplicações por cliente
print("Gold (posição por cliente):", gold)


def consultar(cliente):
    """Serving: responde pela visão pronta, sem reprocessar nada."""
    return gold.get(cliente, "sem posição publicada")


print("Serving: posição de C001 =", consultar("C001"), "| C009 =", consultar("C009"))

# %% [markdown]
# ---
# # Parte C — Reconciliação e falha silenciosa
#
# **Reconciliação** é a conferência de contas do *pipeline*: **tudo o que entrou tem de sair publicado ou retido**.
#
# $$\text{entrou} = \text{publicado} + \text{retido}$$
#
# **Falha silenciosa** é o erro que não dispara exceção nem alerta: o programa termina "com sucesso", mas o dado saiu
# errado ou sumiu. Exemplos: uma página do PDF que o leitor pulou; um artigo que a expressão regular não separou; um
# *join* que perdeu linhas; um artigo **revogado** servido como vigente. Sem reconciliação, ninguém percebe.
#
# Abaixo, a reconciliação do *pipeline* correto e de uma versão com um "atalho" muito comum: pular linha com valor
# vazio, em vez de mandá-la para a quarentena.

# %%
def reconciliar(nome, entrou, publicado, retido):
    ok = entrou == publicado + retido
    print(f"{nome:20} entrou {entrou} = publicado {publicado} + retido {retido}?  {'OK' if ok else 'FALHA: sumiram ' + str(entrou - publicado - retido) + ' registro(s)'}")
    return ok


assert reconciliar("pipeline correto", len(bronze), len(silver), len(quarentena))

# versão com o atalho: a linha de valor vazio é pulada com um 'continue', sem ir para a quarentena
silver_ruim, quarentena_ruim = [], []
for r in silver + quarentena:
    if r["valor"] is None:
        continue                                         # <- a falha silenciosa: some sem deixar rastro
    (quarentena_ruim if r.get("motivo") else silver_ruim).append(r)
assert not reconciliar("pipeline com atalho", len(bronze), len(silver_ruim), len(quarentena_ruim))   # tem de acusar

# %% [markdown]
# **No TCC**, a mesma conferência foi feita por fonte: as unidades da *Silver* têm de ser iguais às publicadas na
# *Gold* mais as retidas em quarentena. E os dois registros retidos, com o motivo:

# %%
for f in LIN["fontes"]:
    u = f["unidades"]
    assert reconciliar(f"{f['fonte']} (unidades)", u["silver"], u["gold"], u["quarentena"])       # conferência
print("\nconferência gravada pelo exportador:", LIN["origem"]["conferencias"]["silver_igual_gold_mais_quarentena"])
for u in LIN["unidades"]:
    if u["camada"] == "quarentena":
        print(f"quarentena: {u['id']:10} motivo = {u['motivo']:9} conteúdo = {u['conteudo'][:70]!r}")

# %% [markdown]
# O artigo 11 do FGC é o caso exemplar da Seção 4.3: o regulamento conserva o texto "[revogado pela Resolução CMN...]",
# e um tratamento ingênuo o serviria como regra vigente. Retido com o motivo `revogada`, ele fica **visível** (alguém
# pode auditar) e **fora** da base consultada.
#
# ---
# # Parte D — Integridade referencial: a citação é uma chave estrangeira
#
# Em banco de dados relacional (Elmasri e Navathe, 2011):
# - **chave primária** (PK): o campo que identifica cada linha de uma tabela, sem repetição (o código do cliente);
# - **chave estrangeira** (FK): um campo de outra tabela que **aponta** para uma chave primária (o cliente de cada
#   aplicação);
# - **integridade referencial**: toda FK aponta para uma PK que **existe**. A aplicação do "C009" acima violou essa
#   regra: cliente inexistente, um registro **órfão**.
#
# No TCC, a resposta cita um trecho ("T2"). A citação é uma FK para a "tabela" dos trechos do contexto (T1, T2...).
# A **V2** é exatamente a checagem de integridade referencial: o trecho citado existe? No teste, uma resposta caiu nela:

# %%
q = PERG["p068"]
rotulos = [c["rotulo"] for c in q["contexto"]]                            # as "chaves primárias" disponíveis
citacao = q["chamadas"][0]["citacao"]                                     # a "chave estrangeira" da resposta
print(q["id"], "-", q["pergunta"], "(estrato", q["estrato"] + ": a base não tem a resposta)")
print("resposta:", q["chamadas"][0]["resposta"], "| citação:", repr(citacao), "| trechos existentes:", rotulos)
print("V2 (a citação aponta para um trecho que existe?):", citacao in rotulos, "->", q["validacao"]["V2"])
