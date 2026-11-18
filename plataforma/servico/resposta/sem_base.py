"""O modelo sozinho, sem a base (o LLM puro; B0 no experimento): a configuração que mostra o que o modelo sabe sem
nenhuma fonte. Entrou no chat em 19/11/2026 (Fluxo 3D, etapa 1; a P5 do docs/27), para a banca ver as cinco variantes
do TCC ao vivo.

É a chamada "sem_base" do `base.responder` congelado (pesquisa/estudo1/base.py, linha 816): o PROMPT_SEM_BASE, a
mensagem só com a pergunta (`base.mensagem(pergunta, [])`), temperatura 0 e a semente 2026, a mesma da gulosa. A
decisão é a do B0 no `avaliar.julgar` (linha 96): entrega se o modelo disse RESPONDE. Não há busca, trecho, citação
nem portão: nada liga a resposta a uma fonte, e o texto do chat diz isso (api/formato.py).

Por que um arquivo à parte, e não uma opção do `responder()`: o responder.py não muda (ele busca sempre, e o
testes/test_sistema.py prova a equivalência dele nas 106 perguntas); este caminho tem uma chamada só."""
import time

from plataforma.congelado import base
from plataforma.servico.resposta import tipo_pedido
from plataforma.servico.resposta.responder import SEMENTE, Resultado, ler

AVISO = "Perguntando ao modelo sozinho, sem a base: ele responde com o que sabe, sem trechos para citar."


def responder_sem_base(pergunta: str, chamar, aviso=None) -> Resultado:
    """Uma chamada ao modelo, sem busca. `chamar(sistema, usuario, temperatura, semente)` é o mesmo do `responder`;
    `aviso(frase)`, opcional, recebe o andamento (o chat e o Fluxo 3D o mostram)."""
    inicio = time.perf_counter()
    if aviso:
        aviso(AVISO)
    saida = ler(chamar(base.PROMPT_SEM_BASE, base.mensagem(pergunta, []), 0.0, SEMENTE))
    segundos = time.perf_counter() - inicio
    entregou = saida is not None and saida["status"] == "RESPONDE"
    tipo = tipo_pedido.classificar(pergunta)
    if tipo is None and entregou:
        tipo = base.inferir_tipo(saida["resposta"])
    if entregou:
        motivo, explicacao = None, "sem a base: o modelo respondeu com o que sabe, e nada liga a resposta a uma fonte"
    elif saida is None:
        motivo, explicacao = "falha_tecnica", "a resposta do modelo veio cortada ou fora do formato"
    else:
        motivo, explicacao = "nao_consta", "o modelo, sem a base, disse que não sabe"
    return Resultado(pergunta=pergunta, entregou=entregou, resposta=saida["resposta"] if entregou else None,
                     citacao=None, motivo=motivo, explicacao=explicacao, tipo=tipo, s=None, controles={},
                     contexto=[], busca=[], gulosa=saida, chamadas=1, segundos=segundos,
                     etapas={"gulosa": round(segundos, 3)})
