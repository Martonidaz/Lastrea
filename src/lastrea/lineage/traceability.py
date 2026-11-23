"""A avaliação da rastreabilidade do TCC 18 (seção 4.1; doc 24, seção 7): o quê, quando e onde, a partir da linhagem.

  python lineage\\traceability.py          lê lineage.json e grava traceability.json
  python lineage\\traceability.py --mostrar  só imprime, sem gravar

Só LÊ o lineage.json (gerado em 16/10 a partir dos arquivos congelados do experimento) e o
resultados_teste.json. Não chama o modelo e não grava nada no experimento. É uma análise DESCRITIVA, feita depois
do teste, sobre dados congelados: não é confirmatória (o TCC 18 diz isso na seção 3.5).

Três medidas:
  1. cobertura: quantas perguntas, chamadas e unidades têm a cadeia completa
     (fonte com SHA-256 → unidade → trecho do contexto → chamada com semente, temperatura e ordem → portões → decisão);
  2. localização: em que etapa nasceu cada um dos erros de RAG no teste (busca, leitura do modelo ou decisão de
     responder sem base), e se a linhagem tem a evidência para dizer isso;
  3. detecção: que portão barrou cada erro (V1, V2, V3, C) ou se nenhum barrou, e os defeitos das camadas de dados.

Antes de gravar, confere as contas contra o resultados_teste.json (erros de RAG e de RAG+C+V); se não baterem, para.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from lastrea import paths

AQUI = Path(__file__).resolve().parent
LINHAGEM = AQUI / "lineage.json"
RESULTADOS = paths.EXPERIMENTO / "dados" / "laboratorio" / "resultados_teste.json"
SAIDA = AQUI / "traceability.json"
K = 5  # os cinco trechos mais bem posicionados vão ao modelo (seção 3.2 do TCC)

PORTAO_DO_TIPO = {"barrado_V1": "V1", "barrado_V2": "V2", "barrado_V3": "V3"}


def cadeia_completa(p: dict, unidades: dict, fontes: dict) -> dict:
    """Confere, para uma pergunta, cada elo da cadeia. Devolve {elo: bool}."""
    chamadas = p.get("chamadas") or []
    elos = {
        "contexto_aponta_para_unidades": bool(p.get("contexto")) and all(c["id"] in unidades for c in p["contexto"]),
        "unidades_apontam_para_fonte_com_sha": all(
            fontes.get(unidades[c["id"]]["fonte"], {}).get("sha256")
            for c in p.get("contexto") or []
            if c["id"] in unidades
        ),
        "sete_chamadas": len(chamadas) == 7,
        "chamadas_com_semente_temperatura_ordem": all(
            ch.get("semente") is not None
            and ch.get("temperatura") is not None
            and ch.get("ordem_no_registro") is not None
            for ch in chamadas
        ),
        "portoes_registrados": p.get("validacao") is not None and p.get("consistencia") is not None,
        "decisao_registrada": bool(p.get("decisao")) and "entrega" in p["decisao"],
    }
    return elos


def etapa_de_origem(p: dict) -> str:
    """Onde o erro nasceu, pelo que a linhagem registra (a busca é conferida pela posição da evidência)."""
    if p["estrato"] == "C":
        return "decisao_de_responder_sem_base"  # não há evidência na base: o modelo devia abster-se
    posicoes = [e.get("pos_hibrida") for e in p.get("evidencia") or [] if e.get("pos_hibrida") is not None]
    if not posicoes or min(posicoes) > K:
        return "busca"  # a evidência não chegou ao modelo
    return "leitura_do_modelo"  # a evidência estava no contexto, e o modelo leu errado


def portao_que_barrou(p: dict) -> str:
    tipo = p["erro_g0"]
    if tipo in PORTAO_DO_TIPO:
        return PORTAO_DO_TIPO[tipo]
    entrega = p["decisao"]["entrega"]
    if entrega.get("G1") and not entrega.get("A3"):
        return "C"  # passou pela validação e a consistência barrou
    return "nenhum"


def calcular(linhagem: dict, resultados: dict) -> dict:
    unidades = {u["id"]: u for u in linhagem["unidades"]}
    fontes = {f["fonte"]: f for f in linhagem["fontes"]}
    perguntas = linhagem["perguntas"]

    # 1. cobertura
    elos = {p["id"]: cadeia_completa(p, unidades, fontes) for p in perguntas}
    completas = [i for i, e in elos.items() if all(e.values())]
    chamadas = sum(len(p.get("chamadas") or []) for p in perguntas)
    unidades_com_sha = sum(1 for u in unidades.values() if fontes.get(u["fonte"], {}).get("sha256"))

    # 2 e 3. os erros de RAG no teste
    teste = [p for p in perguntas if p["conjunto"] == "teste"]
    erros = [p for p in teste if p.get("erro_g0")]
    linhas = []
    for p in erros:
        linhas.append(
            {
                "id": p["id"],
                "grupo": "com resposta na base" if p["estrato"] == "A" else "sem resposta na base",
                "tipo": p["erro_g0"],
                "etapa": etapa_de_origem(p),
                "portao": portao_que_barrou(p),
                "pos_hibrida_da_evidencia": [e.get("pos_hibrida") for e in p.get("evidencia") or []],
                "s": (p.get("consistencia") or {}).get("s"),
            }
        )
    por_etapa = Counter(linha["etapa"] for linha in linhas)
    por_portao = Counter(linha["portao"] for linha in linhas)
    por_tipo_e_portao = Counter((linha["tipo"], linha["portao"]) for linha in linhas)

    # os defeitos das camadas de dados (a quarentena da gold, com o motivo)
    quarentena = [
        {"id": u["id"], "motivo": u.get("motivo")} for u in unidades.values() if u.get("camada") == "quarentena"
    ]

    # conferência contra os números oficiais do teste
    oficial = resultados["configuracoes"]
    erradas_g0 = round(oficial["G0"]["entregues"] * (1 - oficial["G0"]["P"][0]))
    erradas_a3 = round(oficial["A3"]["entregues"] * (1 - oficial["A3"]["P"][0]))
    barrados = sum(v for k, v in por_portao.items() if k != "nenhum")
    problemas = []
    if len(erros) != erradas_g0:
        problemas.append(f"erros de RAG: linhagem {len(erros)} × resultados_teste {erradas_g0}")
    if len(erros) - barrados != erradas_a3:
        problemas.append(
            f"erros que passaram por RAG+C+V: linhagem {len(erros) - barrados} × resultados_teste {erradas_a3}"
        )
    if problemas:
        raise SystemExit("rastreabilidade: não confere com o resultados_teste.json:\n  " + "\n  ".join(problemas))

    return {
        "o_que": "avaliação descritiva da rastreabilidade (TCC 18, seção 4.1; doc 24, seção 7)",
        "origem": {
            "linhagem": linhagem.get("gerado_em"),
            "resultados_teste": "lastrea/frozen_experiment/dados/laboratorio/resultados_teste.json",
        },
        "cobertura": {
            "perguntas": len(perguntas),
            "perguntas_com_cadeia_completa": len(completas),
            "chamadas": chamadas,
            "unidades": len(unidades),
            "unidades_ligadas_ao_sha_da_fonte": unidades_com_sha,
            "fontes": len(fontes),
            "elos_que_falharam": {
                i: [k for k, v in e.items() if not v] for i, e in elos.items() if not all(e.values())
            },
        },
        "localizacao": {"erros_de_rag_no_teste": len(erros), "por_etapa": dict(por_etapa)},
        "deteccao": {
            "por_portao": dict(por_portao),
            "por_tipo_e_portao": {f"{t} → {g}": n for (t, g), n in sorted(por_tipo_e_portao.items())},
            "barrados": barrados,
            "passaram": len(erros) - barrados,
            "quarentena_da_gold": quarentena,
        },
        "conferido_contra": {"erradas_rag": erradas_g0, "erradas_rag_c_v": erradas_a3},
        "erros": linhas,
    }


def main(argv=None) -> int:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--mostrar", action="store_true", help="só imprime, sem gravar")
    a = args.parse_args(argv)
    r = calcular(json.loads(LINHAGEM.read_text(encoding="utf-8")), json.loads(RESULTADOS.read_text(encoding="utf-8")))
    resumo = {k: r[k] for k in ("cobertura", "localizacao", "deteccao")}
    print(json.dumps(resumo, ensure_ascii=False, indent=1))
    if not a.mostrar:
        SAIDA.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"gravado: {SAIDA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
