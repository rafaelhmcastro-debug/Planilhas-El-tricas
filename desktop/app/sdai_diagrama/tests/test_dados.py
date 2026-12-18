import unittest

from app.sdai_diagrama.dados import validar


def _slc(linha, laco, seq, tipo, num=None, tag="", area="A", fixado=False, campo_cod="", campo_desc=""):
    return {"linha": linha, "laco": laco, "seq": seq, "tipo": tipo, "num": num, "tag": tag, "area": area,
            "modelo": "", "campo_cod": campo_cod, "campo_desc": campo_desc, "endereco_fixado": fixado}


def _base(slc, circuitos=None, avisadores=None, tag_painel="CAI-01"):
    return {"projeto": {"tecnologia": "NFS-320", "tag_painel": tag_painel}, "areas": {"A": ("ÁREA A", ""),
            "B": ("ÁREA B", "")}, "slc": slc, "circuitos": circuitos or [], "avisadores": avisadores or []}


class TestValidarEndereco(unittest.TestCase):
    def test_tags_e_enderecos_automaticos_pela_sequencia(self):
        d = _base([
            _slc(2, 1, 1, "DF", num=1, tag="DF-01"), _slc(3, 1, 2, "AM", num=1, tag="AM-01"),
            _slc(4, 1, 3, "MM", num=1, tag="MM-01"), _slc(5, 1, 4, "MC", num=1, tag="MC-01"),
            _slc(6, 1, 5, "MR", num=1, tag="MR-01"), _slc(7, 1, 6, "DF", num=2, tag="DF-02"),
        ])
        erros, avisos = validar(d)
        self.assertEqual(erros, [])
        tags = [x["tag"] for x in d["slc"]]
        self.assertEqual(tags, ["L1DF001", "L1AM001", "L1MM002", "L1MC003", "L1MR004", "L1DF002"])
        # tag informada ("DF-01" etc.) difere da calculada -> vira aviso, não erro.
        self.assertTrue(any("informada difere da calculada" in a for a in avisos))

    def test_iso_nao_consome_endereco_e_ganha_tag_propria(self):
        d = _base([_slc(2, 1, 1, "ISO"), _slc(3, 1, 2, "DF", num=1)])
        erros, avisos = validar(d)
        self.assertEqual(erros, [])
        self.assertEqual(d["slc"][0]["tag"], "L1ISO01")
        self.assertEqual(d["slc"][0]["end"], "-")
        self.assertEqual(d["slc"][1]["tag"], "L1DF001")
        self.assertEqual(d["slc"][1]["end"], "1D001")

    def test_endereco_fixado_mantem_numero_e_as_demais_pulam_sem_aviso(self):
        d = _base([
            _slc(2, 1, 1, "DF"), _slc(3, 1, 2, "DF"),
            _slc(4, 1, 3, "DF", num=2, tag="DF-FIXO", fixado=True),
            _slc(5, 1, 4, "DF"),
        ])
        erros, avisos = validar(d)
        self.assertEqual(erros, [])
        enderecos = [x["end"] for x in d["slc"]]
        self.assertEqual(enderecos, ["1D001", "1D003", "1D002", "1D004"])
        # linha fixada não gera aviso de divergência, mesmo com tag/num "antigos".
        self.assertFalse(any("linha 4" in a for a in avisos))

    def test_endereco_fixado_fora_da_faixa_da_erro(self):
        d = _base([_slc(2, 1, 1, "DF", num=999, fixado=True)])
        erros, avisos = validar(d)
        self.assertTrue(any("fora da faixa" in e for e in erros))

    def test_tag_painel_com_espaco_ou_mais_de_12_caracteres_da_erro(self):
        d = _base([_slc(2, 1, 1, "DF", num=1)], tag_painel="CAI 01")
        erros, _ = validar(d)
        self.assertTrue(any("não pode ter espaços" in e for e in erros))

        d2 = _base([_slc(2, 1, 1, "DF", num=1)], tag_painel="CAI-ZERO-UM-MUITO-LONGO")
        erros2, _ = validar(d2)
        self.assertTrue(any("máximo 12 caracteres" in e for e in erros2))

    def test_avisadores_tag_automatica_por_circuito(self):
        d = _base(
            [_slc(2, 1, 1, "MC", num=1, tag="MC-01")],
            circuitos=[{"linha": 2, "circuito": "NAC-R", "origem": "MC-01", "area": "A", "elr": ""}],
            avisadores=[
                {"linha": 2, "circuito": "NAC-R", "seq": 1, "tag": "AV-01", "area": "A", "modelo": "P2RL"},
                {"linha": 3, "circuito": "NAC-R", "seq": 2, "tag": "AV-02", "area": "A", "modelo": "P2RL"},
            ],
        )
        erros, avisos = validar(d)
        self.assertEqual(erros, [])
        self.assertEqual([a["tag"] for a in d["avisadores"]], ["NAC-RAV01", "NAC-RAV02"])

    def test_circuito_de_modulo_resolve_origem_pela_tag_informada_ou_pela_calculada(self):
        # a planilha referencia a tag ANTIGA digitada ("MC-01"); depois do endereçamento
        # automático a tag do dispositivo passa a ser "L1MC001" - a origem tem que continuar resolvendo.
        d = _base(
            [_slc(2, 1, 1, "MC", num=1, tag="MC-01")],
            circuitos=[{"linha": 2, "circuito": "NAC-R", "origem": "MC-01", "area": "A", "elr": ""}],
        )
        erros, _ = validar(d)
        self.assertEqual(erros, [])
        self.assertEqual(d["circuitos"][0]["origem_tag"], "L1MC001")

        # e também resolve se a planilha já usar a tag calculada diretamente.
        d2 = _base(
            [_slc(2, 1, 1, "MC", num=1, tag="MC-01")],
            circuitos=[{"linha": 2, "circuito": "NAC-R", "origem": "L1MC001", "area": "A", "elr": ""}],
        )
        erros2, _ = validar(d2)
        self.assertEqual(erros2, [])
        self.assertEqual(d2["circuitos"][0]["origem_tag"], "L1MC001")


if __name__ == "__main__":
    unittest.main()
