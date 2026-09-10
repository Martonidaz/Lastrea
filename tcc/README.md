# Artefato de TCC — RAG local com portão de entropia semântica

Arquitetura RAG multiagente executada inteiramente em hardware local, com um
mecanismo de abstenção baseado em **entropia semântica**, aplicada à consulta de
normativos do mercado de capitais brasileiro.

**Autor:** Daniel Marton Barbosa · Engenharia de Computação
**Orientador:** Prof. Dr. Bruno Bustamante Ferreira Leonor
**Coorientador:** Prof. Dr. Benedito Manoel de Almeida

---

## A pergunta de pesquisa

> Um portão de abstenção baseado em entropia semântica reduz o risco de resposta
> incorreta de um sistema RAG executado sob severa restrição de hardware, sobre
> um corpus normativo em português, a um custo de cobertura aceitável?

Note a forma da pergunta. Ela não é "o sistema é bom?" — é uma pergunta com
**duas variáveis em tensão** (risco e cobertura) e um **contrafactual explícito**
(o mesmo sistema sem o portão). É isso que a torna testável.

## Instalação

```bash
git clone <repo> && cd tcc-rag-entropia
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                      # 56 testes, sem GPU, < 1 s
```

O núcleo (`incerteza/`, `avaliacao/`) **não tem dependência externa** — só a
biblioteca padrão. A contribuição matemática do trabalho é auditável sem
instalar nada. As camadas de pipeline e de avaliação são extras opcionais:

```bash
pip install -e ".[pipeline]"    # LangGraph, Chroma, Ollama
pip install -e ".[avaliacao]"   # RAGAS, scipy, matplotlib
```

## Antes de mais nada: confira a GPU

```bash
nvidia-smi
```

A GeForce 940MX tem *compute capability* 5.0. O Ollama exige CC ≥ 5.0 — a placa
**é** suportada —, mas as capacidades 5.0 a 6.2 exigem **driver 570 ou
superior**. Com driver antigo o Ollama cai silenciosamente para CPU. Verifique
isto no primeiro dia; é a falha mais cara de descobrir tarde.

```bash
docker compose -f docker/docker-compose.yml up -d
docker exec tcc-ollama ollama pull qwen2.5:1.5b-instruct-q4_K_M
docker logs tcc-ollama 2>&1 | grep -i "cuda\|gpu"   # confirme que achou a GPU
```

## Arquitetura de diretórios

```
src/tcc_rag/
├── ingestao/       # PDF -> chunks + proveniência   (camada Bronze/Silver)
├── recuperacao/    # índice vetorial e busca         (camada Gold)
├── agentes/        # grafo LangGraph: coordenador, recuperador, gerador, auditor
├── incerteza/      # ⭐ agrupamento semântico + entropia  (núcleo da contribuição)
└── avaliacao/      # ⭐ risco-cobertura, AURC, testes estatísticos

dados/
├── bronze/         # PDFs originais + MANIFESTO.jsonl (hash, URL, data)
├── silver/         # chunks limpos e tipados
├── gold/           # índice vetorial
└── golden_dataset/ # o instrumento de medida — leia ESQUEMA.md
```

A nomenclatura Bronze/Silver/Gold é deliberada: é a arquitetura medalhão, a
mesma disciplina de proveniência, qualidade e consumo que se aplica a um
*lakehouse*. Aqui ela serve à reprodutibilidade acadêmica; no trabalho, à
auditoria regulatória. É o mesmo princípio.

## O que já está implementado e testado

| Módulo | O que faz | Testes |
|---|---|---|
| `incerteza/entropia.py` | Entropia de Shannon e entropia semântica discreta (eq. 5 de Farquhar et al., 2024), normalizada para [0,1], com regra de abstenção | 23 |
| `incerteza/agrupamento.py` | Agrupamento por implicação bidirecional sobre Union-Find, com otimização por representante | 19 |
| `avaliacao/risco_cobertura.py` | Curva risco-cobertura, AURC e ganho normalizado contra acaso e oráculo | 14 |

Todos os valores esperados nos testes são deriváveis à mão; os comentários
mostram a derivação. Nenhum teste grava "o que o código devolveu ontem".

## Métricas do experimento

**Primária (sem LLM juiz, 100% reprodutível)**
`Acerto de Fundamentação` — o sistema citou o dispositivo normativo correto?

**Predição seletiva**
Taxa de abstenção · curva risco-cobertura · AURC · ganho normalizado

**Secundárias (com LLM juiz, corroborativas)**
RAGAS *faithfulness* e *answer relevancy*, com o juiz validado contra anotação
humana em subamostra (concordância + Kappa de Cohen).

A separação importa: a conclusão principal não depende de um LLM como juiz.

## Fronteira air-gapped

O **artefato** opera sem rota de saída para a internet. O **laboratório de
avaliação** roda offline, depois, e pode usar um juiz externo. São coisas
distintas e o texto do TCC precisa dizer isso explicitamente — senão a afirmação
de operação isolada entra em contradição com o uso do RAGAS.

## Licença

MIT.
