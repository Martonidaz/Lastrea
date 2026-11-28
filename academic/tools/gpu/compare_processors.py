"""Medição exploratória, FORA do protocolo: quanto a GPU acelera o modelo e se ela muda as respostas.

O experimento roda só na CPU (seção 3.3 do TCC). Aqui as MESMAS chamadas gravadas na rodada da CPU são
refeitas com a GPU liberada: mesma mensagem, mesma instrução, mesma temperatura e semente, na mesma ordem,
a partir do modelo recém-carregado. Só o processador muda. Depois, o resultado é comparado com o registro.

  python academic\\tools\\gpu\\comparar_processadores.py medir                    as 140 chamadas das 20 primeiras perguntas (o piloto), GPU liberada
  python academic\\tools\\gpu\\comparar_processadores.py medir --cpu              as mesmas, só na CPU: o controle do dia (tempo e reprodutibilidade)
  python academic\\tools\\gpu\\comparar_processadores.py comparar academic\\tools\\gpu\\medicoes\\gpu_20261017-1030.jsonl
  python academic\\tools\\gpu\\comparar_processadores.py comparar academic\\tools\\gpu\\medicoes\\gpu_....jsonl --referencia academic\\tools\\gpu\\medicoes\\cpu_....jsonl

Só LÊ a pasta dados (o registro congelado); cada medição vai para academic\\tools\\gpu\\medicoes\\. Nenhum número do TCC
muda com isto: é a medição do ganho que a seção 3.3 só estimou (S ≈ 1,35) e do efeito do processador
sobre as respostas (a soma em ponto flutuante não é associativa).
"""

import argparse
import json
import re
import statistics
import time
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

from lastrea import paths

AQUI = Path(__file__).resolve().parent
CODIGO = paths.EXPERIMENTO
CONFIGS = ("B0", "G0", "G1", "A1", "A3")
NOME = {"B0": "LLM", "G0": "RAG", "G1": "RAG+V", "A1": "RAG+C", "A3": "RAG+C+V"}  # os nomes do texto, no relatório
RE_GPU = re.compile(r"gpu (\d+)%")


def importar_codigo(codigo: Path):
    if not (codigo / "base.py").exists():
        raise SystemExit(f"não achei base.py em {codigo}: passe --codigo com a pasta experimento")
    from lastrea.frozen import importar  # a ponte para o congelado

    return importar("base", codigo), importar("avaliar", codigo), importar("tempos", codigo)


def selecionar(base, d: Path, n: int = 20, ids: list[str] | None = None) -> tuple[list[tuple[int, dict]], dict]:
    """As chamadas a refazer, na ordem do registro, como o `reproduzir` da base: as n primeiras perguntas
    respondidas (ou as pedidas), todas as chamadas de cada uma. Devolve [(posição no registro, registro)]."""
    perguntas = {q["id"]: q for q in base.ler_jsonl(d / "laboratorio" / "perguntas.jsonl")}
    todos = base.ler_jsonl(d / "bronze" / "respostas.jsonl")
    validos = [
        (pos, r)
        for pos, r in enumerate(todos)
        if r["pergunta_id"] in perguntas and r.get("prompt_sha") == base.PROMPT_SHA
    ]
    ordem = list(dict.fromkeys(r["pergunta_id"] for _, r in validos))
    escolhidas = set(ids) if ids else set(ordem[:n])
    faltam = escolhidas - set(ordem)
    if faltam:
        raise SystemExit(f"sem respostas gravadas para: {', '.join(sorted(faltam))}")
    ultima = {}
    for pos, r in validos:
        if r["pergunta_id"] in escolhidas:
            ultima[(r["pergunta_id"], r["execucao"], r["amostra"])] = (pos, r)
    return sorted(ultima.values(), key=lambda x: x[0]), perguntas


def medir(
    base,
    d: Path,
    destino: Path,
    chamadas: list[tuple[int, dict]],
    perguntas: dict,
    chamar,
    processador,
    descarregar,
    pedido: str,
    digest: str,
    aviso=print,
) -> int:
    """Refaz cada chamada com a mesma mensagem, temperatura e semente e grava a resposta e os tempos em `destino`."""
    if d.resolve() in destino.resolve().parents:  # um `if`, e não `assert`: o `python -O` apagaria a guarda
        raise SystemExit("a medição não pode ser gravada dentro da pasta dados")
    unidades = {u["id"]: u for u in base.ler_jsonl(d / "gold" / "unidades.jsonl")}
    destino.parent.mkdir(parents=True, exist_ok=True)
    descarregar()  # começa do modelo recém-carregado, como o piloto
    iguais = 0
    with open(destino, "w", encoding="utf-8") as f:
        for k, (pos, r) in enumerate(chamadas, 1):
            q = perguntas[r["pergunta_id"]]
            usuario = base.mensagem(q["pergunta"], [unidades[i] for i in r["contexto"]])
            assert base.sha12(usuario) == r["mensagem_sha"], f"{q['id']}: a mensagem remontada não é a gravada"
            sistema = base.PROMPT if r["execucao"] == "rag" else base.PROMPT_SEM_BASE
            t0 = time.perf_counter()
            resp = chamar(sistema, usuario, r["temperatura"], r["semente"])
            segundos = round(time.perf_counter() - t0, 2)
            conteudo = resp.get("message", {}).get("content", "")
            linha = {
                "pergunta_id": r["pergunta_id"],
                "execucao": r["execucao"],
                "amostra": r["amostra"],
                "temperatura": r["temperatura"],
                "semente": r["semente"],
                "contexto": r["contexto"],
                "mensagem_sha": r["mensagem_sha"],
                "conteudo": conteudo,
                "done_reason": resp.get("done_reason"),
                "segundos": segundos,
                **{m: resp.get(m) for m in base.METRICAS_OLLAMA},
                "processador": processador(),
                "pedido": pedido,
                "ordem_no_registro": pos,
                "prompt_sha": base.PROMPT_SHA,
                "modelo": r["modelo"],
                "digest": digest,
                "em": datetime.now(UTC).isoformat(timespec="seconds"),
            }
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")
            f.flush()
            iguais += conteudo == r["conteudo"]
            nome = (
                "sem base"
                if r["execucao"] == "sem_base"
                else "gulosa"
                if r["amostra"] < 0
                else f"amostra {r['amostra'] + 1}"
            )
            aviso(
                f"{k:>4}/{len(chamadas)}  {r['pergunta_id']}  {nome:<9}  {segundos:>6.1f} s  {linha['processador']:<9}  "
                f"{'igual ao registro' if conteudo == r['conteudo'] else 'DIFERENTE do registro'}"
            )
    return iguais


# ---------------------------------------------------------------------------------------------------- comparar
def _s(r: dict, campo: str) -> float:
    return (r.get(campo) or 0) / 1e9  # o Ollama mede em nanossegundos


def tempos_de(regs: list[dict]) -> dict:
    """Os mesmos números do tempos.py, para um conjunto de chamadas: por pergunta e as velocidades."""
    n = len({r["pergunta_id"] for r in regs}) or 1
    gulosas = [r for r in regs if r["execucao"] == "rag" and r["amostra"] == -1]
    leitura_g = sum(_s(r, "prompt_eval_duration") for r in gulosas)
    geracao = sum(_s(r, "eval_duration") for r in regs)
    return {
        "perguntas": n,
        "chamadas": len(regs),
        "total": sum(r["segundos"] for r in regs) / n,
        "leitura": sum(_s(r, "prompt_eval_duration") for r in regs) / n,
        "geracao": geracao / n,
        "carga": sum(_s(r, "load_duration") for r in regs) / n,
        "tokens_lidos": sum(r.get("prompt_eval_count") or 0 for r in gulosas) / max(1, len(gulosas)),
        "leitura_tok_s": sum(r.get("prompt_eval_count") or 0 for r in gulosas) / leitura_g if leitura_g else None,
        "geracao_tok_s": sum(r.get("eval_count") or 0 for r in regs) / geracao if geracao else None,
        "leitura_gulosa": leitura_g / max(1, len(gulosas)),
    }


def previsto(tempos, m: dict) -> dict:
    """A estimativa da seção 3.3 (equações do tempos.py) refeita com os tempos da CPU destas mesmas perguntas."""
    outros = m["total"] - m["leitura"] - m["geracao"]
    f_cpu = m["leitura_tok_s"] * 2 * tempos.P_SEM_EMBEDDING / 1e9
    b_cpu = tempos.S_PESOS * m["geracao_tok_s"]
    f = (tempos.VRAM - tempos.VRAM_FIXA) / tempos.S_TOTAL
    k_leitura = tempos.EFICIENCIA_GPU["calculo"] * tempos.GPU_PICO / f_cpu
    out = {"f": f, "teto": 1 / (1 - f), "k_leitura": k_leitura}
    for memoria, banda in tempos.GPU_BANDA.items():
        k_geracao = tempos.EFICIENCIA_GPU["banda"] * banda / b_cpu
        t = m["leitura"] * ((1 - f) + f / k_leitura) + m["geracao"] * ((1 - f) + f / k_geracao) + outros
        out[memoria] = {"k_geracao": k_geracao, "S": m["total"] / t}
    return out


def amdahl_k(S: float, f: float) -> float | None:
    """k tal que S = 1 / ((1 - f) + f / k): a aceleração da parte que foi para a GPU. None se S passa do teto."""
    resto = 1 / S - (1 - f)
    return f / resto if resto > 0 else None


def json_ou_none(texto: str):
    """O conteúdo como JSON, ou None se não for JSON (a resposta do modelo pode vir fora do formato)."""
    try:
        return json.loads(texto)
    except (json.JSONDecodeError, TypeError):
        return None


def caminho_do_resumo(medicao: Path, pasta: Path = AQUI / "medicoes") -> Path:
    """O resumo vai SEMPRE para medicoes/, nunca ao lado do arquivo comparado: comparar o próprio registro
    (frozen_experiment/dados/bronze/respostas.jsonl) gravaria dentro da pasta congelada e quebraria o nível 0."""
    return pasta / f"{medicao.stem}.resumo.json"


def comparar(base, av, tempos, d: Path, novos: list[dict], referencia: list[dict] | None = None) -> dict:
    """Respostas da medição x registro congelado (texto, valor, decisão) e tempos da medição x referência
    (o registro congelado, ou uma medição de controle na CPU feita no mesmo dia)."""
    perguntas = {q["id"]: q for q in av.ler_perguntas(d)}
    unidades = {u["id"]: u for u in base.ler_jsonl(d / "gold" / "unidades.jsonl")}
    tau = json.loads((d / "laboratorio" / "tau.json").read_text(encoding="utf-8"))["tau"]
    congelado = {}
    for r in base.ler_jsonl(d / "bronze" / "respostas.jsonl"):
        congelado[(r["pergunta_id"], r["execucao"], r["amostra"], r["mensagem_sha"])] = r
    ref = (
        congelado
        if referencia is None
        else {(r["pergunta_id"], r["execucao"], r["amostra"], r["mensagem_sha"]): r for r in referencia}
    )

    def chave(r):
        return (r["pergunta_id"], r["execucao"], r["amostra"], r["mensagem_sha"])

    faltam = [chave(x) for x in novos if chave(x) not in congelado or chave(x) not in ref]
    if faltam:
        raise SystemExit(f"{len(faltam)} chamadas da medição não estão na referência (outra mensagem?): {faltam[:3]}")

    # 1. as respostas, chamada a chamada
    texto = Counter()
    diferentes = []
    for x in novos:
        r = congelado[chave(x)]
        tipo = perguntas[x["pergunta_id"]]["tipo"]
        va, vn = base.canonico(base.ler_saida(r), tipo), base.canonico(base.ler_saida(x), tipo)
        ja, jn = json_ou_none(r["conteudo"]), json_ou_none(x["conteudo"])
        res = (
            "idêntica"
            if x["conteudo"] == r["conteudo"]
            else "mesmo JSON"
            if jn is not None and jn == ja
            else "mesmo valor"
            if va == vn
            else "valor diferente"
        )
        texto[res] += 1
        if res == "valor diferente":
            diferentes.append(
                {
                    "pergunta": x["pergunta_id"],
                    "execucao": x["execucao"],
                    "amostra": x["amostra"],
                    "registro": va,
                    "medicao": vn,
                }
            )
    # 2. a decisão de cada configuração (só perguntas com as 7 chamadas medidas)
    vig_n, vig_c = defaultdict(dict), defaultdict(dict)  # medição e registro, por (pergunta, execução) e amostra
    for x in novos:
        vig_n[(x["pergunta_id"], x["execucao"])][x["amostra"]] = x
        vig_c[(x["pergunta_id"], x["execucao"])][x["amostra"]] = congelado[chave(x)]
    # as amostras que uma pergunta completa tem no rag: a gulosa (-1) e as M do registro (M = 5 no estudo 1)
    amostras_rag = {r["amostra"] for r in congelado.values() if r["execucao"] == "rag"}
    completas = sorted(
        q
        for q in {x["pergunta_id"] for x in novos}
        if -1 in vig_n.get((q, "sem_base"), {}) and set(vig_n.get((q, "rag"), {})) >= amostras_rag
    )
    lin_c = av.julgar([perguntas[q] for q in completas], dict(vig_c), unidades, tau)
    lin_n = av.julgar([perguntas[q] for q in completas], dict(vig_n), unidades, tau)
    mudancas = []
    for a, b in zip(lin_c, lin_n, strict=True):
        for c in CONFIGS:
            if (a["entrega"][c], a["acerto"][c]) != (b["entrega"][c], b["acerto"][c]):
                mudancas.append(
                    {
                        "pergunta": a["id"],
                        "config": c,
                        "registro": [a["entrega"][c], a["acerto"][c]],
                        "medicao": [b["entrega"][c], b["acerto"][c]],
                    }
                )
    acertos = {c: [sum(item["acerto"][c] for item in lin_c), sum(item["acerto"][c] for item in lin_n)] for c in CONFIGS}
    # 3. os tempos
    base_t = [ref[chave(x)] for x in novos]
    m_ref, m_nov = tempos_de(base_t), tempos_de(novos)
    S = m_ref["total"] / m_nov["total"]
    fs = [int(m.group(1)) / 100 for x in novos if (m := RE_GPU.search(x.get("processador") or ""))]
    f_med = statistics.median(fs) if fs else 0.0
    return {
        "perguntas": len({x["pergunta_id"] for x in novos}),
        "chamadas": len(novos),
        "processadores": dict(Counter(x.get("processador") or "?" for x in novos)),
        "pedido": sorted({x.get("pedido", "?") for x in novos}),
        "respostas": dict(texto),
        "valores_diferentes": diferentes,
        "decisoes": {
            "perguntas_completas": len(completas),
            "mudancas": mudancas,
            "acertos_registro_x_medicao": acertos,
        },
        "tempos": {
            "referencia": m_ref,
            "medicao": m_nov,
            "S": S,
            "S_leitura": (m_ref["leitura_gulosa"] / m_nov["leitura_gulosa"]) if m_nov["leitura_gulosa"] else None,
            "S_geracao_tok_s": (m_nov["geracao_tok_s"] / m_ref["geracao_tok_s"]) if m_ref["geracao_tok_s"] else None,
            "f_medido": f_med,
            "teto_medido": 1 / (1 - f_med) if f_med < 1 else None,
            "k_inferido": amdahl_k(S, f_med) if 0 < f_med < 1 else None,
            "previsto": previsto(tempos, m_ref),
        },
        "referencia": "registro congelado" if referencia is None else "medição de controle",
    }


def relatorio(res: dict) -> str:

    def v(x, c=2):
        return "—" if x is None else f"{x:.{c}f}".replace(".", ",")

    t, p = res["tempos"], res["tempos"]["previsto"]
    r = res["respostas"]
    linhas = [
        f"{res['perguntas']} perguntas, {res['chamadas']} chamadas · processador: "
        + ", ".join(f"{k} {n}" for k, n in res["processadores"].items())
        + f" · referência: {res['referencia']}",
        "",
        "Respostas x registro congelado: "
        + " · ".join(f"{k} {r.get(k, 0)}" for k in ("idêntica", "mesmo JSON", "mesmo valor", "valor diferente")),
    ]
    for x in res["valores_diferentes"][:10]:
        linhas.append(f"  {x['pergunta']} {x['execucao']} {x['amostra']}: {x['registro']} -> {x['medicao']}")
    dec = res["decisoes"]
    linhas.append(
        f"Decisões ({dec['perguntas_completas']} perguntas completas): {len(dec['mudancas'])} mudanças de entrega ou acerto"
        + (
            ": " + "; ".join(f"{m['pergunta']} {NOME.get(m['config'], m['config'])}" for m in dec["mudancas"][:12])
            if dec["mudancas"]
            else ""
        )
    )
    linhas.append(
        "Acertos (registro -> medição): "
        + " · ".join(f"{NOME.get(c, c)} {a}->{b}" for c, (a, b) in dec["acertos_registro_x_medicao"].items())
    )
    mr, mn = t["referencia"], t["medicao"]
    linhas += [
        "",
        "| por pergunta | referência | medição |",
        "|---|---|---|",
        f"| total (s) | {v(mr['total'], 1)} | {v(mn['total'], 1)} |",
        f"| leitura (s) | {v(mr['leitura'], 1)} | {v(mn['leitura'], 1)} |",
        f"| geração (s) | {v(mr['geracao'], 1)} | {v(mn['geracao'], 1)} |",
        f"| carga do modelo (s) | {v(mr['carga'], 1)} | {v(mn['carga'], 1)} |",
        f"| leitura da gulosa (tokens/s) | {v(mr['leitura_tok_s'], 1)} | {v(mn['leitura_tok_s'], 1)} |",
        f"| geração (tokens/s) | {v(mr['geracao_tok_s'], 2)} | {v(mn['geracao_tok_s'], 2)} |",
        "",
        f"Aceleração medida S = {v(t['S'])} (leitura da gulosa {v(t['S_leitura'])}×, geração {v(t['S_geracao_tok_s'])}×)",
        f"Fração do modelo na GPU (ollama ps) f = {v(t['f_medido'])}: teto de Amdahl 1/(1 − f) = {v(t['teto_medido'])}; "
        f"aceleração da parte na GPU inferida k = {v(t['k_inferido'])}",
        f"Previsto na seção 3.3 para estas perguntas (f = {v(p['f'])}): S = {v(p['DDR3']['S'])} com DDR3, {v(p['GDDR5']['S'])} com GDDR5",
    ]
    return "\n".join(linhas)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--codigo", type=Path, default=CODIGO, help="a pasta experimento")
    p.add_argument("--dados", type=Path, help="a pasta dados congelada (padrão: CODIGO/dados)")
    sub = p.add_subparsers(dest="etapa", required=True)
    md = sub.add_parser("medir", help="refaz as chamadas gravadas com a GPU liberada (ou só na CPU, com --cpu)")
    md.add_argument("--n", type=int, default=20, help="as n primeiras perguntas do registro (padrão: as 20 do piloto)")
    md.add_argument(
        "--perguntas",
        help="ids separados por vírgula, no lugar de --n (aí a ordem das chamadas muda: use só para tempo)",
    )
    md.add_argument(
        "--cpu", action="store_true", help="medição de controle só na CPU (num_gpu = 0, como no experimento)"
    )
    md.add_argument("--modelo", default="qwen2.5:3b")
    md.add_argument("--url", default="http://localhost:11434")
    md.add_argument("--saida", type=Path, default=AQUI / "medicoes")
    cp = sub.add_parser("comparar", help="compara uma medição com o registro congelado")
    cp.add_argument("medicao", type=Path)
    cp.add_argument("--referencia", type=Path, help="medição de controle na CPU, para comparar tempos do mesmo dia")
    a = p.parse_args()
    base, av, tempos = importar_codigo(a.codigo.resolve())
    d = (a.dados or a.codigo / "dados").resolve()
    if a.etapa == "medir":
        chamadas, perguntas = selecionar(base, d, a.n, a.perguntas.split(",") if a.perguntas else None)
        digest = base.digest_modelo(a.modelo, a.url)
        if any(r["digest"] != digest for _, r in chamadas):
            raise SystemExit(
                "o modelo no Ollama não é o mesmo do registro (digest diferente): a comparação não valeria"
            )
        pedido = "cpu" if a.cpu else "gpu liberada"
        destino = a.saida / f"{'cpu' if a.cpu else 'gpu'}_{datetime.now():%Y%m%d-%H%M}.jsonl"
        seg = sum(r["segundos"] for _, r in chamadas)
        print(
            f"{len(chamadas)} chamadas de {len({r['pergunta_id'] for _, r in chamadas})} perguntas ({pedido}); "
            f"na CPU, levaram {seg / 60:.0f} min. Gravando em {destino}"
        )
        iguais = medir(
            base,
            d,
            destino,
            chamadas,
            perguntas,
            base.montar_chamada(a.modelo, a.url, so_cpu=a.cpu),
            lambda: base.processador(a.modelo, a.url),
            lambda: base.descarregar(a.modelo, a.url),
            pedido,
            digest,
        )
        print(
            f"{iguais}/{len(chamadas)} com o texto idêntico ao registro. Agora: python academic/tools/gpu/compare_processors.py comparar {destino}"
        )
    else:
        novos = base.ler_jsonl(a.medicao)
        ref = base.ler_jsonl(a.referencia) if a.referencia else None
        res = comparar(base, av, tempos, d, novos, ref)
        resumo = caminho_do_resumo(a.medicao)
        resumo.parent.mkdir(parents=True, exist_ok=True)
        resumo.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(relatorio(res))
        print(f"resumo gravado em {resumo}")


if __name__ == "__main__":
    main()
