"""Nouvelle DA « stickman articulé » (test du 03/12) — rendu 100 % code, sans ElevenLabs.

Style : fond noir mat, stickmen blancs articulés (tête, cou, épaules, coudes, poignets, hanches, genoux, chevilles),
jambes en cinématique inverse (pieds posés au sol), projecteurs de cinéma, liseré de couleur par suspect,
ombres de contact, poussière dans la lumière, typographie monospace en capitales, compteurs.

python3 pipeline/stick_da.py   → videos/demo_stickman_articule.mp4 (exemple sur l'enquête n°7 de la boulangerie)
"""
import math, os, subprocess, sys, wave
import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
GROUND = 1450
MONO = os.path.join(HERE, "fonts", "JetBrainsMono.ttf")
WHITE = (0.96, 0.96, 0.94)
CYAN, AMBER, CRIMSON = (0.30, 0.85, 1.0), (1.0, 0.74, 0.22), (1.0, 0.32, 0.38)
SR = 44100
_fc = {}


def font(size, weight="ExtraBold"):
    k = (size, weight)
    if k not in _fc:
        f = ImageFont.truetype(MONO, size); f.set_variation_by_name(weight); _fc[k] = f
    return _fc[k]


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3


# ---------------------------------------------------------------- squelette
S = 1.3                                                                          # échelle des personnages
L = {k: v * S for k, v in dict(head=29, neck=15, torso=138, uarm=76, farm=72, thigh=100, shin=96).items()}


def ik(root, target, a, b, bend):
    """Cinématique inverse à 2 os : renvoie l'articulation du milieu (genou / coude)."""
    dx, dy = target[0] - root[0], target[1] - root[1]
    d = clamp(math.hypot(dx, dy), 1e-3, a + b - 1e-3)
    ang = math.atan2(dy, dx)
    A = math.acos(clamp((a * a + d * d - b * b) / (2 * a * d), -1, 1))
    return (root[0] + a * math.cos(ang - bend * A), root[1] + a * math.sin(ang - bend * A))


def limb(origin, ang1, ang2, a, b):
    """Bras en cinématique directe : angles mesurés depuis la verticale (0 = vers le bas)."""
    e = (origin[0] + a * math.sin(ang1), origin[1] + a * math.cos(ang1))
    h = (e[0] + b * math.sin(ang1 + ang2), e[1] + b * math.cos(ang1 + ang2))
    return e, h


def marche(x0, vitesse, t, face, foulee=150):
    """Cycle de marche : position de la hanche, des 2 pieds (posés ou levés) et balancement des bras."""
    dist = vitesse * t; ph = (dist / (2 * foulee)) % 1.0; hx = x0 + face * dist
    pieds = []
    for i in (0, 1):
        p = (ph + 0.5 * i) % 1.0
        if p < 0.5: lx, lift = foulee / 2 - (p / 0.5) * foulee, 0.0                 # appui : le pied reste au sol
        else:
            s = (p - 0.5) / 0.5; lx, lift = -foulee / 2 + foulee * ease(s), math.sin(math.pi * s) * 30
        pieds.append((hx + face * lx, GROUND - lift))
    bob = -7 * abs(math.cos(2 * math.pi * ph))
    bras = [0.5 * math.sin(2 * math.pi * ph + math.pi * i) * face for i in (0, 1)]
    return hx, bob, pieds, bras, ph


def pose(hx, face, t, pieds=None, bob=0.0, bras=None, geste=0.0, lean=0.06):
    """Calcule toutes les articulations. geste ∈ [0, 1] : bras avant levé (il parle / il désigne)."""
    hip_y = GROUND - (L["thigh"] + L["shin"]) * 0.93 + bob
    if pieds is None:                                                    # debout, respiration
        hip_y += 2.5 * math.sin(t * 2.2)
        pieds = [(hx - 26 * face, GROUND), (hx + 24 * face, GROUND)]
    hip = (hx, hip_y)
    sh = (hx + face * math.sin(lean) * L["torso"], hip_y - math.cos(lean) * L["torso"])
    neck = (sh[0] + face * 4, sh[1] - L["neck"])
    head = (neck[0] + face * 3, neck[1] - L["head"])
    genoux = [ik(hip, p, L["thigh"], L["shin"], face) for p in pieds]
    if bras is None: bras = [0.10 * face + 0.03 * math.sin(t * 2.2), -0.12 * face]
    arms = []
    for i, a1 in enumerate(bras):
        a2 = 0.35 * face
        if i == 1 and geste > 0:                                         # bras avant : geste qui parle
            a1 = a1 * (1 - geste) + geste * face * (0.75 + 0.10 * math.sin(t * 5))       # avant-bras devant la poitrine
            a2 = a2 * (1 - geste) + geste * face * (1.25 + 0.30 * math.sin(t * 3.7))
        arms.append(limb(sh, a1, a2, L["uarm"], L["farm"]))
    return dict(hip=hip, sh=sh, neck=neck, head=head, pieds=pieds, genoux=genoux, arms=arms)


def trace(cr, pts, col, lw, a):
    cr.set_source_rgba(*col, a); cr.set_line_width(lw)
    cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    cr.stroke()


def stickman(cr, J, accent, a=1.0, acc=None, face=1, porte=None):
    """Dessine le personnage : halo coloré, membres arrière plus sombres, tête ronde, accessoire."""
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    hip, sh, neck, head = J["hip"], J["sh"], J["neck"], J["head"]
    membres = [[hip, J["genoux"][k], J["pieds"][k]] for k in (0, 1)]
    bras = [[sh, J["arms"][k][0], J["arms"][k][1]] for k in (0, 1)]
    tronc = [hip, sh, neck]
    tout = membres + bras + [tronc]
    for w, al in ((60, 0.05), (42, 0.08), (29, 0.12)):                  # liseré lumineux de la couleur du suspect
        for m in tout: trace(cr, m, accent, w, al * a)
        cr.set_source_rgba(*accent, al * a); cr.arc(head[0], head[1], L["head"] + w / 2, 0, 2 * math.pi); cr.fill()
    back = tuple(c * 0.62 for c in WHITE)
    trace(cr, membres[0], back, 20, a); trace(cr, bras[0], back, 18, a)
    trace(cr, tronc, WHITE, 22, a); trace(cr, membres[1], WHITE, 20, a); trace(cr, bras[1], WHITE, 18, a)
    if porte: porte(cr, J["arms"][1][1], a)
    cr.set_source_rgba(*WHITE, a); cr.arc(head[0], head[1], L["head"], 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*accent, 0.85 * a); cr.set_line_width(3.5)                   # liseré net côté dos (contre-jour)
    mid = math.pi if face > 0 else 0.0
    cr.arc(head[0], head[1], L["head"] - 1.8, mid - 1.1, mid + 1.1); cr.stroke()
    hx, hy, r = head[0], head[1], L["head"]
    cr.set_source_rgba(*WHITE, a)
    if acc == "toque":
        cr.rectangle(hx - 28, hy - r - 50, 56, 44); cr.fill()
        for dx in (-20, 0, 20): cr.arc(hx + dx, hy - r - 52, 19, 0, 2 * math.pi); cr.fill()
    elif acc == "casquette":
        cr.arc(hx, hy - 6, r + 2, math.pi, 2 * math.pi); cr.fill()
        cr.rectangle(hx + (0 if face > 0 else -r - 38), hy - 14, r + 38, 10); cr.fill()
    elif acc == "queue":
        cr.arc(hx - face * (r + 10), hy - 12, 18, 0, 2 * math.pi); cr.fill()


def ombre(cr, x, a=1.0, w=95):
    g = cairo.RadialGradient(x, GROUND + 4, 0, x, GROUND + 4, w)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.75 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.save(); cr.translate(x, GROUND + 4); cr.scale(1, 0.18); cr.translate(-x, -(GROUND + 4))
    cr.set_source(g); cr.arc(x, GROUND + 4, w, 0, 2 * math.pi); cr.fill(); cr.restore()


# ---------------------------------------------------------------- décor et lumière
def fond(cr):
    g = cairo.LinearGradient(0, 0, 0, H)
    k = GROUND / H
    g.add_color_stop_rgb(0, 0.028, 0.028, 0.036); g.add_color_stop_rgb(k - 0.002, 0.045, 0.045, 0.055)
    g.add_color_stop_rgb(k, 0.075, 0.075, 0.085); g.add_color_stop_rgb(1, 0.03, 0.03, 0.036)
    cr.set_source(g); cr.paint()
    g = cairo.LinearGradient(0, GROUND - 2, 0, GROUND + 3)                          # ligne d'horizon du sol
    g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(0.5, 1, 1, 1, 0.10); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    cr.set_source(g); cr.rectangle(0, GROUND - 2, W, 5); cr.fill()


def projecteur(cr, x, col=(1, 1, 1), a=1.0, large=260, t=0.0):
    """Cône de lumière venant du haut + flaque au sol + poussière qui flotte dans le faisceau."""
    if a <= 0.01: return
    top = 120
    g = cairo.LinearGradient(0, top, 0, GROUND)
    g.add_color_stop_rgba(0, *col, 0.0); g.add_color_stop_rgba(0.25, *col, 0.05 * a); g.add_color_stop_rgba(1, *col, 0.13 * a)
    cr.set_source(g); cr.move_to(x - 40, top); cr.line_to(x + 40, top); cr.line_to(x + large, GROUND); cr.line_to(x - large, GROUND)
    cr.close_path(); cr.fill()
    g = cairo.RadialGradient(x, GROUND, 0, x, GROUND, large * 1.15)
    g.add_color_stop_rgba(0, *col, 0.30 * a); g.add_color_stop_rgba(1, *col, 0)
    cr.save(); cr.translate(x, GROUND); cr.scale(1, 0.16); cr.translate(-x, -GROUND)
    cr.set_source(g); cr.arc(x, GROUND, large * 1.15, 0, 2 * math.pi); cr.fill(); cr.restore()
    rng = np.random.default_rng(int(x))
    for k in range(26):                                                              # grains de poussière
        u, v, sp = rng.random(), rng.random(), 0.3 + rng.random()
        yy = top + ((v * (GROUND - top) - t * 22 * sp) % (GROUND - top))
        half = 40 + (large - 40) * (yy - top) / (GROUND - top)
        xx = x + (u * 2 - 1) * half * 0.9 + 8 * math.sin(t * sp + k)
        cr.set_source_rgba(*col, (0.25 + 0.35 * rng.random()) * a); cr.arc(xx, yy, 1.4 + rng.random() * 1.6, 0, 2 * math.pi); cr.fill()


def caisse(cr, x, a=1.0, ouverte=1.0):
    """Caisse enregistreuse géométrique, tiroir ouvert et vide."""
    cr.save(); cr.translate(x, GROUND); cr.scale(1.35, 1.35); cr.translate(-x, -GROUND); _caisse(cr, x, a, ouverte); cr.restore()


def _caisse(cr, x, a, ouverte):
    cr.set_source_rgba(0.13, 0.13, 0.15, a); cr.rectangle(x - 150, GROUND - 150, 300, 150); cr.fill()        # comptoir
    cr.set_source_rgba(1, 1, 1, 0.08 * a); cr.rectangle(x - 150, GROUND - 150, 300, 3); cr.fill()
    cr.set_source_rgba(0.2, 0.2, 0.23, a); cr.rectangle(x - 80, GROUND - 250, 160, 100); cr.fill()            # caisse
    cr.set_source_rgba(*AMBER, 0.9 * a); cr.rectangle(x - 55, GROUND - 236, 110, 34); cr.fill()               # écran
    cr.set_source_rgba(0.05, 0.05, 0.06, a); cr.rectangle(x - 48, GROUND - 229, 96, 20); cr.fill()
    d = 70 * ouverte                                                                                          # tiroir ouvert
    cr.set_source_rgba(0.26, 0.26, 0.29, a); cr.rectangle(x - 70 + d * 0.2, GROUND - 160, 140, 22 + d * 0.1); cr.fill()
    cr.set_source_rgba(0.02, 0.02, 0.03, a); cr.rectangle(x - 60 + d * 0.2, GROUND - 156, 120, 12); cr.fill()


def porte_boutique(cr, x, ouverture, a=1.0):
    """Cadre de porte + battant qui pivote (ouverture 0 → 1)."""
    cr.save(); cr.translate(x, GROUND); cr.scale(1.75, 1.75); cr.translate(-x, -GROUND); _porte(cr, x, ouverture, a); cr.restore()


def _porte(cr, x, ouverture, a):
    cr.set_source_rgba(0.16, 0.16, 0.19, a); cr.set_line_width(10); cr.rectangle(x - 90, GROUND - 330, 180, 330); cr.stroke()
    w = 170 * math.cos(ouverture * 1.25)
    cr.set_source_rgba(0.11, 0.11, 0.13, a); cr.rectangle(x - 85, GROUND - 325, w, 325); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.12 * a); cr.rectangle(x - 85 + w - 4, GROUND - 325, 4, 325); cr.fill()
    cr.set_source_rgba(0.45, 0.45, 0.5, a); cr.arc(x - 85 + w * 0.85, GROUND - 165, 6, 0, 2 * math.pi); cr.fill()


def clochette(cr, x, y, t_sonne, t, a=1.0):
    """Clochette qui se balance (pendule amorti) avec une onde lumineuse à chaque sonnerie."""
    ang = 0.0
    for ts in t_sonne:
        if t >= ts: ang += 0.55 * math.exp(-(t - ts) * 2.2) * math.sin((t - ts) * 14)
    cr.save(); cr.translate(x, y); cr.rotate(ang)
    cr.set_source_rgba(*AMBER, a); cr.set_line_width(4); cr.move_to(0, 0); cr.line_to(0, 26); cr.stroke()
    cr.move_to(-26, 70); cr.curve_to(-26, 30, -14, 22, 0, 22); cr.curve_to(14, 22, 26, 30, 26, 70); cr.close_path(); cr.fill()
    cr.arc(0, 76, 7, 0, 2 * math.pi); cr.fill(); cr.restore()
    for ts in t_sonne:                                                              # onde lumineuse
        dt = t - ts
        if 0 <= dt < 0.9:
            cr.set_source_rgba(*AMBER, 0.55 * (1 - dt / 0.9) * a); cr.set_line_width(3)
            cr.arc(x, y + 50, 40 + dt * 160, 0, 2 * math.pi); cr.stroke()


# ---------------------------------------------------------------- texte (PIL)
def wrap(text, f, maxw):
    lignes, cur = [], ""
    for w in text.split(" "):
        test = (cur + " " + w).strip()
        if f.getlength(test) <= maxw: cur = test
        else: lignes.append(cur); cur = w
    return lignes + [cur] if cur else lignes


def texte(im, s, x, y, size, col=WHITE, a=1.0, n=None, anchor="mm", weight="ExtraBold", curseur=False, t=0.0):
    """Texte monospace en capitales ; n = nombre de caractères déjà tapés (effet machine à écrire)."""
    if a <= 0.01: return
    s = s.upper(); vis = s if n is None else s[:max(0, int(n))]
    if curseur and n is not None and n < len(s) + 6 and (t * 2) % 1 < 0.6: vis += "▌"
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    c = tuple(int(v * 255) for v in col)
    d.text((x, y), vis, font=font(size, weight), fill=c + (int(255 * a),), anchor=anchor)
    im.alpha_composite(lay)


def paragraphe(im, s, x, y, size, maxw, col=WHITE, a=1.0, n=None, t=0.0, interligne=1.32):
    s = s.upper(); lignes = wrap(s, font(size), maxw); reste = len(s) if n is None else n
    for k, ln in enumerate(lignes):
        texte(im, ln, x, y + k * size * interligne, size, col, a, min(len(ln), reste) if n is not None else None, "lm",
              curseur=(n is not None and 0 <= reste <= len(ln)), t=t)
        reste -= len(ln) + 1
    return y + len(lignes) * size * interligne


def etiquette(im, s, x, y, col, a=1.0, size=30):
    """Pastille : texte noir sur la couleur du suspect."""
    if a <= 0.01: return
    f = font(size); w = f.getlength(s.upper()) + 40
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    c = tuple(int(v * 255) for v in col)
    d.rounded_rectangle((x - w / 2, y - size * 0.85, x + w / 2, y + size * 0.85), radius=8, fill=c + (int(255 * a),))
    d.text((x, y), s.upper(), font=f, fill=(8, 8, 10, int(255 * a)), anchor="mm")
    im.alpha_composite(lay)


# ---------------------------------------------------------------- image finale (grain + vignette)
_rng = np.random.default_rng(7)
GRAIN = [(_rng.normal(0, 4.0, (H, W, 1))).astype(np.float32) for _ in range(4)]
yy, xx = np.mgrid[0:H, 0:W]
VIGNETTE = (1 - 0.55 * np.clip(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.55) / (H * 0.62)) ** 2, 0, 1))[..., None].astype(np.float32)


def finir(surf, im_txt, i):
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data())[..., [2, 1, 0]].astype(np.float32)
    a = a * VIGNETTE + GRAIN[0]                                       # grain fixe : fichier 10 fois plus léger
    base = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    base.alpha_composite(im_txt)
    return base.convert("RGB").tobytes()


# ---------------------------------------------------------------- scènes de la démo (enquête n°7)
SUSPECTS = [("LE BOULANGER", "toque", CYAN, "À 6 h 45, j'ai entendu la clochette : c'était la cliente qui entrait."),
            ("LE LIVREUR", "casquette", AMBER, "Je suis entré à 6 h 42 pour poser la farine, et ressorti à 6 h 44."),
            ("LA CLIENTE", "queue", CRIMSON, "Je suis entrée à 6 h 45, et je n'ai pas bougé : j'attends mes croissants.")]


def sac(cr, main, a):
    cr.set_source_rgba(0.85, 0.82, 0.74, a); cr.rectangle(main[0] - 22, main[1] - 6, 44, 52); cr.fill()


def scene_accroche(t, cr, im):
    fond(cr); projecteur(cr, 470, AMBER, 1.0, 300, t); caisse(cr, 470, 1.0, 0.6 + 0.4 * ease(t / 0.8))
    ombre(cr, 470, 1, 200)
    texte(im, "ENQUÊTE N°7  //  BOULANGERIE", 110, 300, 30, (0.6, 0.6, 0.62), 1.0, anchor="lm")
    texte(im, "LA CAISSE A DISPARU.", 110, 420, 64, WHITE, 1.0, anchor="lm")
    paragraphe(im, "La clochette, elle, ne ment pas.", 110, 520, 46, 780, AMBER, 1.0, n=(t - 0.6) * 24, t=t)
    etiquette(im, "VIDE !", 470, GROUND - 400, AMBER, ease((t - 0.8) / 0.3), 30)


T_SON = [1.6, 4.4]                                                               # les 2 sonneries de la scène 2


def scene_clochette(t, cr, im):
    fond(cr); px = 300
    projecteur(cr, px, (1, 1, 1), 0.8, 230, t); projecteur(cr, 700, AMBER, 0.35, 200, t)
    caisse(cr, 700, 0.8, 0.0)
    ouv = sum(math.exp(-((t - ts) / 0.45) ** 2) for ts in T_SON)
    porte_boutique(cr, px, min(1, ouv)); clochette(cr, px, GROUND - 330 * 1.75 - 95, T_SON, t)
    for k, (t0, x0) in enumerate([(0.2, -60), (3.0, -60)]):                       # 2 silhouettes anonymes entrent
        tt = t - t0
        if 0 <= tt < 3.2:
            hx, bob, pieds, bras, _ = marche(x0, 150, tt, 1)
            if hx > W - 40: continue
            J = pose(hx, 1, t, pieds, bob, bras); ombre(cr, hx, 0.8)
            stickman(cr, J, (0.55, 0.55, 0.6), 0.85 if hx < px + 10 else 0.6)
    n = sum(1 for ts in T_SON if t >= ts)
    texte(im, "1 OUVERTURE = 1 SONNERIE", 110, 330, 40, WHITE, ease(t / 0.4), anchor="lm")
    texte(im, "ENTRER OU SORTIR : ÇA SONNE.", 110, 390, 30, (0.6, 0.6, 0.62), ease((t - 0.4) / 0.4), anchor="lm")
    texte(im, "6 H 40 → 6 H 50", 600, 520, 30, (0.6, 0.6, 0.62), ease((t - 0.8) / 0.4), anchor="mm")
    texte(im, f"SONNERIES : {n}", 600, 600, 58, AMBER, ease((t - 0.8) / 0.4), anchor="mm")
    if t > 5.4: texte(im, "PAS UNE DE PLUS.", 600, 670, 30, WHITE, ease((t - 5.4) / 0.3), anchor="mm")


def scene_suspect(k):
    nom, acc, col, dit = SUSPECTS[k]

    def f(t, cr, im):
        fond(cr); cible = 470; projecteur(cr, cible, col, ease(t / 0.5), 250, t)
        d_marche = 1.5; v = (W + 60 - cible) / d_marche
        if t < d_marche:
            hx, bob, pieds, bras, _ = marche(W + 60, v * (1 - 0.0), t, -1)
            hx = max(hx, cible); J = pose(hx, -1, t, pieds, bob, bras)
        else:
            hx = cible; g = ease((t - d_marche - 0.2) / 0.4); J = pose(hx, -1, t, geste=g)
        ombre(cr, hx); stickman(cr, J, col, 1.0, acc, -1, porte=sac if acc == "casquette" and t < d_marche + 0.3 else None)
        texte(im, f"SUSPECT {k + 1}/3", 110, 300, 28, (0.6, 0.6, 0.62), 1.0, anchor="lm")
        etiquette(im, nom, 110 + font(32).getlength(nom) / 2 + 20, 360, col, ease(t / 0.3), 32)
        paragraphe(im, "« " + dit + " »", 110, 460, 42, 800, WHITE, 1.0, n=(t - 0.5) * 30, t=t)
    return f


def scene_fin(t, cr, im):
    fond(cr); xs = [230, 470, 710]
    for k, (nom, acc, col, _) in enumerate(SUSPECTS):
        a = ease((t - 0.2 * k) / 0.4); projecteur(cr, xs[k], col, a * 0.8, 150, t)
        if a > 0:
            ombre(cr, xs[k], a, 70); stickman(cr, pose(xs[k], 1 if k < 1 else -1, t + k), col, a, acc, 1 if k < 1 else -1)
            etiquette(im, nom, xs[k], GROUND + 50 + (k % 2) * 50, col, a, 24)
    texte(im, "UN SEUL MENT.", 110, 330, 56, WHITE, ease((t - 0.6) / 0.4), anchor="lm")
    texte(im, "QUI ?", 110, 430, 110, CRIMSON, ease((t - 1.3) / 0.3), anchor="lm")
    texte(im, "ÉCRIS SON NOM EN COMMENTAIRE", 110, 540, 32, AMBER, ease((t - 2.0) / 0.4), anchor="lm")


SCENES = [("accroche", scene_accroche, 3.8), ("clochette", scene_clochette, 7.0)] + \
         [(f"suspect{k + 1}", scene_suspect(k), 5.6) for k in range(3)] + [("fin", scene_fin, 4.6)]


def frame(fn, t, i):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(surf)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fn(t, cr, im); surf.flush()
    return finir(surf, im, i)


# ---------------------------------------------------------------- son (synthétisé, discret)
def son(total, marques):
    n = int(total * SR); a = np.zeros(n, np.float32); tt = np.arange(int(1.6 * SR)) / SR
    ding = sum(m * np.sin(2 * math.pi * f * tt) for f, m in ((1760, 1), (2637, 0.5), (4186, 0.25))) * np.exp(-tt * 3.2)
    pas = np.random.default_rng(1).normal(0, 1, int(0.06 * SR)) * np.exp(-np.arange(int(0.06 * SR)) / SR * 60)
    for kind, t0 in marques:
        s = ding * 0.16 if kind == "ding" else pas * 0.05
        i0 = int(t0 * SR); a[i0:i0 + len(s)] += s[:max(0, n - i0)]
    return np.clip(a, -1, 1)


def main():
    out = os.path.join(HERE, "..", "videos", "demo_stickman_articule.mp4"); tmp = "/tmp/stick_da"; os.makedirs(tmp, exist_ok=True)
    seules = sys.argv[1:]
    if seules and seules[0] == "--images":                                         # aperçu : quelques images clés
        for nom, fn, d in SCENES:
            for t in (0.0, d * 0.5, d - 0.2):
                Image.frombytes("RGB", (W, H), frame(fn, t, 0)).save(f"{tmp}/{nom}_{t:.1f}.png")
        print(tmp); return
    parts, marques, t_abs = [], [], 0.0
    for nom, fn, d in SCENES:
        p = f"{tmp}/{nom}.mp4"; part = p + ".part.mp4"; nf = int(round(d * FPS))
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", part], stdin=subprocess.PIPE)
        for i in range(nf): ff.stdin.write(frame(fn, i / FPS, i))
        ff.stdin.close(); assert ff.wait() == 0; os.replace(part, p); parts.append(p)
        if nom == "clochette": marques += [("ding", t_abs + ts) for ts in T_SON]
        t_abs += nf / FPS
    with open(f"{tmp}/liste.txt", "w") as f: f.writelines(f"file '{p}'\n" for p in parts)
    a = son(t_abs, marques); wav = f"{tmp}/son.wav"
    with wave.open(wav, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/liste.txt", "-i", wav,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", out + ".part.mp4"], check=True)
    os.replace(out + ".part.mp4", out); print(out, round(t_abs, 1), "s")


if __name__ == "__main__":
    main()
