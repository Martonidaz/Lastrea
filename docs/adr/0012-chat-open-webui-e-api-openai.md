# ADR-0012: Chat Open WebUI em ambiente próprio, falando com uma API compatível com a OpenAI; uma consulta por vez

**Status:** aceita · **Data:** 17 a 22/10/2026

## Contexto

Login (bcrypt, Google, Microsoft) sem escrever um front-end; o Open WebUI não roda no Python 3.13 e traz centenas de dependências fixas.

## Decisão

`sistema/api` no padrão OpenAI (`/v1/models`, `/v1/chat/completions` com SSE); cada variante vira um "modelo" no seletor. O Open WebUI vive num ambiente Python 3.12 criado pelo `uv` em `%LOCALAPPDATA%\tcc-open-webui`, com a versão fixada (`sistema/chat/open_webui.py`). Uma trava atende uma consulta por vez (o Ollama na CPU atende uma chamada por vez). O painel é servido pela mesma API.

## Consequências

- + duas variantes lado a lado no chat;
- − o sistema lê e escreve tabelas internas do Open WebUI (`user`, `auth`, `feedback`); sem fila com limite (achado M2 do doc 21).

## Fontes

- `docs/11`, decisões de 17/10 e 22/10
- `sistema/LEIA-ME.md`, seção 5
- `sistema/chat/open_webui.py`
- `sistema/api/app.py`
