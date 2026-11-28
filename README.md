# Lastrea: o ramo da apresentação

Este ramo (`apresentacao`) tem só o que a Lastrea precisa para rodar na defesa de 30/11/2026. O trabalho completo (o
texto do TCC, os documentos, os estudos, os testes, o Docker e o GitHub Actions) está no ramo `tcc18-plataforma` e no
`main`.

## O que tem aqui

| Pasta ou arquivo | Para quê |
|---|---|
| `src/lastrea/` | a plataforma: a API, o painel, a Linhagem, o chat, a busca e os portões |
| `frozen_experiment/` | o experimento congelado: a base (as camadas), o gabarito e as respostas gravadas que o modo demonstração usa |
| `tests/freeze.json` | o SHA-256 dos arquivos congelados, que a API confere ao subir |
| `academic/research/study3/` | os programas do estudo 3, que a aba Operação › Rodadas do painel chama |
| `pyproject.toml`, `requirements.txt` | o pacote e as dependências |
| `.env.example`, `.env.chat.example` | os modelos da configuração (os `.env` de verdade ficam fora do Git) |

## Como subir (no Windows, em PowerShell)

```powershell
cd C:\Lastrea\lastrea
.\venv\Scripts\Activate.ps1
python -m lastrea
```

O painel abre sozinho no navegador, já com você dentro. Deixe a janela do PowerShell aberta: fechá-la desliga tudo. No
painel, em Operação › Serviços: "Ligar o Ollama", "Ligar o chat" (cerca de 2 minutos) e, se quiser o modelo
respondendo de verdade, "Passar para o modo execução" (cerca de 2 minutos por resposta). O chat fica em
http://127.0.0.1:3000.

Neste ramo não funcionam: `python -m lastrea atualizar` (ele roda os testes, que não estão aqui) e
`python -m lastrea docker` (sem o `compose.yaml`). Para isso, volte ao `tcc18-plataforma`.
