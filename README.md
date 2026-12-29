# Lastrea

**Uma plataforma que só entrega a resposta de um modelo de linguagem quando ela tem lastro numa fonte.** Sem lastro, a
resposta é "Não encontrei".

É o meu TCC em Engenharia de Computação (UNISAL, 2026). O nome vem de *lastrear*: dar garantia a algo.

## O resultado

Em 74 perguntas de teste sobre regras de investimento:

| | Sem os portões | Com os portões |
|---|--:|--:|
| Respostas erradas entregues | 24 | **15** |
| Respostas certas entregues | 29 | 25 |

São 9 erros a menos, ao custo de 4 acertos (p = 0,023). Dos dois portões, quem trabalhou foi o que confere a fonte. O que
mede a consistência quase não ajudou: o modelo repetia o mesmo erro com convicção.

## Como funciona

1. **Preparar.** Quatro fontes públicas (Receita Federal, FGC, Tesouro Direto e B3) passam por Bronze, Silver e Gold. O
   que falha numa regra vai para a quarentena.
2. **Buscar.** A pergunta encontra os trechos mais próximos, por palavra e por sentido.
3. **Responder.** Um modelo local lê esses trechos e cita de qual tirou o valor.
4. **Conferir.** Um portão verifica se o valor está mesmo no trecho citado. Outro pede cinco respostas e vê se elas
   concordam.
5. **Registrar.** O painel mostra o caminho de cada resposta: o que falhou, quando e em que etapa.

Tudo roda num computador comum, sem enviar dados para fora. A corretora do domínio é fictícia.

## Experimentar

Precisa de Python 3.13 e, para respostas novas, do [Ollama](https://ollama.com). Sem ele, a Lastrea sobe no modo
demonstração, com respostas gravadas.

```powershell
git clone https://github.com/Martonidaz/Lastrea.git
cd Lastrea
python -m venv venv
venv\Scripts\Activate.ps1          # no Linux: source venv/bin/activate
python -m pip install -e ".[dev]"
python -m lastrea                  # abre o painel
python tests\verify.py             # confere tudo; termina em "tudo ok"
```

## Onde está cada coisa

| Quero... | Vá para |
|---|---|
| Ler o TCC | [`academic/text/tcc_24.pdf`](academic/text/tcc_24.pdf) |
| Ver o código | [`src/lastrea`](src/lastrea) |
| Entender uma decisão | [`academic/docs/adr`](academic/docs/adr): 19 registros, com o que se ganhou e o que se perdeu |
| Instalar em detalhe e conhecer cada pasta | [`GUIA.md`](GUIA.md) |
| Ver como o projeto evoluiu | [`academic/history`](academic/history/README.md) |

**Feito com** Python, FastAPI, Delta Lake, DuckDB, Ollama, Three.js, Docker e GitHub Actions.

## Licença

Copyright © 2026 Daniel Marton Barbosa. O código é [AGPL-3.0](LICENSE): pode usar e modificar, com o crédito e
publicando as mudanças. O texto do TCC é [CC BY-NC-ND 4.0](academic/LICENSE). Para citar, use "Cite this repository",
nesta página.
