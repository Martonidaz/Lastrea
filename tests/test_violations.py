"""Todas as violações (TCC 20; pedido do Daniel em 06/11): a validação da entrega continua barrando pela primeira
regra violada, como o `base.validar` congelado, mas o relatório traz TODAS as regras violadas, e o diagnóstico as
ordena pela dependência (a que bloqueia as outras primeiro). Escrito antes do código.

    python tests/test_violations.py

1. nas 106 perguntas do experimento, a primeira violação do relatório é o motivo do `base.validar`, e a decisão
   (aprovou ou não) é a mesma: nada muda no que o experimento mediu;
2. uma resposta com dois defeitos independentes (sem formato e citando um trecho que não existe) traz os dois, e a
   V3, que depende deles, vem como "não conferida";
3. o diagnóstico de uma consulta barrada traz uma sugestão por violação, com as que bloqueiam primeiro;
4. as verificações das camadas de dados que falham vêm da montante para a jusante (Landing antes de Gold).
"""
import json
import sys
from pathlib import Path
from lastrea import paths

RAIZ = paths.RAIZ                                           # a raiz do repositório (lastrea.paths, doc 38)
from lastrea import diagnostics as diagnostico  # noqa: E402
from lastrea.layers import ArmazenamentoLocal  # noqa: E402
from lastrea.configuration import carregar  # noqa: E402
from lastrea.frozen import base  # noqa: E402
from lastrea.gates.delivery.validation import Validacao, violacoes  # noqa: E402

unidades = {u["id"]: u for u in ArmazenamentoLocal(carregar().dados).unidades_publicadas()}
lin = json.loads((paths.PACOTE / "lineage" / "lineage.json").read_text(encoding="utf-8"))
v = Validacao()

# 1. o mesmo motivo e a mesma decisão do experimento, nas 106 perguntas
barradas = varias = 0
for q in lin["perguntas"]:
    g = next(c for c in q["chamadas"] if c["execucao"] == "rag" and c["amostra"] == -1)
    saida = None if g["falha"] else {"status": g["status"], "resposta": g["resposta"], "citacao": g["citacao"]}
    contexto = [unidades[t["id"]] for t in q["contexto"]]
    esperado = base.validar(saida, q["tipo"], contexto)
    lista = violacoes(saida, q["tipo"], contexto)
    assert (lista[0]["motivo"] if lista else None) == esperado, (q["id"], lista, esperado)
    if saida and saida["status"] == "RESPONDE":
        aprovou, detalhes = v.avaliar(saida, [], q["tipo"], contexto, 0.4)
        assert aprovou == (esperado is None), q["id"]
        assert detalhes["motivo"] == esperado, q["id"]
        assert [{k: x[k] for k in x if k != "explicacao"} for x in detalhes["violacoes"]] == lista, q["id"]
    barradas += bool(lista)
    varias += len([x for x in lista if x["motivo"] != "nao_conferida"]) > 1
print(f"violações: nas 106 perguntas, a primeira é o motivo do base.validar ({barradas} barradas; "
      f"{varias} com mais de uma violação independente)")

# 2. dois defeitos independentes aparecem juntos; a V3 depende deles e não é conferida
contexto = [unidades[t["id"]] for t in lin["perguntas"][0]["contexto"]]
dois = violacoes({"status": "RESPONDE", "resposta": "depende do caso", "citacao": "T9"}, "percentual", contexto)
assert [(x["regra"], x["motivo"]) for x in dois] == [("V1", "formato"), ("V2", "citacao_inexistente"),
                                                    ("V3", "nao_conferida")], dois
assert dois[2]["depende_de"] == ["V1", "V2"]
assert base.validar({"status": "RESPONDE", "resposta": "depende do caso", "citacao": "T9"}, "percentual",
                    contexto) == "formato"                    # a decisão continua pela primeira regra
aprovou, det = v.avaliar({"status": "RESPONDE", "resposta": "depende do caso", "citacao": "T9"}, [], "percentual",
                         contexto, 0.4)
assert not aprovou and det["motivo"] == "formato" and len(det["violacoes"]) == 3
assert all(x["explicacao"] for x in det["violacoes"])
print("violações: 'sem formato' e 'citação inexistente' juntas; a V3, que depende das duas, fica 'não conferida'")

# 3. o diagnóstico: uma sugestão por violação, as que bloqueiam primeiro
diag = diagnostico.sugerir_violacoes(det["violacoes"])
assert [d["regra"] for d in diag] == ["V1", "V2", "V3"], diag
assert diag[0]["bloqueia"] == ["V3"] and diag[1]["bloqueia"] == ["V3"] and diag[2]["depende_de"] == ["V1", "V2"]
assert all(d["sugestao"] and d["causa"] for d in diag)
assert diagnostico.sugerir_violacoes([]) == []
print("diagnóstico: uma sugestão por violação, as que bloqueiam primeiro e a dependente por último")

# 4. as verificações de dados que falham: da montante para a jusante
falhas = [{"camada": "Gold", "nome": "reconciliação: silver = gold + quarentena", "ok": False},
          {"camada": "Landing", "nome": "o SHA-256 de cada original é o do manifesto", "ok": False},
          {"camada": "Silver", "nome": "os ids das unidades são únicos", "ok": False},
          {"camada": "Silver", "nome": "toda unidade segue o esquema único", "ok": True}]
ordem = diagnostico.priorizar_verificacoes(falhas)
assert [o["camada"] for o in ordem] == ["Landing", "Silver", "Gold"], ordem
assert ordem[0]["prioridade"] == 1 and all(o["diagnostico"]["sugestao"] for o in ordem)
print("verificações: as que falham vêm da Landing para a Gold, cada uma com a sugestão")
print("tudo ok")
