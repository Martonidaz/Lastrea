"""Linhagem do experimento congelado num único arquivo: de cada arquivo da landing até a decisão sobre cada
pergunta. O explore.py, o check_answer_key.py, a carga no Neo4j (neo4j/carregar.py) e os cadernos de estudo
leem este arquivo.

  python lineage\\export_lineage.py     lê a pasta experimento (código e dados) e grava lineage.json
  python lineage\\export_lineage.py --codigo C:\\...\\experimento --dados C:\\...\\experimento\\dados --saida lineage.json

Só LÊ. Não chama o Ollama, não refaz a busca densa (o vetor de cada pergunta não foi gravado) e não grava
nada dentro de dados\\. Recalcula, com as mesmas funções do código congelado (base.py e avaliar.py), o que
já estava decidido e confere sete coisas no caminho; se uma falhar, para sem gravar:

  1. o SHA-256 de cada arquivo da landing é o do manifesto (bronze);
  2. silver = gold + quarentena, e o motivo de cada unidade retida;
  3. a BM25 recalculada dá a lista BM25 gravada em buscas.jsonl;
  4. a fusão RRF das listas gravadas dá a lista híbrida gravada;
  5. o contexto recalculado (`expandir`) dá o contexto gravado em respostas.jsonl;
  6. a mensagem remontada tem o hash gravado: o texto que o explore.py mostra é o que o modelo leu;
  7. as contas de cada configuração no teste batem com laboratorio\\resultados_teste.json.
"""

import argparse
import inspect
import json
import re
import subprocess
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

from lastrea import paths

AQUI = Path(__file__).resolve().parent
VERSAO = 1
CONFIGS = ("B0", "G0", "G1", "A1", "A3")
MAX_PALAVRAS = 7  # janela máxima (em palavras) de um valor no texto: "2 (dois) dias úteis" tem 4

# Linhagem por arquivo, como a de tabelas do Databricks: o que cada etapa lê e o que grava.
# (id, camada, rótulo, o que guarda, campos de cada linha)
ARQUIVOS = [
    (
        "landing",
        "Landing",
        "landing/ (4 arquivos)",
        "Os arquivos como foram salvos do site de cada fonte (PDF e HTML). Nada aqui é interpretado.",
        ["arquivo", "bytes", "sha256"],
    ),
    (
        "bronze/manifesto.jsonl",
        "Bronze",
        "bronze/manifesto.jsonl",
        "Uma linha por ingestão: fonte, URL, vigência conferida, SHA-256 do arquivo, filtro e extrator.",
        [
            "fonte",
            "tipo",
            "nome",
            "arquivo",
            "url",
            "vigencia_conferida_em",
            "filtro",
            "sha256",
            "extrator",
            "paginas",
            "capturado_em",
        ],
    ),
    (
        "bronze/paginas.jsonl",
        "Bronze",
        "bronze/paginas.jsonl",
        "O texto bruto de cada página, como o extrator leu (não vem nesta cópia dos dados; fica no seu notebook).",
        ["sha256", "extrator", "pagina", "texto"],
    ),
    (
        "silver/unidades.jsonl",
        "Silver",
        "silver/unidades.jsonl",
        "Uma unidade de conhecimento por pergunta, artigo ou seção, no mesmo esquema para as 4 fontes; acima de 1.200 caracteres, a unidade vira partes.",
        ["id", "fonte", "nome_fonte", "ordem", "vigencia", "_fonte_sha256", "secao", "titulo", "texto"],
    ),
    (
        "gold/unidades.jsonl",
        "Gold",
        "gold/unidades.jsonl",
        "As unidades que passaram no controle de qualidade: são as únicas que a busca enxerga.",
        ["id", "fonte", "nome_fonte", "ordem", "vigencia", "_fonte_sha256", "secao", "titulo", "texto"],
    ),
    (
        "gold/quarentena.jsonl",
        "Gold",
        "gold/quarentena.jsonl",
        "As unidades retidas, com o motivo: revogada, curta, texto quebrado ou duplicada.",
        ["id", "...", "motivo"],
    ),
    (
        "gold/embeddings.npy",
        "Gold",
        "gold/embeddings.npy",
        "Um vetor de 1.024 números por unidade publicada (bge-m3), normalizado: a busca densa compara a pergunta com eles.",
        ["matriz 110 × 1.024"],
    ),
    (
        "gold/indice.json",
        "Gold",
        "gold/indice.json",
        "A identidade do índice: modelo e digest dos embeddings, quantas unidades e o hash da lista de ids.",
        ["modelo_embed", "digest_embed", "unidades", "dimensao", "ids_sha"],
    ),
    (
        "laboratorio/perguntas.jsonl",
        "Laboratório",
        "laboratorio/perguntas.jsonl",
        "O gabarito: 106 perguntas conferidas à mão contra o trecho original (estrato A: a base tem a resposta; C: não tem).",
        ["id", "estrato", "pergunta", "tipo", "resposta", "evidencias", "conferida", "termos"],
    ),
    (
        "laboratorio/divisao.json",
        "Laboratório",
        "laboratorio/divisao.json",
        "O sorteio validação/teste, feito UMA vez antes das respostas novas, com o hash da lista de teste como compromisso.",
        ["semente", "fracao_validacao", "desenvolvimento", "validacao", "teste", "sha256_teste"],
    ),
    (
        "bronze/buscas.jsonl",
        "Serving",
        "bronze/buscas.jsonl",
        "O que cada busca achou: as listas BM25, densa e híbrida (20 de cada). A Serving produz e a bronze guarda, como dado bruto.",
        ["pergunta_id", "indice_sha", "bm25", "densa", "hibrida"],
    ),
    (
        "bronze/respostas.jsonl",
        "Serving",
        "bronze/respostas.jsonl",
        "Toda chamada ao LLM: a gulosa, as 5 amostras e a sem base de cada pergunta, com semente, contexto, tempos e processador. A resposta do LLM é tratada como dado não confiável.",
        [
            "pergunta_id",
            "execucao",
            "amostra",
            "temperatura",
            "semente",
            "contexto",
            "mensagem_sha",
            "conteudo",
            "done_reason",
            "segundos",
            "prompt_sha",
            "processador",
            "prompt_eval_count",
            "eval_count",
            "...",
            "em",
            "modelo",
            "digest",
            "indice_sha",
        ],
    ),
    (
        "laboratorio/tau.json",
        "Laboratório",
        "laboratorio/tau.json",
        "O limiar τ escolhido olhando SÓ a validação (F1 máximo do artefato); empate vai para o τ maior.",
        ["tau", "tabela_validacao_P_R_F1", "n_perguntas_validacao"],
    ),
    (
        "laboratorio/resultados_teste.json",
        "Laboratório",
        "laboratorio/resultados_teste.json",
        "A avaliação confirmatória: rodada UMA vez no teste, depois da tag protocolo-congelado.",
        ["configuracoes", "H1_A3_vs_G0", "H2_consistencia", "recuperacao", "processadores", "..."],
    ),
]
# (de, para, etapa, comando)
LIGACOES = [
    ("landing", "bronze/manifesto.jsonl", "ingerir: SHA-256 e metadados", "python base.py bronze ..."),
    ("landing", "bronze/paginas.jsonl", "ingerir: extrai o texto de cada página", "python base.py bronze ..."),
    (
        "bronze/manifesto.jsonl",
        "silver/unidades.jsonl",
        "construir_silver: um conector por formato, filtro, partir",
        "python base.py silver",
    ),
    ("bronze/paginas.jsonl", "silver/unidades.jsonl", "construir_silver", "python base.py silver"),
    ("silver/unidades.jsonl", "gold/unidades.jsonl", "motivo_quarentena = None: publicada", "python base.py gold"),
    ("silver/unidades.jsonl", "gold/quarentena.jsonl", "motivo_quarentena: retida", "python base.py gold"),
    ("gold/unidades.jsonl", "gold/embeddings.npy", "bge-m3, só CPU", "python base.py gold"),
    ("gold/unidades.jsonl", "gold/indice.json", "identidade do índice", "python base.py gold"),
    (
        "landing",
        "laboratorio/perguntas.jsonl",
        "gabarito conferido nos 4 originais, por fora da base",
        "python conferir.py gabarito",
    ),
    (
        "laboratorio/perguntas.jsonl",
        "laboratorio/divisao.json",
        "sorteio estratificado, semente 2026",
        "python avaliar.py dividir",
    ),
    (
        "laboratorio/perguntas.jsonl",
        "bronze/buscas.jsonl",
        "só o texto da pergunta: a base não lê o gabarito",
        "python base.py responder",
    ),
    ("gold/unidades.jsonl", "bronze/buscas.jsonl", "BM25 sobre as unidades publicadas", "python base.py responder"),
    ("gold/embeddings.npy", "bronze/buscas.jsonl", "busca densa (cosseno)", "python base.py responder"),
    (
        "bronze/buscas.jsonl",
        "bronze/respostas.jsonl",
        "contexto = 5 primeiras da híbrida + vizinhas (6.000 caracteres)",
        "python base.py responder",
    ),
    ("gold/unidades.jsonl", "bronze/respostas.jsonl", "o texto dos trechos T1..Tk", "python base.py responder"),
    (
        "bronze/respostas.jsonl",
        "laboratorio/tau.json",
        "julgar na validação, τ = 0,2 ... 1,0",
        "python avaliar.py calibrar",
    ),
    ("laboratorio/divisao.json", "laboratorio/tau.json", "só as 32 da validação", "python avaliar.py calibrar"),
    ("laboratorio/perguntas.jsonl", "laboratorio/tau.json", "gabarito da validação", "python avaliar.py calibrar"),
    (
        "bronze/respostas.jsonl",
        "laboratorio/resultados_teste.json",
        "julgar no teste",
        "python avaliar.py avaliar --conjunto teste --tau 0.4",
    ),
    (
        "laboratorio/tau.json",
        "laboratorio/resultados_teste.json",
        "τ congelado = 0,4",
        "python avaliar.py avaliar --conjunto teste --tau 0.4",
    ),
    (
        "laboratorio/divisao.json",
        "laboratorio/resultados_teste.json",
        "só as 74 do teste (hash conferido)",
        "python avaliar.py avaliar --conjunto teste --tau 0.4",
    ),
    (
        "laboratorio/perguntas.jsonl",
        "laboratorio/resultados_teste.json",
        "gabarito do teste",
        "python avaliar.py avaliar --conjunto teste --tau 0.4",
    ),
    (
        "bronze/buscas.jsonl",
        "laboratorio/resultados_teste.json",
        "recall@k de cada busca",
        "python avaliar.py avaliar --conjunto teste --tau 0.4",
    ),
]


def importar_codigo(codigo: Path):
    """O base.py e o avaliar.py congelados, sem copiar nada: a linhagem usa exatamente as funções do experimento."""
    if not (codigo / "base.py").exists():
        raise SystemExit(f"não achei base.py em {codigo}: passe --codigo com a pasta experimento")
    from lastrea.frozen import importar  # noqa: PLC0415 (a ponte para o congelado)

    return importar("base", codigo), importar("avaliar", codigo)


def git(codigo: Path) -> dict | None:
    """Commit e tags da pasta do código, se ela for um repositório git (no notebook é; aqui pode não ser)."""

    def rodar(*args):
        r = subprocess.run(["git", "-C", str(codigo), *args], capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else None

    try:
        commit = rodar("rev-parse", "--short", "HEAD")
        if not commit:
            return None
        return {
            "commit": commit,
            "tags": (rodar("tag", "--points-at", "HEAD") or "").split(),
            "alteracoes_nao_commitadas": bool(rodar("status", "--porcelain", "--untracked-files=no")),
        }
    except (OSError, subprocess.TimeoutExpired):
        return None


def padrao(funcao, parametro: str):
    return inspect.signature(funcao).parameters[parametro].default


def posicoes(lista: list[str]) -> dict:
    return {i: p for p, i in enumerate(lista, 1)}


def marcas(base, texto: str, alvo: str | None, tipo: str) -> list[list[int]]:
    """Onde o valor `alvo` (forma canônica, ex.: 'pct:17.5') aparece no texto: a menor janela de palavras cujo
    valor, lido pela MESMA função da base (`valores`), é o alvo. Só para mostrar; quem decide é a base."""
    if not alvo or tipo == "booleano" or alvo.startswith("?") or alvo == "abstencao":
        return []
    palavras = [(m.start(), m.end()) for m in re.finditer(r"\S+", texto)]
    achadas, fim_anterior = [], 0
    for j in range(len(palavras)):
        for i in range(j, max(-1, j - MAX_PALAVRAS), -1):  # da janela mais curta para a mais longa
            if palavras[i][0] < fim_anterior:
                break
            a, b = palavras[i][0], palavras[j][1]
            if alvo in base.valores(texto[a:b], tipo):
                while b - 1 > a and texto[b - 1] in ".,;:)" and alvo in base.valores(texto[a : b - 1], tipo):
                    b -= 1  # tira a pontuação colada no fim
                achadas.append([a, b])
                fim_anterior = palavras[j][1]
                break
    return achadas


def notas_bm25(base, indice, pergunta: str):
    """As notas BM25 de todas as unidades, com a parcela de cada termo: as mesmas contas de Indice.bm25."""
    termos = list(dict.fromkeys(base.termos(pergunta)))
    q = set(termos)
    k1, b = indice.K1, indice.B
    notas, parcelas = [], []
    for i, c in enumerate(indice.docs):
        parc = {}
        for t in q & c.keys():
            f = c[t]
            parc[t] = indice.idf[t] * f * (k1 + 1) / (f + k1 * (1 - b + b * indice.tam[i] / indice.media))
        notas.append(sum(parc.values()))
        parcelas.append(parc)
    return termos, notas, parcelas


def contexto_anotado(base, indice, achadas_busca: list[str]) -> tuple[list[dict], list[str]]:
    """O mesmo `expandir` da base, anotando o papel de cada trecho: achada pela busca ou vizinha de uma achada."""

    def tam(i: str) -> int:
        return len(base.texto_para_embedding(indice.unidades[indice.pos[i]]))

    orcamento = padrao(indice.expandir, "orcamento")
    achadas, total = [], 0
    for i in achadas_busca:
        if achadas and total + tam(i) > orcamento:
            break
        achadas.append(i)
        total += tam(i)
    fora = [i for i in achadas_busca if i not in achadas]
    out = []
    for i in achadas:
        out.append({"id": i, "papel": "achada", "de": None})
        u = indice.unidades[indice.pos[i]]
        for viz in (indice.pos[i] - 1, indice.pos[i] + 1):
            if 0 <= viz < len(indice.unidades):
                v = indice.unidades[viz]
                ids = [x["id"] for x in out]
                if (
                    v["fonte"] == u["fonte"]
                    and v["secao"] == u["secao"]
                    and v["id"] not in ids
                    and v["id"] not in achadas
                    and total + tam(v["id"]) <= orcamento
                ):
                    out.append({"id": v["id"], "papel": "vizinha", "de": i})
                    total += tam(v["id"])
    for k, x in enumerate(out, 1):
        x["rotulo"] = f"T{k}"
        x["caracteres"] = tam(x["id"])
    return out, fora


def detalhar_validacao(base, saida: dict | None, tipo: str, contexto: list[dict]) -> dict:
    """As três regras da C2 uma a uma, na ordem da base: a primeira que falha encerra (as seguintes não são avaliadas)."""
    if saida is None:
        return {"aplica": False, "por_que": "falha técnica: a resposta não é um JSON válido"}
    if saida["status"] != "RESPONDE":
        return {"aplica": False, "por_que": "o modelo se absteve (NAO_CONSTA): não há o que validar"}
    out = {
        "aplica": True,
        "V1": "nao_avaliada",
        "V2": "nao_avaliada",
        "V3": "nao_avaliada",
        "citado": None,
        "valores_no_citado": [],
    }
    v = base.valores(saida["resposta"], tipo)
    if not v:
        out["V1"] = "falhou"
        return out
    out["V1"] = "ok"
    rotulo = re.fullmatch(r"\s*\[?T(\d+)\]?\s*", saida.get("citacao", ""), re.IGNORECASE)
    if not rotulo or not 1 <= int(rotulo.group(1)) <= len(contexto):
        out["V2"] = "falhou"
        return out
    out["V2"] = "ok"
    citado = contexto[int(rotulo.group(1)) - 1]
    out["citado"] = {"rotulo": f"T{int(rotulo.group(1))}", "id": citado["id"]}
    if tipo == "booleano":
        out["V3"] = "nao_se_aplica"
        return out
    out["valores_no_citado"] = list(dict.fromkeys(base.valores(base.conteudo(citado), tipo)))
    out["V3"] = "ok" if v[0] in out["valores_no_citado"] else "falhou"
    return out


MOTIVO_DA_REGRA = {"formato": "V1", "citacao_inexistente": "V2", "sem_ancoragem": "V3"}


def tipologia(linha: dict, tipo: str) -> str | None:
    """A tipologia dos erros de G0 da seção 4.3: barrado pela validação (V1, V2 ou V3), sim e não invertidos,
    ou um valor do trecho citado que responde a outra pergunta (passou na validação)."""
    if not linha["entrega"]["G0"] or linha["acerto"]["G0"]:
        return None
    if linha["motivo"]:
        return "barrado_" + MOTIVO_DA_REGRA[linha["motivo"]]
    if tipo == "booleano" and linha["estrato"] == "A":
        return "sim_nao_invertido"
    return "valor_de_outra_pergunta"


def metricas_chamada(r: dict) -> dict:

    def s(campo):
        return (r.get(campo) or 0) / 1e9  # o Ollama mede em nanossegundos

    return {
        "segundos": r["segundos"],
        "carga_s": round(s("load_duration"), 3),
        "tokens_lidos": r.get("prompt_eval_count"),
        "leitura_s": round(s("prompt_eval_duration"), 3),
        "tokens_gerados": r.get("eval_count"),
        "geracao_s": round(s("eval_duration"), 3),
        "processador": r.get("processador"),
        "em": r.get("em"),
        "done_reason": r.get("done_reason"),
    }


def exportar(codigo: Path, d: Path) -> dict:
    base, av = importar_codigo(codigo)
    import numpy as np

    # ---------------------------------------------------------------- Landing e bronze: as fontes
    manifesto = base.ler_jsonl(d / "bronze" / "manifesto.jsonl")
    vigente = {}
    for m in manifesto:
        vigente[m["fonte"]] = m  # a silver usa a entrada mais recente de cada fonte
    fontes = []
    for fonte, m in sorted(vigente.items()):
        arq = d / "landing" / m["arquivo"]
        sha = base.sha256_arquivo(arq) if arq.exists() else None
        assert sha in (None, m["sha256"]), f"1. {m['arquivo']}: o SHA-256 da landing não é o do manifesto"
        fontes.append(
            {
                **m,
                "id": fonte,
                "bytes": arq.stat().st_size if arq.exists() else None,
                "sha256_confere": sha == m["sha256"] if sha else None,
            }
        )

    # ---------------------------------------------------------------- Silver -> gold + quarentena
    silver = base.ler_jsonl(d / "silver" / "unidades.jsonl")
    gold = base.ler_jsonl(d / "gold" / "unidades.jsonl")
    vistos, motivos = set(), {}
    for u in silver:
        motivos[u["id"]] = base.motivo_quarentena(u, vistos)
    assert [u["id"] for u in gold] == [u["id"] for u in silver if motivos[u["id"]] is None], (
        "2. silver ≠ gold + quarentena: a gold não é a silver menos as unidades retidas"
    )
    indice_json = json.loads((d / "gold" / "indice.json").read_text(encoding="utf-8"))
    assert base.sha12("\n".join(u["id"] for u in gold)) == indice_json["ids_sha"], "2. a gold não é a do índice"
    unidades = {u["id"]: u for u in gold}
    indice = base.Indice(gold, np.zeros((len(gold), 1), dtype=np.float32), None)  # BM25 e expandir; sem vetores

    # ---------------------------------------------------------------- Perguntas, respostas e buscas
    perguntas, _, vigentes = av.carregar(d)
    div = json.loads((d / av.LAB / "divisao.json").read_text(encoding="utf-8"))
    tau_json = json.loads((d / av.LAB / "tau.json").read_text(encoding="utf-8"))
    tau = tau_json["tau"]
    buscas = {}
    for r in base.ler_jsonl(d / "bronze" / "buscas.jsonl"):
        buscas[(r["pergunta_id"], r["indice_sha"])] = r
    registros = base.ler_jsonl(d / "bronze" / "respostas.jsonl")
    ordem_registro = {
        (r["pergunta_id"], r["execucao"], r["amostra"], r["mensagem_sha"]): k for k, r in enumerate(registros)
    }
    ids_gabarito = {q["id"] for q in perguntas}
    avulsas = sorted({r["pergunta_id"] for r in registros if r["pergunta_id"] not in ids_gabarito})

    k_busca, n_busca = padrao(indice.buscar, "k"), padrao(indice.buscar, "n")
    k_rrf = padrao(base.rrf, "k")
    df = Counter(t for c in indice.docs for t in c)  # em quantas unidades cada termo aparece
    uso = defaultdict(lambda: {"bm25": 0, "densa": 0, "hibrida": 0, "contexto": [], "citada": [], "evidencia": []})
    saida_perguntas, conferidas = [], Counter()
    for q in perguntas:
        rag, sem = vigentes[(q["id"], "rag")], vigentes.get((q["id"], "sem_base"), {})
        gulosa_reg = rag[-1]
        busca = buscas[(q["id"], gulosa_reg["indice_sha"])]

        # 3. BM25 recalculada = gravada
        termos, notas, parcelas = notas_bm25(base, indice, q["pergunta"])
        assert indice.bm25(q["pergunta"], n_busca) == busca["bm25"], f"3. {q['id']}: a BM25 recalculada não é a gravada"
        conferidas["bm25"] += 1
        # 4. RRF das listas gravadas = híbrida gravada
        p_bm25, p_densa = posicoes(busca["bm25"]), posicoes(busca["densa"])
        assert base.rrf([busca["bm25"], busca["densa"]], k_rrf)[:n_busca] == busca["hibrida"], (
            f"4. {q['id']}: RRF ≠ híbrida gravada"
        )
        conferidas["rrf"] += 1
        hibrida = []
        for pos, i in enumerate(busca["hibrida"], 1):
            pb, pd = p_bm25.get(i), p_densa.get(i)
            parc_b = 1 / (k_rrf + pb) if pb else 0.0
            parc_d = 1 / (k_rrf + pd) if pd else 0.0
            hibrida.append(
                {
                    "id": i,
                    "pos": pos,
                    "pos_bm25": pb,
                    "pos_densa": pd,
                    "parcela_bm25": round(parc_b, 6),
                    "parcela_densa": round(parc_d, 6),
                    "rrf": round(parc_b + parc_d, 6),
                }
            )
        # 5. contexto recalculado = gravado
        contexto, fora_do_orcamento = contexto_anotado(base, indice, busca["hibrida"][:k_busca])
        ids_contexto = [x["id"] for x in contexto]
        assert ids_contexto == indice.expandir(busca["hibrida"][:k_busca]) == gulosa_reg["contexto"], (
            f"5. {q['id']}: o contexto recalculado não é o gravado"
        )
        conferidas["contexto"] += 1
        p_hib = posicoes(busca["hibrida"])
        for x in contexto:
            x["pos_hibrida"] = p_hib.get(x["id"])
        # 6. a mensagem remontada é a que o modelo leu
        unidades_ctx = [unidades[i] for i in ids_contexto]
        assert all(base.sha12(base.mensagem(q["pergunta"], unidades_ctx)) == r["mensagem_sha"] for r in rag.values()), (
            f"6. {q['id']}: a mensagem remontada não tem o hash gravado"
        )
        if -1 in sem:
            assert base.sha12(base.mensagem(q["pergunta"], [])) == sem[-1]["mensagem_sha"], (
                f"6. {q['id']}: mensagem sem base"
            )
        conferidas["mensagem"] += 1

        # Respostas: a gulosa, as amostras e a sem base, na ordem em que foram gravadas
        chamadas = []
        for execucao, regs in (("rag", rag), ("sem_base", sem)):
            for a in sorted(regs):
                r = regs[a]
                saida = base.ler_saida(r)
                chamadas.append(
                    {
                        "execucao": execucao,
                        "amostra": a,
                        "temperatura": r["temperatura"],
                        "semente": r["semente"],
                        "ordem_no_registro": ordem_registro[(q["id"], execucao, a, r["mensagem_sha"])],
                        "conteudo": r["conteudo"],
                        "falha": saida is None,
                        "status": saida and saida["status"],
                        "resposta": saida and saida["resposta"],
                        "citacao": saida and saida.get("citacao", ""),
                        "valor": base.canonico(saida, q["tipo"]),
                        **metricas_chamada(r),
                    }
                )
        # A decisão: a linha do juiz (avaliar.julgar), a mesma que entrou nas tabelas do TCC
        linha = av.julgar([q], vigentes, unidades, tau)[0]
        gulosa = base.ler_saida(gulosa_reg)
        amostras = [base.canonico(base.ler_saida(rag[a]), q["tipo"]) for a in sorted(rag) if a >= 0]
        val = detalhar_validacao(base, gulosa, q["tipo"], unidades_ctx)
        primeira_falha = next((regra for regra in ("V1", "V2", "V3") if val.get(regra) == "falhou"), None)
        assert primeira_falha == MOTIVO_DA_REGRA.get(linha["motivo"]), f"{q['id']}: validação detalhada ≠ base.validar"
        saida_b0 = base.ler_saida(sem[-1]) if -1 in sem else None
        certo = linha["certo"]
        valor_g = base.canonico(gulosa, q["tipo"])
        alvo_resposta = valor_g if val.get("V1") == "ok" else None
        marcas_resposta = {
            i: m for i in ids_contexto if (m := marcas(base, base.conteudo(unidades[i]), alvo_resposta, q["tipo"]))
        }
        marcas_gabarito = {
            i: m
            for i in dict.fromkeys(ids_contexto + q.get("evidencias", []))
            if i in unidades and (m := marcas(base, base.conteudo(unidades[i]), certo, q["tipo"]))
        }
        if val.get("V3") == "ok":
            assert marcas_resposta.get(val["citado"]["id"]), (
                f"{q['id']}: V3 ok, mas o valor não foi localizado no trecho citado"
            )
        evidencia = [
            {
                "id": i,
                "pos_bm25": p_bm25.get(i),
                "pos_densa": p_densa.get(i),
                "pos_hibrida": p_hib.get(i),
                "rotulo": next((x["rotulo"] for x in contexto if x["id"] == i), None),
            }
            for i in q.get("evidencias", [])
        ]
        conjunto = "teste" if q["id"] in div["teste"] else "validacao" if q["id"] in div["validacao"] else None
        bm25 = [
            {
                "id": i,
                "pos": p,
                "nota": round(notas[indice.pos[i]], 3),
                "parcelas": {t: round(v, 3) for t, v in parcelas[indice.pos[i]].items()},
                "f": {t: indice.docs[indice.pos[i]][t] for t in parcelas[indice.pos[i]]},
                "termos_na_unidade": int(indice.tam[indice.pos[i]]),
            }
            for p, i in enumerate(busca["bm25"], 1)
        ]
        saida_perguntas.append(
            {
                "id": q["id"],
                "estrato": q["estrato"],
                "tipo": q["tipo"],
                "pergunta": q["pergunta"],
                "gabarito": q["resposta"],
                "gabarito_valor": certo,
                "evidencias": q.get("evidencias", []),
                "termos_c": q.get("termos", []),
                "conjunto": conjunto,
                "piloto": q["id"] in div["desenvolvimento"],
                "busca": {
                    "termos": [
                        {"termo": t, "idf": round(indice.idf[t], 4) if t in indice.idf else None, "df": df.get(t, 0)}
                        for t in termos
                    ],
                    "bm25": bm25,
                    "densa": busca["densa"],
                    "hibrida": hibrida,
                    "indice_sha": busca["indice_sha"],
                },
                "contexto": contexto,
                "fora_do_orcamento": fora_do_orcamento,
                "contexto_caracteres": sum(x["caracteres"] for x in contexto),
                "mensagem_sha": gulosa_reg["mensagem_sha"],
                "chamadas": chamadas,
                "consistencia": {
                    "s": linha["s"],
                    "entropia": round(linha["entropia"], 4),
                    "gulosa": valor_g,
                    "amostras": amostras,
                    "classes": dict(Counter(amostras)),
                },
                "validacao": val,
                "decisao": {
                    "entrega": linha["entrega"],
                    "acerto": linha["acerto"],
                    "motivo": linha["motivo"],
                    "valor_julgado_gulosa": av.valor_julgado(gulosa["resposta"], q["tipo"])
                    if linha["entrega"]["G0"]
                    else None,
                    "valor_julgado_b0": av.valor_julgado(saida_b0["resposta"], q["tipo"])
                    if linha["entrega"]["B0"]
                    else None,
                    "falha_tecnica": linha["falha_tecnica"],
                },
                "erro_g0": tipologia(linha, q["tipo"]),
                "evidencia": evidencia,
                "evidencia_no_contexto": any(e["rotulo"] for e in evidencia) if evidencia else None,
                "marcas": {"resposta": marcas_resposta, "gabarito": marcas_gabarito},
            }
        )
        for i in busca["bm25"]:
            uso[i]["bm25"] += 1
        for i in busca["densa"]:
            uso[i]["densa"] += 1
        for i in busca["hibrida"][:k_busca]:
            uso[i]["hibrida"] += 1
        for i in ids_contexto:
            uso[i]["contexto"].append(q["id"])
        if val.get("citado"):
            uso[val["citado"]["id"]]["citada"].append(q["id"])
        for i in q.get("evidencias", []):
            uso[i]["evidencia"].append(q["id"])

    # ---------------------------------------------------------------- Unidades (silver inteira, com o destino)
    saida_unidades = []
    for u in silver:
        saida_unidades.append(
            {
                "id": u["id"],
                "fonte": u["fonte"],
                "ordem": u["ordem"],
                "secao": u["secao"],
                "titulo": u["titulo"],
                "cabecalho": " · ".join(x for x in (u["nome_fonte"], u["secao"]) if x),
                "conteudo": base.conteudo(u),
                "caracteres": len(base.texto_para_embedding(u)),
                "camada": "quarentena" if motivos[u["id"]] else "gold",
                "motivo": motivos[u["id"]],
                "uso": uso.get(
                    u["id"], {"bm25": 0, "densa": 0, "hibrida": 0, "contexto": [], "citada": [], "evidencia": []}
                ),
            }
        )
    for f in fontes:
        f["unidades"] = {
            "silver": sum(u["fonte"] == f["id"] for u in silver),
            "gold": sum(u["fonte"] == f["id"] for u in gold),
            "quarentena": sum(u["fonte"] == f["id"] and motivos[u["id"]] is not None for u in silver),
        }

    # ---------------------------------------------------------------- 7. Resumo por conjunto, conferido com o oficial
    resumo = {}
    grupos = {
        "piloto": [p for p in saida_perguntas if p["piloto"]],
        "validacao": [p for p in saida_perguntas if p["conjunto"] == "validacao"],
        "teste": [p for p in saida_perguntas if p["conjunto"] == "teste"],
        "todas": saida_perguntas,
    }
    for nome, ps in grupos.items():
        conf = {}
        for c in CONFIGS:
            entregues = sum(p["decisao"]["entrega"][c] for p in ps)
            acertos = sum(p["decisao"]["acerto"][c] for p in ps)
            conf[c] = {
                "entregues": entregues,
                "acertos": acertos,
                "erros": entregues - acertos,
                "respondeu_C": sum(p["decisao"]["entrega"][c] for p in ps if p["estrato"] == "C"),
            }
        resumo[nome] = {
            "n": len(ps),
            "estratos": dict(Counter(p["estrato"] for p in ps)),
            "configuracoes": conf,
            "erros_g0": dict(Counter(p["erro_g0"] for p in ps if p["erro_g0"])),
        }
    oficial = json.loads((d / av.LAB / "resultados_teste.json").read_text(encoding="utf-8"))
    for c in CONFIGS:
        r, o = resumo["teste"]["configuracoes"][c], oficial["configuracoes"][c]
        assert r["entregues"] == o["entregues"] and r["respondeu_C"] == o["respondeu_estrato_C"], (
            f"7. {c}: ≠ resultados_teste.json"
        )
        assert r["entregues"] == 0 or abs(r["acertos"] / r["entregues"] - o["P"][0]) < 1e-9, (
            f"7. {c}: precisão ≠ resultados_teste.json"
        )
    resumo["teste"]["oficial"] = {
        k: oficial[k]
        for k in (
            "H1_A3_vs_G0",
            "H2_consistencia",
            "recuperacao",
            "processadores",
            "barradas_pela_validacao",
            "A3_vs_G1_contribuicao_consistencia",
            "A3_vs_A1_contribuicao_validacao",
            "G0_vs_B0_valor_da_base",
        )
    }
    resumo["teste"]["oficial"]["configuracoes"] = {
        c: {k: oficial["configuracoes"][c][k] for k in ("P", "R", "F1", "cobertura")} for c in CONFIGS
    }
    resumo["validacao"]["tau"] = tau_json

    ultimo = registros[-1]
    arquivos_conferidos = {}
    for caminho in (
        "bronze/manifesto.jsonl",
        "bronze/buscas.jsonl",
        "bronze/respostas.jsonl",
        "silver/unidades.jsonl",
        "gold/unidades.jsonl",
        "gold/indice.json",
        "laboratorio/perguntas.jsonl",
        "laboratorio/divisao.json",
        "laboratorio/tau.json",
        "laboratorio/resultados_teste.json",
    ):
        arquivos_conferidos[caminho] = base.sha256_arquivo(d / caminho)
    linhas = {
        "landing": len(fontes),
        "bronze/manifesto.jsonl": len(manifesto),
        "bronze/paginas.jsonl": sum(f["paginas"] for f in fontes),
        "silver/unidades.jsonl": len(silver),
        "gold/unidades.jsonl": len(gold),
        "gold/quarentena.jsonl": sum(m is not None for m in motivos.values()),
        "gold/embeddings.npy": len(gold),
        "gold/indice.json": 1,
        "laboratorio/perguntas.jsonl": len(perguntas),
        "laboratorio/divisao.json": 1,
        "bronze/buscas.jsonl": len(base.ler_jsonl(d / "bronze" / "buscas.jsonl")),
        "bronze/respostas.jsonl": len(registros),
        "laboratorio/tau.json": 1,
        "laboratorio/resultados_teste.json": 1,
    }
    return {
        "versao": VERSAO,
        "gerado_em": datetime.now(UTC).isoformat(timespec="seconds"),
        "origem": {
            "git": git(codigo),
            "sha256": arquivos_conferidos,
            "consultas_avulsas_fora_do_gabarito": avulsas,
            "conferencias": {
                "landing_sha256": sum(f["sha256_confere"] is True for f in fontes),
                "silver_igual_gold_mais_quarentena": True,
                **dict(conferidas),
                "teste_igual_resultados_oficiais": True,
            },
        },
        "parametros": {
            "modelo": ultimo["modelo"],
            "digest": ultimo["digest"],
            "indice_sha": ultimo["indice_sha"],
            "prompt_sha": base.PROMPT_SHA,
            "embed": indice_json["modelo_embed"],
            "digest_embed": indice_json["digest_embed"],
            "dimensao": indice_json["dimensao"],
            "tau": tau,
            "k": k_busca,
            "n": n_busca,
            "rrf_k": k_rrf,
            "orcamento_contexto": padrao(indice.expandir, "orcamento"),
            "limite_unidade": base.LIMITE_UNIDADE,
            "bm25": {"k1": indice.K1, "b": indice.B, "n_unidades": len(gold), "media_termos": round(indice.media, 4)},
            "m": max(c["amostra"] for p in saida_perguntas for c in p["chamadas"]) + 1,
            "num_ctx": padrao(base.montar_chamada, "num_ctx"),
            "num_predict": padrao(base.montar_chamada, "num_predict"),
            "prompt": base.PROMPT,
            "prompt_sem_base": base.PROMPT_SEM_BASE,
            "esquema": base.ESQUEMA,
            "configuracoes": av.DESCRICAO,
        },
        "arquivos": [
            {
                "id": i,
                "camada": c,
                "rotulo": r,
                "descricao": desc,
                "campos": campos,
                "linhas": linhas.get(i),
                "sha256": arquivos_conferidos.get(i),
            }
            for i, c, r, desc, campos in ARQUIVOS
        ],
        "ligacoes": [{"de": a, "para": b, "etapa": e, "comando": cmd} for a, b, e, cmd in LIGACOES],
        "fontes": fontes,
        "unidades": saida_unidades,
        "perguntas": saida_perguntas,
        "resumo": resumo,
    }


RE_SURROGATO = re.compile(r"[\ud800-\udfff]")


def sem_surrogatos(x):
    """Troca por "\ufffd" a metade de emoji que o modelo às vezes gera: o esquema corta a citação em 8 caracteres
    e pode partir um emoji ao meio (um "surrogato" sozinho), que não existe em UTF-8."""
    if isinstance(x, str):
        return RE_SURROGATO.sub("\ufffd", x)
    if isinstance(x, list):
        return [sem_surrogatos(v) for v in x]
    if isinstance(x, dict):
        return {k: sem_surrogatos(v) for k, v in x.items()}
    return x


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--codigo", type=Path, default=paths.EXPERIMENTO, help="a pasta experimento (base.py e avaliar.py)")
    p.add_argument("--dados", type=Path, help="a pasta dados (padrão: CODIGO/dados)")
    p.add_argument("--saida", type=Path, default=AQUI / "lineage.json")
    a = p.parse_args()
    lin = sem_surrogatos(exportar(a.codigo.resolve(), (a.dados or a.codigo / "dados").resolve()))
    a.saida.write_text(json.dumps(lin, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    conf = lin["origem"]["conferencias"]
    r = lin["resumo"]["teste"]
    print(
        f"{len(lin['fontes'])} fontes ({conf['landing_sha256']} com SHA-256 conferido na landing) · "
        f"{len(lin['unidades'])} unidades na silver -> {sum(u['camada'] == 'gold' for u in lin['unidades'])} na gold · "
        f"{len(lin['perguntas'])} perguntas"
    )
    print(
        f"conferidas: BM25 {conf['bm25']} · RRF {conf['rrf']} · contexto {conf['contexto']} · mensagem {conf['mensagem']} · "
        f"teste = resultados oficiais"
    )
    print("erros de G0 no teste: " + ", ".join(f"{k} {v}" for k, v in sorted(r["erros_g0"].items())))
    print(f"gravado: {a.saida} ({a.saida.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
