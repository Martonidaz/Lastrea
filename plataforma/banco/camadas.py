"""A leitura das camadas do medalhão, atrás de uma interface pequena.

Hoje as camadas são pastas de arquivos (codigo-base/dados: bronze, silver, gold). O resto da plataforma não
abre arquivo nenhum: pede as unidades publicadas, os vetores, a quarentena e o manifesto a um objeto
"armazenamento". Para trocar as pastas por tabelas Delta no Unity Catalog do Databricks (depois da defesa),
basta outra classe com os mesmos cinco métodos, lendo `catalogo.esquema.unidades_gold` em vez de
`gold/unidades.jsonl`; o pipeline, a busca e os controles não mudam.

A conferência é pelo conteúdo, não pela data. O experimento confere pela data de cada arquivo (`exigir_atual`,
como o `make`), porque é ele que grava as camadas. A plataforma só lê dados congelados, que podem ter sido
copiados, sincronizados pelo OneDrive ou extraídos de um zip, e tudo isso muda as datas sem mudar um byte. Por
isso ela confere o que a publicação da gold gravou em `gold/indice.json`: o hash dos ids das unidades, quantas
são e a dimensão dos vetores."""
import json
from pathlib import Path

import numpy as np

from ..nucleo.congelado import base


class ArmazenamentoLocal:
    nome = "arquivos locais (bronze, silver e gold em pastas)"

    def __init__(self, dados: Path):
        self.dados = Path(dados)

    def unidades_publicadas(self) -> list[dict]:
        """As unidades da gold, na ordem publicada (a ordem importa: a vizinha de uma unidade é a seguinte)."""
        unidades = base.ler_jsonl(self.dados / "gold" / "unidades.jsonl")
        if base.sha12("\n".join(u["id"] for u in unidades)) != self.indice_info()["ids_sha"]:
            raise SystemExit("gold/unidades.jsonl não é o que a gold publicou (o hash dos ids não bate com "
                             "gold/indice.json): rode `python base.py gold` no codigo-base")
        return unidades

    def embeddings(self) -> np.ndarray:
        """Um vetor (norma 1) por unidade publicada, na mesma ordem."""
        arquivo, info = self.dados / "gold" / "embeddings.npy", self.indice_info()
        e = np.load(arquivo) if arquivo.exists() else None
        if e is None or e.shape != (info["unidades"], info["dimensao"]):
            raise SystemExit(f"{arquivo} ausente ou de outro tamanho que o publicado em gold/indice.json: "
                             "rode `python base.py gold` no codigo-base")
        return e

    def quarentena(self) -> list[dict]:
        """As unidades que o controle de qualidade da gold barrou, com o motivo."""
        return base.ler_jsonl(self.dados / "gold" / "quarentena.jsonl")

    def manifesto(self) -> list[dict]:
        """Cada ingestão da bronze: fonte, nome, URL, data de conferência e o hash do arquivo."""
        return base.ler_jsonl(self.dados / "bronze" / "manifesto.jsonl")

    def indice_info(self) -> dict:
        """O registro da publicação da gold: quantas unidades, o modelo de embeddings e o hash dos ids."""
        return json.loads((self.dados / "gold" / "indice.json").read_text(encoding="utf-8"))
