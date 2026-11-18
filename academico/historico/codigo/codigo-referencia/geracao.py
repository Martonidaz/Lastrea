"""Gerador via Ollama com saída estruturada (format=). A gramática restringe os tokens,
mas um corte por num_predict ainda produz JSON incompleto: por isso done_reason é conferido."""
import json

ESQUEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["RESPONDE", "NAO_CONSTA", "PREMISSA_FALSA"]},
        "resposta": {"type": "string"},
        "dispositivos": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["status", "resposta", "dispositivos"],
}

INSTRUCAO = """Você responde perguntas sobre normativos do mercado de capitais brasileiro.
Use EXCLUSIVAMENTE o CONTEXTO fornecido. Responda em JSON com os campos:
- status: "RESPONDE" se o contexto contém a resposta; "NAO_CONSTA" se não contém;
  "PREMISSA_FALSA" se a pergunta pressupõe algo que o contexto contradiz ou que não existe.
- resposta: a resposta em uma ou duas frases, em português.
- dispositivos: lista dos dispositivos que fundamentam a resposta, no formato
  "Resolução CVM nº N, art. X, § Y, inciso Z" (omita níveis que não se aplicam).
Nunca cite dispositivo que não esteja no contexto."""


def montar_gerador(cliente, modelo: str, num_ctx: int, num_predict: int = 256):
    """Devolve gerar(pergunta, fragmentos, temperatura, semente) -> str JSON."""

    def gerar(pergunta: str, fragmentos: list[dict], temperatura: float, semente: int) -> str:
        contexto = "\n\n".join(f["texto"] for f in fragmentos) or "(sem contexto)"
        mensagens = [
            {"role": "system", "content": INSTRUCAO},
            {"role": "user", "content": f"CONTEXTO:\n{contexto}\n\nPERGUNTA: {pergunta}"},
        ]
        r = cliente.chat(model=modelo, messages=mensagens, format=ESQUEMA,
                         options={"temperature": temperatura, "seed": semente,
                                  "num_ctx": num_ctx, "num_predict": num_predict})
        if r.get("done_reason") == "length":          # cortado por num_predict: falha técnica
            return json.dumps({"status": "FALHA", "motivo": "num_predict"})
        return r["message"]["content"]

    return gerar


FALHA = {"status": "FALHA", "resposta": "", "dispositivos": [], "invalida": True}


def ler(saida: str) -> dict:
    """Converte a saída em dict. Saída inválida ou cortada vira FALHA (falha técnica, que
    é contada à parte e NÃO como recusa do gerador)."""
    try:
        d = json.loads(saida)
        assert d["status"] in ("RESPONDE", "NAO_CONSTA", "PREMISSA_FALSA")
        assert isinstance(d["resposta"], str)
        assert isinstance(d["dispositivos"], list) and all(isinstance(x, str) for x in d["dispositivos"])
        return d
    except (json.JSONDecodeError, KeyError, AssertionError, TypeError):
        return dict(FALHA)
