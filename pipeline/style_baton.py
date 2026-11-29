"""Style « Enigmatik » pour les enquêtes — vidéo muette de test.

Identité propre à la chaîne : fond violet (couleur Enigmatik), jaune vif pour l'info clé, corail pour les alertes,
personnages simples EN COULEUR (corps en gélule, yeux, accessoire distinctif), étiquettes en pastilles pleines,
gros titres Montserrat Black, éléments qui « pop » à l'apparition. Usage : python3 pipeline/style_baton.py sortie.mp4
"""
import math, subprocess, sys
import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = __file__.rsplit("/", 1)[0] + "/fonts/Montserrat.ttf"
GROUND = 1240
WHITE = (1.0, 0.95, 0.88)                  # crème
SIL = (0.27, 0.19, 0.45)                   # décor violet
SIL2 = (0.35, 0.25, 0.56)
GOLD = (1.0, 0.84, 0.04)                   # jaune Enigmatik
RED = (1.0, 0.42, 0.42)                    # corail
TEINTE = {"inspecteur": (1.0, 0.95, 0.88), "gardien": (0.36, 0.78, 0.98), "menage": (0.38, 0.86, 0.66),
          "guide": (1.0, 0.55, 0.45), None: (1.0, 0.95, 0.88)}
_fc = {}
EXTRA_ACCS = {}                            # accessoires ajoutés par decors.py


def font(size, weight="SemiBold"):
    k = (size, weight)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size); f.set_variation_by_name(weight); _fc[k] = f
    return _fc[k]


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def eout(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def fade(t, a, b, d=0.35):
    """Opacité d'un élément visible entre a et b (fondu d'entrée et de sortie)."""
    return ease((t - a) / d) * (1 - ease((t - (b - d)) / d))


# ---------------- dessin vectoriel (cairo) ----------------
def fond(cr, spot=None, spot_a=1.0):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.11, 0.07, 0.22); g.add_color_stop_rgb(1, 0.2, 0.11, 0.35)
    cr.set_source(g); cr.paint()
    cr.set_source_rgba(1, 1, 1, 0.035)                                   # petits points décoratifs
    for i in range(0, W + 60, 60):
        for j in range(0, GROUND, 60): cr.arc(i + (30 if (j // 60) % 2 else 0), j, 3, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(0.3, 0.2, 0.5, 1); cr.rectangle(0, GROUND, W, 34); cr.fill()                  # sol : bande claire
    cr.set_source_rgba(0.14, 0.08, 0.26, 1); cr.rectangle(0, GROUND + 34, W, H - GROUND); cr.fill()
    if spot:
        x, y, r = spot; g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, 0.7, 0.55, 1.0, 0.2 * spot_a); g.add_color_stop_rgba(1, 0.7, 0.55, 1.0, 0)
        cr.set_source(g); cr.paint()


def membre(cr, pts, col, w, a=1.0):
    cr.set_source_rgba(*col, a); cr.set_line_width(w); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    cr.stroke()


def baton(cr, x, s=1.0, phase=None, face=1, acc=None, a=1.0, pose=None, t=0.0, gy=GROUND, talk=0.0):
    """Personnage bâton. phase = cycle de marche (None = debout). acc = accessoire."""
    lw = 17 * s
    hip = (x, gy - 150 * s); neck = (x, gy - 268 * s); sh = (x, gy - 250 * s)
    breath = 0 if phase is not None else math.sin(t * 2.2) * 2 * s
    hip = (hip[0], hip[1] + breath * 0.3); neck = (neck[0], neck[1] + breath)

    def jambe(ang, bend):
        kx = hip[0] + math.sin(ang) * 76 * s * face; ky = hip[1] + math.cos(ang) * 76 * s
        a2 = ang - bend
        return [hip, (kx, ky), (kx + math.sin(a2) * 76 * s * face, ky + math.cos(a2) * 76 * s)]

    def bras(ang, bend=0.35):
        ex = sh[0] + math.sin(ang) * 64 * s * face; ey = sh[1] + breath + math.cos(ang) * 64 * s
        a2 = ang + bend
        return [(sh[0], sh[1] + breath), (ex, ey), (ex + math.sin(a2) * 62 * s * face, ey + math.cos(a2) * 62 * s)]

    if phase is not None:
        sw = math.sin(phase) * 0.48
        jf, jb = jambe(sw, max(0, -math.sin(phase)) * 0.6), jambe(-sw, max(0, math.sin(phase)) * 0.6)
        bf, bb = bras(-sw * 0.8), bras(sw * 0.8)
    else:
        jf, jb = jambe(0.12, 0.0), jambe(-0.1, 0.0)
        bf, bb = bras(0.18), bras(-0.12)
        if pose == "loupe": bf = bras(1.25, -0.5)
        if pose == "pointe": bf = bras(1.6, 0.0)
        if pose == "seau": bf = bras(0.05, 0.0)
    col = TEINTE.get(acc, WHITE); back = tuple(c * 0.62 for c in col)
    membre(cr, jb, back, lw, a); membre(cr, bb, back, lw, a)
    membre(cr, [(hip[0], hip[1] - 8 * s), (neck[0], neck[1] + 18 * s)], col, 62 * s, a)          # corps en gélule
    membre(cr, jf, col, lw, a); membre(cr, bf, col, lw, a)
    hx, hy = neck[0], neck[1] - 40 * s
    cr.set_source_rgba(1.0, 0.95, 0.88, a); cr.arc(hx, hy, 36 * s, 0, 2 * math.pi); cr.fill()      # tête crème
    cr.set_source_rgba(0.12, 0.08, 0.2, a)                                                          # yeux
    blink = (t % 3.3) < 0.12
    for ex in (-9, 11):
        if blink: cr.rectangle(hx + (ex + 6) * s * face - 5 * s, hy - 2 * s, 10 * s, 3 * s); cr.fill()
        else: cr.arc(hx + (ex + 6) * s * face, hy, 5 * s, 0, 2 * math.pi); cr.fill()
    if talk > 0.05:                                                                                 # bouche qui parle
        cr.save(); cr.translate(hx + 7 * s * face, hy + 16 * s); cr.scale(1, max(0.15, min(1, talk))); cr.arc(0, 0, 9 * s, 0, 2 * math.pi); cr.restore(); cr.fill()
    hand = bf[-1]
    if acc in EXTRA_ACCS:
        EXTRA_ACCS[acc](cr, x, hx, hy, hand, s, face, a, gy); return
    if acc == "inspecteur":                                  # chapeau feutre
        cr.set_source_rgba(0.55, 0.36, 0.2, a)
        cr.rectangle(hx - 52 * s, hy - 28 * s, 104 * s, 10 * s); cr.fill()
        cr.move_to(hx - 30 * s, hy - 26 * s); cr.line_to(hx - 26 * s, hy - 66 * s); cr.line_to(hx + 26 * s, hy - 66 * s); cr.line_to(hx + 30 * s, hy - 26 * s); cr.close_path(); cr.fill()
        cr.set_source_rgba(*GOLD, a); cr.rectangle(hx - 29 * s, hy - 38 * s, 58 * s, 7 * s); cr.fill()
        if pose == "loupe":
            cr.set_source_rgba(*GOLD, a); cr.set_line_width(8 * s)
            cr.move_to(*hand); cr.line_to(hand[0] + 26 * s * face, hand[1] - 22 * s); cr.stroke()
            cr.arc(hand[0] + 50 * s * face, hand[1] - 42 * s, 26 * s, 0, 2 * math.pi); cr.stroke()
    elif acc == "gardien":                                   # casquette + badge
        cr.set_source_rgba(0.12, 0.3, 0.55, a)
        cr.arc(hx, hy - 10 * s, 37 * s, math.pi, 2 * math.pi); cr.fill()
        cr.rectangle(hx - 6 * s if face > 0 else hx - 52 * s, hy - 12 * s, 58 * s, 9 * s); cr.fill()
        cr.set_source_rgba(*GOLD, a * 0.9); cr.arc(x + 14 * s * face, gy - 225 * s, 8 * s, 0, 2 * math.pi); cr.fill()
    elif acc == "menage":                                    # foulard + seau
        cr.set_source_rgba(0.95, 0.4, 0.6, a)
        cr.arc(hx, hy - 8 * s, 38 * s, math.pi * 1.05, math.pi * 1.95); cr.fill()
        bx, by = hand
        cr.set_source_rgba(0.75, 0.78, 0.9, a)
        cr.move_to(bx - 26 * s, by + 6 * s); cr.line_to(bx + 26 * s, by + 6 * s); cr.line_to(bx + 20 * s, by + 54 * s); cr.line_to(bx - 20 * s, by + 54 * s); cr.close_path(); cr.fill()
        cr.set_line_width(4 * s); cr.arc(bx, by + 8 * s, 24 * s, math.pi, 2 * math.pi); cr.stroke()
    elif acc == "guide":                                     # écharpe + badge-lanière
        cr.set_source_rgba(1.0, 0.84, 0.04, a); cr.set_line_width(12 * s)
        cr.move_to(x - 22 * s, gy - 262 * s); cr.line_to(x + 22 * s, gy - 262 * s); cr.stroke()
        cr.move_to(x + 14 * s * face, gy - 262 * s); cr.line_to(x + 22 * s * face, gy - 214 * s); cr.stroke()
        cr.set_source_rgba(0.9, 0.9, 0.92, a); cr.rectangle(x - 13 * s, gy - 214 * s, 26 * s, 30 * s); cr.fill()


def musee(cr, cx, base, a=1.0, sc=1.0):
    """Façade de musée en silhouette (fronton + colonnes + marches)."""
    w = 700 * sc; h = 470 * sc; x0 = cx - w / 2
    cr.set_source_rgba(*SIL, a)
    for k in range(3): cr.rectangle(x0 - 30 * sc + k * 16 * sc, base - 22 * sc * (k + 1), w + 60 * sc - k * 32 * sc, 22 * sc); cr.fill()
    top = base - 66 * sc - h
    cr.rectangle(x0, top, w, 40 * sc); cr.fill()
    cr.move_to(x0 - 20 * sc, top); cr.line_to(cx, top - 150 * sc); cr.line_to(x0 + w + 20 * sc, top); cr.close_path(); cr.fill()
    cr.set_source_rgba(*SIL2, a)
    for k in range(6):
        px = x0 + 40 * sc + k * (w - 80 * sc) / 5
        cr.rectangle(px - 22 * sc, top + 40 * sc, 44 * sc, h - 40 * sc); cr.fill()
    cr.set_source_rgba(1.0, 0.84, 0.3, 0.85 * a); cr.rectangle(cx - 55 * sc, base - 66 * sc - 200 * sc, 110 * sc, 200 * sc); cr.fill()


def socle(cr, cx, a=1.0, diamant=1.0, t=0.0):
    cr.set_source_rgba(*SIL2, a); cr.rectangle(cx - 90, GROUND - 330, 180, 330); cr.fill()
    cr.set_source_rgba(*SIL, a); cr.rectangle(cx - 110, GROUND - 350, 220, 26); cr.fill()
    cr.set_source_rgba(0.75, 0.85, 1.0, 0.4 * a); cr.set_line_width(5)                       # vitrine
    cr.rectangle(cx - 95, GROUND - 600, 190, 250); cr.stroke()
    if diamant > 0:
        y = GROUND - 440 + math.sin(t * 2) * 4
        g = cairo.RadialGradient(cx, y, 0, cx, y, 170); g.add_color_stop_rgba(0, *GOLD, 0.35 * diamant * a); g.add_color_stop_rgba(1, *GOLD, 0)
        cr.set_source(g); cr.arc(cx, y, 170, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(*GOLD, diamant * a)
        cr.move_to(cx - 52, y - 18); cr.line_to(cx - 26, y - 44); cr.line_to(cx + 26, y - 44); cr.line_to(cx + 52, y - 18); cr.line_to(cx, y + 50); cr.close_path(); cr.fill()
        cr.set_source_rgba(1, 0.86, 0.5, diamant * a); cr.set_line_width(3)
        cr.move_to(cx - 52, y - 18); cr.line_to(cx + 52, y - 18); cr.move_to(cx - 26, y - 44); cr.line_to(cx - 10, y - 18); cr.line_to(cx, y + 50)
        cr.move_to(cx + 26, y - 44); cr.line_to(cx + 10, y - 18); cr.line_to(cx, y + 50); cr.stroke()


def carte(cr, cx, cy, a=1.0, surl=0.0):
    """Document (rapport) : feuille claire, lignes, une ligne surlignée en doré."""
    w, h = 520, 640; x0, y0 = cx - w / 2, cy - h / 2
    cr.set_source_rgba(0, 0, 0, 0.35 * a); cr.rectangle(x0 + 10, y0 + 14, w, h); cr.fill()
    cr.set_source_rgba(1.0, 0.95, 0.88, a); cr.rectangle(x0, y0, w, h); cr.fill()
    cr.set_source_rgba(0.36, 0.25, 0.56, a); cr.rectangle(x0, y0, w, 90); cr.fill()                 # bandeau violet
    cr.set_source_rgba(0.75, 0.7, 0.8, a)
    for k, ll in enumerate((0.8, 0.6, 0.85, 0.7, 0.5, 0.8, 0.65)):
        if k == 4: continue
        cr.rectangle(x0 + 50, y0 + 150 + k * 62, (w - 100) * ll, 10); cr.fill()
    if surl > 0:
        cr.set_source_rgba(*GOLD, 0.9 * a * surl); cr.rectangle(x0 + 36, y0 + 150 + 4 * 62 - 24, (w - 72) * eout(surl), 58); cr.fill()


# ---------------- texte (PIL) ----------------
def texte(im, s, cx, cy, size=34, col=(255, 243, 225), a=1.0, track=0.02, weight="Black", pill=None):
    """Texte centré ; pill = couleur de pastille pleine derrière le texte."""
    if a <= 0.01: return
    f = font(size, weight); sp = size * track
    if pill:
        tw0 = sum(f.getlength(ch) for ch in s) + sp * (len(s) - 1); pw, ph = tw0 + size * 1.3, size * 1.9
        pl = Image.new("RGBA", (int(pw), int(ph)), (0, 0, 0, 0))
        ImageDraw.Draw(pl).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=ph / 2, fill=pill + (int(255 * a),))
        im.alpha_composite(pl, (int(cx - pw / 2), int(cy - ph / 2) + 4))
    widths = [f.getlength(ch) for ch in s]; tw = sum(widths) + sp * (len(s) - 1)
    lay = Image.new("RGBA", (int(tw) + 40, size * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); x = 20
    for ch, wd in zip(s, widths): d.text((x, size), ch, font=f, fill=col + (int(255 * a),), anchor="lm"); x += wd + sp
    im.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def etiquette(cr, im, s, x, y_txt, y_obj, col, a, size=28):
    """Petite étiquette colorée reliée à l'objet par un trait fin (comme « DISPARU »)."""
    if a <= 0.01: return
    cr_col = tuple(c / 255 for c in col)
    cr.set_source_rgba(*cr_col, a); cr.set_line_width(6); cr.move_to(x, y_txt + 30); cr.line_to(x, y_obj - 16); cr.stroke()
    cr.move_to(x - 14, y_obj - 20); cr.line_to(x + 14, y_obj - 20); cr.line_to(x, y_obj); cr.close_path(); cr.fill()   # flèche
    return (s, x, y_txt, col, a, size)


# ---------------- scènes ----------------
def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    labels, textes = [], []
    T = [0, 3.6, 7.6, 12.6, 18.6, 22.2, 25.5]                 # débuts des plans
    sc = max(k for k in range(len(T) - 1) if t >= T[k]); lt = t - T[sc]; dur = T[sc + 1] - T[sc]
    vis = ease(lt / 0.4) * (1 - ease((lt - dur + 0.35) / 0.35))     # fondu au noir entre les plans

    if sc == 0:                                              # titre + inspecteur qui arrive
        fond(cr, (540, GROUND - 200, 520), vis)
        x = -120 + 640 * eout(lt / 2.6)
        walking = lt < 2.4
        baton(cr, x, 1.0, phase=lt * 7.5 if walking else None, acc="inspecteur", a=vis, t=lt)
        textes += [("L'ÉNIGME", 540, 300, 64, (255, 243, 225), fade(lt, 0.3, 9)), ("DU MUSÉE", 540, 384, 88, (255, 214, 10), fade(lt, 0.7, 9))]
    elif sc == 1:                                            # façade + heure
        fond(cr, (540, GROUND - 300, 700), vis)
        musee(cr, 540, GROUND, vis)
        gx = 200 + 120 * math.sin(lt * 0.6)
        baton(cr, gx, 0.45, phase=lt * 6, acc="gardien", a=vis * 0.9, t=lt)
        textes += [("23 h 40", 540, 380, 96, (255, 214, 10), fade(lt, 0.6, 9)), ("Le musée est fermé", 540, 470, 44, (255, 243, 225), fade(lt, 1.0, 9), "Bold")]
    elif sc == 2:                                            # le diamant disparaît
        fond(cr, (620, GROUND - 450, 520), vis)
        dia = 1 - ease((lt - 1.6) / 0.5)
        socle(cr, 620, vis, dia, lt)
        x = -150 + 380 * eout((lt - 2.0) / 1.8)
        if lt > 2.0: baton(cr, x, 1.0, phase=lt * 7.5 if lt < 3.7 else None, acc="inspecteur", a=vis, pose=None if lt < 3.7 else "loupe", t=lt)
        a = fade(lt, 2.2, 9) * vis
        lab = etiquette(cr, None, "DISPARU !", 620, 520, GROUND - 445, (255, 107, 107), a, 34)
        if lab: labels.append(lab)
        textes += [("Le diamant", 540, 330, 72, (255, 243, 225), fade(lt, 0.4, 9))]
    elif sc == 3:                                            # les trois suspects
        fond(cr, (620, GROUND - 200, 640), vis)
        xs = [450, 680, 900]; accs = ["gardien", "menage", "guide"]; noms = ["LE GARDIEN", "LA FEMME DE MÉNAGE", "LE GUIDE"]
        for k, (sx, ac) in enumerate(zip(xs, accs)):
            ap = ease((lt - 0.3 - k * 0.25) / 0.5) * vis
            baton(cr, sx, 0.88, acc=ac, face=-1, a=ap, pose="seau" if ac == "menage" else None, t=lt + k)
            la = fade(lt, 1.4 + k * 0.9, 99) * vis
            ty = 690 + (k % 2) * 70
            lab = etiquette(cr, None, noms[k], sx, ty, GROUND - 330, [(92, 200, 250), (97, 219, 168), (255, 140, 115)][k], la, 28)
            if lab: labels.append(lab)
        ix = -140 + 330 * eout(lt / 1.6)
        baton(cr, ix, 1.0, phase=lt * 7.5 if lt < 1.5 else None, acc="inspecteur", a=vis, pose="pointe" if lt > 4.6 else None, t=lt)
        textes += [("3 suspects", 540, 330, 72, (255, 243, 225), fade(lt, 0.4, 99))]
    elif sc == 4:                                            # l'indice clé
        fond(cr, (540, 760, 600), vis)
        carte(cr, 540, 780, vis * ease(lt / 0.5), surl=ease((lt - 1.0) / 0.7))
        textes += [("RAPPORT D'ALARME", 540, 505, 30, (255, 243, 225), vis * ease(lt / 0.5), "Black"),
                   ("Alarme coupée à 23 h 38", 540, 863, 27, (28, 16, 48), vis * ease((lt - 1.3) / 0.4), "Black")]
    else:                                                    # qui ment ?
        fond(cr, (540, GROUND - 250, 600), vis)
        for k, (sx, ac) in enumerate(zip([330, 540, 750], ["gardien", "menage", "guide"])):
            baton(cr, sx, 0.88, acc=ac, a=vis * 0.45, pose="seau" if ac == "menage" else None, t=lt + k)
        q = eout((lt - 0.5) / 0.5)
        g = cairo.RadialGradient(540, 640, 0, 540, 640, 260); g.add_color_stop_rgba(0, *GOLD, 0.3 * q * vis); g.add_color_stop_rgba(1, *GOLD, 0)
        cr.set_source(g); cr.arc(540, 640, 260, 0, 2 * math.pi); cr.fill()
        textes += [("?", 540, 640, 220, (255, 214, 10), q * vis, "Black"), ("Un seul ment…", 540, 360, 80, (255, 243, 225), fade(lt, 0.2, 99) * vis)]

    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    im = Image.fromarray(buf[:, :, [2, 1, 0, 3]].copy(), "RGBA")
    for s, x, y, col, a, size in labels: texte(im, s, x, y, size, (28, 16, 48), a, 0.0, "Black", pill=col)
    for tx in textes:
        s, cx, cy, size, col, a = tx[:6]; texte(im, s, cx, cy, size, col, a * (vis if sc != 5 else 1), weight=tx[6] if len(tx) > 6 else "Black")
    return im.convert("RGB")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "test_baton.mp4"
    if "--images" in sys.argv:
        for t in (2.8, 5.5, 10.5, 17.5, 20.5, 24.0): frame(t).save(f"/tmp/baton_{t}.jpg", quality=88)
        sys.exit()
    n = int(25.5 * FPS)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    for i in range(n): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    import os; os.replace(out + ".tmp.mp4", out); print(out)
