"""Carrousels photo TikTok Enigmatik (DA stickman articulé) — aucune voix, aucun crédit.

python3 pipeline/carrousel.py carrousels/<date>_<n>.json  → carrousels/<date>_<n>/01.png … 08.png (1080 × 1920)

Slides : 1 couverture (objet + tampon + accroche) · 2 le contexte · 3-5 les 3 témoignages (le suspect fait son action)
· 6 « Un seul ment. Qui ? » (réponds AVANT de glisser) · 7 la réponse · 8 abonne-toi (flèche vers le bouton S'abonner).
"""
import json, math, os, re, sys
import cairo
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enquete_stick as E
from enquete_stick import S, W, H, GROUND, WHITE, GOLD, ROUGE, GRIS, PAL, ROLES, ACTION_ROLE, NOMS_DECOR, SAFE_X0, SAFE_X1
from enquete_stick import Calque, squelette, personnage, inspecteur, objet, fond_decor, facade, pose_action, projecteur, ombre

T = 1.3        # instant figé de l'animation (pose naturelle)


def rendu(dessin):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(surf); ui = Calque()
    S.fond(cr); dessin(cr, ui); surf.flush()
    return Image.frombytes("RGB", (W, H), S.finir(surf, ui.im, 0))


def pagination(ui, k, n):
    ui.txt(f"{k}/{n}", SAFE_X1, 285, 26, GRIS, 1.0, anchor="rm")


def fleche_droite(cr, x0, y0, x1, y1, col):
    """Flèche arrondie qui pointe vers la droite (bouton S'abonner de TikTok)."""
    cr.set_source_rgba(*col, 1); cr.set_line_width(12); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(x0, y0); cr.curve_to(x0 + 40, y1 + 120, x1 - 160, y1 + 10, x1, y1); cr.stroke()
    cr.move_to(x1 + 8, y1); cr.line_to(x1 - 40, y1 - 34); cr.line_to(x1 - 30, y1 + 30); cr.close_path(); cr.fill()


class Carrousel:
    def __init__(self, c):
        self.c = c; self.sus = c["suspects"]; self.decor = c.get("decor", "hotel"); self.n = 8
        self.roles = []
        for k, s in enumerate(self.sus):
            accs, ech = ROLES.get(s["acc"], ([], 1.0))
            self.roles.append(dict(col=PAL[k % 3], accs=accs, ech=ech, action=s.get("action", ACTION_ROLE.get(s["acc"], "aucune"))))

    def suspect(self, cr, k, x, face, a=1.0, action=True, t=T):
        r = self.roles[k]
        if action:
            res = pose_action(r["action"], x, face, t, 0.0); J, avant, apres = res[0], res[1], res[2]; tenu = res[3] if len(res) > 3 else None
        else: J = squelette(x, face, t + k); avant = apres = tenu = None
        if avant: avant(cr, a)
        ombre(cr, J["hip"][0], a); personnage(cr, J, r["col"], face, a, r["accs"], r["ech"], tenu=tenu)
        if apres: apres(cr, a)

    def slides(self):
        c = self.c; out = []

        def couverture(cr, ui):
            fond_decor(cr, self.decor, T); projecteur(cr, 480, ROUGE, 0.8, 300, T)
            px, py = objet(cr, self.decor, 480, "disparu", T); inspecteur(cr, 170, 1, T, 0.9)
            ui.txt(f"{c.get('serie', 'ENQUÊTE EN IMAGES')}  //  {c.get('lieu', NOMS_DECOR.get(self.decor, ''))}", SAFE_X0, 285, 26, GRIS)
            y = 370
            for k, phr in enumerate([p for p in re.split(r"(?<=[.!?])\s+", c["accroche"]) if p][:3]):
                y = ui.karaoke(phr, SAFE_X0, y, 64 if k == 0 else 46, SAFE_X1 - SAFE_X0, 1.0, on=WHITE if k == 0 else (1.0, 0.86, 0.5)) + 10
            ui.tampon(c.get("tampon", "DISPARU !"), px, py)
            ui.pastille("GLISSE POUR ENQUÊTER  →", SAFE_X0, GROUND + 95, GOLD, 1.0, 34)
        out.append(couverture)

        def contexte(cr, ui):
            projecteur(cr, 490, (1, 0.85, 0.6), 0.45, 380, T); facade(cr, self.decor, T); pagination(ui, 2, self.n)
            ui.txt("L'AFFAIRE", SAFE_X0, 300, 40, GOLD)
            ui.karaoke(c["contexte"], SAFE_X0, 380, 40, SAFE_X1 - SAFE_X0, 1.0)
            ui.karaoke(c.get("regle", "Un seul des trois suspects ment."), SAFE_X0, GROUND + 90, 40, SAFE_X1 - SAFE_X0, 1.0, on=GOLD)
        out.append(contexte)

        for i, s in enumerate(self.sus):
            def temoin(cr, ui, i=i, s=s):
                r = self.roles[i]; fond_decor(cr, self.decor, T); projecteur(cr, 610, r["col"], 0.9, 240, T)
                projecteur(cr, 190, GOLD, 0.35, 160, T); inspecteur(cr, 190, 1, T, 0.85); self.suspect(cr, i, 610, -1)
                pagination(ui, 3 + i, self.n); ui.txt(f"TÉMOIN {i + 1}/3", SAFE_X0, 300, 26, GRIS)
                ui.pastille(s["nom"].upper(), SAFE_X0, 360, r["col"], 1.0, 34)
                ui.karaoke("« " + s["dit"] + " »", SAFE_X0, GROUND + 90, 42, SAFE_X1 - SAFE_X0, 1.0)
            out.append(temoin)

        def question(cr, ui):
            xs = [430, 610, 790]; projecteur(cr, 200, GOLD, 0.6, 180, T); inspecteur(cr, 200, 1, T, 1.0, geste=0.9)
            for k in range(3):
                projecteur(cr, xs[k], self.roles[k]["col"], 0.7, 120, T); self.suspect(cr, k, xs[k], -1, action=False)
                ui.pastille(self.sus[k]["nom"].upper(), xs[k], GROUND - 610 - (k % 2) * 48, self.roles[k]["col"], 1.0, 22, "c")
            pagination(ui, 6, self.n)
            ui.txt("UN SEUL MENT.", SAFE_X0, 310, 56, WHITE); ui.txt("QUI ?", SAFE_X0, 420, 120, ROUGE)
            ui.karaoke("Écris ta réponse en commentaire AVANT de glisser.", SAFE_X0, GROUND + 90, 40, SAFE_X1 - SAFE_X0, 1.0, on=GOLD)
        out.append(question)

        def reponse(cr, ui):
            k = c["coupable"]; xs = [430, 610, 790]; projecteur(cr, xs[k], ROUGE, 1.0, 150, T)
            for j in range(3): self.suspect(cr, j, xs[j], -1, a=1.0 if j == k else 0.25, action=False)
            pagination(ui, 7, self.n); ui.txt("RÉPONSE", SAFE_X0, 300, 40, GOLD)
            ui.txt(f"{self.sus[k]['nom'].upper()} !", SAFE_X0, 380, 64, ROUGE)
            ui.tampon("COUPABLE", xs[k], GROUND - 650, 1.0, 0.8)
            ui.karaoke(c["explication"], SAFE_X0, GROUND + 80, 34, SAFE_X1 - SAFE_X0, 1.0)
        out.append(reponse)

        def abonne(cr, ui):
            projecteur(cr, 330, GOLD, 0.8, 240, T); inspecteur(cr, 330, 1, T, 1.0, geste=1.0)
            pagination(ui, 8, self.n)
            ui.txt("TU AS TROUVÉ ?", SAFE_X0, 320, 56, WHITE)
            ui.karaoke("Une nouvelle enquête chaque jour, de plus en plus dure.", SAFE_X0, 420, 40, SAFE_X1 - SAFE_X0, 1.0, on=GOLD)
            ui.pastille("ABONNE-TOI", 470, 700, GOLD, 1.0, 46)
            fleche_droite(cr, 600, 760, 870, 975, GOLD)
            ui.karaoke("Et like si tu avais le bon coupable.", SAFE_X0, GROUND + 90, 40, SAFE_X1 - SAFE_X0, 1.0)
        out.append(abonne)
        return out


# =========================================================== carrousel « énigmes » (03/12 : les enquêtes restent en vidéo)
SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc",
       "8": "abcdefg", "9": "abcdfg"}
COUL_K = [(0.30, 0.82, 1.0), (0.36, 0.95, 0.62), (1.0, 0.36, 0.42)]


def allumette(cr, x0, y0, x1, y1, col=(0.93, 0.86, 0.70), tete=ROUGE, a=1.0):
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_source_rgba(*col, a); cr.set_line_width(13)
    cr.move_to(x0, y0); cr.line_to(x1, y1); cr.stroke()
    cr.set_source_rgba(*tete, a); cr.arc(x1, y1, 10, 0, 2 * math.pi); cr.fill()


def allumettes(cr, expr, cx, cy, surligne=None, col_s=GOLD):
    """Équation en allumettes (chiffres 7 segments, + - =). surligne = (indice du caractère, segment) en doré."""
    w, h, g = 86, 150, 34; larg = {"+": 90, "-": 90, "=": 90}
    total = sum(larg.get(ch, w) + g for ch in expr) - g; k = min(1.0, 740 / total)    # tient dans la zone visible
    cr.save(); cr.translate(cx, cy); cr.scale(k, k); x = -total / 2; top = -h / 2
    for i, ch in enumerate(expr):
        col = lambda sg: col_s if surligne and surligne[0] == i and surligne[1] == sg else (0.93, 0.86, 0.70)
        if ch in SEG:
            P = {"a": (x + 8, top, x + w - 8, top), "g": (x + 8, top + h / 2, x + w - 8, top + h / 2), "d": (x + 8, top + h, x + w - 8, top + h),
                 "f": (x, top + 8, x, top + h / 2 - 8), "b": (x + w, top + 8, x + w, top + h / 2 - 8),
                 "e": (x, top + h / 2 + 8, x, top + h - 8), "c": (x + w, top + h / 2 + 8, x + w, top + h - 8)}
            for sg in SEG[ch]: allumette(cr, *P[sg], col=col(sg))
            x += w + g
        else:
            m = top + h / 2
            if ch in "+-": allumette(cr, x + 10, m, x + 80, m, col=col("h"))
            if ch == "+": allumette(cr, x + 45, m - 35, x + 45, m + 35, col=col("v"))
            if ch == "=": allumette(cr, x + 10, m - 18, x + 80, m - 18, col=col("h")); allumette(cr, x + 10, m + 18, x + 80, m + 18, col=col("h2"))
            x += larg[ch] + g
    cr.restore()


def suite(ui, termes, cy):
    n = len(termes)
    if max(len(str(t)) for t in termes) > 3:                          # longs termes : une ligne par terme
        hh, gap = 70, 12; y = cy - (n * (hh + gap) - gap) / 2
        for t in termes:
            q = str(t) == "?"; col = GOLD if q else WHITE
            ui.d.rounded_rectangle((300, y, 780, y + hh), radius=12, outline=tuple(int(v * 255) for v in col) + (255,), width=4,
                                   fill=(40, 34, 18, 255) if q else (18, 18, 22, 255))
            ui.txt(str(t), 540, y + hh / 2, 44, col, 1.0, anchor="mm"); y += hh + gap
        return
    w = min(150, (SAFE_X1 - SAFE_X0 - (n - 1) * 16) / n); x = SAFE_X0
    for t in termes:
        q = str(t) == "?"; col = GOLD if q else WHITE
        ui.d.rounded_rectangle((x, cy - w / 2, x + w, cy + w / 2), radius=14, outline=tuple(int(v * 255) for v in col) + (255,), width=4,
                               fill=(40, 34, 18, 255) if q else (18, 18, 22, 255))
        ui.txt(str(t), x + w / 2, cy, int(w * 0.42), col, 1.0, anchor="mm"); x += w + 16


class CarrouselEnigmes:
    def __init__(self, c): self.c = c; self.n = 2 + 2 * len(c["enigmes"])

    def visuel(self, cr, ui, e, cy, reponse=False):
        v = e.get("visuel") or {}
        if v.get("type") == "allumettes":
            if reponse: allumettes(cr, v["solution"], 540, cy, tuple(v.get("deplacee", [None, None])))
            else: allumettes(cr, v["expr"], 540, cy)
        elif v.get("type") == "suite":
            suite(ui, v["solution"] if reponse else v["termes"], cy)
        else:                                                          # l'inspecteur qui réfléchit
            projecteur(cr, 470, GOLD, 0.5, 200, T); inspecteur(cr, 470, 1, T, 1.0, geste=0.0)
            if not reponse: ui.txt("?", 650, GROUND - 430, 130, GOLD, 1.0, anchor="mm")

    def slides(self):
        c = self.c; out = []; N = self.n

        def couverture(cr, ui):
            projecteur(cr, 560, GOLD, 0.8, 300, T); inspecteur(cr, 560, -1, T, 1.0)
            ui.txt("?", 350, GROUND - 400, 230, GOLD, 1.0, anchor="mm")
            ui.txt(c.get("serie", "ÉNIGMES"), SAFE_X0, 285, 26, GRIS)
            y = 370
            for k, phr in enumerate([p for p in re.split(r"(?<=[.!?])\s+", c["accroche"]) if p][:3]):
                y = ui.karaoke(phr, SAFE_X0, y, 64 if k == 0 else 46, SAFE_X1 - SAFE_X0, 1.0, on=WHITE if k == 0 else (1.0, 0.86, 0.5)) + 10
            ui.pastille("GLISSE POUR COMMENCER  →", SAFE_X0, GROUND + 95, GOLD, 1.0, 34)
        out.append(couverture)
        for k, e in enumerate(c["enigmes"]):
            col = COUL_K[k % 3]; nb = len(c["enigmes"])

            def enigme(cr, ui, k=k, e=e, col=col, nb=nb):
                pagination(ui, 2 + 2 * k, N); ui.txt(f"ÉNIGME {k + 1}/{nb}", SAFE_X0, 300, 26, GRIS)
                ui.pastille(e.get("categorie", "LOGIQUE").upper(), SAFE_X0, 360, col, 1.0, 30)
                ui.karaoke(e["question"], SAFE_X0, 450, 44 if len(e["question"]) < 90 else 40, SAFE_X1 - SAFE_X0, 1.0)
                self.visuel(cr, ui, e, 980)
                ui.karaoke("Écris ta réponse en commentaire AVANT de glisser.", SAFE_X0, GROUND + 90, 38, SAFE_X1 - SAFE_X0, 1.0, on=GOLD)

            def reponse(cr, ui, k=k, e=e, col=col):
                pagination(ui, 3 + 2 * k, N); ui.txt(f"RÉPONSE {k + 1}", SAFE_X0, 300, 40, GOLD)
                ui.karaoke(e["reponse"], SAFE_X0, 400, 64, SAFE_X1 - SAFE_X0, 1.0, on=col)
                self.visuel(cr, ui, e, 980, reponse=True)
                ui.karaoke(e["explication"], SAFE_X0, GROUND + 80, 34, SAFE_X1 - SAFE_X0, 1.0)
            out += [enigme, reponse]

        def abonne(cr, ui):
            projecteur(cr, 330, GOLD, 0.8, 240, T); inspecteur(cr, 330, 1, T, 1.0, geste=1.0); pagination(ui, N, N)
            ui.txt(c.get("score", "COMBIEN SUR 3 ?"), SAFE_X0, 320, 56, WHITE)
            ui.karaoke("Des énigmes de plus en plus dures, chaque jour.", SAFE_X0, 420, 40, SAFE_X1 - SAFE_X0, 1.0, on=GOLD)
            ui.pastille("ABONNE-TOI", 470, 700, GOLD, 1.0, 46); fleche_droite(cr, 600, 760, 870, 975, GOLD)
            ui.karaoke("Et écris ton score en commentaire.", SAFE_X0, GROUND + 90, 40, SAFE_X1 - SAFE_X0, 1.0)
        out.append(abonne)
        return out


def main(src):
    c = json.load(open(src)); dossier = src[:-5]; os.makedirs(dossier, exist_ok=True)
    car = CarrouselEnigmes(c) if c.get("type") == "enigmes" else Carrousel(c)
    for k, f in enumerate(car.slides(), 1):
        rendu(f).save(f"{dossier}/{k:02d}.png"); print(f"{dossier}/{k:02d}.png")


if __name__ == "__main__":
    main(sys.argv[1])
