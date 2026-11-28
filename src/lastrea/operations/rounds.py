"""As Rodadas (doc 38c): uma etapa de estudo começa por um botão no painel e termina sozinha, com 100% das chamadas.

Por que existe. Em 23/11, a rodada do Mistral caiu duas vezes: o Ollama fechou junto com a janela do start, e a etapa
seguiu contando como "conferidas" as chamadas que falharam. Aqui, cada rodada tem um supervisor próprio
(`python -m lastrea.operations.rounds rodar <n>`), aberto separado da API (sem janela, fora do grupo do Ctrl+C), que:
  1. segura o notebook acordado enquanto roda (no Windows, SetThreadExecutionState);
  2. garante o Ollama (se ninguém responde, liga um `ollama serve` próprio, também separado) e os modelos (baixa o
     que falta, pelo /api/pull);
  3. roda a etapa, gravando a saída em data/rodadas/<n>.log;
  4. se a saída disser que alguma chamada ficou para depois ("fica para a próxima execução", a marca do diário dos
     estudos), roda de novo, até 3 passadas: o diário faz cada passada pedir só o que falta.
O fim: código 0 e nada adiado -> terminada; ainda adiado depois de 3 passadas -> incompleta; código diferente de 0 sem
nada adiado -> falhou (um pré-requisito faltando: repetir não ajuda; a última linha da saída diz o quê).

Uma lista fechada (CATALOGO): o painel escolhe uma etapa pelo nome, e o comando vem daqui, nunca da tela. A
conferência humana e o selo do estudo 3 ficam no terminal: são o Daniel decidindo. Uma rodada por vez: o Ollama na
CPU atende uma geração por vez.
"""

import argparse
import contextlib
import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from lastrea import paths, rede

MARCA_ADIADA = "fica para a próxima execução"  # o que o diário dos estudos escreve quando uma chamada falha
PASSADAS = 3
ESTUDO3 = paths.ACADEMICO / "research" / "study3"
ESTADOS_FINAIS = ("terminada", "incompleta", "falhou", "cancelada")


class Ocupado(RuntimeError):
    """Já há uma rodada rodando."""


@dataclass(frozen=True)
class Etapa:
    id: str
    rotulo: str
    descricao: str
    argumentos: tuple[str, ...]  # depois do Python: um script a partir da raiz, ou "-m", "lastrea...."
    progresso: Callable[[], tuple[int, int | None]] = field(default=lambda: (0, None), compare=False)
    modelos: tuple[str, ...] = ()  # os modelos que a etapa usa, além do papel
    papel: str | None = None  # o papel do modelo (Operação › Configuração) que a etapa usa

    def modelos_necessarios(self) -> list[str]:
        modelos = list(self.modelos)
        if self.papel:
            from lastrea.configuration import carregar
            from lastrea.serving.models import roles

            modelos.insert(0, roles.ler(roles.ARQUIVO(carregar()))[self.papel])
        return modelos


# ---------------------------------------------------------------- o progresso de cada etapa (lido dos arquivos)
def _linhas(arquivo: Path) -> int:
    if not arquivo.exists():
        return 0
    return sum(1 for linha in arquivo.read_text(encoding="utf-8").splitlines() if linha.strip())


def _pasta_estudo3() -> Path:
    return Path(os.environ.get("LASTREA_ESTUDO3_PASTA") or ESTUDO3)


def _slug(modelo: str) -> str:
    """'mistral:7b' -> 'mistral-7b', como o estudo3.py nomeia o arquivo de cada conferente."""
    import re

    return re.sub(r"[^a-z0-9.]+", "-", modelo.lower()).strip("-")


def _estrato_a(arquivo: Path) -> int | None:
    if not arquivo.exists():
        return None
    return sum(
        1
        for linha in arquivo.read_text(encoding="utf-8").splitlines()
        if linha.strip() and json.loads(linha).get("estrato") == "A"
    )


def _progresso_segundo(rotulo: str, perguntas: Callable[[], Path]) -> Callable[[], tuple[int, int | None]]:
    def contar():
        modelo = CATALOGO[f"{'estudo1' if rotulo == 'estudo1' else 'estudo3'}_segundo"].modelos_necessarios()[0]
        feitas = max(
            0, _linhas(_pasta_estudo3() / f"segundo_{rotulo}_{_slug(modelo)}.diario.jsonl") - 1
        )  # 1ª: o cabeçalho
        return feitas, _estrato_a(perguntas())

    return contar


def _progresso_gerar() -> tuple[int, int | None]:
    return max(0, _linhas(_pasta_estudo3() / "gerar.diario.jsonl") - 1), None


def _progresso_responder() -> tuple[int, int | None]:
    seladas = _pasta_estudo3() / "perguntas.jsonl"
    return _linhas(_pasta_estudo3() / "respostas.jsonl"), (_linhas(seladas) or None)


def _perguntas_estudo3() -> Path:
    pasta = _pasta_estudo3()
    return pasta / "perguntas.jsonl" if (pasta / "perguntas.jsonl").exists() else pasta / "filtradas.jsonl"


ESTUDO3_PY = "academic/research/study3/estudo3.py"
AVALIAR3_PY = "academic/research/study3/avaliar3.py"
CATALOGO: dict[str, Etapa] = {
    e.id: e
    for e in (
        Etapa(
            "estudo1_segundo",
            "Estudo 1: o 2º conferente",
            "O modelo do papel conferir lê cada pergunta do estrato A e o trecho original e responde às cegas; no fim, "
            "sai quantas respostas dele concordam com a resposta certa de cada pergunta.",
            (ESTUDO3_PY, "segundo", "--estudo1"),
            _progresso_segundo("estudo1", lambda: paths.EXPERIMENTO / "dados" / "laboratorio" / "perguntas.jsonl"),
            papel="conferir",
        ),
        Etapa(
            "estudo3_gerar",
            "Estudo 3: gerar as perguntas",
            "O modelo do papel gerar propõe as perguntas novas a partir dos trechos da base.",
            (ESTUDO3_PY, "gerar"),
            _progresso_gerar,
            papel="gerar",
        ),
        Etapa(
            "estudo3_parafrases",
            "Estudo 3: tirar as paráfrases",
            "Tira as candidatas parecidas demais com as do estudo 1 e do estudo 2 (embeddings do bge-m3).",
            (ESTUDO3_PY, "parafrases"),
            modelos=("bge-m3",),
        ),
        Etapa(
            "estudo3_segundo",
            "Estudo 3: o 2º conferente",
            "Depois da sua conferência: o modelo do papel conferir responde às cegas as perguntas do estrato A.",
            (ESTUDO3_PY, "segundo"),
            _progresso_segundo("estudo3", _perguntas_estudo3),
            papel="conferir",
        ),
        Etapa(
            "estudo3_responder",
            "Estudo 3: a rodada única",
            "Depois do selo: a Lastrea responde as perguntas seladas com o modelo do estudo 1.",
            (AVALIAR3_PY, "responder"),
            _progresso_responder,
            modelos=("qwen2.5:3b", "bge-m3"),
        ),
        Etapa(
            "estudo3_avaliar",
            "Estudo 3: avaliar",
            "Julga as respostas e testa as hipóteses (H3 e H2), sem chamar modelo.",
            (AVALIAR3_PY, "avaliar"),
        ),
        Etapa(
            "recaptura",
            "Recapturar as fontes",
            "Baixa as fontes de novo e compara o SHA-256; o que mudou vai para a quarentena.",
            ("-m", "lastrea.layers.recapture.recapture"),
        ),
        Etapa(
            "selic",
            "Atualizar a Selic",
            "Busca na API do Banco Central os valores novos da Meta Selic.",
            ("-m", "lastrea.domain.brokerage.selic.selic", "atualizar"),
        ),
    )
}


# ---------------------------------------------------------------- o registro das rodadas (SQLite)
class Banco:
    def __init__(self, arquivo: Path | None = None):
        self.arquivo = Path(arquivo or os.environ.get("LASTREA_RODADAS_BANCO") or paths.DADOS / "rodadas.sqlite")
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        with self._con() as con:
            con.execute(
                "CREATE TABLE IF NOT EXISTS rodadas (n INTEGER PRIMARY KEY, etapa TEXT, quem TEXT, estado TEXT,"
                " passada INTEGER, codigo INTEGER, pid INTEGER, inicio TEXT, fim TEXT, log TEXT, mensagem TEXT,"
                " argumentos TEXT, modelos TEXT)"
            )

    def _con(self):
        con = sqlite3.connect(self.arquivo, timeout=30)
        con.row_factory = sqlite3.Row
        return con

    def criar(self, etapa: str, quem: str, definicao: Etapa) -> int:
        """Anota uma rodada nova com o comando e os modelos que a etapa tem AGORA: o supervisor roda o que está aqui."""
        with self._con() as con:
            n = con.execute(
                "INSERT INTO rodadas (etapa, quem, estado, passada, argumentos, modelos) VALUES (?, ?, 'na_fila', 0, ?, ?)",
                (etapa, quem, json.dumps(definicao.argumentos), json.dumps(definicao.modelos_necessarios())),
            ).lastrowid
            log = self.arquivo.parent / "rodadas" / f"{n}.log"
            con.execute("UPDATE rodadas SET log = ? WHERE n = ?", (str(log), n))
        return n

    def ler(self, n: int) -> dict:
        with self._con() as con:
            linha = con.execute("SELECT * FROM rodadas WHERE n = ?", (n,)).fetchone()
        if linha is None:
            raise KeyError(n)
        d = dict(linha)
        d["argumentos"], d["modelos"] = json.loads(d["argumentos"]), json.loads(d["modelos"])
        return d

    def atualizar(self, n: int, **campos) -> None:
        with self._con() as con:
            con.execute(
                f"UPDATE rodadas SET {', '.join(f'{c} = ?' for c in campos)} WHERE n = ?", (*campos.values(), n)
            )

    def rodando(self) -> dict | None:
        with self._con() as con:
            linha = con.execute(
                "SELECT n FROM rodadas WHERE estado IN ('na_fila', 'rodando') ORDER BY n DESC"
            ).fetchone()
        return self.ler(linha["n"]) if linha else None

    def ultima(self, etapa: str) -> dict | None:
        with self._con() as con:
            linha = con.execute("SELECT n FROM rodadas WHERE etapa = ? ORDER BY n DESC", (etapa,)).fetchone()
        return self.ler(linha["n"]) if linha else None


def agora() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


# ---------------------------------------------------------------- o Ollama e os modelos
def ollama_no_ar(url: str, segundos: float = 2) -> bool:
    if not rede.atende(url):  # ninguém na porta: não, em 0,5 s (lastrea/rede.py)
        return False
    try:
        with urllib.request.urlopen(f"{url}/api/version", timeout=segundos):
            return True
    except (OSError, urllib.error.URLError):
        return False


def garantir_ollama(url: str, programa=("ollama", "serve"), espera: int = 180, log=None) -> str:
    """O Ollama responde? Se não, liga um, separado (não morre com nenhuma janela), e espera."""
    if ollama_no_ar(url):
        return "o Ollama já estava no ar"
    from lastrea.operations.services import separado

    registro = paths.DADOS / "ollama.log"
    registro.parent.mkdir(parents=True, exist_ok=True)
    with registro.open("a", encoding="utf-8") as saida:
        subprocess.Popen(list(programa), stdin=subprocess.DEVNULL, stdout=saida, stderr=subprocess.STDOUT, **separado())
    limite = time.time() + espera
    while time.time() < limite:
        if ollama_no_ar(url):
            return "o Ollama não respondia: liguei um (separado, não fecha com nenhuma janela)"
        time.sleep(0.5)
    raise RuntimeError(f"o Ollama não respondeu em {espera} s depois de ligado: veja o fim do data/ollama.log")


def instalados(url: str) -> set[str]:
    with urllib.request.urlopen(f"{url}/api/tags", timeout=30) as r:
        return {m["name"] for m in json.loads(r.read())["models"]}


def garantir_modelos(url: str, modelos: list[str]) -> list[str]:
    """Baixa (pelo /api/pull) os modelos que faltam; devolve os baixados."""
    tem = instalados(url)
    faltam = [m for m in modelos if m not in tem and f"{m}:latest" not in tem]
    for modelo in faltam:
        pedido = urllib.request.Request(
            f"{url}/api/pull",
            json.dumps({"model": modelo, "stream": False}).encode(),
            {"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(pedido, timeout=3 * 3600) as r:
            r.read()
    return faltam


@contextlib.contextmanager
def acordado():
    """No Windows, o notebook não suspende enquanto a rodada roda (ES_CONTINUOUS | ES_SYSTEM_REQUIRED); no fim, volta."""
    if os.name != "nt":
        yield
        return
    import ctypes

    kernel = ctypes.windll.kernel32
    kernel.SetThreadExecutionState(0x80000000 | 0x00000001)
    try:
        yield
    finally:
        kernel.SetThreadExecutionState(0x80000000)


# ---------------------------------------------------------------- o supervisor
def executar(
    n: int,
    banco: Banco,
    catalogo: dict[str, Etapa] = CATALOGO,
    ollama: str | None = None,
    programa_ollama=("ollama", "serve"),
    espera_ollama: int = 180,
    passadas: int = PASSADAS,
) -> dict:
    """Roda a rodada `n` até o fim (no processo do supervisor). Devolve o registro final."""
    rodada = banco.ler(n)
    if ollama is None:
        from lastrea.configuration import carregar

        ollama = carregar().ollama.replace("localhost", "127.0.0.1")
    log = Path(rodada["log"])
    log.parent.mkdir(parents=True, exist_ok=True)
    banco.atualizar(n, estado="rodando", pid=os.getpid(), inicio=agora())

    def anotar(texto: str) -> None:
        with log.open("a", encoding="utf-8") as f:
            f.write(f"[{agora()}] {texto}\n")

    usa_ollama = bool(rodada["modelos"])
    estado, codigo, mensagem, passada = "incompleta", None, "", 0
    with acordado():
        for passada in range(1, passadas + 1):
            banco.atualizar(n, passada=passada)
            rotulo = catalogo[rodada["etapa"]].rotulo if rodada["etapa"] in catalogo else rodada["etapa"]
            anotar(f"passada {passada} de {passadas}: {rotulo}")
            try:
                if usa_ollama:
                    anotar(garantir_ollama(ollama, programa_ollama, espera_ollama))
                    baixados = garantir_modelos(ollama, rodada["modelos"])
                    if baixados:
                        anotar(f"baixei os modelos que faltavam: {', '.join(baixados)}")
            except (RuntimeError, OSError) as erro:
                estado, mensagem = "falhou", f"o Ollama: {erro}"
                anotar(mensagem)
                break
            with log.open("a", encoding="utf-8") as saida:
                processo = subprocess.Popen(
                    [sys.executable, "-u", *rodada["argumentos"]],
                    cwd=paths.RAIZ,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                )
                adiadas, ultima = 0, ""
                for linha in processo.stdout:
                    saida.write(linha)
                    saida.flush()
                    adiadas += MARCA_ADIADA in linha
                    ultima = linha.strip() or ultima
                codigo = processo.wait()
            banco.atualizar(n, codigo=codigo)
            if adiadas:
                mensagem = f"{adiadas} chamada(s) adiada(s) na passada {passada}"
                anotar(mensagem + (": de novo, só o que falta" if passada < passadas else ""))
                continue
            if codigo == 0:
                estado, mensagem = "terminada", ultima
            else:
                estado, mensagem = "falhou", ultima or f"saiu com o código {codigo}"
            break
    anotar(f"fim: {estado}" + (f" ({mensagem})" if mensagem else ""))
    banco.atualizar(n, estado=estado, mensagem=mensagem, fim=agora(), pid=None)
    return banco.ler(n)


# ---------------------------------------------------------------- o que o painel chama
def iniciar(etapa: str, quem: str, banco: Banco | None = None, catalogo: dict[str, Etapa] = CATALOGO) -> int:
    """Anota e abre o supervisor, separado da API. Recusa se já houver uma rodada (Ocupado)."""
    banco = banco or Banco()
    if etapa not in catalogo:
        raise KeyError(etapa)
    if atual := banco.rodando():
        raise Ocupado(
            f"já há uma rodada: {catalogo.get(atual['etapa'], CATALOGO.get(atual['etapa'])).rotulo} (nº {atual['n']})"
        )
    n = banco.criar(etapa, quem, catalogo[etapa])
    from lastrea.operations.services import separado

    subprocess.Popen(
        [sys.executable, "-m", "lastrea.operations.rounds", "rodar", str(n), "--banco", str(banco.arquivo)],
        cwd=paths.RAIZ,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        **separado(),
    )
    return n


def cancelar(n: int, banco: Banco | None = None) -> dict:
    """Encerra o supervisor e o que ele abriu (a etapa; o Ollama, não: ele é separado e serve a próxima)."""
    banco = banco or Banco()
    rodada = banco.ler(n)
    if rodada["estado"] in ESTADOS_FINAIS:
        return rodada
    if rodada["pid"]:
        import psutil

        with contextlib.suppress(psutil.NoSuchProcess):
            supervisor = psutil.Process(rodada["pid"])
            for filho in supervisor.children(recursive=True):
                with contextlib.suppress(psutil.NoSuchProcess):
                    filho.kill()
            supervisor.kill()
    banco.atualizar(n, estado="cancelada", fim=agora(), pid=None, mensagem="cancelada pelo painel")
    return banco.ler(n)


def situacao(banco: Banco | None = None, catalogo: dict[str, Etapa] = CATALOGO, linhas_do_log: int = 30) -> list[dict]:
    """Cada etapa com o progresso (lido dos arquivos dela) e a última rodada, com o fim do registro."""
    banco = banco or Banco()
    saida = []
    for etapa in catalogo.values():
        try:
            feitas, total = etapa.progresso()
        except Exception:  # um arquivo pela metade não derruba o painel
            feitas, total = 0, None
        ultima = banco.ultima(etapa.id)
        if ultima:
            log = Path(ultima["log"])
            texto = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []
            ultima = {k: ultima[k] for k in ("n", "estado", "passada", "codigo", "inicio", "fim", "mensagem", "quem")}
            ultima["log_fim"] = texto[-linhas_do_log:]
        saida.append(
            {
                "id": etapa.id,
                "rotulo": etapa.rotulo,
                "descricao": etapa.descricao,
                "feitas": feitas,
                "total": total,
                "ultima": ultima,
            }
        )
    return saida


def main() -> None:
    p = argparse.ArgumentParser(description="o supervisor de uma rodada (aberto pelo painel)")
    sub = p.add_subparsers(dest="acao", required=True)
    r = sub.add_parser("rodar")
    r.add_argument("n", type=int)
    r.add_argument("--banco", type=Path)
    a = p.parse_args()
    executar(a.n, Banco(a.banco))


if __name__ == "__main__":
    main()
