"""Configuração da plataforma: variáveis de ambiente ou do arquivo plataforma/.env, com padrões iguais aos do
experimento congelado. Nenhum segredo fica no código: a chave da API só existe no .env, e só como hash."""
import json
import os
from dataclasses import dataclass
from pathlib import Path

# o nome do sistema (18/10): "Lastrea", de lastrear: cada resposta tem lastro na fonte
NOME = "Lastrea"
PASTA = Path(__file__).resolve().parent          # TCC/plataforma
RAIZ = PASTA.parent                              # TCC


def ler_env(arquivo: Path) -> dict:
    """Lê um .env simples (uma CHAVE=valor por linha; # começa comentário), sem biblioteca externa."""
    valores = {}
    if arquivo.exists():
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                chave, valor = linha.split("=", 1)
                valores[chave.strip()] = valor.strip().strip('"').strip("'")
    return valores


@dataclass(frozen=True)
class Variante:
    """Uma configuração da base oferecida como "modelo" no seletor do chat: qual busca e quais controles usa."""
    id: str                 # o que o Open WebUI manda no campo "model"
    nome: str               # o que o usuário vê no seletor
    descricao: str
    recuperador: str = "hibrida"
    controles: tuple[str, ...] = ("validacao", "consistencia")


# As três configurações do TCC que fazem sentido mostrar ao usuário, com os nomes do texto (no código do
# experimento: RAG+C+V = A3, RAG+V = G1, RAG = G0). Escolher dois "modelos" ao mesmo tempo no
# Open WebUI põe as respostas lado a lado: com e sem controle, na mesma pergunta.
VARIANTES = (
    Variante("base-com-controles", "Base com controles (RAG+C+V)",
             "O artefato do TCC: busca híbrida, validação e consistência entre 5 amostras (~2 min na CPU)."),
    Variante("base-so-validacao", "Base só com validação (RAG+V)",
             "Só a validação: uma chamada ao modelo, bem mais rápida (~20 s na CPU).", controles=("validacao",)),
    Variante("base-sem-controles", "Base sem controle (RAG)",
             "Sem controle nenhum, para comparar na demonstração.", controles=()),
)


@dataclass(frozen=True)
class Configuracao:
    codigo: Path            # o codigo-base congelado
    dados: Path             # a pasta dados do experimento (a plataforma só lê)
    banco: Path             # o SQLite das consultas feitas pela plataforma
    ollama: str             # endereço do Ollama
    modelo: str             # o LLM que responde
    embed: str              # o modelo de embeddings da busca densa
    so_cpu: bool            # como no experimento: nenhuma camada do modelo na GPU
    tau: float              # limiar da consistência
    m: int                  # quantas amostras para a consistência
    k: int                  # quantos trechos achados entram no contexto (mais as vizinhas)
    host: str               # onde a API escuta; 127.0.0.1 = só este computador
    porta: int
    chave_api_sha256: str   # o hash da chave que o Open WebUI usa; vazio = a API recusa tudo


def carregar() -> Configuracao:
    env = {**ler_env(PASTA / ".env"), **os.environ}                 # o ambiente vence o arquivo
    codigo = Path(env.get("PLATAFORMA_CODIGO", RAIZ / "codigo-base"))
    dados = Path(env.get("PLATAFORMA_DADOS", codigo / "dados"))
    tau_json = dados / "laboratorio" / "tau.json"                   # o τ calibrado na validação e congelado
    tau_padrao = json.loads(tau_json.read_text(encoding="utf-8"))["tau"] if tau_json.exists() else 0.4
    return Configuracao(
        codigo=codigo,
        dados=dados,
        banco=Path(env.get("PLATAFORMA_BANCO", PASTA / "dados" / "consultas.sqlite")),
        ollama=env.get("PLATAFORMA_OLLAMA", "http://localhost:11434"),
        modelo=env.get("PLATAFORMA_MODELO", "qwen2.5:3b"),
        embed=env.get("PLATAFORMA_EMBED", "bge-m3"),
        so_cpu=env.get("PLATAFORMA_SO_CPU", "true").lower() != "false",
        tau=float(env.get("PLATAFORMA_TAU", tau_padrao)),
        m=int(env.get("PLATAFORMA_M", "5")),
        k=int(env.get("PLATAFORMA_K", "5")),
        host=env.get("PLATAFORMA_HOST", "127.0.0.1"),
        porta=int(env.get("PLATAFORMA_PORTA", "8000")),
        chave_api_sha256=env.get("PLATAFORMA_CHAVE_API_SHA256", ""),
    )
