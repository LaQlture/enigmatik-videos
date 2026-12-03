"""Enquête Enigmatik — DA « stickman articulé » (validée le 03/12).

Même JSON, même texte lu et même découpage de la voix que enquete_baton.py ; seul le dessin change :
fond noir mat, stickmen blancs articulés (pieds posés en cinématique inverse), projecteurs, liseré de couleur
par suspect (bleu / vert / rouge selon la PLACE), typographie monospace, et en plus :
  1. sous-titres mot à mot (le mot prononcé s'allume) — calés sur la transcription de la voix ;
  2. frise de l'heure avant la question finale (champ "frise", sinon les 3 alibis en bref) ;
  3. l'inspecteur (chapeau + trench, liseré DORÉ réservé) ouvre et ferme chaque enquête ;
  4. chaque suspect fait une action liée à son alibi (champ "action" : comptoir, plateau, tabouret, sac,
     petrit, montre, telephone) ;
  5. silhouettes variées (taille + accessoire selon le rôle) ;
  6. caméra douce (léger zoom sur l'objet à l'ouverture, sur le suspect qui parle) ;
  7. tampon « DISPARU » rouge sur l'objet dès la 1re image ;
  8. la fin se fond dans la 1re image (la vidéo boucle) ;
  9. bruits très discrets seulement quand l'histoire en a besoin (pas, clochette, tampon).

python3 pipeline/enquete_stick.py contenu/<date>_enquete.json [--images]
Sans "audio" dans le JSON : aperçu muet (durées estimées), aucune voix générée.
"""
import json, math, os, re, subprocess, sys
import cairo
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stick_da as S
S.GROUND = 1250                                             # sol plus haut : les sous-titres passent sous les pieds
from stick_da import W, H, FPS, L, ik, limb, marche, ombre, projecteur, font, ease, eout, clamp
from enquete_baton import EnqueteBaton, MIN_DUR
from enquete_audio import aligner, point_calme, charger_mots, _tokens
from common import Track, load, SR

GROUND = S.GROUND
SUB_Y = GROUND + 75                                         # sous-titres mot à mot, sous le sol, au-dessus de la légende TikTok
WHITE = (0.96, 0.96, 0.94)
GOLD = (1.0, 0.80, 0.33)                                    # réservé à l'inspecteur
ROUGE = (0.93, 0.20, 0.24)
PAL = [(0.30, 0.82, 1.0), (0.36, 0.95, 0.62), (1.0, 0.36, 0.42)]   # suspects : par PLACE, jamais par rôle
GRIS = (0.55, 0.55, 0.58)
XF = 0.25
SAFE_X0, SAFE_X1 = 100, 880                                 # texte dans la zone visible de TikTok

# rôle → (accessoires, taille)
ROLES = {"receptionniste": (["chignon", "foulard"], 0.95), "serveur": (["noeud"], 1.02), "touriste": (["lunettes", "appareil"], 0.97),
         "boulanger": (["toque"], 1.04), "livreur": (["casquette"], 1.0), "cliente": (["queue"], 0.94),
         "gardien": (["kepi"], 1.05), "menage": (["bandana"], 0.93), "guide": (["lunettes"], 1.0),
         "controleur": (["kepi"], 1.02), "musicien": (["chapeau_rond"], 0.98), "voyageuse": (["chignon"], 0.95),
         "capitaine": (["kepi"], 1.04), "chef": (["toque"], 1.0), "marin": (["beret"], 0.97), "patronne": (["chignon"], 0.96),
         "secretaire": (["lunettes", "chignon"], 0.95), "jardinier": (["chapeau_rond"], 1.03)}
ACTION_ROLE = {"receptionniste": "comptoir", "serveur": "plateau", "touriste": "tabouret", "boulanger": "petrit", "livreur": "sac",
               "cliente": "montre", "gardien": "montre", "menage": "telephone", "guide": "telephone", "controleur": "montre",
               "musicien": "tabouret", "voyageuse": "tabouret", "capitaine": "montre", "chef": "petrit", "marin": "montre"}
NOMS_DECOR = {"hotel": "LE PALACE", "boulangerie": "LA BOULANGERIE", "musee": "LE MUSÉE", "train": "LE TRAIN DE NUIT", "bateau": "LE YACHT"}


# =========================================================== personnage
def squelette(hx, face, t, pieds=None, bob=0.0, hip_y=None, mains=None, bras=None, geste=0.0, lean=0.06):
    """Articulations. mains = [cible main arrière, cible main avant] (None = bras libre, en cinématique directe)."""
    hy = GROUND - (L["thigh"] + L["shin"]) * 0.93 + bob if hip_y is None else hip_y
    if pieds is None:
        hy += 2.5 * math.sin(t * 2.2) if hip_y is None else 0
        pieds = [(hx - 26 * face, GROUND), (hx + 24 * face, GROUND)]
    hip = (hx, hy)
    sh = (hx + face * math.sin(lean) * L["torso"], hy - math.cos(lean) * L["torso"])
    neck = (sh[0] + face * 4, sh[1] - L["neck"]); head = (neck[0] + face * 3, neck[1] - L["head"])
    genoux = [ik(hip, p, L["thigh"], L["shin"], face) for p in pieds]
    if bras is None: bras = [0.10 * face + 0.03 * math.sin(t * 2.2), -0.12 * face]
    arms = []
    for i in (0, 1):
        if mains and mains[i] is not None:
            e = ik(sh, mains[i], L["uarm"], L["farm"], -face); arms.append((e, mains[i]))
        else:
            a1, a2 = bras[i], 0.35 * face
            if i == 1 and geste > 0:
                a1 = a1 * (1 - geste) + geste * face * (0.75 + 0.10 * math.sin(t * 5))
                a2 = a2 * (1 - geste) + geste * face * (1.25 + 0.30 * math.sin(t * 3.7))
            arms.append(limb(sh, a1, a2, L["uarm"], L["farm"]))
    return dict(hip=hip, sh=sh, neck=neck, head=head, pieds=pieds, genoux=genoux, arms=arms)


def _trait(cr, pts, col, lw, a):
    cr.set_source_rgba(*col, a); cr.set_line_width(lw); cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    cr.stroke()


def accessoire(cr, nom, J, face, a, accent):
    hx, hy = J["head"]; r = L["head"]; cr.set_source_rgba(*WHITE, a)
    if nom == "toque":
        cr.rectangle(hx - 28, hy - r - 50, 56, 44); cr.fill()
        for dx in (-20, 0, 20): cr.arc(hx + dx, hy - r - 52, 19, 0, 2 * math.pi); cr.fill()
    elif nom == "casquette":
        cr.arc(hx, hy - 6, r + 2, math.pi, 2 * math.pi); cr.fill(); cr.rectangle(hx + (0 if face > 0 else -r - 38), hy - 14, r + 38, 10); cr.fill()
    elif nom == "kepi":
        cr.rectangle(hx - r - 2, hy - r - 26, 2 * r + 4, 30); cr.fill(); cr.rectangle(hx + (0 if face > 0 else -r - 34), hy - 2 - r + 22, r + 34, 9); cr.fill()
        cr.set_source_rgba(*accent, a); cr.rectangle(hx - r - 2, hy - r - 6, 2 * r + 4, 6); cr.fill()
    elif nom == "beret":
        cr.save(); cr.translate(hx - face * 6, hy - r + 2); cr.scale(1.35, 0.55); cr.arc(0, 0, r, math.pi, 2 * math.pi); cr.restore(); cr.fill()
    elif nom == "chapeau_rond":
        cr.rectangle(hx - r - 18, hy - r + 4, 2 * r + 36, 8); cr.fill(); cr.rectangle(hx - r + 6, hy - r - 30, 2 * r - 12, 36); cr.fill()
    elif nom == "chignon":
        cr.arc(hx - face * (r - 4), hy - r + 4, 17, 0, 2 * math.pi); cr.fill()
    elif nom == "queue":
        cr.arc(hx - face * (r + 10), hy - 12, 18, 0, 2 * math.pi); cr.fill()
    elif nom == "bandana":
        cr.arc(hx, hy - 4, r + 3, math.pi * 1.05, math.pi * 1.95); cr.fill()
        cr.move_to(hx - face * r, hy - 8); cr.line_to(hx - face * (r + 26), hy + 4); cr.line_to(hx - face * (r + 6), hy + 10); cr.close_path(); cr.fill()
    elif nom == "lunettes":
        cr.set_source_rgba(0.06, 0.06, 0.08, a); cr.set_line_width(5)
        cr.arc(hx + face * 14, hy - 2, 9, 0, 2 * math.pi); cr.stroke(); cr.move_to(hx + face * 4, hy - 2); cr.line_to(hx - face * 16, hy - 6); cr.stroke()
    elif nom == "noeud":
        nx, ny = J["neck"]
        cr.move_to(nx, ny + 4); cr.line_to(nx - 16, ny - 6); cr.line_to(nx - 16, ny + 14); cr.close_path(); cr.fill()
        cr.move_to(nx, ny + 4); cr.line_to(nx + 16, ny - 6); cr.line_to(nx + 16, ny + 14); cr.close_path(); cr.fill()
    elif nom == "foulard":
        nx, ny = J["neck"]; cr.set_source_rgba(*accent, a); cr.arc(nx, ny + 6, 13, 0, 2 * math.pi); cr.fill()
    elif nom == "appareil":
        sx, sy = J["sh"]; cr.set_source_rgba(0.12, 0.12, 0.14, a); cr.rectangle(sx + face * 8 - 18, sy + 50, 36, 26); cr.fill()
        cr.set_source_rgba(*WHITE, a); cr.set_line_width(3); cr.arc(sx + face * 8, sy + 63, 8, 0, 2 * math.pi); cr.stroke()


def personnage(cr, J, accent, face, a=1.0, accs=(), echelle=1.0, trench=False, tenu=None):
    """Dessine un stickman articulé : halo coloré, membres arrière plus sombres, (trench), tête, accessoires."""
    if a <= 0.01: return
    cr.save(); fx = (J["pieds"][0][0] + J["pieds"][1][0]) / 2
    cr.translate(fx, GROUND); cr.scale(echelle, echelle); cr.translate(-fx, -GROUND)
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    hip, sh, neck, head = J["hip"], J["sh"], J["neck"], J["head"]
    jambes = [[hip, J["genoux"][k], J["pieds"][k]] for k in (0, 1)]
    bras = [[sh, J["arms"][k][0], J["arms"][k][1]] for k in (0, 1)]
    tronc = [hip, sh, neck]
    for w, al in ((60, 0.05), (42, 0.08), (29, 0.12)):
        for m in jambes + bras + [tronc]: _trait(cr, m, accent, w, al * a)
        cr.set_source_rgba(*accent, al * a); cr.arc(head[0], head[1], L["head"] + w / 2, 0, 2 * math.pi); cr.fill()
    back = tuple(c * 0.62 for c in WHITE)
    _trait(cr, jambes[0], back, 20, a); _trait(cr, bras[0], back, 18, a); _trait(cr, jambes[1], WHITE, 20, a)
    if trench:                                                   # manteau long de l'inspecteur
        g0, g1 = J["genoux"][0], J["genoux"][1]; low = max(g0[1], g1[1]) + 8
        cr.set_source_rgba(0.16, 0.15, 0.14, a)
        cr.move_to(sh[0] - 20, sh[1] - 6); cr.line_to(sh[0] + 20, sh[1] - 6)
        cr.line_to(max(g0[0], g1[0]) + 26, low); cr.line_to(min(g0[0], g1[0]) - 26, low); cr.close_path(); cr.fill()
        cr.set_source_rgba(*accent, 0.8 * a); cr.set_line_width(3)
        cr.move_to(sh[0] + 20 * face, sh[1] - 6); cr.line_to((max if face > 0 else min)(g0[0], g1[0]) + 26 * face, low); cr.stroke()
        _trait(cr, [hip, sh, neck], (0.16, 0.15, 0.14), 26, a)
    else: _trait(cr, tronc, WHITE, 22, a)
    _trait(cr, bras[1], WHITE, 18, a)
    if tenu: tenu(cr, J, a)
    cr.set_source_rgba(*WHITE, a); cr.arc(head[0], head[1], L["head"], 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*accent, 0.85 * a); cr.set_line_width(3.5); mid = math.pi if face > 0 else 0.0
    cr.arc(head[0], head[1], L["head"] - 1.8, mid - 1.1, mid + 1.1); cr.stroke()
    for n in accs: accessoire(cr, n, J, face, a, accent)
    if trench:                                                   # chapeau de l'inspecteur
        hx, hy = head; r = L["head"]; cr.set_source_rgba(0.16, 0.15, 0.14, a)
        cr.rectangle(hx - r - 22, hy - r + 2, 2 * r + 44, 9); cr.fill(); cr.rectangle(hx - r + 4, hy - r - 30, 2 * r - 8, 34); cr.fill()
        cr.set_source_rgba(*accent, a); cr.rectangle(hx - r + 4, hy - r - 6, 2 * r - 8, 6); cr.fill()
    cr.restore()


def inspecteur(cr, x, face, t, a=1.0, pieds=None, bob=0.0, bras=None, geste=0.0):
    J = squelette(x, face, t, pieds, bob, bras=bras, geste=geste, lean=0.04)
    ombre(cr, x, a); personnage(cr, J, GOLD, face, a, echelle=1.06, trench=True)


# =========================================================== accessoires d'action
def table(cr, x, y, w=220, a=1.0):
    cr.set_source_rgba(0.16, 0.16, 0.19, a); cr.rectangle(x - w / 2, y, w, 16); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.10 * a); cr.rectangle(x - w / 2, y, w, 2); cr.fill()
    cr.set_source_rgba(0.12, 0.12, 0.14, a); cr.rectangle(x - w / 2 + 12, y + 16, 14, GROUND - y - 16); cr.fill()
    cr.rectangle(x + w / 2 - 26, y + 16, 14, GROUND - y - 16); cr.fill()


def comptoir(cr, x, a=1.0):
    y = GROUND - 250
    cr.set_source_rgba(0.13, 0.13, 0.16, a); cr.rectangle(x - 150, y, 300, 250); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.10 * a); cr.rectangle(x - 150, y, 300, 3); cr.fill()
    cr.set_source_rgba(*GOLD, 0.25 * a); cr.rectangle(x - 150, y + 40, 300, 2); cr.fill()


def tabouret(cr, x, a=1.0):
    y = GROUND - 205
    cr.set_source_rgba(0.2, 0.2, 0.23, a); cr.rectangle(x - 45, y, 90, 14); cr.fill()
    cr.set_source_rgba(0.13, 0.13, 0.15, a); cr.set_line_width(8); cr.move_to(x - 30, y + 14); cr.line_to(x - 44, GROUND); cr.stroke()
    cr.move_to(x + 30, y + 14); cr.line_to(x + 44, GROUND); cr.stroke()


def pose_action(action, hx, face, t, parle):
    """Squelette + objets pour l'action liée à l'alibi. Renvoie (J, avant, apres) : décor dessiné avant/après le perso."""
    g = 0.6 * parle
    if action == "comptoir":
        y = GROUND - 250; wob = 6 * math.sin(t * 3)
        J = squelette(hx, face, t, mains=[(hx + face * 70, y - 2), (hx + face * (95 + wob), y - 2)])
        return J, None, (lambda cr, a: comptoir(cr, hx + face * 150, a))
    if action == "plateau":
        J0 = squelette(hx, face, t); sh = J0["sh"]; main = (sh[0] + face * 46, sh[1] - 30 + 3 * math.sin(t * 2))
        J = squelette(hx, face, t, mains=[None, main], geste=0)
        def plat(cr, J, a):
            hx2, hy2 = J["arms"][1][1]; cr.set_source_rgba(0.85, 0.85, 0.82, a); cr.rectangle(hx2 - 55, hy2 - 8, 110, 7); cr.fill()
            cr.arc(hx2 - 20, hy2 - 22, 13, 0, 2 * math.pi); cr.fill(); cr.rectangle(hx2 + 14, hy2 - 40, 10, 32); cr.fill()
        return J, None, None, plat
    if action == "tabouret":
        hip_y = GROUND - 205 - 18; pieds = [(hx + face * 70, GROUND), (hx + face * 95, GROUND)]
        J0 = squelette(hx, face, t, pieds=pieds, hip_y=hip_y); sh = J0["sh"]
        verre = (sh[0] + face * 60, sh[1] + 40 - 30 * g + 4 * math.sin(t * 2))
        J = squelette(hx, face, t, pieds=pieds, hip_y=hip_y, mains=[None, verre])
        def glass(cr, J, a):
            x2, y2 = J["arms"][1][1]; cr.set_source_rgba(1, 1, 1, 0.75 * a); cr.set_line_width(3)
            cr.move_to(x2 - 10, y2 - 24); cr.line_to(x2 - 7, y2 + 8); cr.line_to(x2 + 7, y2 + 8); cr.line_to(x2 + 10, y2 - 24); cr.stroke()
        return J, (lambda cr, a: tabouret(cr, hx, a)), None, glass
    if action == "petrit":
        y = GROUND - 235; k = math.sin(t * 6)
        J = squelette(hx, face, t, lean=0.22, mains=[(hx + face * (95 + 12 * k), y - 4), (hx + face * (125 - 12 * k), y - 4)])
        def pate(cr, a):
            table(cr, hx + face * 120, y, 230, a); cr.set_source_rgba(0.92, 0.86, 0.72, a)
            cr.save(); cr.translate(hx + face * 112, y - 12); cr.scale(1.0 + 0.06 * k, 0.45); cr.arc(0, 0, 34, 0, 2 * math.pi); cr.restore(); cr.fill()
        return J, None, pate
    if action == "sac":
        J = squelette(hx, face, t, bras=[0.10 * face, 0.05 * face], geste=g)
        def sac(cr, J, a):
            x2, y2 = J["arms"][0][1]; cr.set_source_rgba(0.85, 0.80, 0.70, a); cr.rectangle(x2 - 26, y2 - 6, 52, 64); cr.fill()
        return J, None, None, sac
    if action == "montre":
        J0 = squelette(hx, face, t); sh = J0["sh"]; look = 0.5 + 0.5 * math.sin(t * 0.9)
        J = squelette(hx, face, t, mains=[None, (sh[0] + face * 40, sh[1] + 50 - 20 * look)])
        return J, None, None
    if action == "telephone":
        J0 = squelette(hx, face, t); hd = J0["head"]
        J = squelette(hx, face, t, mains=[None, (hd[0] + face * 26, hd[1] + 12)])
        def tel(cr, J, a):
            x2, y2 = J["arms"][1][1]; cr.set_source_rgba(0.1, 0.1, 0.12, a); cr.rectangle(x2 - 7, y2 - 22, 14, 34); cr.fill()
        return J, None, None, tel
    return squelette(hx, face, t, geste=g), None, None


# =========================================================== décors (fond lointain + objet volé)
def facade(cr, decor, t):
    x0, x1 = 120, 860; top = GROUND - 760
    cr.set_source_rgba(0.09, 0.09, 0.11, 1); cr.rectangle(x0, top, x1 - x0, GROUND - top); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.07); cr.rectangle(x0, top, x1 - x0, 3); cr.fill()
    warm = (1.0, 0.78, 0.42)
    if decor == "hotel":
        for r in range(6):
            for c in range(5):
                on = ((r * 7 + c * 3) % 5) != 0; cr.set_source_rgba(*warm, 0.55 if on else 0.08)
                cr.rectangle(x0 + 60 + c * 140, top + 60 + r * 105, 70, 60); cr.fill()
        cr.set_source_rgba(*GOLD, 0.6); cr.rectangle(440, GROUND - 150, 100, 150); cr.fill()
    elif decor == "boulangerie":
        cr.set_source_rgba(*warm, 0.35); cr.rectangle(x0 + 60, GROUND - 420, 460, 300); cr.fill()
        for k in range(8): cr.set_source_rgba(1, 1, 1, 0.12 if k % 2 else 0.04); cr.rectangle(x0 + 30 + k * 85, GROUND - 520, 85, 60); cr.fill()
        cr.set_source_rgba(0.05, 0.05, 0.06, 1); cr.rectangle(x0 + 580, GROUND - 330, 120, 330); cr.fill()
    elif decor == "musee":
        cr.set_source_rgba(0.13, 0.13, 0.16, 1); cr.move_to(x0 - 20, top + 40); cr.line_to(490, top - 120); cr.line_to(x1 + 20, top + 40); cr.close_path(); cr.fill()
        for k in range(6): cr.set_source_rgba(1, 1, 1, 0.10); cr.rectangle(x0 + 50 + k * 128, top + 90, 40, GROUND - top - 150); cr.fill()
    elif decor == "train":
        cr.set_source_rgba(0.12, 0.12, 0.15, 1); cr.rectangle(60, GROUND - 420, 920, 330); cr.fill()
        for k in range(5): cr.set_source_rgba(*warm, 0.45); cr.rectangle(110 + k * 175, GROUND - 370, 120, 110); cr.fill()
        for x in (200, 760):
            cr.set_source_rgba(0.06, 0.06, 0.07, 1); cr.arc(x, GROUND - 70, 40, 0, 2 * math.pi); cr.fill()
    elif decor == "bateau":
        cr.set_source_rgba(0.12, 0.12, 0.15, 1); cr.move_to(80, GROUND - 330); cr.line_to(960, GROUND - 330); cr.line_to(880, GROUND - 60); cr.line_to(170, GROUND - 60); cr.close_path(); cr.fill()
        for k in range(6): cr.set_source_rgba(*warm, 0.5); cr.arc(220 + k * 120, GROUND - 230, 22, 0, 2 * math.pi); cr.fill()


def fond_decor(cr, decor, t):
    """Rappel discret du lieu au fond des plans intérieurs."""
    a = 0.55
    if decor == "hotel":
        cr.set_source_rgba(0.1, 0.1, 0.12, a); cr.rectangle(800, GROUND - 520, 160, 520); cr.fill()
        cr.set_source_rgba(*GOLD, 0.35); cr.rectangle(845, GROUND - 470, 70, 30); cr.fill()
    elif decor == "boulangerie":
        for k in range(3): cr.set_source_rgba(0.12, 0.12, 0.14, a); cr.rectangle(640, GROUND - 640 + k * 120, 320, 12); cr.fill()
    elif decor == "musee":
        cr.set_source_rgba(0.12, 0.12, 0.14, a); cr.set_line_width(16); cr.rectangle(700, GROUND - 860, 240, 180); cr.stroke()
    elif decor == "train":
        for k in range(3): cr.set_source_rgba(0.1, 0.13, 0.2, a); cr.rectangle(60 + k * 340, GROUND - 760, 260, 200); cr.fill()
    elif decor == "bateau":
        for k in range(3): cr.set_source_rgba(0.1, 0.13, 0.2, a); cr.arc(200 + k * 300, GROUND - 700, 60, 0, 2 * math.pi); cr.fill()


def objet(cr, decor, x, etat, t, a=1.0):
    """Le contenant du vol, vide. Renvoie le point où poser le tampon."""
    if decor == "boulangerie":
        S.caisse(cr, x, a, 1.0 if etat != "normal" else 0.0); return (x, GROUND - 330)
    if decor == "musee":
        cr.set_source_rgba(0.2, 0.18, 0.14, a); cr.set_line_width(22); cr.rectangle(x - 160, GROUND - 720, 320, 240); cr.stroke()
        cr.set_source_rgba(0.04, 0.04, 0.05, a); cr.rectangle(x - 149, GROUND - 709, 298, 218); cr.fill()
        for dx in (-220, 220):
            cr.set_source_rgba(0.2, 0.2, 0.23, a); cr.rectangle(x + dx - 6, GROUND - 150, 12, 150); cr.fill(); cr.arc(x + dx, GROUND - 156, 12, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(*ROUGE, 0.7 * a); cr.set_line_width(5); cr.move_to(x - 220, GROUND - 140); cr.curve_to(x - 80, GROUND - 90, x + 80, GROUND - 90, x + 220, GROUND - 140); cr.stroke()
        return (x, GROUND - 600)
    if decor == "train":
        cr.set_source_rgba(0.18, 0.18, 0.22, a); cr.rectangle(x - 90, GROUND - 300, 40, 300); cr.fill(); cr.rectangle(x - 90, GROUND - 130, 190, 40); cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.25 * a); cr.set_dash([10, 8]); cr.set_line_width(3); cr.rectangle(x + 30, GROUND - 70, 70, 60); cr.stroke(); cr.set_dash([])
        return (x + 60, GROUND - 200)
    if decor == "bateau":
        table(cr, x, GROUND - 230, 260, a); cr.set_source_rgba(0.35, 0.12, 0.16, a); cr.rectangle(x - 50, GROUND - 270, 100, 40); cr.fill()
        cr.save(); cr.translate(x - 50, GROUND - 270); cr.rotate(-0.9); cr.rectangle(0, -36, 100, 36); cr.restore(); cr.fill()
        return (x, GROUND - 380)
    # hôtel (par défaut) : coffre-fort ouvert et vide
    y = GROUND - 330
    cr.set_source_rgba(0.13, 0.13, 0.16, a); cr.rectangle(x - 130, GROUND - 110, 260, 110); cr.fill()
    cr.set_source_rgba(0.22, 0.22, 0.26, a); cr.rectangle(x - 110, y, 220, 220); cr.fill()
    cr.set_source_rgba(0.03, 0.03, 0.04, a); cr.rectangle(x - 90, y + 20, 180, 180); cr.fill()
    cr.set_source_rgba(0.28, 0.28, 0.32, a); cr.move_to(x + 110, y); cr.line_to(x + 190, y + 30); cr.line_to(x + 190, y + 200); cr.line_to(x + 110, y + 220); cr.close_path(); cr.fill()
    cr.set_source_rgba(0.5, 0.5, 0.55, a); cr.arc(x + 160, y + 110, 16, 0, 2 * math.pi); cr.fill()
    return (x, y - 60)


# =========================================================== textes (sur un calque PIL)
class Calque:
    def __init__(self): self.im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)

    def txt(self, s, x, y, size, col=WHITE, a=1.0, anchor="lm", weight="ExtraBold"):
        if a <= 0.01: return
        self.d.text((x, y), s, font=font(size, weight), fill=tuple(int(v * 255) for v in col) + (int(255 * a),), anchor=anchor)

    def pastille(self, s, x, y, col, a=1.0, size=30, anchor="l"):
        if a <= 0.01: return
        f = font(size); w = f.getlength(s) + 36; x0 = x if anchor == "l" else x - w / 2
        self.d.rounded_rectangle((x0, y - size * 0.85, x0 + w, y + size * 0.85), radius=8, fill=tuple(int(v * 255) for v in col) + (int(255 * a),))
        self.d.text((x0 + w / 2, y), s, font=f, fill=(8, 8, 10, int(255 * a)), anchor="mm")

    def karaoke(self, s, x, y, size, maxw, p, a=1.0, on=WHITE, off=(0.42, 0.42, 0.45), interligne=1.3):
        """Sous-titre mot à mot : les mots déjà prononcés sont allumés (p = avancement 0 → 1)."""
        if a <= 0.01: return y
        s = re.sub(r"\s+([»:;!?])", "\u00a0\\1", s); s = re.sub(r"«\s+", "«\u00a0", s)      # ponctuation française collée
        mots = [m for m in s.upper().split(" ") if m]; f = font(size); n_on = int(round(clamp(p) * len(mots) + 1e-6))
        lignes, cur = [], []
        for i, m in enumerate(mots):
            if cur and f.getlength(" ".join(mots[j] for j in cur + [i])) > maxw: lignes.append(cur); cur = []
            cur.append(i)
        if cur: lignes.append(cur)
        sp = f.getlength(" ")
        for k, ln in enumerate(lignes):
            xx = x
            for i in ln:
                col = on if i < n_on else off
                self.d.text((xx, y + k * size * interligne), mots[i], font=f, fill=tuple(int(v * 255) for v in col) + (int(255 * a),), anchor="lm")
                xx += f.getlength(mots[i]) + sp
        return y + len(lignes) * size * interligne

    def tampon(self, s, x, y, a=1.0, sc=1.0):
        """Tampon rouge incliné (« DISPARU »)."""
        if a <= 0.01: return
        f = font(int(54 * sc)); w = int(f.getlength(s) + 50); h = int(90 * sc)
        t = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(t); c = tuple(int(v * 255) for v in ROUGE)
        d.rounded_rectangle((10, 10, w + 10, h + 10), radius=10, outline=c + (int(255 * a),), width=7)
        d.text(((w + 20) / 2, (h + 20) / 2), s, font=f, fill=c + (int(255 * a),), anchor="mm")
        t = t.rotate(9, resample=Image.BICUBIC, expand=True)
        self.im.alpha_composite(t, (int(x - t.width / 2), int(y - t.height / 2)))


# =========================================================== l'enquête
class EnqueteStick(EnqueteBaton):
    def __init__(self, c, base):
        super().__init__(c, base)
        m = re.search(r"Enqu[êe]te n°\s*(\d+)", c.get("legende", "")); self.num = m.group(1) if m else ""
        self.roles = []
        for k, s in enumerate(self.sus):
            accs, ech = ROLES.get(s["acc"], ([], 1.0))
            self.roles.append(dict(col=PAL[k % 3], accs=accs, ech=ech, action=s.get("action", ACTION_ROLE.get(s["acc"], "aucune"))))
        self.mots_u = {}

    # ---------- voix : mêmes coupes que la DA précédente + horaires des mots pour le karaoké ----------
    def voix(self, work):
        self.D = {}
        if self.apercu:
            for k, t in self.unites(): self.D[k] = round(0.35 + len(t) / 19.0, 2)       # ≈ débit réel de Tomas
            return
        c = self.c; full = load(os.path.join(self.base, c["audio"])); mots = charger_mots(os.path.join(self.base, c["mots"]))
        units = self.unites(); st = aligner(units, mots); total = len(full) / SR
        cut = {k: point_calme(full, st[k]) for k, _ in units}
        for j, (k, _) in enumerate(units):
            a = cut[k]; b = cut[units[j + 1][0]] if j + 1 < len(units) else total
            seg = full[int(a * SR): int(b * SR)]; debut = a
            env = np.convolve(np.abs(seg), np.ones(441) / 441, mode="same"); nz = np.nonzero(env > 0.03 * env.max())[0]
            if len(nz):
                i0 = max(0, nz[0] - int(0.03 * SR)); seg = seg[i0: nz[-1] + int(0.12 * SR)]; debut = a + i0 / SR
            p = f"{work}/{k}.wav"; open(p + ".f32", "wb").write(seg.astype(np.float32).tobytes())
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", p + ".f32", p], check=True)
            os.remove(p + ".f32"); self.D[k] = round(len(seg) / SR, 3)
            self.mots_u[k] = [w["start"] - debut for w in mots if a - 0.05 <= w["start"] < b]

    def avancement(self, k, el):
        """Part du texte déjà prononcée (0 → 1) el secondes après le début de la voix k."""
        if el <= 0: return 0.0
        ts = self.mots_u.get(k)
        if ts: return sum(1 for x in ts if x <= el) / len(ts)
        return clamp(el / max(self.D.get(k, 1), 0.1))

    def texte_unite(self, k):
        c = self.c
        if k == "hook": return c["accroche"]
        if k == "appel": return c["appel"]["texte"]
        if k in ("carnet", "fin"): return c[k]
        if k[0] == "r": return c["recit"][int(k[1:])]["texte"]
        if k[0] == "n": return self.sus[int(k[1:])]["intro"]
        return self.sus[int(k[1:])]["dit"]

    def voix_debut(self, name, kw):
        return [] if name == "frise" else super().voix_debut(name, kw)

    # ---------- montage : + frise, + boucle ----------
    def plan(self):
        super().plan()
        tl = [x for x in self.tl if x[0] != "fin"]; t = tl[-1][1] + tl[-1][2]
        tl.append(("frise", t, 4.5, {})); t += 4.5
        fin = next(x for x in self.tl if x[0] == "fin"); d = max(0.3 + self.D["fin"] + 2.4, MIN_DUR + 0.3 - t)
        d = round(min(d, 0.3 + self.D["fin"] + 8) * FPS) / FPS
        tl.append(("fin", t, d, {})); self.tl = tl; self.total = t + d

    # ---------- dessin ----------
    def rendu(self, name, lt, dur, kw):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(surf); ui = Calque()
        S.fond(cr); self.dessin(name, lt, dur, kw, cr, ui); surf.flush()
        return Image.frombytes("RGB", (W, H), S.finir(surf, ui.im, 0))

    def frame(self, t):
        img = super().frame(t)
        if t > self.total - 0.6:                                   # la fin se fond dans la 1re image : la vidéo boucle
            img = Image.blend(img, self.rendu("hook", 0.0, 1.0, {}), ease((t - (self.total - 0.6)) / 0.6))
        return img

    def sous_titre(self, ui, name, lt, kw):
        k, off = None, 0
        for key, o in self.voix_debut(name, kw):
            if lt >= o - 0.05: k, off = key, o
        if k is None or name == "hook": return
        ui.karaoke(self.texte_unite(k), SAFE_X0, SUB_Y, 40, SAFE_X1 - SAFE_X0, self.avancement(k, lt - off), ease((lt - off + 0.1) / 0.2))

    def entete(self, ui, a=1.0):
        ui.txt(f"ENQUÊTE N°{self.num}  //  {NOMS_DECOR.get(self.decor, '')}", SAFE_X0, 285, 26, GRIS, a)

    def camera(self, cr, z, fx, fy):
        cr.translate(fx, fy); cr.scale(z, z); cr.translate(-fx, -fy)

    def suspect(self, cr, k, x, face, t, a=1.0, parle=0.0, action=True, marche_=None):
        r = self.roles[k]
        if marche_:
            hx, bob, pieds, bras, _ = marche_; J = squelette(hx, face, t, pieds, bob, bras=bras); avant = apres = tenu = None
        elif action:
            res = pose_action(r["action"], x, face, t, parle); J, avant, apres = res[0], res[1], res[2]; tenu = res[3] if len(res) > 3 else None
        else:
            J = squelette(x, face, t, geste=0.0); avant = apres = tenu = None
        if avant: avant(cr, a)
        ombre(cr, J["hip"][0], a)
        cr.save(); personnage(cr, J, r["col"], face, a, r["accs"], r["ech"], tenu=tenu); cr.restore()
        if apres: apres(cr, a)

    def dessin(self, name, lt, dur, kw, cr, ui):
        c = self.c
        if name == "hook":                                         # 1re image : objet vide + tampon + phrase choc
            cr.save(); self.camera(cr, 1 + 0.07 * ease(lt / max(dur, 1)), 480, GROUND - 250)
            fond_decor(cr, self.decor, lt); projecteur(cr, 480, ROUGE, 0.75, 300, lt)
            px, py = objet(cr, self.decor, 480, "disparu", lt)
            inspecteur(cr, 170, 1, lt, 0.35 + 0.65 * ease((lt - 0.6) / 0.6)); cr.restore()
            self.entete(ui)
            y = 360
            for k, phr in enumerate([p.strip() for p in re.split(r"(?<=[.!?])\s+", c["accroche"]) if p.strip()][:3]):
                prog = 1.0 if k == 0 else self.avancement("hook", lt - 0.15) * 3 - k      # 1re phrase lisible dès la 1re image
                y = ui.karaoke(phr, SAFE_X0, y, 60 if k == 0 else 44, SAFE_X1 - SAFE_X0, prog, 1.0,
                               on=WHITE if k == 0 else (1.0, 0.86, 0.5)) + 8
            ui.tampon(c.get("etiquette_hook", "DISPARU !").upper(), px, py, 1.0, 1.0 + 0.25 * (1 - ease(lt / 0.18)))
        elif name == "lieu":
            r = c["recit"][kw["i"]]; projecteur(cr, 490, (1, 0.85, 0.6), 0.5, 380, lt); facade(cr, self.decor, lt)
            self.entete(ui); ui.txt(r.get("ecran", "").upper(), SAFE_X0, 380, 64, WHITE, ease(lt / 0.3))
        elif name == "objet":
            r = c["recit"][kw["i"]]
            cr.save(); self.camera(cr, 1 + 0.04 * ease(lt / dur), 520, GROUND - 250)
            fond_decor(cr, self.decor, lt); projecteur(cr, 520, ROUGE if r.get("etat") == "disparu" else (1, 1, 1), 0.7, 300, lt)
            px, py = objet(cr, self.decor, 520, r.get("etat", "vide"), lt)
            if r.get("perso"):
                J = squelette(230, 1, lt, geste=0.7 * ease((lt - 0.3) / 0.4)); ombre(cr, 230)
                personnage(cr, J, (0.75, 0.75, 0.8), 1, 0.9, ROLES.get(r["perso"], ([], 1))[0], 0.96)
            cr.restore()
            if r.get("ecran"): ui.txt(r["ecran"].upper(), SAFE_X0, 380, 60, WHITE, ease(lt / 0.3))
            ui.tampon((r.get("etiquette") or "DISPARU !").upper(), px, py, ease(lt / 0.15), 1.0 + 0.25 * (1 - ease(lt / 0.2)))
        elif name == "document":
            r = c["recit"][kw["i"]]; projecteur(cr, 490, (1, 1, 1), 0.4, 330, lt)
            x0, y0, w, h = 130, 560, 760, 430; a = ease(lt / 0.3)
            cr.set_source_rgba(0.09, 0.09, 0.11, a); cr.rectangle(x0, y0, w, h); cr.fill()
            cr.set_source_rgba(1, 1, 1, 0.18 * a); cr.set_line_width(2); cr.rectangle(x0, y0, w, h); cr.stroke()
            ui.txt((r.get("titre") or "RAPPORT").upper(), x0 + 40, y0 + 60, 34, GRIS, a)
            for k in range(3): ui.txt("— " * 14, x0 + 40, y0 + 140 + k * 55, 26, (0.3, 0.3, 0.33), a)
            hl = ease((lt - 0.5) / 0.5); cr.set_source_rgba(1.0, 0.86, 0.3, 0.9 * a); cr.rectangle(x0 + 34, y0 + 315, (w - 68) * hl, 62); cr.fill()
            ui.txt(r.get("ligne", "").upper(), x0 + 50, y0 + 347, 36, (0.06, 0.06, 0.07) if hl > 0.5 else WHITE, a)
        elif name == "titre":
            r = c["recit"][kw["i"]]; projecteur(cr, 490, GOLD, 0.35, 300, lt)
            ui.karaoke(r.get("ecran", ""), SAFE_X0, 700, 76, SAFE_X1 - SAFE_X0, 1.0, ease(lt / 0.3), on=GOLD)
        elif name in ("reunion", "annonce", "interroge", "appel"):
            xs = [430, 610, 790]; fond_decor(cr, self.decor, lt)
            projecteur(cr, 200, GOLD, 0.5, 200, lt)
            for k in range(len(self.sus)):
                projecteur(cr, xs[k], self.roles[k]["col"], 0.55 * ease((lt - 0.15 * k) / 0.4), 120, lt)
            if name == "reunion" and lt < 1.4:                     # les suspects arrivent en marchant
                for k in range(len(self.sus)):
                    tt = lt - 0.12 * k; dist = W + 80 - xs[k]; v = dist / 1.2
                    m = marche(W + 80, v, clamp(tt, 0, 1.2), -1) if tt < 1.2 else None
                    self.suspect(cr, k, xs[k], -1, lt + k, 1.0, action=False, marche_=m)
            else:
                for k in range(len(self.sus)): self.suspect(cr, k, xs[k], -1, lt + k, 1.0, action=False)
            inspecteur(cr, 200, 1, lt, 1.0, geste=0.8 * ease((lt - 0.2) / 0.4) if name == "annonce" else 0.0)
            if name == "appel":
                for k, s in enumerate(self.sus): ui.pastille(s["nom"].upper(), xs[k], GROUND - 610 - (k % 2) * 48, self.roles[k]["col"], 1.0, 22, "c")
            r = c["recit"][kw["i"]] if "i" in kw else {}
            if name == "annonce" and r.get("bulle"):
                ui.d.rounded_rectangle((SAFE_X0, 330, SAFE_X1, 460), radius=14, fill=(20, 18, 14, 230), outline=(255, 204, 84, 255), width=3)
                ui.karaoke(r["bulle"], SAFE_X0 + 30, 395, 40, SAFE_X1 - SAFE_X0 - 60, 1.0, 1.0)
            elif r.get("ecran"): ui.txt(r["ecran"].upper(), SAFE_X0, 380, 56, WHITE, ease(lt / 0.3))
        elif name == "sus":
            i = kw["i"]; s = self.sus[i]; r = self.roles[i]; x = 610
            cr.save(); self.camera(cr, 1 + 0.035 * ease((lt - 1.0) / max(dur - 1, 1)), x, GROUND - 300)
            fond_decor(cr, self.decor, lt); projecteur(cr, x, r["col"], ease(lt / 0.4), 240, lt); projecteur(cr, 190, GOLD, 0.35, 160, lt)
            inspecteur(cr, 190, 1, lt, 0.85)
            arrive = 1.0
            if lt < arrive:
                v = (W + 80 - x) / arrive; m = marche(W + 80, v, lt, -1); self.suspect(cr, i, x, -1, lt, 1.0, marche_=m)
            else:
                parle = 1.0 if lt > kw["ts"] else 0.0
                self.suspect(cr, i, x, -1, lt, 1.0, parle=parle)
            cr.restore()
            ui.txt(f"SUSPECT {i + 1}/{len(self.sus)}", SAFE_X0, 285, 26, GRIS)
            ui.pastille(s["nom"].upper(), SAFE_X0, 345, r["col"], ease(lt / 0.3), 34)
        elif name == "indices":
            projecteur(cr, 490, GOLD, 0.3, 330, lt); ui.txt("LES INDICES", SAFE_X0, 330, 56, GOLD, ease(lt / 0.3))
            for k, s in enumerate(c.get("indices", [])):
                a = ease((lt - 0.4 - 0.35 * k) / 0.3); y = 470 + k * 120
                ui.txt(f"{k + 1:02d}", SAFE_X0, y, 44, GOLD, a); ui.karaoke(s, SAFE_X0 + 90, y, 38, SAFE_X1 - SAFE_X0 - 90, 1.0, a)
        elif name == "frise":
            self.frise(lt, cr, ui)
        elif name == "fin":
            xs = [430, 610, 790]
            projecteur(cr, 200, GOLD, 0.6, 180, lt)
            for k in range(len(self.sus)):
                projecteur(cr, xs[k], self.roles[k]["col"], 0.7 * ease((lt - 0.15 * k) / 0.4), 120, lt)
                self.suspect(cr, k, xs[k], -1, lt + k, ease((lt - 0.15 * k) / 0.4), action=False)
                ui.pastille(self.sus[k]["nom"].upper(), xs[k], GROUND - 610 - (k % 2) * 48, self.roles[k]["col"], ease((lt - 0.15 * k) / 0.4), 22, "c")
            inspecteur(cr, 200, 1, lt, 1.0, geste=0.9 * ease((lt - 0.8) / 0.4))
            ui.txt("UN SEUL MENT.", SAFE_X0, 310, 56, WHITE, ease((lt - 0.3) / 0.3))
            ui.txt("QUI ?", SAFE_X0, 410, 110, ROUGE, ease((lt - 0.9) / 0.3))
            ui.txt("ÉCRIS SON NOM EN COMMENTAIRE", SAFE_X0, 500, 32, GOLD, ease((lt - 1.5) / 0.3))
        self.sous_titre(ui, name, lt, kw)

    def frise(self, lt, cr, ui):
        """Frise de l'heure : tous les témoignages côte à côte, sans la réponse."""
        c = self.c; ev = c.get("frise")
        ui.txt("REPRENONS.", SAFE_X0, 330, 56, WHITE, ease(lt / 0.3))
        ui.txt(c.get("frise_titre", "QUI DIT QUOI ?").upper(), SAFE_X0, 400, 30, GOLD, ease((lt - 0.2) / 0.3))
        if not ev: ev = [{"heure": "", "qui": k, "texte": s.get("court", "")} for k, s in enumerate(self.sus)]
        x = SAFE_X0 + 205; y0 = 500; step = min(150, 820 / max(1, len(ev)))
        cr.set_source_rgba(1, 1, 1, 0.25); cr.rectangle(x - 2, y0 - 20, 4, step * len(ev)); cr.fill()
        for k, e in enumerate(ev):
            a = ease((lt - 0.4 - 0.45 * k) / 0.3); y = y0 + k * step + 10; col = self.roles[e["qui"]]["col"] if e.get("qui") is not None else WHITE
            cr.set_source_rgba(*col, a); cr.arc(x, y, 13, 0, 2 * math.pi); cr.fill()
            ui.txt(e.get("heure", "").upper(), SAFE_X0, y, 26, GRIS, a)
            ui.karaoke(e["texte"], x + 35, y - 18, 32, SAFE_X1 - x - 35, 1.0, a, on=col, interligne=1.25)

    # ---------- son : voix + bruits très discrets ----------
    def audio(self, work, wav):
        tr = Track(self.total); rng = np.random.default_rng(3)
        n = int(0.07 * SR); pas = rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 55); pas = np.convolve(pas, np.ones(30) / 30, "same")
        tt = np.arange(int(1.4 * SR)) / SR
        ding = sum(m * np.sin(2 * math.pi * f * tt) for f, m in ((1760, 1), (2637, 0.5), (4186, 0.25))) * np.exp(-tt * 3.4)
        m = int(0.12 * SR); coup = np.sin(2 * math.pi * 90 * np.arange(m) / SR) * np.exp(-np.arange(m) / SR * 30)
        for name, t0, d, kw in self.tl:
            if not self.apercu:
                for key, off in self.voix_debut(name, kw): tr.add(tr.voice, load(f"{work}/{key}.wav"), t0 + off)
            if name == "hook": tr.add(tr.sfx, coup, t0 + 0.02, 0.06)                                  # tampon
            if name == "sus":
                for k in range(4): tr.add(tr.sfx, pas, t0 + 0.08 + k * 0.26, 0.035)                    # pas
            if name == "reunion":
                for k in range(5): tr.add(tr.sfx, pas, t0 + 0.08 + k * 0.24, 0.03)
            if name == "objet" and self.decor == "boulangerie" and kw.get("i") == 1: tr.add(tr.sfx, ding, t0 + 0.4, 0.05)
        end = int(self.total * SR)
        if self.apercu:                                             # pas de normalisation : les bruits restent discrets
            mix = tr.sfx[:end]
        else:
            mix = tr.voice[:end] / max(np.abs(tr.voice).max(), 1e-6) * 0.8 + tr.sfx[:end] * 1.6
        f32 = wav + ".f32"; open(f32, "wb").write(np.stack([mix, mix], 1).astype(np.float32).tobytes())
        af = [] if self.apercu else ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11"]
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", f32] + af + ["-ar", str(SR), wav], check=True)


def main(src):
    c = json.load(open(src)); base = os.path.dirname(os.path.abspath(src))
    nom = os.path.basename(src)[:-5]; work = f"/tmp/enigmatik/{nom}_stick"; os.makedirs(work, exist_ok=True)
    o = EnqueteStick(c, base); o.voix(work); o.plan()
    out = os.path.abspath(os.path.join(base, "..", "videos", nom + (".apercu" if o.apercu else "") + ".mp4"))
    if "--images" in sys.argv:
        for name, t0, d, kw in o.tl: o.frame(t0 + d * 0.7).save(f"{work}/plan_{t0:05.1f}_{name}.jpg", quality=85)
        o.frame(0.0).save(f"{work}/plan_000_premiere_image.jpg", quality=85); print(work); return
    o.audio(work, f"{work}/mix.wav")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", f"{work}/mix.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    for f in range(int(o.total * FPS)): p.stdin.write(o.frame(f / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(out + ".tmp.mp4", out)
    print(json.dumps({"video": out, "duree": round(o.total, 1), "apercu": o.apercu}))
    if o.total < MIN_DUR: print(f"ATTENTION : vidéo de {o.total:.1f} s, moins de {MIN_DUR:.0f} s")


if __name__ == "__main__":
    if "--texte" in sys.argv: print(EnqueteStick(json.load(open(sys.argv[1])), ".").texte_a_lire())
    else: main(sys.argv[1])
