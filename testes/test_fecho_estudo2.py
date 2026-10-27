"""O fecho da rodada do estudo 2 (docs/21, CR1): todo arquivo de sistema/ que o `avaliar2.py responder` carrega está
congelado (experimento2/congelamento.json ou testes/congelamento_fecho_estudo2.json), e nenhum mudou de SHA-256.
O fecho é recalculado a cada execução, num processo limpo: se um import novo puxar um arquivo de sistema/ ainda não
congelado, este teste falha e diz qual. Os de experimento/ já são conferidos no nível 0 do verificar.py."""
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ferramentas" / "estudo2"))
sys.dont_write_bytecode = True
import preparar_rodada  # noqa: E402

congelados = {}
for arquivo in ("experimento2/congelamento.json", "testes/congelamento_fecho_estudo2.json"):
    congelados |= json.loads((RAIZ / arquivo).read_text(encoding="utf-8"))["sha256"]

fecho = preparar_rodada.fecho()
assert "experimento2/avaliar2.py" in fecho and "sistema/busca/hibrida_rrf.py" in fecho, fecho
fora = [a for a in fecho if a.startswith("sistema/") and a not in congelados]
assert not fora, f"arquivos de sistema/ usados pela rodada e não congelados: {fora}"
print(f"fecho da rodada: {len(fecho)} arquivos; os {sum(a.startswith('sistema/') for a in fecho)} de sistema/ estão congelados")

mudaram = [a for a, sha in congelados.items() if hashlib.sha256((RAIZ / a).read_bytes()).hexdigest() != sha]
assert not mudaram, f"mudaram depois do congelamento: {mudaram}"
print(f"os {len(congelados)} arquivos congelados de sistema/ estão intactos")
print("tudo ok")
