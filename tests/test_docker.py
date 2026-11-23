"""O Docker da Lastrea (doc 38, E6): o compose.yaml, o Dockerfile e o `python -m lastrea docker`, sem precisar do Docker.

O que se confere aqui é o contrato: as regras que o Docker tem de seguir para ser a mesma Lastrea do `python -m lastrea`
(o mesmo comando da API, o mesmo chat, os mesmos modelos) e para não abrir nada para fora deste computador. Subir os
contêineres de verdade é o job "docker" do GitHub Actions (qualidade.yml) e, com os modelos, o ensaio no notebook.
"""

import json
import re
import sys

import pytest
import yaml

from lastrea import paths
from lastrea.chat import open_webui
from lastrea.operations import common as comum
from lastrea.operations import docker

COMPOSE = yaml.safe_load((paths.RAIZ / "compose.yaml").read_text(encoding="utf-8"))
SERVICOS = COMPOSE["services"]
DOCKERFILE = (paths.RAIZ / "Dockerfile").read_text(encoding="utf-8")


# ------------------------------------------------------------------------------------------ o compose.yaml
def test_os_servicos():
    assert set(SERVICOS) == {"ollama", "modelos", "lastrea", "chat"}


def test_nada_aberto_para_fora():
    """Toda porta publicada só neste computador (127.0.0.1), como a API e o chat sem Docker; o Ollama não publica nada."""
    for nome, s in SERVICOS.items():
        for porta in s.get("ports", []):
            assert str(porta).startswith("127.0.0.1:"), (nome, porta)
    assert "ports" not in SERVICOS["modelos"]
    assert SERVICOS["ollama"]["ports"] == ["127.0.0.1:8000:8000"]  # a porta da API, que mora na rede do ollama
    assert SERVICOS["chat"]["ports"] == ["127.0.0.1:3000:8080"]


def test_imagens_com_versao_fixa():
    for nome, s in SERVICOS.items():
        if "image" in s:
            imagem = s["image"]
            assert re.fullmatch(r"[\w./-]+:[\w.-]+", imagem) and not imagem.endswith(":latest"), (nome, imagem)
    assert SERVICOS["chat"]["image"] == f"ghcr.io/open-webui/open-webui:v{open_webui.VERSAO}"  # a versão testada
    assert SERVICOS["modelos"]["image"] == SERVICOS["ollama"]["image"]
    assert re.search(r"^FROM python:3\.13\.\d+-slim\b", DOCKERFILE, re.M), "o Python da imagem com versão fixa"


def test_o_ollama_em_localhost_para_o_codigo_congelado():
    """O base.py congelado chama http://localhost:11434: a Lastrea (e as Rodadas, que ela dispara) mora na rede do
    contêiner do Ollama, onde localhost é o Ollama."""
    assert SERVICOS["lastrea"]["network_mode"] == "service:ollama"
    assert SERVICOS["modelos"]["network_mode"] == "service:ollama"
    assert "lastrea" in SERVICOS["ollama"]["networks"]["default"]["aliases"]


def test_o_mesmo_comando_do_python_m_lastrea():
    from lastrea import start

    assert SERVICOS["lastrea"]["command"] == ["python", "-m", "lastrea.api", "--reproducao", "--servicos"]
    assert start.API[0] == sys.executable and start.API[1:] == SERVICOS["lastrea"]["command"][1:]


def test_saude_e_reinicio():
    for nome in ("ollama", "lastrea", "chat"):
        assert "healthcheck" in SERVICOS[nome], nome
        assert SERVICOS[nome]["restart"] == "unless-stopped", nome
    assert SERVICOS["modelos"]["restart"] == "no"  # baixa o que falta e termina
    assert SERVICOS["lastrea"]["depends_on"]["ollama"]["condition"] == "service_healthy"
    assert SERVICOS["chat"]["depends_on"]["lastrea"]["condition"] == "service_healthy"


def test_os_modelos_so_o_que_falta():
    """Nunca um `ollama pull` num modelo que já existe: o pull trocaria os pesos (o digest) se o nome mudou de dono."""
    script = " ".join(SERVICOS["modelos"]["entrypoint"])
    assert "ollama show" in script and "|| ollama pull" in script, script
    for modelo in ("qwen2.5:3b", "bge-m3"):
        assert modelo in script, modelo


def test_o_chat_fala_com_a_api_pelo_nome_aceito():
    ambiente = SERVICOS["chat"]["environment"]
    assert ambiente["OPENAI_API_BASE_URL"] == "http://lastrea:8000/v1"
    assert SERVICOS["chat"]["env_file"] == ["data/docker/chat.env"]
    lastrea = SERVICOS["lastrea"]["environment"]
    assert lastrea["LASTREA_HOST"] == "0.0.0.0" and lastrea["LASTREA_HOSTS"] == "lastrea"
    assert lastrea["LASTREA_URL_CHAT"] == "http://chat:8080"
    assert lastrea["LASTREA_RAIZ"] == "/lastrea" and lastrea["LASTREA_WEBUI_DB"] == "/chat/webui.db"


def test_as_pastas_montadas():
    """O repositório inteiro montado (o que as Rodadas gravam fica na sua pasta); a pasta do chat de hoje (a conta
    continua); os modelos do Ollama de hoje, se existirem (os mesmos digests)."""
    assert "${LASTREA_REPOSITORIO:-.}:/lastrea" in SERVICOS["lastrea"]["volumes"]
    assert "${LASTREA_CHAT_DADOS:-chat-dados}:/chat" in SERVICOS["lastrea"]["volumes"]
    assert "${LASTREA_CHAT_DADOS:-chat-dados}:/app/backend/data" in SERVICOS["chat"]["volumes"]
    assert "${LASTREA_MODELOS_OLLAMA:-ollama-modelos}:/root/.ollama/models" in SERVICOS["ollama"]["volumes"]


def test_o_antigo_saiu():
    assert not (paths.PACOTE / "chat" / "docker-compose.yml").exists(), "um compose só: o da raiz"


def test_a_imagem_pequena_e_sem_root():
    ignorados = (paths.RAIZ / ".dockerignore").read_text(encoding="utf-8").split()
    assert ignorados[0] == "*" and "!requirements.txt" in ignorados  # o contexto não leva o venv nem os dados
    assert re.search(r"^USER \w+", DOCKERFILE, re.M), "a API não roda como root"
    assert "HEALTHCHECK" not in DOCKERFILE  # a saúde fica no compose, num lugar só


# ------------------------------------------------------------------------------------------ o python -m lastrea docker
def test_o_ambiente_do_chat(tmp_path, monkeypatch):
    """O chat do contêiner recebe as mesmas variáveis do chat sem Docker (open_webui.ambiente): o .env.chat e os padrões
    (as sugestões, o aviso, o modelo padrão). Nada do terminal entra, e o $ é escapado para o compose."""
    env_chat = tmp_path / ".env.chat"
    env_chat.write_text("OPENAI_API_KEY=chave$com$cifrao\nWEBUI_SECRET_KEY=segredo\n# comentário\n", encoding="utf-8")
    monkeypatch.setenv("SEGREDO_DO_TERMINAL", "nao-pode-ir")
    destino = tmp_path / "chat.env"
    docker.escrever_env_do_chat(destino, env_chat)
    linhas = dict(linha.split("=", 1) for linha in destino.read_text(encoding="utf-8").splitlines())
    assert linhas["OPENAI_API_KEY"] == "chave$$com$$cifrao"
    assert linhas["WEBUI_SECRET_KEY"] == "segredo"
    assert json.loads(linhas["DEFAULT_PROMPT_SUGGESTIONS"].replace("$$", "$")) == open_webui.SUGESTOES
    assert linhas["DEFAULT_MODELS"] == "lastrea-automatico"
    assert "SEGREDO_DO_TERMINAL" not in linhas and "PATH" not in linhas
    assert "DATA_DIR" not in linhas  # o lugar dos dados é o do contêiner (/app/backend/data)


def test_o_ambiente_do_compose(tmp_path):
    modelos, chat = tmp_path / "models", tmp_path / "tcc-open-webui" / "dados"
    sem = docker.ambiente_do_compose(link="L", modelos=modelos, chat=chat)
    assert "LASTREA_MODELOS_OLLAMA" not in sem  # sem a pasta: um volume novo, e o serviço modelos baixa
    assert sem["LASTREA_CHAT_DADOS"] == str(chat) and chat.is_dir()  # a pasta do chat existe (criada se faltava)
    assert sem["LASTREA_PAINEL_LINK"] == "L" and sem["LASTREA_REPOSITORIO"] == str(paths.RAIZ)
    modelos.mkdir()
    assert docker.ambiente_do_compose(link="L", modelos=modelos, chat=chat)["LASTREA_MODELOS_OLLAMA"] == str(modelos)


def test_a_pasta_dos_modelos_do_ollama(monkeypatch, tmp_path):
    monkeypatch.setenv("OLLAMA_MODELS", str(tmp_path))
    assert docker.pasta_dos_modelos() == tmp_path
    monkeypatch.delenv("OLLAMA_MODELS")
    assert docker.pasta_dos_modelos().parts[-2:] == (".ollama", "models")


def test_subir_na_ordem(tmp_path, monkeypatch):
    """Confere o Docker, sobe, espera a saúde, abre o painel e, no Ctrl+C, para os contêineres (sem apagá-los)."""
    chamadas = []
    monkeypatch.setenv("LASTREA_SEM_NAVEGADOR", "1")
    monkeypatch.setattr(comum, "LOGS", tmp_path)  # o link de entrada numa pasta temporária, não em data/
    monkeypatch.setattr(comum, "LINK", tmp_path / "panel_link.txt")

    def rodar(argumentos, **_):
        chamadas.append(argumentos[2:] if argumentos[:2] == ["docker", "compose"] else argumentos)
        return 0

    def esperar_ctrl_c():
        raise KeyboardInterrupt

    r = docker.subir(
        rodar=rodar,
        esperar=lambda url, segundos: True,
        porta_ocupada=lambda porta: False,
        preparar=lambda: None,
        ficar=esperar_ctrl_c,
        env_do_chat=tmp_path / "chat.env",
        arquivo_env_chat=tmp_path / ".env.chat",
    )
    assert chamadas == [["version"], ["up", "-d", "--build"], ["stop"]], chamadas
    assert r == 0
    assert not comum.LINK.exists()  # o link não fica para trás


def test_subir_recusa_porta_ocupada(tmp_path):
    with pytest.raises(SystemExit, match="8000"):
        docker.subir(
            rodar=lambda *a, **k: 0,
            esperar=lambda *a: True,
            porta_ocupada=lambda porta: porta == 8000,
            preparar=lambda: None,
            ficar=lambda: None,
            env_do_chat=tmp_path / "chat.env",
            arquivo_env_chat=tmp_path / ".env.chat",
        )


def test_subir_sem_docker(tmp_path):
    with pytest.raises(SystemExit, match="Docker Desktop"):
        docker.subir(
            rodar=lambda *a, **k: 1,
            esperar=lambda *a: True,
            porta_ocupada=lambda porta: False,
            preparar=lambda: None,
            ficar=lambda: None,
            env_do_chat=tmp_path / "chat.env",
            arquivo_env_chat=tmp_path / ".env.chat",
        )


# ------------------------------------------------------------------------------------------ o que a API precisou
def test_hosts_aceitos():
    """Escutando em todos os endereços (dentro do contêiner), a API só aceita os nomes da lista: o DNS rebinding continua
    barrado. Sem a lista, o comportamento de antes (0.0.0.0 = rede local, aceita qualquer nome)."""
    from lastrea.api.app import HOSTS, hosts_aceitos

    assert hosts_aceitos("127.0.0.1", ()) == sorted(HOSTS)
    assert hosts_aceitos("0.0.0.0", ()) == ["*"]
    aceitos = hosts_aceitos("0.0.0.0", ("lastrea",))
    assert "lastrea" in aceitos and "127.0.0.1" in aceitos and "*" not in aceitos


def test_hosts_da_configuracao(monkeypatch):
    from lastrea.configuration import carregar

    monkeypatch.setenv("LASTREA_HOSTS", "lastrea, outro ")
    assert carregar().hosts == ("lastrea", "outro")
    monkeypatch.delenv("LASTREA_HOSTS")
    assert carregar().hosts == ()


def test_url_do_chat(monkeypatch):
    monkeypatch.delenv("LASTREA_URL_CHAT", raising=False)
    assert comum.url_chat() == "http://127.0.0.1:3000"
    monkeypatch.setenv("LASTREA_URL_CHAT", "http://chat:8080")
    assert comum.url_chat() == "http://chat:8080"
