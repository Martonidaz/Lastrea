"""O caminho de uma pergunta, do texto à decisão, com as funções congeladas do experimento:

  1. busca      o recuperador da variante devolve os ids mais relevantes (até 20);
  2. contexto   as k = 5 primeiras e as vizinhas da mesma seção, até 6.000 caracteres (Indice.expandir);
  3. gulosa     uma chamada com T = 0 e semente 2026: é a resposta que o usuário recebe, se passar;
  4. controles  primeiro os que só olham a gulosa (a validação); se um barrar, a decisão está tomada;
  5. amostras   só se algum controle ligado precisar delas (a consistência): M chamadas com T = 0,7 e
                sementes 2027, 2028... (as mesmas do experimento);
  6. decisão    entrega se a gulosa respondeu e todos os controles ligados aprovaram.

O tipo de valor pedido (percentual, valor, prazo...), que a validação usa, vem do gabarito no teste de
equivalência; no chat, das regras de resposta/tipo_pedido.py sobre a pergunta e, se elas não reconhecerem
a pergunta, do valor que a própria resposta expressa.

A regra do passo 6 é a do `base.decidir`. A diferença é só de custo: o experimento fazia sempre as 6
chamadas, porque media tudo; aqui, uma abstenção ou uma resposta já barrada pela validação não espera as
amostras (5 chamadas a menos, cerca de 1,5 min na CPU). O teste de equivalência (testes/test_sistema.py)
confere que a decisão é a mesma do experimento nas 106 perguntas, nas quatro combinações de controles."""
import re
import time
from dataclasses import dataclass, field

from ..congelado import base
from . import tipo_pedido

SEMENTE = 2026          # gulosa: 2026; amostra a (0, 1, ..., M-1): 2027 + a, como no `base.responder`
TEMPERATURA = 0.7       # das amostras
N_BUSCA = 20            # quantos ids a busca devolve (o n padrão do `Indice.buscar`)
RE_ROTULO = re.compile(r"\s*\[?T(\d+)\]?\s*", re.IGNORECASE)     # "T2" ou "[T2]": o padrão do `base.validar`


@dataclass
class Resultado:
    pergunta: str
    entregou: bool
    resposta: str | None        # o valor como o modelo escreveu ("9h30"); None se não entregou
    citacao: dict | None        # a unidade citada, se entregou e a citação aponta para um trecho lido
    motivo: str | None          # None se entregou; senão "nao_consta", "falha_tecnica" ou o controle que barrou
    explicacao: str             # a frase para o usuário (nunca contém o valor barrado)
    tipo: str | None            # percentual, valor, prazo, horario, booleano ou numero
    s: float | None             # a consistência, se foi calculada
    controles: dict = field(default_factory=dict)      # nome do controle -> {"aprovou": ..., detalhes}
    contexto: list[str] = field(default_factory=list)  # ids das unidades lidas, na ordem T1, T2, ...
    busca: list[str] = field(default_factory=list)     # os ids que a busca devolveu (até 20); as k primeiras são as achadas
    gulosa: dict | None = None  # a saída lida da gulosa: vai para o registro, não para o usuário
    chamadas: int = 0           # chamadas ao LLM
    segundos: float = 0.0


def ler(resposta_crua: dict) -> dict | None:
    """Resposta crua do Ollama -> {status, resposta, citacao}, ou None se veio cortada ou fora do esquema."""
    return base.ler_saida({"conteudo": resposta_crua.get("message", {}).get("content", ""),
                           "done_reason": resposta_crua.get("done_reason")})


def citado(saida: dict, contexto: list[dict]) -> dict | None:
    """A unidade para a qual a citação ("T2") aponta, se ela estiver entre as lidas."""
    rotulo = RE_ROTULO.fullmatch(saida.get("citacao", ""))
    if rotulo and 1 <= int(rotulo.group(1)) <= len(contexto):
        return contexto[int(rotulo.group(1)) - 1]
    return None


def responder(pergunta: str, indice, recuperador, controles: list, chamar, tau: float, m: int = 5, k: int = 5,
              tipo: str | None = None) -> Resultado:
    """`tipo` vem do gabarito no teste de equivalência; no chat é None e sai da pergunta (ou da resposta)."""
    inicio = time.perf_counter()
    ids = recuperador.buscar(pergunta, n=N_BUSCA)                                          # 1
    contexto = [indice.unidades[indice.pos[i]] for i in indice.expandir(ids[:k])]          # 2
    usuario = base.mensagem(pergunta, contexto)                  # a pergunta + os trechos rotulados T1, T2...
    chamadas = 0

    def perguntar_ao_modelo(amostra: int) -> dict | None:        # amostra -1 = a gulosa
        nonlocal chamadas
        chamadas += 1
        temperatura = 0.0 if amostra < 0 else TEMPERATURA
        return ler(chamar(base.PROMPT, usuario, temperatura, SEMENTE + amostra + 1))

    if tipo is None:
        tipo = tipo_pedido.classificar(pergunta)                 # o tipo que a pergunta pede
    gulosa = perguntar_ao_modelo(-1)                                                       # 3
    responde = gulosa is not None and gulosa["status"] == "RESPONDE"
    if tipo is None and responde:
        tipo = base.inferir_tipo(gulosa["resposta"])             # a pergunta não diz: o que a resposta expressa

    resultados, barrou, s = {}, None, None
    if responde:
        for precisa_amostras in (False, True):                                             # 4 e 5
            grupo = [c for c in controles if c.precisa_amostras == precisa_amostras]
            if barrou or not grupo:
                continue
            amostras = [perguntar_ao_modelo(a) for a in range(m)] if precisa_amostras else []
            for c in grupo:
                aprovou, detalhes = c.avaliar(gulosa, amostras, tipo, contexto, tau, pergunta=pergunta)
                resultados[c.nome] = {"aprovou": aprovou, **detalhes}
                s = detalhes.get("s", s)
                if not aprovou:
                    barrou = c
                    break

    entregou = responde and barrou is None                                                 # 6
    if entregou:
        motivo = None
        explicacao = "; ".join(r["explicacao"] for r in resultados.values()) or "sem controle"
    elif gulosa is None:
        motivo, explicacao = "falha_tecnica", "a resposta do modelo veio cortada ou fora do formato"
    elif not responde:
        motivo, explicacao = "nao_consta", "o modelo não achou a resposta nos trechos da base"
    else:
        detalhe = resultados[barrou.nome]
        motivo = f"{barrou.nome}:{detalhe['motivo']}" if detalhe.get("motivo") else barrou.nome
        explicacao = detalhe["explicacao"]
    return Resultado(pergunta=pergunta, entregou=entregou, resposta=gulosa["resposta"] if entregou else None,
                     citacao=citado(gulosa, contexto) if entregou else None, motivo=motivo,
                     explicacao=explicacao, tipo=tipo, s=s, controles=resultados,
                     contexto=[u["id"] for u in contexto], busca=list(ids), gulosa=gulosa, chamadas=chamadas,
                     segundos=time.perf_counter() - inicio)
