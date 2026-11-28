"""Testes do controle do papel do valor (lastrea/gates/delivery/value_role.py), escritos ANTES do controle (TDD).

O erro dominante do TCC (seção 4.3): o valor está no trecho citado, a validação o aprova, mas ele responde a
outra pergunta. Ex.: "a partir de que horas o sistema entra em manutenção?" com o trecho "das 5h às 9h30"
recebeu "9h30", o fim do intervalo. O controle confere o papel do valor na frase da fonte, com três regras:

  R1 extremo   a pergunta pede um extremo (início ou fim, mínimo ou máximo) e o valor é o outro;
  R2 faixa     o valor vale para uma faixa (de 361 a 720 dias) que não é a da pergunta (200 dias; até 180 dias);
  R3 assunto   o trecho citado não fala do assunto da pergunta (JCP, CDB, ações...), que é termo raro da base.

Três níveis, do mais simples ao mais real:
  1. exemplos curtos, um por regra, que mostram o que cada regra faz (e o que não pode fazer);
  2. os erros reais: as 20 respostas do tipo "valor de outra pergunta" nas 106 perguntas gravadas. A lista
     ESPERADOS diz quais o controle tem de barrar; as outras ficam registradas como limite conhecido;
  3. a regressão: nenhuma resposta certa que a validação aprovou pode ser barrada.

Atenção ao que isto mede. As 106 perguntas já foram usadas no TCC: aqui são material de DESENVOLVIMENTO, e os
números do fim são otimistas. Medir o efeito de verdade pede um conjunto novo de perguntas, selado antes
(academic/research/notebooks/06_tamanho_da_amostra: cerca de 315 perguntas).

    python tests\\test_value_role.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; menos de 5 s, sem Ollama)
"""

import json
import os
from pathlib import Path

from lastrea import paths

AQUI = Path(__file__).resolve().parent
RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
CODIGO = paths.EXPERIMENTO
DADOS = CODIGO / "dados"
os.environ.setdefault("LASTREA_CODIGO", str(CODIGO))
os.environ.setdefault("LASTREA_DADOS", str(DADOS))

from lastrea.frozen import base  # noqa: E402
from lastrea.gates.delivery.value_role import Papel  # noqa: E402

papel = Papel()


def unidade(texto, titulo="", secao="", uid="X:1"):
    return {"id": uid, "titulo": titulo, "secao": secao, "texto": texto}


def julgar(pergunta, resposta, tipo, texto, **kw):
    """Aprovou? A resposta cita T1, a única unidade do contexto."""
    gulosa = {"status": "RESPONDE", "resposta": resposta, "citacao": "T1"}
    return papel.avaliar(gulosa, [], tipo, [unidade(texto, **kw)], 0.4, pergunta=pergunta)


# --------------------------------------------------------------------------- 1. exemplos curtos, um por regra
MANUTENCAO = (
    "O sistema fica em manutenção nos dias úteis das 5h às 9h30. As aplicações e os resgates podem ser "
    "feitos das 9h30 às 18h."
)
assert not julgar("A partir de que horas o sistema entra em manutenção?", "9h30", "horario", MANUTENCAO)[0]
assert julgar("A partir de que horas o sistema entra em manutenção?", "5h", "horario", MANUTENCAO)[0]
assert julgar("A partir de que horas posso aplicar?", "9h30", "horario", MANUTENCAO)[0]  # o 9h30 do outro intervalo
assert not julgar("Até que horas posso aplicar?", "9h30", "horario", MANUTENCAO)[0]
assert julgar("Até que horas posso aplicar?", "18h", "horario", MANUTENCAO)[0]
SENHA = "A nova senha deve conter entre 8 e 16 dígitos."
assert not julgar("Quantos dígitos, no mínimo, deve ter a senha?", "16", "numero", SENHA)[0]
assert julgar("Quantos dígitos, no mínimo, deve ter a senha?", "8", "numero", SENHA)[0]
assert julgar("Quantos dígitos, no máximo, deve ter a senha?", "16", "numero", SENHA)[0]
LIMITE = "O limite máximo de investimento por pessoa é de R$ 2.000.000,00 por mês."
assert not julgar("Qual o valor mínimo de investimento por pessoa?", "R$ 2.000.000,00", "valor", LIMITE)[0]
assert julgar("Qual o valor máximo de investimento por pessoa por mês?", "R$ 2.000.000,00", "valor", LIMITE)[0]
print("R1 extremo: início e fim de intervalo, mínimo e máximo")

TABELA = (
    "22,5% para aplicações com prazo de até 180 dias; 20% para aplicações com prazo de 181 dias até 360 dias; "
    "17,5% para aplicações com prazo de 361 dias até 720 dias; 15% para aplicações com prazo acima de 720 dias."
)
assert not julgar(
    "Qual a alíquota de IR num título resgatado com 200 dias de aplicação?", "17,5%", "percentual", TABELA
)[0]
assert julgar("Qual a alíquota de IR num título resgatado com 200 dias de aplicação?", "20%", "percentual", TABELA)[0]
assert julgar("Qual a alíquota de IR num título resgatado com 800 dias?", "15%", "percentual", TABELA)[0]
assert not julgar("Qual a alíquota de IR para prazo de até 180 dias?", "20%", "percentual", TABELA)[0]
assert julgar("Qual a alíquota de IR para prazo de até 180 dias?", "22,5%", "percentual", TABELA)[0]
MESES = (
    "a) 22,5%, em aplicações com prazo de até seis meses; b) 20%, em aplicações com prazo de seis meses e um dia "
    "até doze meses; c) 17,5%, em aplicações com prazo de doze meses e um dia até vinte e quatro meses."
)
assert not julgar("Qual a alíquota para aplicações acima de seis meses?", "17,5%", "percentual", MESES)[0]
assert julgar("Qual a alíquota para aplicações acima de seis meses?", "20%", "percentual", MESES)[0]
assert julgar("Qual a alíquota para aplicações de até seis meses?", "22,5%", "percentual", MESES)[0]
print("R2 faixa: o prazo da pergunta cai na faixa do valor (dias e meses, por extenso também)")

TD = unidade(TABELA, titulo="Tributação", secao="Tesouro Direto", uid="TD:s15")
assert not papel.avaliar(
    {"status": "RESPONDE", "resposta": "17,5%", "citacao": "T1"},
    [],
    "percentual",
    [TD],
    0.4,
    pergunta="Qual a alíquota de IR sobre juros sobre capital próprio (JCP)?",
)[0]
assert papel.avaliar(
    {"status": "RESPONDE", "resposta": "17,5%", "citacao": "T1"},
    [],
    "percentual",
    [TD],
    0.4,
    pergunta="Qual a alíquota de IR para aplicações com prazo de 361 dias até 720 dias?",
)[0]
print("R3 assunto: o termo raro da pergunta tem de estar no trecho citado")

# o controle não decide o que não é dele: abstenção, sim ou não, valor fora do trecho (a V3 cuida) e citação ruim
assert papel.avaliar(
    {"status": "NAO_CONSTA", "resposta": "", "citacao": ""}, [], "percentual", [TD], 0.4, pergunta="x"
)[0]
assert julgar("O limite considera a data do pregão?", "sim", "booleano", "Sim, considera a data do pregão.")[0]
assert papel.avaliar(
    {"status": "RESPONDE", "resposta": "17,5%", "citacao": "T9"},
    [],
    "percentual",
    [TD],
    0.4,
    pergunta="Qual a alíquota?",
)[0]
assert papel.avaliar(None, [], "percentual", [TD], 0.4, pergunta="Qual a alíquota?")[0]
aprovou, det = julgar("A partir de que horas o sistema entra em manutenção?", "9h30", "horario", MANUTENCAO)
assert "9h30" not in det["explicacao"] and det["regra"] == "R1", det  # a explicação não repete o valor barrado
print("fora do papel dele: abstenção, sim/não, citação inválida e saída nula passam; a explicação não mostra o valor")

# --------------------------------------------------------------------------- 2 e 3. as 106 perguntas gravadas
LIN = json.loads((paths.PACOTE / "lineage" / "lineage.json").read_text(encoding="utf-8"))
UNIDADES = {u["id"]: u for u in base.ler_jsonl(DADOS / "gold" / "unidades.jsonl")}


def gulosa_de(q):
    g = next(c for c in q["chamadas"] if c["execucao"] == "rag" and c["amostra"] == -1)
    return None if g["falha"] else {"status": g["status"], "resposta": g["resposta"], "citacao": g["citacao"]}


def avaliar_gravada(q):
    contexto = [UNIDADES[c["id"]] for c in q["contexto"]]
    return papel.avaliar(gulosa_de(q), [], q["tipo"], contexto, 0.4, pergunta=q["pergunta"])


# Os erros "valor de outra pergunta" que o controle TEM de barrar, com a regra que deve barrar cada um.
ESPERADOS = {
    "p010": "R1",
    "p018": "R1",
    "p051": "R1",
    "p053": "R1",
    "p060": "R1",
    "p041": "R1",
    "p072": "R2",
    "p097": "R2",
    "p104": "R2",
    "p003": "R3",
    "p037": "R3",
    "p056": "R3",
    "p059": "R3",
    "p075": "R3",
    "p105": "R3",
}
erros = [q for q in LIN["perguntas"] if q["erro_g0"] == "valor_de_outra_pergunta"]
assert len(erros) == 20, len(erros)
barrados, deixados = {}, []
for q in erros:
    aprovou, det = avaliar_gravada(q)
    if aprovou:
        deixados.append(q["id"])
    else:
        barrados[q["id"]] = det["regra"]
faltam = {i: r for i, r in ESPERADOS.items() if barrados.get(i) != r}
assert not faltam, f"erros que deviam ser barrados (pela regra indicada) e não foram: {faltam}; barrados: {barrados}"
print(
    f"erros reais: {len(barrados)} dos 20 'valor de outra pergunta' barrados "
    f"({', '.join(f'{i} {r}' for i, r in sorted(barrados.items()))}); "
    f"limite conhecido, passam: {', '.join(sorted(deixados))}"
)

certas = [q for q in LIN["perguntas"] if q["decisao"]["entrega"]["G1"] and q["decisao"]["acerto"]["G1"]]
barradas_certas = [(q["id"], avaliar_gravada(q)[1]) for q in certas if not avaliar_gravada(q)[0]]
assert not barradas_certas, f"respostas CERTAS barradas: {barradas_certas}"
print(f"regressão: as {len(certas)} respostas certas aprovadas pela validação continuam aprovadas")

# --------------------------------------------------------------------------- o efeito, só como desenvolvimento
print("\nefeito nas 106 perguntas gravadas (DESENVOLVIMENTO: otimista; confirmar num conjunto novo):")
for conjunto in ("validacao", "teste"):
    qs = [q for q in LIN["perguntas"] if q["conjunto"] == conjunto]
    n_a = sum(q["estrato"] == "A" for q in qs)
    for nome, cfg, com_papel in (
        ("RAG+V", "G1", False),
        ("RAG+V+P", "G1", True),
        ("RAG+C+V", "A3", False),
        ("RAG+C+V+P", "A3", True),
    ):
        ent = cer = 0
        for q in qs:
            e = q["decisao"]["entrega"][cfg] and (not com_papel or avaliar_gravada(q)[0])
            ent += e
            cer += e and q["decisao"]["acerto"][cfg]
        print(
            f"  {conjunto:9s} {nome:10s} entregues {ent:2d}, erradas {ent - cer:2d}: "
            f"risco {(ent - cer) / ent:.3f}, revocação {cer / n_a:.3f}"
        )
print("tudo ok")
