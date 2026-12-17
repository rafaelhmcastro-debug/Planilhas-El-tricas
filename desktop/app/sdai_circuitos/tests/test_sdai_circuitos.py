"""
Teste de integração do módulo "Circuitos SDAI": sobe o app FastAPI completo
e refaz, via HTTP, o cadastro de áreas/laço SLC/circuitos NAC/avisadores,
os cálculos de impedância do SLC e queda de tensão do NAC
(`core.sdai_eletrica`), a importação/exportação da planilha do gerador de
diagrama (`app.sdai_diagrama`) e a geração do diagrama (.dxf/.pdf).

Sem pytest — roda com `python -m unittest` (stdlib), como o resto do projeto.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import ezdxf  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import criar_app  # noqa: E402

EXEMPLO_XLSX = Path(__file__).resolve().parents[2] / "sdai_diagrama" / "teste" / "entrada_exemplo.xlsx"


class TestCircuitosSdai(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.mkdtemp(prefix="pe_desktop_sdai_circuitos_")
        app = criar_app(pasta_dados=Path(self._tmp))
        self.client = TestClient(app)

    def _criar_projeto(self, numero="2026-02-0001"):
        return self.client.post("/api/projetos", json={
            "numero_projeto": numero, "nome_projeto": "Projeto Circuitos SDAI",
        }).json()

    def _criar_diagrama(self, pid):
        return self.client.post(f"/api/projetos/{pid}/sdai-circuitos", json={
            "cliente": "Indústria Teste LTDA", "documento": "DT-EI-0000-26-0001-001",
        }).json()

    # ---------------------------------------------------------------- CRUD

    def test_crud_diagrama_e_colecoes_aninhadas(self):
        c = self.client
        pid = self._criar_projeto()["id"]
        diagrama = self._criar_diagrama(pid)
        did = diagrama["id"]
        self.assertEqual(diagrama["cliente"], "Indústria Teste LTDA")
        self.assertEqual(diagrama["situacao"], "rascunho")

        obtido = c.get(f"/api/projetos/{pid}/sdai-circuitos/{did}").json()
        self.assertEqual(obtido["id"], did)

        atualizado = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}", json={
            "cliente": "Outro Cliente", "documento": "DT-EI-0000-26-0001-001",
        }).json()
        self.assertEqual(atualizado["cliente"], "Outro Cliente")

        revisoes = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/revisoes", json={
            "revisoes": [{"rev": "0", "te": "A", "descricao": "Emissão inicial", "por": "RC"}],
        }).json()
        self.assertEqual(len(revisoes), 1)

        areas = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/areas", json={
            "areas": [{"codigo": "A", "linha1": "ÁREA A", "linha2": "CASA DE BOMBAS"},
                      {"codigo": "B", "linha1": "ÁREA B", "linha2": "SUBESTAÇÃO"}],
        }).json()
        self.assertEqual(len(areas), 2)

        lacos = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/lacos", json={
            "lacos": [{"laco": 1, "classe": "B", "secao_mm2": 1.5}],
        }).json()
        self.assertEqual(len(lacos), 1)

        dispositivos = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/dispositivos-slc", json={
            "dispositivos": [
                {"laco": 1, "sequencia": 1, "tipo": "DF", "numero_endereco": 1, "tag": "DF-01",
                 "area_codigo": "A", "distancia_anterior_m": 30},
                {"laco": 1, "sequencia": 2, "tipo": "DF", "numero_endereco": 2, "tag": "DF-02",
                 "area_codigo": "A", "distancia_anterior_m": 15},
            ],
        }).json()
        self.assertEqual(len(dispositivos), 2)

        circuitos = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/circuitos", json={
            "circuitos": [{"nome_circuito": "NAC1", "origem": "NAC1", "area_codigo": "A"}],
        }).json()
        self.assertEqual(len(circuitos), 1)
        cid = circuitos[0]["id"]
        self.assertEqual(circuitos[0]["avisadores"], [])

        avisadores = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/circuitos/{cid}/avisadores", json={
            "avisadores": [
                {"sequencia": 1, "tag": "AV-01", "area_codigo": "A", "distancia_anterior_m": 50, "corrente_alarme_a": 0.1},
                {"sequencia": 2, "tag": "AV-02", "area_codigo": "A", "distancia_anterior_m": 50, "corrente_alarme_a": 0.1},
            ],
        }).json()
        self.assertEqual(len(avisadores), 2)

        ce = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/causa-efeito", json={
            "entradas": ["DF-01"], "saidas": ["NAC1"], "marcas": {"0,0": True},
        }).json()
        self.assertTrue(ce["marcas"]["0,0"])
        ce_lido = c.get(f"/api/projetos/{pid}/sdai-circuitos/{did}/causa-efeito").json()
        self.assertEqual(ce_lido["entradas"], ["DF-01"])

        # Remover um circuito via substituição em lote deve apagar seus avisadores também
        # (cascade via ORM, não bulk delete direto — ver nota no router): confere direto no
        # banco que a linha do avisador realmente sumiu, não só que a resposta do PUT veio vazia.
        import sqlite3
        resp_vazio = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/circuitos", json={"circuitos": []})
        self.assertEqual(resp_vazio.json(), [])
        con = sqlite3.connect(str(Path(self._tmp) / "dados.db"))
        total_avisadores = con.execute("SELECT COUNT(*) FROM sdai_avisadores WHERE circuito_id = ?", (cid,)).fetchone()[0]
        con.close()
        self.assertEqual(total_avisadores, 0, "avisadores do circuito removido ficaram órfãos no banco")

        duplicado_projeto = self._criar_projeto("2026-02-0002")
        duplicado = c.post(f"/api/projetos/{pid}/sdai-circuitos/{did}/duplicar", json={
            "projeto_id_destino": duplicado_projeto["id"],
        }).json()
        self.assertEqual(duplicado["projeto_id"], duplicado_projeto["id"])
        self.assertEqual(duplicado["cliente"], "Outro Cliente")

        resp = c.delete(f"/api/projetos/{pid}/sdai-circuitos/{did}")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(c.get(f"/api/projetos/{pid}/sdai-circuitos/{did}").status_code, 404)

    # ---------------------------------------------------------------- Cálculos

    def test_calcular_nac_bate_com_o_core(self):
        c = self.client
        pid = self._criar_projeto()["id"]
        did = self._criar_diagrama(pid)["id"]
        circuitos = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/circuitos", json={
            "circuitos": [{"nome_circuito": "NAC1", "secao_mm2": 1.5}],
        }).json()
        cid = circuitos[0]["id"]
        c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/circuitos/{cid}/avisadores", json={
            "avisadores": [
                {"sequencia": 1, "tag": "AV1", "distancia_anterior_m": 50, "corrente_alarme_a": 0.1},
                {"sequencia": 2, "tag": "AV2", "distancia_anterior_m": 50, "corrente_alarme_a": 0.1},
                {"sequencia": 3, "tag": "AV3", "distancia_anterior_m": 50, "corrente_alarme_a": 0.1},
            ],
        })
        resultados = c.post(f"/api/projetos/{pid}/sdai-circuitos/{did}/calcular-nac").json()
        self.assertEqual(len(resultados), 1)
        r = resultados[0]["resultado"]
        # Mesmo cenário de core/tests/test_sdai_eletrica.py::test_queda_ponto_a_ponto_tres_avisadores.
        self.assertAlmostEqual(r["queda_total_v"], 0.726, places=3)
        self.assertAlmostEqual(r["queda_total_pct"], 0.726 / 24 * 100, places=3)
        self.assertTrue(r["atende_queda_memorial"])
        self.assertEqual(r["dispositivo_tensao_critica"], "AV3")
        self.assertTrue(len(resultados[0]["memoria"]) >= 1)

    def test_calcular_slc_bate_com_o_core(self):
        c = self.client
        pid = self._criar_projeto()["id"]
        did = self._criar_diagrama(pid)["id"]
        c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/lacos", json={
            "lacos": [{"laco": 1, "classe": "B", "secao_mm2": 1.5}],
        })
        c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/dispositivos-slc", json={
            "dispositivos": [
                {"laco": 1, "sequencia": 1, "tipo": "DF", "tag": "D1", "distancia_anterior_m": 100},
                {"laco": 1, "sequencia": 2, "tipo": "DF", "tag": "D2", "distancia_anterior_m": 100},
                {"laco": 1, "sequencia": 3, "tipo": "DF", "tag": "D3", "distancia_anterior_m": 100},
            ],
        })
        resultados = c.post(f"/api/projetos/{pid}/sdai-circuitos/{did}/calcular-slc").json()
        self.assertEqual(len(resultados), 1)
        r = resultados[0]["resultado"]
        # Mesmo cenário de core/tests/test_sdai_eletrica.py::test_classe_b_um_ramal: R = 2*12,1*0,3.
        self.assertAlmostEqual(r["resistencia_total_ohm"], 2 * 12.1 * 0.3, places=6)
        self.assertTrue(r["atende_resistencia"])

    # ---------------------------------------------------------------- Planilha / diagrama

    def test_importar_planilha_exemplo(self):
        c = self.client
        pid = self._criar_projeto()["id"]
        did = self._criar_diagrama(pid)["id"]
        with open(EXEMPLO_XLSX, "rb") as f:
            resp = c.post(f"/api/projetos/{pid}/sdai-circuitos/{did}/importar-planilha",
                           files={"arquivo": ("entrada_exemplo.xlsx", f,
                                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
        resultado = resp.json()
        self.assertEqual(resultado["erros"], [])
        self.assertTrue(resultado["importado"])
        self.assertEqual(resultado["num_areas"], 3)
        self.assertEqual(resultado["num_dispositivos_slc"], 33)
        self.assertEqual(resultado["num_avisadores"], 10)
        self.assertEqual(resultado["num_circuitos"], 3)

        diagrama = c.get(f"/api/projetos/{pid}/sdai-circuitos/{did}").json()
        self.assertEqual(diagrama["cliente"], "CLIENTE")
        self.assertEqual(diagrama["tecnologia"], "NFS-320")

        dispositivos = c.put(f"/api/projetos/{pid}/sdai-circuitos/{did}/dispositivos-slc",
                              json={"dispositivos": []}).json()
        # Confirma que a importação realmente populou o laço antes do PUT acima zerar tudo de novo
        # (consulta feita antes, via GET de uma coleção aninhada não exposta diretamente — usamos
        # o round-trip abaixo, em exportar/reimportar, para validar com mais profundidade.)
        self.assertEqual(dispositivos, [])

    def test_exportar_e_reimportar_planilha_e_sem_perdas(self):
        c = self.client
        pid = self._criar_projeto()["id"]
        did = self._criar_diagrama(pid)["id"]
        with open(EXEMPLO_XLSX, "rb") as f:
            c.post(f"/api/projetos/{pid}/sdai-circuitos/{did}/importar-planilha",
                   files={"arquivo": ("entrada_exemplo.xlsx", f,
                                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})

        resp_export = c.get(f"/api/projetos/{pid}/sdai-circuitos/{did}/exportar-planilha.xlsx")
        self.assertEqual(resp_export.status_code, 200)
        self.assertTrue(resp_export.content.startswith(b"PK"), "planilha exportada não parece um .xlsx válido")

        outro_did = self._criar_diagrama(pid)["id"]
        resp_reimport = c.post(
            f"/api/projetos/{pid}/sdai-circuitos/{outro_did}/importar-planilha",
            files={"arquivo": ("exportada.xlsx", resp_export.content,
                                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        resultado = resp_reimport.json()
        self.assertEqual(resultado["erros"], [])
        self.assertEqual(resultado["num_areas"], 3)
        self.assertEqual(resultado["num_dispositivos_slc"], 33)
        self.assertEqual(resultado["num_avisadores"], 10)
        self.assertEqual(resultado["num_circuitos"], 3)

    def test_gerar_diagrama_dxf_e_pdf(self):
        c = self.client
        pid = self._criar_projeto()["id"]
        did = self._criar_diagrama(pid)["id"]
        with open(EXEMPLO_XLSX, "rb") as f:
            c.post(f"/api/projetos/{pid}/sdai-circuitos/{did}/importar-planilha",
                   files={"arquivo": ("entrada_exemplo.xlsx", f,
                                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})

        previa = c.post(f"/api/projetos/{pid}/sdai-circuitos/{did}/previa-diagrama").json()
        self.assertEqual(previa["erros"], [])

        resp_dxf = c.post(f"/api/projetos/{pid}/sdai-circuitos/{did}/gerar-diagrama.dxf")
        self.assertEqual(resp_dxf.status_code, 200)
        self.assertGreater(len(resp_dxf.content), 10_000)
        with tempfile.TemporaryDirectory() as tmp:
            caminho_dxf = Path(tmp) / "diagrama.dxf"
            caminho_dxf.write_bytes(resp_dxf.content)
            doc = ezdxf.readfile(str(caminho_dxf))   # levanta exceção se o DXF estiver corrompido
            # Cada folha é um layout de paper space próprio (FL-01, FL-02...) — o
            # modelspace fica vazio (ver app/sdai_diagrama/gerador.py).
            nomes_folha = [n for n in doc.layout_names() if n != "Model"]
            self.assertGreater(len(nomes_folha), 0)
            self.assertTrue(all(len(doc.layout(n)) > 0 for n in nomes_folha))

        resp_pdf = c.post(f"/api/projetos/{pid}/sdai-circuitos/{did}/gerar-diagrama.pdf")
        self.assertEqual(resp_pdf.status_code, 200)
        self.assertTrue(resp_pdf.content.startswith(b"%PDF"), "arquivo gerado não parece um PDF válido")
        self.assertGreater(len(resp_pdf.content), 10_000)

    def test_gerar_diagrama_sem_dados_devolve_422_com_erros(self):
        c = self.client
        pid = self._criar_projeto()["id"]
        did = self._criar_diagrama(pid)["id"]
        resp = c.post(f"/api/projetos/{pid}/sdai-circuitos/{did}/gerar-diagrama.dxf")
        self.assertEqual(resp.status_code, 422)


if __name__ == "__main__":
    unittest.main()
