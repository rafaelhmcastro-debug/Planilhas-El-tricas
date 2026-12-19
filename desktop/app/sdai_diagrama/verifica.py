"""Verifica sobreposições de texto e linhas cortando texto em cada folha do DXF gerado."""
import ezdxf
from ezdxf import bbox
from ezdxf.math import Vec2

IGNORA_BLOCOS = {"FORMATO A3 DIAG - PE-E-005", "REVISÕES MANABI"}


def caixas_texto(lay):
    out = []
    for e in lay:
        t = e.dxftype()
        if t in ("TEXT", "MTEXT"):
            out.append((e, e))
        elif t == "INSERT" and e.dxf.name not in IGNORA_BLOCOS:
            for a in e.attribs:
                if a.dxf.text.strip():
                    out.append((a, e))
    res = []
    for ent, dono in out:
        b = bbox.extents([ent], fast=False)
        if not b.has_data:
            continue
        txt = ent.dxf.text if ent.dxftype() != "MTEXT" else ent.plain_text()
        if not txt.strip():
            continue
        h = ent.dxf.char_height if ent.dxftype() == "MTEXT" else ent.dxf.height
        res.append((txt.strip(), b.extmin, b.extmax, h, dono))
    return res


def segmentos(lay):
    segs = []
    for e in lay:
        t = e.dxftype()
        if t == "LINE":
            segs.append((Vec2(e.dxf.start), Vec2(e.dxf.end)))
        elif t == "LWPOLYLINE":
            p = [Vec2(x, y) for x, y in e.get_points("xy")]
            if e.closed:
                p.append(p[0])
            segs += list(zip(p[:-1], p[1:]))
        elif t == "INSERT" and e.dxf.name not in IGNORA_BLOCOS:
            for v in e.virtual_entities():
                if v.dxftype() == "LINE":
                    segs.append((Vec2(v.dxf.start), Vec2(v.dxf.end)))
                elif v.dxftype() == "LWPOLYLINE":
                    p = [Vec2(x, y) for x, y in v.get_points("xy")]
                    if v.closed:
                        p.append(p[0])
                    segs += list(zip(p[:-1], p[1:]))
    return segs


def corta(a, b, xmin, ymin, xmax, ymax):
    # Liang-Barsky: o segmento entra no retângulo?
    dx, dy = b.x - a.x, b.y - a.y
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a.x - xmin), (dx, xmax - a.x), (-dy, a.y - ymin), (dy, ymax - a.y)):
        if p == 0:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
            if t0 > t1:
                return False
    return True


def verificar(doc):
    """devolve lista de (folha, problema): texto sobreposto, linha cortando texto, conteúdo fora da área útil"""
    probs = []
    for lay in doc.layouts:
        if lay.name == "Model":
            continue
        tx = caixas_texto(lay)
        sg = segmentos(lay)
        for i in range(len(tx)):
            s1, a1, b1, h1, d1 = tx[i]
            for j in range(i + 1, len(tx)):
                s2, a2, b2, h2, d2 = tx[j]
                ix = min(b1.x, b2.x) - max(a1.x, a2.x)
                iy = min(b1.y, b2.y) - max(a1.y, a2.y)
                if ix > 0.2 and iy > 0.2:
                    probs.append((lay.name, f"texto sobreposto: '{s1}' / '{s2}'"))
        for s, a, b, h, d in tx:
            m = 0.18 * h
            xmin, ymin, xmax, ymax = a.x + m, a.y + m, b.x - m, b.y - m
            if xmax > xmin and ymax > ymin and any(corta(p, q, xmin, ymin, xmax, ymax) for p, q in sg):
                probs.append((lay.name, f"linha cortando texto: '{s}' em ({a.x:.0f}, {a.y:.0f})"))
        for e in lay:
            if e.dxf.layer == "_TEXTO" or e.dxftype() == "VIEWPORT" or (
                    e.dxftype() == "INSERT" and e.dxf.name in IGNORA_BLOCOS):
                continue
            bb = bbox.extents([e], fast=False)
            if bb.has_data and (bb.extmin.x < 25.5 or bb.extmax.x > 412.5 or bb.extmin.y < 61.5 or bb.extmax.y > 289.5):
                probs.append((lay.name, f"{e.dxftype()} fora da área útil em ({bb.extmin.x:.0f}, {bb.extmin.y:.0f})"))
    return probs
