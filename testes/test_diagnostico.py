"""O catálogo de diagnóstico (TCC 18, seção 3.2 e Quadro 4): toda falha que a plataforma detecta tem uma sugestão, e
nenhuma entrada do catálogo fica órfã. Escrito antes de ligar o catálogo ao painel.

    python testes/test_diagnostico.py
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from plataforma import diagnostico  # noqa: E402

cat = diagnostico.catalogo()

# 1. cada motivo que a entrega grava (servico/resposta/responder.py e os portões) tem uma sugestão
motivos_do_codigo = {"nao_consta", "falha_tecnica", "consistencia"}
codigo_v = (RAIZ / "pesquisa" / "estudo1" / "base.py").read_text(encoding="utf-8")
for m in ("formato", "citacao_inexistente", "sem_ancoragem"):
    assert f'"{m}"' in codigo_v, f"o base.validar congelado não grava mais {m}"
    motivos_do_codigo.add(f"validacao:{m}")
codigo_validacao = (RAIZ / "plataforma" / "portoes" / "entrega" / "validacao.py").read_text(encoding="utf-8")
assert '"nao_conferida"' in codigo_validacao                # a V3 que depende de V1 ou V2 (TCC 20)
motivos_do_codigo.add("validacao:nao_conferida")
papel = (RAIZ / "plataforma" / "portoes" / "entrega" / "papel.py").read_text(encoding="utf-8")
motivos_do_codigo |= {f"papel:{m}" for m in re.findall(r'"motivo": "(\w+)"', papel)}
for m in sorted(motivos_do_codigo):
    s = diagnostico.sugerir_motivo(m)
    assert s and s["causa"] and s["sugestao"] and s["evidencia"], f"sem sugestão para o motivo {m}"
assert set(cat["motivos"]) == motivos_do_codigo, f"entradas órfãs: {set(cat['motivos']) - motivos_do_codigo}"

# 2. cada verificação de dados, quando falha, tem uma sugestão (as que passam não precisam)
from plataforma import governanca  # noqa: E402
from plataforma.camadas import ArmazenamentoLocal  # noqa: E402
from plataforma.configuracao import carregar  # noqa: E402

verificacoes = governanca.verificacoes(ArmazenamentoLocal(carregar().dados))
assert verificacoes and all(v["ok"] for v in verificacoes), "a base congelada tem de passar em todas"
for v in verificacoes:
    assert diagnostico.sugerir_verificacao(v) is None
    s = diagnostico.sugerir_verificacao({**v, "ok": False})
    assert s and s["onde"] == v["camada"] and s["sugestao"], f"sem sugestão para: {v['camada']} — {v['nome']}"

# 3. os alertas que a observabilidade emite têm sugestão
for titulo in ("fonte vencida: Regulamento do FGC", "fonte a revisar: Regras do Tesouro Direto",
               "'Não encontrei' em 75% das últimas consultas", "artefato lento: p90 de 300 s",
               "o modelo não responde", "o chat não responde", "verificação de dados falhou (Gold)"):
    assert diagnostico.sugerir_alerta({"titulo": titulo, "onde": "x"}), f"sem sugestão para o alerta: {titulo}"

print(f"diagnóstico: {len(cat['motivos'])} motivos da entrega, {len(verificacoes)} verificações das camadas e "
      f"{len(cat['alertas'])} alertas com causa, sugestão e evidência")
print("tudo ok")
