"""C2, a validação estrutural: V1 a resposta é um valor do tipo pedido; V2 a citação aponta para um trecho que
o modelo leu; V3 o valor está no trecho citado. É o `base.validar` congelado; aqui só se acrescenta a frase
que o usuário lê quando a resposta é barrada."""
from plataforma.congelado import base

PEDIDO = {"percentual": "um percentual", "valor": "um valor em reais", "prazo": "um prazo", "horario": "um horário",
          "booleano": "sim ou não", "numero": "um número"}
EXPLICACAO = {
    "formato": "a pergunta pede {pedido}, e a resposta do modelo não veio nesse formato (regra V1)",
    "formato_sem_tipo": "a resposta do modelo não é um valor curto (percentual, valor, prazo, horário, número ou "
                        "sim/não) (regra V1)",
    "citacao_inexistente": "a resposta não cita nenhum dos trechos que o modelo leu (regra V2)",
    "sem_ancoragem": "o valor da resposta não aparece no trecho que ela cita (regra V3)",
}


class Validacao:
    nome = "validacao"
    descricao = "C2: formato do valor (V1), a citação existe (V2) e o valor está no trecho citado (V3)"
    precisa_amostras = False                 # olha só a resposta gulosa: decide antes de qualquer amostra

    def avaliar(self, gulosa, amostras, tipo, contexto, tau, pergunta=""):
        motivo = base.validar(gulosa, tipo or "numero", contexto)   # None = as três regras passaram
        if motivo is None:
            return True, {"motivo": None, "explicacao": "formato, citação e ancoragem conferidos"}
        chave = "formato_sem_tipo" if motivo == "formato" and tipo is None else motivo
        return False, {"motivo": motivo, "explicacao": EXPLICACAO[chave].format(pedido=PEDIDO.get(tipo))}
