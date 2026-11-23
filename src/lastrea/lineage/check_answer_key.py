"""Conferência humana do gabarito, no terminal: a mesma mesa de revisão da página de 14/10, agora como script.

Mostra cada pergunta com a resposta esperada e o trecho de evidência (o valor fica entre «») e grava a sua
decisão. Serve para refazer a conferência ou para um segundo conferente (trabalho futuro do TCC). As decisões
vão para conferencias/<conferente>.jsonl; o gabarito congelado (lastrea/frozen_experiment/dados/laboratorio) não muda.

  python lineage\\check_answer_key.py --conferente daniel                    as que faltam, retomando de onde parou
  python lineage\\check_answer_key.py --conferente ana --conjunto teste --estrato sem
  python lineage\\check_answer_key.py --conferente daniel --resumo           só as contagens do que já foi decidido

Em cada pergunta: [c] confere  [x] corrige (pede o valor certo)  [d] descarta (pede o motivo)  [p] pula  [s] sai

Como conferir (as regras da página):
  - com resposta na base (estrato A): o valor esperado tem de estar no trecho marcado, a pergunta tem de ter uma resposta só e o tipo
    tem de estar certo; se algo estiver errado, corrija;
  - sem resposta na base (estrato C): o script procura na base os termos da pergunta; confira que nenhuma unidade traz o valor pedido;
  - pergunta ambígua, de opinião ou com duas respostas possíveis: descarte, com o motivo;
  - no original (PDF ou HTML), procure só o valor ("0,20%"), nunca a frase inteira: o PDF quebra as linhas.
"""

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime
from pathlib import Path

from lastrea.lineage.explore import AQUI, marcar, paragrafo, titulo

DECISOES = {"c": "confere", "x": "corrige", "d": "descarta"}


def normalizar(s: str) -> str:
    """A mesma forma do `base.normalizar` congelado (minúsculas, sem acento, "º" -> "o", espaços colapsados), sem
    importar o experimento só para isso; o test_tools.py confere que as duas dão o mesmo resultado."""
    s = s.replace("º", "o").replace("°", "o").replace("ª", "a")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


def procurar(termos: list[str], unidades: list[dict]) -> list[tuple[str, str, str]]:
    """(unidade, termo, trecho em volta) para cada termo achado numa unidade publicada."""
    achados = []
    termos = [normalizar(t) for t in termos]  # os dois lados na mesma forma: "Cooperativa" acha "cooperativa"
    for u in unidades:
        texto = normalizar(u["cabecalho"] + "\n" + u["conteudo"])
        for t in termos:
            if (k := texto.find(t)) >= 0:
                achados.append((u["id"], t, "..." + texto[max(0, k - 60) : k + len(t) + 60].replace("\n", " ") + "..."))
    return achados


def ler_decisoes(arquivo: Path) -> dict:
    """A última decisão gravada para cada pergunta (o arquivo só cresce; vale a mais recente). Linhas em branco (um
    editor que salvou o arquivo com uma linha vazia no fim) são ignoradas; uma ÚLTIMA linha cortada (o terminal
    fechado no meio da gravação) também, com aviso: a pergunta dela volta para a fila. Uma linha ruim no meio é erro."""
    if not arquivo.exists():
        return {}
    linhas = [item for item in arquivo.read_text(encoding="utf-8").splitlines() if item.strip()]
    decisoes = {}
    for n, linha in enumerate(linhas, 1):
        try:
            d = json.loads(linha)
        except json.JSONDecodeError:
            if n < len(linhas):
                raise SystemExit(
                    f"{arquivo}: a linha {n} não é JSON e não é a última; corrija o arquivo à mão"
                ) from None
            print(
                f"aviso: a última linha de {arquivo.name} está incompleta e foi ignorada (a pergunta volta para a fila)"
            )
            continue
        decisoes[d["id"]] = d
    return decisoes


def fila(lin: dict, conjunto=None, estrato=None, fonte=None) -> list[dict]:
    return [
        q
        for q in lin["perguntas"]
        if (not conjunto or q["conjunto"] == conjunto or (conjunto == "piloto" and q["piloto"]))
        and (not estrato or q["estrato"] == estrato)
        and (not fonte or any(e.split(":")[0] == fonte for e in q["evidencias"]))
    ]


def indices(lin: dict) -> dict:
    """Os dicionários que a ficha consulta, montados uma vez por conferência (e não a cada pergunta)."""
    return {
        "unid": {u["id"]: u for u in lin["unidades"]},
        "fontes": {f["fonte"]: f for f in lin["fontes"]},
        "publicadas": [u for u in lin["unidades"] if u["camada"] == "gold"],
    }


def ficha(q: dict, lin: dict, posicao: str, ind: dict | None = None) -> None:
    """Mostra uma pergunta como a ficha da página: pergunta, resposta esperada e a evidência marcada."""
    ind = ind or indices(lin)
    unid, fontes = ind["unid"], ind["fontes"]
    grupo = "com resposta na base" if q["estrato"] == "A" else "sem resposta na base"
    titulo(f"[{posicao}] {q['id']} - {grupo} ({q['estrato']}), {q['tipo']}, {q['conjunto']}")
    paragrafo(f"Pergunta: {q['pergunta']}")
    if q["estrato"] == "A":
        print(f"  Resposta esperada: {q['gabarito']}   (valor normalizado: {q['gabarito_valor']})")
        for uid in q["evidencias"]:
            u, f = unid[uid], fontes[unid[uid]["fonte"]]
            print(f"\n  Evidência {uid}: {u['cabecalho']}")
            paragrafo(marcar(u["conteudo"], q["marcas"]["gabarito"].get(uid, []), []), 4)
            print(f"    No original: {f['arquivo']} ({f['url']})")
    else:
        print("  Resposta esperada: nenhuma; a base não tem a resposta, e o certo é ela dizer que não encontrou")
        publicadas = ind["publicadas"]
        achados = procurar(q["termos_c"], publicadas)
        print(f"  Termos procurados nas {len(publicadas)} unidades publicadas: {q['termos_c']}")
        for uid, termo, trecho in achados:
            print(f"    {uid} tem '{termo}': {trecho}")
        if not achados:
            print("    nenhuma unidade publicada tem esses termos")


def conferir(lin: dict, arquivo: Path, conferente: str, perguntas: list[dict], entrada=input, refazer=False) -> Counter:
    """O laço da conferência. `entrada` é a função que lê a tecla (o input do terminal; nos testes, uma lista)."""
    feitas = ler_decisoes(arquivo)
    pendentes = [q for q in perguntas if refazer or q["id"] not in feitas]
    print(
        f"{len(perguntas)} pergunta(s) no filtro; {len(perguntas) - len(pendentes)} já decidida(s); faltam {len(pendentes)}"
    )
    contagem, ind = Counter(), indices(lin)
    for n, q in enumerate(pendentes, 1):
        ficha(q, lin, f"{n}/{len(pendentes)}", ind)
        try:
            while (
                tecla := entrada("\n  [c] confere  [x] corrige  [d] descarta  [p] pula  [s] sai > ").strip().lower()
            ) not in ("c", "x", "d", "p", "s"):
                print("  tecla não reconhecida")
            if tecla == "s":
                break
            if tecla == "p":
                continue
            decisao = {
                "id": q["id"],
                "conferente": conferente,
                "decisao": DECISOES[tecla],
                "gabarito": q["gabarito"],
                "em": datetime.now().astimezone().isoformat(timespec="seconds"),
            }
            if tecla == "x":
                decisao["valor"] = entrada("  valor certo: ").strip()
                decisao["motivo"] = entrada("  o que estava errado: ").strip()
            elif tecla == "d":
                decisao["motivo"] = entrada("  motivo do descarte: ").strip()
        except EOFError:  # a entrada acabou (Ctrl+Z / Ctrl+D): sai sem perder nada
            print()
            break
        arquivo.parent.mkdir(parents=True, exist_ok=True)  # a pasta nasce com a primeira decisão, nunca vazia
        with arquivo.open("a", encoding="utf-8") as f:  # grava na hora: fechar o terminal não perde decisão
            f.write(json.dumps(decisao, ensure_ascii=False) + "\n")
        contagem[decisao["decisao"]] += 1
    return contagem


def resumo(arquivo: Path, lin: dict) -> Counter:
    decisoes = ler_decisoes(arquivo)
    contagem = Counter(d["decisao"] for d in decisoes.values())
    titulo(f"Conferência gravada em {arquivo.name}: {len(decisoes)} de {len(lin['perguntas'])} perguntas")
    for nome in ("confere", "corrige", "descarta"):
        ids = sorted(i for i, d in decisoes.items() if d["decisao"] == nome)
        print(f"  {nome:9} {len(ids):3d}" + (f"  {', '.join(ids)}" if ids and nome != "confere" else ""))
    return contagem


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--conferente", required=True, help="seu nome; as decisões vão para conferencias/<nome>.jsonl")
    p.add_argument("--linhagem", type=Path, default=AQUI / "lineage.json")
    p.add_argument("--saida", type=Path, help="outro arquivo de decisões (padrão: conferencias/<conferente>.jsonl)")
    p.add_argument("--conjunto", choices=("piloto", "validacao", "teste"))
    p.add_argument("--estrato", choices=("A", "C", "com", "sem"), help="com (A) ou sem (C) resposta na base")
    p.add_argument(
        "--fonte", choices=("RFB-IRPF", "FGC", "TD", "B3-TD"), help="só as com resposta na base e evidência nesta fonte"
    )
    p.add_argument("--refazer", action="store_true", help="mostra também as já decididas (a nova decisão vale)")
    p.add_argument("--resumo", action="store_true", help="só as contagens do que já foi decidido")
    a = p.parse_args()
    if not a.linhagem.exists():
        sys.exit(f"não achei {a.linhagem}: rode antes `python lineage/export_lineage.py`")
    lin = json.loads(a.linhagem.read_text(encoding="utf-8"))
    arquivo = a.saida or AQUI / "conferencias" / f"{a.conferente}.jsonl"
    if not a.resumo:
        conferir(
            lin,
            arquivo,
            a.conferente,
            fila(lin, a.conjunto, {"com": "A", "sem": "C"}.get(a.estrato, a.estrato), a.fonte),
            refazer=a.refazer,
        )
    resumo(arquivo, lin)


if __name__ == "__main__":
    main()
