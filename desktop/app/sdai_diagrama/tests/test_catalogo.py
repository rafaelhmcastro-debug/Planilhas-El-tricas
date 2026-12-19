import unittest

from app.sdai_diagrama.catalogo import (
    PERFIS, atribuir_enderecos_e_tags, atribuir_tags_avisadores, formatar_tag_avisador,
    formatar_tag_dispositivo, formatar_tag_isolador,
)

PF = PERFIS["NFS-320"]


def _disp(id_, laco, tipo, fixado=False, numero=None):
    return {"id": id_, "laco": laco, "tipo": tipo, "endereco_fixado": fixado, "numero_endereco": numero}


class TestAtribuirEnderecosETags(unittest.TestCase):
    def test_sequencial_simples_detectores_e_modulos_em_faixas_separadas(self):
        disps = [
            _disp("d1", 1, "DF"), _disp("d2", 1, "AM"), _disp("d3", 1, "MM"),
            _disp("d4", 1, "MC"), _disp("d5", 1, "MR"), _disp("d6", 1, "DF"),
        ]
        resultado, erros = atribuir_enderecos_e_tags(PF, disps)
        self.assertEqual(erros, [])
        por_id = {d["id"]: d for d in resultado}
        # Exemplo exato do pedido: DF(seq1)=D001, AM(2)=M001, MM(3)=M002, MC(4)=M003, MR(5)=M004, DF(6)=D002.
        self.assertEqual(por_id["d1"]["endereco"], "1D001")
        self.assertEqual(por_id["d2"]["endereco"], "1M001")
        self.assertEqual(por_id["d3"]["endereco"], "1M002")
        self.assertEqual(por_id["d4"]["endereco"], "1M003")
        self.assertEqual(por_id["d5"]["endereco"], "1M004")
        self.assertEqual(por_id["d6"]["endereco"], "1D002")
        self.assertEqual(por_id["d1"]["tag"], "L1DF001")
        self.assertEqual(por_id["d2"]["tag"], "L1AM001")
        self.assertEqual(por_id["d3"]["tag"], "L1MM002")
        self.assertEqual(por_id["d4"]["tag"], "L1MC003")
        self.assertEqual(por_id["d6"]["tag"], "L1DF002")

    def test_laco_2_tem_contagem_propria(self):
        disps = [_disp("a", 1, "DF"), _disp("b", 2, "DF"), _disp("c", 2, "MC")]
        resultado, erros = atribuir_enderecos_e_tags(PF, disps)
        self.assertEqual(erros, [])
        por_id = {d["id"]: d for d in resultado}
        self.assertEqual(por_id["b"]["tag"], "L2DF001")
        self.assertEqual(por_id["c"]["tag"], "L2MC001")

    def test_iso_nao_consome_numero_de_detector_ou_modulo_e_tem_contagem_propria(self):
        disps = [
            _disp("i1", 1, "ISO"), _disp("d1", 1, "DF"), _disp("i2", 1, "ISO"), _disp("d2", 1, "DF"),
        ]
        resultado, erros = atribuir_enderecos_e_tags(PF, disps)
        self.assertEqual(erros, [])
        por_id = {d["id"]: d for d in resultado}
        self.assertEqual(por_id["i1"]["tag"], "L1ISO01")
        self.assertEqual(por_id["i2"]["tag"], "L1ISO02")
        self.assertIsNone(por_id["i1"]["numero_endereco"])
        self.assertEqual(por_id["i1"]["endereco"], "-")
        # os detectores continuam numerados 1, 2 — o ISO não consumiu número de detector.
        self.assertEqual(por_id["d1"]["endereco"], "1D001")
        self.assertEqual(por_id["d2"]["endereco"], "1D002")

    def test_linha_fixada_mantem_numero_e_as_demais_pulam(self):
        # fixa o 3º detector da lista no número 2; os automáticos (1º, 2º, 4º) devem ficar 1, 3, 4.
        disps = [
            _disp("d1", 1, "DF"), _disp("d2", 1, "DF"),
            _disp("d3", 1, "DF", fixado=True, numero=2), _disp("d4", 1, "DF"),
        ]
        resultado, erros = atribuir_enderecos_e_tags(PF, disps)
        self.assertEqual(erros, [])
        por_id = {d["id"]: d for d in resultado}
        self.assertEqual(por_id["d1"]["numero_endereco"], 1)
        self.assertEqual(por_id["d3"]["numero_endereco"], 2)   # fixado, exatamente o digitado
        self.assertEqual(por_id["d2"]["numero_endereco"], 3)   # pulou o 2 (já tomado pela fixada)
        self.assertEqual(por_id["d4"]["numero_endereco"], 4)

    def test_fixada_fora_da_faixa_da_erro(self):
        disps = [_disp("d1", 1, "DF", fixado=True, numero=200)]
        _resultado, erros = atribuir_enderecos_e_tags(PF, disps)
        self.assertTrue(any("fora da faixa" in e for e in erros))

    def test_duas_fixadas_com_mesmo_numero_da_erro(self):
        disps = [
            _disp("d1", 1, "DF", fixado=True, numero=5), _disp("d2", 1, "DF", fixado=True, numero=5),
        ]
        _resultado, erros = atribuir_enderecos_e_tags(PF, disps)
        self.assertTrue(any("repetido" in e for e in erros))

    def test_excede_limite_de_detectores_do_laco_da_erro(self):
        disps = [_disp(f"d{i}", 1, "DF") for i in range(160)]
        _resultado, erros = atribuir_enderecos_e_tags(PF, disps)
        self.assertTrue(any("160 detectores" in e for e in erros))

    def test_modulos_nao_afetam_limite_de_detectores(self):
        disps = [_disp("d1", 1, "DF")] + [_disp(f"m{i}", 1, "MM") for i in range(159)]
        _resultado, erros = atribuir_enderecos_e_tags(PF, disps)
        self.assertEqual(erros, [])

    def test_nao_modifica_a_lista_recebida(self):
        disps = [_disp("d1", 1, "DF")]
        original = dict(disps[0])
        atribuir_enderecos_e_tags(PF, disps)
        self.assertEqual(disps[0], original)


class TestAtribuirTagsAvisadores(unittest.TestCase):
    def test_numera_por_circuito_reiniciando_a_cada_um(self):
        avs = [
            {"circuito": "NAC1", "sequencia": 1}, {"circuito": "NAC1", "sequencia": 2},
            {"circuito": "NAC2", "sequencia": 1},
        ]
        resultado = atribuir_tags_avisadores(avs)
        self.assertEqual(resultado[0]["tag"], "NAC1AV01")
        self.assertEqual(resultado[1]["tag"], "NAC1AV02")
        self.assertEqual(resultado[2]["tag"], "NAC2AV01")

    def test_nao_modifica_a_lista_recebida(self):
        avs = [{"circuito": "NAC1", "sequencia": 1}]
        original = dict(avs[0])
        atribuir_tags_avisadores(avs)
        self.assertEqual(avs[0], original)


class TestFormatadores(unittest.TestCase):
    def test_formatos_exatos_do_pedido(self):
        self.assertEqual(formatar_tag_dispositivo(1, "DT", 59), "L1DT059")
        self.assertEqual(formatar_tag_dispositivo(1, "DF", 1), "L1DF001")
        self.assertEqual(formatar_tag_dispositivo(1, "AM", 1), "L1AM001")
        self.assertEqual(formatar_tag_dispositivo(1, "MM", 2), "L1MM002")
        self.assertEqual(formatar_tag_dispositivo(2, "MC", 14), "L2MC014")
        self.assertEqual(formatar_tag_isolador(1, 1), "L1ISO01")
        self.assertEqual(formatar_tag_isolador(1, 2), "L1ISO02")
        self.assertEqual(formatar_tag_avisador("NAC1", 1), "NAC1AV01")


if __name__ == "__main__":
    unittest.main()
