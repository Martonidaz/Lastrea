"""Configuração do sistema: variáveis de ambiente ou do arquivo lastrea/.env, com padrões iguais aos do
experimento congelado. Nenhum segredo fica no código: a chave da API só existe no .env, e só como hash.

Os nomes das variáveis começam por LASTREA_ (ex.: LASTREA_MODELO). Até 22/10/2026 começavam por PLATAFORMA_; um
.env antigo continua valendo, porque cada LASTREA_X procura também PLATAFORMA_X."""

import json
import os
from dataclasses import dataclass
from pathlib import Path

from lastrea import paths

# o nome do sistema (18/10): "Lastrea", de lastrear: cada resposta tem lastro na fonte
NOME = "Lastrea"
PASTA = paths.RAIZ  # a pasta do repositório (C:\Lastrea\lastrea): o .env e o data/ (23/11, doc 38)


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

    id: str  # o que o Open WebUI manda no campo "model"
    nome: str  # o que o usuário vê no seletor
    descricao: str
    recuperador: str | None = "hibrida"  # None: sem busca (o modelo sozinho, sem a base; 18/11)
    controles: tuple[str, ...] = ("validacao", "consistencia")
    livre: bool = False  # a Lastrea (automático) (21/11): não é do experimento (serving/answer/conversation.py)


# As três configurações do TCC que fazem sentido mostrar ao usuário, com os nomes do texto (no código do
# experimento: RAG+C+V = A3, RAG+V = G1, RAG = G0). Escolher dois "modelos" ao mesmo tempo no
# Open WebUI põe as respostas lado a lado: com e sem controle, na mesma pergunta.
VARIANTES = (
    Variante(
        "base-com-controles",
        "Base com controles (RAG+C+V)",
        "Os dois portões: busca híbrida, validação e consistência entre 5 amostras (~2 min na CPU).",
    ),
    Variante(
        "base-so-validacao",
        "Base só com validação (RAG+V)",
        "Só a validação: uma chamada ao modelo, bem mais rápida (~20 s na CPU).",
        controles=("validacao",),
    ),
    Variante(
        "base-sem-controles",
        "Base sem controle (RAG)",
        "Sem controle nenhum, para comparar na demonstração.",
        controles=(),
    ),
    # Depois do TCC (23/10): o controle do papel do valor (C3), a continuidade que a conclusão propõe, ligado entre
    # a validação e a consistência (ele não precisa das amostras). Experimental: as regras foram escritas olhando as
    # 106 perguntas do TCC, e o efeito de verdade só se mede num conjunto novo (lastrea/tests/test_value_role.py, academic/research/notebooks/06).
    # 13/11: o nome diz o que ela é, RAG+C+V mais o controle P (antes, "experimental"); o id não muda.
    Variante(
        "base-com-papel",
        "Base com controles e papel do valor (RAG+C+V+P)",
        "A RAG+C+V mais o papel do valor (P): confere se o valor responde ao que a pergunta pede. Fora do protocolo.",
        controles=("validacao", "papel", "consistencia"),
    ),
    # 18/11 (Fluxo 3D, etapa 1; a P5 do academic/docs/27): as duas configurações do TCC que faltavam no chat, para a banca ver
    # as cinco ao vivo. No fim da lista: a primeira é o padrão do /perguntar, e o lastrea/tests/test_queue.py usa a segunda.
    # O LLM puro é o B0 do experimento: só o modelo, com o PROMPT_SEM_BASE, sem busca nem portão
    # (servico/resposta/sem_base.py). A RAG+C é o A1: a base e só a consistência.
    Variante(
        "modelo-sozinho",
        "Modelo sozinho (LLM)",
        "Só o modelo, sem a base: responde com o que sabe, e nada liga a resposta a uma fonte. Serve para "
        "comparar (~8 s na CPU).",
        recuperador=None,
        controles=(),
    ),
    Variante(
        "base-so-consistencia",
        "Base só com consistência (RAG+C)",
        "A busca e a consistência entre 5 amostras, sem a validação (~2 min na CPU).",
        controles=("consistencia",),
    ),
    # A Lastrea (automático) (21/11, pedidos do Daniel): o modelo padrão do chat. Toda pergunta passa pelo caminho
    # completo do TCC (RAG+C+V); se a base não entregar, oferece os links das fontes (do assunto) ou a internet (fora
    # dele), que o painel liga e desliga (ADR-0019). As outras variantes são o modo manual, para comparar. NÃO é uma
    # configuração do experimento: fica fora do Fluxo do ato 1, da equivalência, da degradação da fila e das métricas.
    Variante(
        "lastrea-automatico",
        "Lastrea (automático)",
        "O caminho completo da Lastrea em toda pergunta (a busca, a validação e a consistência); se a base não "
        "tiver a resposta, oferece as fontes ou a internet. As outras variantes são o modo manual, para comparar.",
        livre=True,
    ),
)


@dataclass(frozen=True)
class Configuracao:
    codigo: Path  # a pasta experimento (o código congelado)
    dados: Path  # a pasta dados do experimento (o sistema só lê)
    banco: Path  # o SQLite das consultas feitas pelo sistema
    ollama: str  # endereço do Ollama
    modelo: str  # o LLM que responde
    embed: str  # o modelo de embeddings da busca densa
    so_cpu: bool  # como no experimento: nenhuma camada do modelo na GPU
    tau: float  # limiar da consistência
    m: int  # quantas amostras para a consistência
    k: int  # quantos trechos achados entram no contexto (mais as vizinhas)
    host: str  # onde a API escuta; 127.0.0.1 = só este computador
    porta: int
    chave_api_sha256: str  # o hash da chave que o Open WebUI usa; vazio = a API recusa tudo
    webui_db: Path  # o banco do chat (contas e senhas), para o painel e a redefinição de senha
    linhagem: Path  # a linhagem do experimento (lastrea/lineage), para o painel
    eventos: Path  # o log estruturado (uma linha JSON por consulta), ao lado do registro
    # os nomes a mais que a API aceita no cabeçalho Host (LASTREA_HOSTS, separados por vírgula): no Docker, "lastrea",
    # o nome pelo qual o chat a chama (doc 38, E6); vazio = só os de sempre (app.HOSTS)
    hosts: tuple[str, ...] = ()


def pasta_do_chat() -> Path:
    """Onde o chat guarda o ambiente Python e os dados (contas, conversas): fora do repositório, para o
    OneDrive não sincronizar gigabytes nem o banco com os hashes das senhas. No Windows,
    %LOCALAPPDATA%\\tcc-open-webui; em outros sistemas, ~/.local/share/tcc-open-webui."""
    local = os.environ.get("LOCALAPPDATA")
    return (Path(local) if local else Path.home() / ".local" / "share") / "tcc-open-webui"


def carregar() -> Configuracao:
    arquivo = ler_env(paths.ENV)
    ambiente = {**arquivo, **os.environ}  # o ambiente vence o arquivo

    def valor(nome: str, padrao=""):
        """LASTREA_<nome>, ou o nome antigo PLATAFORMA_<nome> (antes de 22/10/2026), ou o padrão."""
        return ambiente.get(f"LASTREA_{nome}", ambiente.get(f"PLATAFORMA_{nome}", padrao))

    codigo = Path(valor("CODIGO", paths.EXPERIMENTO))
    dados = Path(valor("DADOS", codigo / "dados"))
    tau_json = dados / "laboratorio" / "tau.json"  # o τ calibrado na validação e congelado
    tau_padrao = json.loads(tau_json.read_text(encoding="utf-8"))["tau"] if tau_json.exists() else 0.4
    banco = Path(valor("BANCO", paths.DADOS / "queries.sqlite"))
    return Configuracao(
        codigo=codigo,
        dados=dados,
        banco=banco,
        ollama=valor("OLLAMA", "http://localhost:11434"),
        modelo=valor("MODELO", "qwen2.5:3b"),
        embed=valor("EMBED", "bge-m3"),
        so_cpu=str(valor("SO_CPU", "true")).lower() != "false",
        tau=float(valor("TAU", tau_padrao)),
        m=int(valor("M", "5")),
        k=int(valor("K", "5")),
        host=valor("HOST", "127.0.0.1"),
        porta=int(valor("PORTA", "8000")),
        chave_api_sha256=valor("CHAVE_API_SHA256", ""),
        webui_db=Path(valor("WEBUI_DB", pasta_do_chat() / "dados" / "webui.db")),
        linhagem=Path(valor("LINHAGEM", paths.PACOTE / "lineage" / "lineage.json")),
        eventos=Path(valor("EVENTOS", banco.with_name("events.jsonl"))),
        hosts=tuple(h.strip() for h in valor("HOSTS", "").split(",") if h.strip()),
    )
