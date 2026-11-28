"""O teste de fumaça (doc 38, E8): a p076 pela API inteira e a integridade, aqui no modo demonstração (sem o Ollama).

Toda semana, o workflow fumaca.yml roda o mesmo módulo com o qwen2.5:3b e o bge-m3 de verdade, na CPU do GitHub."""

import json

from lastrea import paths
from lastrea.operations import smoke


def test_a_p076_pela_api_inteira(tmp_path):
    r = smoke.executar(reproducao=True, trabalho=tmp_path)
    assert r["ok"], r
    assert r["pergunta"] == "p076" and r["variante"] == "base-com-controles"
    assert r["resposta"]["variante"] == "base-com-controles" and "entregou" in r["resposta"]
    assert r["integridade"]["base_py"]["ok"]  # o base.py carregado é o congelado
    assert r["segundos"] >= 0
    assert (tmp_path / "queries.sqlite").exists()  # o registro foi para a pasta de trabalho, não para data/


def test_nada_fica_no_ambiente(tmp_path, monkeypatch):
    monkeypatch.delenv("LASTREA_BANCO", raising=False)
    smoke.executar(reproducao=True, trabalho=tmp_path)
    import os

    assert "LASTREA_BANCO" not in os.environ


def test_o_gravado_para_comparar(tmp_path):
    """No modo execução, o relatório traz o que o experimento gravou para a mesma pergunta (para comparar, não para
    reprovar: o modelo na CPU de outra máquina pode amostrar diferente)."""
    r = smoke.executar(reproducao=True, trabalho=tmp_path)
    perguntas = (paths.EXPERIMENTO / "dados" / "laboratorio" / "perguntas.jsonl").read_text(encoding="utf-8")
    assert any(json.loads(linha)["id"] == "p076" for linha in perguntas.splitlines())
    assert "gravado" in r
