const State = (() => {
  let projetos = [];
  let projetoAtivo = null;
  let telaAtiva = "projetos";

  const TELAS = [
    { id: "projetos", label: "Projetos", exigeProjeto: false },
    { id: "equipamentos", label: "Equipamentos", exigeProjeto: true },
    { id: "infraestrutura", label: "Eletrodutos/Bandejas", exigeProjeto: true },
    { id: "cabos", label: "Cabos", exigeProjeto: true },
    { id: "cargas", label: "Cargas e Demanda", exigeProjeto: true },
    { id: "relatorios", label: "Relatórios", exigeProjeto: true },
    { id: "risco5419", label: "Risco Atmosférico (NBR 5419-2)", exigeProjeto: true },
    { id: "memorial_sdai", label: "Memorial Descritivo SDAI", exigeProjeto: true },
    { id: "sdai_circuitos", label: "Circuitos SDAI", exigeProjeto: true },
    { id: "config", label: "Configurações/Normas", exigeProjeto: false },
  ];

  function getProjetos() { return projetos; }
  function setProjetos(p) { projetos = p; }
  function getProjetoAtivo() { return projetoAtivo; }

  function setProjetoAtivo(p) {
    projetoAtivo = p;
    try {
      if (p) localStorage.setItem("projeto_ativo_id", p.id);
      else localStorage.removeItem("projeto_ativo_id");
    } catch (e) { /* ignore */ }
  }

  function getTelaAtiva() { return telaAtiva; }
  function setTelaAtiva(t) { telaAtiva = t; }

  return { TELAS, getProjetos, setProjetos, getProjetoAtivo, setProjetoAtivo, getTelaAtiva, setTelaAtiva };
})();
