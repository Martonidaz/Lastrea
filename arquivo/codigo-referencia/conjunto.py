"""Divisão estratificada validação/teste com semente registrada e compromisso por hash."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

CAMPOS = ("id", "estrato", "pergunta", "resposta_referencia", "dispositivos_referencia",
          "trecho_literal", "recusa_esperada")


def validar_item(it: dict) -> None:
    faltando = [c for c in CAMPOS if c not in it]
    assert not faltando, f"{it.get('id')}: faltam {faltando}"
    assert it["estrato"] in ("A", "B", "C", "D"), f"{it['id']}: estrato inválido"
    assert it["recusa_esperada"] == (it["estrato"] in ("C", "D")), f"{it['id']}: recusa incoerente com o estrato"
    if it["estrato"] == "A":
        assert len(it["dispositivos_referencia"]) == 1, f"{it['id']}: estrato A tem 1 dispositivo"
    if it["estrato"] == "B":
        assert len(it["dispositivos_referencia"]) >= 2, f"{it['id']}: estrato B exige 2 ou mais"


def dividir(itens: list[dict], fracao_validacao: float, semente: int) -> tuple[list, list]:
    """Em CADA estrato, sorteia a fração de validação; o resto vai para teste."""
    rng = np.random.default_rng(semente)
    por_estrato = defaultdict(list)
    for it in sorted(itens, key=lambda x: x["id"]):          # ordem fixa antes de sortear
        por_estrato[it["estrato"]].append(it)
    validacao, teste = [], []
    for estrato in sorted(por_estrato):
        grupo = por_estrato[estrato]
        ordem = rng.permutation(len(grupo))
        n_val = round(len(grupo) * fracao_validacao)
        validacao += [grupo[k] for k in ordem[:n_val]]
        teste += [grupo[k] for k in ordem[n_val:]]
    return validacao, teste


def salvar_com_hash(itens: list[dict], caminho: Path) -> str:
    texto = "".join(json.dumps(it, ensure_ascii=False, sort_keys=True) + "\n" for it in itens)
    dados = texto.encode("utf-8")
    caminho.write_bytes(dados)                  # bytes idênticos em qualquer sistema (sem \r\n no Windows)
    return hashlib.sha256(dados).hexdigest()
