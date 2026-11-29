"""Catalogue des décors et personnages des enquêtes Enigmatik (style personnages en couleur, fond violet).

DÉCORS (champ "decor" du contenu) : chacun a un extérieur (plan "lieu") et un objet volé (plan "objet").
  musee        → façade à colonnes     / diamant dans une vitrine
  train        → wagon de nuit         / mallette dans le porte-bagages
  hotel        → immeuble éclairé      / coffre-fort de chambre (liasse de billets)
  bateau       → yacht sur la mer      / collier de perles sur un coussin
  boulangerie  → devanture à store     / caisse enregistreuse (billets)
PERSONNAGES (champ "acc" des suspects) : gardien, menage, guide (déjà dans style_baton) +
  controleur, voyageuse, chef, serveur, touriste, capitaine, marin, boulanger, livreur, patronne,
  secretaire, jardinier, cliente, receptionniste, musicien.
"""
import math
import cairo
import style_baton as B
from style_baton import W, GROUND, GOLD

DECORS = ["musee", "train", "hotel", "bateau", "boulangerie"]
OBJET = {"musee": "le diamant", "train": "la mallette", "hotel": "l'argent du coffre", "bateau": "le collier", "boulangerie": "la caisse"}
ENSEIGNE = {"hotel": "HÔTEL", "boulangerie": "BOULANGERIE"}

SIL, SIL2 = B.SIL, B.SIL2
LUMIERE = (1.0, 0.84, 0.3)


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()


# ---------------- extérieurs ----------------
def exterieur(cr, decor, t, a=1.0):
    """Dessine l'extérieur ; renvoie le texte d'enseigne éventuel et sa position (pour le calque texte)."""
    if decor == "musee":
        B.musee(cr, 540, GROUND, a); return None
    if decor == "train":
        cr.set_source_rgba(1, 1, 1, 0.08 * a); cr.arc(880, 330, 70, 0, 2 * math.pi); cr.fill()                 # lune
        cr.set_source_rgba(0.5, 0.4, 0.7, a); cr.set_line_width(6)
        for y in (GROUND - 8, GROUND - 26): cr.move_to(0, y); cr.line_to(W, y); cr.stroke()
        for x in range(-20, W, 70): cr.rectangle(x, GROUND - 32, 30, 30); cr.fill()
        cr.set_source_rgba(*SIL2, a); rrect(cr, 60, GROUND - 470, 960, 400, 46); cr.fill()
        cr.set_source_rgba(*SIL, a); rrect(cr, 60, GROUND - 470, 960, 70, 36); cr.fill()
        for k in range(5):
            cr.set_source_rgba(*LUMIERE, (0.75 + 0.1 * math.sin(t * 2 + k)) * a); rrect(cr, 110 + k * 182, GROUND - 370, 130, 120, 18); cr.fill()
        cr.set_source_rgba(1.0, 0.42, 0.42, a); cr.rectangle(60, GROUND - 210, 960, 16); cr.fill()
        cr.set_source_rgba(0.12, 0.08, 0.2, a)
        for x in (200, 330, 750, 880): cr.arc(x, GROUND - 60, 38, 0, 2 * math.pi); cr.fill()
        return None
    if decor == "hotel":
        cr.set_source_rgba(*SIL2, a); cr.rectangle(220, GROUND - 820, 640, 820); cr.fill()
        cr.set_source_rgba(*SIL, a); cr.rectangle(200, GROUND - 840, 680, 40); cr.fill()
        for r in range(5):
            for col in range(4):
                lit = (r * 4 + col) % 3 != 1
                cr.set_source_rgba(*(LUMIERE if lit else (0.2, 0.13, 0.32)), (0.85 if lit else 1) * a)
                rrect(cr, 270 + col * 145, GROUND - 760 + r * 120, 90, 80, 10); cr.fill()
        cr.set_source_rgba(*LUMIERE, 0.9 * a); rrect(cr, 480, GROUND - 150, 120, 150, 14); cr.fill()
        cr.set_source_rgba(1.0, 0.42, 0.42, a); rrect(cr, 400, GROUND - 900, 280, 70, 35); cr.fill()
        return ("HÔTEL", 540, GROUND - 865)
    if decor == "bateau":
        cr.set_source_rgba(1, 1, 1, 0.08 * a); cr.arc(220, 360, 60, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(0.2, 0.3, 0.6, a); cr.rectangle(0, GROUND - 150, W, 150); cr.fill()               # mer
        cr.set_source_rgba(*SIL2, a)
        cr.move_to(120, GROUND - 330); cr.line_to(980, GROUND - 330); cr.line_to(900, GROUND - 170); cr.line_to(190, GROUND - 170); cr.close_path(); cr.fill()
        cr.set_source_rgba(1.0, 0.95, 0.88, a); cr.rectangle(150, GROUND - 300, 790, 14); cr.fill()
        cr.set_source_rgba(*SIL, a); rrect(cr, 330, GROUND - 480, 440, 160, 30); cr.fill(); rrect(cr, 430, GROUND - 570, 240, 100, 24); cr.fill()
        for k in range(4):
            cr.set_source_rgba(*LUMIERE, 0.85 * a); cr.arc(390 + k * 105, GROUND - 400, 24, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(0.35, 0.45, 0.75, a); cr.set_line_width(5)
        for k in range(8):
            y = GROUND - 120 + (k % 3) * 40; x = (k * 170 + t * 30) % (W + 200) - 100
            cr.move_to(x, y); cr.curve_to(x + 30, y - 12, x + 60, y - 12, x + 90, y); cr.stroke()
        return None
    if decor == "boulangerie":
        cr.set_source_rgba(*SIL2, a); cr.rectangle(200, GROUND - 640, 680, 640); cr.fill()
        for k in range(8):                                                                                  # store rayé
            cr.set_source_rgba(*((1.0, 0.42, 0.42) if k % 2 == 0 else (1.0, 0.95, 0.88)), a)
            x0 = 180 + k * 90; cr.move_to(x0, GROUND - 520); cr.line_to(x0 + 90, GROUND - 520); cr.line_to(x0 + 100, GROUND - 430); cr.line_to(x0 - 10, GROUND - 430); cr.close_path(); cr.fill()
        cr.set_source_rgba(*LUMIERE, 0.85 * a); rrect(cr, 250, GROUND - 400, 380, 300, 16); cr.fill()
        cr.set_source_rgba(0.75, 0.5, 0.25, a)                                                              # pains en vitrine
        for k in range(3): cr.save(); cr.translate(330 + k * 110, GROUND - 160); cr.scale(1.6, 0.7); cr.arc(0, 0, 30, 0, 2 * math.pi); cr.restore(); cr.fill()
        cr.set_source_rgba(*SIL, a); rrect(cr, 680, GROUND - 330, 140, 330, 12); cr.fill()
        return ("BOULANGERIE", 540, GROUND - 585)
    raise ValueError(f"décor inconnu : {decor}")


# ---------------- intérieurs + objet ----------------
def objet_item(cr, decor, x, y, a, pointilles=False, t=0.0):
    """L'objet précieux lui-même ; en pointillés = disparu."""
    if pointilles: cr.set_dash([14, 10]); cr.set_line_width(5); cr.set_source_rgba(*GOLD, 0.9 * a)
    else: cr.set_source_rgba(*GOLD, a)
    act = cr.stroke if pointilles else cr.fill
    if decor == "musee":
        cr.move_to(x - 52, y - 18); cr.line_to(x - 26, y - 44); cr.line_to(x + 26, y - 44); cr.line_to(x + 52, y - 18); cr.line_to(x, y + 50); cr.close_path(); act()
    elif decor == "train":
        if not pointilles: cr.set_source_rgba(0.6, 0.36, 0.2, a)
        rrect(cr, x - 80, y - 50, 160, 100, 14); act()
        if not pointilles:
            cr.set_source_rgba(*GOLD, a); cr.rectangle(x - 60, y - 6, 20, 14); cr.fill(); cr.rectangle(x + 40, y - 6, 20, 14); cr.fill()
            cr.set_source_rgba(0.45, 0.26, 0.14, a); cr.set_line_width(10); cr.arc(x, y - 52, 26, math.pi, 2 * math.pi); cr.stroke()
    elif decor in ("hotel", "boulangerie"):
        if not pointilles: cr.set_source_rgba(0.38, 0.8, 0.5, a)
        for k in range(3): rrect(cr, x - 60 + k * 6, y - 30 - k * 14, 120, 44, 6); act()
    elif decor == "bateau":
        if pointilles: cr.arc(x, y, 50, 0, 2 * math.pi); cr.stroke()
        else:
            cr.set_source_rgba(1, 0.97, 0.92, a)
            for k in range(18):
                ang = k / 18 * 2 * math.pi; cr.arc(x + 50 * math.cos(ang), y + 40 * math.sin(ang), 9, 0, 2 * math.pi); cr.fill()
    cr.set_dash([])


def interieur(cr, decor, etat, t, a=1.0):
    """Lieu du vol. etat = normal | vide | disparu. Renvoie la position (x, y) de l'objet (pour les étiquettes)."""
    if decor == "musee":
        B.socle(cr, 640, a, 0.0, t); x, y = 640, GROUND - 440
        if etat == "normal": B.socle(cr, 640, a, 1.0, t)
        elif etat == "disparu": objet_item(cr, decor, x, y, a, True)
        return x, y
    if decor == "train":
        cr.set_source_rgba(*SIL, a); cr.rectangle(0, 0, W, 150); cr.fill()
        cr.set_source_rgba(0.12, 0.16, 0.38, a); rrect(cr, 120, 260, 360, 260, 20); cr.fill()                    # fenêtre de nuit
        for k in range(4):                                                                                    # lumières qui défilent
            lx = 120 + ((k * 110 - t * 160) % 360); cr.set_source_rgba(*LUMIERE, 0.8 * a); cr.arc(lx, 430 + (k % 2) * 30, 5, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(0.55, 0.45, 0.75, a); cr.set_line_width(8); rrect(cr, 120, 260, 360, 260, 20); cr.stroke()
        cr.set_source_rgba(0.55, 0.45, 0.75, a); cr.set_line_width(8); cr.move_to(420, GROUND - 610); cr.line_to(980, GROUND - 610); cr.stroke()
        for xx in (460, 940): cr.move_to(xx, GROUND - 610); cr.line_to(xx, GROUND - 680); cr.stroke()
        cr.set_source_rgba(*SIL2, a); rrect(cr, 460, GROUND - 300, 480, 120, 30); cr.fill(); rrect(cr, 860, GROUND - 520, 80, 340, 30); cr.fill()  # banquette
        x, y = 700, GROUND - 664
        if etat != "vide": objet_item(cr, decor, x, y, a, etat == "disparu")
        return x, y
    if decor == "hotel":
        cr.set_source_rgba(*SIL, a); rrect(cr, 480, GROUND - 330, 320, 330, 14); cr.fill()                      # commode
        cr.set_source_rgba(0.45, 0.48, 0.6, a); rrect(cr, 520, GROUND - 600, 240, 270, 16); cr.fill()            # coffre
        cr.set_source_rgba(0.12, 0.1, 0.18, a); rrect(cr, 540, GROUND - 580, 200, 230, 10); cr.fill()
        cr.set_source_rgba(0.6, 0.64, 0.76, a)
        cr.move_to(760, GROUND - 596); cr.line_to(840, GROUND - 570); cr.line_to(840, GROUND - 360); cr.line_to(760, GROUND - 334); cr.close_path(); cr.fill()
        x, y = 640, GROUND - 440
        if etat != "vide": objet_item(cr, decor, x, y, a, etat == "disparu")
        return x, y
    if decor == "bateau":
        cr.set_source_rgba(*SIL2, a)
        for k in range(3): cr.arc(200 + k * 330, 380, 70, 0, 2 * math.pi); cr.fill()                            # hublots
        cr.set_source_rgba(0.25, 0.35, 0.65, a)
        for k in range(3): cr.arc(200 + k * 330, 380, 52, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(*SIL, a); rrect(cr, 460, GROUND - 420, 360, 40, 10); cr.fill(); cr.rectangle(620, GROUND - 380, 40, 380); cr.fill()   # table
        cr.set_source_rgba(0.75, 0.3, 0.45, a); rrect(cr, 560, GROUND - 470, 160, 50, 20); cr.fill()            # coussin
        x, y = 640, GROUND - 520
        if etat != "vide": objet_item(cr, decor, x, y, a, etat == "disparu")
        return x, y
    if decor == "boulangerie":
        cr.set_source_rgba(*SIL2, a); cr.rectangle(300, GROUND - 330, 700, 330); cr.fill()                      # comptoir
        cr.set_source_rgba(*SIL, a); cr.rectangle(280, GROUND - 350, 740, 30); cr.fill()
        cr.set_source_rgba(0.45, 0.48, 0.6, a); rrect(cr, 540, GROUND - 520, 220, 170, 16); cr.fill()            # caisse
        cr.set_source_rgba(0.2, 0.9, 0.6, a); rrect(cr, 580, GROUND - 500, 140, 40, 6); cr.fill()
        cr.set_source_rgba(0.3, 0.32, 0.42, a); rrect(cr, 520, GROUND - 380, 260, 60, 8); cr.fill()            # tiroir ouvert
        x, y = 650, GROUND - 430
        if etat != "vide": objet_item(cr, decor, x, y - 20, a, etat == "disparu")
        return x, y - 20
    raise ValueError(f"décor inconnu : {decor}")


# ---------------- personnages supplémentaires ----------------
PERSOS = {   # nom : (couleur du corps, chapeau, couleur du chapeau, accessoire)
    "controleur": ((0.36, 0.55, 0.98), "casquette", (0.12, 0.2, 0.5), "badge"),
    "voyageuse": ((0.95, 0.55, 0.8), "cheveux", (0.35, 0.2, 0.12), "sac"),
    "chef": ((1.0, 1.0, 1.0), "toque", (1.0, 1.0, 1.0), "tablier"),
    "serveur": ((0.25, 0.25, 0.32), "aucun", None, "noeud"),
    "touriste": ((1.0, 0.75, 0.3), "bob", (0.3, 0.7, 0.9), "appareil"),
    "capitaine": ((0.95, 0.95, 1.0), "capitaine", (1.0, 1.0, 1.0), "badge"),
    "marin": ((0.3, 0.5, 0.95), "beret", (1.0, 1.0, 1.0), "rayures"),
    "boulanger": ((1.0, 0.92, 0.8), "toque", (1.0, 1.0, 1.0), "tablier"),
    "livreur": ((1.0, 0.55, 0.2), "casquette", (0.9, 0.3, 0.2), "sac"),
    "patronne": ((0.6, 0.4, 0.95), "chignon", (0.3, 0.18, 0.1), "collier"),
    "secretaire": ((0.5, 0.8, 0.95), "cheveux", (0.2, 0.12, 0.08), "lunettes"),
    "jardinier": ((0.45, 0.75, 0.35), "paille", (0.95, 0.82, 0.45), "tablier"),
    "cliente": ((0.98, 0.45, 0.5), "cheveux", (0.85, 0.65, 0.3), "sac"),
    "receptionniste": ((0.85, 0.3, 0.35), "aucun", None, "cravate"),
    "musicien": ((0.3, 0.3, 0.45), "beret", (0.15, 0.12, 0.2), "echarpe"),
}


def _accessoire(nom):
    col, chapeau, ccol, extra = PERSOS[nom]

    def dessin(cr, x, hx, hy, hand, s, face, a, gy):
        if ccol: cr.set_source_rgba(*ccol, a)
        if chapeau == "casquette":
            cr.arc(hx, hy - 10 * s, 37 * s, math.pi, 2 * math.pi); cr.fill()
            cr.rectangle(hx - 6 * s if face > 0 else hx - 52 * s, hy - 12 * s, 58 * s, 9 * s); cr.fill()
        elif chapeau == "toque":
            rrect(cr, hx - 30 * s, hy - 90 * s, 60 * s, 62 * s, 22 * s); cr.fill(); cr.rectangle(hx - 34 * s, hy - 36 * s, 68 * s, 12 * s); cr.fill()
        elif chapeau == "capitaine":
            cr.rectangle(hx - 38 * s, hy - 46 * s, 76 * s, 26 * s); cr.fill()
            cr.set_source_rgba(0.12, 0.15, 0.3, a); cr.rectangle(hx - 42 * s, hy - 24 * s, 84 * s, 8 * s); cr.fill()
            cr.set_source_rgba(*GOLD, a); cr.arc(hx, hy - 34 * s, 7 * s, 0, 2 * math.pi); cr.fill()
        elif chapeau == "beret":
            cr.save(); cr.translate(hx - 4 * s * face, hy - 30 * s); cr.scale(1.3, 0.55); cr.arc(0, 0, 34 * s, 0, 2 * math.pi); cr.restore(); cr.fill()
        elif chapeau == "bob":
            cr.arc(hx, hy - 14 * s, 34 * s, math.pi, 2 * math.pi); cr.fill(); cr.rectangle(hx - 48 * s, hy - 16 * s, 96 * s, 9 * s); cr.fill()
        elif chapeau == "paille":
            cr.save(); cr.translate(hx, hy - 24 * s); cr.scale(1.0, 0.25); cr.arc(0, 0, 62 * s, 0, 2 * math.pi); cr.restore(); cr.fill()
            cr.arc(hx, hy - 24 * s, 30 * s, math.pi, 2 * math.pi); cr.fill()
        elif chapeau == "cheveux":
            cr.arc(hx, hy - 6 * s, 39 * s, math.pi * 0.95, math.pi * 2.05); cr.fill()
            cr.rectangle(hx - 39 * s, hy - 8 * s, 14 * s, 48 * s); cr.fill(); cr.rectangle(hx + 25 * s, hy - 8 * s, 14 * s, 48 * s); cr.fill()
        elif chapeau == "chignon":
            cr.arc(hx, hy - 8 * s, 38 * s, math.pi, 2 * math.pi); cr.fill(); cr.arc(hx - 10 * s * face, hy - 48 * s, 18 * s, 0, 2 * math.pi); cr.fill()
        cy = gy - 225 * s
        if extra == "badge": cr.set_source_rgba(*GOLD, a); cr.arc(x + 14 * s * face, cy, 8 * s, 0, 2 * math.pi); cr.fill()
        elif extra == "tablier": cr.set_source_rgba(1, 1, 1, 0.9 * a); rrect(cr, x - 24 * s, gy - 230 * s, 48 * s, 80 * s, 8 * s); cr.fill()
        elif extra == "noeud":
            cr.set_source_rgba(1, 1, 1, a); cr.move_to(x - 16 * s, gy - 268 * s); cr.line_to(x + 16 * s, gy - 256 * s); cr.line_to(x + 16 * s, gy - 268 * s); cr.line_to(x - 16 * s, gy - 256 * s); cr.close_path(); cr.fill()
        elif extra == "cravate":
            cr.set_source_rgba(*GOLD, a); cr.move_to(x - 7 * s, gy - 266 * s); cr.line_to(x + 7 * s, gy - 266 * s); cr.line_to(x + 9 * s, gy - 200 * s); cr.line_to(x, gy - 188 * s); cr.line_to(x - 9 * s, gy - 200 * s); cr.close_path(); cr.fill()
        elif extra == "sac":
            cr.set_source_rgba(0.55, 0.3, 0.2, a); rrect(cr, hand[0] - 24 * s, hand[1], 48 * s, 40 * s, 8 * s); cr.fill()
        elif extra == "appareil":
            cr.set_source_rgba(0.15, 0.15, 0.2, a); rrect(cr, x - 22 * s, cy - 10 * s, 44 * s, 30 * s, 6 * s); cr.fill()
            cr.set_source_rgba(0.6, 0.75, 0.95, a); cr.arc(x, cy + 5 * s, 9 * s, 0, 2 * math.pi); cr.fill()
        elif extra == "rayures":
            cr.set_source_rgba(1, 1, 1, 0.9 * a)
            for k in range(3): cr.rectangle(x - 28 * s, gy - 245 * s + k * 26 * s, 56 * s, 8 * s); cr.fill()
        elif extra == "collier":
            cr.set_source_rgba(*GOLD, a); cr.set_line_width(5 * s); cr.arc(x, gy - 268 * s, 20 * s, 0.15 * math.pi, 0.85 * math.pi); cr.stroke()
        elif extra == "lunettes":
            cr.set_source_rgba(0.1, 0.06, 0.16, a); cr.set_line_width(4 * s)
            for ex in (-9, 11): cr.arc(hx + (ex + 6) * s * face, hy, 13 * s, 0, 2 * math.pi); cr.stroke()
        elif extra == "echarpe":
            cr.set_source_rgba(1.0, 0.42, 0.42, a); cr.set_line_width(12 * s); cr.move_to(x - 22 * s, gy - 262 * s); cr.line_to(x + 22 * s, gy - 262 * s); cr.stroke()
    return col, dessin


for _n in PERSOS:
    _c, _d = _accessoire(_n); B.TEINTE[_n] = _c; B.EXTRA_ACCS[_n] = _d

COULEUR_ETIQUETTE = {k: tuple(int(c * 255) for c in v) for k, v in B.TEINTE.items() if k}
