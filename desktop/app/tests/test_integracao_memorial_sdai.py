"""
Teste de integração de ponta a ponta do módulo Memorial Descritivo SDAI:
sobe o app FastAPI completo e refaz, via HTTP, o fluxo do assistente —
projeto, memorial (dados do cabeçalho), normas, documentos, soluções,
prévia (bloqueantes/avisos/sumário) e geração do .docx final — e confirma
que a biblioteca global de normas foi semeada e é editável via API própria.

Depende de `httpx` (só para o TestClient — ver requirements-dev.txt).
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import criar_app  # noqa: E402


class TestFluxoCompletoMemorialSdai(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.mkdtemp(prefix="pe_desktop_memorial_sdai_")
        app = criar_app(pasta_dados=Path(self._tmp))
        self.client = TestClient(app)

    def _criar_projeto(self):
        return self.client.post("/api/projetos", json={
            "numero_projeto": "2026-01-0010", "nome_projeto": "Galpão SDAI",
        }).json()

    def test_biblioteca_de_normas_vem_semeada(self):
        normas = self.client.get("/api/normas-biblioteca").json()
        self.assertTrue(normas, "a biblioteca de normas deveria vir semeada do seed/normas_biblioteca.json")
        self.assertTrue(all(n["ativo"] for n in normas))

    def test_crud_biblioteca_de_normas(self):
        c = self.client
        criada = c.post("/api/normas-biblioteca", json={
            "orgao": "Norma Teste", "codigo": "99", "ano": "2025", "titulo": "Norma de teste", "ordem": 999,
        }).json()
        self.assertEqual(criada["orgao"], "Norma Teste")

        atualizada = c.put(f"/api/normas-biblioteca/{criada['id']}", json={
            "orgao": "Norma Teste", "codigo": "99", "ano": "2026", "titulo": "Norma de teste atualizada",
            "ordem": 999, "ativo": False,
        }).json()
        self.assertEqual(atualizada["ano"], "2026")
        self.assertFalse(atualizada["ativo"])

        resp = c.delete(f"/api/normas-biblioteca/{criada['id']}")
        self.assertEqual(resp.status_code, 200)

    def test_fluxo_completo_do_assistente_ate_gerar_docx(self):
        c = self.client
        projeto = self._criar_projeto()
        pid = projeto["id"]

        # Etapa 1 — dados do projeto
        memorial = c.post(f"/api/projetos/{pid}/memorial-sdai", json={
            "cliente": "Indústria Teste LTDA", "municipio": "Vitória", "uf": "es",
            "empreendimento": "Galpão 3", "numero_documento": "1234-56-7890", "revisao": "Rev. 0",
            "elaborado_por": "Fulano", "verificado_por": "Beltrano", "aprovado_por": "Cicrano",
            "responsavel_tecnico": "Eng. Fulano", "crea": "123456-ES",
        }).json()
        mid = memorial["id"]
        self.assertEqual(memorial["uf"], "ES")  # normalizado para maiúsculo pelo schema

        # UF inválida é rejeitada
        resp_uf_invalida = c.post(f"/api/projetos/{pid}/memorial-sdai", json={
            "cliente": "x", "municipio": "y", "uf": "ZZ", "numero_documento": "1",
        })
        self.assertEqual(resp_uf_invalida.status_code, 422)

        # Etapa 2 — normas pertinentes
        normas = c.put(f"/api/projetos/{pid}/memorial-sdai/{mid}/normas", json={
            "normas": [
                {"orgao": "ABNT NBR", "codigo": "5410", "ano": "2004", "titulo": "Instalações elétricas de baixa tensão", "ordem": 0},
                {"orgao": "ABNT NBR", "codigo": "17240", "ano": "2010", "titulo": "Sistemas de detecção e alarme de incêndio", "ordem": 1},
            ],
        }).json()
        self.assertEqual(len(normas), 2)

        # Etapa 3 — documentação a ser desenvolvida (checklist + 1 extra)
        documentos = c.put(f"/api/projetos/{pid}/memorial-sdai/{mid}/documentos", json={
            "documentos": [
                {"chave": "memorial_descritivo", "selecionado": True, "ordem": 0},
                {"chave": "lista_materiais", "selecionado": True, "ordem": 1},
                {"titulo": "Plano de Testes de Aceitação", "descricao": "Descrição do plano extra.",
                 "selecionado": True, "ordem": 2},
            ],
        }).json()
        self.assertEqual(len(documentos), 3)

        # Documento sem chave e sem título é rejeitado
        resp_doc_invalido = c.put(f"/api/projetos/{pid}/memorial-sdai/{mid}/documentos", json={
            "documentos": [{"ordem": 0}],
        })
        self.assertEqual(resp_doc_invalido.status_code, 422)
        # restaura a lista válida (o PUT acima com erro não deveria ter apagado a anterior)
        c.put(f"/api/projetos/{pid}/memorial-sdai/{mid}/documentos", json={
            "documentos": [
                {"chave": "memorial_descritivo", "selecionado": True, "ordem": 0},
                {"chave": "lista_materiais", "selecionado": True, "ordem": 1},
                {"titulo": "Plano de Testes de Aceitação", "descricao": "Descrição do plano extra.",
                 "selecionado": True, "ordem": 2},
            ],
        })

        # Etapa 4 — soluções englobadas
        solucoes = c.put(f"/api/projetos/{pid}/memorial-sdai/{mid}/solucoes", json={
            "solucoes": ["fumaca_pontual", "acionadores", "aviso_sonoro", "interfaces"],
        }).json()
        self.assertEqual({s["chave"] for s in solucoes}, {"fumaca_pontual", "acionadores", "aviso_sonoro", "interfaces"})

        # Etapa 5 — prévia: sem bloqueantes (tudo preenchido), sem o aviso de
        # det. automático/acionador (há fumaca_pontual), sem o de avisador
        # (há aviso_sonoro); sumário não deve conter capítulos de soluções
        # não selecionadas.
        previa = c.post(f"/api/projetos/{pid}/memorial-sdai/{mid}/previa").json()
        self.assertEqual(previa["bloqueantes"], [])
        self.assertFalse(any("acionador" in a.lower() for a in previa["avisos"]))
        self.assertFalse(any("avisador" in a.lower() for a in previa["avisos"]))
        self.assertIn("Detector de fumaça por aspiração", previa["removidos"])
        self.assertNotIn("Detector de fumaça por aspiração", previa["mantidos"])

        # Geração do .docx final
        resp_docx = c.post(f"/api/projetos/{pid}/memorial-sdai/{mid}/memorial.docx")
        self.assertEqual(resp_docx.status_code, 200)
        self.assertTrue(resp_docx.content.startswith(b"PK"), "memorial exportado não parece um .docx válido")
        self.assertIn("1234-56-7890", resp_docx.headers["content-disposition"])

        # Duplicação para outro projeto
        outro_projeto = c.post("/api/projetos", json={
            "numero_projeto": "2026-01-0011", "nome_projeto": "Outro projeto",
        }).json()
        duplicado = c.post(f"/api/projetos/{pid}/memorial-sdai/{mid}/duplicar", json={
            "projeto_id_destino": outro_projeto["id"],
        }).json()
        self.assertEqual(duplicado["projeto_id"], outro_projeto["id"])
        self.assertEqual(duplicado["cliente"], "Indústria Teste LTDA")
        self.assertEqual(duplicado["situacao"], "rascunho")

    def test_previa_bloqueia_quando_faltam_dados_obrigatorios(self):
        c = self.client
        projeto = self._criar_projeto()
        pid = projeto["id"]
        memorial = c.post(f"/api/projetos/{pid}/memorial-sdai", json={}).json()
        mid = memorial["id"]

        previa = c.post(f"/api/projetos/{pid}/memorial-sdai/{mid}/previa").json()
        self.assertTrue(previa["bloqueantes"])

        resp_docx = c.post(f"/api/projetos/{pid}/memorial-sdai/{mid}/memorial.docx")
        self.assertEqual(resp_docx.status_code, 422)


if __name__ == "__main__":
    unittest.main()
