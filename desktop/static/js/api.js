const Api = (() => {
  async function req(method, url, body, isForm) {
    const opts = { method, headers: {} };

    if (body !== undefined) {
      if (isForm) {
        opts.body = body;
      } else {
        opts.headers["Content-Type"] = "application/json";
        opts.body = JSON.stringify(body);
      }
    }
    const resp = await fetch(url, opts);

    if (!resp.ok) {
      let msg = `Erro ${resp.status}`;
      try {
        const data = await resp.json();
        if (Array.isArray(data.detail)) msg = data.detail.map((d) => `${(d.loc || []).slice(-1)[0]}: ${d.msg}`).join("; ");
        else msg = data.detail || JSON.stringify(data);
      } catch (e) { /* ignore */ }
      throw new Error(msg);
    }
    if (resp.status === 204) return null;
    const ct = resp.headers.get("content-type") || "";
    if (ct.includes("application/json")) return resp.json();
    return resp;
  }

  const get = (url) => req("GET", url);
  const post = (url, body) => req("POST", url, body);
  const put = (url, body) => req("PUT", url, body);
  const del = (url) => req("DELETE", url);
  const postForm = (url, form) => req("POST", url, form, true);

  // Dispara o download de um arquivo binário devolvido por um POST (`req`
  // já lança com a mensagem de erro certa em caso de falha, e devolve o
  // `Response` crú quando o conteúdo não é JSON) — usado pelos botões
  // "Gerar memorial (.docx)"/"Gerar PDF" do Memorial SDAI, que não podem
  // usar um `<a href>` simples porque o endpoint é POST.
  async function baixarArquivo(url, nomePadrao) {
    const resp = await post(url);
    const blob = await resp.blob();
    const cd = resp.headers.get("content-disposition") || "";
    const m = /filename="?([^";]+)"?/i.exec(cd);
    const nome = m ? m[1] : nomePadrao;
    const blobUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = nome;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
    return nome;
  }

  return {
    // Projetos
    listarProjetos: () => get("/api/projetos"),
    criarProjeto: (p) => post("/api/projetos", p),
    atualizarProjeto: (id, p) => put(`/api/projetos/${id}`, p),
    removerProjeto: (id) => del(`/api/projetos/${id}`),

    // Equipamentos
    listarEquipamentos: (pid) => get(`/api/projetos/${pid}/equipamentos`),
    criarEquipamento: (pid, e) => post(`/api/projetos/${pid}/equipamentos`, e),
    atualizarEquipamento: (pid, id, e) => put(`/api/projetos/${pid}/equipamentos/${id}`, e),
    removerEquipamento: (pid, id, force) => del(`/api/projetos/${pid}/equipamentos/${id}${force ? "?force=true" : ""}`),
    duplicarEquipamento: (pid, id, novaTag) => post(`/api/projetos/${pid}/equipamentos/${id}/duplicar?nova_tag=${encodeURIComponent(novaTag)}`),
    uploadEquipamentoArquivo: (pid, id, campo, form) => postForm(`/api/projetos/${pid}/equipamentos/${id}/upload?campo=${campo}`, form),

    // Infraestrutura
    listarInfra: (pid) => get(`/api/projetos/${pid}/eletrodutos-bandejas`),
    criarInfra: (pid, i) => post(`/api/projetos/${pid}/eletrodutos-bandejas`, i),
    atualizarInfra: (pid, id, i) => put(`/api/projetos/${pid}/eletrodutos-bandejas/${id}`, i),
    removerInfra: (pid, id) => del(`/api/projetos/${pid}/eletrodutos-bandejas/${id}`),
    ocupacaoInfra: (pid, id) => get(`/api/projetos/${pid}/eletrodutos-bandejas/${id}/ocupacao`),

    // Cabos
    listarCabos: (pid) => get(`/api/projetos/${pid}/cabos`),
    criarCabo: (pid, c) => post(`/api/projetos/${pid}/cabos`, c),
    atualizarCabo: (pid, id, c) => put(`/api/projetos/${pid}/cabos/${id}`, c),
    removerCabo: (pid, id) => del(`/api/projetos/${pid}/cabos/${id}`),
    recalcularTodosCabos: (pid) => post(`/api/projetos/${pid}/cabos/recalcular-todos`),
    trechosDoCabo: (pid, id) => get(`/api/projetos/${pid}/cabos/${id}/trechos`),
    memoriaCalculo: (pid, id) => get(`/api/projetos/${pid}/cabos/${id}/memoria-calculo`),

    // Painéis
    listarPaineis: (pid) => get(`/api/projetos/${pid}/paineis`),
    arvorePaineis: (pid) => get(`/api/projetos/${pid}/paineis/arvore`),
    criarPainel: (pid, p) => post(`/api/projetos/${pid}/paineis`, p),
    equipamentosDoPainel: (pid, id) => get(`/api/projetos/${pid}/paineis/${id}/equipamentos`),
    atualizarPainel: (pid, id, p) => put(`/api/projetos/${pid}/paineis/${id}`, p),
    removerPainel: (pid, id) => del(`/api/projetos/${pid}/paineis/${id}`),

    // Catálogos
    catalogoCabos: (params) => get(`/api/catalogos/cabos?${new URLSearchParams(params || {})}`),
    criarCatalogoCabo: (c) => post("/api/catalogos/cabos", c),
    atualizarCatalogoCabo: (id, c) => put(`/api/catalogos/cabos/${id}`, c),
    removerCatalogoCabo: (id) => del(`/api/catalogos/cabos/${id}`),
    catalogoInfra: (params) => get(`/api/catalogos/infraestrutura?${new URLSearchParams(params || {})}`),
    criarInfraCustomizada: (payload) => post("/api/catalogos/infraestrutura/customizada", payload),
    importarCatalogoCabos: (form, substituir) => postForm(`/api/catalogos/cabos/importar?substituir=${!!substituir}`, form),
    importarCatalogoInfra: (form, substituir) => postForm(`/api/catalogos/infraestrutura/importar?substituir=${!!substituir}`, form),
    importarCapacidade: (form) => postForm(`/api/catalogos/normas/capacidade-conducao/importar?substituir=true`, form),
    urlModeloCabos: "/api/catalogos/cabos/modelo.xlsx",
    urlModeloInfra: "/api/catalogos/infraestrutura/modelo.xlsx",
    urlModeloCapacidade: "/api/catalogos/normas/capacidade-conducao/modelo.xlsx",
    tabCapacidade: () => get("/api/catalogos/normas/capacidade-conducao"),
    tabTemperatura: () => get("/api/catalogos/normas/fator-temperatura"),
    tabAgrupamento: () => get("/api/catalogos/normas/fator-agrupamento"),
    tabResistividade: () => get("/api/catalogos/normas/resistividade"),
    tabLimiteEletroduto: () => get("/api/catalogos/normas/limite-ocupacao-eletroduto"),

    // Relatórios (URLs diretas para download)
    urlRelatorio: (pid, nome, params) => `/api/projetos/${pid}/relatorios/${nome}${params ? "?" + new URLSearchParams(params) : ""}`,

    // Sistema (exclusivo do app desktop): pasta de dados, backup e restauração
    infoSistema: () => get("/api/sistema/info"),
    urlBackup: "/api/sistema/backup.zip",
    restaurarBackup: (form) => postForm("/api/sistema/restaurar", form),
    definirPastaDados: (pasta) => post("/api/sistema/pasta-dados", { pasta }),

    // Risco de descargas atmosféricas (NBR 5419-2)
    ngUfs: () => get("/api/risco5419/ng/ufs"),
    ngBuscarMunicipios: (uf, q) => get(`/api/risco5419/ng/municipios?${new URLSearchParams({ uf, q: q || "" })}`),
    opcoesTabelaRisco: (tabela) => get(`/api/risco5419/tabelas/${tabela}`),
    listarAnalisesRisco: (pid) => get(`/api/projetos/${pid}/risco5419/analises`),
    obterAnaliseRisco: (pid, id) => get(`/api/projetos/${pid}/risco5419/analises/${id}`),
    criarAnaliseRisco: (pid, a) => post(`/api/projetos/${pid}/risco5419/analises`, a),
    removerAnaliseRisco: (pid, id) => del(`/api/projetos/${pid}/risco5419/analises/${id}`),
    obterEstruturaRisco: (pid, aid) => get(`/api/projetos/${pid}/risco5419/analises/${aid}/estrutura`),
    salvarEstruturaRisco: (pid, aid, e) => put(`/api/projetos/${pid}/risco5419/analises/${aid}/estrutura`, e),
    listarZonasRisco: (pid, aid) => get(`/api/projetos/${pid}/risco5419/analises/${aid}/zonas`),
    criarZonaRisco: (pid, aid, z) => post(`/api/projetos/${pid}/risco5419/analises/${aid}/zonas`, z),
    removerZonaRisco: (pid, aid, id) => del(`/api/projetos/${pid}/risco5419/analises/${aid}/zonas/${id}`),
    listarLinhasRisco: (pid, aid) => get(`/api/projetos/${pid}/risco5419/analises/${aid}/linhas`),
    criarLinhaRisco: (pid, aid, l) => post(`/api/projetos/${pid}/risco5419/analises/${aid}/linhas`, l),
    removerLinhaRisco: (pid, aid, id) => del(`/api/projetos/${pid}/risco5419/analises/${aid}/linhas/${id}`),
    obterMedidasRisco: (pid, aid) => get(`/api/projetos/${pid}/risco5419/analises/${aid}/medidas-protecao`),
    salvarMedidasRisco: (pid, aid, m) => put(`/api/projetos/${pid}/risco5419/analises/${aid}/medidas-protecao`, m),
    calcularRisco: (pid, aid) => post(`/api/projetos/${pid}/risco5419/analises/${aid}/calcular`),
    obterResultadoRisco: (pid, aid) => get(`/api/projetos/${pid}/risco5419/analises/${aid}/resultado`),
    obterMemoriaRisco: (pid, aid) => get(`/api/projetos/${pid}/risco5419/analises/${aid}/memoria-calculo`),
    pendenciasExportacaoRisco: (pid, aid) => get(`/api/projetos/${pid}/risco5419/analises/${aid}/pendencias-exportacao`),
    urlExportarDocxRisco: (pid, aid) => `/api/projetos/${pid}/risco5419/analises/${aid}/exportar-docx`,

    // Memorial Descritivo SDAI
    listarMemoriaisSdai: (pid) => get(`/api/projetos/${pid}/memorial-sdai`),
    criarMemorialSdai: (pid, m) => post(`/api/projetos/${pid}/memorial-sdai`, m),
    obterMemorialSdai: (pid, id) => get(`/api/projetos/${pid}/memorial-sdai/${id}`),
    atualizarMemorialSdai: (pid, id, m) => put(`/api/projetos/${pid}/memorial-sdai/${id}`, m),
    removerMemorialSdai: (pid, id) => del(`/api/projetos/${pid}/memorial-sdai/${id}`),
    substituirNormasSdai: (pid, id, normas) => put(`/api/projetos/${pid}/memorial-sdai/${id}/normas`, { normas }),
    substituirDocumentosSdai: (pid, id, documentos) => put(`/api/projetos/${pid}/memorial-sdai/${id}/documentos`, { documentos }),
    substituirSolucoesSdai: (pid, id, solucoes) => put(`/api/projetos/${pid}/memorial-sdai/${id}/solucoes`, { solucoes }),
    criarRevisaoSdai: (pid, id, r) => post(`/api/projetos/${pid}/memorial-sdai/${id}/revisoes`, r),
    listarRevisoesSdai: (pid, id) => get(`/api/projetos/${pid}/memorial-sdai/${id}/revisoes`),
    previaMemorialSdai: (pid, id) => post(`/api/projetos/${pid}/memorial-sdai/${id}/previa`),
    duplicarMemorialSdai: (pid, id, projetoIdDestino) => post(`/api/projetos/${pid}/memorial-sdai/${id}/duplicar`, { projeto_id_destino: projetoIdDestino }),
    ocorrenciasSuspeitasSdai: (pid, id) => post(`/api/projetos/${pid}/memorial-sdai/${id}/memorial-ocorrencias-suspeitas`),
    gerarDocxSdai: (pid, id, nomePadrao) => baixarArquivo(`/api/projetos/${pid}/memorial-sdai/${id}/memorial.docx`, nomePadrao || "memorial_sdai.docx"),
    gerarPdfSdai: (pid, id, nomePadrao) => baixarArquivo(`/api/projetos/${pid}/memorial-sdai/${id}/memorial.pdf`, nomePadrao || "memorial_sdai.pdf"),

    // Biblioteca global de normas (reaproveitada entre memoriais/projetos)
    listarNormasBiblioteca: () => get("/api/normas-biblioteca"),
    criarNormaBiblioteca: (n) => post("/api/normas-biblioteca", n),
    atualizarNormaBiblioteca: (id, n) => put(`/api/normas-biblioteca/${id}`, n),
    removerNormaBiblioteca: (id) => del(`/api/normas-biblioteca/${id}`),

    // Circuitos SDAI (laço SLC / circuitos NAC, cálculo e diagrama trifilar)
    listarDiagramasSdaiCircuitos: (pid) => get(`/api/projetos/${pid}/sdai-circuitos`),
    criarDiagramaSdaiCircuitos: (pid, d) => post(`/api/projetos/${pid}/sdai-circuitos`, d),
    obterDiagramaSdaiCircuitos: (pid, id) => get(`/api/projetos/${pid}/sdai-circuitos/${id}`),
    atualizarDiagramaSdaiCircuitos: (pid, id, d) => put(`/api/projetos/${pid}/sdai-circuitos/${id}`, d),
    removerDiagramaSdaiCircuitos: (pid, id) => del(`/api/projetos/${pid}/sdai-circuitos/${id}`),
    duplicarDiagramaSdaiCircuitos: (pid, id, projetoIdDestino) =>
      post(`/api/projetos/${pid}/sdai-circuitos/${id}/duplicar`, { projeto_id_destino: projetoIdDestino }),
    substituirRevisoesSdaiCircuitos: (pid, id, revisoes) => put(`/api/projetos/${pid}/sdai-circuitos/${id}/revisoes`, { revisoes }),
    substituirAreasSdaiCircuitos: (pid, id, areas) => put(`/api/projetos/${pid}/sdai-circuitos/${id}/areas`, { areas }),
    substituirZonasAlarmeSdaiCircuitos: (pid, id, zonasAlarme) =>
      put(`/api/projetos/${pid}/sdai-circuitos/${id}/zonas-alarme`, { zonas_alarme: zonasAlarme }),
    substituirLacosSdaiCircuitos: (pid, id, lacos) => put(`/api/projetos/${pid}/sdai-circuitos/${id}/lacos`, { lacos }),
    substituirDispositivosSlcSdaiCircuitos: (pid, id, dispositivos) =>
      put(`/api/projetos/${pid}/sdai-circuitos/${id}/dispositivos-slc`, { dispositivos }),
    substituirCircuitosSdaiCircuitos: (pid, id, circuitos) => put(`/api/projetos/${pid}/sdai-circuitos/${id}/circuitos`, { circuitos }),
    substituirAvisadoresSdaiCircuitos: (pid, id, circuitoId, avisadores) =>
      put(`/api/projetos/${pid}/sdai-circuitos/${id}/circuitos/${circuitoId}/avisadores`, { avisadores }),
    substituirSaidasModuloSdaiCircuitos: (pid, id, saidasModulo) =>
      put(`/api/projetos/${pid}/sdai-circuitos/${id}/saidas-modulo`, { saidas_modulo: saidasModulo }),
    obterCausaEfeitoSdaiCircuitos: (pid, id) => get(`/api/projetos/${pid}/sdai-circuitos/${id}/causa-efeito`),
    salvarRegrasCausaEfeitoSdaiCircuitos: (pid, id, regras) =>
      put(`/api/projetos/${pid}/sdai-circuitos/${id}/causa-efeito/regras`, { regras }),
    ajustarManualCausaEfeitoSdaiCircuitos: (pid, id, entrada, saida, valor) =>
      put(`/api/projetos/${pid}/sdai-circuitos/${id}/causa-efeito/manual`, { entrada, saida, valor }),
    calcularSlcSdaiCircuitos: (pid, id) => post(`/api/projetos/${pid}/sdai-circuitos/${id}/calcular-slc`),
    calcularNacSdaiCircuitos: (pid, id) => post(`/api/projetos/${pid}/sdai-circuitos/${id}/calcular-nac`),
    urlExportarPlanilhaSdaiCircuitos: (pid, id) => `/api/projetos/${pid}/sdai-circuitos/${id}/exportar-planilha.xlsx`,
    importarPlanilhaSdaiCircuitos: (pid, id, form) => postForm(`/api/projetos/${pid}/sdai-circuitos/${id}/importar-planilha`, form),
    previaDiagramaSdaiCircuitos: (pid, id) => post(`/api/projetos/${pid}/sdai-circuitos/${id}/previa-diagrama`),
    gerarDiagramaDxfSdaiCircuitos: (pid, id, nomePadrao) =>
      baixarArquivo(`/api/projetos/${pid}/sdai-circuitos/${id}/gerar-diagrama.dxf`, nomePadrao || "diagrama_sdai.dxf"),
    gerarDiagramaPdfSdaiCircuitos: (pid, id, nomePadrao) =>
      baixarArquivo(`/api/projetos/${pid}/sdai-circuitos/${id}/gerar-diagrama.pdf`, nomePadrao || "diagrama_sdai.pdf"),
  };
})();
