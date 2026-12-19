import unittest

import ezdxf

from app.sdai_diagrama.catalogo import MODELOS_FIO
from app.sdai_diagrama.desenho import (altura_tag, d_caixa_fios, preparar_camadas, rele_formc,
                                        simbolo_carga_generica, simbolo_contato_na, simbolo_rele_equipamento)
from app.sdai_diagrama.verifica import verificar


def _doc_vazio():
    doc = ezdxf.new("R2018", setup=True)
    doc.units = ezdxf.units.MM
    preparar_camadas(doc)
    return doc


class TestAlturaTag(unittest.TestCase):
    def test_tag_curta_usa_altura_base(self):
        self.assertEqual(altura_tag("L1DT059"), 1.6)

    def test_tag_longa_reduz_proporcional_nunca_abaixo_do_minimo(self):
        self.assertLess(altura_tag("L12DT059"), 1.6)
        self.assertGreaterEqual(altura_tag("L12DT059"), 1.4)
        self.assertEqual(altura_tag("X" * 20), 1.4)


class TestSimbolosEquipamentoConectado(unittest.TestCase):
    """Cada símbolo provisório (contato NA do MM, carga genérica do MC, relé do MR) e o
    desenho por fio do FMM-101, isolados, não podem gerar texto sobreposto, linha cortando
    texto nem conteúdo fora da área útil (mesmo critério de app/sdai_diagrama/verifica.py
    usado nas folhas reais)."""

    def test_simbolo_contato_na_sem_problemas(self):
        doc = _doc_vazio()
        msp = doc.modelspace()
        lay = doc.layouts.new("FL-01")
        lay.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm")
        simbolo_contato_na(lay, 200, 150)
        self.assertEqual(verificar(doc), [])

    def test_simbolo_carga_generica_sem_problemas(self):
        doc = _doc_vazio()
        lay = doc.layouts.new("FL-01")
        lay.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm")
        simbolo_carga_generica(lay, 200, 150)
        self.assertEqual(verificar(doc), [])

    def test_simbolo_rele_equipamento_sem_problemas(self):
        doc = _doc_vazio()
        lay = doc.layouts.new("FL-01")
        lay.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm")
        simbolo_rele_equipamento(lay, 200, 150)
        self.assertEqual(verificar(doc), [])

    def test_rele_formc_escala_total_sem_problemas(self):
        """mesma convenção usada pelos relés da central (gerador.desenhar_central)."""
        doc = _doc_vazio()
        lay = doc.layouts.new("FL-01")
        lay.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm")
        rele_formc(lay, 200, 150, ("C", "NC", "NO"))
        self.assertEqual(verificar(doc), [])

    def test_d_caixa_fios_fmm_101_sem_problemas(self):
        doc = _doc_vazio()
        lay = doc.layouts.new("FL-01")
        lay.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm")
        pos = d_caixa_fios(lay, 200, 150, "L1MM001", "FMM-101", MODELOS_FIO["FMM-101"])
        self.assertEqual(verificar(doc), [])
        # devolve pontos de conexão no mesmo formato de d_caixa (entrada/saída do par SLC).
        self.assertEqual(len(pos), 2)
        self.assertEqual(len(pos[0]), 2)

    def test_todos_os_simbolos_juntos_numa_folha_sem_problemas(self):
        """espaçados como na legenda de simbologia (gerador.desenhar_simbologia)."""
        doc = _doc_vazio()
        lay = doc.layouts.new("FL-01")
        lay.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm")
        simbolo_contato_na(lay, 42, 99)
        simbolo_carga_generica(lay, 140, 99)
        simbolo_rele_equipamento(lay, 42, 76)
        d_caixa_fios(lay, 140, 81, "MM-01", "1M011", MODELOS_FIO["FMM-101"])
        self.assertEqual(verificar(doc), [])


if __name__ == "__main__":
    unittest.main()
