"""
Testes do módulo Memorial Descritivo SDAI (Seção 9 do prompt do módulo):
geração completa, remoção condicional por solução/documento, substituição
de campos (inclusive em runs divididos e em cabeçalho/rodapé), reconstrução
de DOCUMENTOS DE REFERÊNCIA, documentos extras, ausência de marcadores/
placeholders residuais, validade do .docx gerado (inclusive round-trip real
via LibreOffice quando disponível) e as validações/avisos da Seção 6.

Sem pytest — roda com `python -m unittest` (stdlib), como o resto do
projeto (ver app/risco5419/tests/test_exportacao_docx.py).
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from docx import Document  # noqa: E402
from lxml import etree  # noqa: E402

from app.memorial_sdai import gerador as g  # noqa: E402
from app.memorial_sdai import validacoes  # noqa: E402

TODAS_SOLUCOES = {
    "fumaca_pontual", "aspiracao", "linear_fumaca", "calor_pontual", "linear_calor", "chama",
    "combinados", "acionadores", "aviso_sonoro", "aviso_visual", "duto", "supressao", "chuveiros",
    "controle_fumaca", "monit_remoto", "interfaces", "wireless", "tunel",
    "infra_topologia_aberta", "infra_topologia_anel", "infra_topologia_redundante",
    "infra_classe_a", "infra_classe_b", "infra_classe_x", "infra_classe_w",
    "infra_bandejas", "infra_eletrodutos", "infra_aparente",
}
TODOS_DOCUMENTOS = {
    "memorial_descritivo", "lista_materiais", "lista_equipamentos", "folha_dados",
    "desenhos_instalacao", "diagrama_rede", "memoria_calculo_baterias", "isometrico_aspiracao",
}


def _memorial(**over):
    base = dict(
        cliente="Indústria Teste LTDA", municipio="Vitória", uf="ES",
        empreendimento="Galpão 3", numero_documento="1234-56-7890", revisao="Rev. 0",
        data=None, responsavel_tecnico="Eng. Fulano", crea="123456-ES",
    )
    base.update(over)
    return SimpleNamespace(**base)


def _gerar(solucoes, documentos, mapa=None):
    mapa = mapa or g.carregar_mapa()
    doc = g.abrir_modelo()
    relatorio = g.gerar_a_partir_da_selecao(doc, mapa, solucoes, documentos)
    return doc, relatorio, mapa


def _titulos(doc):
    return {g.normalizar(p.text) for p in doc.paragraphs if g.nivel_titulo(p) is not None}


def _texto_completo(doc):
    partes = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                partes.append(cell.text)
    return g.normalizar("\n".join(partes))


class TestGeracaoTudoSelecionado(unittest.TestCase):
    def test_tudo_selecionado_nao_remove_nada_e_sem_marcadores(self):
        doc, rel, _mapa = _gerar(TODAS_SOLUCOES, TODOS_DOCUMENTOS)
        self.assertEqual(rel["removidos"], [])
        self.assertTrue(g.nenhum_marcador_sobrou(doc))
        titulos = _titulos(doc)
        for esperado in ("Detector de fumaça por aspiração", "Detector linear de fumaça",
                          "Detector de chama", "Topologia aberta", "Classe W", "Bandejas:"):
            self.assertIn(g.normalizar(esperado), titulos)


class TestRemocaoPorSolucao(unittest.TestCase):
    def test_sem_aspiracao_remove_capitulo_e_isometrico(self):
        doc, rel, _mapa = _gerar(TODAS_SOLUCOES - {"aspiracao"}, TODOS_DOCUMENTOS)
        titulos = _titulos(doc)
        self.assertNotIn(g.normalizar("Detector de fumaça por aspiração"), titulos)
        self.assertNotIn(g.normalizar("ISOMETRICO DO SISTEMA DE ASPIRAÇÃO DE AR"), titulos)
        self.assertIn("Detector de fumaça por aspiração", rel["removidos"])
        self.assertIn("ISOMETRICO DO SISTEMA DE ASPIRAÇÃO DE AR", rel["removidos"])
        # O próximo capítulo do núcleo continua presente e acessível (prova
        # indireta de que a numeração automática, ligada ao estilo, não
        # ficou com um "buraco" de título órfão).
        self.assertIn(g.normalizar("Detector linear de fumaça"), titulos)

    def test_isometrico_marcado_sem_aspiracao_e_removido(self):
        doc, rel, _mapa = _gerar(TODAS_SOLUCOES - {"aspiracao"}, TODOS_DOCUMENTOS)
        self.assertIn("ISOMETRICO DO SISTEMA DE ASPIRAÇÃO DE AR", rel["removidos"])

    def test_nada_selecionado_mantem_nucleo(self):
        doc, rel, _mapa = _gerar(set(), {"memorial_descritivo"})
        titulos = _titulos(doc)
        for removido in ("Detector de fumaça por aspiração", "Detectores automáticos de incêndio",
                          "Avisadores de alarme de incêndio", "Avisadores visuais", "Classe A", "Classe W"):
            self.assertNotIn(g.normalizar(removido), titulos)
        for mantido in ("OBJETIVO", "Documentos de referência", "Critérios de projeto",
                        "Infraestrutura", "Comissionamento"):
            self.assertIn(g.normalizar(mantido), titulos)

    def test_sem_wireless_chama_linear_fumaca_remove_trechos_de_desenhos_de_instalacao(self):
        solucoes = TODAS_SOLUCOES - {"wireless", "chama", "linear_fumaca"}
        doc, rel, _mapa = _gerar(solucoes, TODOS_DOCUMENTOS)
        texto = _texto_completo(doc)
        self.assertNotIn(g.normalizar("detectores lineares de fumaça devem conter"), texto)
        self.assertNotIn(g.normalizar("instalação de detectores de chama devem conter"), texto)
        self.assertNotIn(g.normalizar("caminhos de transmissão por rádio devem também apresentar"), texto)
        self.assertNotIn(g.normalizar("instalação de componentes utilizando caminhos de transmissão por rádio"), texto)
        # capítulos próprios de chama/wireless também saem
        titulos = _titulos(doc)
        self.assertNotIn(g.normalizar("Detector de chama"), titulos)
        self.assertNotIn(g.normalizar("Caminho de transmissão por rádio (wireless)"), titulos)

    def test_so_aspiracao_mantem_so_os_trechos_de_aspiracao(self):
        doc, rel, _mapa = _gerar({"aspiracao"}, {"memorial_descritivo", "isometrico_aspiracao"})
        titulos = _titulos(doc)
        self.assertIn(g.normalizar("Detector de fumaça por aspiração"), titulos)
        self.assertIn(g.normalizar("ISOMETRICO DO SISTEMA DE ASPIRAÇÃO DE AR"), titulos)
        texto = _texto_completo(doc)
        self.assertIn(g.normalizar("detectores de fumaça por aspiração devem conter"), texto)
        self.assertNotIn(g.normalizar("detectores lineares de fumaça devem conter"), texto)


class TestDocumentosExtras(unittest.TestCase):
    def test_documento_extra_insere_subcapitulo_sem_numero_digitado(self):
        doc, _rel, _mapa = _gerar(set(), {"memorial_descritivo"})
        g.inserir_documentos_extras(doc, [
            {"titulo": "Plano de Testes de Aceitação", "descricao": "Descrição do plano extra."},
        ])
        titulos_h3 = [p.text.strip() for p in doc.paragraphs if p.style.name in ("Heading 3", "Título 3")]
        self.assertIn("Plano de Testes de Aceitação", titulos_h3)
        novo = next(p for p in doc.paragraphs if p.text.strip() == "Plano de Testes de Aceitação")
        self.assertRegex(novo.text, r"^[^\d]")  # nenhum número digitado no próprio texto do título


class TestSubstituicaoDeCampos(unittest.TestCase):
    def test_campos_substituidos_no_corpo_real(self):
        doc, _rel, _mapa = _gerar(set(), {"memorial_descritivo"})
        memorial = _memorial()
        campos = g.campos_do_memorial(memorial)
        g.substituir_campos(doc, campos)
        texto = "\n".join(p.text for p in doc.paragraphs)
        self.assertIn("Vitória", texto)
        self.assertIn("ES", texto)
        self.assertIn("Indústria Teste LTDA", texto)
        self.assertIn("Corpo de Bombeiros Militar do Espírito Santo", texto)
        self.assertNotIn("{{", texto)
        self.assertNotIn("Fazenda Carboval", texto)

    def test_substituicao_funciona_com_texto_dividido_em_varios_runs(self):
        doc = Document()
        p = doc.add_paragraph()
        p.add_run("Projeto para {{clie")
        p.add_run("nte}} em {{municipio")
        p.add_run("}}/{{uf}}.")
        g.substituir_campos(doc, {"cliente": "ACME", "municipio": "Vitória", "uf": "ES"})
        self.assertEqual(p.text, "Projeto para ACME em Vitória/ES.")

    def test_substituicao_funciona_em_cabecalho_e_rodape(self):
        doc = Document()
        secao = doc.sections[0]
        p_header = secao.header.paragraphs[0]
        p_header.add_run("Documento de {{cliente}}")
        p_footer = secao.footer.add_paragraph()
        p_footer.add_run("Revisão para {{municipio}}/{{uf}}")

        g.substituir_campos(doc, {"cliente": "ACME", "municipio": "Vitória", "uf": "ES"})

        self.assertEqual(secao.header.paragraphs[0].text, "Documento de ACME")
        self.assertIn("Revisão para Vitória/ES", [p.text for p in secao.footer.paragraphs])

    def test_substituicao_funciona_em_tabela_aninhada(self):
        doc = Document()
        tabela = doc.add_table(rows=1, cols=1)
        tabela.cell(0, 0).text = "{{cliente}}"
        sub = tabela.cell(0, 0).add_table(rows=1, cols=1)
        sub.cell(0, 0).text = "{{municipio}}"
        g.substituir_campos(doc, {"cliente": "ACME", "municipio": "Vitória"})
        self.assertEqual(tabela.cell(0, 0).paragraphs[0].text, "ACME")
        self.assertEqual(sub.cell(0, 0).paragraphs[0].text, "Vitória")


class TestDocumentosDeReferencia(unittest.TestCase):
    def test_norma_adicional_aparece_agrupada_por_orgao_na_ordem_escolhida(self):
        doc, _rel, _mapa = _gerar(set(), {"memorial_descritivo"})
        normas = [
            {"orgao": "ABNT NBR", "codigo": "5410", "ano": "2004", "titulo": "Instalações elétricas de baixa tensão"},
            {"orgao": "ABNT NBR", "codigo": "17240", "ano": "2010", "titulo": "Sistemas de detecção e alarme de incêndio"},
            {"orgao": "Norma Ad-hoc XYZ", "codigo": "99", "ano": "2025", "titulo": "Norma digitada à mão"},
        ]
        g.substituir_documentos_referencia(doc, normas)

        titulo_cap = g.paragrafo_de_titulo(doc, "DOCUMENTOS DE REFERÊNCIA", 1)
        self.assertIsNotNone(titulo_cap)
        seguintes = []
        prox = titulo_cap._p.getnext()
        from docx.oxml.ns import qn
        from docx.text.paragraph import Paragraph
        while prox is not None and prox.tag == qn("w:p"):
            seguintes.append(Paragraph(prox, titulo_cap._parent).text)
            prox = prox.getnext()
        texto_cap = "\n".join(seguintes)
        self.assertIn("5410:2004", texto_cap)
        self.assertIn("17240:2010", texto_cap)
        self.assertIn("Norma Ad-hoc XYZ", texto_cap)
        self.assertIn("Norma digitada à mão", texto_cap)
        # ordem: ABNT NBR antes de Norma Ad-hoc XYZ (ordem escolhida pelo usuário)
        self.assertLess(texto_cap.index("5410:2004"), texto_cap.index("Norma digitada"))
        # os 3 parágrafos fixos finais continuam presentes
        self.assertIn("Em caso de conflito, os critérios estabelecidos neste documento prevalecem", texto_cap)

    def test_proximo_capitulo_nao_e_atingido(self):
        doc, _rel, _mapa = _gerar(set(), {"memorial_descritivo"})
        g.substituir_documentos_referencia(doc, [{"orgao": "ABNT NBR", "codigo": "5410", "ano": "2004", "titulo": "x"}])
        titulos_h1 = [p.text.strip() for p in doc.paragraphs if p.style.name in ("Heading 1", "Título 1")]
        self.assertIn("CRITERIOS DE PROJETO", [t.upper() for t in titulos_h1])


class TestResiduosEIntegridade(unittest.TestCase):
    def _gerar_completo(self, solucoes, documentos, extras=None, normas=None):
        doc, rel, mapa = _gerar(solucoes, documentos)
        g.inserir_documentos_extras(doc, extras or [])
        if normas:
            g.substituir_documentos_referencia(doc, normas)
        g.substituir_campos(doc, g.campos_do_memorial(_memorial()))
        return doc, rel, mapa

    def test_nenhum_residuo_de_marcador_ou_placeholder(self):
        doc, _rel, _mapa = self._gerar_completo(
            TODAS_SOLUCOES, TODOS_DOCUMENTOS,
            extras=[{"titulo": "Extra", "descricao": "Texto extra."}],
            normas=[{"orgao": "ABNT NBR", "codigo": "5410", "ano": "2004", "titulo": "x"}],
        )
        buf = BytesIO()
        doc.save(buf)
        buf.seek(0)
        with zipfile.ZipFile(buf) as z:
            xml_documento = z.read("word/document.xml").decode("utf-8")
        self.assertNotIn("[[SE:", xml_documento)
        self.assertNotIn("[[FIM:", xml_documento)
        self.assertNotIn("{{", xml_documento)

    def test_docx_gerado_e_um_zip_bem_formado(self):
        doc, _rel, _mapa = self._gerar_completo(set(), {"memorial_descritivo"})
        buf = BytesIO()
        doc.save(buf)
        buf.seek(0)
        with zipfile.ZipFile(buf) as z:
            self.assertIsNone(z.testzip())
            for nome in z.namelist():
                if nome.endswith(".xml") or nome.endswith(".rels"):
                    etree.fromstring(z.read(nome))
        buf.seek(0)
        Document(buf)  # reabre sem levantar exceção

    def test_quebras_de_secao_e_cabecalho_rodape_preservados_apos_remocao(self):
        doc_original = g.abrir_modelo()
        n_secoes_original = len(doc_original.sections)
        doc, _rel, _mapa = self._gerar_completo(set(), {"memorial_descritivo"})
        self.assertEqual(len(doc.sections), n_secoes_original)
        for secao in doc.sections:
            self.assertTrue(secao.footer.paragraphs or secao.footer.tables)

    @unittest.skipUnless(shutil.which("soffice"), "LibreOffice não disponível neste ambiente")
    def test_conversao_real_para_pdf_via_libreoffice(self):
        doc, _rel, _mapa = self._gerar_completo(TODAS_SOLUCOES, TODOS_DOCUMENTOS)
        with tempfile.TemporaryDirectory(prefix="sdai_pdf_test_") as tmp:
            tmp_path = Path(tmp)
            docx_path = tmp_path / "memorial.docx"
            doc.save(str(docx_path))
            resultado = subprocess.run(
                ["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(tmp_path), str(docx_path)],
                capture_output=True, timeout=120,
            )
            pdf_path = tmp_path / "memorial.pdf"
            self.assertEqual(resultado.returncode, 0, resultado.stderr.decode(errors="replace"))
            self.assertTrue(pdf_path.exists())
            self.assertGreater(pdf_path.stat().st_size, 1000)


class TestValidacoesSecao6(unittest.TestCase):
    def test_bloqueantes_quando_campos_obrigatorios_vazios(self):
        memorial = _memorial(cliente="", municipio="", uf="", numero_documento="")
        resultado = validacoes.validar(memorial, {"acionadores"}, set(), [], set())
        self.assertIn("Informe o cliente.", resultado["bloqueantes"])
        self.assertIn("Informe o município.", resultado["bloqueantes"])
        self.assertIn("Informe a UF.", resultado["bloqueantes"])
        self.assertIn("Informe o número do documento.", resultado["bloqueantes"])

    def test_bloqueante_sem_normas(self):
        memorial = _memorial()
        resultado = validacoes.validar(memorial, {"acionadores"}, set(), [], set())
        self.assertTrue(any("norma" in b.lower() for b in resultado["bloqueantes"]))

    def test_sem_bloqueantes_quando_tudo_preenchido(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"acionadores", "aviso_sonoro", "interfaces"}, set(),
            [{"orgao": "ABNT NBR", "codigo": "5410", "ano": "2004", "titulo": "x"}], set(),
        )
        self.assertEqual(resultado["bloqueantes"], [])

    def test_aviso_aspiracao_sem_isometrico(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"aspiracao", "acionadores", "aviso_sonoro"}, set(),
            [{"orgao": "x", "codigo": None, "ano": None, "titulo": "x"}], set(),
        )
        self.assertTrue(any("isométrico" in a.lower() for a in resultado["avisos"]))

    def test_sem_aviso_aspiracao_quando_isometrico_marcado(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"aspiracao", "acionadores", "aviso_sonoro"}, {"isometrico_aspiracao"},
            [{"orgao": "x", "codigo": None, "ano": None, "titulo": "x"}], set(),
        )
        self.assertFalse(any("isométrico" in a.lower() and "exige" in a.lower() for a in resultado["avisos"]))

    def test_aviso_isometrico_sem_aspiracao(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"acionadores", "aviso_sonoro"}, {"isometrico_aspiracao"},
            [{"orgao": "x", "codigo": None, "ano": None, "titulo": "x"}], set(),
        )
        self.assertTrue(any("removido" in a.lower() for a in resultado["avisos"]))

    def test_aviso_sem_deteccao_automatica_e_sem_acionadores(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"aviso_sonoro"}, set(),
            [{"orgao": "x", "codigo": None, "ano": None, "titulo": "x"}], set(),
        )
        self.assertTrue(any("acionador" in a.lower() for a in resultado["avisos"]))

    def test_sem_aviso_quando_ha_deteccao_automatica(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"fumaca_pontual", "aviso_sonoro"}, set(),
            [{"orgao": "x", "codigo": None, "ano": None, "titulo": "x"}], set(),
        )
        self.assertFalse(any("acionador" in a.lower() for a in resultado["avisos"]))

    def test_aviso_sem_avisador(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"acionadores"}, set(),
            [{"orgao": "x", "codigo": None, "ano": None, "titulo": "x"}], set(),
        )
        self.assertTrue(any("avisador" in a.lower() for a in resultado["avisos"]))

    def test_aviso_supressao_sem_interfaces(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"supressao", "acionadores", "aviso_sonoro"}, set(),
            [{"orgao": "x", "codigo": None, "ano": None, "titulo": "x"}], set(),
        )
        self.assertTrue(any("supressão" in a.lower() for a in resultado["avisos"]))

    def test_sem_aviso_supressao_com_interfaces(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"supressao", "interfaces", "acionadores", "aviso_sonoro"}, set(),
            [{"orgao": "x", "codigo": None, "ano": None, "titulo": "x"}], set(),
        )
        self.assertFalse(any("supressão" in a.lower() for a in resultado["avisos"]))

    def test_aviso_classe_x_sem_topologia_anel(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"acionadores", "aviso_sonoro"}, set(),
            [{"orgao": "x", "codigo": None, "ano": None, "titulo": "x"}], {"infra_classe_x"},
        )
        self.assertTrue(any("redundante" in a.lower() or "anel" in a.lower() for a in resultado["avisos"]))

    def test_sem_aviso_classe_x_com_topologia_anel(self):
        memorial = _memorial()
        resultado = validacoes.validar(
            memorial, {"acionadores", "aviso_sonoro"}, set(),
            [{"orgao": "x", "codigo": None, "ano": None, "titulo": "x"}],
            {"infra_classe_x", "infra_topologia_anel"},
        )
        self.assertFalse(any("anel" in a.lower() for a in resultado["avisos"]))


class TestEscaneamentoDeOcorrenciasSuspeitas(unittest.TestCase):
    def test_sem_ocorrencias_quando_solucao_bem_removida(self):
        mapa = g.carregar_mapa()
        doc, _rel, _mapa = _gerar(TODAS_SOLUCOES - {"aspiracao"}, TODOS_DOCUMENTOS - {"isometrico_aspiracao"})
        ocorrencias = validacoes.escanear_ocorrencias_suspeitas(doc, {"aspiracao"}, mapa)
        self.assertEqual(ocorrencias, [])

    def test_detecta_mencao_residual_de_solucao_excluida(self):
        mapa = g.carregar_mapa()
        doc = Document()
        doc.add_paragraph("Texto qualquer que ainda cita Detector de fumaça por aspiração por engano.")
        ocorrencias = validacoes.escanear_ocorrencias_suspeitas(doc, {"aspiracao"}, mapa)
        self.assertTrue(any(o["solucao_excluida"] == "aspiracao" for o in ocorrencias))


if __name__ == "__main__":
    unittest.main()
