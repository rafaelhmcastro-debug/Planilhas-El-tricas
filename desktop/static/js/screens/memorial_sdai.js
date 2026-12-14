const TelaMemorialSdai = (() => {
  const UFS = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG",
    "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
  ];

  const DOCUMENTOS_CHECKLIST = [
    { chave: "memorial_descritivo", rotulo: "Memorial descritivo", bloqueado: true },
    { chave: "lista_materiais", rotulo: "Lista de materiais" },
    { chave: "lista_equipamentos", rotulo: "Lista de equipamentos (matriz causa × efeito + relação de equipamentos)" },
    { chave: "folha_dados", rotulo: "Folha de dados" },
    { chave: "desenhos_instalacao", rotulo: "Desenhos de instalação" },
    { chave: "diagrama_rede", rotulo: "Diagrama de rede" },
    { chave: "memoria_calculo_baterias", rotulo: "Memória de cálculo — estudo de carga das baterias" },
    {
      chave: "isometrico_aspiracao", rotulo: "Isométrico do sistema de aspiração de ar",
      nota: 'Só permanece no memorial se "Detector de fumaça por aspiração" também estiver marcado na Etapa 4.',
    },
  ];

  const GRUPOS_SOLUCOES = [
    {
      titulo: "Detecção automática de incêndio",
      nota: '"Detectores automáticos de incêndio" (capítulo geral) é incluído automaticamente quando qualquer item abaixo é selecionado.',
      itens: [
        ["fumaca_pontual", "Detectores de fumaça e de monóxido de carbono"],
        ["aspiracao", "Detector de fumaça por aspiração"],
        ["linear_fumaca", "Detector linear de fumaça"],
        ["calor_pontual", "Detectores de calor"],
        ["linear_calor", "Detector linear de calor"],
        ["chama", "Detector de chama"],
        ["combinados", "Detectores combinados"],
        ["tunel", "Aplicação em túnel de serviço"],
        ["duto", "Aplicação em sistemas de tratamento de ar (duto)"],
      ],
    },
    {
      titulo: "Acionamento e avisadores",
      itens: [
        ["acionadores", "Acionadores manuais"],
        ["aviso_sonoro", "Avisadores sonoros de alarme de incêndio"],
        ["aviso_visual", "Avisadores visuais"],
      ],
    },
    {
      titulo: "Outros sistemas",
      itens: [
        ["supressao", "Sistemas automáticos de supressão de incêndio"],
        ["controle_fumaca", "Controle de fumaça e gases quentes"],
        ["monit_remoto", "Monitoramento remoto"],
        ["interfaces", "Interface com equipamentos e sistemas (dispositivos de entrada e/ou saída)"],
        ["wireless", "Caminho de transmissão por rádio (wireless / topologia em malha)"],
      ],
    },
    {
      titulo: "Infraestrutura — topologia",
      itens: [
        ["infra_topologia_aberta", "Topologia aberta"],
        ["infra_topologia_anel", "Topologia em anel"],
        ["infra_topologia_redundante", "Topologia redundante"],
      ],
    },
    {
      titulo: "Infraestrutura — classe do caminho de transmissão",
      itens: [
        ["infra_classe_a", "Classe A"],
        ["infra_classe_b", "Classe B"],
        ["infra_classe_x", "Classe X"],
        ["infra_classe_w", "Classe W"],
      ],
    },
    {
      titulo: "Infraestrutura — tipo de instalação",
      itens: [
        ["infra_bandejas", "Bandejas"],
        ["infra_eletrodutos", "Eletrodutos"],
        ["infra_aparente", "Instalações aparentes"],
      ],
    },
  ];

  const ETAPAS = [
    { id: "dados", label: "1. Dados do projeto" },
    { id: "normas", label: "2. Normas pertinentes" },
    { id: "documentos", label: "3. Documentação" },
    { id: "solucoes", label: "4. Soluções englobadas" },
    { id: "previa", label: "5. Prévia e geração" },
  ];

  function proximaEtapa(id, delta) {
    const i = ETAPAS.findIndex((e) => e.id === id);
    const j = Math.min(Math.max(i + delta, 0), ETAPAS.length - 1);
    return ETAPAS[j].id;
  }

  // ---------------- Lista de memoriais ----------------

  async function render(el) {
    const pid = State.getProjetoAtivo().id;
    el.innerHTML = '<div class="vazio">Carregando…</div>';
    const memoriais = await Api.listarMemoriaisSdai(pid);
    desenharLista(el, memoriais);
  }

  function desenharLista(el, memoriais) {
    const pid = State.getProjetoAtivo().id;
    el.innerHTML = `
      <div class="card">
        <div class="toolbar">
          <h2 style="margin:0">Memorial Descritivo SDAI</h2>
          <div class="spacer"></div>
          <button class="btn secundario" id="btn-duplicar-memorial">Duplicar de outro projeto</button>
          <button class="btn" id="btn-novo-memorial">+ Novo memorial</button>
        </div>
        <div class="info-box">
          Gera o memorial descritivo do Sistema de Detecção e Alarme de Incêndio (SDAI) a partir do modelo
          institucional, incluindo só os capítulos das soluções e documentos escolhidos nas etapas abaixo.
        </div>
        ${memoriais.length === 0 ? '<div class="vazio">Nenhum memorial SDAI cadastrado para este projeto.</div>' : `
        <div class="wrap-table">
          <table class="grid">
            <thead><tr>
              <th>Cliente / Empreendimento</th><th>Nº documento</th><th>Revisão</th><th>Município/UF</th><th>Situação</th><th class="acoes-col">Ações</th>
            </tr></thead>
            <tbody>
              ${memoriais.map((m) => `
                <tr class="linha-memorial" data-abrir="${m.id}" style="cursor:pointer">
                  <td>${Util.esc(m.cliente)}${m.empreendimento ? ` — ${Util.esc(m.empreendimento)}` : ""}</td>
                  <td>${Util.esc(m.numero_documento) || "-"}</td>
                  <td>${Util.esc(m.revisao)}</td>
                  <td>${m.municipio ? `${Util.esc(m.municipio)}/${Util.esc(m.uf)}` : "-"}</td>
                  <td><span class="badge ${m.situacao === "emitido" ? "ok" : "info"}">${Util.esc(m.situacao)}</span></td>
                  <td class="acoes-col"><button class="link perigo" data-remover="${m.id}">excluir</button></td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>`}
      </div>
    `;

    el.querySelector("#btn-novo-memorial").addEventListener("click", async () => {
      try {
        const projetoAtivo = State.getProjetoAtivo();
        const novo = await Api.criarMemorialSdai(pid, {
          cliente: projetoAtivo.cliente || "",
          empreendimento: projetoAtivo.nome_projeto || "",
        });
        Util.toast("Memorial criado — preencha os dados do projeto.", "ok");
        abrirWorkspace(novo.id, "dados");
      } catch (err) { Util.erro(err); }
    });
    el.querySelector("#btn-duplicar-memorial").addEventListener("click", () => abrirModalDuplicar());
    el.querySelectorAll("[data-abrir]").forEach((tr) => tr.addEventListener("click", () => abrirWorkspace(Number(tr.dataset.abrir), "dados")));
    el.querySelectorAll("[data-remover]").forEach((b) => b.addEventListener("click", async (ev) => {
      ev.stopPropagation();
      if (!Util.confirmar("Excluir este memorial SDAI?")) return;
      try {
        await Api.removerMemorialSdai(pid, Number(b.dataset.remover));
        Util.toast("Memorial removido.", "ok");
        render(document.getElementById("conteudo"));
      } catch (err) { Util.erro(err); }
    }));
  }

  function abrirModalDuplicar() {
    const pid = State.getProjetoAtivo().id;
    Util.abrirModal(`
      ${Util.cabecalhoModal("Duplicar memorial de outro projeto")}
      <div class="form-grid">
        <div class="campo span2">
          <label>Projeto de origem</label>
          <select id="sel-projeto-origem"><option value="">— carregando —</option></select>
        </div>
        <div class="campo span2">
          <label>Memorial a duplicar</label>
          <select id="sel-memorial-origem" disabled><option value="">— selecione um projeto —</option></select>
        </div>
      </div>
      <div class="modal-footer">
        <button type="button" class="btn secundario" data-fechar>Cancelar</button>
        <button type="button" class="btn" id="btn-confirmar-duplicar" disabled>Duplicar para este projeto</button>
      </div>
    `, async (root) => {
      const selProjeto = root.querySelector("#sel-projeto-origem");
      const selMemorial = root.querySelector("#sel-memorial-origem");
      const btnConfirmar = root.querySelector("#btn-confirmar-duplicar");

      const projetos = (await Api.listarProjetos()).filter((p) => p.id !== pid);
      selProjeto.innerHTML = `<option value="">— selecione —</option>` +
        projetos.map((p) => `<option value="${p.id}">${Util.esc(p.numero_projeto)} — ${Util.esc(p.nome_projeto)}</option>`).join("");

      selProjeto.addEventListener("change", async () => {
        selMemorial.innerHTML = `<option value="">— carregando —</option>`;
        selMemorial.disabled = true;
        btnConfirmar.disabled = true;
        if (!selProjeto.value) { selMemorial.innerHTML = `<option value="">— selecione um projeto —</option>`; return; }
        const memoriais = await Api.listarMemoriaisSdai(Number(selProjeto.value));
        selMemorial.innerHTML = memoriais.length
          ? `<option value="">— selecione —</option>` + memoriais.map((m) => `<option value="${m.id}">${Util.esc(m.cliente)} — ${Util.esc(m.numero_documento) || "sem nº"}</option>`).join("")
          : `<option value="">— nenhum memorial nesse projeto —</option>`;
        selMemorial.disabled = memoriais.length === 0;
      });
      selMemorial.addEventListener("change", () => { btnConfirmar.disabled = !selMemorial.value; });

      btnConfirmar.addEventListener("click", async () => {
        try {
          await Api.duplicarMemorialSdai(Number(selProjeto.value), Number(selMemorial.value), pid);
          Util.fecharModal();
          Util.toast("Memorial duplicado para este projeto.", "ok");
          render(document.getElementById("conteudo"));
        } catch (err) { Util.erro(err); }
      });
    });
  }

  // ---------------- Workspace (5 etapas) ----------------

  async function abrirWorkspace(memorialId, etapaAtiva) {
    const el = document.getElementById("conteudo");
    el.innerHTML = '<div class="vazio">Carregando…</div>';
    const pid = State.getProjetoAtivo().id;
    const memorial = await Api.obterMemorialSdai(pid, memorialId);
    desenharWorkspace(el, memorial, etapaAtiva || "dados");
  }

  function desenharWorkspace(el, memorial, etapaAtiva) {
    el.innerHTML = `
      <div class="card">
        <div class="toolbar">
          <button class="btn secundario pequeno" id="btn-voltar-lista">← Voltar à lista</button>
          <h2 style="margin:0">${Util.esc(memorial.cliente) || "(sem cliente)"} ${memorial.numero_documento ? `— ${Util.esc(memorial.numero_documento)}` : ""}</h2>
        </div>
        <div class="tab-interna">
          ${ETAPAS.map((e) => `<button data-etapa="${e.id}" class="${e.id === etapaAtiva ? "ativo" : ""}">${e.label}</button>`).join("")}
        </div>
        <div id="etapa-conteudo"><div class="vazio">Carregando…</div></div>
        <div class="modal-footer" style="justify-content:space-between;margin-top:18px">
          <button class="btn secundario" id="btn-etapa-voltar" ${etapaAtiva === ETAPAS[0].id ? "disabled" : ""}>← Voltar</button>
          <button class="btn secundario" id="btn-etapa-avancar" ${etapaAtiva === ETAPAS[ETAPAS.length - 1].id ? "disabled" : ""}>Avançar →</button>
        </div>
      </div>
    `;
    el.querySelector("#btn-voltar-lista").addEventListener("click", () => render(el));
    el.querySelectorAll("[data-etapa]").forEach((b) => b.addEventListener("click", () => abrirWorkspace(memorial.id, b.dataset.etapa)));
    el.querySelector("#btn-etapa-voltar").addEventListener("click", () => abrirWorkspace(memorial.id, proximaEtapa(etapaAtiva, -1)));
    el.querySelector("#btn-etapa-avancar").addEventListener("click", () => abrirWorkspace(memorial.id, proximaEtapa(etapaAtiva, 1)));

    const etapaEl = el.querySelector("#etapa-conteudo");
    const renderizadores = {
      dados: renderEtapaDados, normas: renderEtapaNormas, documentos: renderEtapaDocumentos,
      solucoes: renderEtapaSolucoes, previa: renderEtapaPrevia,
    };
    renderizadores[etapaAtiva](etapaEl, memorial);
  }

  // ---------------- Etapa 1: Dados do projeto ----------------

  async function renderEtapaDados(el, memorial) {
    const pid = State.getProjetoAtivo().id;
    const projetoAtivo = State.getProjetoAtivo();
    const v = (campo, padrao) => memorial[campo] ?? padrao ?? "";
    const dataValor = memorial.data ? String(memorial.data).slice(0, 10) : "";

    el.innerHTML = `
      <form id="form-dados-sdai">
        <div class="form-grid">
          <div class="campo"><label>Nº do projeto (herdado)</label><input value="${Util.esc(projetoAtivo.numero_projeto)}" readonly></div>
          <div class="campo"><label>Nº do documento *</label><input name="numero_documento" required value="${Util.esc(v("numero_documento"))}" placeholder="Ex.: 9999-99-9999"></div>
          <div class="campo"><label>Cliente *</label><input name="cliente" required value="${Util.esc(v("cliente"))}"></div>
          <div class="campo span2"><label>Empreendimento / área</label><input name="empreendimento" value="${Util.esc(v("empreendimento"))}"></div>
          <div class="campo"><label>Município *</label><input name="municipio" required value="${Util.esc(v("municipio"))}"></div>
          <div class="campo">
            <label>UF *</label>
            <select name="uf" required>
              <option value="">— selecione —</option>
              ${UFS.map((uf) => `<option value="${uf}" ${v("uf") === uf ? "selected" : ""}>${uf}</option>`).join("")}
            </select>
          </div>
          <div class="campo"><label>Revisão</label><input name="revisao" value="${Util.esc(v("revisao", "Rev. 0"))}"></div>
          <div class="campo"><label>Data</label><input name="data" type="date" value="${dataValor}"></div>
          <div class="campo">
            <label>Situação</label>
            <select name="situacao">
              <option value="rascunho" ${v("situacao", "rascunho") === "rascunho" ? "selected" : ""}>Rascunho</option>
              <option value="emitido" ${v("situacao") === "emitido" ? "selected" : ""}>Emitido</option>
            </select>
          </div>
          <div class="campo"><label>Elaborado por</label><input name="elaborado_por" value="${Util.esc(v("elaborado_por"))}"></div>
          <div class="campo"><label>Verificado por</label><input name="verificado_por" value="${Util.esc(v("verificado_por"))}"></div>
          <div class="campo"><label>Aprovado por</label><input name="aprovado_por" value="${Util.esc(v("aprovado_por"))}"></div>
          <div class="campo"><label>Responsável técnico</label><input name="responsavel_tecnico" value="${Util.esc(v("responsavel_tecnico"))}"></div>
          <div class="campo"><label>CREA</label><input name="crea" value="${Util.esc(v("crea"))}"></div>
        </div>
        <div class="modal-footer" style="justify-content:flex-start;padding-left:0">
          <button type="submit" class="btn">Salvar dados do projeto</button>
        </div>
      </form>

      <h3 style="margin-top:22px">Histórico de revisões</h3>
      <div id="bloco-revisoes"><div class="vazio">Carregando…</div></div>
    `;

    el.querySelector("#form-dados-sdai").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const obj = Util.formToObj(ev.target);
      // `Util.formToObj` devolve `null` pra campo de texto vazio, mas o
      // schema do memorial usa `str = ""` (não `Optional[str]`) pra todo
      // campo exceto `data` — precisa virar "" de volta, senão o backend
      // rejeita com 422 em qualquer campo deixado em branco.
      const payload = Object.fromEntries(Object.entries(obj).map(([k, val]) => [k, k === "data" ? (val || null) : (val ?? "")]));
      try {
        const atualizado = await Api.atualizarMemorialSdai(pid, memorial.id, payload);
        Object.assign(memorial, atualizado);
        Util.toast("Dados do projeto salvos.", "ok");
      } catch (err) { Util.erro(err); }
    });

    renderBlocoRevisoes(el.querySelector("#bloco-revisoes"), memorial);
  }

  async function renderBlocoRevisoes(el, memorial) {
    const pid = State.getProjetoAtivo().id;
    const revisoes = await Api.listarRevisoesSdai(pid, memorial.id);
    el.innerHTML = `
      <div class="toolbar"><div class="spacer"></div><button class="btn secundario pequeno" id="btn-nova-revisao">+ Nova revisão</button></div>
      ${revisoes.length === 0 ? '<div class="vazio">Nenhuma revisão registrada ainda.</div>' : `
      <div class="wrap-table compacta"><table class="grid">
        <thead><tr><th>Revisão</th><th>Data</th><th>Por</th><th>Emissão</th><th>Aprovação</th><th>Descrição</th></tr></thead>
        <tbody>${revisoes.map((r) => `
          <tr>
            <td>${Util.esc(r.revisao)}</td>
            <td>${r.data ? String(r.data).slice(0, 10) : "-"}</td>
            <td>${Util.esc(r.por)}</td>
            <td>${Util.esc(r.emissao)}</td>
            <td>${Util.esc(r.aprovacao) || "-"}</td>
            <td class="truncado" title="${Util.esc(r.descricao)}">${Util.esc(r.descricao)}</td>
          </tr>
        `).join("")}</tbody>
      </table></div>`}
    `;
    el.querySelector("#btn-nova-revisao").addEventListener("click", () => abrirModalRevisao(memorial, el));
  }

  function abrirModalRevisao(memorial, elLista) {
    const pid = State.getProjetoAtivo().id;
    Util.abrirModal(`
      ${Util.cabecalhoModal("Nova revisão")}
      <form id="form-revisao">
        <div class="form-grid">
          <div class="campo"><label>Revisão *</label><input name="revisao" required placeholder="Ex.: Rev. 1"></div>
          <div class="campo"><label>Data</label><input name="data" type="date"></div>
          <div class="campo"><label>Por</label><input name="por"></div>
          <div class="campo"><label>Emissão</label><input name="emissao" placeholder="Ex.: Para aprovação"></div>
          <div class="campo"><label>Aprovação</label><input name="aprovacao"></div>
          <div class="campo span2"><label>Descrição</label><input name="descricao" placeholder="O que mudou nesta revisão"></div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn secundario" data-fechar>Cancelar</button>
          <button type="submit" class="btn">Salvar</button>
        </div>
      </form>
    `, (root) => {
      root.querySelector("#form-revisao").addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const obj = Util.formToObj(ev.target);
        // Mesmo motivo do formulário da Etapa 1: `revisao`/`por`/`emissao`/
        // `descricao` são `str = ""` no schema, só `data`/`aprovacao` são
        // de fato opcionais (aceitam null).
        const payload = Object.fromEntries(Object.entries(obj).map(([k, val]) => [k, ["data", "aprovacao"].includes(k) ? (val || null) : (val ?? "")]));
        try {
          await Api.criarRevisaoSdai(pid, memorial.id, payload);
          Util.fecharModal();
          Util.toast("Revisão registrada.", "ok");
          renderBlocoRevisoes(elLista, memorial);
        } catch (err) { Util.erro(err); }
      });
    });
  }

  // ---------------- Etapa 2: Normas pertinentes ----------------

  async function renderEtapaNormas(el, memorial) {
    const pid = State.getProjetoAtivo().id;
    const [biblioteca, normasAtuais] = await Promise.all([
      Api.listarNormasBiblioteca(),
      Promise.resolve(memorial.normas || []),
    ]);
    const bibliotecaAtiva = biblioteca.filter((n) => n.ativo);

    // Estado local editável desta etapa: se o memorial ainda não tem normas
    // salvas, parte com toda a biblioteca pré-marcada (comportamento padrão
    // pedido para um memorial novo); senão, parte exatamente do que já foi
    // salvo (inclusive normas ad-hoc sem norma_biblioteca_id).
    let lista = normasAtuais.length > 0
      ? normasAtuais.map((n) => ({ ...n, _selecionada: true })).sort((a, b) => a.ordem - b.ordem)
      : bibliotecaAtiva.map((n, i) => ({
          norma_biblioteca_id: n.id, orgao: n.orgao, codigo: n.codigo, ano: n.ano, titulo: n.titulo,
          ordem: i, _selecionada: true,
        }));

    function desenhar() {
      const porOrgao = {};
      lista.forEach((n, i) => { (porOrgao[n.orgao] = porOrgao[n.orgao] || []).push({ ...n, _i: i }); });

      el.innerHTML = `
        <div class="toolbar"><div class="spacer"></div><button class="btn secundario pequeno" id="btn-add-norma">+ Adicionar norma</button></div>
        ${lista.length === 0 ? '<div class="vazio">Nenhuma norma adicionada.</div>' : Object.entries(porOrgao).map(([orgao, itens]) => `
          <h3>${Util.esc(orgao)}</h3>
          <div class="trecho-lista" style="margin-bottom:14px">
            ${itens.map((n) => `
              <div class="trecho-item">
                <div class="info">${Util.esc([n.codigo, n.ano].filter(Boolean).join(":"))}${n.titulo ? ` — ${Util.esc(n.titulo)}` : ""}</div>
                <button type="button" class="link pequeno" data-subir="${n._i}" title="Mover para cima">↑</button>
                <button type="button" class="link pequeno" data-descer="${n._i}" title="Mover para baixo">↓</button>
                <button type="button" class="link perigo" data-remover-norma="${n._i}">remover</button>
              </div>
            `).join("")}
          </div>
        `).join("")}
        <div class="modal-footer" style="justify-content:flex-start;padding-left:0">
          <button type="button" class="btn" id="btn-salvar-normas">Salvar normas</button>
        </div>
      `;

      el.querySelector("#btn-add-norma").addEventListener("click", () => abrirModalAdicionarNorma());
      el.querySelectorAll("[data-remover-norma]").forEach((b) => b.addEventListener("click", () => {
        lista.splice(Number(b.dataset.removerNorma), 1);
        desenhar();
      }));
      el.querySelectorAll("[data-subir]").forEach((b) => b.addEventListener("click", () => {
        const i = Number(b.dataset.subir);
        if (i > 0) { [lista[i - 1], lista[i]] = [lista[i], lista[i - 1]]; desenhar(); }
      }));
      el.querySelectorAll("[data-descer]").forEach((b) => b.addEventListener("click", () => {
        const i = Number(b.dataset.descer);
        if (i < lista.length - 1) { [lista[i + 1], lista[i]] = [lista[i], lista[i + 1]]; desenhar(); }
      }));
      el.querySelector("#btn-salvar-normas").addEventListener("click", async () => {
        const payload = lista.map((n, i) => ({
          norma_biblioteca_id: n.norma_biblioteca_id || null,
          orgao: n.orgao, codigo: n.codigo, ano: n.ano, titulo: n.titulo, ordem: i,
        }));
        try {
          memorial.normas = await Api.substituirNormasSdai(pid, memorial.id, payload);
          Util.toast("Normas salvas.", "ok");
        } catch (err) { Util.erro(err); }
      });
    }

    function abrirModalAdicionarNorma() {
      Util.abrirModal(`
        ${Util.cabecalhoModal("Adicionar norma")}
        <form id="form-nova-norma">
          <div class="form-grid">
            <div class="campo span2"><label>Órgão *</label><input name="orgao" required placeholder="Ex.: ABNT NBR - Normas Brasileiras"></div>
            <div class="campo"><label>Código</label><input name="codigo" placeholder="Ex.: 17240"></div>
            <div class="campo"><label>Ano / edição</label><input name="ano" placeholder="Ex.: 2010"></div>
            <div class="campo span2"><label>Título</label><input name="titulo" placeholder="Ex.: Sistemas de detecção e alarme de incêndio"></div>
            <div class="campo span2"><label class="checks"><input type="checkbox" name="salvar_biblioteca" checked> Salvar também na biblioteca de normas (fica disponível para outros memoriais)</label></div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn secundario" data-fechar>Cancelar</button>
            <button type="submit" class="btn">Adicionar</button>
          </div>
        </form>
      `, (root) => {
        root.querySelector("#form-nova-norma").addEventListener("submit", async (ev) => {
          ev.preventDefault();
          const obj = Util.formToObj(ev.target);
          try {
            let normaBibliotecaId = null;
            if (obj.salvar_biblioteca) {
              const criada = await Api.criarNormaBiblioteca({ orgao: obj.orgao, codigo: obj.codigo, ano: obj.ano, titulo: obj.titulo, ordem: 0, ativo: true });
              normaBibliotecaId = criada.id;
            }
            lista.push({ norma_biblioteca_id: normaBibliotecaId, orgao: obj.orgao, codigo: obj.codigo, ano: obj.ano, titulo: obj.titulo, ordem: lista.length });
            Util.fecharModal();
            desenhar();
          } catch (err) { Util.erro(err); }
        });
      });
    }

    desenhar();
  }

  // ---------------- Etapa 3: Documentação a ser desenvolvida ----------------

  async function renderEtapaDocumentos(el, memorial) {
    const pid = State.getProjetoAtivo().id;
    const salvos = memorial.documentos || [];
    const porChave = Object.fromEntries(salvos.filter((d) => d.chave).map((d) => [d.chave, d]));
    let extras = salvos.filter((d) => !d.chave).map((d) => ({ ...d }));

    function desenhar() {
      el.innerHTML = `
        <div class="campo" style="margin-bottom:14px">
          <div class="checks" style="flex-direction:column;align-items:flex-start;gap:8px">
            ${DOCUMENTOS_CHECKLIST.map((d) => `
              <label>
                <input type="checkbox" data-doc="${d.chave}" ${d.bloqueado ? "checked disabled" : (porChave[d.chave]?.selecionado ?? false) ? "checked" : ""}>
                ${Util.esc(d.rotulo)}${d.bloqueado ? " (sempre incluído)" : ""}
              </label>
              ${d.nota ? `<small class="ajuda" style="margin-left:22px">${Util.esc(d.nota)}</small>` : ""}
            `).join("")}
          </div>
        </div>

        <h3>Documentos extras</h3>
        ${extras.length === 0 ? '<div class="vazio">Nenhum documento extra adicionado.</div>' : `
        <div class="trecho-lista" style="margin-bottom:10px">
          ${extras.map((d, i) => `
            <div class="trecho-item">
              <div class="info"><strong>${Util.esc(d.titulo)}</strong>${d.descricao ? ` — ${Util.esc(d.descricao)}` : ""}</div>
              <button type="button" class="link perigo" data-remover-extra="${i}">remover</button>
            </div>
          `).join("")}
        </div>`}
        <button type="button" class="btn secundario pequeno" id="btn-add-extra">+ Adicionar documento extra</button>

        <div class="modal-footer" style="justify-content:flex-start;padding-left:0;margin-top:18px">
          <button type="button" class="btn" id="btn-salvar-documentos">Salvar documentação</button>
        </div>
      `;

      el.querySelectorAll("[data-remover-extra]").forEach((b) => b.addEventListener("click", () => {
        extras.splice(Number(b.dataset.removerExtra), 1);
        desenhar();
      }));
      el.querySelector("#btn-add-extra").addEventListener("click", () => abrirModalExtra());
      el.querySelector("#btn-salvar-documentos").addEventListener("click", async () => {
        const marcados = Array.from(el.querySelectorAll("[data-doc]")).map((cb, i) => ({
          chave: cb.dataset.doc, titulo: null, descricao: null, ordem: i, selecionado: cb.checked || cb.disabled,
        }));
        const extrasPayload = extras.map((d, i) => ({
          chave: null, titulo: d.titulo, descricao: d.descricao || null, ordem: marcados.length + i, selecionado: true,
        }));
        try {
          memorial.documentos = await Api.substituirDocumentosSdai(pid, memorial.id, [...marcados, ...extrasPayload]);
          Util.toast("Documentação salva.", "ok");
        } catch (err) { Util.erro(err); }
      });
    }

    function abrirModalExtra() {
      Util.abrirModal(`
        ${Util.cabecalhoModal("Adicionar documento extra")}
        <form id="form-extra">
          <div class="form-grid">
            <div class="campo span2"><label>Título *</label><input name="titulo" required></div>
            <div class="campo span2"><label>Descrição</label><input name="descricao"></div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn secundario" data-fechar>Cancelar</button>
            <button type="submit" class="btn">Adicionar</button>
          </div>
        </form>
      `, (root) => {
        root.querySelector("#form-extra").addEventListener("submit", (ev) => {
          ev.preventDefault();
          const obj = Util.formToObj(ev.target);
          extras.push({ titulo: obj.titulo, descricao: obj.descricao || "" });
          Util.fecharModal();
          desenhar();
        });
      });
    }

    desenhar();
  }

  // ---------------- Etapa 4: Soluções englobadas ----------------

  async function renderEtapaSolucoes(el, memorial) {
    const pid = State.getProjetoAtivo().id;
    const marcadas = new Set((memorial.solucoes || []).map((s) => s.chave));

    el.innerHTML = `
      <div class="form-grid">
        ${GRUPOS_SOLUCOES.map((g) => `
          <div class="campo span2">
            <label>${Util.esc(g.titulo)}</label>
            <div class="checks" style="flex-direction:column;align-items:flex-start;gap:6px">
              ${g.itens.map(([chave, rotulo]) => `
                <label><input type="checkbox" data-solucao="${chave}" ${marcadas.has(chave) ? "checked" : ""}> ${Util.esc(rotulo)}</label>
              `).join("")}
            </div>
            ${g.nota ? `<small class="ajuda">${Util.esc(g.nota)}</small>` : ""}
          </div>
        `).join("")}
      </div>
      <div class="modal-footer" style="justify-content:flex-start;padding-left:0">
        <button type="button" class="btn" id="btn-salvar-solucoes">Salvar soluções</button>
      </div>
    `;

    el.querySelector("#btn-salvar-solucoes").addEventListener("click", async () => {
      const chaves = Array.from(el.querySelectorAll("[data-solucao]:checked")).map((cb) => cb.dataset.solucao);
      try {
        memorial.solucoes = await Api.substituirSolucoesSdai(pid, memorial.id, chaves);
        Util.toast("Soluções salvas.", "ok");
      } catch (err) { Util.erro(err); }
    });
  }

  // ---------------- Etapa 5: Prévia e geração ----------------

  async function renderEtapaPrevia(el, memorial) {
    const pid = State.getProjetoAtivo().id;
    el.innerHTML = '<div class="vazio">Calculando prévia…</div>';
    const [previa, infoSistema] = await Promise.all([Api.previaMemorialSdai(pid, memorial.id), Api.infoSistema()]);
    desenharPrevia(el, memorial, previa, infoSistema);
  }

  function desenharPrevia(el, memorial, previa, infoSistema) {
    const pid = State.getProjetoAtivo().id;
    const semBloqueio = previa.bloqueantes.length === 0;

    el.innerHTML = `
      ${previa.bloqueantes.length ? `<div class="alerta-box"><strong>Pendências que impedem a geração:</strong><ul>${previa.bloqueantes.map((b) => `<li>${Util.esc(b)}</li>`).join("")}</ul></div>` : ""}
      ${previa.avisos.length ? `<div class="aviso-box"><strong>Avisos (não impedem a geração):</strong><ul>${previa.avisos.map((a) => `<li>${Util.esc(a)}</li>`).join("")}</ul></div>` : ""}
      ${previa.titulos_nao_encontrados && previa.titulos_nao_encontrados.length ? `<div class="aviso-box"><strong>Atenção (interno): títulos não localizados no modelo</strong><ul>${previa.titulos_nao_encontrados.map((t) => `<li>${Util.esc(t)}</li>`).join("")}</ul></div>` : ""}

      <div class="form-grid">
        <div class="campo span2">
          <label>Capítulos incluídos</label>
          ${previa.mantidos.length === 0 ? '<div class="vazio">Nenhum.</div>' : `<ul>${previa.mantidos.map((t) => `<li>${Util.esc(t)}</li>`).join("")}</ul>`}
        </div>
        <div class="campo span2">
          <label>Capítulos excluídos</label>
          ${previa.removidos.length === 0 ? '<div class="vazio">Nenhum.</div>' : `<ul>${previa.removidos.map((t) => `<li>${Util.esc(t)}</li>`).join("")}</ul>`}
        </div>
      </div>

      <div class="toolbar" style="margin-top:16px">
        <button class="btn" id="btn-gerar-docx" ${semBloqueio ? "" : "disabled title='Resolva as pendências acima'"}>Gerar memorial (.docx)</button>
        <button class="btn secundario" id="btn-gerar-pdf" ${semBloqueio && infoSistema.libreoffice_disponivel ? "" : "disabled"}
          title="${infoSistema.libreoffice_disponivel ? "" : "Instale o LibreOffice para habilitar a exportação em PDF — ou gere o .docx e exporte para PDF a partir do Word."}">
          Gerar PDF
        </button>
      </div>
      ${!infoSistema.libreoffice_disponivel ? '<div class="info-box">LibreOffice não encontrado neste computador — instale o LibreOffice para habilitar a exportação em PDF, ou gere o .docx e exporte para PDF a partir do Word.</div>' : ""}
      <div id="ocorrencias-suspeitas"></div>
    `;

    const nomeBase = `${(memorial.numero_documento || "memorial").replace(/[\\/:*?"<>|]+/g, "_")}_R${(memorial.revisao || "0").replace(/[^0-9A-Za-z]/g, "")}_Memorial_Descritivo_SDAI`;

    el.querySelector("#btn-gerar-docx").addEventListener("click", async (ev) => {
      const btn = ev.currentTarget;
      btn.disabled = true;
      try {
        await Api.gerarDocxSdai(pid, memorial.id, `${nomeBase}.docx`);
        Util.toast("Memorial gerado — verifique o download do navegador.", "ok");
        const ocorrencias = await Api.ocorrenciasSuspeitasSdai(pid, memorial.id);
        const box = el.querySelector("#ocorrencias-suspeitas");
        if (ocorrencias.length) {
          box.innerHTML = `
            <div class="info-box">
              <strong>${ocorrencias.length} trecho(s) para revisão manual:</strong> pode haver menção residual de uma solução não selecionada — revise manualmente.
              <ul>${ocorrencias.map((o) => `<li><strong>${Util.esc(o.capitulo)}</strong>: ${Util.esc(o.trecho)}</li>`).join("")}</ul>
            </div>`;
        } else {
          box.innerHTML = "";
        }
      } catch (err) { Util.erro(err); } finally { btn.disabled = !semBloqueio; }
    });

    const btnPdf = el.querySelector("#btn-gerar-pdf");
    btnPdf.addEventListener("click", async (ev) => {
      const btn = ev.currentTarget;
      btn.disabled = true;
      try {
        await Api.gerarPdfSdai(pid, memorial.id, `${nomeBase}.pdf`);
        Util.toast("PDF gerado — verifique o download do navegador.", "ok");
      } catch (err) { Util.erro(err); } finally { btn.disabled = !(semBloqueio && infoSistema.libreoffice_disponivel); }
    });
  }

  return { render };
})();
