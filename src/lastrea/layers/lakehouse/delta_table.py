"""Ler uma tabela Delta local como Arrow, sem o sistema de arquivos do deltalake.

Por que existe. O `DeltaTable.to_pyarrow_table()` e o `to_pyarrow_dataset()` leem os Parquet por um sistema de
arquivos escrito em Rust e exposto ao Arrow como objeto Python. As threads de leitura do Arrow chamam esse objeto, e,
no fim do processo, o Python pode estar desligando enquanto uma delas ainda espera por ele: o processo termina o
script e fica parado para sempre (visto em 27/10, com deltalake 1.1 a 1.6 e pyarrow 21 a 26, de forma intermitente).

A saída: o deltalake só diz QUAIS arquivos formam a versão pedida (`file_uris`, o que o registro de transações
`_delta_log` manda ler), e quem lê os Parquet é o próprio pyarrow, com o sistema de arquivos local dele. O resultado é
o mesmo (a versão é a do registro), sem o objeto Python no meio. Serve para as nossas tabelas: locais, sem partição,
sem deletion vectors e sem mapeamento de colunas (o delta-rs que as grava não liga nada disso por padrão).
"""

from pathlib import Path

import pyarrow as pa
import pyarrow.dataset as pds
from deltalake import DeltaTable


def abrir(caminho: Path | str, versao: int | None = None) -> DeltaTable:
    """A tabela na versão pedida (ou na última)."""
    return DeltaTable(str(caminho), version=versao) if versao is not None else DeltaTable(str(caminho))


def dataset(caminho: Path | str, versao: int | None = None) -> pds.Dataset:
    """Os Parquet da versão, como dataset do Arrow (lido sob demanda, por exemplo pelo DuckDB)."""
    dt = abrir(caminho, versao)
    esquema = pa.schema(dt.schema().to_arrow())
    return pds.dataset(dt.file_uris(), schema=esquema, format="parquet")


def ler(caminho: Path | str, versao: int | None = None, colunas: list[str] | None = None) -> pa.Table:
    """A versão inteira (ou só as colunas pedidas) na memória."""
    return dataset(caminho, versao).to_table(columns=colunas)
