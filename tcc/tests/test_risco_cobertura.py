"""
Testes das métricas de predição seletiva.

Os casos-limite (detector perfeito, detector invertido, detector inútil) são o
que garante que a AURC está sendo interpretada na direção certa. Confundir o
sinal aqui — achar que MAIOR AURC é melhor — inverteria a conclusão do TCC
inteiro. Por isso os três casos extremos são testados explicitamente.
"""

import pytest

from tcc_rag.avaliacao import (
    curva_risco_cobertura,
    risco_na_cobertura,
)


class TestCurvaRiscoCobertura:
    def test_cobertura_total_recupera_a_taxa_de_erro_global(self):
        # No último ponto da curva, cobertura = 1 e o risco tem de ser
        # exatamente a taxa de erro do conjunto inteiro. É a âncora de sanidade.
        erros = [0, 1, 0, 0, 1, 0, 0, 0, 1, 0]  # 3 erros em 10
        scores = [0.1 * i for i in range(10)]
        curva = curva_risco_cobertura(scores, erros)
        ultimo = curva.pontos[-1]
        assert ultimo.cobertura == pytest.approx(1.0)
        assert ultimo.risco == pytest.approx(0.3)

    def test_detector_perfeito_atinge_ganho_um(self):
        # Incerteza baixa exatamente onde acerta, alta exatamente onde erra.
        erros = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1]
        scores = [0.0, 0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9, 1.0]
        curva = curva_risco_cobertura(scores, erros)
        assert curva.aurc == pytest.approx(curva.aurc_otimo)
        assert curva.ganho_normalizado == pytest.approx(1.0)

    def test_detector_invertido_e_pior_que_o_acaso(self):
        # Confiante justamente onde erra: o pior detector possível.
        # A AURC tem de ficar ACIMA da aleatória e o ganho, NEGATIVO.
        erros = [1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
        scores = [0.0, 0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9, 1.0]
        curva = curva_risco_cobertura(scores, erros)
        assert curva.aurc > curva.aurc_aleatorio
        assert curva.ganho_normalizado < 0.0

    def test_detector_sem_informacao_fica_perto_do_acaso(self):
        # Erros alternados: o score não carrega informação sobre o erro.
        erros = [0, 1] * 10
        scores = [0.05 * i for i in range(20)]
        curva = curva_risco_cobertura(scores, erros)
        assert curva.aurc == pytest.approx(curva.aurc_aleatorio, abs=0.12)

    def test_sem_nenhum_erro_o_risco_e_zero_em_toda_a_curva(self):
        curva = curva_risco_cobertura([0.1, 0.2, 0.3], [0, 0, 0])
        assert all(p.risco == 0.0 for p in curva.pontos)
        assert curva.aurc == pytest.approx(0.0)

    def test_so_erros_o_risco_e_um_em_toda_a_curva(self):
        curva = curva_risco_cobertura([0.1, 0.2, 0.3], [1, 1, 1])
        assert all(p.risco == 1.0 for p in curva.pontos)
        assert curva.aurc == pytest.approx(1.0)
        # Neste caso degenerado, ótimo == aleatório == 1, e o ganho é definido
        # como 0 para evitar divisão por zero.
        assert curva.ganho_normalizado == 0.0

    def test_risco_e_cobertura_ficam_no_intervalo_unitario(self):
        erros = [0, 1, 1, 0, 0, 1, 0]
        scores = [0.9, 0.1, 0.5, 0.3, 0.7, 0.2, 0.4]
        curva = curva_risco_cobertura(scores, erros)
        for p in curva.pontos:
            assert 0.0 <= p.risco <= 1.0
            assert 0.0 < p.cobertura <= 1.0

    def test_curva_tem_um_ponto_por_observacao(self):
        curva = curva_risco_cobertura([0.1, 0.2, 0.3, 0.4], [0, 1, 0, 1])
        assert len(curva.pontos) == 4

    def test_empates_sao_desempatados_de_forma_deterministica(self):
        # Todos os scores iguais: sem desempate estável, a curva mudaria entre
        # execuções e o experimento não seria reprodutível.
        a = curva_risco_cobertura([0.5] * 6, [0, 1, 0, 1, 0, 1])
        b = curva_risco_cobertura([0.5] * 6, [0, 1, 0, 1, 0, 1])
        assert [p.risco for p in a.pontos] == [p.risco for p in b.pontos]

    def test_rejeita_tamanhos_incompativeis(self):
        with pytest.raises(ValueError, match="incompatíveis"):
            curva_risco_cobertura([0.1, 0.2], [0])

    def test_rejeita_entrada_vazia(self):
        with pytest.raises(ValueError, match="ao menos uma"):
            curva_risco_cobertura([], [])

    def test_rejeita_rotulo_que_nao_seja_zero_ou_um(self):
        with pytest.raises(ValueError, match="0 ou 1"):
            curva_risco_cobertura([0.1, 0.2], [0, 2])


class TestRiscoNaCobertura:
    def test_le_o_risco_no_nivel_de_cobertura_pedido(self):
        # 4 acertos seguidos de 4 erros, ordenados perfeitamente pelo score.
        # A 50% de cobertura (4 de 8 respostas), o risco tem de ser 0.
        erros = [0, 0, 0, 0, 1, 1, 1, 1]
        scores = [0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9]
        curva = curva_risco_cobertura(scores, erros)
        assert risco_na_cobertura(curva, 0.5) == pytest.approx(0.0)
        assert risco_na_cobertura(curva, 1.0) == pytest.approx(0.5)

    def test_rejeita_cobertura_fora_do_intervalo(self):
        curva = curva_risco_cobertura([0.1, 0.2], [0, 1])
        for alvo in (0.0, -0.1, 1.5):
            with pytest.raises(ValueError, match=r"\(0, 1\]"):
                risco_na_cobertura(curva, alvo)
