import unittest

from app.sdai_diagrama.dados import validar


def _slc(linha, laco, seq, tipo, num=None, tag="", local="A", fixado=False, campo_cod="", campo_desc="", evento=""):
    return {"linha": linha, "laco": laco, "seq": seq, "tipo": tipo, "num": num, "tag": tag, "local": local,
            "modelo": "", "campo_cod": campo_cod, "campo_desc": campo_desc, "endereco_fixado": fixado,
            "evento": evento}


def _iso(linha, laco, seq, local="A", tag=""):
    return _slc(linha, laco, seq, "ISO", tag=tag, local=local)


def _local(linha1="ÁREA A", linha2="", pavimento="Térreo", area_m2=100.0, maior_dimensao_m=15.0,
           zona_deteccao="ZD-A", zona_alarme="ZA1"):
    return {"linha1": linha1, "linha2": linha2, "pavimento": pavimento, "area_m2": area_m2,
            "maior_dimensao_m": maior_dimensao_m, "zona_deteccao": zona_deteccao, "zona_alarme": zona_alarme}


def _circ(linha, circuito, origem, local="A", funcao="", zonas_alarme=None):
    return {"linha": linha, "circuito": circuito, "origem": origem, "local": local, "elr": "",
            "funcao": funcao, "zonas_alarme": zonas_alarme or []}


def _base(slc, circuitos=None, avisadores=None, tag_painel="CAI-01", locais=None, zonas_alarme=None,
          bookend_iso=True, saidas_modulo=None, regras_ce=None, manual_ce=None):
    """`bookend_iso=True` (padrão) acrescenta um ISO em seq=0 e seq=999 de cada laço usado em
    `slc` (mesmo local do 1º/último dispositivo real) - isso satisfaz a regra de isolador no
    início/fim do laço (item 6a) sem mexer nos seq/tags que os testes de outras regras já
    conferem (gaps de sequência não importam pro algoritmo, só a ordem relativa)."""
    slc = list(slc)
    if bookend_iso:
        por_laco = {}
        for x in slc:
            por_laco.setdefault(x["laco"], []).append(x)
        extras = []
        for laco, itens in por_laco.items():
            itens_ordenados = sorted(itens, key=lambda x: x["seq"])
            extras.append(_iso(0, laco, 0, local=itens_ordenados[0]["local"]))
            extras.append(_iso(0, laco, 999, local=itens_ordenados[-1]["local"]))
        slc = slc + extras
    locais_dict = locais if locais is not None else {"A": _local(), "B": _local("ÁREA B", zona_deteccao="ZD-B", zona_alarme="ZA2")}
    return {"projeto": {"tecnologia": "NFS-320", "tag_painel": tag_painel}, "locais": locais_dict,
            "zonas_alarme": zonas_alarme if zonas_alarme is not None else {"ZA1": "Zona 1", "ZA2": "Zona 2"},
            "slc": slc, "circuitos": circuitos or [], "avisadores": avisadores or [],
            "saidas_modulo": saidas_modulo or [], "regras_ce": regras_ce, "manual_ce": manual_ce or {}}


class TestValidarEndereco(unittest.TestCase):
    def test_tags_e_enderecos_automaticos_pela_sequencia(self):
        d = _base([
            _slc(2, 1, 1, "DF", num=1, tag="DF-01"), _slc(3, 1, 2, "AM", num=1, tag="AM-01"),
            _slc(4, 1, 3, "MM", num=1, tag="MM-01"), _slc(5, 1, 4, "MC", num=1, tag="MC-01"),
            _slc(6, 1, 5, "MR", num=1, tag="MR-01"), _slc(7, 1, 6, "DF", num=2, tag="DF-02"),
        ])
        erros, avisos = validar(d)
        self.assertEqual(erros, [])
        tags = [x["tag"] for x in d["slc"] if x["tipo"] != "ISO"]
        self.assertEqual(tags, ["L1DF001", "L1AM001", "L1MM002", "L1MC003", "L1MR004", "L1DF002"])
        # tag informada ("DF-01" etc.) difere da calculada -> vira aviso, não erro.
        self.assertTrue(any("informada difere da calculada" in a for a in avisos))

    def test_iso_nao_consome_endereco_e_ganha_tag_propria(self):
        d = _base([_slc(2, 1, 1, "ISO"), _slc(3, 1, 2, "DF", num=1), _iso(4, 1, 3)], bookend_iso=False)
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
        enderecos = [x["end"] for x in d["slc"] if x["tipo"] != "ISO"]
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
            circuitos=[{"linha": 2, "circuito": "NAC-R", "origem": "MC-01", "local": "A", "elr": ""}],
            avisadores=[
                {"linha": 2, "circuito": "NAC-R", "seq": 1, "tag": "AV-01", "local": "A", "modelo": "P2RL"},
                {"linha": 3, "circuito": "NAC-R", "seq": 2, "tag": "AV-02", "local": "A", "modelo": "P2RL"},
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
            circuitos=[{"linha": 2, "circuito": "NAC-R", "origem": "MC-01", "local": "A", "elr": ""}],
        )
        erros, _ = validar(d)
        self.assertEqual(erros, [])
        self.assertEqual(d["circuitos"][0]["origem_tag"], "L1MC001")

        # e também resolve se a planilha já usar a tag calculada diretamente.
        d2 = _base(
            [_slc(2, 1, 1, "MC", num=1, tag="MC-01")],
            circuitos=[{"linha": 2, "circuito": "NAC-R", "origem": "L1MC001", "local": "A", "elr": ""}],
        )
        erros2, _ = validar(d2)
        self.assertEqual(erros2, [])
        self.assertEqual(d2["circuitos"][0]["origem_tag"], "L1MC001")

    def test_equipamento_conectado_tag_acima_de_12_caracteres_da_erro(self):
        d = _base([_slc(2, 1, 1, "MM", num=1, campo_cod="X" * 13, campo_desc="ok")])
        erros, _ = validar(d)
        self.assertTrue(any("máximo 12 caracteres" in e for e in erros))

    def test_equipamento_conectado_tag_com_12_caracteres_nao_da_erro(self):
        d = _base([_slc(2, 1, 1, "MM", num=1, campo_cod="X" * 12, campo_desc="ok")])
        erros, _ = validar(d)
        self.assertEqual(erros, [])

    def test_equipamento_conectado_descricao_acima_de_30_caracteres_da_erro(self):
        d = _base([_slc(2, 1, 1, "MM", num=1, campo_cod="FS", campo_desc="X" * 31)])
        erros, _ = validar(d)
        self.assertTrue(any("máximo 30 caracteres" in e for e in erros))

    def test_equipamento_conectado_descricao_com_30_caracteres_nao_da_erro(self):
        d = _base([_slc(2, 1, 1, "MM", num=1, campo_cod="FS", campo_desc="X" * 30)])
        erros, _ = validar(d)
        self.assertEqual(erros, [])

    def test_mc_origem_de_nac_sem_equipamento_conectado_fica_vazio_sem_erro_nem_aviso(self):
        # antes, um MC origem de NAC sem TAG/Descrição ganhava um auto-preenchimento
        # ("Ver circuitos NAC") - isso foi removido: TAG/Descrição do equipamento conectado
        # são opcionais de verdade, mesmo quando o MC já está ligado por um circuito NAC.
        d = _base(
            [_slc(2, 1, 1, "MC", num=1, tag="MC-01")],
            circuitos=[{"linha": 2, "circuito": "NAC-R", "origem": "MC-01", "local": "A", "elr": ""}],
        )
        erros, avisos = validar(d)
        self.assertEqual(erros, [])
        self.assertEqual(d["slc"][0]["campo_cod"], "")
        self.assertEqual(d["slc"][0]["campo_desc"], "")
        self.assertFalse(any("equipamento" in a.lower() for a in avisos))


class TestValidarLocaisEZonas(unittest.TestCase):
    """Item 6: isolador (6a), zona de detecção (6b), zona de alarme (6c) e zona exclusiva (6d)."""

    def test_local_usado_mas_nao_cadastrado_da_erro(self):
        d = _base([_slc(2, 1, 1, "DF", num=1, local="X")], bookend_iso=False)
        d["slc"] = [_iso(1, 1, 0, local="X"), d["slc"][0], _iso(3, 1, 2, local="X")]
        erros, _ = validar(d)
        self.assertTrue(any("local 'X' usado mas não cadastrado" in e for e in erros))

    def test_sem_local_selecionado_da_erro(self):
        d = _base([_slc(2, 1, 1, "DF", num=1, local="")], bookend_iso=False)
        d["slc"] = [_iso(1, 1, 0, local=""), d["slc"][0], _iso(3, 1, 2, local="")]
        erros, _ = validar(d)
        self.assertTrue(any("sem local selecionado" in e for e in erros))

    def test_falta_isolador_no_inicio_do_laco_da_erro(self):
        d = _base([_slc(2, 1, 1, "DF", num=1)], bookend_iso=False)
        d["slc"].append(_iso(3, 1, 999))  # só o fechamento, sem abertura
        erros, _ = validar(d)
        self.assertTrue(any("falta isolador no início do laço" in e for e in erros))

    def test_falta_isolador_no_fim_do_laco_da_erro(self):
        d = _base([_slc(2, 1, 1, "DF", num=1)], bookend_iso=False)
        d["slc"].insert(0, _iso(1, 1, 0))  # só a abertura, sem fechamento
        erros, _ = validar(d)
        self.assertTrue(any("falta isolador no fim do laço" in e for e in erros))

    def test_falta_isolador_na_troca_de_local_da_erro(self):
        d = _base([
            _slc(2, 1, 1, "DF", num=1, local="A"),
            _slc(3, 1, 2, "DF", num=2, local="B"),  # troca de local sem ISO no meio
        ])
        erros, _ = validar(d)
        self.assertTrue(any("falta isolador na troca de local" in e and "'A' para 'B'" in e for e in erros))

    def test_isolador_em_cada_troca_de_local_fica_valido(self):
        d = _base([
            _slc(2, 1, 1, "DF", num=1, local="A"),
            _iso(3, 1, 2, local="B"),
            _slc(4, 1, 3, "DF", num=1, local="B"),
        ])
        erros, _ = validar(d)
        self.assertEqual([e for e in erros if "isolador" in e], [])

    def test_zona_de_deteccao_nao_contigua_da_erro_classe_a(self):
        # A, B, A de novo (zona de A volta a aparecer depois de B no meio) - mesmo com isolador
        # em cada troca de local, a ZONA fica "quebrada" no meio do laço.
        d = _base([
            _slc(2, 1, 1, "DF", num=1, local="A"),
            _iso(3, 1, 2, local="B"),
            _slc(4, 1, 3, "DF", num=1, local="B"),
            _iso(5, 1, 4, local="A"),
            _slc(6, 1, 5, "DF", num=2, local="A"),
        ])
        erros, _ = validar(d)
        self.assertTrue(any("não fica contígua no cabo" in e for e in erros))

    def test_zona_de_deteccao_area_acima_do_limite_da_erro(self):
        locais = {"A": _local(area_m2=1700.0)}
        d = _base([_slc(2, 1, 1, "DF", num=1)], locais=locais, zonas_alarme={"ZA1": "Zona 1"})
        erros, _ = validar(d)
        self.assertTrue(any("área total" in e and "acima do limite" in e for e in erros))

    def test_zona_de_deteccao_dimensao_acima_do_limite_da_erro(self):
        locais = {"A": _local(maior_dimensao_m=150.0)}
        d = _base([_slc(2, 1, 1, "DF", num=1)], locais=locais, zonas_alarme={"ZA1": "Zona 1"})
        erros, _ = validar(d)
        self.assertTrue(any("maior dimensão" in e and "acima do limite" in e for e in erros))

    def test_zona_de_deteccao_mais_de_um_pavimento_da_erro(self):
        locais = {
            "A": _local(pavimento="Térreo", zona_deteccao="ZD-X"),
            "B": _local("ÁREA B", pavimento="1º Pavimento", zona_deteccao="ZD-X", zona_alarme="ZA1"),
        }
        d = _base([
            _slc(2, 1, 1, "DF", num=1, local="A"),
            _iso(3, 1, 2, local="B"),
            _slc(4, 1, 3, "DF", num=1, local="B"),
        ], locais=locais, zonas_alarme={"ZA1": "Zona 1"})
        erros, _ = validar(d)
        self.assertTrue(any("abrange mais de um pavimento" in e for e in erros))

    def test_zona_de_deteccao_mais_de_20_dispositivos_da_erro(self):
        itens = []
        for i in range(21):
            itens.append(_slc(10 + i, 1, i + 1, "DF", num=i + 1))
        d = _base(itens)
        erros, _ = validar(d)
        self.assertTrue(any("21 dispositivos de detecção" in e and "acima do limite de 20" in e for e in erros))

    def test_zona_de_deteccao_ate_20_dispositivos_nao_da_erro_de_limite(self):
        itens = [_slc(10 + i, 1, i + 1, "DF", num=i + 1) for i in range(20)]
        d = _base(itens)
        erros, _ = validar(d)
        self.assertEqual([e for e in erros if "dispositivos de detecção" in e], [])

    def test_zona_de_deteccao_com_dado_em_branco_da_aviso_nao_erro(self):
        locais = {"A": _local(area_m2=None)}
        d = _base([_slc(2, 1, 1, "DF", num=1)], locais=locais, zonas_alarme={"ZA1": "Zona 1"})
        erros, avisos = validar(d)
        self.assertEqual(erros, [])
        self.assertTrue(any("área, maior dimensão ou pavimento em branco" in a for a in avisos))

    def test_zona_de_deteccao_em_duas_zonas_de_alarme_da_erro(self):
        locais = {
            "A": _local(pavimento="Térreo", zona_deteccao="ZD-X", zona_alarme="ZA1"),
            "B": _local("ÁREA B", pavimento="Térreo", zona_deteccao="ZD-X", zona_alarme="ZA2"),
        }
        d = _base([
            _slc(2, 1, 1, "DF", num=1, local="A"),
            _iso(3, 1, 2, local="B"),
            _slc(4, 1, 3, "DF", num=1, local="B"),
        ], locais=locais, zonas_alarme={"ZA1": "Zona 1", "ZA2": "Zona 2"})
        erros, _ = validar(d)
        self.assertTrue(any("mais de uma zona de alarme" in e for e in erros))

    def test_zona_alarme_nao_cadastrada_da_erro(self):
        locais = {"A": _local(zona_alarme="ZA-FANTASMA")}
        d = _base([_slc(2, 1, 1, "DF", num=1)], locais=locais, zonas_alarme={})
        erros, _ = validar(d)
        self.assertTrue(any("zona de alarme 'ZA-FANTASMA'" in e and "não cadastrada" in e for e in erros))

    def test_zona_exclusiva_mista_da_aviso(self):
        d = _base([
            _slc(2, 1, 1, "DF", num=1),
            _slc(3, 1, 2, "MM", num=1, campo_cod="FS-01", campo_desc="Chave de fluxo"),
        ])
        erros, avisos = validar(d)
        self.assertEqual(erros, [])
        self.assertTrue(any("parece misturar detecção de uso exclusivo" in a for a in avisos))

    def test_zona_exclusiva_so_dispositivos_do_mesmo_tipo_nao_da_aviso(self):
        d = _base([
            _slc(2, 1, 1, "MM", num=1, campo_cod="FS-01", campo_desc="Chave de fluxo"),
            _slc(3, 1, 2, "MM", num=2, campo_cod="FS-02", campo_desc="Chave de fluxo"),
        ])
        erros, avisos = validar(d)
        self.assertEqual(erros, [])
        self.assertFalse(any("parece misturar detecção de uso exclusivo" in a for a in avisos))

    def test_cenario_completo_bem_formado_sem_erros_nem_avisos_de_local_ou_zona(self):
        locais = {
            "A": _local("ÁREA A", "CASA DE BOMBAS", "Térreo", 180.0, 18.0, "ZD-A", "ZA1"),
            "B": _local("ÁREA B", "SUBESTAÇÃO", "Térreo", 90.0, 12.0, "ZD-B", "ZA2"),
        }
        d = _base([
            _slc(2, 1, 1, "DF", num=1, local="A"), _slc(3, 1, 2, "AM", num=1, local="A"),
            _iso(4, 1, 3, local="B"),
            _slc(5, 1, 4, "DF", num=2, local="B"),
        ], locais=locais, zonas_alarme={"ZA1": "Zona 1", "ZA2": "Zona 2"})
        erros, avisos = validar(d)
        self.assertEqual(erros, [])
        self.assertFalse(any("zona" in a.lower() or "local" in a.lower() for a in avisos))


class TestCausaEfeito(unittest.TestCase):
    """Matriz de causa e efeito gerada pelos dados (item 8) — ver dados.calcular_causa_efeito."""

    def _ce(self, d):
        erros, avisos = validar(d)
        self.assertEqual(erros, [], erros)
        return d["ce"], avisos

    def _marca(self, ce, chave_ent, chave_sai):
        i = next(k for k, e in enumerate(ce["entradas"]) if e["chave"] == chave_ent)
        j = next(k for k, s in enumerate(ce["saidas"]) if s["chave"] == chave_sai)
        return ce["marcas"].get((i, j))

    def test_zona_de_deteccao_aciona_nac_da_mesma_zona_de_alarme(self):
        d = _base([_slc(2, 1, 1, "DF", num=1, local="A")],
                 circuitos=[_circ(2, "NAC1", "NAC1", local="A", funcao="Evacuação", zonas_alarme=["ZA1"])])
        ce, _ = self._ce(d)
        m = self._marca(ce, "zona:ZD-A", "nac:NAC1")
        self.assertEqual(m, {"valor": True, "manual": False})

    def test_zona_nao_aciona_nac_de_outra_zona_de_alarme(self):
        d = _base([_slc(2, 1, 1, "DF", num=1, local="A")],
                 circuitos=[_circ(2, "NAC2", "NAC2", local="B", funcao="Evacuação", zonas_alarme=["ZA2"])])
        ce, _ = self._ce(d)
        self.assertIsNone(self._marca(ce, "zona:ZD-A", "nac:NAC2"))

    def test_mm_com_evento_supervisao_aciona_rele_supervisory_nao_alarm(self):
        d = _base([_slc(2, 1, 1, "MM", num=1, tag="MM-X", evento="Supervisão", local="A")])
        ce, _ = self._ce(d)
        self.assertEqual(self._marca(ce, "mm:L1MM001", "rele:SUPERVISORY"), {"valor": True, "manual": False})
        self.assertIsNone(self._marca(ce, "mm:L1MM001", "rele:ALARM"))

    def test_rele_central_sempre_presente_e_nao_restrito_a_zona(self):
        d = _base([_slc(2, 1, 1, "DF", num=1, local="B")])  # local B -> ZA2, nenhum NAC configurado
        ce, _ = self._ce(d)
        self.assertIn("rele:ALARM", [s["chave"] for s in ce["saidas"]])
        self.assertEqual(self._marca(ce, "zona:ZD-B", "rele:ALARM"), {"valor": True, "manual": False})

    def test_evento_mm_invalido_da_erro(self):
        d = _base([_slc(2, 1, 1, "MM", num=1, tag="MM-X", evento="Evento Inexistente")])
        erros, _ = validar(d)
        self.assertTrue(any("evento 'Evento Inexistente' inválido" in e for e in erros))

    def test_saida_modulo_tag_inexistente_da_erro(self):
        d = _base([_slc(2, 1, 1, "DF", num=1)],
                 saidas_modulo=[{"linha": 2, "tag": "MR-FANTASMA", "funcao": "Fechar damper", "zonas_alarme": []}])
        erros, _ = validar(d)
        self.assertTrue(any("não é um módulo MR/MC do laço" in e for e in erros))

    def test_saida_modulo_resolve_pela_tag_informada_e_aciona_pela_zona_certa(self):
        d = _base([_slc(2, 1, 1, "MR", num=1, tag="MR-18", local="A")],
                 saidas_modulo=[{"linha": 2, "tag": "MR-18", "funcao": "Fechar damper", "zonas_alarme": ["ZA1"]}])
        ce, _ = self._ce(d)
        self.assertIn("mod:L1MR001", [s["chave"] for s in ce["saidas"]])

    def test_saida_zona_de_alarme_nao_cadastrada_da_erro(self):
        d = _base([_slc(2, 1, 1, "DF", num=1)],
                 circuitos=[_circ(2, "NAC1", "NAC1", funcao="Evacuação", zonas_alarme=["ZA-FANTASMA"])])
        erros, _ = validar(d)
        self.assertTrue(any("ZA-FANTASMA" in e and "não cadastrada" in e for e in erros))

    def test_ajuste_manual_sobrepoe_o_automatico_e_fica_marcado(self):
        d = _base([_slc(2, 1, 1, "MM", num=1, tag="MM-X", evento="Supervisão", local="A")],
                 circuitos=[_circ(2, "NAC1", "NAC1", local="A", funcao="Evacuação", zonas_alarme=["ZA1"])],
                 manual_ce={("mm:L1MM001", "nac:NAC1"): True})
        ce, _ = self._ce(d)
        # Supervisão não aciona Evacuação pela regra padrão - só pelo ajuste manual.
        self.assertEqual(self._marca(ce, "mm:L1MM001", "nac:NAC1"), {"valor": True, "manual": True})

    def test_ajuste_manual_pode_desligar_uma_marca_automatica(self):
        d = _base([_slc(2, 1, 1, "DF", num=1, local="A")],
                 circuitos=[_circ(2, "NAC1", "NAC1", local="A", funcao="Evacuação", zonas_alarme=["ZA1"])],
                 manual_ce={("zona:ZD-A", "nac:NAC1"): False})
        ce, _ = self._ce(d)
        self.assertEqual(self._marca(ce, "zona:ZD-A", "nac:NAC1"), {"valor": False, "manual": True})


if __name__ == "__main__":
    unittest.main()
