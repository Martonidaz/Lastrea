"""O catálogo de diagnóstico (TCC 18, seção 3.2 e Quadro 4): toda falha que a plataforma detecta tem uma sugestão, e
nenhuma entrada do catálogo fica órfã. Escrito antes de ligar o catálogo ao painel.

    python tests/test_diagnostics.py
"""

import re

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
from lastrea import diagnostics as diagnostico  # noqa: E402

cat = diagnostico.catalogo()

# 1. cada motivo que a entrega grava (servico/resposta/responder.py e os portões) tem uma sugestão
motivos_do_codigo = {"nao_consta", "falha_tecnica", "consistencia"}
codigo_v = (paths.EXPERIMENTO / "base.py").read_text(encoding="utf-8")
for m in ("formato", "citacao_inexistente", "sem_ancoragem"):
    assert f'"{m}"' in codigo_v, f"o base.validar congelado não grava mais {m}"
    motivos_do_codigo.add(f"validacao:{m}")
codigo_validacao = (paths.PACOTE / "gates" / "delivery" / "validation.py").read_text(encoding="utf-8")
assert '"nao_conferida"' in codigo_validacao  # a V3 que depende de V1 ou V2 (TCC 20)
motivos_do_codigo.add("validacao:nao_conferida")
papel = (paths.PACOTE / "gates" / "delivery" / "value_role.py").read_text(encoding="utf-8")
motivos_do_codigo |= {f"papel:{m}" for m in re.findall(r'"motivo": "(\w+)"', papel)}
for m in sorted(motivos_do_codigo):
    s = diagnostico.sugerir_motivo(m)
    assert s and s["causa"] and s["sugestao"] and s["evidencia"], f"sem sugestão para o motivo {m}"
assert set(cat["motivos"]) == motivos_do_codigo, f"entradas órfãs: {set(cat['motivos']) - motivos_do_codigo}"

# 2. cada verificação de dados, quando falha, tem uma sugestão (as que passam não precisam)
from lastrea import governance as governanca  # noqa: E402
from lastrea.configuration import carregar  # noqa: E402
from lastrea.layers import ArmazenamentoLocal  # noqa: E402

verificacoes = governanca.verificacoes(ArmazenamentoLocal(carregar().dados))
assert verificacoes and all(v["ok"] for v in verificacoes), "a base congelada tem de passar em todas"
for v in verificacoes:
    assert diagnostico.sugerir_verificacao(v) is None
    s = diagnostico.sugerir_verificacao({**v, "ok": False})
    assert s and s["onde"] == v["camada"] and s["sugestao"], f"sem sugestão para: {v['camada']} — {v['nome']}"

# 3. os alertas que a observabilidade emite têm sugestão
for titulo in (
    "fonte vencida: Regulamento do FGC",
    "fonte a revisar: Regras do Tesouro Direto",
    "'Não encontrei' em 75% das últimas consultas",
    "o modelo não responde",
    "o chat não responde",
    "verificação de dados falhou (Gold)",
    "respostas lentas: p90 de 300 s",
    "o código ou os modelos diferem da versão congelada",
):
    assert diagnostico.sugerir_alerta({"titulo": titulo, "onde": "x"}), f"sem sugestão para o alerta: {titulo}"

# 4. cada alerta diz em que parte do painel olhar, e a parte existe (etapa 2 do doc 27: a antiga governança se dividiu
# em Dados › Fontes e frescor, Dados › Camadas e portões e as sub-abas da Governança)
from lastrea import governance as gov  # noqa: E402
from lastrea import observability as observabilidade

PARTES_DO_PAINEL = {
    "inicio",
    "visao",
    "fontes",
    "consultas",
    "fluxo-consulta",
    "linhagem",
    "servicos",
    "fila",
    "config",
    "usuarios",
    "dados-pessoais",
    "auditoria",
    "ajuda",
}  # 23/11: a Linhagem, aba ao lado de Dados
ficha = [
    {
        "situacao": "vencida",
        "nome": "Regulamento do FGC",
        "conferida_em": "2025-01-01",
        "revisar_ate": "2025-07-01",
        "url": "https://www.fgc.org.br",
    },
    {
        "situacao": "revisar em breve",
        "nome": "Regras do Tesouro Direto",
        "revisar_ate": "2026-12-01",
        "faltam_dias": 20,
    },
]
al = observabilidade.alertas(
    [], {"modelo": {"ok": False}, "chat": {"ok": False}}, ficha, [{**verificacoes[0], "ok": False}], [], gov.politica()
)
onde = {a["titulo"].split(":")[0].split(" (")[0]: a["onde"] for a in al}
assert onde["fonte vencida"] == onde["fonte a revisar"] == "fontes", onde
assert onde["verificação de dados falhou"] == "linhagem", onde  # o cartão da base, na Linhagem, com os portões (23/11)
assert onde["o modelo não responde"] == onde["o chat não responde"] == "servicos", onde  # Operação › Serviços
assert {a["onde"] for a in al} <= PARTES_DO_PAINEL, [a["onde"] for a in al]

# 5. o Início mostra a causa, a sugestão e a evidência de cada alerta: falam do produto (sem o experimento) e
# apontam para onde a coisa está hoje (as verificações saíram da Governança na etapa 2)
INFORMAL = re.compile(r"de pé|\bpasso \d|\bTCC\b|experimento|artefato", re.IGNORECASE)  # "respostas lentas" desde 08/11
for e in cat["alertas"]:
    texto = " ".join(e[k] for k in ("causa", "sugestao", "evidencia"))
    assert "Governança" not in texto and not INFORMAL.search(texto), e
    assert not re.search(r"python |ollama list", texto), f"comando de terminal na tela: {e}"  # 08/11: só no console

# 6. cada alerta em formato profissional (08/11): o que aconteceu (detalhe), o impacto e, quando um comando resolve,
# o comando de terminal exato (o painel mostra com o botão Copiar). Todos os alertas de uma vez: a integridade, o
# modelo e o chat fora, a verificação que falhou, as duas fontes, as falhas técnicas, o "não encontrei", a lentidão
# e as avaliações negativas.
pol = gov.politica()
lim = pol["alertas"]
lentas = [
    {
        "variante": "base-com-controles",
        "entregou": False,
        "motivo": "falha_tecnica",
        "segundos": lim["p90_artefato_s"] + 100.0,
    }
] * lim["ultimas_consultas"]
todos = observabilidade.alertas(
    lentas,
    {
        "modelo": {"ok": False},
        "chat": {"ok": False, "endereco": "http://127.0.0.1:3000"},
        "integridade": {"ok": False, "codigo": {"ok": False, "erro": "SHA-256 diferente"}},
    },
    ficha,
    [{**verificacoes[0], "ok": False}],
    [{"nota": -1}] * lim["ultimas_consultas"],
    pol,
)
assert len(todos) == 10, [a["titulo"] for a in todos]
for a in todos:
    texto = " ".join((a["titulo"], a["detalhe"], a["impacto"]))
    assert a["detalhe"][0].isupper() and a["detalhe"].endswith(".") and a["impacto"].endswith("."), a
    assert not INFORMAL.search(texto), a
    assert diagnostico.sugerir_alerta(a), f"sem sugestão no catálogo: {a['titulo']}"
comando = {a["titulo"]: a.get("comando") for a in todos}
# ADR-0018: o chat e o Ollama se ligam pelo botão em Operação › Serviços (o "onde" do alerta), e não por um comando
assert comando["o chat não responde"] is None and comando["o modelo não responde"] is None
assert {a["onde"] for a in todos if a["titulo"] in ("o chat não responde", "o modelo não responde")} == {"servicos"}
assert "http://127.0.0.1:3000" in next(a["detalhe"] for a in todos if a["titulo"] == "o chat não responde")

print(
    f"diagnóstico: {len(cat['motivos'])} motivos da entrega, {len(verificacoes)} verificações das camadas e "
    f"{len(cat['alertas'])} alertas com causa, sugestão e evidência"
)
print("tudo ok")
