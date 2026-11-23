"""Os modelos de cada papel (22/11, decisão do Daniel): qual modelo do Ollama faz cada trabalho.

  responder   responde as consultas do chat. O padrão é o qwen2.5:3b, o que o experimento avaliou; com outro, cada
              consulta grava o nome dele (o registro guarda a execução) e fica fora do experimento;
  gerar       propõe as perguntas de um estudo novo (o estudo 3: o gemma2:9b, de outra família, que nunca respondeu);
  conferir    confere o gabarito às cegas, de uma terceira família (o estudo 3 e as 106 do estudo 1: o mistral:7b).

A escolha fica em data/modelos.json, ao lado do registro (fora do Git), e o engenheiro a troca no painel (Operação ›
Configuração); cada troca vai para a trilha de auditoria. Um nome de modelo do Ollama tem letras, números, ponto,
dois-pontos, hífen e sublinhado (e uma barra, no nome de quem publicou: "usuario/modelo"); nada mais passa."""

import dataclasses
import json
import re
from pathlib import Path

PADRAO = {"responder": "qwen2.5:3b", "gerar": "gemma2:9b", "conferir": "mistral:7b"}
CONHECIDOS = ("qwen2.5:3b", "llama3.1:8b", "gemma2:9b", "mistral:7b")
DO_EXPERIMENTO = PADRAO["responder"]
NOME_VALIDO = re.compile(r"[a-z0-9][a-z0-9._-]*(/[a-z0-9][a-z0-9._-]*)?(:[a-z0-9][a-z0-9._-]*)?")


def ARQUIVO(cfg) -> Path:  # noqa: N802 (o caminho do arquivo, ao lado do registro)
    return Path(cfg.banco).parent / "modelos.json"


def ler(arquivo: Path) -> dict:
    """Os três papéis: o gravado por cima do padrão (um arquivo ilegível vale como nenhum)."""
    try:
        gravado = json.loads(Path(arquivo).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        gravado = {}
    return {
        p: gravado.get(p) if isinstance(gravado.get(p), str) and NOME_VALIDO.fullmatch(gravado[p]) else m
        for p, m in PADRAO.items()
    }


def gravar(arquivo: Path, papel: str, modelo: str) -> dict:
    if papel not in PADRAO:
        raise ValueError(f"papel desconhecido: {papel!r} (só {', '.join(PADRAO)})")
    if not isinstance(modelo, str) or len(modelo) > 64 or not NOME_VALIDO.fullmatch(modelo):
        raise ValueError("o nome do modelo, como o Ollama o escreve: por exemplo, gemma2:9b")
    papeis = {**ler(arquivo), papel: modelo}
    Path(arquivo).parent.mkdir(parents=True, exist_ok=True)
    Path(arquivo).write_text(json.dumps(papeis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return papeis


def aplicar(cfg):
    """A configuração com o modelo que responde escolhido no painel (o resto, igual)."""
    modelo = ler(ARQUIVO(cfg))["responder"]
    return cfg if modelo == cfg.modelo else dataclasses.replace(cfg, modelo=modelo)
