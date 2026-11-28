"""Governança de dados da Lastrea: a ficha de cada fonte, as verificações de dados de cada camada, a retenção do
registro de consultas e os direitos de quem perguntou (LGPD).

    python -m lastrea.governance ficha                      cada fonte: dono, recorte, vigência e quando revisar
    python -m lastrea.governance verificar                  as verificações de dados, camada por camada
    python -m lastrea.governance retencao                   quantas consultas passaram do prazo (não apaga nada)
    python -m lastrea.governance retencao --aplicar         apaga as que passaram do prazo
    python -m lastrea.governance exportar EMAIL [--saida ARQ]   as consultas de uma pessoa, em JSON
    python -m lastrea.governance apagar EMAIL --confirmar   apaga as consultas de uma pessoa

(em C:\\Lastrea\\lastrea, a pasta do repositório). As regras vêm de lastrea/domain/brokerage/data_policy.json: a política como dado, que o Git versiona.

Por que isto existe. Na engenharia de dados, governança é saber de onde cada dado veio, quem responde por ele,
até quando ele vale e quem pode vê-lo. O experimento já guarda a origem (o SHA-256 de cada arquivo na bronze, a
fonte de cada unidade); aqui o sistema em uso confere isso a cada subida e o mostra no painel:

  - a ficha da fonte (o catálogo): o dono, a classificação, o recorte, a data em que a vigência foi conferida e
    a data em que precisa ser conferida de novo; uma fonte vencida vira alerta (lastrea/observability/__init__.py);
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
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from lastrea import paths
from lastrea.configuration import carregar
from lastrea.layers import ArmazenamentoLocal

POLITICA = paths.PACOTE / "domain" / "brokerage" / "data_policy.json"  # a política é do domínio, não da plataforma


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
    try:  # uma gold corrompida não derruba a ficha: as contagens ficam vazias
        for u in armazenamento.unidades_publicadas():
            publicadas[u["fonte"]] = publicadas.get(u["fonte"], 0) + 1
        for u in armazenamento.quarentena():
            quarentena[u["fonte"]] = quarentena.get(u["fonte"], 0) + 1
    except (Exception, SystemExit):  # as verificações de dados mostram o que houve
        publicadas, quarentena = {}, {}
    ficha = []
    for f, e in sorted({e["fonte"]: e for e in armazenamento.manifesto()}.items()):
        regra = pol["fontes"].get(f, {})
        conferida = date.fromisoformat(e["vigencia_conferida_em"]) if e.get("vigencia_conferida_em") else None
        prazo = regra.get("revisar_a_cada_dias")
        vence = conferida + timedelta(days=prazo) if conferida and prazo else None
        faltam = (vence - hoje).days if vence else None
        situacao = (
            "sem regra"
            if faltam is None
            else "vencida"
            if faltam < 0
            else "revisar em breve"
            if faltam <= aviso
            else "em dia"
        )
        ficha.append(
            {
                "fonte": f,
                "nome": e["nome"],
                "dono": regra.get("dono"),
                "dominio": regra.get("dominio"),
                "classificacao": regra.get("classificacao"),
                "recorte": regra.get("recorte"),
                "url": e["url"],
                "arquivo": e["arquivo"],
                "formato": e["tipo"],
                "sha256": e["sha256"],
                "capturado_em": e.get("capturado_em"),
                "conferida_em": e.get("vigencia_conferida_em"),
                "revisar_a_cada_dias": prazo,
                "por_que": regra.get("por_que"),
                "revisar_ate": vence.isoformat() if vence else None,
                "faltam_dias": faltam,
                "situacao": situacao,
                "unidades": publicadas.get(f, 0),
                "quarentena": quarentena.get(f, 0),
            }
        )
    return ficha


# ----------------------------------------------------------------------------- as verificações de dados por camada
# Os portões das camadas moram em lastrea/gates/data.py (TCC 18); a governança os reexporta.
from lastrea.gates.data import _sha256, verificacoes  # noqa: E402,F401


# ------------------------------------------------------------------------------------- retenção e titulares (LGPD)
def limite_da_retencao(pol: dict, agora: datetime | None = None) -> str:
    """A data (ISO, UTC) antes da qual uma consulta já passou do prazo de retenção."""
    agora = agora or datetime.now(UTC)
    return (agora - timedelta(days=pol["registro_de_consultas"]["retencao_dias"])).isoformat(timespec="seconds")


def exportar_titular(registro, email: str, quem: str) -> dict:
    """Tudo o que o registro guarda de uma pessoa (LGPD, art. 18, II: o acesso), com a ação na auditoria. O mesmo
    para o terminal e o painel (doc 21, M10)."""
    email = (email or "").strip().lower()
    linhas = registro.exportar_usuario(email)
    registro.auditar(quem, "exportar", email, {"consultas": len(linhas)})
    return {
        "email": email,
        "exportado_em": datetime.now(UTC).isoformat(timespec="seconds"),
        "politica": "lastrea/domain/brokerage/data_policy.json",
        "consultas": linhas,
    }


AVISO_DO_CHAT = (
    "As consultas saíram do registro da Lastrea. As conversas desta pessoa e as avaliações (👍/👎) "
    "ficam no banco do Open WebUI, que a Lastrea só lê: apague-as no chat (Painel do administrador › "
    "Usuários › a conta › apagar), e o próprio usuário pode apagar as conversas dele."
)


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
    lastrea/data: o Git o veria e um commit o levaria ao GitHub (doc 21, B28)."""
    arquivo, raiz = Path(arquivo).resolve(), paths.RAIZ.resolve()
    if not arquivo.is_relative_to(raiz):
        return True
    return arquivo.is_relative_to(paths.DADOS.resolve())


def main(argumentos: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m lastrea.governance", description=__doc__.splitlines()[0])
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

    from lastrea.lineage.registry import Registro  # aqui, para o módulo ser importado sem abrir o banco

    cfg, pol = carregar(), politica()
    armazenamento = ArmazenamentoLocal(cfg.dados)
    if args.comando == "ficha":
        for f in ficha_das_fontes(armazenamento, pol):
            print(
                f"{f['fonte']:9} {f['situacao']:17} conferida em {f['conferida_em']}, revisar até {f['revisar_ate']} "
                f"({f['dono']}; {f['unidades']} unidades, {f['quarentena']} na quarentena)"
            )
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
            print(
                f"{r['passaram']} consultas são anteriores a {r['antes_de'][:10]} (prazo de {dias} dias); "
                "para apagar: --aplicar"
            )
        else:
            print(f"{r['apagadas']} consultas apagadas (anteriores a {r['antes_de'][:10]})")
        return 0
    if args.comando == "exportar":
        if args.saida and not saida_permitida(args.saida):
            print(
                f"Não gravei: {args.saida} fica dentro do repositório, onde o Git veria os dados pessoais. Use uma "
                "pasta fora dele ou data\\ (fora do Git).",
                file=sys.stderr,
            )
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
        print(
            f"{r['seriam_apagadas']} consultas de {r['email']} seriam apagadas; para apagar: --confirmar (não tem volta)"
        )
        return 0
    print(f"{r['apagadas']} consultas de {r['email']} apagadas. {r['aviso']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
