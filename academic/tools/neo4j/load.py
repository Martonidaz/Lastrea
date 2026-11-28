"""Carrega a linhagem do experimento (lineage.json) num banco Neo4j, para consultar o grafo em Cypher.

  pip install neo4j
  python academic\\tools\\neo4j\\carregar.py --senha SUA_SENHA                 bolt://localhost:7687, usuário neo4j, banco neo4j
  python academic\\tools\\neo4j\\carregar.py --senha SUA_SENHA --limpar        apaga antes os nós deste modelo (recarga do zero)

O modelo (detalhes no academic\\tools\\README.md, seção 5):

  (:Camada)<-[:NA_CAMADA]-(:Arquivo)-[:ALIMENTA {etapa, comando}]->(:Arquivo)        linhagem dos arquivos
  (:Fonte)-[:VEIO_DE]->(:Arquivo {id: 'landing'})
  (:Fonte)-[:GEROU {ordem}]->(:Unidade)-[:GRAVADA_EM]->(:Arquivo)                      silver, gold, quarentena
  (:Pergunta)-[:TEM_EVIDENCIA]->(:Unidade)                                              o gabarito
  (:Pergunta)-[:RECUPEROU {pos_bm25, pos_densa, pos_hibrida, rrf, rotulo, papel}]->(:Unidade)
  (:Pergunta)-[:TEVE_RESPOSTA]->(:Resposta)-[:CITOU {rotulo}]->(:Unidade)
  (:Pergunta)-[:BARRADA_POR {detalhe}]->(:Controle)                                     C1, V1, V2, V3
  (:Pergunta)-[:ENTREGUE_POR {acerto}]->(:Configuracao)                                 B0, G0, G1, A1, A3 (nome: LLM ... RAG+C+V)

Tudo com MERGE: rodar de novo não duplica nada. Os dados vêm só do lineage.json (gerado pelo
export_lineage.py, que confere o registro antes); este script não lê a pasta dados.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from lastrea import paths

AQUI = Path(__file__).resolve().parent
LOTE = 500  # linhas por transação: grande o bastante para ser rápido
CONFIGS = ("B0", "G0", "G1", "A1", "A3")
NOME_CONFIG = {"B0": "LLM", "G0": "RAG", "G1": "RAG+V", "A1": "RAG+C", "A3": "RAG+C+V"}  # os nomes do texto
CAMADAS = ("Landing", "Bronze", "Silver", "Gold", "Serving", "Laboratório")
CONTROLES = {
    "C1": ("consistência", "s = fração das 5 amostras com o mesmo valor da gulosa; barra se s < τ"),
    "V1": ("formato", "a resposta é um valor do tipo pedido?"),
    "V2": ("citação", "o rótulo citado (T1...Tk) existe no contexto?"),
    "V3": ("ancoragem", "o valor está no trecho citado? (não se aplica a sim/não)"),
}
MOTIVO_DA_REGRA = {"formato": "V1", "citacao_inexistente": "V2", "sem_ancoragem": "V3"}
ROTULOS = ("Camada", "Arquivo", "Fonte", "Unidade", "Pergunta", "Resposta", "Controle", "Configuracao")

RESTRICOES = [
    f"CREATE CONSTRAINT {r.lower()}_chave IF NOT EXISTS FOR (n:{r}) REQUIRE n.{'nome' if r == 'Camada' else 'id'} IS UNIQUE"
    for r in ROTULOS
]
LIMPAR = "MATCH (n) WHERE " + " OR ".join(f"n:{r}" for r in ROTULOS) + " DETACH DELETE n"

# (nome, Cypher, chave em `linhas`). Cada Cypher recebe $linhas: uma lista de mapas, desenrolada com UNWIND.
# Os dois MATCH seguidos acham cada um UM nó pela chave única (com índice, pelas restrições acima): o
# "produto cartesiano" entre eles é 1 × 1.
ETAPAS = [
    ("camadas", "UNWIND $linhas AS l MERGE (c:Camada {nome: l.nome}) SET c.ordem = l.ordem", "camadas"),
    (
        "arquivos",
        "UNWIND $linhas AS l MERGE (a:Arquivo {id: l.id}) SET a += l.props "
        "WITH a, l MATCH (c:Camada {nome: l.camada}) MERGE (a)-[:NA_CAMADA]->(c)",
        "arquivos",
    ),
    (
        "ligações entre arquivos",
        "UNWIND $linhas AS l MATCH (a:Arquivo {id: l.de}) MATCH (b:Arquivo {id: l.para}) "
        "MERGE (a)-[r:ALIMENTA]->(b) SET r.etapa = l.etapa, r.comando = l.comando",
        "ligacoes",
    ),
    (
        "fontes",
        "UNWIND $linhas AS l MERGE (f:Fonte {id: l.id}) SET f += l.props "
        "WITH f, l MATCH (a:Arquivo {id: 'landing'}) MERGE (f)-[r:VEIO_DE]->(a) SET r.arquivo = l.props.arquivo",
        "fontes",
    ),
    (
        "unidades",
        "UNWIND $linhas AS l MERGE (u:Unidade {id: l.id}) SET u += l.props "
        "WITH u, l MATCH (f:Fonte {id: l.props.fonte}) MERGE (f)-[r:GEROU]->(u) SET r.ordem = l.ordem",
        "unidades",
    ),
    (
        "unidades nos arquivos",
        "UNWIND $linhas AS l MATCH (u:Unidade {id: l.unidade}) MATCH (a:Arquivo {id: l.arquivo}) "
        "MERGE (u)-[:GRAVADA_EM]->(a)",
        "unidade_arquivo",
    ),
    (
        "controles",
        "UNWIND $linhas AS l MERGE (c:Controle {id: l.id}) SET c.nome = l.nome, c.descricao = l.descricao",
        "controles",
    ),
    (
        "configurações",
        "UNWIND $linhas AS l MERGE (c:Configuracao {id: l.id}) SET c.nome = l.nome, c.descricao = l.descricao",
        "configuracoes",
    ),
    (
        "perguntas",
        "UNWIND $linhas AS l MERGE (q:Pergunta {id: l.id}) SET q += l.props "
        "WITH q MATCH (a:Arquivo {id: 'laboratorio/perguntas.jsonl'}) MERGE (q)-[:GRAVADA_EM]->(a)",
        "perguntas",
    ),
    (
        "evidências",
        "UNWIND $linhas AS l MATCH (q:Pergunta {id: l.pergunta}) MATCH (u:Unidade {id: l.unidade}) "
        "MERGE (q)-[:TEM_EVIDENCIA]->(u)",
        "evidencias",
    ),
    (
        "buscas",
        "UNWIND $linhas AS l MATCH (q:Pergunta {id: l.pergunta}) MATCH (u:Unidade {id: l.unidade}) "
        "MERGE (q)-[r:RECUPEROU]->(u) SET r += l.props",
        "recuperou",
    ),
    (
        "respostas",
        "UNWIND $linhas AS l MATCH (q:Pergunta {id: l.pergunta}) MERGE (r:Resposta {id: l.id}) SET r += l.props "
        "MERGE (q)-[:TEVE_RESPOSTA]->(r) WITH r MATCH (a:Arquivo {id: 'bronze/respostas.jsonl'}) "
        "MERGE (r)-[:GRAVADA_EM]->(a)",
        "respostas",
    ),
    (
        "citações",
        "UNWIND $linhas AS l MATCH (r:Resposta {id: l.resposta}) MATCH (u:Unidade {id: l.unidade}) "
        "MERGE (r)-[c:CITOU]->(u) SET c.rotulo = l.rotulo",
        "citacoes",
    ),
    (
        "controles que barraram",
        "UNWIND $linhas AS l MATCH (q:Pergunta {id: l.pergunta}) MATCH (c:Controle {id: l.controle}) "
        "MERGE (q)-[b:BARRADA_POR]->(c) SET b.detalhe = l.detalhe",
        "barradas",
    ),
    (
        "entregas",
        "UNWIND $linhas AS l MATCH (q:Pergunta {id: l.pergunta}) MATCH (c:Configuracao {id: l.config}) "
        "MERGE (q)-[e:ENTREGUE_POR]->(c) SET e.acerto = l.acerto",
        "entregas",
    ),
]

RE_ROTULO = re.compile(r"\s*\[?T(\d+)\]?\s*", re.IGNORECASE)  # o mesmo da V2 (base.validar)


def rotulo_valido(citacao: str | None, k: int) -> int | None:
    m = RE_ROTULO.fullmatch(citacao or "")
    return int(m.group(1)) if m and 1 <= int(m.group(1)) <= k else None


def montar_linhas(lin: dict) -> dict:
    """lineage.json -> as listas de mapas que cada etapa desenrola. Propriedades do Neo4j só aceitam valores
    simples ou listas de valores simples: o que era mapa vira várias propriedades (entrega_A3, acerto_A3...)."""
    tau = lin["parametros"]["tau"]
    camada_do_arquivo = {a["id"]: a["camada"] for a in lin["arquivos"]}
    out = {
        "camadas": [{"nome": c, "ordem": k} for k, c in enumerate(CAMADAS)],
        "arquivos": [
            {
                "id": a["id"],
                "camada": a["camada"],
                "props": {
                    "rotulo": a["rotulo"],
                    "descricao": a["descricao"],
                    "campos": a["campos"],
                    "linhas": a["linhas"],
                    "sha256": a["sha256"],
                    "camada": a["camada"],
                },
            }
            for a in lin["arquivos"]
        ],
        "ligacoes": lin["ligacoes"],
        "fontes": [
            {
                "id": f["id"],
                "props": {
                    k: f[k]
                    for k in (
                        "nome",
                        "tipo",
                        "arquivo",
                        "url",
                        "vigencia_conferida_em",
                        "filtro",
                        "sha256",
                        "extrator",
                        "paginas",
                        "capturado_em",
                        "bytes",
                        "sha256_confere",
                    )
                },
            }
            for f in lin["fontes"]
        ],
        "unidades": [
            {
                "id": u["id"],
                "ordem": u["ordem"],
                "props": {
                    "fonte": u["fonte"],
                    "secao": u["secao"],
                    "titulo": u["titulo"],
                    "cabecalho": u["cabecalho"],
                    "conteudo": u["conteudo"],
                    "caracteres": u["caracteres"],
                    "camada": u["camada"],
                    "motivo": u["motivo"],
                    "n_contexto": len(u["uso"]["contexto"]),
                    "n_citada": len(u["uso"]["citada"]),
                    "n_evidencia": len(u["uso"]["evidencia"]),
                },
            }
            for u in lin["unidades"]
        ],
        "unidade_arquivo": [
            x
            for u in lin["unidades"]
            for x in (
                {"unidade": u["id"], "arquivo": "silver/unidades.jsonl"},
                {
                    "unidade": u["id"],
                    "arquivo": "gold/unidades.jsonl" if u["camada"] == "gold" else "gold/quarentena.jsonl",
                },
            )
        ],
        "controles": [{"id": c, "nome": n, "descricao": d} for c, (n, d) in CONTROLES.items()],
        "configuracoes": [
            {"id": c, "nome": NOME_CONFIG[c], "descricao": lin["parametros"]["configuracoes"][c]} for c in CONFIGS
        ],
        "perguntas": [],
        "evidencias": [],
        "recuperou": [],
        "respostas": [],
        "citacoes": [],
        "barradas": [],
        "entregas": [],
    }
    assert all(c in CAMADAS for c in camada_do_arquivo.values())
    for p in lin["perguntas"]:
        dec, cons = p["decisao"], p["consistencia"]
        gul = next(c for c in p["chamadas"] if c["execucao"] == "rag" and c["amostra"] == -1)
        out["perguntas"].append(
            {
                "id": p["id"],
                "props": {
                    "texto": p["pergunta"],
                    "estrato": p["estrato"],
                    "grupo": "com resposta na base" if p["estrato"] == "A" else "sem resposta na base",
                    "tipo": p["tipo"],
                    "gabarito": p["gabarito"],
                    "gabarito_valor": p["gabarito_valor"],
                    "conjunto": p["conjunto"],
                    "piloto": p["piloto"],
                    "s": cons["s"],
                    "entropia": cons["entropia"],
                    "valor_gulosa": cons["gulosa"],
                    "motivo": dec["motivo"],
                    "erro_g0": p["erro_g0"],
                    "evidencia_no_contexto": p["evidencia_no_contexto"],
                    "n_trechos": len(p["contexto"]),
                    "contexto_caracteres": p["contexto_caracteres"],
                    "mensagem_sha": p["mensagem_sha"],
                    "termos_c": p["termos_c"],
                    **{f"entrega_{c}": dec["entrega"][c] for c in CONFIGS},
                    **{f"acerto_{c}": dec["acerto"][c] for c in CONFIGS},
                },
            }
        )
        out["evidencias"] += [{"pergunta": p["id"], "unidade": u} for u in p["evidencias"]]
        # uma relação RECUPEROU por unidade que apareceu em alguma lista ou no contexto, com as posições
        rec = {}
        for b in p["busca"]["bm25"]:
            rec.setdefault(b["id"], {})["pos_bm25"] = b["pos"]
            rec[b["id"]]["nota_bm25"] = b["nota"]
        for k, i in enumerate(p["busca"]["densa"], 1):
            rec.setdefault(i, {})["pos_densa"] = k
        for h in p["busca"]["hibrida"]:
            rec.setdefault(h["id"], {}).update(pos_hibrida=h["pos"], rrf=h["rrf"])
        for t in p["contexto"]:
            rec.setdefault(t["id"], {}).update(rotulo=t["rotulo"], papel=t["papel"])
        for i, props in rec.items():
            props["no_contexto"] = "rotulo" in props
            out["recuperou"].append({"pergunta": p["id"], "unidade": i, "props": props})
        k = len(p["contexto"])
        for c in p["chamadas"]:
            rid = f"{p['id']}/{c['execucao']}/{c['amostra']}"
            out["respostas"].append(
                {
                    "pergunta": p["id"],
                    "id": rid,
                    "props": {
                        **{
                            x: c[x]
                            for x in (
                                "execucao",
                                "amostra",
                                "temperatura",
                                "semente",
                                "status",
                                "resposta",
                                "citacao",
                                "valor",
                                "falha",
                                "segundos",
                                "carga_s",
                                "tokens_lidos",
                                "leitura_s",
                                "tokens_gerados",
                                "geracao_s",
                                "processador",
                                "em",
                                "ordem_no_registro",
                            )
                        },
                        "igual_gulosa": c["execucao"] == "rag" and c["valor"] == gul["valor"],
                    },
                }
            )
            kc = rotulo_valido(c["citacao"], k) if c["execucao"] == "rag" else None
            if kc:
                out["citacoes"].append({"resposta": rid, "unidade": p["contexto"][kc - 1]["id"], "rotulo": f"T{kc}"})
        responde = gul["status"] == "RESPONDE"
        if responde and cons["s"] < tau - 1e-9:
            out["barradas"].append({"pergunta": p["id"], "controle": "C1", "detalhe": f"s = {cons['s']} < τ = {tau}"})
        if dec["motivo"]:
            out["barradas"].append(
                {"pergunta": p["id"], "controle": MOTIVO_DA_REGRA[dec["motivo"]], "detalhe": dec["motivo"]}
            )
        out["entregas"] += [
            {"pergunta": p["id"], "config": c, "acerto": dec["acerto"][c]} for c in CONFIGS if dec["entrega"][c]
        ]
    return out


def lotes(linhas: list, n: int = LOTE):
    for k in range(0, len(linhas), n):
        yield linhas[k : k + n]


def carregar(executar, lin: dict, limpar: bool = False, restricoes: bool = True, aviso=print) -> dict:
    """`executar(cypher, parametros)` roda uma consulta numa transação (o driver do Neo4j, ou um falso no teste)."""
    if restricoes:
        for c in RESTRICOES:
            executar(c, {})
    if limpar:
        executar(LIMPAR, {})
    linhas = montar_linhas(lin)
    for nome, cypher, chave in ETAPAS:
        for lote in lotes(linhas[chave]):
            executar(cypher, {"linhas": lote})
        aviso(f"  {nome}: {len(linhas[chave])}")
    return {chave: len(v) for chave, v in linhas.items()}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--linhagem", type=Path, default=paths.PACOTE / "lineage" / "lineage.json")
    p.add_argument("--uri", default="bolt://localhost:7687")
    p.add_argument("--usuario", default="neo4j")
    p.add_argument("--senha", required=True, help="a senha que você definiu ao criar o banco no Neo4j Desktop")
    p.add_argument("--banco", default="neo4j")
    p.add_argument("--limpar", action="store_true", help="apaga antes os nós deste modelo")
    a = p.parse_args()
    try:
        from neo4j import GraphDatabase
    except ImportError:
        sys.exit("falta o driver: rode `pip install neo4j` no mesmo ambiente (C:\\Lastrea\\lastrea\\venv)")
    try:
        from neo4j.exceptions import AuthError, ServiceUnavailable
    except ImportError:  # o motor embutido do test_ferramentas imita só o driver
        AuthError = ServiceUnavailable = ()
    lin = json.loads(a.linhagem.read_text(encoding="utf-8"))
    try:
        with GraphDatabase.driver(a.uri, auth=(a.usuario, a.senha)) as driver:
            driver.verify_connectivity()
            print(f"conectado a {a.uri}, banco {a.banco}")
            carregar(lambda cypher, par: driver.execute_query(cypher, par, database_=a.banco), lin, a.limpar)
            contagem, _, _ = driver.execute_query(
                "MATCH (n) RETURN labels(n)[0] AS rotulo, count(*) AS nos ORDER BY nos DESC", database_=a.banco
            )
    except ServiceUnavailable:
        sys.exit(
            f"nada respondeu em {a.uri}: no Neo4j Desktop, clique em Start na instância e espere o estado "
            "'Running'; depois rode de novo (o endereço que o Desktop mostra, neo4j://127.0.0.1:7687, também serve)"
        )
    except AuthError:
        sys.exit(
            "usuário ou senha não conferem: a senha é a que você definiu ao criar a instância no Neo4j Desktop, "
            "e o usuário padrão é neo4j"
        )
    print("nós no banco: " + " · ".join(f"{r['rotulo']} {r['nos']}" for r in contagem))
    print("pronto: abra o Neo4j Browser e rode as consultas de queries.cypher")


if __name__ == "__main__":
    main()
