# Calc 54 – Módulo de diagrama trifilar de SDAI

Contexto para o Claude Code. Este pacote (`sdai_diagrama/`) gera automaticamente o conjunto de folhas A3 do
diagrama trifilar (de interligação) de um Sistema de Detecção e Alarme de Incêndio a partir de uma planilha
Excel, em DXF (AutoCAD) e PDF. Será incorporado ao programa **Calc 54** (Python, uso offline).
Responsável: Rafael Castro (PREVENT Engenharia). Idioma do projeto, da interface e dos desenhos: **português (BR)**.

---

## 1. Objetivo e público
- O eletricista instalador deve conseguir ligar cada cabo olhando só o diagrama: de onde sai, por onde passa,
  onde termina, **qual borne** recebe cada condutor e **quais chaves/jumpers** configurar.
- Entrada: tecnologia da central + locais/zonas + dispositivos (tipo, endereço, posição no cabo, local) +
  circuitos NAC. Causa e efeito é calculada a partir disso (§4), não digitada. Saída: DXF + PDF no padrão de
  folha PREVENT.

## 2. Decisões já tomadas (não mudar sem pedir)
| Tema | Decisão |
| --- | --- |
| Formato | **Sempre A3** (420 x 297 mm), com capa, índice, simbologia e notas, central, laços SLC, NAC/24 Vcc, lista de endereços e **matriz de causa e efeito no fim** |
| Carimbo | Formato PREVENT **PE-E-006 R2 (A3)**, blocos originais importados de `carimbo_prevent.dxf` (o DXF está em **cm**; inserir com escala 10) |
| Linguagem / entrega | Python; gera **DXF** (ezdxf). DWG: salvar no AutoCAD ou converter com ODA File Converter |
| Representação | Híbrida: símbolo + **nome real de cada borne** + chaves de endereço; detalhes conforme manuais |
| Estilo de desenho | Conforme diagramas de referência PREVENT **DE-EI-0005-20-0008-002 R2** e **DR-EI-0013-24-0001-002 R1** (ver §6) |
| Símbolos | Devem seguir **ABNT NBR 17240:2010, Anexo A (normativo) – Tabela de símbolos**. PENDENTE: falta a imagem do Anexo A (ver §11) |
| Qualidade gráfica | **Nunca** texto sobreposto, linha cortando texto ou conteúdo fora da área útil. Rodar o verificador sempre (§8) |
| Fase 1 | Perfil NOTIFIER **NFS-320** completo. Depois: NFS2-640, NFS2-3030, N16 (INSPIRE), Simplex 4007ES/4010ES/4100ES |
| Tag do dispositivo | **`L{laço}{TIPO}{endereço-3-dígitos}`** (ex. `L1DT059`) — nunca o padrão `9X999_9` do memorial PREVENT (decisão do Rafael). Isolador: `L{laço}ISOnn`; avisador: `{circuito}AVnn` |
| Endereço | **Automático**, pela posição na lista (coluna Sequência), separado por laço — nunca pelo que está digitado. Ver §4 |
| "Local" | O que era "Área" virou **"Local"** em toda a planilha/tela/desenho (não é mais um rótulo genérico de agrupamento só — tem pavimento, área, zona de detecção e de alarme). Ver §4 |
| Equipamento conectado | TAG (texto livre, até 12 car.) + Descrição (até 30) por dispositivo MM/MC/MR, **opcional** — sem erro/aviso se vazio. Ver §4 e §6.2 |
| Chaves DEZ/UNI | Não são mais desenhadas em cada dispositivo — ficam só na lista de endereços e na legenda de simbologia |
| Causa e efeito | **Calculada** a partir dos dados (zona de detecção/zona de alarme/evento/função) — não é mais uma aba digitada célula a célula. Ajuste manual permitido, marcado `X*` no desenho. Ver §4 |

## 3. Estrutura do código
```
sdai_diagrama/
  __init__.py        gerar_projeto(planilha, pasta, nome=None, pdf=True, log=print) -> dict
  __main__.py        CLI: python -m sdai_diagrama [modelo arq.xlsx [--vazio] | gerar arq.xlsx pasta [--sem-pdf]]
  janela.py          janela Tkinter (criar modelo, escolher planilha/pasta, gerar, log)
  dados.py           leitura do .xlsx (openpyxl) e validação -> (erros, avisos)
  modelo.py          cria a planilha de entrada modelo (com o exemplo da casa de bombas)
  catalogo.py        TIPOS, BORNES_TXT, CAMPO_BORNES, PERFIS (bornes da central), endereco(), chaves()
  desenho.py         camadas/estilos e primitivas: dispositivos, faixa(), continuacao(), id_cabo(), elr_fim()...
  gerador.py         classe Gerador: planejamento/paginação e desenho de cada folha + carimbo
  plot.py            exportar_pdf(): PDF pela tabela de plotagem PREVENT
  verifica.py        verificar(doc): sobreposição, linha cortando texto, fora da área útil
  carimbo_prevent.dxf  formato A3 PREVENT (blocos "FORMATO A3 DIAG - PE-E-005", "REVISÕES MANABI")
```
Retorno de `gerar_projeto`: `{"dxf", "pdf", "erros", "avisos", "problemas", "folhas"}`. Com erros, nada é gerado.
Dependências: `ezdxf>=1.4`, `matplotlib>=3.8`, `openpyxl>=3.1`.

## 4. Planilha de entrada (abas)
| Aba | Colunas |
| --- | --- |
| Projeto | Chave, Campo, Valor. Chaves: tecnologia, **tag_painel** (identifica a central no desenho, ex. "CAI-01"; sem espaços, até 12 caracteres), cliente, obra_1..3, titulo1, titulo2, documento, num_tipo, num_discip, num_projeto, num_seq, rev, projetista, escala |
| Revisoes | Rev, T.E., Descrição, Des., Proj., Ver., Apr., Data (máx. 5 no carimbo) |
| **Locais** | Código, Linha 1, Linha 2 (rótulo em 2 linhas, ex. "ÁREA A" / "CASA DE BOMBAS"), **Pavimento**, **Área (m²)**, **Maior dimensão (m)**, **Zona de detecção**, **Zona de alarme** — era a aba "Areas"; "Área" virou "Local" em toda parte (planilha/tela/desenho) |
| **ZonasAlarme** | Código (ex. "ZA01"), Descrição — toda zona de alarme usada em Locais precisa estar cadastrada aqui. Uma zona de alarme pode atender várias zonas de detecção/locais |
| SLC | Laço, Sequência no cabo, Tipo (DF, DT, AM, MM, MC, MR, ISO), Endereço (nº), Tag, **Local**, Modelo, **Equipamento conectado - TAG**, **Equipamento conectado - Descrição**, Endereço fixado? (SIM/vazio), **Evento (MM)** |
| Circuitos | Circuito, Origem (NAC1..NAC4 da central **ou** tag do MC), **Local**, ELR (vazio = padrão), **Função** (Evacuação/Alerta/Abandono de supressão), **Zonas de alarme** (códigos separados por vírgula) |
| Avisadores | Circuito, Sequência, Tag, **Local**, Modelo |
| **SaidasModulo** | Tag (MR/MC do laço), Função (Desligar HVAC/Fechar damper/Liberar portas/Liberar agente/Parar elevador/Partir bomba/Outra), Zonas de alarme (vírgula) — usa um MR/MC como saída própria da matriz, além de (ou em vez de) ele ser origem de um circuito NAC |
| **RegrasCausaEfeito** | Função, e uma coluna por evento possível — "X" = este evento aciona esta função. Vem preenchida com uma sugestão inicial (`catalogo.REGRAS_CAUSA_EFEITO_PADRAO`), editável |
| **CausaEfeitoManual** | Entrada (`zona:CÓDIGO` ou `mm:TAG`), Saída (`nac:CIRCUITO`, `mod:TAG` ou `rele:ALARM/TROUBLE/SUPERVISORY`), Valor (SIM/NAO) — força ou impede uma célula específica da matriz por cima do automático |

A antiga aba **CausaEfeito** (digitada célula a célula) não existe mais — ver "Causa e efeito calculada" abaixo.

**Endereço e tag automáticos** (`catalogo.atribuir_enderecos_e_tags` / `atribuir_tags_avisadores`, chamadas de
dentro de `dados.validar`): calculados pela posição física no cabo (coluna Sequência), nunca pelo que está
digitado nas colunas Endereço/Tag. Detectores (DF, DT) e módulos (AM, MM, MC, MR) têm faixas de numeração
**independentes** (1º detector = 001, 2º = 002...; 1º módulo = 001, 2º = 002..., não importa o tipo); ISO não
consome número de detector/módulo (tem só uma tag própria, contada à parte por laço: L{laço}ISOnn). Tag do
dispositivo: `L{laço}{TIPO}{endereço-3-dígitos}` (ex. `L1DT059`); tag do avisador: `{circuito}AVnn` (ex. `NAC1AV01`).
O que estiver digitado em Endereço/Tag na planilha é só informativo: se diferir do calculado, vira aviso (não
erro) e o calculado prevalece. Exceção: linha com **Endereço fixado? = SIM** mantém o número digitado (serve
para ampliar um sistema já instalado sem renumerar o que já existe); as demais linhas automáticas pulam esse
número ao contar. Validação de faixa (1 a 159) e de repetição roda só nas linhas fixadas. Se a tag ficar mais
longa que 7 caracteres (laço de 2 dígitos ou mais), o texto dentro do círculo do detector encolhe
proporcionalmente (`desenho.altura_tag`), nunca abaixo de 1,4 mm.

**Equipamento conectado** (TAG + Descrição, colunas da aba SLC): opcional, só para MM/MC/MR — o diagrama é
gerado vazio sem erro nem aviso quando em branco. TAG é texto livre (ex. "FS-01", "PSH-1203"), até 12
caracteres; Descrição, até 30. Um MC que já é origem de um circuito NAC (aba Circuitos) e tem TAG/Descrição
preenchidas ganha só um rótulo de texto junto ao módulo (a ligação do circuito já está desenhada pela fiação
do NAC) — nos demais casos (MM sempre; MC sem circuito; MR sempre) desenha o símbolo de equipamento conectado
(contato NA + ELR do MM; carga genérica em T6/T7 do MC; relé reversível Form-C do MR). Ver §6.2.

**Local, zona de detecção, zona de alarme** (`dados._validar_locais_e_zonas`, `normas.py` pros limites e a
fonte de cada um — memorial descritivo SDAI PREVENT / NBR 17240 [VERIFICAR NBR 17240:2024] / NFPA 72,
prevalece o mais restritivo):
- **Isolador** (ERRO se faltar): um ISO antes do 1º dispositivo do laço, um ISO em cada troca de local (o
  próprio ISO que abre o novo local também fecha o anterior) e um ISO depois do último dispositivo, antes do
  retorno à central. Como este pacote desenha todo laço em classe A (§6.2), vale também "isolador em cada
  transição de zona de detecção" — os dispositivos de uma mesma zona precisam ficar contíguos no cabo.
- **Zona de detecção** (ERRO ao exceder; AVISO se faltar dado pra conferir): soma das áreas dos locais da
  zona ≤ 1.600 m²; maior dimensão de qualquer local da zona ≤ 100 m; um único pavimento; ≤ 20 dispositivos de
  detecção (DF + DT + AM, somados entre os locais da zona — MM/MC/MR/ISO não contam).
- **Zona de alarme**: uma zona de detecção fica contida numa única zona de alarme (ERRO se os locais da zona
  apontarem zonas de alarme diferentes); uma zona de alarme pode atender várias zonas de detecção/locais.
- **Zona exclusiva** (AVISO, nunca ERRO): heurístico por palavra-chave (`normas.PALAVRAS_ZONA_EXCLUSIVA`) na
  Descrição do equipamento conectado e no rótulo do local — avisa quando uma zona mistura detecção de uso
  exclusivo (chave de fluxo/VGA, válvula de dilúvio/pressostato, detector de duto, caixa de escada, área com
  supressão) com outros dispositivos. Falso positivo/negativo possível — é só um alerta pra conferir na mão.

**Causa e efeito calculada** (`dados.calcular_causa_efeito`, item 8 — substitui a antiga aba manual):
- **Entradas**: uma linha por **zona de detecção** que tenha DF/DT/AM (agrupa todos os detectores/acionadores
  da zona, evento fixo "Alarme") + uma linha por **dispositivo MM** (evento escolhido na coluna "Evento (MM)"
  da aba SLC: Alarme, Supervisão, Falha, Disparo (supressão) ou Pré-alarme; vazio = "Alarme"), rotulada com a
  tag do módulo + o equipamento conectado (TAG/Descrição), se houver.
- **Saídas**: uma coluna por **circuito NAC** com Função preenchida (Evacuação/Alerta/Abandono de supressão)
  + uma por linha da aba **SaidasModulo** (MR/MC usado como saída, com sua própria Função) + os **3 relés
  fixos da central** (ALARM/TROUBLE/SUPERVISORY — função não configurável, valem pra **qualquer** zona de
  alarme, não só uma, por serem supervisório/geral do prédio).
- Cada saída (menos os 3 relés fixos) tem uma lista de **zonas de alarme** que ela atende — não precisa ser
  só a zona do local onde o circuito está fisicamente instalado; uma saída de evacuação geral pode responder
  a várias zonas de alarme.
- **Regra** (aba RegrasCausaEfeito, editável, `catalogo.REGRAS_CAUSA_EFEITO_PADRAO` é só a sugestão inicial):
  mapeia função → quais eventos a acionam. Uma célula fica `X` quando o evento da entrada está entre os que
  acionam a função da saída **e** a zona de alarme da entrada está entre as da saída (relé fixo sempre bate).
  **[ATENÇÃO]** a sugestão padrão traz "Liberar agente ← Disparo (supressão)" exatamente como pedido, mas
  "Disparo (supressão)" é descrito como o evento de um MM que **confirma** que o agente já foi liberado (ex.
  pressostato) — usar isso como gatilho da própria liberação é circular à primeira vista; conferir se a
  intenção não era outro evento (ex. "Alarme" de um detector da sala de supressão).
- **Ajuste manual** (aba CausaEfeitoManual): força ou remove uma célula específica por cima do automático,
  sobrevive a uma nova geração. No desenho, `X` = automático, `X*` = ajuste manual (ver §6.2/§7).

Validações atuais: tecnologia cadastrada; tag do painel sem espaços e até 12 caracteres; laço existente;
endereço automático (ver acima) com limite por laço (159 detectores + 159 módulos); sequência única por laço;
local cadastrado; zona de alarme cadastrada (local e saídas); isolador/zona de detecção/zona de alarme (ver
acima); NAC da central existente e não repetido; origem de NAC de módulo deve ser MC do laço (aceita tanto a
tag calculada quanto a tag informada na planilha); saída de módulo só em MR/MC, com função selecionada; TAG/
Descrição do equipamento conectado dentro do limite de caracteres; circuito sem avisador (aviso).

## 5. Dados dos fabricantes (extraídos dos manuais — fonte da verdade dos bornes)
### 5.1 NOTIFIER NFS-320 (manual de instalação 52745PO:M2, 21/04/2015)
- 1 laço SLC; 159 detectores + 159 módulos por laço (FlashScan).
- **TB13**: SLC – saída **B+ / B-** (laço de saída), retorno **A+ / A-** (classe A / estilo 6). Sem derivação em T no SLC de 4 fios (fig. 3.18, pág. 39).
- **NACs**: TB9 = NAC#1, TB8 = NAC#2, TB7 = NAC#3, TB6 = NAC#4; bornes **A-, A+, B-, B+**; classe B (estilo Y) em B+/B-; **ELR 2,2 kΩ 1/2 W** (fornecido); NAC não usado: ELR em B+/B- (fig. 3.8/3.9, pág. 28). 1,5 A por NAC.
- **TB10**: 24V NONRESET (+ -) e 24V RESET (+ -), 1,25 A cada (fig. 3.6, pág. 26). RESET para detectores 4 fios (supervisionar com EOLR-1).
- **TB2 (CPS-24)**: saída auxiliar 24 Vcc. **TB10, TB2 e os 4 NACs: máx. 3,0 A em repouso e 6,0 A em alarme.**
- **TB4**: relé ALARM (C, NC, NO) e TROUBLE (C, NC, NO) – horizontal, nessa ordem. **TB5**: SUPERVISORY e SECURITY, de cima para baixo C, NC, NO. Form-C 2 A / 30 Vcc resistivo (fig. 3.11, pág. 29).
- **TB1 (CPS-24)**: CA fase, neutro, terra. **TB3 (CPS-24)**: bateria + / -.
- Chaves: **SW1–SW4 (placa)** = alarme backup NAC#1–#4 (não acionar se NAC for de descarga) (fig. 3.12, pág. 30); **SW1 (fonte)** = detecção de falha de aterramento; **JP1** = jumper falha de aterramento do SLC (posição: conferir no manual).
- Programação: VeriFire Tools (USB B J3 ou J1 NUP).

### 5.2 Dispositivos SLC Notifier (manual de fiação SLC 51253PO:U2, 13/02/2015)
| Dispositivo | Bornes | Observações |
| --- | --- | --- |
| FMM-1 (módulo monitor) | T1 SLC(-), T2 SLC(+); IDC classe B: **T7 (+), T6 (-)**; classe A: T8/T9 retorno | ELR 47 kΩ no fim do IDC (fig. 6.1/6.6, pág. 40/43) |
| FCM-1 (módulo de controle NAC) | T1 SLC(-), T2 SLC(+); **T10 24V(+), T11 24V(-)** não resetável; NAC Y/Z **T6 (+), T7 (-)**; Z: T9(+), T8(-) | ELR 47 kΩ; jumper **J1** (remover só na fiação alternativa sem relé, A.2.3) (fig. 7.1/7.2, pág. 47/48) |
| FRM-1 (módulo de relé) | T1 SLC(-), T2 SLC(+); contato 1: **T10 C, T9 NF, T8 NA**; contato 2: **T7 C, T6 NF, T5 NA** | 2 A @ 30 Vcc resistivo (fig. 8.1, pág. 53) |
| ISO-X (isolador) | **T1 entrada(-), T2 entrada(+), T3 saída(-), T4 saída(+)** | em série no laço (fig. 5.1, pág. 33) |
| NBG-12LX (acionador) | **borne 1 = SLC(-), borne 2 = SLC(+)** | entrada e saída nos mesmos bornes (fig. 11.1, pág. 67) |
| Base B210LP / B501 | bornes **+ e -** (entrada e saída no mesmo borne), RA opcional | fig. 10.1, pág. 58 |
| Endereço | chaves rotativas **DEZ (TENS) / UNI (ONES)**, fábrica 00, faixa 01–159; remover aba de separação se > 99 | fig. 6.5, pág. 42 |
| Supervisão 24 Vcc | NFS-320 aceita **código de tipo FlashScan com supervisão integrada** (A.2.1) → sem EOLR-1 | apêndice A, pág. 69 |

Formato de endereço Notifier: `LDnnn` (detector) / `LMnnn` (módulo), L = laço. Chaves: DEZ = nnn // 10, UNI = nnn % 10.
A conferir (não constam nos manuais recebidos): bornes do avisador P2RL; compatibilidade FSP-951 / FST-951R.

### 5.3 Outras centrais (manuais já recebidos; perfis a cadastrar em `catalogo.PERFIS`)
- NFS2-640 (52741PO:P2): 1 laço, expansível a 2 (SLC-2LS); 4 NACs; 159+159 por laço.
- NFS2-3030 (52544PO:N1): 1 a 10 laços (LCM/LEM), classe A, B ou X; 159+159 por laço.
- INSPIRE N16 (LS10239-000NF-E): N16e 1–3 laços, N16x até 10 (SLM-318, LS10243); 159+159 por laço; fonte PMB-AUX com 4 NACs; VESDA endereçável direto no SLC.
- Simplex 4007ES, 4010ES, 4100ES (manuais de instalação): IDNet, 250 pontos por canal; classe B aceita T-tap; sem ELR no IDNet; limite 40 Ω até 125 pontos, 20 Ω com 250 pontos.
Para cada perfil: ler o manual, extrair bornes de SLC (saída/retorno), NACs, auxiliar 24 V, relés, chaves/jumpers e formato de endereço; nunca inventar borne.

## 6. Padrão de desenho (estilo PREVENT)
### 6.1 Camadas (cor ACI, tipo de linha)
| Camada | Cor | Uso |
| --- | --- | --- |
| DIA_1 | 2 | contorno dos dispositivos, textos internos, VM/PT, bornes |
| DIA_TX | 2 | tags de identificação de cabo |
| DIA_TX1 | 3 | rótulos de local, origem/destino, números de continuação |
| DIA_AREA | 3, PHANTOM | contorno tracejado do local (nome da camada mantido — nunca renomear um layer DXF sem pedido, §12) |
| DIA_FIO-LI | 4 | condutores do laço SLC |
| DIA_FIO-NAC | 3 | condutores NAC |
| DIA_FIO-AL | 6 | alimentação 24 Vcc / CA |
| DIA_FIO-CP | 1 | ligação a equipamento de campo e contatos |
| DIA_RFL | 1 | elipse de identificação de cabo |
| DIA_CONT | 4 | círculo e colchete de continuação |
| DIA_TIT | 5 | títulos de seção (sublinhados) |
| TEXTO3 | 4 | notas |
| SDAI-TEXTO / SDAI-TABELA | 7 | textos gerais e tabelas |
Estilo de texto **FIRE** (romans.shx). Alturas: 1,6 mm (dispositivo), 2,0 mm (rótulos), 1,3 mm (bornes/chaves), títulos 3,0 mm.

### 6.2 Convenções gráficas (do DE-EI-0005)
- O par de condutores **passa por dentro de cada dispositivo**: o condutor + (VM, vermelho) desce em "V" até o borne +,
  o condutor − (PT, preto) sobe em "V" até o borne −, e seguem para o próximo. Afastamento ±9 mm do eixo; passo 27 mm.
- Detector: círculo r = 7 mm com os 4 bornes da base; tag e endereço dentro; chaves DEZ/UNI abaixo do condutor −.
- Acionador e módulos: caixa com borne SLC+ no topo e SLC− na base (nomes reais), bornes de campo no topo à direita,
  ligados a uma caixa de equipamento de campo acima (código, nota, descrição).
- Isolador: caixa em série, entrada T2/T1 à esquerda, saída T4/T3 à direita.
- **Identificação de cabo**: elipse vermelha sobre o par + linha de chamada com a tag (L1, L1r, NAC1, 24A...).
- **Continuação**: círculo numerado + colchete sobre o par; numeração única no documento (o mesmo número nas duas pontas).
  Ordem: saída do laço, trechos, retorno, NACs da central, 24 V dos módulos.
- **Local**: retângulo PHANTOM com rótulo em 2 linhas no canto superior esquerdo; textos de origem/destino abaixo dele (era chamado "Área" — ver §2/§4).
- Títulos de seção sublinhados (ex. "LAÇO SLC 1 - CLASSE A - TRECHO 1 DE 3").
- **Equipamento conectado** (desenhado só quando TAG ou Descrição estiverem preenchidas — ver §4): símbolos
  provisórios estilo IEC 60617, cada um numa função própria em `desenho.py` (`simbolo_contato_na`,
  `simbolo_carga_generica`, `rele_formc`/`simbolo_rele_equipamento`) — pra facilitar a troca pelos símbolos
  reais da NBR 17240 Anexo A quando a imagem do anexo chegar (§11, pendência 1). MM: contato NA em série no
  IDC + ELR no topo. MC: carga genérica em T6/T7 quando ele NÃO é origem de um circuito NAC modelado (se for,
  a fiação do próprio circuito já mostra a ligação — aqui entra só um rótulo de texto). MR: relé Form-C
  reversível, mesma convenção dos relés da central (TB4/TB5), em escala menor.
- **FMM-101** (`catalogo.MODELOS_FIO`, `desenho.d_caixa_fios`): não tem bornes físicos, tem 4 rabichos
  coloridos (manual SLC 51253PO fig. 6.3) — VM=vermelho/SLC+, PT=preto/SLC-, VI=violeta(ACI 6, magenta, não
  há violeta padrão)/IDC+, AM=amarelo/IDC-. Cada rabicho termina num rótulo com o nome do fio (a cor sozinha
  não basta — o PDF sai em preto e branco pela tabela de penas, §6.4). Dispara pelo campo Modelo = "FMM-101"
  (case-insensitive); qualquer outro MM (inclusive "FMM-1") continua no desenho por borne de sempre.
- **Matriz de causa e efeito**: célula `X` = automático (regra função↔evento + zona de alarme compatível);
  `X*` = ajuste manual (aba CausaEfeitoManual) — ver §4 "Causa e efeito calculada".
- **Central (folha própria)**: caixa da central com bornes na borda direita (quadradinho + nome do pino), saídas com
  elipse de cabo e continuação; NAC não usado = "Reserva: ELR entre B+ e B-"; relés TB4/TB5 **conforme croqui do
  Rafael**: contatos Form-C desenhados DENTRO da central, à esquerda da régua de bornes, comum com pivô, lâmina
  apoiada no NC ("fechado"), NO "aberto"; rótulos C/NC/NO junto aos bornes; nome do bloco e do relé à esquerda;
  linha separando TB4 de TB5; nota "Relés Form-C da placa / 2 A / 30 Vcc / contatos em repouso / reserva" no canto
  inferior esquerdo. Tabela "CHAVES E JUMPERS A CONFIGURAR NA CENTRAL" (SW ligada/desligada conforme NAC em uso).

### 6.3 Carimbo PREVENT (coordenadas do modelo em cm, multiplicar por 10)
- Moldura útil: x 25–413 mm, y 61–290 mm (o carimbo ocupa a faixa inferior inteira até y = 61).
- Campos: cliente (26,3; 5,1) MTEXT centrado; obra 3 linhas (29,262; 5,137 / 4,707 / 4,277); títulos 01–04
  (23,801; 3,432 / 2,642 / 1,798 / 1,038) – título 03 = título da folha, 04 = central; Nº PREVENT: tipo (36,27; 3,412),
  disciplina (36,87), projeto (38,497), sequencial (40,231), revisão (40,954); projetista (38,65; 2,214);
  escala (37,05; 1,14); folha "nn/NN" (38,9; 1,115); revisão (40,5; 1,117).
- Quadro de revisões: bloco "REVISÕES MANABI" em (154,333; 28,500) mm, atributos copiados das posições do INSERT original × 10.
- Resp. técnico e CREA já fazem parte do bloco (RAFAEL H M CASTRO, CREA 148.866/D).

### 6.4 Plotagem (tabela de penas do formato)
ACI → pena: 1→preto 0,13; 2→preto 0,18; 3→preto 0,25; 4→preto 0,35; 5→preto 0,50; 7→preto 0,18; 9→252 0,15;
10→vermelho 0,25; 42→44 0,20; 50→amarelo 0,20; 94→94 0,20; 130→magenta 0,18; 150→150 0,15; 160→azul 0,15;
250→preto 0,13; 251→251 0,15. (6 não consta: plotado magenta 0,18; 8: cinza 0,13.) Implementado em `plot.py`.

## 7. Regras de paginação
- Laço: dispositivos na ordem da coluna Sequência, agrupados por área consecutiva, **máx. 12 por faixa**, **2 faixas por folha**
  (eixos y = 226 e 124 mm). Área que não cabe continua na faixa seguinte com "(continuação)".
- NAC da central: máx. 11 avisadores por faixa; NAC de módulo: máx. 6 ao lado do FCM-1 e o restante em faixas seguintes.
  Até 3 blocos por folha (títulos em y = 276, 214, 152).
- Módulos de controle: 24 Vcc da central (TB10 NONRESET) ao primeiro FCM-1; derivação nos mesmos bornes T10/T11 para o próximo.
- Lista de endereços: 34 linhas por folha (dispositivos à esquerda, avisadores à direita).
- Matriz de causa e efeito: 20 entradas × 8 saídas por folha.
- Índice e "folha nn/NN" calculados no fim.

## 8. Verificação obrigatória
`verifica.verificar(doc)` mede cada texto (bbox real da fonte) e aponta: texto sobre texto (interseção > 0,2 mm),
segmento de linha entrando na caixa do texto (folga de 18 % da altura) e qualquer entidade fora da área útil
(x 25,5–412,5; y 61,5–289,5). Ignora o formato e o quadro de revisões. **Meta: 0 problemas.** Ao mudar o layout,
rodar o exemplo e o caso grande e conferir também o PDF visualmente.

## 9. Testes de referência
- `python -m sdai_diagrama modelo teste/entrada_exemplo.xlsx` e `python -m sdai_diagrama gerar teste/entrada_exemplo.xlsx teste/out`
  (de dentro de `app/`, como subpacote: `from app.sdai_diagrama import gerar_projeto`, não `python -m sdai_diagrama`)
  → **11 folhas, 0 problemas** (36 dispositivos incl. 1 FMM-101 e 1 MC standalone, 10 avisadores, 3 NACs, 1
  FCM-1 origem de NAC + 1 MC standalone, matriz de causa e efeito calculada com 1 ajuste manual).
- Caso grande (locais com > 12 dispositivos, 2 FCM-1, NAC com 15 avisadores) → **17 folhas, 0 problemas**.
- Planilha com erros deve listar todos os erros com a linha e não gerar arquivos — conferido com dois casos
  reais: isolador de fechamento removido do fim do laço ("falta isolador no fim do laço... antes do
  retorno") e uma zona de detecção levada a 21 dispositivos ("21 dispositivos de detecção... acima do limite
  de 20") — ambos param a geração, nenhum arquivo é criado.

## 10. Exemplo de projeto (planilha modelo)
NFS-320, tag do painel "CAI-01", laço 1. Tags abaixo são as calculadas (automáticas — ver §4); as colunas
Endereço/Tag da planilha modelo trazem a numeração antiga só como exemplo de entrada informativa (viram aviso e
são substituídas). **Local A** casa de bombas, térreo, 180 m²/18 m, zona de detecção ZD-A → zona de alarme ZA01
(L1ISO01, L1DF001..003, L1DT004, L1AM001..003, L1MM004 chave de fluxo "FS", L1MM005 supervisão de válvula "VS",
L1MM006 bomba em funcionamento "BF", L1MM007 falha de bomba "BF"); **Local B** subestação, térreo, 90 m²/12 m, ZD-B
→ ZA02 (L1ISO02, L1DF005..007, L1DT008, L1AM008..010, L1MM011/012 VESDA alarme/falha, L1MC013 origem do NAC-R
"Alimenta NAC-R", L1MR014 desliga ventilação "AC"); **Local C** sala de controle, 1º pavimento, 60 m²/10 m, ZD-C
→ ZA01 (L1ISO03, L1DF009/010, L1MM020 — módulo reservado sem equipamento conectado, modelo **FMM-101**
(fiação por rabichos, não por borne), L1AM015..018, L1MR019 fecha damper "DP", L1MR020 libera portas "PO",
L1MC021 — **não é** origem de nenhum NAC, equipamento conectado "ELV"/"Intertrava elevador" → desenha carga
genérica standalone, não a fiação de um circuito —, **ISO04 de fechamento do laço** depois do último
dispositivo, antes do retorno).
**Zonas de alarme**: ZA01 "Evacuação geral" (cobre os locais A e C — zonas de detecção distintas, uma zona de
alarme só); ZA02 "Alerta" (local B).
**Circuitos NAC**: NAC1 (TB9, avisadores NAC1AV01..04, local A, função Evacuação, zona ZA01), NAC2 (TB8,
NAC2AV01..03, local C, função Alerta, zona ZA01), NAC-R (origem L1MC013, avisadores NAC-RAV01..03, local B,
função Evacuação, zona ZA02).
**Saídas de módulo** (MR/MC usados como saída própria da matriz, além das origens de NAC já listadas acima):
L1MR014→Desligar HVAC/ZA02; L1MR019→Fechar damper/ZA01; L1MR020→Liberar portas/ZA01; L1MC021→Parar
elevador/ZA01.
**Evento dos MM**: todos "Alarme" (padrão), exceto a supervisão de válvula ("Supervisão") e as duas falhas de
bomba/VESDA ("Falha") — ver `modelo.EXEMPLO_EVENTO_MM`, chaveado pela tag antiga digitada na planilha.
**Ajuste manual**: a entrada da supervisão de válvula força também "X*" na saída NAC1 (normalmente só Alarme
aciona Evacuação) — ver `modelo.EXEMPLO_MANUAL_CE` — demonstra que o ajuste sobrevive a uma nova geração do
diagrama.

## 11. Pendências (próximos passos)
1. **Símbolos ABNT NBR 17240 Anexo A**: aguardar foto/scan da pág. 49 da norma e trocar `d_detector`, `d_caixa`,
   `d_avisador`, `d_isolador`, e os símbolos provisórios de equipamento conectado (`simbolo_contato_na`,
   `simbolo_carga_generica`, `rele_formc`) e do FMM-101 (`d_caixa_fios`) em desenho.py + a folha de simbologia.
   Siglas do Anexo: D, DLT, DFA, DFAL, REP, SIN, V, AV, B; "XX = iniciais do dispositivo"; "indicar no círculo
   o símbolo do dispositivo". Não desenhar símbolo de norma de memória.
2. Perfis NFS2-640, NFS2-3030, N16 (+SLM-318) e Simplex 4007ES/4010ES/4100ES a partir dos manuais (§5.3), incluindo
   multi-laço (folha de central com vários TB de SLC) e formato de endereço Simplex (a faixa única 1..250 já
   está implementada em `catalogo.atribuir_enderecos_e_tags`, só não roda hoje por não haver perfil não-Notifier
   cadastrado). Quando um laço não-classe-A existir (perfil multi-laço com opção de classe B), revisar a regra
   de isolador por transição de zona do §4/6a, hoje sempre ativa porque este pacote só desenha classe A.
3. Sistemas especiais: VESDA endereçável (N16), detector linear (beam), interfaces.
4. Confirmar com o Rafael se "Liberar agente ← Disparo (supressão)" (regra padrão de causa e efeito, §4) é
   mesmo a intenção, ou se o evento certo seria outro (ver a ressalva no próprio §4).
5. Opcional: numeração de cabo por trecho (removida para seguir o DE), campos do carimbo como atributos (ATTEDIT),
   conversão automática para DWG (ODA File Converter).

## 12. Cuidados
- Nunca inventar borne, chave ou valor de ELR: se não estiver no manual, marcar "conferir".
- Manter todos os textos dentro da área útil e sem sobreposição; preferir mover/encurtar a reduzir fonte.
- Não trocar o formato/carimbo nem as camadas do padrão sem pedido.
- Os manuais e os DWG/DXF de referência ficam com o Rafael (não estão no repositório).
