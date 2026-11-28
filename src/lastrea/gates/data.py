"""Os portões de qualidade das camadas de dados (TCC 18, seção 3.2 e Quadro 4): Landing, Bronze, Silver, Gold e o
registro de consultas. Cada verificação é um portão determinístico: uma regra fixa sobre os arquivos que estão
sendo servidos, como os "testes unitários de dados" de Schelter et al. (2018).

    python -m lastrea.governance verificar      roda todas, camada por camada (código 1 se alguma falhar)

Até 05/11/2026 estas funções moravam em sistema/governanca.py; a governança continua a reexportá-las
(`governanca.verificacoes`), para o painel, os alertas e os testes não mudarem. Só leem: nada aqui grava."""

import hashlib
from collections import Counter
from pathlib import Path

import numpy as np

from lastrea.frozen import base


# ----------------------------------------------------------------------------- as verificações de dados por camada
def _sha256(arquivo: Path) -> str:
    h = hashlib.sha256()
    with open(arquivo, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def verificacoes(armazenamento, registro=None) -> list[dict]:
    """Cada verificação: {camada, nome, ok, detalhe}. Só leitura.

    Um dado corrompido (um arquivo cortado, ilegível ou apagado) é exatamente o que estas verificações existem para
    relatar: por isso nenhuma delas levanta erro. Se um arquivo nem abre, a verificação dele sai com ok=False e o
    erro no detalhe, e as que dependem dele também (doc 21, A9). A gold é lida aqui sem a trava do `camadas.py`
    (que para o programa quando o hash dos ids não bate), e o hash vira uma verificação a mais."""
    resultado = []

    def conferir(camada: str, nome: str, ok: bool, detalhe: str) -> None:
        resultado.append({"camada": camada, "nome": nome, "ok": bool(ok), "detalhe": detalhe})

    def tentar(camada: str, nome: str, passo):
        """Roda `passo`; se o dado nem abrir, registra a falha e devolve None (quem depende dele também falha)."""
        try:
            return passo()
        except (Exception, SystemExit) as erro:  # SystemExit: as travas do código congelado
            conferir(camada, nome, False, f"não deu para ler: {type(erro).__name__}: {erro}"[:400])
            return None

    dados = Path(armazenamento.dados)
    manifesto = tentar(
        "Bronze", "o manifesto da bronze abre", lambda: {e["fonte"]: e for e in armazenamento.manifesto()}
    )

    # Landing: cada original é o que a bronze registrou (a prova de qual versão foi processada)
    if manifesto is not None:
        errados = []
        for _, e in sorted(manifesto.items()):
            arquivo = dados / "landing" / e["arquivo"]
            if not arquivo.exists() or _sha256(arquivo) != e["sha256"]:
                errados.append(e["arquivo"])
        conferir(
            "Landing",
            "o SHA-256 de cada original é o do manifesto",
            not errados,
            f"{len(manifesto)} arquivos conferidos" if not errados else "diferente ou ausente: " + ", ".join(errados),
        )

        # Bronze: o manifesto está completo (sem isso, não há proveniência)
        campos = ("fonte", "nome", "url", "arquivo", "sha256", "vigencia_conferida_em", "extrator")
        incompletos = [f for f, e in manifesto.items() if any(not e.get(c) for c in campos)]
        conferir(
            "Bronze",
            "o manifesto tem fonte, URL, hash, vigência e extrator de cada ingestão",
            not incompletos,
            f"{len(manifesto)} fontes completas" if not incompletos else "incompletas: " + ", ".join(incompletos),
        )

    # Silver: esquema único, ids únicos, e cada unidade aponta para a versão da fonte que está no manifesto
    silver = tentar("Silver", "a silver abre", lambda: base.ler_jsonl(dados / "silver" / "unidades.jsonl"))
    ids = None
    if silver is not None:
        obrigatorios = ("id", "fonte", "nome_fonte", "secao", "titulo", "texto", "ordem", "vigencia", "_fonte_sha256")
        fora = [u.get("id", "?") for u in silver if any(c not in u for c in obrigatorios)]
        conferir(
            "Silver",
            "toda unidade segue o esquema único",
            not fora,
            f"{len(silver)} unidades com os {len(obrigatorios)} campos" if not fora else f"fora do esquema: {fora[:5]}",
        )
        ids = [u.get("id") for u in silver]
        repetidos = sorted({i for i in ids if ids.count(i) > 1}, key=str)
        conferir(
            "Silver",
            "os ids das unidades são únicos",
            not repetidos,
            f"{len(ids)} ids distintos" if not repetidos else f"repetidos: {repetidos[:5]}",
        )
        if manifesto is not None:
            orfas = [
                u.get("id") for u in silver if manifesto.get(u.get("fonte"), {}).get("sha256") != u.get("_fonte_sha256")
            ]
            conferir(
                "Silver",
                "cada unidade veio da versão da fonte que está no manifesto (proveniência)",
                not orfas,
                "todas apontam para o SHA-256 registrado" if not orfas else f"de outra versão: {orfas[:5]}",
            )

    # Gold: o que a publicação gravou (indice.json), a reconciliação e os vetores
    info = tentar("Gold", "o registro da publicação (gold/indice.json) abre", armazenamento.indice_info)
    gold = tentar("Gold", "a gold publicada abre", lambda: base.ler_jsonl(dados / "gold" / "unidades.jsonl"))
    quarentena = tentar("Gold", "a quarentena abre", armazenamento.quarentena)
    ids_gold = None
    if gold is not None:
        ids_gold = {u.get("id") for u in gold}
        if info is not None:
            atual = base.sha12("\n".join(str(u.get("id")) for u in gold))
            conferir(
                "Gold",
                "o hash dos ids da gold é o que a publicação gravou",
                atual == info.get("ids_sha"),
                f"{len(gold)} unidades; hash {atual}"
                + ("" if atual == info.get("ids_sha") else f", e a publicação gravou {info.get('ids_sha')}"),
            )
    if gold is not None and quarentena is not None and ids is not None:
        ids_quar = {u.get("id") for u in quarentena}
        conferir(
            "Gold",
            "reconciliação: silver = gold + quarentena, sem sobra nem falta",
            set(ids) == ids_gold | ids_quar and not ids_gold & ids_quar,
            f"{len(silver)} = {len(gold)} + {len(quarentena)}",
        )
    if quarentena is not None:
        sem_motivo = [u.get("id") for u in quarentena if not u.get("motivo")]
        conferir(
            "Gold",
            "toda unidade retida tem o motivo",
            not sem_motivo,
            # o resumo legível (as unidades, uma a uma, estão em Dados › Camadas): "2 retidas, todas com o motivo: 1 curta, 1 revogada"
            (
                f"{len(quarentena)} retidas, todas com o motivo: "
                + ", ".join(
                    f"{n} {m.replace('_', ' ')}" for m, n in sorted(Counter(u["motivo"] for u in quarentena).items())
                )
            )
            if not sem_motivo
            else f"sem motivo: {sem_motivo}",
        )
    vetores = tentar(
        "Gold", "um vetor de norma 1 por unidade publicada", lambda: np.load(dados / "gold" / "embeddings.npy")
    )
    if vetores is not None and info is not None:
        normas = np.linalg.norm(vetores, axis=1) if vetores.ndim == 2 and len(vetores) else np.array([0.0])
        conferir(
            "Gold",
            "um vetor de norma 1 por unidade publicada",
            vetores.shape == (info.get("unidades"), info.get("dimensao")) and bool(np.allclose(normas, 1, atol=1e-3)),
            f"{' × '.join(map(str, vetores.shape))}; normas de {normas.min():.4f} a {normas.max():.4f}",
        )

    # Registro (o consumo): toda citação entregue aponta para uma unidade publicada
    if registro is not None:
        citadas = tentar(
            "Registro",
            "o registro de consultas abre",
            lambda: [r for r in registro.ultimas(100000) if r.get("citacao")],
        )
        if citadas is not None:
            if ids_gold is None:
                conferir(
                    "Registro",
                    "integridade referencial: toda citação entregue aponta para uma unidade publicada",
                    False,
                    "não deu para conferir: a gold não abriu",
                )
            else:
                quebradas = sorted({r["citacao"] for r in citadas if r["citacao"] not in ids_gold})
                conferir(
                    "Registro",
                    "integridade referencial: toda citação entregue aponta para uma unidade publicada",
                    not quebradas,
                    f"{len(citadas)} citações conferidas" if not quebradas else f"sem unidade: {quebradas[:5]}",
                )
    return resultado
