# Calc 54 - Diagrama trifilar de SDAI

Gera o conjunto de folhas A3 (DXF + PDF) do diagrama trifilar de SDAI a partir de uma planilha Excel:
capa, índice, simbologia e notas, central (bornes, relés, chaves), laços SLC, circuitos NAC e 24 Vcc,
lista de endereços e matriz de causa e efeito. O carimbo é o formato PREVENT PE-E-006 (A3) e o PDF sai
pela tabela de plotagem do formato.

## Instalação (uma vez)

    pip install -r requirements.txt

## Uso

Janela: dê dois cliques em `Gerar diagrama SDAI.bat` (ou `python -m sdai_diagrama`).
1. "Criar planilha modelo..." cria a planilha de entrada já preenchida com o exemplo.
2. Preencha as abas Projeto, Revisoes, Locais, ZonasAlarme, SLC, Circuitos, Avisadores, SaidasModulo e
   RegrasCausaEfeito (CausaEfeitoManual só se for forçar algum ajuste manual na matriz).
3. Escolha a pasta de saída e clique em "Gerar diagrama".

Linha de comando:

    python -m sdai_diagrama modelo entrada.xlsx          (modelo com exemplo; --vazio para em branco)
    python -m sdai_diagrama gerar entrada.xlsx pasta_saida   (--sem-pdf para só o DXF)

No Calc 54:

    from sdai_diagrama import gerar_projeto
    r = gerar_projeto("entrada.xlsx", "saida")   # r["dxf"], r["pdf"], r["erros"], r["avisos"], r["problemas"]

## Endereço e tag automáticos
Endereço e tag de cada dispositivo do laço SLC são calculados pela posição física no cabo (coluna Sequência),
não pelo que estiver digitado nas colunas Endereço/Tag da planilha (que viram só um aviso quando diferem).
Detectores (DF, DT) e módulos (AM, MM, MC, MR) contam em faixas independentes; ISO não consome número.
Tag: `L{laço}{TIPO}{endereço}` (ex. `L1DT059`); avisador: `{circuito}AVnn` (ex. `NAC1AV01`). Para ampliar um
sistema já instalado sem renumerar o que já existe, marque "Endereço fixado?" e digite o número a manter; as
demais linhas pulam esse número ao contar. Tag mais longa que 7 caracteres (laço de 2 dígitos ou mais) encolhe
no desenho, nunca abaixo de 1,4 mm.

## Local, zona de detecção e zona de alarme
"Área" virou "Local": agora tem pavimento, área (m²), maior dimensão (m), zona de detecção e zona de alarme.
Isolador obrigatório (erro se faltar) no início do laço, em cada troca de local e no fim do laço, antes do
retorno. Zona de detecção: até 1.600 m², 100 m, 1 pavimento e 20 detectores/acionadores somados entre os
locais da zona (erro ao exceder); contida numa única zona de alarme. Fonte: memorial descritivo SDAI PREVENT /
NBR 17240 / NFPA 72, prevalece o mais restritivo — ver `sdai_diagrama/normas.py`.

## Equipamento conectado
Campo opcional (TAG + Descrição) nos módulos MM/MC/MR, sem erro/aviso se vazio. Quando preenchido, desenha o
símbolo do equipamento ligado ao módulo (contato do MM, carga do MC, relé do MR) — provisório, estilo IEC
60617, até a imagem do Anexo A da NBR 17240 chegar.

## Causa e efeito
Não é mais uma aba digitada célula a célula: a matriz é calculada a partir dos locais/zonas, do evento de cada
MM e da função/zonas de alarme de cada circuito NAC ou módulo usado como saída (aba SaidasModulo), seguindo a
tabela de regras função→evento (aba RegrasCausaEfeito, editável). Ajustes manuais (aba CausaEfeitoManual)
sobrepõem o automático e aparecem como `X*` no desenho (`X` = automático).

## O que o programa confere antes de desenhar
- tecnologia cadastrada; tag do painel válida; laço existente; limite de detectores e módulos por laço;
- sequência única por dispositivo no laço; locais e zonas de alarme cadastrados;
- isolador na entrada/saída de cada local e no fim do laço; limites da zona de detecção; equipamento conectado
  dentro do limite de caracteres; circuito NAC ligado a uma saída livre da central ou a um módulo de controle
  (MC) do laço; saída de módulo só em MR/MC, com função selecionada.

Depois de desenhar, verifica em todas as folhas: texto sobreposto, linha cortando texto e conteúdo fora da área útil.

## Paginação automática
- Laço: dispositivos agrupados por local, na ordem do cabo, até 12 por faixa e 2 faixas por folha; continuação numerada.
- NAC da central: até 11 avisadores por faixa; NAC de módulo de controle: até 6 ao lado do módulo e o resto em faixas seguintes.
- Módulos de controle: 24 Vcc encadeado de um módulo para o próximo, com continuação numerada.
- Lista de endereços: 34 linhas por folha. Matriz de causa e efeito: 20 entradas x 8 saídas por folha.

## Limitações desta versão
- Perfil de bornes disponível: NOTIFIER NFS-320 (1 laço, 4 NAC). NFS2-640, NFS2-3030, N16 e Simplex: a cadastrar
  em `sdai_diagrama/catalogo.py` (PERFIS) a partir dos manuais.
- Símbolos no estilo dos diagramas PREVENT; a troca pelos símbolos do Anexo A da ABNT NBR 17240 está pendente
  (inclusive os de equipamento conectado).
- Não calcula corrente, queda de tensão ou bateria (isso é feito no módulo Circuitos SDAI do Calc 54, que
  monta a planilha de entrada deste pacote a partir dos mesmos dados).
