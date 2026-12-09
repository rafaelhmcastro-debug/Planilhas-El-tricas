"""
Testes de aceite do bug "dupla contagem de cargas no somatório de painéis"
(painel CCM-TOP relatado com P instalada = 190,90 kW em vez de 95,05 kW).

A causa e a correção já estão documentadas em `core/paineis.py` (campo `tag`
em `EntradaEquipamentoPainel` + o filtro em `calcular()`): uma carga que tem a
MESMA tag de um painel cadastrado como filho do mesmo pai não soma como carga
direta — só a agregação recursiva do painel filho conta. Este arquivo cobre,
com o cenário exato relatado (valores reais, tags QD-3302-40x), os 5 casos
pedidos nos critérios de aceite, exceto o de aviso de divergência (que não
depende da agregação de painéis em si — está em
`app/tests/test_cargas_sem_duplicacao.py`, junto de
`calculations.info_potencia_tipo_painel`).

Sem pytest — roda com `python -m unittest`.
"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import paineis as core_paineis  # noqa: E402
from core.eletrica import corrente_por_aparente  # noqa: E402


class TestCenarioRealCcmTop(unittest.TestCase):
    """Caso 1 dos critérios de aceite: CCM-TOP alimentado por 3 painéis
    (QD-3302-401/402/403), cada um também cadastrado como carga direta de
    CCM-TOP (tipo "painel/quadro"). QD-3302-402 tem um valor digitado (carga
    antiga, 10,00/4,26/14,26) que diverge do calculado pela soma das cargas a
    jusante dele (QD-3302-404 = 9,20/3,92/13,12) — a carga direta é
    descartada e só a agregação do painel filho conta, então a divergência
    não afeta o total do CCM-TOP."""

    def setUp(self):
        self.paineis = [
            core_paineis.EntradaPainel(tag="CCM-TOP", painel_alimentador_tag="", fator_diversidade=1.0, tensao_v=440, num_fases=3),
            core_paineis.EntradaPainel(tag="QD-3302-401", painel_alimentador_tag="CCM-TOP", fator_diversidade=1.0, tensao_v=440, num_fases=3),
            core_paineis.EntradaPainel(tag="QD-3302-402", painel_alimentador_tag="CCM-TOP", fator_diversidade=1.0, tensao_v=440, num_fases=3),
            core_paineis.EntradaPainel(tag="QD-3302-403", painel_alimentador_tag="CCM-TOP", fator_diversidade=1.0, tensao_v=440, num_fases=3),
        ]
        self.equipamentos = [
            # As 3 cargas diretas de CCM-TOP — tipo "painel/quadro", mesma tag
            # dos painéis acima. QD-3302-402 carrega valores DIGITADOS
            # divergentes de propósito (10,00/4,26/14,26) — devem ser
            # ignorados (nunca somados) porque a tag bate com um painel filho.
            core_paineis.EntradaEquipamentoPainel(
                tag="QD-3302-401", painel_transformador_tag="CCM-TOP",
                potencia_ativa_calc_kw=79.70, potencia_reativa_calc_kvar=43.02,
                potencia_demanda_kw=79.70, potencia_demanda_reativa_kvar=43.02, corrente_nominal_a=118.84,
            ),
            core_paineis.EntradaEquipamentoPainel(
                tag="QD-3302-402", painel_transformador_tag="CCM-TOP",
                potencia_ativa_calc_kw=10.00, potencia_reativa_calc_kvar=4.26,
                potencia_demanda_kw=10.00, potencia_demanda_reativa_kvar=4.26, corrente_nominal_a=14.26,
            ),
            core_paineis.EntradaEquipamentoPainel(
                tag="QD-3302-403", painel_transformador_tag="CCM-TOP",
                potencia_ativa_calc_kw=6.15, potencia_reativa_calc_kvar=4.13,
                potencia_demanda_kw=6.15, potencia_demanda_reativa_kvar=4.13, corrente_nominal_a=9.72,
            ),
            # Cargas próprias de cada painel filho (jusante)
            core_paineis.EntradaEquipamentoPainel(
                tag="BA-3302-406", painel_transformador_tag="QD-3302-401",
                potencia_ativa_calc_kw=79.70, potencia_reativa_calc_kvar=43.02,
                potencia_demanda_kw=79.70, potencia_demanda_reativa_kvar=43.02, corrente_nominal_a=118.84,
            ),
            core_paineis.EntradaEquipamentoPainel(
                tag="QD-3302-404", painel_transformador_tag="QD-3302-402",
                potencia_ativa_calc_kw=9.20, potencia_reativa_calc_kvar=3.92,
                potencia_demanda_kw=9.20, potencia_demanda_reativa_kvar=3.92, corrente_nominal_a=13.12,
            ),
            core_paineis.EntradaEquipamentoPainel(
                tag="BA-3302-407", painel_transformador_tag="QD-3302-403",
                potencia_ativa_calc_kw=6.15, potencia_reativa_calc_kvar=4.13,
                potencia_demanda_kw=6.15, potencia_demanda_reativa_kvar=4.13, corrente_nominal_a=9.72,
            ),
        ]

    def test_paineis_filhos_nao_mudam(self):
        r = core_paineis.calcular_paineis(self.paineis, self.equipamentos)
        self.assertAlmostEqual(r["QD-3302-401"].potencia_instalada_kw, 79.70, places=2)
        self.assertAlmostEqual(r["QD-3302-402"].potencia_instalada_kw, 9.20, places=2)
        self.assertAlmostEqual(r["QD-3302-403"].potencia_instalada_kw, 6.15, places=2)

    def test_ccm_top_nao_conta_a_carga_direta_divergente_duas_vezes(self):
        r = core_paineis.calcular_paineis(self.paineis, self.equipamentos)
        top = r["CCM-TOP"]
        self.assertAlmostEqual(top.potencia_instalada_kw, 95.05, places=2)
        self.assertAlmostEqual(top.potencia_reativa_instalada_kvar, 51.07, places=2)
        self.assertAlmostEqual(top.demanda_aparente_kva, 107.90, places=1)
        self.assertAlmostEqual(top.fator_potencia_calc, 0.88, places=2)
        self.assertAlmostEqual(
            top.corrente_total_a, corrente_por_aparente(top.demanda_aparente_kva, 440, 3), places=4,
        )
        self.assertAlmostEqual(top.corrente_total_a, 141.6, delta=0.5)
        self.assertAlmostEqual(top.corrente_instalada_a, 141.68, places=2)
        # nunca o valor com bug (soma da carga direta + agregação do filho)
        self.assertNotAlmostEqual(top.potencia_instalada_kw, 190.90, places=1)


class TestPainelSoLigadoPorAlimentadoPor(unittest.TestCase):
    """Caso 2: um painel a jusante sem NENHUM equipamento de mesma tag (só
    ligado via "Alimentado por") deve continuar somando normalmente — o
    filtro do caso 1 não pode descartar contribuições legítimas."""

    def test_filho_sem_carga_homonima_soma_normalmente(self):
        paineis = [
            core_paineis.EntradaPainel(tag="CCM-TOP", painel_alimentador_tag="", fator_diversidade=1.0),
            core_paineis.EntradaPainel(tag="QGBT-SEC", painel_alimentador_tag="CCM-TOP", fator_diversidade=1.0),
        ]
        equipamentos = [
            core_paineis.EntradaEquipamentoPainel(
                tag="ILU-01", painel_transformador_tag="QGBT-SEC",
                potencia_ativa_calc_kw=5.0, potencia_reativa_calc_kvar=2.0,
                potencia_demanda_kw=5.0, potencia_demanda_reativa_kvar=2.0, corrente_nominal_a=8.0,
            ),
        ]
        r = core_paineis.calcular_paineis(paineis, equipamentos)
        self.assertAlmostEqual(r["QGBT-SEC"].potencia_instalada_kw, 5.0, places=6)
        self.assertAlmostEqual(r["CCM-TOP"].potencia_instalada_kw, 5.0, places=6)
        self.assertAlmostEqual(r["CCM-TOP"].potencia_reativa_instalada_kvar, 2.0, places=6)


class TestTresNiveisComFatorDiversidadeIntermediario(unittest.TestCase):
    """Caso 4: TOP -> CCM -> QD -> motor, com fator de diversidade != 1 só no
    nível intermediário (CCM). A potência instalada (bruta) não deve ser
    afetada por nenhum FD — só a demanda, e só uma vez (sem compor FD de
    vários níveis nem perder o efeito do nível intermediário ao subir)."""

    def test_fd_intermediario_afeta_so_a_demanda_uma_vez(self):
        paineis = [
            core_paineis.EntradaPainel(tag="TOP", painel_alimentador_tag="", fator_diversidade=1.0),
            core_paineis.EntradaPainel(tag="CCM", painel_alimentador_tag="TOP", fator_diversidade=0.9),
            core_paineis.EntradaPainel(tag="QD", painel_alimentador_tag="CCM", fator_diversidade=1.0),
        ]
        equipamentos = [
            core_paineis.EntradaEquipamentoPainel(
                tag="MOTOR-1", painel_transformador_tag="QD",
                potencia_ativa_calc_kw=50.0, potencia_reativa_calc_kvar=20.0,
                potencia_demanda_kw=50.0, potencia_demanda_reativa_kvar=20.0, corrente_nominal_a=90.0,
            ),
        ]
        r = core_paineis.calcular_paineis(paineis, equipamentos)
        self.assertAlmostEqual(r["QD"].potencia_instalada_kw, 50.0, places=6)
        self.assertAlmostEqual(r["QD"].demanda_total_kw, 50.0, places=6)
        # CCM: instalada continua bruta (50) — só a demanda leva o FD de 0,9.
        self.assertAlmostEqual(r["CCM"].potencia_instalada_kw, 50.0, places=6)
        self.assertAlmostEqual(r["CCM"].demanda_total_kw, 45.0, places=6)
        # TOP (FD=1,0): instalada continua 50; demanda recebe o 45 do CCM e
        # não aplica o FD do intermediário de novo (top.FD=1 não altera).
        self.assertAlmostEqual(r["TOP"].potencia_instalada_kw, 50.0, places=6)
        self.assertAlmostEqual(r["TOP"].demanda_total_kw, 45.0, places=6)


class TestCicloDetectado(unittest.TestCase):
    """Caso 5: ciclo em "Alimentado por" (A alimentado por B, B alimentado
    por A) não pode travar em recursão infinita, e deve ser sinalizado."""

    def test_ciclo_nao_trava_e_e_sinalizado(self):
        paineis = [
            core_paineis.EntradaPainel(tag="A", painel_alimentador_tag="B", fator_diversidade=1.0),
            core_paineis.EntradaPainel(tag="B", painel_alimentador_tag="A", fator_diversidade=1.0),
        ]
        r = core_paineis.calcular_paineis(paineis, [])  # não deve travar (teste conclui = já é a prova)
        self.assertTrue(r["A"].ciclo_detectado or r["B"].ciclo_detectado)
        self.assertEqual(r["A"].potencia_instalada_kw, 0.0)
        self.assertEqual(r["B"].potencia_instalada_kw, 0.0)


if __name__ == "__main__":
    unittest.main()
