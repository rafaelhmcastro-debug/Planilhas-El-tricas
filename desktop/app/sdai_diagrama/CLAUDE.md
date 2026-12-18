# Calc 54 – Módulo de diagrama trifilar de SDAI

Contexto para o Claude Code. Este pacote (`sdai_diagrama/`) gera automaticamente o conjunto de folhas A3 do
diagrama trifilar (de interligação) de um Sistema de Detecção e Alarme de Incêndio a partir de uma planilha
Excel, em DXF (AutoCAD) e PDF. Será incorporado ao programa **Calc 54** (Python, uso offline).
Responsável: Rafael Castro (PREVENT Engenharia). Idioma do projeto, da interface e dos desenhos: **português (BR)**.

---

## 1. Objetivo e público
- O eletricista instalador deve conseguir ligar cada cabo olhando só o diagrama: de onde sai, por onde passa,
  onde termina, **qual borne** recebe cada condutor e **quais chaves/jumpers** configurar.
- Entrada: tecnologia da central + dispositivos (tipo, endereço, posição no cabo, área) + circuitos NAC + matriz
  de causa e efeito. Saída: DXF + PDF no padrão de folha PREVENT.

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
| Areas | Código, Linha 1, Linha 2 (rótulo da área em 2 linhas, ex. "ÁREA A" / "CASA DE BOMBAS") |
| SLC | Laço, Sequência no cabo, Tipo (DF, DT, AM, MM, MC, MR, ISO), Endereço (nº), Tag, Área, Modelo, Equip. campo código, Equip. campo descrição, **Endereço fixado? (SIM/vazio)** |
| Circuitos | Circuito, Origem (NAC1..NAC4 da central **ou** tag do MC), Área, ELR (vazio = padrão) |
| Avisadores | Circuito, Sequência, Tag, Área, Modelo |
| CausaEfeito | Linha 1 = saídas; demais linhas = entrada + "X" nas saídas acionadas |

**Endereço e tag automáticos** (`catalogo.atribuir_enderecos_e_tags` / `atribuir_tags_avisadores`, chamadas de
dentro de `dados.validar`): calculados pela posição física no cabo (coluna Sequência), nunca pelo que está
digitado nas colunas Endereço/Tag. Detectores (DF, DT) e módulos (AM, MM, MC, MR) têm faixas de numeração
**independentes** (1º detector = 001, 2º = 002...; 1º módulo = 001, 2º = 002..., não importa o tipo); ISO não
consome número de detector/módulo (tem só uma tag própria, contada à parte por laço: L{laço}ISOnn). Tag do
dispositivo: `L{laço}{TIPO}{endereço-3-dígitos}` (ex. `L1DT059`); tag do avisador: `{circuito}AVnn` (ex. `NAC1AV01`).
O que estiver digitado em Endereço/Tag na planilha é só informativo: se diferir do calculado, vira aviso (não
erro) e o calculado prevalece. Exceção: linha com **Endereço fixado? = SIM** mantém o número digitado (serve
para ampliar um sistema já instalado sem renumerar o que já existe); as demais linhas automáticas pulam esse
número ao contar. Validação de faixa (1 a 159) e de repetição roda só nas linhas fixadas.

Validações atuais: tecnologia cadastrada; tag do painel sem espaços e até 12 caracteres; laço existente;
endereço automático (ver acima) com limite por laço (159 detectores + 159 módulos); sequência única por laço;
área cadastrada; NAC da central existente e não repetido; origem de NAC de módulo deve ser MC do laço (aceita
tanto a tag calculada quanto a tag informada na planilha); avisos para módulo sem equipamento de campo e
circuito sem avisador.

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
| DIA_TX1 | 3 | rótulos de área, origem/destino, números de continuação |
| DIA_AREA | 3, PHANTOM | contorno tracejado da área |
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
- **Área**: retângulo PHANTOM com rótulo em 2 linhas no canto superior esquerdo; textos de origem/destino abaixo dele.
- Títulos de seção sublinhados (ex. "LAÇO SLC 1 - CLASSE A - TRECHO 1 DE 3").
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
  → 9 folhas, 0 problemas (33 dispositivos, 10 avisadores, 3 NACs, 1 FCM-1).
- Caso grande (89 dispositivos, áreas com > 12 dispositivos, 2 FCM-1, NAC com 15 avisadores, matriz 26 × 12) → 19 folhas, 0 problemas.
- Planilha com erros deve listar todos os erros com a linha e não gerar arquivos.

## 10. Exemplo de projeto (planilha modelo)
NFS-320, tag do painel "CAI-01", laço 1 classe A. Tags abaixo são as calculadas (automáticas - ver §4); as colunas
Endereço/Tag da planilha modelo trazem a numeração antiga só como exemplo de entrada informativa (viram aviso e
são substituídas). Área A casa de bombas (L1ISO01, L1DF001..003, L1DT004, L1AM001..003, L1MM004 chave de fluxo,
L1MM005 supervisão de válvula, L1MM006 bomba em funcionamento, L1MM007 falha de bomba); Área B subestação
(L1ISO02, L1DF005..007, L1DT008, L1AM008..010, L1MM011/012 VESDA alarme/falha, L1MC013 NAC-R, L1MR014 desliga
ventilação); Área C sala de controle (L1ISO03, L1DF009/010, L1AM015..018, L1MR019 damper, L1MR020 libera portas,
código de campo "PO").
NAC1 (TB9, avisadores NAC1AV01..04, área A), NAC2 (TB8, NAC2AV01..03, área C), NAC-R (origem L1MC013, avisadores
NAC-RAV01..03, área B). Lógica: detector aciona o NAC da própria área; acionador aciona evacuação geral;
supervisão/falha só indicação.

## 11. Pendências (próximos passos)
1. **Símbolos ABNT NBR 17240 Anexo A**: aguardar foto/scan da pág. 49 da norma e trocar `d_detector`, `d_caixa`,
   `d_avisador`, `d_isolador` (desenho.py) e a folha de simbologia. Siglas do Anexo: D, DLT, DFA, DFAL, REP, SIN, V, AV, B;
   "XX = iniciais do dispositivo"; "indicar no círculo o símbolo do dispositivo". Não desenhar símbolo de norma de memória.
2. Perfis NFS2-640, NFS2-3030, N16 (+SLM-318) e Simplex 4007ES/4010ES/4100ES a partir dos manuais (§5.3), incluindo
   multi-laço (folha de central com vários TB de SLC) e formato de endereço Simplex.
3. Sistemas especiais: VESDA endereçável (N16), detector linear (beam), interfaces.
4. Confirmar sigla do Nº PREVENT para diagrama (hoje "DT") e formato da etiqueta (hoje "DF-01 / 1D001"; DE usa "DF1.01").
5. Opcional: numeração de cabo por trecho (removida para seguir o DE), campos do carimbo como atributos (ATTEDIT),
   conversão automática para DWG (ODA File Converter), cálculos de corrente/queda de tensão/bateria (reaproveitar o Calc 54).
6. Integrar no Calc 54 (tela própria ou chamada a `gerar_projeto`).

## 12. Cuidados
- Nunca inventar borne, chave ou valor de ELR: se não estiver no manual, marcar "conferir".
- Manter todos os textos dentro da área útil e sem sobreposição; preferir mover/encurtar a reduzir fonte.
- Não trocar o formato/carimbo nem as camadas do padrão sem pedido.
- Os manuais e os DWG/DXF de referência ficam com o Rafael (não estão no repositório).
