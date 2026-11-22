"""Testes do academic/research/study2/estudo2.py sem o Ollama: um modelo falso no lugar do LLM.

Confere: (1) os filtros do estrato A aceitam o valor que está na unidade e recusam o que o estudo 1 já usou;
(2) gerar -> conferir -> selar roda de ponta a ponta; (3) o 2º conferente concorda quando o LLM repete o gabarito;
(4) nada na pasta lastrea/frozen_experiment/ muda (SHA-256 antes e depois); (5) a retomada: uma chamada que falha não vai para o
diário, e rodar de novo só chama o modelo para o que faltou."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "lastrea" / "academic" / "research" / "study2"))
sys.dont_write_bytecode = True                                 # nada de __pycache__ em lastrea/frozen_experiment/
import estudo2 as e2  # noqa: E402


def impressao_experimento() -> dict:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((RAIZ / "lastrea" / "frozen_experiment").rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def test_congelamento():
    """Os arquivos que decidem as configurações do estudo 2 continuam com o SHA-256 de 24/10 (PROTOCOLO.md, seção 6)."""
    c = json.loads((RAIZ / "lastrea" / "academic" / "research" / "study2" / "freeze.json").read_text(encoding="utf-8"))
    for arquivo, sha in c["sha256"].items():
        assert hashlib.sha256((RAIZ / arquivo).read_bytes()).hexdigest() == sha, f"{arquivo} mudou depois do congelamento"


def test_filtros_do_estrato_a():
    proibidos = e2.usados()
    assert proibidos, "o gabarito do estudo 1 tem pares (unidade, valor)"
    u = {"id": "RFB-IRPF:q734", "texto": "a) 22,5%, em aplicações com prazo de até seis meses; b) 20%, ..."}
    k, v = next((k, v) for k, v in proibidos if v.startswith("pct:"))
    assert e2.aceitar_a({"pergunta": "Qual a alíquota?", "tipo": "percentual", "resposta": "22,5%"}, u, set())
    assert not e2.aceitar_a({"pergunta": "Qual a alíquota?", "tipo": "percentual", "resposta": "19%"}, u, set())
    assert not e2.aceitar_a({"pergunta": "Qual a alíquota?", "tipo": "percentual", "resposta": "22,5%"}, u,
                            {("RFB-IRPF:q734", "pct:22.5")})
    assert e2.aceitar_a({"pergunta": "Pode?", "tipo": "booleano", "resposta": "Sim"}, u, set())
    assert not e2.aceitar_a({"pergunta": "Qual é o tipo de Tesouro prefixado?", "tipo": "booleano", "resposta": "Sim"},
                            u, set()), "pergunta aberta não é de sim ou não"
    assert e2.chave("RFB-IRPF:q736.2") == "RFB-IRPF:q736"


def test_ponta_a_ponta_com_modelo_falso():
    antes = impressao_experimento()
    pasta = Path(tempfile.mkdtemp())
    setattr(e2, "ARQ", {n: pasta / f"{n}.jsonl" for n in e2.ARQ})
    setattr(e2, "AQUI", pasta)
    setattr(e2, "digest", lambda m: "falso")
    setattr(e2, "versao_ollama", lambda: "falso")

    def falso(modelo, prompt, esquema, temperatura, semente, limite=600):
        if "resposta" in esquema["required"]:                       # 2º conferente
            return {"resposta": "sim"}
        if "termos" in json.dumps(esquema):                        # estrato C
            return {"perguntas": [{"pergunta": f"Como declarar criptoativos no exterior {semente}?",
                                   "termos": ["criptoativo"]}]}
        texto = prompt.split("Trecho (", 1)[1]
        return {"perguntas": [{"pergunta": f"Isso vale? {semente}", "tipo": "booleano", "resposta": "sim"}]
                + ([{"pergunta": f"Qual o percentual? {semente}", "tipo": "percentual", "resposta": "15%"}]
                   if "15%" in texto else [])}

    setattr(e2, "chamar", falso)
    e2.gerar("falso", n_c=3, semente=1)
    cand = e2.base.ler_jsonl(e2.ARQ["candidatas"])
    assert sum(c["estrato"] == "A" for c in cand) >= 110 and sum(c["estrato"] == "C" for c in cand) >= 3
    e2.gravar(e2.ARQ["filtradas"], cand)                            # (as paráfrases pedem o bge-m3)
    e2.gravar(e2.ARQ["conferencia"], [{"id": c["id"], "decisao": "aprovada"} for c in cand])
    e2.selar(2026)
    final = e2.base.ler_jsonl(e2.ARQ["perguntas"])
    assert sum(c["estrato"] == "A" for c in final) == 88 and sum(c["estrato"] == "C" for c in final) == 3
    selo = json.loads((pasta / "selo.json").read_text(encoding="utf-8"))
    assert selo["sha256"] == hashlib.sha256(e2.ARQ["perguntas"].read_bytes()).hexdigest()
    e2.segundo("falso", estudo1=False)
    seg = e2.base.ler_jsonl(pasta / "segundo_estudo2.jsonl")[1:]
    assert all(o["concorda"] == (o["tipo"] == "booleano") for o in seg)
    assert impressao_experimento() == antes, "o estudo 2 não pode gravar nada em lastrea/frozen_experiment/"


def test_retomada():
    pasta = Path(tempfile.mkdtemp())
    setattr(e2, "AQUI", pasta)
    chamadas, falhar = [], {"x2"}

    def falso(modelo, prompt, esquema, temperatura, semente, limite=600):
        chamadas.append(prompt)
        if prompt in falhar:
            raise TimeoutError("timed out")
        return {"r": prompt}

    setattr(e2, "chamar", falso)
    c = e2.diario("teste", {"etapa": "teste", "modelo": "falso"})
    assert [c(k, "m", k, {}, 0.0, 0) for k in ("x1", "x2", "x3")] == [{"r": "x1"}, {}, {"r": "x3"}]
    falhar.clear()
    chamadas.clear()
    c = e2.diario("teste", {"etapa": "teste", "modelo": "falso"})          # "rodar de novo"
    assert [c(k, "m", k, {}, 0.0, 0) for k in ("x1", "x2", "x3")] == [{"r": "x1"}, {"r": "x2"}, {"r": "x3"}]
    assert chamadas == ["x2"], "só a chamada que tinha falhado vai ao modelo"
    try:
        e2.diario("teste", {"etapa": "teste", "modelo": "outro"})
        raise AssertionError("um diário de outra configuração não pode ser reaproveitado")
    except SystemExit:
        pass


if __name__ == "__main__":
    test_congelamento()
    test_filtros_do_estrato_a()
    test_ponta_a_ponta_com_modelo_falso()
    test_retomada()
    print("tudo ok")
