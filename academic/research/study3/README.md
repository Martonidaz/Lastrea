# Estudo 3: o passo a passo no notebook

O protocolo (o que se testa e por quê) está no `PROTOCOLO.md`, aprovado em 22/11/2026. Os dois programas, o
`estudo3.py` e o `avaliar3.py`, estão **congelados**: o SHA-256 de cada um está no `congelamento.json`, e o
`tests\test_estudo3.py` confere a cada `python tests\verify.py`. Mudar um deles depois daqui é desvio (seção 9).

Tudo roda em `C:\Lastrea\lastrea`, com o venv ativo (`venv\Scripts\Activate.ps1`) e o Ollama aberto. Cada etapa grava
nesta pasta, e cada chamada ao modelo vai para um diário: se a etapa parar no meio, rodar o mesmo comando de novo
continua de onde parou.

**O jeito mais simples (23/11, doc 38c): pelo painel, em Operação › Rodadas.** Cada etapa que chama o modelo tem um
botão **Começar**: ela roda em segundo plano (fechar o terminal não a interrompe), liga o Ollama se ele estiver
parado, baixa o modelo que faltar, impede o notebook de suspender e repete as chamadas que falharem, até 3 vezes; o
cartão mostra o progresso e o registro. Os comandos abaixo continuam valendo, para rodar à mão. A sua conferência
(`conferir`) e o selo (`selar`) ficam no terminal: são você decidindo.

| no painel | o comando |
|---|---|
| Estudo 1: o 2º conferente | `estudo3.py segundo --estudo1` |
| Estudo 3: gerar as perguntas | `estudo3.py gerar` |
| Estudo 3: tirar as paráfrases | `estudo3.py parafrases` |
| Estudo 3: o 2º conferente | `estudo3.py segundo` |
| Estudo 3: a rodada única | `avaliar3.py responder` |
| Estudo 3: avaliar | `avaliar3.py avaliar` |

## 0. Os modelos

```powershell
ollama pull gemma2:9b      # quem gera as perguntas (o papel "gerar"; já instalado no estudo 2)
ollama pull mistral:7b     # quem confere às cegas (o papel "conferir"; ~4 GB)
```

No painel, em **Operação › Configuração › Os modelos de cada papel**, o "gerar" deve estar em `gemma2:9b` e o
"conferir" em `mistral:7b` (são os padrões). O "responder" fica no `qwen2.5:3b`: a rodada recusa outro.

## 1. Já dá para rodar: o Mistral nas 78 do estrato A do estudo 1 (das 106, as 28 do C não têm valor a conferir; ~1 a 2 h na CPU)

```powershell
python academic\research\study3\estudo3.py segundo --estudo1
```

O gabarito do estudo 1 não muda. Sai o `segundo_estudo1_mistral-7b.jsonl`, com a concordância e a lista das
divergências, que você olha no documento original (como fez com as do `gemma2:9b` no estudo 2).

## 2. As perguntas novas

```powershell
python academic\research\study3\estudo3.py gerar         # o gemma2:9b propõe as candidatas (~1 a 3 h de CPU)
python academic\research\study3\estudo3.py parafrases    # tira as quase iguais às dos estudos 1 e 2 (o bge-m3)
python academic\research\study3\estudo3.py segundo       # o mistral:7b responde às cegas cada candidata do A
python academic\research\study3\estudo3.py conferir      # você, no original: [a]provar, [c]orrigir, [d]escartar, [s]air
python academic\research\study3\estudo3.py selar         # sorteia 88 do A e 32 do C e grava o SHA-256 no selo.json
```

**Antes da rodada, o commit do `selo.json`**: o *hash* da lista entra no Git antes de qualquer resposta.

## 3. A rodada única e a avaliação

```powershell
python academic\research\study3\avaliar3.py responder   # uma resposta gulosa por pergunta (~1 a 2 h de CPU)
python academic\research\study3\avaliar3.py avaliar      # RAG, RAG+V e RAG+V+P; a H3 e a H2 por bootstrap
```

Sai o `resultados.json` (com a H3, a hipótese primária, e a H2, a secundária) e o `linhas.jsonl` (uma linha por
pergunta: o que cada configuração entregou e se estava certo).
