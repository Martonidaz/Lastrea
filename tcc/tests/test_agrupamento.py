"""
Testes do agrupamento por implicação bidirecional.

O verificador real usa um SLM e é lento e não determinístico. Para testar a
LÓGICA de agrupamento usamos um verificador falso (fake) determinístico, guiado
por uma tabela de equivalências declarada no próprio teste. Isso separa duas
perguntas que nunca devem ser testadas juntas:

    1. "O algoritmo de agrupamento está correto?"  <- estes testes
    2. "O modelo julga implicação bem?"            <- validação empírica separada,
                                                      contra anotação humana

Misturar as duas é o erro clássico que produz uma suíte de testes lenta, instável
e que não diz onde está o defeito quando quebra.
"""

import pytest

from tcc_rag.incerteza import (
    ConjuntosDisjuntos,
    agrupar_por_implicacao_bidirecional,
)


class VerificadorFake:
    """
    Verificador determinístico guiado por classes de equivalência declaradas.

    Recebe uma lista de conjuntos; duas frases se implicam mutuamente se e
    somente se pertencem ao mesmo conjunto. Registra as chamadas para que os
    testes possam afirmar sobre o CUSTO (número de inferências) — que é a
    restrição real deste projeto.
    """

    def __init__(self, classes: list[set[str]]):
        self.classes = classes
        self.chamadas: list[tuple[str, str]] = []

    def implica(self, premissa: str, hipotese: str, pergunta: str) -> bool:
        self.chamadas.append((premissa, hipotese))
        if premissa == hipotese:
            return True
        return any(premissa in classe and hipotese in classe for classe in self.classes)


class VerificadorAssimetrico:
    """
    Implica só numa direção: premissa mais forte implica a mais fraca.

    Serve para provar que o algoritmo exige as DUAS direções. "prazo de até 5
    dias" implica "prazo de até 10 dias", mas não o contrário — e o sistema não
    pode tratá-las como o mesmo significado.
    """

    def implica(self, premissa: str, hipotese: str, pergunta: str) -> bool:
        if premissa == hipotese:
            return True
        return (premissa, hipotese) == ("prazo de ate 5 dias", "prazo de ate 10 dias")


class TestConjuntosDisjuntos:
    def test_cada_elemento_comeca_sozinho(self):
        dsu = ConjuntosDisjuntos(5)
        assert {dsu.find(i) for i in range(5)} == {0, 1, 2, 3, 4}

    def test_uniao_funde_grupos(self):
        dsu = ConjuntosDisjuntos(4)
        dsu.unir(0, 1)
        dsu.unir(2, 3)
        assert dsu.find(0) == dsu.find(1)
        assert dsu.find(2) == dsu.find(3)
        assert dsu.find(0) != dsu.find(2)

    def test_transitividade(self):
        # A~B e B~C implica A~C. É esta propriedade que autoriza a otimização de
        # comparar cada nova resposta só contra o representante do cluster.
        dsu = ConjuntosDisjuntos(3)
        dsu.unir(0, 1)
        dsu.unir(1, 2)
        assert dsu.find(0) == dsu.find(2)

    def test_uniao_repetida_devolve_falso(self):
        dsu = ConjuntosDisjuntos(3)
        assert dsu.unir(0, 1) is True
        assert dsu.unir(0, 1) is False
        assert dsu.unir(1, 0) is False

    def test_cadeia_longa_nao_degenera(self):
        # Sem compressão de caminho + união por posto, encadear 1000 uniões
        # produziria uma árvore de altura 1000 e find() ficaria O(n).
        # O teste não mede tempo (isso seria instável em CI); ele verifica a
        # ALTURA resultante, que é a causa do problema.
        n = 1000
        dsu = ConjuntosDisjuntos(n)
        for i in range(n - 1):
            dsu.unir(i, i + 1)
        for i in range(n):
            dsu.find(i)  # após find, a compressão achatou tudo
        alturas = sum(1 for i in range(n) if dsu.pai[i] != dsu.find(i))
        assert alturas == 0, "compressão de caminho não achatou a estrutura"


class TestAgrupamento:
    def test_lista_vazia(self):
        assert agrupar_por_implicacao_bidirecional([], "q", VerificadorFake([])) == []

    def test_amostra_unica_forma_um_cluster(self):
        r = agrupar_por_implicacao_bidirecional(["a"], "q", VerificadorFake([]))
        assert r == [0]

    def test_respostas_identicas_formam_um_cluster_sem_inferencia(self):
        # O atalho de string idêntica deve resolver este caso com ZERO chamadas
        # ao verificador. Em produção, isso é a diferença entre 90 inferências
        # de GPU e nenhuma.
        v = VerificadorFake([])
        r = agrupar_por_implicacao_bidirecional(["D+2", "D+2", "D+2"], "q", v)
        assert r == [0, 0, 0]
        assert v.chamadas == []

    def test_normalizacao_captura_variacao_de_caixa_e_espaco(self):
        v = VerificadorFake([])
        r = agrupar_por_implicacao_bidirecional(["D+2", " d+2 ", "D+2  "], "q", v)
        assert r == [0, 0, 0]
        assert v.chamadas == []

    def test_significados_distintos_formam_clusters_distintos(self):
        v = VerificadorFake([])
        r = agrupar_por_implicacao_bidirecional(["D+1", "D+2", "D+3"], "q", v)
        assert r == [0, 1, 2]

    def test_parafrases_caem_no_mesmo_cluster(self):
        # Este é o teste que prova que estamos medindo SIGNIFICADO e não PALAVRA.
        # As três strings são lexicalmente diferentes; a entropia de token as
        # trataria como três resultados distintos (incerteza alta). A entropia
        # semântica as agrupa (incerteza zero).
        v = VerificadorFake([{"em D+2", "dois dias uteis", "no segundo dia util"}])
        r = agrupar_por_implicacao_bidirecional(
            ["em D+2", "dois dias uteis", "no segundo dia util"], "prazo?", v
        )
        assert r == [0, 0, 0]

    def test_agrupamento_parcial(self):
        v = VerificadorFake([{"em D+2", "dois dias uteis"}])
        r = agrupar_por_implicacao_bidirecional(
            ["em D+2", "dois dias uteis", "em D+3"], "prazo?", v
        )
        assert r == [0, 0, 1]

    def test_implicacao_de_mao_unica_nao_agrupa(self):
        # O ponto central do método: uma direção só NÃO basta.
        v = VerificadorAssimetrico()
        r = agrupar_por_implicacao_bidirecional(
            ["prazo de ate 5 dias", "prazo de ate 10 dias"], "prazo?", v
        )
        assert r == [0, 1], "implicação unidirecional não pode formar cluster"

    def test_ids_sao_contiguos_e_na_ordem_de_aparicao(self):
        v = VerificadorFake([{"a", "c"}])
        r = agrupar_por_implicacao_bidirecional(["a", "b", "c", "d"], "q", v)
        assert r == [0, 1, 0, 2]
        assert set(r) == set(range(max(r) + 1)), "IDs devem ser contíguos"

    def test_custo_e_linear_no_numero_de_clusters(self):
        # 6 respostas em 2 significados. A abordagem ingênua faria
        # 6*5/2 = 15 pares x 2 direções = 30 chamadas.
        # A otimização por representante deve ficar bem abaixo disso.
        v = VerificadorFake([{"a1", "a2", "a3"}, {"b1", "b2", "b3"}])
        agrupar_por_implicacao_bidirecional(
            ["a1", "a2", "a3", "b1", "b2", "b3"], "q", v
        )
        assert len(v.chamadas) < 30, (
            f"esperava menos que a força bruta (30), fez {len(v.chamadas)}"
        )

    def test_curto_circuito_economiza_a_segunda_direcao(self):
        # Quando a primeira implicação é falsa, a segunda não deve ser chamada.
        v = VerificadorFake([])
        agrupar_por_implicacao_bidirecional(["x", "y"], "q", v)
        assert len(v.chamadas) == 1, (
            "o operador `and` deveria ter curto-circuitado a segunda chamada"
        )

    def test_saida_tem_sempre_o_tamanho_da_entrada(self):
        v = VerificadorFake([{"a", "b"}])
        for respostas in (["a"], ["a", "b"], ["a", "b", "c"], ["a"] * 7):
            r = agrupar_por_implicacao_bidirecional(respostas, "q", v)
            assert len(r) == len(respostas)


class TestIntegracaoAgrupamentoEntropia:
    """O caminho completo: respostas em texto -> clusters -> entropia."""

    def test_parafrases_produzem_entropia_zero(self):
        from tcc_rag.incerteza import entropia_semantica_discreta

        v = VerificadorFake([{"em D+2", "dois dias uteis", "no segundo dia util"}])
        rotulos = agrupar_por_implicacao_bidirecional(
            ["em D+2", "dois dias uteis", "no segundo dia util"], "prazo?", v
        )
        r = entropia_semantica_discreta(rotulos)
        assert r.entropia_normalizada == pytest.approx(0.0)
        assert r.n_clusters == 1

    def test_contradicoes_produzem_entropia_maxima(self):
        from tcc_rag.incerteza import entropia_semantica_discreta

        v = VerificadorFake([])
        rotulos = agrupar_por_implicacao_bidirecional(
            ["em D+0", "em D+1", "em D+2"], "prazo?", v
        )
        r = entropia_semantica_discreta(rotulos)
        assert r.entropia_normalizada == pytest.approx(1.0)
        assert r.n_clusters == 3
