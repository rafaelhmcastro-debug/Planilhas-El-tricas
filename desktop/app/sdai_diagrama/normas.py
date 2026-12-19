"""Limites normativos usados nas validações de local/zona do laço SLC (item 6 do pedido de
endereço/tag/local do Rafael, dez/2026).

Fonte, em ordem de prevalência (sempre a mais restritiva — ver o memorial descritivo SDAI
PREVENT, capítulo de normas aplicáveis): ABNT NBR 17240, NFPA 72, FM Global. Onde a única
fonte disponível hoje é o próprio memorial (não uma citação direta e datada de um artigo da
norma), o comentário traz a marca "[VERIFICAR NBR 17240:2024]" — conferir contra a edição da
norma antes de levar um projeto real a esse limite exato (ver CLAUDE.md §12: nunca inventar
valor de norma de memória, marcar "conferir" quando a fonte não for certa).
"""

# ---------------------------------------------------------------- zona de detecção
# Memorial descritivo SDAI PREVENT, capítulo de zonas de detecção. [VERIFICAR NBR 17240:2024]
ZONA_DETECCAO_AREA_MAX_M2 = 1600.0
ZONA_DETECCAO_DIMENSAO_MAX_M = 100.0
# Soma de detectores pontuais (DF, DT) + acionadores manuais (AM) nos locais da zona — módulos
# (MM/MC/MR) e isoladores (ISO) não entram nessa contagem (não são "dispositivos de detecção").
ZONA_DETECCAO_DISPOSITIVOS_MAX = 20

# ---------------------------------------------------------------- zona de detecção exclusiva
# [VERIFICAR NBR 17240:2024] — não há campo próprio na planilha pra classificar isso hoje; a
# checagem é um heurístico best-effort (só gera AVISO, nunca ERRO) que procura estas palavras
# na Descrição do equipamento conectado (MM/MC/MR) e no rótulo do local (linha 1 / linha 2) de
# cada dispositivo da zona. Tem falso negativo óbvio (a palavra não aparece no texto digitado)
# e pode ter falso positivo (a palavra aparece por coincidência) — é só um alerta pro
# projetista conferir manualmente, nunca trava a geração do diagrama.
PALAVRAS_ZONA_EXCLUSIVA = [
    "chave de fluxo", "vga", "valvula de diluvio", "válvula de dilúvio", "diluvio", "dilúvio",
    "pressostato", "detector de duto", "duto", "caixa de escada", "escada", "supressao", "supressão",
]
