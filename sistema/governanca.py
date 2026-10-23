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
    for u in armazenamento.unidades_publicadas():
        publicadas[u["fonte"]] = publicadas.get(u["fonte"], 0) + 1
    for u in armazenamento.quarentena():
        quarentena[u["fonte"]] = quarentena.get(u["fonte"], 0) + 1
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
    """Cada verificação: {camada, nome, ok, detalhe}. Só leitura."""
    resultado = []

    def conferir(camada: str, nome: str, ok: bool, detalhe: str) -> None:
        resultado.append({"camada": camada, "nome": nome, "ok": bool(ok), "detalhe": detalhe})

    dados = Path(armazenamento.dados)
    manifesto = {e["fonte"]: e for e in armazenamento.manifesto()}

    # Landing: cada original é o que a bronze registrou (a prova de qual versão foi processada)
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
    silver = base.ler_jsonl(dados / "silver" / "unidades.jsonl")
    obrigatorios = ("id", "fonte", "nome_fonte", "secao", "titulo", "texto", "ordem", "vigencia", "_fonte_sha256")
    fora = [u.get("id", "?") for u in silver if any(c not in u for c in obrigatorios)]
    conferir("Silver", "toda unidade segue o esquema único", not fora,
             f"{len(silver)} unidades com os {len(obrigatorios)} campos" if not fora else f"fora do esquema: {fora[:5]}")
    ids = [u["id"] for u in silver]
    repetidos = sorted({i for i in ids if ids.count(i) > 1})
    conferir("Silver", "os ids das unidades são únicos", not repetidos,
             f"{len(ids)} ids distintos" if not repetidos else f"repetidos: {repetidos[:5]}")
    orfas = [u["id"] for u in silver if manifesto.get(u["fonte"], {}).get("sha256") != u["_fonte_sha256"]]
    conferir("Silver", "cada unidade veio da versão da fonte que está no manifesto (proveniência)", not orfas,
             "todas apontam para o SHA-256 registrado" if not orfas else f"de outra versão: {orfas[:5]}")

    # Gold: a reconciliação e o índice
    gold, quarentena = armazenamento.unidades_publicadas(), armazenamento.quarentena()
    ids_gold, ids_quar = {u["id"] for u in gold}, {u["id"] for u in quarentena}
    conferir("Gold", "reconciliação: silver = gold + quarentena, sem sobra nem falta",
             set(ids) == ids_gold | ids_quar and not ids_gold & ids_quar,
             f"{len(silver)} = {len(gold)} + {len(quarentena)}")
    sem_motivo = [u["id"] for u in quarentena if not u.get("motivo")]
    conferir("Gold", "toda unidade retida tem o motivo", not sem_motivo,
             "; ".join(f"{u['id']}: {u.get('motivo')}" for u in quarentena) if not sem_motivo else f"sem motivo: {sem_motivo}")
    info = armazenamento.indice_info()
    vetores = np.load(dados / "gold" / "embeddings.npy")
    normas = np.linalg.norm(vetores, axis=1)
    conferir("Gold", "um vetor de norma 1 por unidade publicada",
             vetores.shape == (info["unidades"], info["dimensao"]) and bool(np.allclose(normas, 1, atol=1e-3)),
             f"{vetores.shape[0]} × {vetores.shape[1]}; normas de {normas.min():.4f} a {normas.max():.4f}")

    # Registro (o consumo): toda citação entregue aponta para uma unidade publicada
    if registro is not None:
        citadas = [r for r in registro.ultimas(100000) if r.get("citacao")]
        quebradas = sorted({r["citacao"] for r in citadas if r["citacao"] not in ids_gold})
        conferir("Registro", "integridade referencial: toda citação entregue aponta para uma unidade publicada",
                 not quebradas, f"{len(citadas)} citações conferidas" if not quebradas else f"sem unidade: {quebradas[:5]}")
    return resultado


# ------------------------------------------------------------------------------------- retenção e titulares (LGPD)
def limite_da_retencao(pol: dict, agora: datetime | None = None) -> str:
    """A data (ISO, UTC) antes da qual uma consulta já passou do prazo de retenção."""
    agora = agora or datetime.now(timezone.utc)
    return (agora - timedelta(days=pol["registro_de_consultas"]["retencao_dias"])).isoformat(timespec="seconds")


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
        limite = limite_da_retencao(pol)
        n = registro.contar_antes(limite)
        dias = pol["registro_de_consultas"]["retencao_dias"]
        if not args.aplicar:
            print(f"{n} consultas são anteriores a {limite[:10]} (prazo de {dias} dias); para apagar: --aplicar")
            return 0
        apagadas = registro.apagar_antes(limite)
        registro.auditar("terminal", "retencao", None, {"antes_de": limite, "apagadas": apagadas})
        print(f"{apagadas} consultas apagadas (anteriores a {limite[:10]})")
        return 0
    if args.comando == "exportar":
        linhas = registro.exportar_usuario(args.email)
        texto = json.dumps({"email": args.email, "exportado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "consultas": linhas}, ensure_ascii=False, indent=2)
        registro.auditar("terminal", "exportar", args.email, {"consultas": len(linhas)})
        if args.saida:
            args.saida.write_text(texto, encoding="utf-8")
            print(f"{len(linhas)} consultas de {args.email} gravadas em {args.saida}")
        else:
            print(texto)
        return 0
    n = len(registro.exportar_usuario(args.email))
    if not args.confirmar:
        print(f"{n} consultas de {args.email} seriam apagadas; para apagar: --confirmar (não tem volta)")
        return 0
    apagadas = registro.apagar_usuario(args.email, pseudonimo(args.email))
    registro.auditar("terminal", "apagar", pseudonimo(args.email), {"consultas": apagadas})
    print(f"{apagadas} consultas de {args.email} apagadas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
