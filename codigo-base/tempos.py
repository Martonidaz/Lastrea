"""Tempos medidos no registro das respostas e a estimativa de ganho de uma divisão CPU + GPU.

  python tempos.py              usa dados/bronze/respostas.jsonl e as perguntas de dados/laboratorio/perguntas.jsonl

Tudo o que é medido sai do registro (as durações que o Ollama devolve em cada chamada). O que é hipótese
fica nas constantes abaixo, com a fonte ao lado. As contas seguem as equações (1) a (5) da nota 1 do doc 12.
"""
import argparse
from pathlib import Path

from base import DADOS, ler_jsonl

P_SEM_EMBEDDING = 2.77e9      # parâmetros usados por token lido (ficha do Qwen2.5-3B)
S_PESOS = 1.9                 # GB de pesos do qwen2.5:3b Q4_K_M (página do modelo no Ollama)
S_TOTAL = 2.2                 # GB ocupados com o contexto (`ollama ps`)
CPU_PICO = (2 * 32 * 2.5, 2 * 32 * 3.1)   # GFLOP/s: 2 núcleos × 32 operações/ciclo (AVX2, 2 FMA) × 2,5–3,1 GHz
CPU_BANDA = 34.1              # GB/s teóricos, DDR4-2133 em 2 canais (ficha do i5-7200U)
GPU_PICO = 384 * 2 * 1.242    # GFLOP/s: 384 núcleos × 2 operações × 1,242 GHz (940MX)
GPU_BANDA = {"DDR3": 64 / 8 * 2.0, "GDDR5": 40.1}   # GB/s
VRAM, VRAM_FIXA = 2.0, 0.7    # GB; o fixo (driver CUDA + buffers de cálculo) é estimativa
EFICIENCIA_GPU = {"calculo": 0.5, "banda": 0.8}     # hipóteses


def medir(d: Path) -> dict:
    """Médias por pergunta: leitura (prefill), geração (decode), outros e total, em segundos."""
    ids = {q["id"] for q in ler_jsonl(d / "laboratorio" / "perguntas.jsonl")}
    regs = [r for r in ler_jsonl(d / "bronze" / "respostas.jsonl") if r["pergunta_id"] in ids]
    n = len({r["pergunta_id"] for r in regs})
    seg = lambda campo, rs: sum((r.get(campo) or 0) for r in rs) / 1e9
    gulosas = [r for r in regs if r["execucao"] == "rag" and r["amostra"] == -1]
    return {"perguntas": n, "chamadas": len(regs),
            "leitura": seg("prompt_eval_duration", regs) / n, "geracao": seg("eval_duration", regs) / n,
            "total": sum(r["segundos"] for r in regs) / n,
            "tokens_lidos": sum(r["prompt_eval_count"] for r in gulosas) / len(gulosas),
            "leitura_gulosa": seg("prompt_eval_duration", gulosas) / len(gulosas),
            "geracao_tok_s": sum(r["eval_count"] for r in regs) / seg("eval_duration", regs)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dados", type=Path, default=DADOS)
    p.add_argument("--faltam", type=int, default=86, help="perguntas que ainda vão rodar")
    a = p.parse_args()
    m, faltam = medir(a.dados), a.faltam
    outros = m["total"] - m["leitura"] - m["geracao"]
    leitura_tok_s = m["tokens_lidos"] / m["leitura_gulosa"]
    f_cpu = leitura_tok_s * 2 * P_SEM_EMBEDDING / 1e9                 # equação (2) resolvida para F_ef
    b_cpu = S_PESOS * m["geracao_tok_s"]                              # equação (3) resolvida para B_ef
    print(f"{m['perguntas']} perguntas, {m['chamadas']} chamadas. Por pergunta: {m['total']:.1f} s = "
          f"leitura {m['leitura']:.1f} + geração {m['geracao']:.1f} + outros {outros:.1f}")
    print(f"leitura: {m['tokens_lidos']:.0f} tokens em {m['leitura_gulosa']:.1f} s = {leitura_tok_s:.1f} tokens/s"
          f" -> F_ef = {f_cpu:.0f} GFLOP/s (pico da CPU: {CPU_PICO[0]:.0f} a {CPU_PICO[1]:.0f})")
    print(f"geração: {m['geracao_tok_s']:.2f} tokens/s -> B_ef = {b_cpu:.1f} GB/s ({b_cpu / CPU_BANDA:.0%} de {CPU_BANDA} GB/s)")
    f = (VRAM - VRAM_FIXA) / S_TOTAL                                  # fração que cabe na GPU
    print(f"fração na GPU f = ({VRAM} - {VRAM_FIXA}) / {S_TOTAL} = {f:.2f}; teto de Amdahl 1/(1 - f) = {1 / (1 - f):.2f}")
    k_leitura = EFICIENCIA_GPU["calculo"] * GPU_PICO / f_cpu
    print(f"só CPU: {faltam} perguntas em {faltam * m['total'] / 3600:.2f} h")
    for memoria, banda in GPU_BANDA.items():
        k_geracao = EFICIENCIA_GPU["banda"] * banda / b_cpu
        t = (m["leitura"] * ((1 - f) + f / k_leitura) + m["geracao"] * ((1 - f) + f / k_geracao) + outros)  # (4)
        print(f"CPU + GPU ({memoria}): k_leitura = {k_leitura:.1f}, k_geração = {k_geracao:.2f} -> {t:.0f} s por pergunta, "
              f"S = {m['total'] / t:.2f}; {faltam} perguntas em {faltam * t / 3600:.2f} h")


if __name__ == "__main__":
    main()
