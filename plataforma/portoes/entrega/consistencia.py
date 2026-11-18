"""C1, a consistência entre amostras: o modelo responde de novo M vezes com T = 0,7; s é a fração das M
amostras com o mesmo valor (normalizado) da resposta gulosa. Passa se s ≥ τ. As contas são as do código
congelado (base.canonico, base.consistencia, base.entropia_semantica), na mesma ordem do `base.decidir`."""
from plataforma.congelado import base


class Consistencia:
    nome = "consistencia"
    descricao = "Consistência (C): o modelo responde mais M vezes (temperatura 0,7); passa se a fração que repete a resposta for pelo menos τ"
    precisa_amostras = True

    def avaliar(self, gulosa, amostras, tipo, contexto, tau, pergunta=""):
        tipo = tipo or "numero"                                # como no `perguntar` congelado
        c_g = base.canonico(gulosa, tipo)                      # ex.: "hora:09:30"
        c_a = [base.canonico(a, tipo) for a in amostras]
        s = base.consistencia(c_g, c_a)
        iguais = sum(c == c_g for c in c_a)
        aprovou = s >= tau - 1e-9                              # a mesma tolerância do `decidir` congelado
        sinal = "≥" if aprovou else "<"
        return aprovou, {"s": s, "entropia": base.entropia_semantica(c_a), "iguais": iguais, "m": len(c_a),
                         "explicacao": f"{iguais} de {len(c_a)} amostras repetiram o valor da resposta "
                                       f"(s = {s:.0%} {sinal} τ = {tau:.0%})"}
