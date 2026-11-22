"""O fecho da rodada do estudo 2 (academic/docs/21, CR1): todo arquivo de lastrea/ que o `avaliar2.py responder` carrega está
congelado (academic/research/study2/congelamento.json ou lastrea/tests/freeze_study2_closure.json), e nenhum mudou de SHA-256.
O fecho é recalculado a cada execução, num processo limpo: se um import novo puxar um arquivo de lastrea/ ainda não
congelado, este teste falha e diz qual. Os de lastrea/frozen_experiment/ já são conferidos no nível 0 do verify.py."""
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "lastrea" / "academic" / "research" / "study2" / "ferramentas"))
sys.dont_write_bytecode = True
import preparar_rodada  # noqa: E402

congelados = {}
for arquivo in ("academic/research/study2/congelamento.json", "lastrea/tests/freeze_study2_closure.json"):
    congelados |= json.loads((RAIZ / arquivo).read_text(encoding="utf-8"))["sha256"]

fecho = preparar_rodada.fecho()
assert "academic/research/study2/avaliar2.py" in fecho and "lastrea/serving/search/hybrid_rrf.py" in fecho, fecho
fora = [a for a in fecho if a.startswith("lastrea/") and a not in congelados]
assert not fora, f"arquivos de lastrea/ usados pela rodada e não congelados: {fora}"
print(f"fecho da rodada: {len(fecho)} arquivos; os {sum(a.startswith('lastrea/') for a in fecho)} de lastrea/ estão congelados")

mudaram = [a for a, sha in congelados.items() if hashlib.sha256((RAIZ / a).read_bytes()).hexdigest() != sha]
assert not mudaram, f"mudaram depois do congelamento: {mudaram}"
print(f"os {len(congelados)} arquivos congelados de lastrea/ estão intactos")
print("tudo ok")
