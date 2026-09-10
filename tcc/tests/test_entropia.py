"""
Testes do cálculo de entropia semântica.

FILOSOFIA DESTES TESTES: cada teste ancora o código num FATO MATEMÁTICO
verificável à mão, não num valor que saiu da execução. Um teste que só grava
"o que o código devolveu ontem" não prova nada — ele apenas congela o bug.
Todos os valores esperados abaixo são deriváveis com lápis e papel, e os
comentários mostram a derivação.
"""

import dataclasses
import math

import pytest

from tcc_rag.incerteza import (
    ResultadoEntropia,
    decidir_abstencao,
    entropia_semantica_discreta,
    entropia_shannon,
)


class TestEntropiaShannon:
    def test_distribuicao_degenerada_tem_entropia_zero(self):
        # p = [1.0]: só existe um resultado possível, logo zero surpresa.
        # H = -(1 * ln(1)) = -(1 * 0) = 0.
        assert entropia_shannon([1.0]) == pytest.approx(0.0)

    def test_certeza_absoluta_com_clusters_vazios(self):
        # p = [1.0, 0.0, 0.0]. Os termos com p=0 valem 0 pela convenção
        # 0*log(0) = 0. Se este teste falhar com NaN, a convenção não foi tratada.
        assert entropia_shannon([1.0, 0.0, 0.0]) == pytest.approx(0.0)

    def test_uniforme_binaria_vale_ln2(self):
        # p = [0.5, 0.5]:
        # H = -(0,5*ln0,5 + 0,5*ln0,5) = -2 * 0,5 * ln(0,5)
        #   = -ln(0,5) = ln(2) ≈ 0,693147
        assert entropia_shannon([0.5, 0.5]) == pytest.approx(math.log(2))

    def test_uniforme_em_n_vale_ln_n(self):
        # A entropia é MÁXIMA na distribuição uniforme, e vale ln(n).
        # Este é o resultado que justifica normalizar dividindo por ln(M).
        for n in (2, 3, 5, 10):
            p = [1.0 / n] * n
            assert entropia_shannon(p) == pytest.approx(math.log(n))

    def test_base_dois_devolve_bits(self):
        # Mudar a base só reescala: H_base2 = H_nats / ln(2).
        # Com p=[0.5,0.5], H em bits é exatamente 1 bit — a definição original
        # de Shannon: uma moeda honesta carrega 1 bit de informação.
        assert entropia_shannon([0.5, 0.5], base=2) == pytest.approx(1.0)

    def test_entropia_nunca_e_negativa(self):
        # Propriedade fundamental: H >= 0 sempre.
        casos = [[1.0], [0.5, 0.5], [0.9, 0.1], [0.7, 0.2, 0.1]]
        for p in casos:
            assert entropia_shannon(p) >= 0.0

    def test_rejeita_distribuicao_que_nao_soma_um(self):
        with pytest.raises(ValueError, match="somar 1,0"):
            entropia_shannon([0.5, 0.2])

    def test_rejeita_probabilidade_negativa(self):
        with pytest.raises(ValueError, match="negativa"):
            entropia_shannon([1.5, -0.5])

    def test_rejeita_distribuicao_vazia(self):
        with pytest.raises(ValueError, match="vazia"):
            entropia_shannon([])


class TestEntropiaSemanticaDiscreta:
    def test_consenso_total_gera_entropia_zero(self):
        # 10 amostras, todas no mesmo significado -> o modelo está seguro.
        r = entropia_semantica_discreta([0] * 10)
        assert r.entropia_nats == pytest.approx(0.0)
        assert r.entropia_normalizada == pytest.approx(0.0)
        assert r.n_clusters == 1
        assert r.n_amostras == 10

    def test_dissenso_maximo_gera_entropia_normalizada_um(self):
        # 10 amostras, 10 significados distintos: incerteza máxima observável.
        # H = ln(10); normalizada = ln(10)/ln(10) = 1.
        r = entropia_semantica_discreta(list(range(10)))
        assert r.entropia_nats == pytest.approx(math.log(10))
        assert r.entropia_normalizada == pytest.approx(1.0)
        assert r.n_clusters == 10

    def test_divisao_meio_a_meio(self):
        # 5 amostras dizem A, 5 dizem B. Distribuição [0,5; 0,5].
        # H = ln(2) ≈ 0,6931. Normalizada = ln(2)/ln(10) ≈ 0,3010.
        r = entropia_semantica_discreta([0] * 5 + [1] * 5)
        assert r.entropia_nats == pytest.approx(math.log(2))
        assert r.entropia_normalizada == pytest.approx(math.log(2) / math.log(10))
        assert r.distribuicao == pytest.approx((0.5, 0.5))

    def test_maioria_com_um_desviante(self):
        # 9 amostras em A, 1 em B. Distribuição [0,9; 0,1].
        # H = -(0,9*ln0,9 + 0,1*ln0,1)
        #   = -(0,9*(-0,105361) + 0,1*(-2,302585))
        #   = -(-0,094825 - 0,230259) = 0,325083 nats
        r = entropia_semantica_discreta([0] * 9 + [1])
        assert r.entropia_nats == pytest.approx(0.325083, abs=1e-6)
        assert r.tamanhos_clusters == (9, 1)

    def test_amostra_unica_normaliza_para_zero_sem_dividir_por_zero(self):
        # Caso de borda crítico: ln(1) = 0 no denominador da normalização.
        # Se este teste falhar com ZeroDivisionError, o guard não está lá.
        r = entropia_semantica_discreta([0])
        assert r.entropia_normalizada == 0.0
        assert r.n_amostras == 1

    def test_normalizada_esta_sempre_no_intervalo_unitario(self):
        casos = [[0] * 10, [0] * 5 + [1] * 5, list(range(10)), [0, 0, 1, 2, 2, 2]]
        for rotulos in casos:
            r = entropia_semantica_discreta(rotulos)
            assert 0.0 <= r.entropia_normalizada <= 1.0

    def test_rotulos_arbitrarios_dao_o_mesmo_resultado_que_contiguos(self):
        # A entropia depende só das CONTAGENS, não dos IDs. Rotular os clusters
        # como [7, 7, 42] ou [0, 0, 1] tem de dar exatamente o mesmo número.
        a = entropia_semantica_discreta([7, 7, 42])
        b = entropia_semantica_discreta([0, 0, 1])
        assert a.entropia_nats == pytest.approx(b.entropia_nats)

    def test_permutar_a_ordem_das_amostras_nao_muda_nada(self):
        # O somatório é comutativo; a ordem de chegada das amostras é irrelevante.
        a = entropia_semantica_discreta([0, 0, 1, 2])
        b = entropia_semantica_discreta([2, 1, 0, 0])
        assert a.entropia_nats == pytest.approx(b.entropia_nats)

    def test_rejeita_lista_vazia(self):
        with pytest.raises(ValueError, match="pelo menos uma amostra"):
            entropia_semantica_discreta([])

    def test_resultado_e_imutavel(self):
        # frozen=True: o resultado vai para o log de auditoria e não pode ser
        # alterado depois de calculado.
        r = entropia_semantica_discreta([0, 1])
        with pytest.raises(dataclasses.FrozenInstanceError):
            r.entropia_nats = 99.0  # type: ignore[misc]


class TestDecidirAbstencao:
    def _resultado(self, normalizada: float) -> ResultadoEntropia:
        return ResultadoEntropia(
            entropia_nats=normalizada * math.log(10),
            entropia_normalizada=normalizada,
            n_amostras=10,
            n_clusters=2,
            distribuicao=(0.5, 0.5),
            tamanhos_clusters=(5, 5),
        )

    def test_abstem_acima_do_limiar(self):
        assert decidir_abstencao(self._resultado(0.80), limiar_normalizado=0.50)

    def test_responde_abaixo_do_limiar(self):
        assert not decidir_abstencao(self._resultado(0.20), limiar_normalizado=0.50)

    def test_empate_exato_responde(self):
        # A comparação é ESTRITAMENTE maior. Documentar o comportamento no empate
        # evita ambiguidade quando alguém for reproduzir o experimento.
        assert not decidir_abstencao(self._resultado(0.50), limiar_normalizado=0.50)

    def test_limiar_fora_do_intervalo_e_rejeitado(self):
        # Erro comum: comparar contra a entropia em NATS (que vai até ~2,3) e
        # passar um limiar como 1,5. O guard captura isso.
        with pytest.raises(ValueError, match=r"\[0, 1\]"):
            decidir_abstencao(self._resultado(0.5), limiar_normalizado=1.5)
