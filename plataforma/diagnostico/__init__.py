"""O diagnóstico da Lastrea (TCC 18, seção 3.2 e Quadro 4; o ciclo de DataOps da Figura 3): para cada falha que a
plataforma detecta, a causa provável, a sugestão de correção e a evidência a olhar na linhagem.

O catálogo é um arquivo (catalogo.json), como a política de dados: muda-se editando, e o Git versiona. As funções
só leem e devolvem um dicionário {onde, causa, sugestao, evidencia}, ou None quando a falha não está no catálogo.
Sugerem, e não corrigem: quem corrige é o engenheiro, e a correção passa pelos mesmos portões.

Uma IA de diagnóstico, no futuro (seção 5 do TCC), entraria aqui como mais uma fonte de sugestões, e a saída dela
seria um dado não confiável: passaria por portões, como a V2 aplicada às evidências que citar."""
import json
from functools import lru_cache
from pathlib import Path

CATALOGO = Path(__file__).with_name("catalogo.json")


@lru_cache(maxsize=1)
def catalogo() -> dict:
    return json.loads(CATALOGO.read_text(encoding="utf-8"))


def sugerir_motivo(motivo: str | None) -> dict | None:
    """O motivo gravado no registro ("validacao:sem_ancoragem", "consistencia", "nao_consta"...)."""
    if not motivo:
        return None
    motivos = catalogo()["motivos"]
    return motivos.get(motivo) or motivos.get(motivo.split(":")[0])


def sugerir_verificacao(v: dict) -> dict | None:
    """Uma verificação de dados que falhou ({camada, nome, ok, detalhe}); a que passou não precisa de sugestão."""
    if v.get("ok"):
        return None
    for e in catalogo()["verificacoes"]:
        if e["camada"] == v.get("camada") and e["contem"] in v.get("nome", ""):
            return {"onde": e["camada"], **{k: e[k] for k in ("causa", "sugestao", "evidencia")}}
    return None


def sugerir_alerta(a: dict) -> dict | None:
    """Um alerta da observabilidade ({nivel, titulo, detalhe, onde})."""
    titulo = a.get("titulo", "")
    for e in catalogo()["alertas"]:
        if titulo.startswith(e["comeca"]) or e["comeca"] in titulo:
            return {"onde": a.get("onde"), **{k: e[k] for k in ("causa", "sugestao", "evidencia")}}
    return None
