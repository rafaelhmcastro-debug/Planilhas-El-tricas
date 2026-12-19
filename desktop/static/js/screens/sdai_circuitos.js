const TelaSdaiCircuitos = (() => {
  const TIPOS_SLC = [
    ["DF", "Detector óptico de fumaça"],
    ["DT", "Detector termovelocimétrico"],
    ["AM", "Acionador manual endereçável"],
    ["MM", "Módulo de monitoração"],
    ["MC", "Módulo de controle (NAC)"],
    ["MR", "Módulo de relé"],
    ["ISO", "Módulo isolador de laço"],
  ];

  // Catálogo de referência pra sugerir o campo Modelo (lista de dispositivos Notifier/Simplex
  // do engenheiro, dez/2026) — só uma sugestão via <datalist>: o campo continua aceitando
  // qualquer texto digitado. "situacao" só aparece no rótulo quando não é "Vigente" lisa, pra
  // chamar atenção sem poluir a lista com repetição. Fora do catálogo: itens que não são o
  // "Modelo" de uma linha do laço/NAC (central, caixa, fonte, bateria, placa de laço etc.).
  const CATALOGO_MODELOS_SDAI = {
    DF: [
      { fab: "Notifier", modelo: "FSP-951-SELFT", situacao: "Vigente – confirmar no Brasil", obs: "autoteste; exige central INSPIRE N16 + app" },
      { fab: "Notifier", modelo: "FSP-951", situacao: "Vigente – confirmar no Brasil", obs: "para centrais NFS-320 existentes" },
      { fab: "Simplex", modelo: "4098-9714", situacao: "Vigente" },
    ],
    DT: [
      { fab: "Notifier", modelo: "FST-951-SELFT", situacao: "Vigente – confirmar no Brasil", obs: "programável (fixa/termovel./alta temp.); autoteste com N16" },
      { fab: "Notifier", modelo: "FST-951R", situacao: "Vigente – confirmar no Brasil", obs: "para centrais NFS-320 existentes" },
      { fab: "Simplex", modelo: "4098-9733", situacao: "Vigente – confirmar no Brasil" },
    ],
    AM: [
      { fab: "Notifier", modelo: "NBG-12LXP", situacao: "Vigente", obs: "endereçável, dupla ação, uso interno" },
      { fab: "Notifier", modelo: "NBG-12LOB", situacao: "Vigente – confirmar no Brasil", obs: "convencional, uso externo — exige FMM-101 pra entrar no laço" },
      { fab: "Notifier", modelo: "NBG-12LRA", situacao: "Vigente – confirmar no Brasil", obs: "convencional com função de aborto — exige módulo pra entrar no laço" },
      { fab: "Simplex", modelo: "4099-9006PO", situacao: "Vigente", obs: "endereçável IDNet, uso interno" },
    ],
    MM: [
      { fab: "Notifier", modelo: "FMM-1", situacao: "Vigente – confirmar no Brasil", obs: "monitor padrão, classe A/B" },
      { fab: "Notifier", modelo: "FMM-101", situacao: "Vigente – confirmar no Brasil", obs: "mini monitor, só classe B, 1 contato" },
      { fab: "Notifier", modelo: "FDM-1", situacao: "Vigente – confirmar no Brasil", obs: "monitor duplo (2 entradas, 2 endereços)" },
      { fab: "Notifier", modelo: "FZM-1", situacao: "Vigente – confirmar no Brasil", obs: "zona convencional 2 fios" },
      { fab: "Simplex", modelo: "4090-9001", situacao: "Vigente", obs: "monitor (IAM)" },
      { fab: "Simplex", modelo: "4090-9101", situacao: "Vigente – confirmar no Brasil", obs: "zona convencional (ZAM)" },
    ],
    MC: [
      { fab: "Notifier", modelo: "FCM-1", situacao: "Vigente – confirmar no Brasil", obs: "controle de NAC — exige fonte externa 24 Vcc" },
      { fab: "Notifier", modelo: "FCM-1-REL", situacao: "Vigente – confirmar no Brasil", obs: "controle de liberação de agente extintor" },
    ],
    MR: [
      { fab: "Notifier", modelo: "FRM-1", situacao: "Vigente – confirmar no Brasil", obs: "relé forma C, 1 contato" },
      { fab: "Notifier", modelo: "FDRM-1", situacao: "Vigente – confirmar no Brasil", obs: "2 entradas + 2 relés forma C" },
      { fab: "Simplex", modelo: "4090-9002", situacao: "Vigente", obs: "relé (IAM), forma C" },
    ],
    ISO: [
      { fab: "Notifier", modelo: "ISO-X", situacao: "Vigente – confirmar no Brasil" },
      { fab: "Simplex", modelo: "4090-9116", situacao: "Vigente" },
    ],
    AV: [
      { fab: "Notifier", modelo: "P2RLED-P", situacao: "Vigente", obs: "sirene com strobe LED; substitui a P2RL-P (xenônio) — recalcular corrente/queda do NAC" },
      { fab: "Notifier", modelo: "P2RK-R", situacao: "Descontinuado", obs: "uso externo — confirmar sucessora com o fabricante" },
      { fab: "Simplex", modelo: "4906-9127", situacao: "Vigente", obs: "não endereçável; alternativa endereçável TrueAlert ES 49AV-WRF exige NAC IDNAC" },
    ],
  };

  function datalistModelos(id, tipo) {
    const itens = CATALOGO_MODELOS_SDAI[tipo] || [];
    return `<datalist id="${id}">${itens.map((it) => {
      const rotulo = [it.fab, it.situacao && it.situacao !== "Vigente" ? it.situacao : null, it.obs].filter(Boolean).join(" — ");
      return `<option value="${Util.esc(it.modelo)}" label="${Util.esc(rotulo)}">`;
    }).join("")}</datalist>`;
  }

  const ABAS = [
    { id: "dados", label: "Dados do projeto" },
    { id: "areas", label: "Locais" },
    { id: "zonasalarme", label: "Zonas de Alarme" },
    { id: "slc", label: "Laços SLC" },
    { id: "nac", label: "Circuitos NAC" },
    { id: "causaefeito", label: "Causa e Efeito" },
    { id: "planilha", label: "Planilha / Diagrama" },
  ];

  // ---------------- Endereço/tag automáticos (espelha app/sdai_diagrama/catalogo.py) ----------------
  // Só calcula pro laço ATIVO (um por vez — é tudo que a tela mostra); é só prévia local, o
  // servidor recalcula e valida de verdade no PUT .../dispositivos-slc. Mantenha em sincronia
  // com catalogo.atribuir_enderecos_e_tags se o Python mudar.
  const TIPO_DETECTOR = { DF: true, DT: true, AM: false, MM: false, MC: false, MR: false };
  // Limites do perfil NOTIFIER NFS-320 (catalogo.PERFIS["NFS-320"]) — único perfil cadastrado hoje;
  // se um dia houver mais de um perfil selecionável, isto precisa vir de diagrama.tecnologia.
  const LIMITES_NOTIFIER = { det: 159, mod: 159 };

  function formatarEndereco(laco, tipo, numero) {
    if (tipo === "ISO" || numero === null || numero === undefined) return "-";
    return `${laco}${TIPO_DETECTOR[tipo] ? "D" : "M"}${String(numero).padStart(3, "0")}`;
  }
  function formatarTagDispositivo(laco, tipo, numero) { return `L${laco}${tipo}${String(numero).padStart(3, "0")}`; }
  function formatarTagIsolador(laco, numero) { return `L${laco}ISO${String(numero).padStart(2, "0")}`; }

  // ---------------- Causa e efeito (item 8 — espelha app/sdai_diagrama/catalogo.py) ----------------
  const EVENTOS_MM = ["Alarme", "Supervisão", "Falha", "Disparo (supressão)", "Pré-alarme"];
  const FUNCOES_NAC = ["Evacuação", "Alerta", "Abandono de supressão"];
  const FUNCOES_MODULO = ["Desligar HVAC", "Fechar damper", "Liberar portas", "Liberar agente",
                           "Parar elevador", "Partir bomba", "Outra"];
  function formatarTagAvisador(circuito, numero) { return `${circuito}AV${String(numero).padStart(2, "0")}`; }

  // doLaco: dispositivos do laço ativo, JÁ na ordem de Sequência. Retorna um Map (objeto do
  // dispositivo -> {numero_endereco, endereco, tag, erroFixado}) e a lista de erros de limite do laço.
  function calcularEnderecosETags(doLaco, laco, limites) {
    const fixados = { true: new Set(), false: new Set() };
    const errosFixado = new Map();
    doLaco.forEach((d) => {
      if (d.tipo === "ISO" || !d.endereco_fixado) return;
      const det = TIPO_DETECTOR[d.tipo];
      const n = d.numero_endereco;
      const lim = det ? limites.det : limites.mod;
      let erro = null;
      if (n === null || n === undefined || n === "") erro = "endereço fixado sem número informado";
      else if (!(n >= 1 && n <= lim)) erro = `fora da faixa 1 a ${lim}`;
      else if (fixados[det].has(n)) erro = "repetido entre linhas fixadas deste laço";
      if (n !== null && n !== undefined && n !== "") fixados[det].add(n);
      errosFixado.set(d, erro);
    });

    const contador = { true: 0, false: 0 };
    let contadorIso = 0;
    const resultado = new Map();
    doLaco.forEach((d) => {
      if (d.tipo === "ISO") {
        contadorIso += 1;
        resultado.set(d, { numero_endereco: null, endereco: "-", tag: formatarTagIsolador(laco, contadorIso), erroFixado: null });
        return;
      }
      const det = TIPO_DETECTOR[d.tipo];
      let numero;
      if (d.endereco_fixado && d.numero_endereco !== null && d.numero_endereco !== undefined && d.numero_endereco !== "") {
        numero = d.numero_endereco;
      } else {
        contador[det] += 1;
        while (fixados[det].has(contador[det])) contador[det] += 1;
        numero = contador[det];
      }
      resultado.set(d, {
        numero_endereco: numero, endereco: formatarEndereco(laco, d.tipo, numero),
        tag: formatarTagDispositivo(laco, d.tipo, numero), erroFixado: errosFixado.get(d) || null,
      });
    });

    const totalDet = doLaco.filter((d) => d.tipo !== "ISO" && TIPO_DETECTOR[d.tipo]).length;
    const totalMod = doLaco.filter((d) => d.tipo !== "ISO" && TIPO_DETECTOR[d.tipo] === false).length;
    const errosLaco = [];
    if (totalDet > limites.det) errosLaco.push(`${totalDet} detectores (limite ${limites.det}).`);
    if (totalMod > limites.mod) errosLaco.push(`${totalMod} módulos (limite ${limites.mod}).`);
    return { resultado, errosLaco };
  }

  // ---------------- Área: seletor compartilhado com "+ nova área..." inline ----------------

  function opcoesArea(diagrama, valorAtual) {
    const areas = diagrama.areas || [];
    const opts = areas.map((a) => {
      const rotulo = `${a.codigo} – ${[a.linha1, a.linha2].filter(Boolean).join(" / ") || "(sem rótulo)"}`;
      return `<option value="${Util.esc(a.codigo)}" ${a.codigo === valorAtual ? "selected" : ""}>${Util.esc(rotulo)}</option>`;
    }).join("");
    return opts + `<option value="__nova__">+ novo local...</option>`;
  }

  // Abre um formulário rápido de código/linha1/linha2, grava via o endpoint de áreas (lista
  // inteira) e resolve com o código criado, ou null se cancelado (×, Cancelar ou Esc — o
  // MutationObserver cobre os três, já que Util.abrirModal fecha por conta própria nos três casos).
  function abrirModalNovaArea(diagrama, pid) {
    return new Promise((resolve) => {
      let resolvido = false;
      const modalRoot = document.getElementById("modal-root");
      const observer = new MutationObserver(() => {
        if (!modalRoot.querySelector(".modal") && !resolvido) { resolvido = true; observer.disconnect(); resolve(null); }
      });
      observer.observe(modalRoot, { childList: true });
      Util.abrirModal(`
        ${Util.cabecalhoModal("Novo local")}
        <form id="form-nova-area">
          <div class="form-grid">
            <div class="campo"><label>Código *</label><input name="codigo" required placeholder="Ex.: D" style="width:90px"></div>
            <div class="campo span2"><label>Linha 1</label><input name="linha1" placeholder="Ex.: ÁREA D"></div>
            <div class="campo span2"><label>Linha 2</label><input name="linha2" placeholder="Ex.: DEPÓSITO"></div>
          </div>
          <small class="ajuda">Pavimento, área, dimensão e zonas ficam na aba Locais — preencha depois lá.</small>
          <div class="modal-footer">
            <button type="button" class="btn secundario" data-fechar>Cancelar</button>
            <button type="submit" class="btn">Adicionar local</button>
          </div>
        </form>
      `, (root) => {
        root.querySelector("#form-nova-area").addEventListener("submit", async (ev) => {
          ev.preventDefault();
          const obj = Util.formToObj(ev.target);
          if (!obj.codigo) return;
          try {
            // Preserva TODOS os campos dos locais já existentes (pavimento/área/zonas, que esta
            // tela não mostra) — a substituição é sempre da lista inteira (ver substituir_areas).
            const novaLista = [...(diagrama.areas || []).map((a) => ({ ...a })),
                                { codigo: obj.codigo, linha1: obj.linha1 || "", linha2: obj.linha2 || "",
                                  pavimento: "", area_m2: null, maior_dimensao_m: null,
                                  zona_deteccao: "", zona_alarme: "" }];
            diagrama.areas = await Api.substituirAreasSdaiCircuitos(pid, diagrama.id, novaLista);
            resolvido = true;
            observer.disconnect();
            Util.fecharModal();
            Util.toast("Local adicionado.", "ok");
            resolve(obj.codigo);
          } catch (err) { Util.erro(err); }
        });
      });
    });
  }

  // Handler de "change" de um <select> de área: intercepta "__nova__" (abre o modal acima);
  // qualquer outro valor passa direto pro callback. `anterior` é usado só se o usuário cancelar
  // o modal, pra devolver o campo ao valor que tinha antes.
  async function tratarAreaSelecionada(select, diagrama, pid, aoResolver, anterior) {
    if (select.value !== "__nova__") { aoResolver(select.value); return; }
    const novo = await abrirModalNovaArea(diagrama, pid);
    aoResolver(novo || anterior);
  }

  // ---------------- Ícone de ajuda ("?") com popover — delegado globalmente, uma vez só ----------------

  const TEXTO_AJUDA_AREA = "Local de instalação. Agrupa os dispositivos no desenho (retângulo tracejado com o "
    + "nome do local), define a zona de detecção e de alarme e aparece na lista de endereços.";

  const TEXTO_AJUDA_EQUIPAMENTO = "Equipamento ligado ao módulo (ex.: chave de fluxo, válvula, bomba, damper). "
    + "Opcional — o diagrama é gerado mesmo vazio, sem erro nem aviso. TAG é texto livre, até 12 caracteres "
    + "(ex.: FS-01, PSH-1203); Descrição, até 30. Só MM, MC e MR podem ter equipamento conectado. No desenho "
    + "aparece como o símbolo do equipamento ligado ao módulo (contato do MM, carga do MC, relé do MR); um MC "
    + "que já é origem de um circuito NAC mostra só um rótulo, porque a ligação do circuito já está desenhada.";

  const TEXTO_AJUDA_EVENTO_MM = "Evento que o módulo de monitoração (MM) sinaliza quando o contato fecha — "
    + "usado na matriz de causa e efeito. DF/DT/AM sempre geram Alarme (não escolhível). Padrão: Alarme.";

  const TEXTO_AJUDA_FUNCAO_NAC = "Função deste circuito na matriz de causa e efeito (aba Causa e Efeito). "
    + "Vazio = o circuito não entra na matriz. Dispara quando o evento de uma entrada bate com a regra da "
    + "função (editável lá) E a zona de alarme da entrada está entre as marcadas abaixo.";

  const TEXTO_AJUDA_REGRAS_CE = "Tabela editável: quais eventos acionam cada função. Vem com os valores "
    + "padrão (ex.: Evacuação ← Alarme; Liberar agente ← Disparo (supressão); TROUBLE ← Falha). Mudar aqui "
    + "recalcula a matriz acima na hora.";

  function botaoAjuda(id, texto) {
    return `<button type="button" class="ajuda-icone" data-ajuda-id="${id}" data-ajuda-texto="${Util.esc(texto)}" title="${Util.esc(texto)}">?</button>`;
  }

  function alternarAjudaPopover(botao, texto) {
    const existente = document.querySelector(".ajuda-popover");
    if (existente) {
      const mesmoDono = existente.dataset.dono === botao.dataset.ajudaId;
      existente.remove();
      if (mesmoDono) return;
    }
    const pop = document.createElement("div");
    pop.className = "ajuda-popover";
    pop.textContent = texto;
    pop.dataset.dono = botao.dataset.ajudaId;
    document.body.appendChild(pop);
    const r = botao.getBoundingClientRect();
    pop.style.top = `${window.scrollY + r.bottom + 4}px`;
    pop.style.left = `${window.scrollX + r.left}px`;
  }

  document.addEventListener("click", (ev) => {
    const btn = ev.target.closest(".ajuda-icone");
    if (btn) { ev.stopPropagation(); alternarAjudaPopover(btn, btn.dataset.ajudaTexto); return; }
    if (!ev.target.closest(".ajuda-popover")) document.querySelectorAll(".ajuda-popover").forEach((p) => p.remove());
  });

  function badgeAtende(atende) {
    if (atende === null || atende === undefined) return '<span class="badge info">não avaliado</span>';
    return atende ? '<span class="badge ok">atende</span>' : '<span class="badge alerta">NÃO atende</span>';
  }

  function memoriaHtml(passos) {
    return `<div style="max-height:360px;overflow:auto">${passos.map((p) => `
      <div class="memoria-passo">
        <h4>${Util.esc(p.titulo)}</h4>
        <ul>${p.linhas.map((l) => `<li>${Util.esc(l)}</li>`).join("")}</ul>
        ${p.resultado ? `<span class="resultado">${Util.esc(p.resultado)}</span>` : ""}
      </div>
    `).join("")}</div>`;
  }

  // ---------------- Lista de diagramas ----------------

  async function render(el) {
    const pid = State.getProjetoAtivo().id;
    el.innerHTML = '<div class="vazio">Carregando…</div>';
    const diagramas = await Api.listarDiagramasSdaiCircuitos(pid);
    desenharLista(el, diagramas);
  }

  function desenharLista(el, diagramas) {
    const pid = State.getProjetoAtivo().id;
    el.innerHTML = `
      <div class="card">
        <div class="toolbar">
          <h2 style="margin:0">Circuitos SDAI</h2>
          <div class="spacer"></div>
          <button class="btn secundario" id="btn-duplicar-diagrama">Duplicar de outro projeto</button>
          <button class="btn" id="btn-novo-diagrama">+ Novo diagrama</button>
        </div>
        <div class="info-box">
          Cadastro de laços SLC e circuitos NAC com a distância entre dispositivos, cálculo de impedância do laço e
          queda de tensão do circuito, e geração do diagrama trifilar (.dxf/.pdf) a partir dos mesmos dados — ou de
          uma planilha Excel importada.
        </div>
        ${diagramas.length === 0 ? '<div class="vazio">Nenhum diagrama cadastrado para este projeto.</div>' : `
        <div class="wrap-table">
          <table class="grid">
            <thead><tr><th>Cliente</th><th>Documento</th><th>Revisão</th><th>Situação</th><th class="acoes-col">Ações</th></tr></thead>
            <tbody>
              ${diagramas.map((d) => `
                <tr class="linha-diagrama" data-abrir="${d.id}" style="cursor:pointer">
                  <td>${Util.esc(d.cliente) || "-"}</td>
                  <td>${Util.esc(d.documento) || "-"}</td>
                  <td>${Util.esc(d.rev)}</td>
                  <td><span class="badge ${d.situacao === "emitido" ? "ok" : "info"}">${Util.esc(d.situacao)}</span></td>
                  <td class="acoes-col"><button class="link perigo" data-remover="${d.id}">excluir</button></td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>`}
      </div>
    `;

    el.querySelector("#btn-novo-diagrama").addEventListener("click", async () => {
      try {
        const projetoAtivo = State.getProjetoAtivo();
        const novo = await Api.criarDiagramaSdaiCircuitos(pid, { cliente: projetoAtivo.cliente || "" });
        Util.toast("Diagrama criado.", "ok");
        abrirWorkspace(novo.id, "dados");
      } catch (err) { Util.erro(err); }
    });
    el.querySelector("#btn-duplicar-diagrama").addEventListener("click", () => abrirModalDuplicar());
    el.querySelectorAll("[data-abrir]").forEach((tr) => tr.addEventListener("click", () => abrirWorkspace(Number(tr.dataset.abrir), "dados")));
    el.querySelectorAll("[data-remover]").forEach((b) => b.addEventListener("click", async (ev) => {
      ev.stopPropagation();
      if (!Util.confirmar("Excluir este diagrama de circuitos SDAI?")) return;
      try {
        await Api.removerDiagramaSdaiCircuitos(pid, Number(b.dataset.remover));
        Util.toast("Diagrama removido.", "ok");
        render(document.getElementById("conteudo"));
      } catch (err) { Util.erro(err); }
    }));
  }

  function abrirModalDuplicar() {
    const pid = State.getProjetoAtivo().id;
    Util.abrirModal(`
      ${Util.cabecalhoModal("Duplicar diagrama de outro projeto")}
      <div class="form-grid">
        <div class="campo span2">
          <label>Projeto de origem</label>
          <select id="sel-projeto-origem"><option value="">— carregando —</option></select>
        </div>
        <div class="campo span2">
          <label>Diagrama a duplicar</label>
          <select id="sel-diagrama-origem" disabled><option value="">— selecione um projeto —</option></select>
        </div>
      </div>
      <div class="modal-footer">
        <button type="button" class="btn secundario" data-fechar>Cancelar</button>
        <button type="button" class="btn" id="btn-confirmar-duplicar" disabled>Duplicar para este projeto</button>
      </div>
    `, async (root) => {
      const selProjeto = root.querySelector("#sel-projeto-origem");
      const selDiagrama = root.querySelector("#sel-diagrama-origem");
      const btnConfirmar = root.querySelector("#btn-confirmar-duplicar");

      const projetos = (await Api.listarProjetos()).filter((p) => p.id !== pid);
      selProjeto.innerHTML = `<option value="">— selecione —</option>` +
        projetos.map((p) => `<option value="${p.id}">${Util.esc(p.numero_projeto)} — ${Util.esc(p.nome_projeto)}</option>`).join("");

      selProjeto.addEventListener("change", async () => {
        selDiagrama.innerHTML = `<option value="">— carregando —</option>`;
        selDiagrama.disabled = true;
        btnConfirmar.disabled = true;
        if (!selProjeto.value) { selDiagrama.innerHTML = `<option value="">— selecione um projeto —</option>`; return; }
        const diagramas = await Api.listarDiagramasSdaiCircuitos(Number(selProjeto.value));
        selDiagrama.innerHTML = diagramas.length
          ? `<option value="">— selecione —</option>` + diagramas.map((d) => `<option value="${d.id}">${Util.esc(d.cliente)} — ${Util.esc(d.documento) || "sem documento"}</option>`).join("")
          : `<option value="">— nenhum diagrama nesse projeto —</option>`;
        selDiagrama.disabled = diagramas.length === 0;
      });
      selDiagrama.addEventListener("change", () => { btnConfirmar.disabled = !selDiagrama.value; });

      btnConfirmar.addEventListener("click", async () => {
        try {
          await Api.duplicarDiagramaSdaiCircuitos(Number(selProjeto.value), Number(selDiagrama.value), pid);
          Util.fecharModal();
          Util.toast("Diagrama duplicado para este projeto.", "ok");
          render(document.getElementById("conteudo"));
        } catch (err) { Util.erro(err); }
      });
    });
  }

  // ---------------- Workspace (abas) ----------------

  async function abrirWorkspace(diagramaId, abaAtiva) {
    const el = document.getElementById("conteudo");
    el.innerHTML = '<div class="vazio">Carregando…</div>';
    const pid = State.getProjetoAtivo().id;
    const diagrama = await Api.obterDiagramaSdaiCircuitos(pid, diagramaId);
    desenharWorkspace(el, diagrama, abaAtiva || "dados");
  }

  function desenharWorkspace(el, diagrama, abaAtiva) {
    el.innerHTML = `
      <div class="card">
        <div class="toolbar">
          <button class="btn secundario pequeno" id="btn-voltar-lista">← Voltar à lista</button>
          <h2 style="margin:0">${Util.esc(diagrama.cliente) || "(sem cliente)"}${diagrama.documento ? ` — ${Util.esc(diagrama.documento)}` : ""}</h2>
        </div>
        <div class="tab-interna">
          ${ABAS.map((a) => `<button data-aba="${a.id}" class="${a.id === abaAtiva ? "ativo" : ""}">${a.label}</button>`).join("")}
        </div>
        <div id="aba-conteudo"><div class="vazio">Carregando…</div></div>
      </div>
    `;
    el.querySelector("#btn-voltar-lista").addEventListener("click", () => render(el));
    el.querySelectorAll("[data-aba]").forEach((b) => b.addEventListener("click", () => abrirWorkspace(diagrama.id, b.dataset.aba)));

    const abaEl = el.querySelector("#aba-conteudo");
    const renderizadores = {
      dados: renderAbaDados, areas: renderAbaAreas, zonasalarme: renderAbaZonasAlarme, slc: renderAbaSlc,
      nac: renderAbaNac, causaefeito: renderAbaCausaEfeito, planilha: renderAbaPlanilha,
    };
    renderizadores[abaAtiva](abaEl, diagrama);
  }

  // ---------------- Aba: Dados do projeto ----------------

  async function renderAbaDados(el, diagrama) {
    const pid = State.getProjetoAtivo().id;
    const v = (campo, padrao) => diagrama[campo] ?? padrao ?? "";
    el.innerHTML = `
      <form id="form-dados-circuitos">
        <div class="form-grid">
          <div class="campo"><label>Tecnologia / central</label>
            <select name="tecnologia"><option value="NFS-320" selected>NOTIFIER NFS-320</option></select>
            <small class="ajuda">Único perfil de central cadastrado por enquanto (bornes extraídos dos manuais NOTIFIER).</small>
          </div>
          <div class="campo"><label>Tag do painel *</label>
            <input name="tag_painel" required maxlength="12" value="${Util.esc(v("tag_painel", "CAI-01"))}" placeholder="Ex.: CAI-01">
            <small class="ajuda">Identifica a central no documento (caixa da central, título 04 do carimbo, capa, textos de origem/destino). Sem espaços, até 12 caracteres.</small>
            <small id="erro-tag-painel" style="color:var(--vermelho);display:none"></small>
          </div>
          <div class="campo"><label>Cliente</label><input name="cliente" value="${Util.esc(v("cliente"))}"></div>
          <div class="campo"><label>Documento</label><input name="documento" value="${Util.esc(v("documento"))}"></div>
          <div class="campo"><label>Obra — linha 1</label><input name="obra_1" value="${Util.esc(v("obra_1"))}"></div>
          <div class="campo"><label>Obra — linha 2 (endereço)</label><input name="obra_2" value="${Util.esc(v("obra_2"))}"></div>
          <div class="campo"><label>Obra — linha 3 (cidade/estado)</label><input name="obra_3" value="${Util.esc(v("obra_3"))}"></div>
          <div class="campo span2"><label>Título 1</label><input name="titulo1" value="${Util.esc(v("titulo1"))}"></div>
          <div class="campo span2"><label>Título 2</label><input name="titulo2" value="${Util.esc(v("titulo2"))}"></div>
          <div class="campo"><label>Nº PREVENT — tipo</label><input name="num_tipo" value="${Util.esc(v("num_tipo"))}"></div>
          <div class="campo"><label>Nº PREVENT — disciplina</label><input name="num_discip" value="${Util.esc(v("num_discip"))}"></div>
          <div class="campo"><label>Nº PREVENT — projeto</label><input name="num_projeto" value="${Util.esc(v("num_projeto"))}"></div>
          <div class="campo"><label>Nº PREVENT — sequencial</label><input name="num_seq" value="${Util.esc(v("num_seq"))}"></div>
          <div class="campo"><label>Revisão</label><input name="rev" value="${Util.esc(v("rev"))}"></div>
          <div class="campo"><label>Projetista</label><input name="projetista" value="${Util.esc(v("projetista"))}"></div>
          <div class="campo"><label>Escala</label><input name="escala" value="${Util.esc(v("escala"))}"></div>
          <div class="campo">
            <label>Situação</label>
            <select name="situacao">
              <option value="rascunho" ${v("situacao", "rascunho") === "rascunho" ? "selected" : ""}>Rascunho</option>
              <option value="emitido" ${v("situacao") === "emitido" ? "selected" : ""}>Emitido</option>
            </select>
          </div>
        </div>
        <div class="modal-footer" style="justify-content:flex-start;padding-left:0">
          <button type="submit" class="btn">Salvar dados do projeto</button>
        </div>
      </form>

      <h3 style="margin-top:22px">Histórico de revisões</h3>
      <div id="bloco-revisoes"><div class="vazio">Carregando…</div></div>
    `;

    const inputTagPainel = el.querySelector("[name='tag_painel']");
    const erroTagPainel = el.querySelector("#erro-tag-painel");
    function validarTagPainel() {
      const val = inputTagPainel.value || "";
      let msg = "";
      if (/\s/.test(val)) msg = "Não pode ter espaços.";
      else if (val.length > 12) msg = "Máximo 12 caracteres.";
      else if (!val) msg = "Obrigatório.";
      erroTagPainel.textContent = msg;
      erroTagPainel.style.display = msg ? "" : "none";
      inputTagPainel.classList.toggle("campo-invalido", !!msg);
      return !msg;
    }
    inputTagPainel.addEventListener("input", validarTagPainel);

    el.querySelector("#form-dados-circuitos").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      if (!validarTagPainel()) { Util.toast("Corrija a tag do painel antes de salvar.", "erro"); return; }
      const obj = Util.formToObj(ev.target);
      const payload = Object.fromEntries(Object.entries(obj).map(([k, val]) => [k, val ?? ""]));
      try {
        const atualizado = await Api.atualizarDiagramaSdaiCircuitos(pid, diagrama.id, payload);
        Object.assign(diagrama, atualizado);
        Util.toast("Dados do projeto salvos.", "ok");
      } catch (err) { Util.erro(err); }
    });

    renderBlocoRevisoes(el.querySelector("#bloco-revisoes"), diagrama);
  }

  function renderBlocoRevisoes(el, diagrama) {
    const revisoes = diagrama.revisoes || [];
    el.innerHTML = `
      <div class="toolbar"><div class="spacer"></div><button class="btn secundario pequeno" id="btn-add-revisao">+ Nova revisão</button></div>
      ${revisoes.length === 0 ? '<div class="vazio">Nenhuma revisão registrada ainda.</div>' : `
      <div class="wrap-table compacta"><table class="grid">
        <thead><tr><th>Rev</th><th>T.E.</th><th>Descrição</th><th>Des.</th><th>Proj.</th><th>Ver.</th><th>Apr.</th><th>Data</th></tr></thead>
        <tbody>${revisoes.map((r) => `
          <tr>
            <td>${Util.esc(r.rev)}</td><td>${Util.esc(r.te)}</td>
            <td class="truncado" title="${Util.esc(r.descricao)}">${Util.esc(r.descricao)}</td>
            <td>${Util.esc(r.des)}</td><td>${Util.esc(r.proj)}</td><td>${Util.esc(r.ver)}</td><td>${Util.esc(r.apr)}</td><td>${Util.esc(r.data)}</td>
          </tr>
        `).join("")}</tbody>
      </table></div>`}
    `;
    el.querySelector("#btn-add-revisao").addEventListener("click", () => abrirModalRevisao(diagrama, el));
  }

  function abrirModalRevisao(diagrama, elLista) {
    const pid = State.getProjetoAtivo().id;
    Util.abrirModal(`
      ${Util.cabecalhoModal("Nova revisão")}
      <form id="form-revisao">
        <div class="form-grid">
          <div class="campo"><label>Rev *</label><input name="rev" required placeholder="Ex.: 1"></div>
          <div class="campo"><label>T.E.</label><input name="te" placeholder="Ex.: A"></div>
          <div class="campo"><label>Des.</label><input name="des"></div>
          <div class="campo"><label>Proj.</label><input name="proj"></div>
          <div class="campo"><label>Ver.</label><input name="ver"></div>
          <div class="campo"><label>Apr.</label><input name="apr"></div>
          <div class="campo"><label>Data</label><input name="data" placeholder="dd/mm/aa"></div>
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
        const nova = Object.fromEntries(Object.entries(obj).map(([k, val]) => [k, val ?? ""]));
        const lista = [...(diagrama.revisoes || []), nova];
        try {
          diagrama.revisoes = await Api.substituirRevisoesSdaiCircuitos(pid, diagrama.id, lista);
          Util.fecharModal();
          Util.toast("Revisão registrada.", "ok");
          renderBlocoRevisoes(elLista, diagrama);
        } catch (err) { Util.erro(err); }
      });
    });
  }

  // ---------------- Aba: Áreas ----------------

  function renderAbaAreas(el, diagrama) {
    const pid = State.getProjetoAtivo().id;
    let lista = (diagrama.areas || []).map((a) => ({ ...a }));

    function opcoesZonaAlarme(valorAtual) {
      const zonas = diagrama.zonas_alarme || [];
      const opts = zonas.map((z) => `<option value="${Util.esc(z.codigo)}" ${z.codigo === valorAtual ? "selected" : ""}>${Util.esc(z.codigo)}</option>`).join("");
      return `<option value="">—</option>` + opts;
    }

    function desenhar() {
      el.innerHTML = `
        <div class="info-box">${Util.esc(TEXTO_AJUDA_AREA)}</div>
        <div class="toolbar"><div class="spacer"></div><button type="button" class="btn secundario pequeno" id="btn-add-area">+ Adicionar local</button></div>
        ${lista.length === 0 ? '<div class="vazio">Nenhum local cadastrado.</div>' : `
        <div class="wrap-table"><table class="grid">
          <thead><tr><th>Código</th><th>Linha 1</th><th>Linha 2</th><th>Pavimento</th><th>Área (m²)</th>
            <th>Maior dimensão (m)</th><th>Zona de detecção</th><th>Zona de alarme</th><th class="acoes-col">Ações</th></tr></thead>
          <tbody>${lista.map((a, i) => `
            <tr>
              <td><input data-campo="codigo" data-i="${i}" value="${Util.esc(a.codigo)}" style="width:70px"></td>
              <td><input data-campo="linha1" data-i="${i}" value="${Util.esc(a.linha1)}"></td>
              <td><input data-campo="linha2" data-i="${i}" value="${Util.esc(a.linha2)}"></td>
              <td><input data-campo="pavimento" data-i="${i}" value="${Util.esc(a.pavimento || "")}" style="width:90px"></td>
              <td><input data-campo="area_m2" data-i="${i}" type="text" inputmode="decimal" value="${a.area_m2 ?? ""}" style="width:70px"></td>
              <td><input data-campo="maior_dimensao_m" data-i="${i}" type="text" inputmode="decimal" value="${a.maior_dimensao_m ?? ""}" style="width:70px"></td>
              <td><input data-campo="zona_deteccao" data-i="${i}" value="${Util.esc(a.zona_deteccao || "")}" style="width:80px" placeholder="ex.: ZD-A"></td>
              <td><select data-campo-za="${i}">${opcoesZonaAlarme(a.zona_alarme || "")}</select></td>
              <td class="acoes-col"><button type="button" class="link perigo" data-remover="${i}">remover</button></td>
            </tr>
          `).join("")}</tbody>
        </table></div>`}
        <small class="ajuda">Zona de detecção: código livre que agrupa locais (até 1600 m², 100 m, 1 pavimento e
          20 dispositivos de detecção, somados — ver aba Zonas de Alarme pra cadastrar as zonas de alarme usadas aqui).</small>
        <div class="modal-footer" style="justify-content:flex-start;padding-left:0">
          <button type="button" class="btn" id="btn-salvar-areas">Salvar locais</button>
        </div>
      `;
      el.querySelectorAll("[data-campo]").forEach((inp) => inp.addEventListener("input", () => {
        const campo = inp.dataset.campo;
        const numerico = campo === "area_m2" || campo === "maior_dimensao_m";
        lista[Number(inp.dataset.i)][campo] = numerico ? (inp.value === "" ? null : Util.paraNumero(inp.value)) : inp.value;
      }));
      el.querySelectorAll("[data-campo-za]").forEach((sel) => sel.addEventListener("change", () => {
        lista[Number(sel.dataset.campoZa)].zona_alarme = sel.value;
      }));
      el.querySelectorAll("[data-remover]").forEach((b) => b.addEventListener("click", () => {
        lista.splice(Number(b.dataset.remover), 1);
        desenhar();
      }));
      el.querySelector("#btn-add-area").addEventListener("click", () => {
        lista.push({ codigo: "", linha1: "", linha2: "", pavimento: "", area_m2: null,
                     maior_dimensao_m: null, zona_deteccao: "", zona_alarme: "" });
        desenhar();
      });
      el.querySelector("#btn-salvar-areas").addEventListener("click", async () => {
        try {
          diagrama.areas = await Api.substituirAreasSdaiCircuitos(pid, diagrama.id, lista.map((a) => ({
            codigo: a.codigo, linha1: a.linha1 || "", linha2: a.linha2 || "", pavimento: a.pavimento || "",
            area_m2: a.area_m2 ?? null, maior_dimensao_m: a.maior_dimensao_m ?? null,
            zona_deteccao: a.zona_deteccao || "", zona_alarme: a.zona_alarme || "",
          })));
          Util.toast("Locais salvos.", "ok");
        } catch (err) { Util.erro(err); }
      });
    }

    desenhar();
  }

  // ---------------- Aba: Zonas de Alarme ----------------

  function renderAbaZonasAlarme(el, diagrama) {
    const pid = State.getProjetoAtivo().id;
    let lista = (diagrama.zonas_alarme || []).map((z) => ({ ...z }));

    function desenhar() {
      el.innerHTML = `
        <div class="info-box">Zona de alarme: agrupa uma ou mais zonas de detecção (ver aba Locais) que disparam
          juntas a mesma evacuação/alerta. Uma zona de detecção fica contida numa única zona de alarme, mas uma
          zona de alarme pode atender várias zonas de detecção/locais.</div>
        <div class="toolbar"><div class="spacer"></div><button type="button" class="btn secundario pequeno" id="btn-add-za">+ Adicionar zona de alarme</button></div>
        ${lista.length === 0 ? '<div class="vazio">Nenhuma zona de alarme cadastrada.</div>' : `
        <div class="wrap-table"><table class="grid">
          <thead><tr><th>Código</th><th>Descrição</th><th class="acoes-col">Ações</th></tr></thead>
          <tbody>${lista.map((z, i) => `
            <tr>
              <td><input data-campo="codigo" data-i="${i}" value="${Util.esc(z.codigo)}" style="width:90px" placeholder="ex.: ZA01"></td>
              <td><input data-campo="descricao" data-i="${i}" value="${Util.esc(z.descricao)}"></td>
              <td class="acoes-col"><button type="button" class="link perigo" data-remover="${i}">remover</button></td>
            </tr>
          `).join("")}</tbody>
        </table></div>`}
        <div class="modal-footer" style="justify-content:flex-start;padding-left:0">
          <button type="button" class="btn" id="btn-salvar-za">Salvar zonas de alarme</button>
        </div>
      `;
      el.querySelectorAll("[data-campo]").forEach((inp) => inp.addEventListener("input", () => {
        lista[Number(inp.dataset.i)][inp.dataset.campo] = inp.value;
      }));
      el.querySelectorAll("[data-remover]").forEach((b) => b.addEventListener("click", () => {
        lista.splice(Number(b.dataset.remover), 1);
        desenhar();
      }));
      el.querySelector("#btn-add-za").addEventListener("click", () => {
        lista.push({ codigo: "", descricao: "" });
        desenhar();
      });
      el.querySelector("#btn-salvar-za").addEventListener("click", async () => {
        try {
          diagrama.zonas_alarme = await Api.substituirZonasAlarmeSdaiCircuitos(pid, diagrama.id, lista.map((z) => ({
            codigo: z.codigo, descricao: z.descricao || "",
          })));
          Util.toast("Zonas de alarme salvas.", "ok");
        } catch (err) { Util.erro(err); }
      });
    }

    desenhar();
  }

  // ---------------- Aba: Laços SLC ----------------

  function renderAbaSlc(el, diagrama) {
    const pid = State.getProjetoAtivo().id;
    let lacos = (diagrama.lacos || []).map((lc) => ({ ...lc }));
    let dispositivos = (diagrama.dispositivos_slc || []).map((d) => ({ ...d }));
    let lacoAtivo = lacos.length ? lacos[0].laco : null;

    function desenhar() {
      el.innerHTML = `
        <div class="toolbar">
          ${lacos.map((lc) => `<button type="button" class="btn ${lc.laco === lacoAtivo ? "" : "secundario"} pequeno" data-ver-laco="${lc.laco}">Laço ${lc.laco}</button>`).join("")}
          <button type="button" class="btn secundario pequeno" id="btn-add-laco">+ Novo laço</button>
          <div class="spacer"></div>
          <button type="button" class="btn" id="btn-calcular-slc">Calcular impedância do(s) laço(s)</button>
        </div>
        <div id="config-laco"></div>
        <h3 style="margin-top:18px">Dispositivos do laço ${lacoAtivo ?? ""}</h3>
        <div id="dispositivos-laco"></div>
        <div class="modal-footer" style="justify-content:flex-start;padding-left:0;margin-top:14px">
          <button type="button" class="btn" id="btn-salvar-slc">Salvar laços e dispositivos</button>
        </div>
        <div id="resultado-slc" style="margin-top:18px"></div>
      `;

      el.querySelectorAll("[data-ver-laco]").forEach((b) => b.addEventListener("click", () => {
        lacoAtivo = Number(b.dataset.verLaco);
        desenhar();
      }));
      el.querySelector("#btn-add-laco").addEventListener("click", () => {
        const proximo = (lacos.reduce((max, lc) => Math.max(max, lc.laco), 0) || 0) + 1;
        lacos.push({ laco: proximo, classe: "B", secao_mm2: 1.5, distancia_retorno_m: null,
                     resistencia_max_ohm: 50.0, comprimento_max_m: 3810.0, capacitancia_pf_m: null, capacitancia_max_uf: 0.5 });
        lacoAtivo = proximo;
        desenhar();
      });
      el.querySelector("#btn-salvar-slc").addEventListener("click", salvar);
      el.querySelector("#btn-calcular-slc").addEventListener("click", calcular);

      desenharConfigLaco();
      desenharDispositivos();
    }

    function desenharConfigLaco() {
      const cfgEl = el.querySelector("#config-laco");
      const lc = lacos.find((x) => x.laco === lacoAtivo);
      if (!lc) { cfgEl.innerHTML = '<div class="vazio">Nenhum laço cadastrado — clique em "+ Novo laço".</div>'; return; }
      cfgEl.innerHTML = `
        <div class="form-grid">
          <div class="campo"><label>Nº do laço</label><input data-cfg="laco" type="text" inputmode="numeric" value="${lc.laco}"></div>
          <div class="campo"><label>Classe</label>
            <select data-cfg="classe">
              ${["A", "B", "X", "W"].map((c) => `<option value="${c}" ${lc.classe === c ? "selected" : ""}>Classe ${c}</option>`).join("")}
            </select>
          </div>
          <div class="campo"><label>Seção do condutor (mm²)</label><input data-cfg="secao_mm2" type="text" inputmode="decimal" value="${lc.secao_mm2}"></div>
          <div class="campo" id="campo-retorno" style="display:${lc.classe === "A" ? "" : "none"}">
            <label>Distância de retorno (m)</label>
            <input data-cfg="distancia_retorno_m" type="text" inputmode="decimal" value="${lc.distancia_retorno_m ?? ""}" placeholder="Vazio = igual à soma da ida">
          </div>
          <div class="campo"><label>Resistência máxima (Ω)</label><input data-cfg="resistencia_max_ohm" type="text" inputmode="decimal" value="${lc.resistencia_max_ohm ?? ""}"></div>
          <div class="campo"><label>Comprimento máximo (m)</label><input data-cfg="comprimento_max_m" type="text" inputmode="decimal" value="${lc.comprimento_max_m ?? ""}"></div>
          <div class="campo"><label>Capacitância do cabo (pF/m)</label><input data-cfg="capacitancia_pf_m" type="text" inputmode="decimal" value="${lc.capacitancia_pf_m ?? ""}" placeholder="Opcional"></div>
          <div class="campo"><label>Capacitância máxima (µF)</label><input data-cfg="capacitancia_max_uf" type="text" inputmode="decimal" value="${lc.capacitancia_max_uf ?? ""}"></div>
        </div>
        <small class="ajuda">Resistência/comprimento/capacitância máximos são valores de referência — confirme na folha de dados/manual do fabricante da central e do cabo usados neste projeto.</small>
      `;
      cfgEl.querySelectorAll("[data-cfg]").forEach((inp) => inp.addEventListener("input", () => {
        const campo = inp.dataset.cfg;
        if (campo === "laco") { lc.laco = Number(inp.value) || lc.laco; return; }
        if (campo === "classe") {
          lc.classe = inp.value;
          cfgEl.querySelector("#campo-retorno").style.display = lc.classe === "A" ? "" : "none";
          return;
        }
        lc[campo] = inp.value === "" ? null : Util.paraNumero(inp.value);
      }));
    }

    function desenharDispositivos() {
      const dispEl = el.querySelector("#dispositivos-laco");
      const doLaco = dispositivos.filter((d) => d.laco === lacoAtivo).sort((a, b) => a.sequencia - b.sequencia);
      const lc = lacos.find((x) => x.laco === lacoAtivo);
      const mostraRamal = lc && lc.classe === "B";
      const totalColunas = 14 + (mostraRamal ? 1 : 0);

      const { resultado: calc, errosLaco } = calcularEnderecosETags(doLaco, lacoAtivo || 0, LIMITES_NOTIFIER);

      let areaAnterior = null;
      const avisoArea = new Map();
      doLaco.forEach((d) => {
        if (d.area_codigo !== areaAnterior) {
          if (d.tipo !== "ISO") avisoArea.set(d, `O local "${d.area_codigo || "?"}" começa aqui sem um isolador (ISO) no início.`);
          areaAnterior = d.area_codigo;
        }
      });

      const tiposPresentes = [...new Set(doLaco.map((d) => d.tipo))];
      dispEl.innerHTML = !lacoAtivo ? "" : `
        <div id="erros-laco-slc">${errosLaco.length ? `<div class="alerta-box">${errosLaco.map((e) => Util.esc(e)).join("<br>")}</div>` : ""}</div>
        ${tiposPresentes.map((t) => datalistModelos(`dl-modelo-slc-${t}`, t)).join("")}
        <div class="wrap-table compacta"><table class="grid">
          <thead>
            <tr>
              <th colspan="9"></th>
              <th colspan="2">Equipamento conectado ${botaoAjuda("ajuda-equip-slc", TEXTO_AJUDA_EQUIPAMENTO)}</th>
              <th colspan="${mostraRamal ? 4 : 3}"></th>
            </tr>
            <tr>
              <th title="Arraste para reordenar"></th>
              <th>Seq.</th><th>Tipo</th><th>Fixar?</th><th>Nº (se fixar)</th>
              <th>Endereço</th><th>Tag</th>
              <th>Local ${botaoAjuda("ajuda-area-slc", TEXTO_AJUDA_AREA)}</th>
              <th>Modelo</th>
              <th>TAG</th><th>Descrição</th>
              <th>Evento ${botaoAjuda("ajuda-evento-slc", TEXTO_AJUDA_EVENTO_MM)}</th>
              ${mostraRamal ? "<th>Ramal</th>" : ""}
              <th>Distância do anterior (m)</th><th class="acoes-col">Ações</th>
            </tr>
          </thead>
          <tbody>${doLaco.map((d, i) => {
            const gi = dispositivos.indexOf(d);
            const c = calc.get(d);
            const aviso = avisoArea.get(d);
            return `
            <tr draggable="true" data-linha-disp="${i}">
              <td class="arrastar-handle" title="Arraste para reordenar">⋮⋮</td>
              <td class="num">${d.sequencia}</td>
              <td><select data-d="tipo" data-i="${gi}">${TIPOS_SLC.map(([ch, rot]) => `<option value="${ch}" ${d.tipo === ch ? "selected" : ""}>${ch} — ${rot}</option>`).join("")}</select></td>
              <td style="text-align:center"><input type="checkbox" data-d="endereco_fixado" data-i="${gi}" ${d.endereco_fixado ? "checked" : ""} ${d.tipo === "ISO" ? "disabled title=\"ISO não tem endereço\"" : ""}></td>
              <td><input data-d="numero_endereco" data-i="${gi}" type="text" inputmode="numeric" value="${d.numero_endereco ?? ""}" style="width:56px" ${d.endereco_fixado && d.tipo !== "ISO" ? "" : "disabled"} title="${c.erroFixado ? Util.esc(c.erroFixado) : ""}" class="${c.erroFixado ? "campo-invalido" : ""}"></td>
              <td class="celula-calculada cel-endereco">${Util.esc(c.endereco)}</td>
              <td class="celula-calculada cel-tag">${Util.esc(c.tag)}</td>
              <td><select data-d="area_codigo" data-i="${gi}">${opcoesArea(diagrama, d.area_codigo)}</select></td>
              <td><input data-d="modelo" data-i="${gi}" value="${Util.esc(d.modelo)}" style="width:110px" list="dl-modelo-slc-${d.tipo}" placeholder="Digite ou escolha"></td>
              <td><input data-d="campo_codigo" data-i="${gi}" value="${Util.esc(d.campo_codigo || "")}" style="width:80px" maxlength="12"
                    ${["MM", "MC", "MR"].includes(d.tipo) ? "" : "disabled title=\"Equipamento conectado só em MM, MC e MR\""}></td>
              <td><input data-d="campo_descricao" data-i="${gi}" value="${Util.esc(d.campo_descricao || "")}" style="width:130px" maxlength="30"
                    ${["MM", "MC", "MR"].includes(d.tipo) ? "" : "disabled title=\"Equipamento conectado só em MM, MC e MR\""}></td>
              <td><select data-d="evento" data-i="${gi}" ${d.tipo === "MM" ? "" : "disabled title=\"Evento só em MM\""}>
                    ${EVENTOS_MM.map((ev) => `<option value="${ev}" ${(d.evento || "Alarme") === ev ? "selected" : ""}>${ev}</option>`).join("")}
                  </select></td>
              ${mostraRamal ? `<td><input data-d="ramal" data-i="${gi}" value="${Util.esc(d.ramal || "principal")}" style="width:80px"></td>` : ""}
              <td><input data-d="distancia_anterior_m" data-i="${gi}" type="text" inputmode="decimal" value="${d.distancia_anterior_m}" style="width:70px"></td>
              <td class="acoes-col">
                <button type="button" data-subir-disp="${i}" ${i === 0 ? "disabled" : ""} title="Subir">↑</button>
                <button type="button" data-descer-disp="${i}" ${i === doLaco.length - 1 ? "disabled" : ""} title="Descer">↓</button>
                <button type="button" class="link perigo" data-remover-disp="${i}">remover</button>
              </td>
            </tr>
            ${aviso ? `<tr class="linha-aviso-area"><td></td><td colspan="${totalColunas - 1}">⚠ ${Util.esc(aviso)}</td></tr>` : ""}`;
          }).join("")}</tbody>
        </table></div>
        <button type="button" class="btn secundario pequeno" id="btn-add-disp" style="margin-top:8px">+ Adicionar dispositivo</button>
      `;

      // Campos que não afetam o cálculo de endereço/tag: atualização leve, sem redesenhar (preserva foco).
      dispEl.querySelectorAll("[data-d]").forEach((inp) => {
        const campo = inp.dataset.d;
        if (["tipo", "endereco_fixado", "numero_endereco", "area_codigo"].includes(campo)) return;
        inp.addEventListener("input", () => {
          const i = Number(inp.dataset.i);
          dispositivos[i][campo] = campo === "distancia_anterior_m" ? (inp.value === "" ? 0 : Util.paraNumero(inp.value)) : inp.value;
        });
      });

      dispEl.querySelectorAll("[data-d='tipo']").forEach((sel) => sel.addEventListener("change", () => {
        const i = Number(sel.dataset.i);
        dispositivos[i].tipo = sel.value;
        if (sel.value === "ISO") { dispositivos[i].endereco_fixado = false; dispositivos[i].numero_endereco = null; }
        desenharDispositivos();
      }));
      dispEl.querySelectorAll("[data-d='endereco_fixado']").forEach((cb) => cb.addEventListener("change", () => {
        const i = Number(cb.dataset.i);
        dispositivos[i].endereco_fixado = cb.checked;
        if (!cb.checked) dispositivos[i].numero_endereco = null;
        desenharDispositivos();
      }));
      dispEl.querySelectorAll("[data-d='numero_endereco']").forEach((inp) => inp.addEventListener("input", () => {
        const i = Number(inp.dataset.i);
        dispositivos[i].numero_endereco = inp.value === "" ? null : Util.paraNumero(inp.value);
        atualizarPreview();
      }));
      dispEl.querySelectorAll("select[data-d='area_codigo']").forEach((sel) => {
        const i = Number(sel.dataset.i);
        const anterior = dispositivos[i].area_codigo;
        sel.addEventListener("change", () => tratarAreaSelecionada(sel, diagrama, pid, (codigo) => {
          dispositivos[i].area_codigo = codigo;
          desenharDispositivos();
        }, anterior));
      });

      dispEl.querySelectorAll("[data-remover-disp]").forEach((b) => b.addEventListener("click", () => {
        const i = Number(b.dataset.removerDisp);
        const alvo = doLaco[i];
        dispositivos.splice(dispositivos.indexOf(alvo), 1);
        dispositivos.filter((d) => d.laco === lacoAtivo).sort((a, b2) => a.sequencia - b2.sequencia)
          .forEach((d, idx) => { d.sequencia = idx + 1; });
        desenharDispositivos();
      }));
      dispEl.querySelectorAll("[data-subir-disp]").forEach((b) => b.addEventListener("click", () => {
        const i = Number(b.dataset.subirDisp);
        if (i <= 0) return;
        [doLaco[i - 1].sequencia, doLaco[i].sequencia] = [doLaco[i].sequencia, doLaco[i - 1].sequencia];
        desenharDispositivos();
      }));
      dispEl.querySelectorAll("[data-descer-disp]").forEach((b) => b.addEventListener("click", () => {
        const i = Number(b.dataset.descerDisp);
        if (i >= doLaco.length - 1) return;
        [doLaco[i + 1].sequencia, doLaco[i].sequencia] = [doLaco[i].sequencia, doLaco[i + 1].sequencia];
        desenharDispositivos();
      }));

      let indiceArrastando = null;
      dispEl.querySelectorAll("tr[data-linha-disp]").forEach((tr) => {
        tr.addEventListener("dragstart", () => { indiceArrastando = Number(tr.dataset.linhaDisp); });
        tr.addEventListener("dragover", (ev) => ev.preventDefault());
        tr.addEventListener("drop", (ev) => {
          ev.preventDefault();
          const destino = Number(tr.dataset.linhaDisp);
          if (indiceArrastando === null || destino === indiceArrastando) return;
          const [item] = doLaco.splice(indiceArrastando, 1);
          doLaco.splice(destino, 0, item);
          doLaco.forEach((d, idx) => { d.sequencia = idx + 1; });
          indiceArrastando = null;
          desenharDispositivos();
        });
      });

      const btnAdd = dispEl.querySelector("#btn-add-disp");
      if (btnAdd) btnAdd.addEventListener("click", () => {
        const areaHerdada = doLaco.length ? doLaco[doLaco.length - 1].area_codigo : ((diagrama.areas || [])[0]?.codigo || "");
        dispositivos.push({
          id_interno: null, laco: lacoAtivo, sequencia: doLaco.length + 1, tipo: "DF",
          endereco_fixado: false, numero_endereco: null,
          area_codigo: areaHerdada, modelo: "", campo_codigo: "", campo_descricao: "", evento: "",
          ramal: "principal", distancia_anterior_m: 0,
        });
        desenharDispositivos();
      });

      // Atualização leve (sem recriar o DOM): só os textos de Endereço/Tag e o destaque de
      // erro do Nº fixado — usada ao digitar o número fixado, pra não perder o foco do input.
      function atualizarPreview() {
        const doLacoAtual = dispositivos.filter((d) => d.laco === lacoAtivo).sort((a, b) => a.sequencia - b.sequencia);
        const { resultado: calcAtual, errosLaco: errosAtual } = calcularEnderecosETags(doLacoAtual, lacoAtivo || 0, LIMITES_NOTIFIER);
        doLacoAtual.forEach((d, i) => {
          const linha = dispEl.querySelector(`tr[data-linha-disp="${i}"]`);
          if (!linha) return;
          const c = calcAtual.get(d);
          linha.querySelector(".cel-endereco").textContent = c.endereco;
          linha.querySelector(".cel-tag").textContent = c.tag;
          const inpNum = linha.querySelector("[data-d='numero_endereco']");
          if (inpNum) {
            inpNum.classList.toggle("campo-invalido", !!c.erroFixado);
            inpNum.title = c.erroFixado || "";
          }
        });
        const errosEl = dispEl.querySelector("#erros-laco-slc");
        if (errosEl) errosEl.innerHTML = errosAtual.length ? `<div class="alerta-box">${errosAtual.map((e) => Util.esc(e)).join("<br>")}</div>` : "";
      }
    }

    async function salvar() {
      try {
        diagrama.lacos = await Api.substituirLacosSdaiCircuitos(pid, diagrama.id, lacos.map((lc) => ({
          laco: lc.laco, classe: lc.classe, secao_mm2: lc.secao_mm2 || 1.5,
          distancia_retorno_m: lc.distancia_retorno_m, resistencia_max_ohm: lc.resistencia_max_ohm,
          comprimento_max_m: lc.comprimento_max_m, capacitancia_pf_m: lc.capacitancia_pf_m,
          capacitancia_max_uf: lc.capacitancia_max_uf,
        })));
        diagrama.dispositivos_slc = await Api.substituirDispositivosSlcSdaiCircuitos(pid, diagrama.id, dispositivos.map((d) => ({
          id_interno: d.id_interno || null,
          laco: d.laco, sequencia: d.sequencia, tipo: d.tipo,
          endereco_fixado: !!d.endereco_fixado,
          numero_endereco: d.endereco_fixado ? d.numero_endereco : null,
          area_codigo: d.area_codigo || "", modelo: d.modelo || "",
          campo_codigo: d.campo_codigo || "", campo_descricao: d.campo_descricao || "",
          evento: d.tipo === "MM" ? (d.evento || "") : "",
          ramal: d.ramal || "principal", distancia_anterior_m: d.distancia_anterior_m || 0,
        })));
        lacos = diagrama.lacos.map((lc) => ({ ...lc }));
        dispositivos = diagrama.dispositivos_slc.map((d) => ({ ...d }));
        Util.toast("Laços e dispositivos salvos.", "ok");
        desenhar();
      } catch (err) { Util.erro(err); }
    }

    async function calcular() {
      const resEl = el.querySelector("#resultado-slc");
      resEl.innerHTML = '<div class="vazio">Calculando…</div>';
      try {
        const resultados = await Api.calcularSlcSdaiCircuitos(pid, diagrama.id);
        if (!resultados.length) { resEl.innerHTML = '<div class="vazio">Nenhum laço com dispositivos para calcular — salve antes de calcular.</div>'; return; }
        resEl.innerHTML = resultados.map((r) => `
          <div class="card" style="margin-bottom:14px">
            <h3 style="margin-top:0">Laço ${r.laco} — Classe ${Util.esc(r.resultado.classe)}</h3>
            <div class="kpi-row">
              <div class="kpi"><div class="rotulo">Resistência total</div><div class="valor">${Util.fmt(r.resultado.resistencia_total_ohm, 3)} Ω</div>
                <div>${r.resultado.resistencia_max_ohm !== null ? `limite ${Util.fmt(r.resultado.resistencia_max_ohm, 1)} Ω ${badgeAtende(r.resultado.atende_resistencia)}` : ""}</div></div>
              <div class="kpi"><div class="rotulo">Comprimento</div><div class="valor">${Util.fmt(r.resultado.distancia_ida_m, 1)} m</div>
                <div>${r.resultado.comprimento_max_m !== null ? `limite ${Util.fmt(r.resultado.comprimento_max_m, 0)} m ${badgeAtende(r.resultado.atende_comprimento)}` : ""}</div></div>
              ${r.resultado.capacitancia_total_uf !== null ? `<div class="kpi"><div class="rotulo">Capacitância</div><div class="valor">${Util.fmt(r.resultado.capacitancia_total_uf, 4)} µF</div><div>${badgeAtende(r.resultado.atende_capacitancia)}</div></div>` : ""}
            </div>
            ${r.resultado.ramais.length ? `
            <div class="wrap-table compacta" style="margin-top:10px"><table class="grid"><thead><tr><th>Ramal</th><th class="num">Distância (m)</th><th class="num">Resistência (Ω)</th><th>Situação</th></tr></thead>
              <tbody>${r.resultado.ramais.map((ram) => `<tr><td>${Util.esc(ram.ramal)}</td><td class="num">${Util.fmt(ram.distancia_total_m, 1)}</td><td class="num">${Util.fmt(ram.resistencia_ohm, 3)}</td><td>${badgeAtende(ram.atende_resistencia)}</td></tr>`).join("")}</tbody>
            </table></div>` : ""}
            <h4 style="margin-top:14px">Memória de cálculo</h4>
            ${memoriaHtml(r.memoria)}
          </div>
        `).join("");
      } catch (err) { Util.erro(err); resEl.innerHTML = ""; }
    }

    desenhar();
  }

  // ---------------- Aba: Circuitos NAC ----------------

  function renderAbaNac(el, diagrama) {
    const pid = State.getProjetoAtivo().id;
    let circuitos = (diagrama.circuitos || []).map((c) => ({ ...c, avisadores: (c.avisadores || []).map((a) => ({ ...a })) }));
    let circuitoAberto = circuitos.length ? circuitos[0].id ?? 0 : null;

    function chaveCircuito(c) { return c.id ?? `novo-${circuitos.indexOf(c)}`; }

    function opcoesOrigemCircuito(c) {
      const nacsCentral = ["NAC1", "NAC2", "NAC3", "NAC4"];
      const mcs = (diagrama.dispositivos_slc || []).filter((d) => d.tipo === "MC");
      let html = `<optgroup label="Da central">` + nacsCentral.map((n) =>
        `<option value="${n}" ${!c.origem_dispositivo_id && c.origem === n ? "selected" : ""}>${n}</option>`).join("") + `</optgroup>`;
      if (mcs.length) {
        html += `<optgroup label="Módulo de controle (MC) do laço">` + mcs.map((m) =>
          `<option value="mc:${m.id_interno}" ${c.origem_dispositivo_id === m.id_interno ? "selected" : ""}>${Util.esc(m.tag)} — ${Util.esc(m.modelo || "sem modelo")}</option>`).join("") + `</optgroup>`;
      }
      const reconhecido = (!c.origem_dispositivo_id && (nacsCentral.includes(c.origem) || !c.origem))
        || mcs.some((m) => m.id_interno === c.origem_dispositivo_id);
      if (!reconhecido && c.origem) {
        html += `<option value="legado:${Util.esc(c.origem)}" selected>⟶ ${Util.esc(c.origem)} (texto antigo — escolha um módulo acima)</option>`;
      }
      return html;
    }

    function desenhar() {
      el.innerHTML = `
        <div class="toolbar"><div class="spacer"></div>
          <button type="button" class="btn secundario pequeno" id="btn-add-circuito">+ Novo circuito</button>
          <button type="button" class="btn" id="btn-calcular-nac">Calcular queda de tensão do(s) circuito(s)</button>
        </div>
        <div id="lista-circuitos"></div>
        <div class="modal-footer" style="justify-content:flex-start;padding-left:0;margin-top:14px">
          <button type="button" class="btn" id="btn-salvar-circuitos">Salvar circuitos</button>
        </div>
        <div id="resultado-nac" style="margin-top:18px"></div>
        ${datalistModelos("dl-modelo-av", "AV")}
      `;
      el.querySelector("#btn-add-circuito").addEventListener("click", () => {
        circuitos.push({ nome_circuito: `NAC${circuitos.length + 1}`, origem: "", origem_dispositivo_id: null, area_codigo: "", elr: "",
                         classe: "B", secao_mm2: 1.5, tensao_nominal_v: 24.0, queda_admissivel_pct: 10.0,
                         corrente_max_central_a: 1.5, resistencia_max_central_ohm: 20.0, funcao: "", zonas_alarme: [], avisadores: [] });
        circuitoAberto = chaveCircuito(circuitos[circuitos.length - 1]);
        desenhar();
      });
      el.querySelector("#btn-salvar-circuitos").addEventListener("click", salvarCircuitos);
      el.querySelector("#btn-calcular-nac").addEventListener("click", calcular);
      desenharListaCircuitos();
    }

    function desenharListaCircuitos() {
      const listaEl = el.querySelector("#lista-circuitos");
      listaEl.innerHTML = circuitos.length === 0 ? '<div class="vazio">Nenhum circuito NAC cadastrado.</div>' : circuitos.map((c) => {
        const chave = chaveCircuito(c);
        const aberto = chave === circuitoAberto;
        return `
        <div class="card" style="margin-bottom:10px">
          <div class="toolbar" style="cursor:pointer" data-abrir-circuito="${chave}">
            <strong>${Util.esc(c.nome_circuito)}</strong>
            <span class="badge info">${c.avisadores.length} avisador(es)</span>
            <div class="spacer"></div>
            <button type="button" class="link perigo" data-remover-circuito="${chave}">remover</button>
          </div>
          ${aberto ? `
          <div class="form-grid" style="margin-top:10px">
            <div class="campo"><label>Nome do circuito *</label><input data-c="nome_circuito" data-chave="${chave}" required value="${Util.esc(c.nome_circuito)}"></div>
            <div class="campo"><label>Origem</label>
              <select data-c="origem-select" data-chave="${chave}">${opcoesOrigemCircuito(c)}</select>
              <small class="ajuda">NAC1..4 = saída direta da central; ou escolha o módulo de controle (MC) do laço — a tag mostrada é sempre a atual.</small>
            </div>
            <div class="campo"><label>Local</label><select data-c="area_codigo" data-chave="${chave}">${opcoesArea(diagrama, c.area_codigo)}</select></div>
            <div class="campo"><label>ELR</label><input data-c="elr" data-chave="${chave}" value="${Util.esc(c.elr)}" placeholder="Vazio = padrão da central"></div>
            <div class="campo"><label>Função (causa e efeito) ${botaoAjuda("ajuda-funcao-nac", TEXTO_AJUDA_FUNCAO_NAC)}</label>
              <select data-c="funcao" data-chave="${chave}">
                <option value="">— nenhuma (não entra na matriz) —</option>
                ${FUNCOES_NAC.map((f) => `<option value="${f}" ${c.funcao === f ? "selected" : ""}>${f}</option>`).join("")}
              </select>
            </div>
            <div class="campo"><label>Zonas de alarme</label>
              <div class="checks" style="flex-wrap:wrap">${(diagrama.zonas_alarme || []).length
                ? diagrama.zonas_alarme.map((z) => `
                  <label><input type="checkbox" data-c-zona="${chave}" value="${Util.esc(z.codigo)}" ${(c.zonas_alarme || []).includes(z.codigo) ? "checked" : ""}> ${Util.esc(z.codigo)}</label>
                `).join("")
                : '<small class="ajuda">Nenhuma zona de alarme cadastrada ainda (aba Locais).</small>'}
              </div>
            </div>
            <div class="campo"><label>Classe</label><select data-c="classe" data-chave="${chave}">${["A", "B"].map((x) => `<option value="${x}" ${c.classe === x ? "selected" : ""}>Classe ${x}</option>`).join("")}</select></div>
            <div class="campo"><label>Seção do condutor (mm²)</label><input data-c="secao_mm2" data-chave="${chave}" type="text" inputmode="decimal" value="${c.secao_mm2}"></div>
            <div class="campo"><label>Tensão nominal (V)</label><input data-c="tensao_nominal_v" data-chave="${chave}" type="text" inputmode="decimal" value="${c.tensao_nominal_v}"></div>
            <div class="campo"><label>Queda admissível (%)</label><input data-c="queda_admissivel_pct" data-chave="${chave}" type="text" inputmode="decimal" value="${c.queda_admissivel_pct}"></div>
            <div class="campo"><label>Corrente máxima da central (A)</label><input data-c="corrente_max_central_a" data-chave="${chave}" type="text" inputmode="decimal" value="${c.corrente_max_central_a ?? ""}"></div>
            <div class="campo"><label>Resistência máxima da central (Ω)</label><input data-c="resistencia_max_central_ohm" data-chave="${chave}" type="text" inputmode="decimal" value="${c.resistencia_max_central_ohm ?? ""}"></div>
          </div>
          <small class="ajuda">Limites da central são valores de referência — confirme na Tabela 1 do manual do fabricante.</small>

          <h4 style="margin-top:16px">Avisadores (sequência do painel para o mais distante)</h4>
          <div class="wrap-table compacta"><table class="grid">
            <thead><tr><th>Seq.</th><th>Tag</th><th>Local</th><th>Modelo</th><th>Distância do anterior (m)</th><th>Corrente de alarme (na tensão mínima de operação, A)</th><th>Tensão mínima do dispositivo (V)</th><th class="acoes-col">Ações</th></tr></thead>
            <tbody>${c.avisadores.map((a, j) => `
              <tr>
                <td><input data-a="sequencia" data-chave="${chave}" data-j="${j}" type="text" inputmode="numeric" value="${a.sequencia}" style="width:46px"></td>
                <td class="celula-calculada">${Util.esc(formatarTagAvisador(c.nome_circuito, a.sequencia))}</td>
                <td><select data-a="area_codigo" data-chave="${chave}" data-j="${j}">${opcoesArea(diagrama, a.area_codigo)}</select></td>
                <td><input data-a="modelo" data-chave="${chave}" data-j="${j}" value="${Util.esc(a.modelo)}" style="width:90px" list="dl-modelo-av" placeholder="Digite ou escolha"></td>
                <td><input data-a="distancia_anterior_m" data-chave="${chave}" data-j="${j}" type="text" inputmode="decimal" value="${a.distancia_anterior_m}" style="width:70px"></td>
                <td><input data-a="corrente_alarme_a" data-chave="${chave}" data-j="${j}" type="text" inputmode="decimal" value="${a.corrente_alarme_a}" style="width:70px"></td>
                <td><input data-a="tensao_minima_dispositivo_v" data-chave="${chave}" data-j="${j}" type="text" inputmode="decimal" value="${a.tensao_minima_dispositivo_v}" style="width:60px"></td>
                <td class="acoes-col"><button type="button" class="link perigo" data-remover-avisador="${chave}" data-j="${j}">remover</button></td>
              </tr>
            `).join("")}</tbody>
          </table></div>
          <button type="button" class="btn secundario pequeno" id="btn-add-avisador" data-chave="${chave}" style="margin-top:8px">+ Adicionar avisador</button>
          <div class="modal-footer" style="justify-content:flex-start;padding-left:0;margin-top:10px">
            <button type="button" class="btn secundario pequeno" id="btn-salvar-avisadores" data-chave="${chave}" ${c.id ? "" : "disabled title='Salve os circuitos primeiro'"}>Salvar avisadores deste circuito</button>
          </div>
          ` : ""}
        </div>`;
      }).join("");

      listaEl.querySelectorAll("[data-abrir-circuito]").forEach((h) => h.addEventListener("click", (ev) => {
        if (ev.target.closest("[data-remover-circuito]")) return;
        const chave = h.dataset.abrirCircuito;
        circuitoAberto = (String(circuitoAberto) === chave) ? null : (isNaN(Number(chave)) ? chave : Number(chave));
        desenharListaCircuitos();
      }));
      listaEl.querySelectorAll("[data-remover-circuito]").forEach((b) => b.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const chave = isNaN(Number(b.dataset.removerCircuito)) ? b.dataset.removerCircuito : Number(b.dataset.removerCircuito);
        circuitos = circuitos.filter((c) => chaveCircuito(c) !== chave);
        desenharListaCircuitos();
      }));
      listaEl.querySelectorAll("[data-c]").forEach((inp) => {
        if (["area_codigo", "origem-select"].includes(inp.dataset.c)) return;
        inp.addEventListener("input", () => {
          const chave = isNaN(Number(inp.dataset.chave)) ? inp.dataset.chave : Number(inp.dataset.chave);
          const c = circuitos.find((x) => chaveCircuito(x) === chave);
          const campo = inp.dataset.c;
          const numericos = ["secao_mm2", "tensao_nominal_v", "queda_admissivel_pct", "corrente_max_central_a", "resistencia_max_central_ohm"];
          c[campo] = numericos.includes(campo) ? (inp.value === "" ? null : Util.paraNumero(inp.value)) : inp.value;
          if (campo === "nome_circuito") desenharListaCircuitos(); // tag dos avisadores depende do nome do circuito
        });
      });
      listaEl.querySelectorAll("select[data-c='origem-select']").forEach((sel) => sel.addEventListener("change", () => {
        const chave = isNaN(Number(sel.dataset.chave)) ? sel.dataset.chave : Number(sel.dataset.chave);
        const c = circuitos.find((x) => chaveCircuito(x) === chave);
        if (sel.value.startsWith("mc:")) {
          const idInterno = sel.value.slice(3);
          const mod = (diagrama.dispositivos_slc || []).find((d) => d.id_interno === idInterno);
          c.origem_dispositivo_id = idInterno;
          c.origem = mod ? mod.tag : c.origem;
        } else if (!sel.value.startsWith("legado:")) {
          c.origem_dispositivo_id = null;
          c.origem = sel.value;
        }
        desenharListaCircuitos();
      }));
      listaEl.querySelectorAll("[data-c-zona]").forEach((cb) => cb.addEventListener("change", () => {
        const chave = isNaN(Number(cb.dataset.cZona)) ? cb.dataset.cZona : Number(cb.dataset.cZona);
        const c = circuitos.find((x) => chaveCircuito(x) === chave);
        const atuais = new Set(c.zonas_alarme || []);
        if (cb.checked) atuais.add(cb.value); else atuais.delete(cb.value);
        c.zonas_alarme = [...atuais];
      }));
      listaEl.querySelectorAll("select[data-c='area_codigo']").forEach((sel) => {
        const chave = isNaN(Number(sel.dataset.chave)) ? sel.dataset.chave : Number(sel.dataset.chave);
        const c = circuitos.find((x) => chaveCircuito(x) === chave);
        const anterior = c.area_codigo;
        sel.addEventListener("change", () => tratarAreaSelecionada(sel, diagrama, pid, (codigo) => {
          c.area_codigo = codigo;
          desenharListaCircuitos();
        }, anterior));
      });
      listaEl.querySelectorAll("[data-a]").forEach((inp) => {
        if (inp.dataset.a === "area_codigo") return;
        inp.addEventListener("input", () => {
          const chave = isNaN(Number(inp.dataset.chave)) ? inp.dataset.chave : Number(inp.dataset.chave);
          const c = circuitos.find((x) => chaveCircuito(x) === chave);
          const j = Number(inp.dataset.j);
          const campo = inp.dataset.a;
          const numericos = ["sequencia", "distancia_anterior_m", "corrente_alarme_a", "tensao_minima_dispositivo_v"];
          c.avisadores[j][campo] = numericos.includes(campo) ? (Util.paraNumero(inp.value) ?? 0) : inp.value;
          if (campo === "sequencia") desenharListaCircuitos(); // a tag calculada depende da sequência
        });
      });
      listaEl.querySelectorAll("select[data-a='area_codigo']").forEach((sel) => {
        const chave = isNaN(Number(sel.dataset.chave)) ? sel.dataset.chave : Number(sel.dataset.chave);
        const c = circuitos.find((x) => chaveCircuito(x) === chave);
        const j = Number(sel.dataset.j);
        const anterior = c.avisadores[j].area_codigo;
        sel.addEventListener("change", () => tratarAreaSelecionada(sel, diagrama, pid, (codigo) => {
          c.avisadores[j].area_codigo = codigo;
          desenharListaCircuitos();
        }, anterior));
      });
      listaEl.querySelectorAll("[data-remover-avisador]").forEach((b) => b.addEventListener("click", () => {
        const chave = isNaN(Number(b.dataset.removerAvisador)) ? b.dataset.removerAvisador : Number(b.dataset.removerAvisador);
        const c = circuitos.find((x) => chaveCircuito(x) === chave);
        c.avisadores.splice(Number(b.dataset.j), 1);
        desenharListaCircuitos();
      }));
      listaEl.querySelectorAll("#btn-add-avisador").forEach((b) => b.addEventListener("click", () => {
        const chave = isNaN(Number(b.dataset.chave)) ? b.dataset.chave : Number(b.dataset.chave);
        const c = circuitos.find((x) => chaveCircuito(x) === chave);
        const proximaSeq = (c.avisadores.reduce((max, a) => Math.max(max, a.sequencia), 0) || 0) + 1;
        c.avisadores.push({ sequencia: proximaSeq, tag: "", area_codigo: (diagrama.areas || [])[0]?.codigo || "",
                            modelo: "P2RL", distancia_anterior_m: 0, corrente_alarme_a: 0, tensao_minima_dispositivo_v: 16.0 });
        desenharListaCircuitos();
      }));
      listaEl.querySelectorAll("#btn-salvar-avisadores").forEach((b) => b.addEventListener("click", async () => {
        const chave = isNaN(Number(b.dataset.chave)) ? b.dataset.chave : Number(b.dataset.chave);
        const c = circuitos.find((x) => chaveCircuito(x) === chave);
        try {
          const salvos = await Api.substituirAvisadoresSdaiCircuitos(pid, diagrama.id, c.id, c.avisadores.map((a) => ({
            sequencia: a.sequencia, tag: a.tag || "", area_codigo: a.area_codigo || "", modelo: a.modelo || "P2RL",
            distancia_anterior_m: a.distancia_anterior_m || 0, corrente_alarme_a: a.corrente_alarme_a || 0,
            tensao_minima_dispositivo_v: a.tensao_minima_dispositivo_v || 16.0,
          })));
          c.avisadores = salvos.map((a) => ({ ...a }));
          Util.toast("Avisadores salvos.", "ok");
          desenharListaCircuitos();
        } catch (err) { Util.erro(err); }
      }));
    }

    async function salvarCircuitos() {
      const nomeAberto = circuitos.find((c) => chaveCircuito(c) === circuitoAberto)?.nome_circuito ?? null;
      try {
        const salvos = await Api.substituirCircuitosSdaiCircuitos(pid, diagrama.id, circuitos.map((c) => ({
          nome_circuito: c.nome_circuito, origem: c.origem || "", origem_dispositivo_id: c.origem_dispositivo_id || null,
          area_codigo: c.area_codigo || "", elr: c.elr || "",
          classe: c.classe || "B", secao_mm2: c.secao_mm2 || 1.5, tensao_nominal_v: c.tensao_nominal_v || 24.0,
          queda_admissivel_pct: c.queda_admissivel_pct || 10.0, corrente_max_central_a: c.corrente_max_central_a,
          resistencia_max_central_ohm: c.resistencia_max_central_ohm,
          funcao: c.funcao || "", zonas_alarme: c.zonas_alarme || [],
        })));
        // Um circuito recém-criado volta sem avisadores (o endpoint de circuitos não
        // grava essa lista aninhada — isso é feito à parte por /avisadores). Preserva
        // os avisadores já digitados localmente, casando por nome_circuito, para não
        // perder o que o usuário acabou de preencher antes do primeiro salvamento.
        diagrama.circuitos = salvos.map((sc) => {
          if (sc.avisadores && sc.avisadores.length) return sc;
          const local = circuitos.find((c) => c.nome_circuito === sc.nome_circuito);
          return { ...sc, avisadores: local ? local.avisadores : [] };
        });
        circuitos = diagrama.circuitos.map((c) => ({ ...c, avisadores: (c.avisadores || []).map((a) => ({ ...a })) }));
        if (nomeAberto !== null) {
          const reaberto = circuitos.find((c) => c.nome_circuito === nomeAberto);
          circuitoAberto = reaberto ? chaveCircuito(reaberto) : null;
        }
        Util.toast("Circuitos salvos.", "ok");
        desenhar();
      } catch (err) { Util.erro(err); }
    }

    async function calcular() {
      const resEl = el.querySelector("#resultado-nac");
      resEl.innerHTML = '<div class="vazio">Calculando…</div>';
      try {
        const resultados = await Api.calcularNacSdaiCircuitos(pid, diagrama.id);
        if (!resultados.length) { resEl.innerHTML = '<div class="vazio">Nenhum circuito com avisadores para calcular — salve antes de calcular.</div>'; return; }
        resEl.innerHTML = resultados.map((r) => `
          <div class="card" style="margin-bottom:14px">
            <h3 style="margin-top:0">${Util.esc(r.nome_circuito)}</h3>
            <div class="kpi-row">
              <div class="kpi"><div class="rotulo">Queda total</div><div class="valor">${Util.fmt(r.resultado.queda_total_v, 3)} V</div><div>${Util.fmt(r.resultado.queda_total_pct, 2)} % ${badgeAtende(r.resultado.atende_queda_memorial)}</div></div>
              <div class="kpi"><div class="rotulo">Tensão mínima (NFPA 72)</div><div class="valor">${Util.fmt(r.resultado.tensao_remanescente_minima_v, 3)} V</div><div>${Util.esc(r.resultado.dispositivo_tensao_critica || "-")} ${badgeAtende(r.resultado.atende_tensao_nfpa)}</div></div>
              <div class="kpi"><div class="rotulo">Corrente total</div><div class="valor">${Util.fmt(r.resultado.corrente_total_a, 3)} A</div>${r.resultado.atende_corrente_central !== null ? `<div>limite da central ${badgeAtende(r.resultado.atende_corrente_central)}</div>` : ""}</div>
              <div class="kpi"><div class="rotulo">Resistência total</div><div class="valor">${Util.fmt(r.resultado.resistencia_total_ohm, 3)} Ω</div>${r.resultado.atende_resistencia_central !== null ? `<div>limite da central ${badgeAtende(r.resultado.atende_resistencia_central)}</div>` : ""}</div>
            </div>
            <h4 style="margin-top:14px">Memória de cálculo</h4>
            ${memoriaHtml(r.memoria)}
          </div>
        `).join("");
      } catch (err) { Util.erro(err); resEl.innerHTML = ""; }
    }

    desenhar();
  }

  // ---------------- Aba: Causa e Efeito ----------------

  async function renderAbaCausaEfeito(el, diagrama) {
    const pid = State.getProjetoAtivo().id;
    el.innerHTML = '<div class="vazio">Carregando…</div>';
    let saidasModulo = (diagrama.saidas_modulo || []).map((sm) => ({ ...sm, zonas_alarme: [...(sm.zonas_alarme || [])] }));
    let ce;
    try {
      ce = await Api.obterCausaEfeitoSdaiCircuitos(pid, diagrama.id);
    } catch (err) {
      el.innerHTML = `<div class="alerta-box">${Util.esc(err.message || String(err))}</div>`;
      return;
    }

    function dispositivosMrMc() { return (diagrama.dispositivos_slc || []).filter((d) => d.tipo === "MR" || d.tipo === "MC"); }

    function desenhar() {
      el.innerHTML = `
        <div class="info-box">Matriz calculada a partir dos locais/zonas, do laço SLC (evento de cada MM) e dos circuitos NAC/saídas de módulo (função + zonas de alarme) — não é mais digitada célula a célula. Ajuste as regras função→evento ou force uma célula manualmente quando o automático não bastar.</div>
        <h3>Saídas de módulo ${botaoAjuda("ajuda-saidas-modulo", "MR/MC usado como saída própria da matriz, além de (ou em vez de) ser origem de um circuito NAC.")}</h3>
        <div id="saidas-modulo"></div>
        <h3 style="margin-top:20px">Matriz de causa e efeito</h3>
        <div id="matriz-ce"></div>
        <h3 style="margin-top:20px">Regras função → evento ${botaoAjuda("ajuda-regras-ce", TEXTO_AJUDA_REGRAS_CE)}</h3>
        <div id="regras-ce"></div>
      `;
      desenharSaidasModulo();
      desenharMatriz();
      desenharRegras();
    }

    function desenharSaidasModulo() {
      const wrap = el.querySelector("#saidas-modulo");
      const devices = dispositivosMrMc();
      wrap.innerHTML = `
        ${saidasModulo.length ? `<div class="wrap-table compacta"><table class="grid">
          <thead><tr><th>Dispositivo (MR/MC)</th><th>Função</th><th>Zonas de alarme</th><th class="acoes-col">Ações</th></tr></thead>
          <tbody>${saidasModulo.map((sm, i) => `
            <tr>
              <td><select data-sm="dispositivo_id" data-i="${i}">${devices.map((d) =>
                `<option value="${d.id_interno}" ${d.id_interno === sm.dispositivo_id ? "selected" : ""}>${Util.esc(d.tag)} — ${Util.esc(d.modelo || d.tipo)}</option>`).join("")}</select></td>
              <td><select data-sm="funcao" data-i="${i}">
                    <option value="">— nenhuma —</option>
                    ${FUNCOES_MODULO.map((f) => `<option value="${f}" ${sm.funcao === f ? "selected" : ""}>${f}</option>`).join("")}
                  </select></td>
              <td><div class="checks" style="flex-wrap:wrap">${(diagrama.zonas_alarme || []).length
                ? diagrama.zonas_alarme.map((z) => `<label><input type="checkbox" data-sm-zona="${i}" value="${Util.esc(z.codigo)}" ${(sm.zonas_alarme || []).includes(z.codigo) ? "checked" : ""}> ${Util.esc(z.codigo)}</label>`).join("")
                : '<small class="ajuda">Nenhuma zona cadastrada.</small>'}</div></td>
              <td class="acoes-col"><button type="button" class="link perigo" data-remover-sm="${i}">remover</button></td>
            </tr>
          `).join("")}</tbody>
        </table></div>` : '<div class="vazio">Nenhuma saída de módulo cadastrada.</div>'}
        <button type="button" class="btn secundario pequeno" id="btn-add-sm" style="margin-top:8px" ${devices.length ? "" : "disabled title='Nenhum MR/MC no laço'"}>+ Adicionar saída de módulo</button>
        <div class="modal-footer" style="justify-content:flex-start;padding-left:0;margin-top:10px">
          <button type="button" class="btn secundario pequeno" id="btn-salvar-sm">Salvar saídas de módulo</button>
        </div>
      `;
      const btnAdd = wrap.querySelector("#btn-add-sm");
      if (btnAdd) btnAdd.addEventListener("click", () => {
        saidasModulo.push({ dispositivo_id: devices[0].id_interno, funcao: "", zonas_alarme: [] });
        desenharSaidasModulo();
      });
      wrap.querySelectorAll("[data-remover-sm]").forEach((b) => b.addEventListener("click", () => {
        saidasModulo.splice(Number(b.dataset.removerSm), 1);
        desenharSaidasModulo();
      }));
      wrap.querySelectorAll("select[data-sm='dispositivo_id']").forEach((sel) => sel.addEventListener("change", () => {
        saidasModulo[Number(sel.dataset.i)].dispositivo_id = sel.value;
      }));
      wrap.querySelectorAll("select[data-sm='funcao']").forEach((sel) => sel.addEventListener("change", () => {
        saidasModulo[Number(sel.dataset.i)].funcao = sel.value;
      }));
      wrap.querySelectorAll("[data-sm-zona]").forEach((cb) => cb.addEventListener("change", () => {
        const sm = saidasModulo[Number(cb.dataset.smZona)];
        const atuais = new Set(sm.zonas_alarme || []);
        if (cb.checked) atuais.add(cb.value); else atuais.delete(cb.value);
        sm.zonas_alarme = [...atuais];
      }));
      wrap.querySelector("#btn-salvar-sm").addEventListener("click", async () => {
        try {
          const salvos = await Api.substituirSaidasModuloSdaiCircuitos(pid, diagrama.id, saidasModulo.map((sm) => ({
            dispositivo_id: sm.dispositivo_id, funcao: sm.funcao || "", zonas_alarme: sm.zonas_alarme || [],
          })));
          diagrama.saidas_modulo = salvos;
          saidasModulo = salvos.map((sm) => ({ ...sm, zonas_alarme: [...(sm.zonas_alarme || [])] }));
          Util.toast("Saídas de módulo salvas.", "ok");
          desenharSaidasModulo();
          ce = await Api.obterCausaEfeitoSdaiCircuitos(pid, diagrama.id);
          desenharMatriz();
        } catch (err) { Util.erro(err); }
      });
    }

    function desenharMatriz() {
      const wrap = el.querySelector("#matriz-ce");
      if (!ce.entradas.length || !ce.saidas.length) {
        wrap.innerHTML = '<div class="vazio">Sem entradas e/ou saídas ainda — cadastre locais com detecção/MM com evento e circuitos/saídas de módulo com função.</div>';
        return;
      }
      wrap.innerHTML = `
        <div class="wrap-table compacta"><table class="grid">
          <thead><tr>
            <th style="min-width:220px">Entrada \\ Saída</th>
            ${ce.saidas.map((s) => `<th title="${Util.esc(s.funcao)}${s.zonas_alarme ? " — zonas " + s.zonas_alarme.join(", ") : " — vale pra qualquer zona"}">${Util.esc(s.rotulo)}</th>`).join("")}
          </tr></thead>
          <tbody>${ce.entradas.map((ent, i) => `
            <tr>
              <td>${Util.esc(ent.rotulo)}<br><small class="ajuda">${Util.esc(ent.evento)}${ent.zona_alarme ? " — zona " + Util.esc(ent.zona_alarme) : ""}</small></td>
              ${ce.saidas.map((sai, j) => {
                const m = ce.marcas[`${i},${j}`];
                let texto = "", classe = "";
                if (m && m.manual) { classe = "cel-ce-manual"; texto = m.valor ? "X*" : "·"; }
                else if (m && m.valor) { texto = "X"; }
                return `<td class="${classe}" style="text-align:center;cursor:pointer" title="Clique pra ajustar manualmente" data-ce-cel="${i},${j}">${texto}</td>`;
              }).join("")}
            </tr>
          `).join("")}</tbody>
        </table></div>
        <small class="ajuda">X = automático (regra função↔evento, zona de alarme compatível); X* = forçado manualmente; clique numa célula pra forçar, clique de novo pra remover o ajuste e voltar ao automático.</small>
      `;
      wrap.querySelectorAll("[data-ce-cel]").forEach((td) => td.addEventListener("click", async () => {
        const [i, j] = td.dataset.ceCel.split(",").map(Number);
        const atual = ce.marcas[`${i},${j}`];
        const valor = !atual ? true : (!atual.manual ? false : null);
        try {
          ce = await Api.ajustarManualCausaEfeitoSdaiCircuitos(pid, diagrama.id, ce.entradas[i].chave, ce.saidas[j].chave, valor);
          desenharMatriz();
        } catch (err) { Util.erro(err); }
      }));
    }

    function desenharRegras() {
      const wrap = el.querySelector("#regras-ce");
      const funcoes = Object.keys(ce.regras);
      wrap.innerHTML = `
        <div class="wrap-table compacta"><table class="grid">
          <thead><tr><th>Função</th>${EVENTOS_MM.map((ev) => `<th>${Util.esc(ev)}</th>`).join("")}</tr></thead>
          <tbody>${funcoes.map((f) => `
            <tr><td>${Util.esc(f)}</td>${EVENTOS_MM.map((ev) =>
              `<td style="text-align:center"><input type="checkbox" data-regra="${Util.esc(f)}|${Util.esc(ev)}" ${(ce.regras[f] || []).includes(ev) ? "checked" : ""}></td>`).join("")}</tr>
          `).join("")}</tbody>
        </table></div>
        <div class="modal-footer" style="justify-content:flex-start;padding-left:0;margin-top:10px">
          <button type="button" class="btn secundario pequeno" id="btn-salvar-regras">Salvar regras</button>
        </div>
      `;
      wrap.querySelector("#btn-salvar-regras").addEventListener("click", async () => {
        const regras = {};
        wrap.querySelectorAll("[data-regra]").forEach((cb) => {
          const [f, ev] = cb.dataset.regra.split("|");
          (regras[f] = regras[f] || []);
          if (cb.checked) regras[f].push(ev);
        });
        try {
          ce = await Api.salvarRegrasCausaEfeitoSdaiCircuitos(pid, diagrama.id, regras);
          Util.toast("Regras salvas.", "ok");
          desenharMatriz();
          desenharRegras();
        } catch (err) { Util.erro(err); }
      });
    }

    desenhar();
  }

  // ---------------- Aba: Planilha / Diagrama ----------------

  async function renderAbaPlanilha(el, diagrama) {
    const pid = State.getProjetoAtivo().id;
    el.innerHTML = `
      <div class="form-grid">
        <div class="campo span2">
          <label>Importar planilha (.xlsx)</label>
          <input type="file" id="arquivo-planilha" accept=".xlsx">
          <small class="ajuda">Substitui locais, dispositivos do laço, circuitos e avisadores deste diagrama pelo conteúdo da planilha (distância e corrente entram zeradas — ajuste depois nas abas Laços SLC/Circuitos NAC).</small>
        </div>
      </div>
      <div class="toolbar">
        <button type="button" class="btn secundario" id="btn-importar">Importar</button>
        <a class="btn secundario" href="${Api.urlExportarPlanilhaSdaiCircuitos(pid, diagrama.id)}">Exportar planilha (.xlsx)</a>
        <div class="spacer"></div>
        <button type="button" class="btn secundario" id="btn-previa">Prévia do diagrama</button>
      </div>
      <div id="resultado-planilha"></div>
      <h3 style="margin-top:18px">Diagrama trifilar</h3>
      <div id="previa-diagrama" class="vazio">Clique em "Prévia do diagrama" para conferir erros/avisos antes de gerar.</div>
      <div class="toolbar">
        <button type="button" class="btn" id="btn-gerar-dxf" disabled title="Rode a prévia primeiro">Gerar diagrama (.dxf)</button>
        <button type="button" class="btn secundario" id="btn-gerar-pdf" disabled title="Rode a prévia primeiro">Gerar diagrama (.pdf)</button>
      </div>
    `;

    const nomeBase = `${(diagrama.documento || "diagrama_sdai").replace(/[\\/:*?"<>|]+/g, "_")}`;
    let semBloqueio = false;

    el.querySelector("#btn-importar").addEventListener("click", async () => {
      const input = el.querySelector("#arquivo-planilha");
      const resEl = el.querySelector("#resultado-planilha");
      if (!input.files.length) { Util.toast("Escolha um arquivo .xlsx.", "erro"); return; }
      const form = new FormData();
      form.append("arquivo", input.files[0]);
      try {
        const r = await Api.importarPlanilhaSdaiCircuitos(pid, diagrama.id, form);
        if (r.erros.length) {
          resEl.innerHTML = `<div class="alerta-box"><strong>Erros na planilha:</strong><ul>${r.erros.map((e) => `<li>${Util.esc(e)}</li>`).join("")}</ul></div>`;
          return;
        }
        resEl.innerHTML = `
          <div class="info-box">Importado: ${r.num_areas} local(is), ${r.num_dispositivos_slc} dispositivo(s) no laço, ${r.num_circuitos} circuito(s), ${r.num_avisadores} avisador(es).</div>
          ${r.avisos.length ? `<div class="aviso-box"><strong>Avisos:</strong><ul>${r.avisos.map((a) => `<li>${Util.esc(a)}</li>`).join("")}</ul></div>` : ""}
        `;
        Util.toast("Planilha importada — abra as outras abas para ver os dados.", "ok");
      } catch (err) { Util.erro(err); }
    });

    async function rodarPrevia() {
      const previaEl = el.querySelector("#previa-diagrama");
      previaEl.innerHTML = '<div class="vazio">Calculando prévia…</div>';
      try {
        const previa = await Api.previaDiagramaSdaiCircuitos(pid, diagrama.id);
        semBloqueio = previa.erros.length === 0;
        previaEl.innerHTML = `
          ${previa.erros.length ? `<div class="alerta-box"><strong>Erros que impedem a geração:</strong><ul>${previa.erros.map((e) => `<li>${Util.esc(e)}</li>`).join("")}</ul></div>` : '<div class="info-box">Sem erros — pode gerar o diagrama.</div>'}
          ${previa.avisos.length ? `<div class="aviso-box"><strong>Avisos:</strong><ul>${previa.avisos.map((a) => `<li>${Util.esc(a)}</li>`).join("")}</ul></div>` : ""}
        `;
        el.querySelector("#btn-gerar-dxf").disabled = !semBloqueio;
        el.querySelector("#btn-gerar-pdf").disabled = !semBloqueio;
        el.querySelector("#btn-gerar-dxf").title = semBloqueio ? "" : "Resolva os erros acima";
        el.querySelector("#btn-gerar-pdf").title = semBloqueio ? "" : "Resolva os erros acima";
      } catch (err) { Util.erro(err); }
    }
    el.querySelector("#btn-previa").addEventListener("click", rodarPrevia);

    el.querySelector("#btn-gerar-dxf").addEventListener("click", async (ev) => {
      const btn = ev.currentTarget;
      btn.disabled = true;
      try {
        await Api.gerarDiagramaDxfSdaiCircuitos(pid, diagrama.id, `${nomeBase}.dxf`);
        Util.toast("Diagrama gerado — verifique o download do navegador.", "ok");
      } catch (err) { Util.erro(err); } finally { btn.disabled = !semBloqueio; }
    });
    el.querySelector("#btn-gerar-pdf").addEventListener("click", async (ev) => {
      const btn = ev.currentTarget;
      btn.disabled = true;
      try {
        await Api.gerarDiagramaPdfSdaiCircuitos(pid, diagrama.id, `${nomeBase}.pdf`);
        Util.toast("PDF gerado — verifique o download do navegador.", "ok");
      } catch (err) { Util.erro(err); } finally { btn.disabled = !semBloqueio; }
    });
  }

  return { render };
})();
