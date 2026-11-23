"""O painel lê a citação como a V2 (academic/docs/21, M5): o trecho citado que ele mostra na defesa é o mesmo que a regra V2
aceita. Antes, "[[T1]]" aparecia como citado (a V2 o barra) e "T²" derrubava a rota com erro 500."""
import os
import sys
from pathlib import Path
from lastrea import paths

RAIZ = paths.RAIZ                                           # a raiz do repositório (lastrea.paths, doc 38)
os.environ.setdefault("LASTREA_CODIGO", str(paths.EXPERIMENTO))
os.environ.setdefault("LASTREA_DADOS", str(paths.EXPERIMENTO / "dados"))
sys.dont_write_bytecode = True
from lastrea.frozen import base  # noqa: E402
from lastrea.admin_panel.routes import citado_pela_v2  # noqa: E402

contexto = [{"rotulo": f"T{k}", "id": f"X:{k}", "titulo": "", "texto": f"o limite é de 5 operações (trecho {k})"}
            for k in (1, 2, 3)]
casos = {"T2": "X:2", "[T2]": "X:2", " t3 ": "X:3", "[[T1]]": None, "T²": None, "T4": None, "T0": None, "": None}
for citacao, esperado in casos.items():
    painel = citado_pela_v2({"citacao": citacao}, contexto)
    assert (painel or {}).get("id") == esperado, (citacao, painel)
    v2 = base.validar({"status": "RESPONDE", "resposta": "5", "citacao": citacao}, "numero", contexto)
    assert v2 == (None if esperado else "citacao_inexistente"), (citacao, v2)   # V1 e V3 passam: só a V2 decide
print(f"as {len(casos)} formas de citação: o painel e a V2 concordam, e nenhuma derruba a rota")
print("tudo ok")
