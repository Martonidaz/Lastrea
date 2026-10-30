"""Governança de dados da Lastrea: a ficha de cada fonte, as verificações de dados de cada camada, a retenção do
registro de consultas e os direitos de quem perguntou (LGPD).

    python -m sistema.governanca ficha                      cada fonte: dono, recorte, vigência e quando revisar
    python -m sistema.governanca verificar                  as verificações de dados, camada por camada
    python -m sistema.governanca retencao                   quantas consultas passaram do prazo (não apaga nada)
    python -m sistema.governanca retencao --aplicar         apaga as que passaram do prazo
    python -m sistema.governanca exportar EMAIL [--saida ARQ]   as consultas de uma pessoa, em JSON
    python -m sistema.governanca apagar EMAIL --confirmar   apaga as consultas de uma pessoa

(na raiz do repositório). As regras vêm de sistema/politica_de_dados.json: a política como dado, que o Git versiona.

Por que isto existe. Na engenharia de dados, governança é saber de onde cada dado veio, quem responde por ele,
até quando ele vale e quem pode vê-lo. O experimento já guarda a origem (o SHA-256 de cada arquivo na bronze, a
fonte de cada unidade); aqui o sistema em uso confere isso a cada subida e o mostra no painel:

  - a ficha da fonte (o catálogo): o dono, a classificação, o recorte, a data em que a vigência foi conferida e
    a data em que precisa ser conferida de novo; uma fonte vencida vira alerta (sistema/observabilidade.py);
  - as verificações de dados por camada, as mesmas ideias dos "testes unitários de dados" de Schelter et al.
    (2018), citados no TCC: o arquivo da landing é o do manifesto, a silver é a soma da gold com a quarentena,
    cada unidade aponta para a versão certa da fonte, os vetores têm norma 1, e toda citação gravada no registro
    aponta para uma unidade publicada (integridade referencial);
  - a retenção e os direitos do titular: o registro guarda e-mails e perguntas, que são dados pessoais.

Nada aqui muda a base de conhecimento: as camadas do experimento só são lidas. O que pode apagar é só o registro
de consultas do sistema, e cada apagamento fica na trilha de auditoria."""
import argparse
import hashlib
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from .camadas import ArmazenamentoLocal
from .configuracao import PASTA, carregar
from .congelado import base

POLITICA = PASTA / "politica_de_dados.json"


def politica(arquivo: Path = POLITICA) -> dict:
    return json.loads(Path(arquivo).read_text(encoding="utf-8"))


def pseudonimo(email: str | None) -> str | None:
    """Um nome que identifica a mesma pessoa sem revelar quem ela é: os 12 primeiros caracteres do SHA-256 do
    e-mail em minúsculas. Serve para contar e auditar sem guardar o e-mail."""
    if not email:
        return None
    return "pessoa:" + hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------------------------------------- a ficha das fontes
def ficha_das_fontes(armazenamento, pol: dict, hoje: date | None = None) -> list[dict]:
    """O catálogo das fontes: o que o manifesto da bronze registrou e o que a política diz de cada uma.
    `situacao`: "em dia", "revisar em breve" (faltam até `fonte_revisar_aviso_dias`) ou "vencida"."""
    hoje = hoje or date.today()
    aviso = pol["alertas"]["fonte_revisar_aviso_dias"]
    publicadas, quarentena = {}, {}
    try:                                     # uma gold corrompida não derruba a ficha: as contagens ficam vazias
        for u in armazenamento.unidades_publicadas():
            publicadas[u["fonte"]] = publicadas.get(u["fonte"], 0) + 1
        for u in armazenamento.quarentena():
            quarentena[u["fonte"]] = quarentena.get(u["fonte"], 0) + 1
    except (Exception, SystemExit):          # as verificações de dados mostram o que houve
        publicadas, quarentena = {}, {}
    ficha = []
    for f, e in sorted({e["fonte"]: e for e in armazenamento.manifesto()}.items()):
        regra = pol["fontes"].get(f, {})
        conferida = date.fromisoformat(e["vigencia_conferida_em"]) if e.get("vigencia_conferida_em") else None
        prazo = regra.get("revisar_a_cada_dias")
        vence = conferida + timedelta(days=prazo) if conferida and prazo else None
        faltam = (vence - hoje).days if vence else None
        situacao = ("sem regra" if faltam is None else "vencida" if faltam < 0
                    else "revisar em breve" if faltam <= aviso else "em dia")
        ficha.append({"fonte": f, "nome": e["nome"], "dono": regra.get("dono"), "classificacao": regra.get("classificacao"),
                      "recorte": regra.get("recorte"), "url": e["url"], "arquivo": e["arquivo"], "formato": e["tipo"],
                      "sha256": e["sha256"], "capturado_em": e.get("capturado_em"),
                      "conferida_em": e.get("vigencia_conferida_em"), "revisar_a_cada_dias": prazo,
                      "por_que": regra.get("por_que"), "revisar_ate": vence.isoformat() if vence else None,
                      "faltam_dias": faltam, "situacao": situacao,
                      "unidades": publicadas.get(f, 0), "quarentena": quarentena.get(f, 0)})
    return ficha


# ----------------------------------------------------------------------------- as verificações de dados por camada
def _sha256(arquivo: Path) -> str:
    h = hashlib.sha256()
    with open(arquivo, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def verificacoes(armazenamento, registro=None) -> list[dict]:
    """Cada verificação: {camada, nome, ok, detalhe}. Só leitura.

    Um dado corrompido (um arquivo cortado, ilegível ou apagado) é exatamente o que estas verificações existem para
    relatar: por isso nenhuma delas levanta erro. Se um arquivo nem abre, a verificação dele sai com ok=False e o
    erro no detalhe, e as que dependem dele também (doc 21, A9). A gold é lida aqui sem a trava do `camadas.py`
    (que para o programa quando o hash dos ids não bate), e o hash vira uma verificação a mais."""
    resultado = []

    def conferir(camada: str, nome: str, ok: bool, detalhe: str) -> None:
        resultado.append({"camada": camada, "nome": nome, "ok": bool(ok), "detalhe": detalhe})

    def tentar(camada: str, nome: str, passo):
        """Roda `passo`; se o dado nem abrir, registra a falha e devolve None (quem depende dele também falha)."""
        try:
            return passo()
        except (Exception, SystemExit) as erro:                # SystemExit: as travas do código congelado
            conferir(camada, nome, False, f"não deu para ler: {type(erro).__name__}: {erro}"[:400])
            return None

    dados = Path(armazenamento.dados)
    manifesto = tentar("Bronze", "o manifesto da bronze abre", lambda: {e["fonte"]: e for e in armazenamento.manifesto()})

    # Landing: cada original é o que a bronze registrou (a prova de qual versão foi processada)
    if manifesto is not None:
        errados = []
        for f, e in sorted(manifesto.items()):
            arquivo = dados / "landing" / e["arquivo"]
            if not arquivo.exists() or _sha256(arquivo) != e["sha256"]:
                errados.append(e["arquivo"])
        conferir("Landing", "o SHA-256 de cada original é o do manifesto", not errados,
                 f"{len(manifesto)} arquivos conferidos" if not errados else "diferente ou ausente: " + ", ".join(errados))

        # Bronze: o manifesto está completo (sem isso, não há proveniência)
        campos = ("fonte", "nome", "url", "arquivo", "sha256", "vigencia_conferida_em", "extrator")
        incompletos = [f for f, e in manifesto.items() if any(not e.get(c) for c in campos)]
        conferir("Bronze", "o manifesto tem fonte, URL, hash, vigência e extrator de cada ingestão", not incompletos,
                 f"{len(manifesto)} fontes completas" if not incompletos else "incompletas: " + ", ".join(incompletos))

    # Silver: esquema único, ids únicos, e cada unidade aponta para a versão da fonte que está no manifesto
    silver = tentar("Silver", "a silver abre", lambda: base.ler_jsonl(dados / "silver" / "unidades.jsonl"))
    ids = None
    if silver is not None:
        obrigatorios = ("id", "fonte", "nome_fonte", "secao", "titulo", "texto", "ordem", "vigencia", "_fonte_sha256")
        fora = [u.get("id", "?") for u in silver if any(c not in u for c in obrigatorios)]
        conferir("Silver", "toda unidade segue o esquema único", not fora,
                 f"{len(silver)} unidades com os {len(obrigatorios)} campos" if not fora else f"fora do esquema: {fora[:5]}")
        ids = [u.get("id") for u in silver]
        repetidos = sorted({i for i in ids if ids.count(i) > 1}, key=str)
        conferir("Silver", "os ids das unidades são únicos", not repetidos,
                 f"{len(ids)} ids distintos" if not repetidos else f"repetidos: {repetidos[:5]}")
        if manifesto is not None:
            orfas = [u.get("id") for u in silver if manifesto.get(u.get("fonte"), {}).get("sha256") != u.get("_fonte_sha256")]
            conferir("Silver", "cada unidade veio da versão da fonte que está no manifesto (proveniência)", not orfas,
                     "todas apontam para o SHA-256 registrado" if not orfas else f"de outra versão: {orfas[:5]}")

    # Gold: o que a publicação gravou (indice.json), a reconciliação e os vetores
    info = tentar("Gold", "o registro da publicação (gold/indice.json) abre", armazenamento.indice_info)
    gold = tentar("Gold", "a gold publicada abre", lambda: base.ler_jsonl(dados / "gold" / "unidades.jsonl"))
    quarentena = tentar("Gold", "a quarentena abre", armazenamento.quarentena)
    ids_gold = None
    if gold is not None:
        ids_gold = {u.get("id") for u in gold}
        if info is not None:
            atual = base.sha12("\n".join(str(u.get("id")) for u in gold))
            conferir("Gold", "o hash dos ids da gold é o que a publicação gravou", atual == info.get("ids_sha"),
                     f"{len(gold)} unidades; hash {atual}" + ("" if atual == info.get("ids_sha") else
                                                              f", e a publicação gravou {info.get('ids_sha')}"))
    if gold is not None and quarentena is not None and ids is not None:
        ids_quar = {u.get("id") for u in quarentena}
        conferir("Gold", "reconciliação: silver = gold + quarentena, sem sobra nem falta",
                 set(ids) == ids_gold | ids_quar and not ids_gold & ids_quar,
                 f"{len(silver)} = {len(gold)} + {len(quarentena)}")
    if quarentena is not None:
        sem_motivo = [u.get("id") for u in quarentena if not u.get("motivo")]
        conferir("Gold", "toda unidade retida tem o motivo", not sem_motivo,
                 "; ".join(f"{u['id']}: {u.get('motivo')}" for u in quarentena) if not sem_motivo else f"sem motivo: {sem_motivo}")
    vetores = tentar("Gold", "um vetor de norma 1 por unidade publicada", lambda: np.load(dados / "gold" / "embeddings.npy"))
    if vetores is not None and info is not None:
        normas = np.linalg.norm(vetores, axis=1) if vetores.ndim == 2 and len(vetores) else np.array([0.0])
        conferir("Gold", "um vetor de norma 1 por unidade publicada",
                 vetores.shape == (info.get("unidades"), info.get("dimensao")) and bool(np.allclose(normas, 1, atol=1e-3)),
                 f"{' × '.join(map(str, vetores.shape))}; normas de {normas.min():.4f} a {normas.max():.4f}")

    # Registro (o consumo): toda citação entregue aponta para uma unidade publicada
    if registro is not None:
        citadas = tentar("Registro", "o registro de consultas abre",
                         lambda: [r for r in registro.ultimas(100000) if r.get("citacao")])
        if citadas is not None:
            if ids_gold is None:
                conferir("Registro", "integridade referencial: toda citação entregue aponta para uma unidade publicada",
                         False, "não deu para conferir: a gold não abriu")
            else:
                quebradas = sorted({r["citacao"] for r in citadas if r["citacao"] not in ids_gold})
                conferir("Registro", "integridade referencial: toda citação entregue aponta para uma unidade publicada",
                         not quebradas, f"{len(citadas)} citações conferidas" if not quebradas else f"sem unidade: {quebradas[:5]}")
    return resultado


# ------------------------------------------------------------------------------------- retenção e titulares (LGPD)
def limite_da_retencao(pol: dict, agora: datetime | None = None) -> str:
    """A data (ISO, UTC) antes da qual uma consulta já passou do prazo de retenção."""
    agora = agora or datetime.now(timezone.utc)
    return (agora - timedelta(days=pol["registro_de_consultas"]["retencao_dias"])).isoformat(timespec="seconds")


def exportar_titular(registro, email: str, quem: str) -> dict:
    """Tudo o que o registro guarda de uma pessoa (LGPD, art. 18, II: o acesso), com a ação na auditoria. O mesmo
    para o terminal e o painel (doc 21, M10)."""
    email = (email or "").strip().lower()
    linhas = registro.exportar_usuario(email)
    registro.auditar(quem, "exportar", email, {"consultas": len(linhas)})
    return {"email": email, "exportado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "politica": "sistema/politica_de_dados.json", "consultas": linhas}


AVISO_DO_CHAT = ("As consultas saíram do registro da Lastrea. As conversas desta pessoa e as avaliações (👍/👎) "
                 "ficam no banco do Open WebUI, que a Lastrea só lê: apague-as no chat (Painel do administrador › "
                 "Usuários › a conta › apagar), e o próprio usuário pode apagar as conversas dele.")


def apagar_titular(registro, email: str, quem: str, confirmar: bool) -> dict:
    """Apaga as consultas de uma pessoa (LGPD, art. 18, VI: a eliminação). Sem `confirmar`, só conta. Na auditoria,
    a pessoa passa a aparecer só pelo pseudônimo."""
    email = (email or "").strip().lower()
    if not confirmar:
        return {"email": email, "seriam_apagadas": len(registro.exportar_usuario(email)), "apagadas": 0}
    apagadas = registro.apagar_usuario(email, pseudonimo(email))
    registro.auditar(quem, "apagar", pseudonimo(email), {"consultas": apagadas})
    return {"email": email, "apagadas": apagadas, "aviso": AVISO_DO_CHAT}


def aplicar_retencao(registro, pol: dict, quem: str, aplicar: bool) -> dict:
    """Conta (ou, com `aplicar`, apaga) as consultas que passaram do prazo da política de dados."""
    limite = limite_da_retencao(pol)
    if not aplicar:
        return {"antes_de": limite, "passaram": registro.contar_antes(limite), "apagadas": 0}
    apagadas = registro.apagar_antes(limite)
    registro.auditar(quem, "retencao", None, {"antes_de": limite, "apagadas": apagadas})
    return {"antes_de": limite, "passaram": 0, "apagadas": apagadas}


def saida_permitida(arquivo: Path) -> bool:
    """Um arquivo com dados pessoais pode ir para `arquivo`? Não, se cair dentro do repositório fora de
    sistema/dados: o Git o veria e um commit o levaria ao GitHub (doc 21, B28)."""
    arquivo, raiz = Path(arquivo).resolve(), PASTA.parent.resolve()
    if not arquivo.is_relative_to(raiz):
        return True
    return arquivo.is_relative_to((PASTA / "dados").resolve())


def main(argumentos: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m sistema.governanca", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("ficha")
    sub.add_parser("verificar")
    r = sub.add_parser("retencao")
    r.add_argument("--aplicar", action="store_true", help="apaga de fato (sem isto, só conta)")
    e = sub.add_parser("exportar")
    e.add_argument("email")
    e.add_argument("--saida", type=Path)
    a = sub.add_parser("apagar")
    a.add_argument("email")
    a.add_argument("--confirmar", action="store_true", help="sem isto, só conta quantas seriam apagadas")
    args = p.parse_args(argumentos)

    from .registro import Registro                    # aqui, para o módulo ser importado sem abrir o banco
    cfg, pol = carregar(), politica()
    armazenamento = ArmazenamentoLocal(cfg.dados)
    if args.comando == "ficha":
        for f in ficha_das_fontes(armazenamento, pol):
            print(f"{f['fonte']:9} {f['situacao']:17} conferida em {f['conferida_em']}, revisar até {f['revisar_ate']} "
                  f"({f['dono']}; {f['unidades']} unidades, {f['quarentena']} na quarentena)")
        return 0
    registro = Registro(cfg.banco)
    if args.comando == "verificar":
        falhas = 0
        for v in verificacoes(armazenamento, registro):
            falhas += not v["ok"]
            print(f"{'ok    ' if v['ok'] else 'FALHOU'} {v['camada']:9} {v['nome']}: {v['detalhe']}")
        return 1 if falhas else 0
    if args.comando == "retencao":
        r = aplicar_retencao(registro, pol, "terminal", args.aplicar)
        dias = pol["registro_de_consultas"]["retencao_dias"]
        if not args.aplicar:
            print(f"{r['passaram']} consultas são anteriores a {r['antes_de'][:10]} (prazo de {dias} dias); "
                  "para apagar: --aplicar")
        else:
            print(f"{r['apagadas']} consultas apagadas (anteriores a {r['antes_de'][:10]})")
        return 0
    if args.comando == "exportar":
        if args.saida and not saida_permitida(args.saida):
            print(f"Não gravei: {args.saida} fica dentro do repositório, onde o Git veria os dados pessoais. Use uma "
                  "pasta fora dele ou sistema\\dados\\ (fora do Git).", file=sys.stderr)
            return 2
        r = exportar_titular(registro, args.email, "terminal")
        texto = json.dumps(r, ensure_ascii=False, indent=2)
        if args.saida:
            args.saida.write_text(texto, encoding="utf-8")
            print(f"{len(r['consultas'])} consultas de {r['email']} gravadas em {args.saida}")
        else:
            print(texto)
        return 0
    r = apagar_titular(registro, args.email, "terminal", args.confirmar)
    if not args.confirmar:
        print(f"{r['seriam_apagadas']} consultas de {r['email']} seriam apagadas; para apagar: --confirmar (não tem volta)")
        return 0
    print(f"{r['apagadas']} consultas de {r['email']} apagadas. {r['aviso']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
