import json
import unittest
from pathlib import Path

from core.sdai_eletrica import AvisadorNac, DispositivoSlc, calcular_nac, calcular_slc

TAB_RESISTIVIDADE = json.loads(
    (Path(__file__).resolve().parents[2] / "app" / "seed" / "tab_resistividade_condutor.json").read_text()
)


class TestNac(unittest.TestCase):
    def test_queda_ponto_a_ponto_tres_avisadores(self):
        avs = [AvisadorNac("AV1", 50, 0.1), AvisadorNac("AV2", 50, 0.1), AvisadorNac("AV3", 50, 0.1)]
        r, mem = calcular_nac(avs, secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE)
        # R(1,5mm²) = 12,1 Ω/km; trecho 1 carrega 0,3 A, trecho 2 0,2 A, trecho 3 0,1 A, cada um com 50 m.
        self.assertAlmostEqual(r.trechos[0].resistencia_trecho_ohm, 2 * 12.1 * 0.05, places=6)
        self.assertAlmostEqual(r.queda_total_v, 0.726, places=3)
        self.assertAlmostEqual(r.queda_total_pct, 0.726 / 24 * 100, places=3)
        self.assertTrue(r.atende_queda_memorial)
        self.assertEqual(r.dispositivo_tensao_critica, "AV3")
        self.assertAlmostEqual(r.tensao_remanescente_minima_v, 24 * 0.85 - 0.726, places=3)
        self.assertTrue(r.atende_tensao_nfpa)
        self.assertEqual(len(mem.passos), 4)

    def test_nao_atende_quando_queda_passa_do_limite_do_memorial(self):
        # corrente e distância grandes o bastante para estourar 10% de 24 V.
        avs = [AvisadorNac("AV1", 500, 1.0)]
        r, _ = calcular_nac(avs, secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE)
        self.assertFalse(r.atende_queda_memorial)

    def test_nao_atende_tensao_nfpa_quando_abaixo_da_minima_do_dispositivo(self):
        avs = [AvisadorNac("AV1", 500, 0.5, tensao_minima_dispositivo_v=19.0)]
        r, _ = calcular_nac(avs, secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE)
        self.assertFalse(r.atende_tensao_nfpa)

    def test_limites_da_central_quando_informados(self):
        avs = [AvisadorNac("AV1", 10, 0.1)]
        r, _ = calcular_nac(
            avs, secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE,
            corrente_max_central_a=1.5, resistencia_max_central_ohm=20.0,
        )
        self.assertTrue(r.atende_corrente_central)
        self.assertTrue(r.atende_resistencia_central)

    def test_secao_desconhecida_levanta_erro_claro(self):
        with self.assertRaises(ValueError):
            calcular_nac([AvisadorNac("AV1", 10, 0.1)], secao_mm2=999, tab_resistividade=TAB_RESISTIVIDADE)


class TestSlc(unittest.TestCase):
    def test_classe_b_um_ramal(self):
        devs = [DispositivoSlc("D1", 100), DispositivoSlc("D2", 100), DispositivoSlc("D3", 100)]
        r, mem = calcular_slc(devs, classe="B", secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE)
        self.assertEqual(len(r.ramais), 1)
        self.assertAlmostEqual(r.resistencia_total_ohm, 2 * 12.1 * 0.3, places=6)
        self.assertTrue(r.atende_resistencia)
        self.assertTrue(r.atende_comprimento)

    def test_classe_b_t_tap_dois_ramais_calculados_separadamente(self):
        devs = [
            DispositivoSlc("D1", 100, ramal="r1"), DispositivoSlc("D2", 50, ramal="r1"),
            DispositivoSlc("D3", 200, ramal="r2"),
        ]
        r, _ = calcular_slc(devs, classe="B", secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE)
        por_ramal = {x.ramal: x for x in r.ramais}
        self.assertAlmostEqual(por_ramal["r1"].distancia_total_m, 150)
        self.assertAlmostEqual(por_ramal["r2"].distancia_total_m, 200)
        self.assertAlmostEqual(por_ramal["r1"].resistencia_ohm, 2 * 12.1 * 0.150, places=6)
        self.assertAlmostEqual(por_ramal["r2"].resistencia_ohm, 2 * 12.1 * 0.200, places=6)

    def test_classe_a_retorno_padrao_igual_a_ida(self):
        devs = [DispositivoSlc("D1", 100), DispositivoSlc("D2", 100), DispositivoSlc("D3", 100)]
        r, _ = calcular_slc(devs, classe="A", secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE)
        self.assertEqual(r.distancia_ida_m, 300)
        self.assertEqual(r.distancia_retorno_m, 300)
        self.assertAlmostEqual(r.resistencia_total_ohm, 2 * 12.1 * 0.6, places=6)

    def test_classe_a_retorno_informado_nao_assume_igual_a_ida(self):
        devs = [DispositivoSlc("D1", 100), DispositivoSlc("D2", 100)]
        r, _ = calcular_slc(devs, classe="A", secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE,
                             distancia_retorno_m=500)
        self.assertEqual(r.distancia_ida_m, 200)
        self.assertEqual(r.distancia_retorno_m, 500)
        self.assertAlmostEqual(r.resistencia_total_ohm, 2 * 12.1 * 0.7, places=6)

    def test_nao_atende_resistencia_maxima(self):
        devs = [DispositivoSlc("D1", 3000)]
        r, _ = calcular_slc(devs, classe="B", secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE)
        self.assertFalse(r.atende_resistencia)

    def test_nao_atende_comprimento_maximo(self):
        devs = [DispositivoSlc("D1", 4000)]
        r, _ = calcular_slc(devs, classe="B", secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE)
        self.assertFalse(r.atende_comprimento)

    def test_capacitancia_opcional(self):
        devs = [DispositivoSlc("D1", 1000)]
        r, _ = calcular_slc(devs, classe="B", secao_mm2=1.5, tab_resistividade=TAB_RESISTIVIDADE,
                             capacitancia_pf_m=50.0)
        self.assertAlmostEqual(r.capacitancia_total_uf, 50.0 * 1000 / 1_000_000)
        self.assertTrue(r.atende_capacitancia)

    def test_secao_desconhecida_levanta_erro_claro(self):
        with self.assertRaises(ValueError):
            calcular_slc([DispositivoSlc("D1", 10)], classe="B", secao_mm2=999, tab_resistividade=TAB_RESISTIVIDADE)


if __name__ == "__main__":
    unittest.main()
