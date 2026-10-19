"""AHP (Saaty): pesos pelo autovetor principal e razão de consistência."""
import numpy as np

# Índice aleatório (RI) de Saaty, por ordem n da matriz
RI = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}


def ahp(a: np.ndarray) -> tuple[np.ndarray, float, float]:
    """Devolve (pesos, λ_max, CR). Aceita-se CR <= 0,10."""
    n = a.shape[0]
    assert np.allclose(a * a.T, 1.0), "a matriz precisa ser recíproca: a_ji = 1 / a_ij"
    autovalores, autovetores = np.linalg.eig(a)
    i = int(np.argmax(autovalores.real))          # autovalor principal (o maior)
    lam_max = float(autovalores[i].real)
    w = np.abs(autovetores[:, i].real)
    w = w / w.sum()                               # normaliza: pesos somam 1
    ci = (lam_max - n) / (n - 1)
    cr = ci / RI[n] if RI[n] > 0 else 0.0
    return w, lam_max, cr
