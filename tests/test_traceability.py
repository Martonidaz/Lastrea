"""A rastreabilidade do TCC 18 (seção 4.1): os números que o texto cita saem do traceability.py, que só lê a
linhagem congelada. Confere que o cálculo refeito agora é o gravado em traceability.json e que os números do
texto continuam os mesmos.

    python tests/test_traceability.py
"""
import json
import sys
from pathlib import Path
from lastrea import paths

RAIZ = paths.RAIZ                                           # a raiz do repositório (lastrea.paths, doc 38)
from lastrea.lineage import traceability as r  # noqa: E402

linhagem = json.loads(r.LINHAGEM.read_text(encoding="utf-8"))
resultados = json.loads(r.RESULTADOS.read_text(encoding="utf-8"))
agora = r.calcular(linhagem, resultados)
gravado = json.loads(r.SAIDA.read_text(encoding="utf-8"))

# 1. o arquivo gravado é o que o cálculo dá hoje (ninguém mexeu à mão)
for parte in ("cobertura", "localizacao", "deteccao", "erros"):
    assert agora[parte] == gravado[parte], f"traceability.json desatualizado em '{parte}': rode o traceability.py"

# 2. os números que o texto do TCC 18 cita (seção 4.1 e Figura 6)
c, loc, det = agora["cobertura"], agora["localizacao"], agora["deteccao"]
assert (c["perguntas"], c["perguntas_com_cadeia_completa"], c["chamadas"]) == (106, 106, 742)
assert (c["unidades"], c["unidades_ligadas_ao_sha_da_fonte"]) == (112, 112)
assert loc["erros_de_rag_no_teste"] == 24 and loc["por_etapa"].get("busca", 0) == 0
assert loc["por_etapa"] == {"leitura_do_modelo": 15, "decisao_de_responder_sem_base": 9}
assert det["por_portao"] == {"V1": 3, "V2": 1, "V3": 4, "C": 1, "nenhum": 15}
assert (det["barrados"], det["passaram"]) == (9, 15)
assert sorted(q["motivo"] for q in det["quarentena_da_gold"]) == ["curta", "revogada"]

# 3. o exemplo da Figura 4: a p076, barrada pela V3 e que a consistência teria entregado
p076 = next(e for e in agora["erros"] if e["id"] == "p076")
assert p076["portao"] == "V3" and p076["etapa"] == "leitura_do_modelo" and p076["s"] == 0.8

print("rastreabilidade: 106 de 106 perguntas e 742 chamadas com a cadeia completa; 24 erros localizados "
      "(15 na leitura, 9 sem base, 0 na busca); 9 barrados (V3 4, V1 3, V2 1, C 1)")
print("tudo ok")
