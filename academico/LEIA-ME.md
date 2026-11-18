# academico: o que não é preciso para a plataforma funcionar

**Desde 18/11/2026** (pedido do Daniel). A raiz do repositório guarda só o que a Lastrea precisa para rodar e ser
conferida: `plataforma/`, `pesquisa/estudo1/` (o código e os dados congelados que ela chama), `dominio/`, `operacao/`
e `testes/`. Esta pasta guarda o resto, com as mesmas subpastas de antes (`git mv`: nenhum byte mudou, e o Git guarda a
história de cada arquivo).

| Pasta | O que é | Antes de 18/11 | Explicação de cada arquivo |
|---|---|---|---|
| `texto/` | o TCC 24 entregue (e os anteriores), em `.pdf` e `.docx`, e a fonte que os gera | `texto/` | `texto/LEIA-ME.md` |
| `docs/` | o diário, as propostas, as decisões (`adr/`), os diagramas e onde estamos | `docs/` | `docs/LEIA-ME.md` |
| `pesquisa/contas/` | os 7 cadernos que refazem cada número do texto (o nível 3 do `verificar` os roda) e o `EQUACOES.md` | `pesquisa/contas/` | `pesquisa/contas/LEIA-ME.md` |
| `pesquisa/estudo2/` | o estudo 2, pré-registrado (trabalho futuro; a rodada é no ramo `tcc16-objetividade`) | `pesquisa/estudo2/` | `pesquisa/estudo2/LEIA-ME.md` |
| `ferramentas/` | as avulsas: a simulação da fila, a medição da GPU, o grafo no Neo4j e o fluxograma | `operacao/ferramentas/` | `ferramentas/LEIA-ME.md` |
| `historico/` | o que não se usa mais; nada foi apagado | `historico/` | `historico/LEIA-ME.md` |

**Por que os testes ficaram na raiz:** o `python testes/verificar.py` é a regra de cada commit, e a API lê o
`testes/congelamento.json` na subida, para conferir que o `base.py` carregado é o congelado.

**Os caminhos antigos nos documentos.** Os documentos numerados de `docs/` e o `historico/` guardam os caminhos de
quando foram escritos: são o registro. O TCC 24 entregue cita `pesquisa/contas/EQUACOES.md` e
`operacao/ferramentas/fila/simulacao.json`, que agora estão aqui (`README.md` da raiz, seção 9).
