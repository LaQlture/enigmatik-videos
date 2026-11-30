"""Enquête Enigmatik en style « personnages simples » (fond violet, personnages en couleur, accent jaune).

Contenu : contenu/<date>_<nom>.json (type "enquete_baton"). Chaque phrase du récit a un « plan » visuel.
Sans "audio" dans le JSON : aperçu SANS voix (durées estimées) pour valider avant de payer la voix.
Avec "audio" + "mots" (prise ElevenLabs unique + transcription words.json) : la voix est découpée phrase par
phrase et chaque morceau calé sur son plan.
Texte à faire lire : python3 pipeline/enquete_baton.py contenu/<fichier>.json --texte
Rendu : python3 pipeline/enquete_baton.py contenu/<fichier>.json  → videos/<date>_<nom>.mp4

Depuis le 01/12 (analyse des stats) :
- Ouverture : la 1re image montre déjà le lieu du vol avec l'objet DISPARU et la phrase choc (« accroche »),
  par ex. « Un diamant a disparu. 3 suspects. Un seul ment. ». Plus d'écran titre avec l'inspecteur qui arrive.
- « appel » (lu) : juste avant les interrogatoires ; à l'écran les 3 suspects marqués A, B, C et la phrase en sous-titre
  (un seul message, pas de bandeau en plus).
- Les suspects sont appelés A, B et C partout (interrogatoires, écran final) : on vote « A, B ou C » en commentaire.
- « reponse_precedente » (lu) : avant l'écran final, la solution de l'enquête précédente (coupable + pourquoi).
- Écran final : la question, les suspects A/B/C, « VOTE A, B OU C EN COMMENTAIRE » et « Réponse dans la prochaine
  enquête ». Il est allongé (sans voix) si besoin pour que la vidéo dure ≥ 62 s.
"""
import json, math, os, subprocess, sys
import cairo
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import style_baton as B
import decors as D
from style_baton import W, H, FPS, GROUND, GOLD, RED, ease, eout, fade, font
from common import Track, mixdown, load, SR, WHOOSH, POP
from enquete_audio import aligner, point_calme, charger_mots
from enquete import CHORDS

CREME = (255, 243, 225); JAUNE = (255, 214, 10); CORAIL = (255, 107, 107); ENCRE = (28, 16, 48)
MIN_DUR = 62.0                                  # monétisation TikTok : plus d'une minute
LETTRES = "ABC"
PILL = {"gardien": (92, 200, 250), "menage": (97, 219, 168), "guide": (255, 140, 115)}


def pill(acc):
    """Couleur de l'étiquette d'un personnage (sa couleur, éclaircie si trop sombre)."""
    if acc in PILL: return PILL[acc]
    c = D.COULEUR_ETIQUETTE.get(acc, (230, 220, 255))
    return c if sum(c) > 360 else tuple(min(255, v + 110) for v in c)
XF = 0.25                                                     # fondu enchaîné entre plans (s)
PLANS = ["lieu", "objet", "document", "perso", "titre", "reunion", "annonce", "interroge"]


def wrap(text, f, maxw):
    lines, cur = [], ""
    for p_ in ("!", "?", ":", ";", "»"): text = text.replace(" " + p_, "\u00a0" + p_)   # pas de « ! » seul en début de ligne
    text = text.replace("« ", "«\u00a0")
    for w in [w for w in text.split(" ") if w]:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    return lines + ([cur] if cur else [])


class Ops:
    """Textes à poser par-dessus le dessin cairo."""
    def __init__(self): self.l = []
    def txt(self, s, cx, cy, size, col=CREME, a=1.0, weight="Black", pill=None): self.l.append(("t", s, cx, cy, size, col, a, weight, pill))
    def para(self, s, cx, cy, maxw, size, col=CREME, a=1.0, weight="Black", stroke=0): self.l.append(("p", s, cx, cy, maxw, size, col, a, weight, stroke))

    def draw(self, im):
        for o in self.l:
            if o[0] == "t":
                _, s, cx, cy, size, col, a, weight, pill = o
                B.texte(im, s, cx, cy, size, col, a, 0.01, weight, pill)
            else:
                _, s, cx, cy, maxw, size, col, a, weight, stroke = o
                if a <= 0.01: continue
                f = font(size, weight); lines = wrap(s, f, maxw); lh = size * 1.22
                lay = Image.new("RGBA", (W, int(lh * len(lines) + size)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
                for k, ln in enumerate(lines):
                    d.text((cx, size * 0.6 + k * lh), ln, font=f, fill=col + (int(255 * a),), anchor="mm",
                           stroke_width=stroke, stroke_fill=(20, 10, 36, int(255 * a)))
                im.alpha_composite(lay, (0, int(cy - lay.height / 2)))


def bulle(cr, ops, s, cx, cy, maxw, tail, a, size=40):
    """Bulle de dialogue crème avec une pointe vers (tail)."""
    if a <= 0.01: return
    f = font(size, "Bold"); lines = wrap(s, f, maxw); lh = size * 1.25
    w = max(f.getlength(l) for l in lines) + 70; h = lh * len(lines) + 50
    x0, y0 = cx - w / 2, cy - h / 2; r = 34
    cr.set_source_rgba(0, 0, 0, 0.25 * a); cr.new_sub_path()
    for (px, py, a0) in ((x0 + w - r, y0 + r + 8, -90), (x0 + w - r, y0 + h - r + 8, 0), (x0 + r, y0 + h - r + 8, 90), (x0 + r, y0 + r + 8, 180)):
        cr.arc(px + 6, py, r, math.radians(a0), math.radians(a0 + 90))
    cr.close_path(); cr.fill()
    cr.set_source_rgba(1.0, 0.95, 0.88, a); cr.new_sub_path()
    for (px, py, a0) in ((x0 + w - r, y0 + r, -90), (x0 + w - r, y0 + h - r, 0), (x0 + r, y0 + h - r, 90), (x0 + r, y0 + r, 180)):
        cr.arc(px, py, r, math.radians(a0), math.radians(a0 + 90))
    cr.close_path(); cr.fill()
    bx = min(max(tail[0], x0 + 60), x0 + w - 60)
    cr.move_to(bx - 24, y0 + h - 2); cr.line_to(bx + 24, y0 + h - 2); cr.line_to(tail[0], tail[1]); cr.close_path(); cr.fill()
    ops.para(s, cx, cy + 4, maxw, size, ENCRE, a, "Bold")


class EnqueteBaton:
    def __init__(self, c, base):
        self.c, self.base = c, base; self.apercu = not c.get("audio")
        self.sus = c["suspects"]; self.decor = c.get("decor", "musee")
        assert self.decor in D.DECORS, f"décor inconnu : {self.decor} (choix : {D.DECORS})"
        for r in c["recit"]: assert r["plan"] in PLANS, f"plan inconnu : {r['plan']} (choix : {PLANS})"
        for s_ in self.sus: assert s_["acc"] in B.TEINTE, f"personnage inconnu : {s_['acc']}"

    # ---------- texte lu ----------
    def unites(self):
        c = self.c; u = [("hook", c.get("accroche_tts", c["accroche"]))] + [(f"r{i}", r.get("tts", r["texte"])) for i, r in enumerate(c["recit"])]
        if c.get("appel"): u.append(("appel", c["appel"].get("tts", c["appel"]["texte"])))
        for i, s in enumerate(self.sus): u += [(f"n{i}", s["intro"]), (f"s{i}", s.get("tts", s["dit"]))]
        u.append(("carnet", c["carnet"]))
        if c.get("reponse_precedente"): u.append(("prec", c["reponse_precedente"].get("tts", c["reponse_precedente"]["texte"])))
        return u + [("fin", c["fin"])]

    def texte_a_lire(self):
        return "\n\n".join(t for _, t in self.unites())

    # ---------- voix ----------
    def voix(self, work):
        self.D = {}
        if self.apercu:
            for k, t in self.unites(): self.D[k] = round(0.35 + len(t) / 15.5, 2)
            return
        c = self.c; full = load(os.path.join(self.base, c["audio"])); mots = charger_mots(os.path.join(self.base, c["mots"]))
        units = self.unites(); st = aligner(units, mots); total = len(full) / SR
        cut = {k: point_calme(full, st[k]) for k, _ in units}
        for j, (k, _) in enumerate(units):
            a = cut[k]; b = cut[units[j + 1][0]] if j + 1 < len(units) else total
            seg = full[int(a * SR): int(b * SR)]
            env = np.convolve(np.abs(seg), np.ones(441) / 441, mode="same"); nz = np.nonzero(env > 0.03 * env.max())[0]
            if len(nz): seg = seg[max(0, nz[0] - int(0.03 * SR)): nz[-1] + int(0.12 * SR)]
            p = f"{work}/{k}.wav"; open(p + ".f32", "wb").write(seg.astype(np.float32).tobytes())
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", p + ".f32", p], check=True)
            os.remove(p + ".f32"); self.D[k] = round(len(seg) / SR, 3)
            if k.startswith("s"):                                    # enveloppe pour la bouche
                e = np.abs(seg); n = len(e) // (SR // FPS)
                env = np.array([e[i * (SR // FPS):(i + 1) * (SR // FPS)].mean() for i in range(n)])
                setattr(self, f"env_{k}", env / (env.max() + 1e-9))

    # ---------- montage ----------
    def plan(self):
        D = self.D; out = [("hook", 0.15 + D["hook"] + 0.7, {})]
        for i, r in enumerate(self.c["recit"]): out.append((r["plan"], 0.15 + D[f"r{i}"] + 0.3, {"i": i}))
        if "appel" in D: out.append(("appel", 0.15 + D["appel"] + 0.6, {}))
        for i in range(len(self.sus)):
            tq = 0.35; ts = tq + D[f"n{i}"] + 0.15
            out.append(("sus", ts + D[f"s{i}"] + 0.6, {"i": i, "tq": tq, "ts": ts}))
        out.append(("indices", 0.3 + D["carnet"] + 2.4, {}))
        if "prec" in D: out.append(("prec", 0.3 + D["prec"] + 1.0, {}))
        fin = 0.3 + D["fin"] + 2.8
        reste = MIN_DUR + 0.3 - sum(round(d * FPS) / FPS for _, d, _ in out) - fin
        out.append(("fin", fin + min(6.0, max(0.0, reste)), {}))   # écran du vote allongé (muet) si la vidéo est courte
        t = 0.0; self.tl = []
        for name, d, kw in out:
            d = round(d * FPS) / FPS; self.tl.append((name, t, d, kw)); t += d
        self.total = t

    def voix_debut(self, name, kw):
        """Instant (dans le plan) où commence chaque morceau de voix."""
        if name == "hook": return [("hook", 0.15)]
        if name == "sus": return [(f"n{kw['i']}", kw["tq"]), (f"s{kw['i']}", kw["ts"])]
        if name == "indices": return [("carnet", 0.3)]
        if name == "appel": return [("appel", 0.15)]
        if name == "prec": return [("prec", 0.3)]
        if name == "fin": return [("fin", 0.3)]
        return [(f"r{kw['i']}", 0.15)]

    # ---------- dessin d'un plan ----------
    def scene(self, name, lt, dur, kw, cr, ops):
        c = self.c; sub = None
        if name == "hook":                                         # dès la 1re image : l'objet a disparu + phrase choc
            B.fond(cr, (640, GROUND - 450, 560))
            ox, oy = D.interieur(cr, self.decor, "disparu", lt)
            ty = max(560, oy - 230); B.etiquette(cr, None, "", ox, ty, oy - 60, CORAIL, 1.0)
            ops.txt(c.get("etiquette_hook", "DISPARU !"), ox, ty, 34, ENCRE, 1.0, "Black", CORAIL)
            phr = [p_.strip() + ("" if p_.strip().endswith(("!", "?", ".")) else ".") for p_ in c["accroche"].upper().split(". ") if p_.strip()]
            rows = []                                              # une phrase par ligne (repliée si trop longue)
            for k, p_ in enumerate(phr[:3]):
                sz = 62 if k == 0 else 54
                rows += [(ln, sz, JAUNE if k == 0 else CREME) for ln in wrap(p_, font(sz, "Black"), 940)]
            hh = sum(sz * 1.25 for _, sz, _ in rows) + 70; y = 170
            cr.set_source_rgba(0.08, 0.05, 0.16, 0.88); D.rrect(cr, 40, y, 1000, hh, 36); cr.fill()
            y += 35
            for ln, sz, col in rows: ops.txt(ln, 540, y + sz * 0.62, sz, col, 1.0); y += sz * 1.25
            ops.txt(" ".join(c["titre"]), 540, 1480, 30, (190, 170, 235), fade(lt, 0.4, 99))
        elif name == "lieu":                                       # extérieur du décor + gros texte (heure…)
            r = c["recit"][kw["i"]]; B.fond(cr, (540, GROUND - 300, 700))
            ens = D.exterieur(cr, self.decor, lt)
            if ens: ops.txt(ens[0], ens[1], ens[2], 40, ENCRE if self.decor == "hotel" else CREME, 1.0)
            if r.get("passant"): B.baton(cr, 140 + 80 * math.sin(lt * 0.7), 0.45, phase=lt * 6, acc=r["passant"], t=lt)
            if r.get("ecran"): ops.txt(r["ecran"], 540, 300, 104, JAUNE, fade(lt, 0.2, 99))
            sub = kw["i"]
        elif name == "objet":                                      # lieu du vol : objet présent / vide / disparu
            r = c["recit"][kw["i"]]; B.fond(cr, (640, GROUND - 450, 560))
            ox, oy = D.interieur(cr, self.decor, r.get("etat", "normal"), lt)
            if r.get("perso"):
                entre = r.get("entre", True)
                gx = (-120 + 380 * eout(lt / 1.8)) if entre else 260
                B.baton(cr, gx, 1.0, phase=lt * 7.5 if (entre and lt < 1.7) else None, acc=r["perso"], t=lt)
            if r.get("etiquette"):
                la = ease((lt - 0.9) / 0.35)
                if la > 0:
                    ty = max(260, oy - 230); B.etiquette(cr, None, "", ox, ty, oy - 60, CORAIL, la)
                    ops.txt(r["etiquette"], ox, ty, 34, ENCRE, la, "Black", CORAIL)
            if r.get("ecran"): ops.txt(r["ecran"], 540, 200, 66, CREME, fade(lt, 0.1, 99))
            sub = kw["i"]
        elif name == "document":                                   # fiche avec une ligne surlignée
            r = c["recit"][kw["i"]]
            B.fond(cr, (540, 760, 600)); B.carte(cr, 540, 780, ease(lt / 0.5), surl=ease((lt - 0.9) / 0.6))
            ops.txt(r.get("titre", "RAPPORT").upper(), 540, 505, 30, CREME, ease(lt / 0.5))
            ops.txt(r["ligne"], 540, 863, 27 if len(r["ligne"]) < 26 else 23, ENCRE, ease((lt - 1.2) / 0.4)); sub = kw["i"]
        elif name == "perso":                                      # un personnage, une bulle
            r = c["recit"][kw["i"]]; B.fond(cr, (540, GROUND - 250, 600))
            B.baton(cr, 540, 1.1, acc=r["perso"], t=lt, talk=(0.5 + 0.5 * math.sin(lt * 17)) if r.get("parle") and lt < dur - 0.4 else 0)
            if r.get("bulle"): bulle(cr, ops, r["bulle"], 640, 700, 600, (590, GROUND - 380), ease((lt - 0.3) / 0.3), 50)
            if r.get("ecran"): ops.txt(r["ecran"], 540, 300, 58, CREME, fade(lt, 0.3, 99))
            sub = kw["i"]
        elif name == "titre":                                      # gros texte seul (transition, chiffre clé)
            r = c["recit"][kw["i"]]; B.fond(cr, (540, 760, 640))
            ops.para(r["ecran"], 540, 760, 900, 92, JAUNE, eout(lt / 0.4)); sub = kw["i"]
        elif name in ("reunion", "annonce", "interroge"):
            r = c["recit"][kw["i"]]; B.fond(cr, (620, GROUND - 200, 640))
            xs = [470, 690, 900]
            for k, s in enumerate(self.sus):
                ap = ease((lt - 0.2 - k * 0.25) / 0.45) if name == "reunion" else 1.0
                B.baton(cr, xs[k], 0.9, acc=s["acc"], face=-1, a=ap, pose="seau" if s["acc"] == "menage" else None, t=lt + k)
                if name == "interroge":
                    la = ease((lt - 0.3 - k * 0.35) / 0.35)
                    if la > 0:
                        ty = 680 + (k % 2) * 76; B.etiquette(cr, None, "", xs[k], ty, GROUND - 330, pill(s["acc"]), la)
                        ops.txt(s["nom"].upper(), xs[k], ty, 28, ENCRE, la, "Black", pill(s["acc"]))
            ix = (-130 + 330 * eout(lt / 1.5)) if name == "reunion" else 200
            B.baton(cr, ix, 1.0, phase=lt * 7.5 if (name == "reunion" and lt < 1.4) else None, acc="inspecteur", t=lt,
                    pose="pointe" if name == "interroge" else None, talk=(0.6 + 0.4 * math.sin(lt * 18)) if name == "annonce" and lt < dur - 0.4 else 0)
            if r.get("ecran"): ops.txt(r["ecran"], 540, 330, 72, CREME, fade(lt, 0.2, 99))
            if name == "annonce": bulle(cr, ops, r["bulle"], 470, 640, 640, (230, GROUND - 400), ease((lt - 0.2) / 0.3), 46)
            if name != "annonce": sub = kw["i"]
        elif name == "appel":                                      # « ton suspect en commentaire » + ligne de partage
            B.fond(cr, (620, GROUND - 200, 640)); xs = [300, 540, 780]
            for k, s in enumerate(self.sus):
                B.baton(cr, xs[k], 0.9, acc=s["acc"], face=-1 if k else 1, pose="seau" if s["acc"] == "menage" else None, t=lt + k)
                ty = 700 + (k % 2) * 76; B.etiquette(cr, None, "", xs[k], ty, GROUND - 330, pill(s["acc"]), 1.0)
                ops.txt(s["nom"].upper(), xs[k], ty, 28, ENCRE, 1.0, "Black", pill(s["acc"]))
                ops.txt(LETTRES[k], xs[k], 480, 110, JAUNE, ease((lt - 0.2 - 0.2 * k) / 0.3))
            sub = "appel"
        elif name == "sus":
            i = kw["i"]; s = self.sus[i]; B.fond(cr, (640, GROUND - 260, 600))
            B.baton(cr, 210, 0.95, acc="inspecteur", pose="loupe", t=lt)
            env = getattr(self, f"env_s{i}", None); fi = int((lt - kw["ts"]) * FPS)
            talk = (env[fi] * 1.4 if env is not None and 0 <= fi < len(env) else
                    ((0.5 + 0.5 * math.sin(lt * 17)) if self.apercu and kw["ts"] <= lt < dur - 0.6 else 0))
            p = eout((lt - 0.05) / 0.45)
            B.baton(cr, 700 + (1 - p) * 500, 1.15, acc=s["acc"], face=-1, pose="seau" if s["acc"] == "menage" else None, t=lt, talk=talk)
            ops.txt(f"SUSPECT {LETTRES[i]}", 540, 200, 48, JAUNE, fade(lt, 0.0, 99))
            ops.txt(s["nom"].upper(), 540, 282, 44, ENCRE, ease(lt / 0.3), "Black", pill(s["acc"]))
            bulle(cr, ops, s["dit"], 560, 620, 760, (680, GROUND - 450), ease((lt - kw["ts"] + 0.15) / 0.3), 40)
        elif name == "indices":
            B.fond(cr, (540, 700, 640))
            ops.txt("LES INDICES", 540, 300, 76, JAUNE, ease(lt / 0.4))
            for k, s in enumerate(self.c["indices"]):
                a = ease((lt - 0.5 - k * 0.6) / 0.4); y = 520 + k * 210
                if a <= 0: continue
                cr.set_source_rgba(0.36, 0.25, 0.56, a); x0 = 90 + (1 - a) * 60
                cr.new_sub_path(); r = 40
                for (px, py, a0) in ((x0 + 900 - r, y - 75 + r, -90), (x0 + 900 - r, y + 75 - r, 0), (x0 + r, y + 75 - r, 90), (x0 + r, y - 75 + r, 180)):
                    cr.arc(px, py, r, math.radians(a0), math.radians(a0 + 90))
                cr.close_path(); cr.fill()
                cr.set_source_rgba(*GOLD, a); cr.arc(x0 + 85, y, 44, 0, 2 * math.pi); cr.fill()
                ops.txt(str(k + 1), x0 + 85, y, 50, ENCRE, a)
                ops.para(s, x0 + 160 + 360, y, 680, 42, CREME, a, "Bold")
            sub = "carnet"
        elif name == "prec":                                       # solution de l'enquête précédente
            r = c["reponse_precedente"]; B.fond(cr, (540, GROUND - 260, 600))
            ops.txt("LA SOLUTION DE LA DERNIÈRE ENQUÊTE", 540, 210, 36, ENCRE, ease(lt / 0.3), "Black", JAUNE)
            if r.get("titre"): ops.txt(r["titre"].upper(), 540, 300, 50, CREME, ease((lt - 0.1) / 0.3))
            if r.get("acc") in B.TEINTE:
                p = eout((lt - 0.1) / 0.45)
                B.baton(cr, 540 + (1 - p) * 500, 1.15, acc=r["acc"], face=-1, pose="seau" if r["acc"] == "menage" else None, t=lt)
            la = ease((lt - 0.6) / 0.3)
            if la > 0:
                ty = 560; B.etiquette(cr, None, "", 540, ty, GROUND - 470, CORAIL, la)
                ops.txt(("C'ÉTAIT " + r["nom"] + " !").upper() if r.get("nom") else "COUPABLE !", 540, ty, 34, ENCRE, la, "Black", CORAIL)
            sub = "reponse_precedente"
        elif name == "fin":
            B.fond(cr, (540, GROUND - 250, 600))
            for k, (sx, s) in enumerate(zip([300, 540, 780], self.sus)):
                B.baton(cr, sx, 0.85, acc=s["acc"], a=0.55, pose="seau" if s["acc"] == "menage" else None, t=lt + k)
                ops.txt(LETTRES[k], sx, GROUND - 420, 90, JAUNE, ease((lt - 0.3 - 0.15 * k) / 0.35))
                ops.txt(s["nom"].upper(), sx, GROUND + (130 if k == 1 else 70), 26, ENCRE, ease((lt - 0.3) / 0.4) * 0.9, "Black", pill(s["acc"]))
            q = eout((lt - 0.3) / 0.5)
            g = cairo.RadialGradient(540, 640, 0, 540, 640, 260); g.add_color_stop_rgba(0, *GOLD, 0.3 * q); g.add_color_stop_rgba(1, *GOLD, 0)
            cr.set_source(g); cr.arc(540, 640, 260, 0, 2 * math.pi); cr.fill()
            ops.txt("?", 540, 650, 220, JAUNE, q)
            ops.para(self.c["question_fin"], 540, 330, 900, 70, CREME, ease(lt / 0.4))
            ops.txt("VOTE A, B OU C EN COMMENTAIRE", 540, 1480, 34, ENCRE, ease((lt - 1.0) / 0.4), "Black", JAUNE)
            ops.txt("Réponse dans la prochaine enquête", 540, 1570, 34, CREME, ease((lt - 1.6) / 0.4))
        # sous-titre
        if sub is not None:
            s = self.c["recit"][sub]["texte"] if isinstance(sub, int) else (self.c[sub]["texte"] if sub in ("appel", "reponse_precedente") else self.c[sub])
            ops.para(s, 540, 1430, 900, 46, CREME, ease((lt - 0.1) / 0.25), "Black", 5)

    def frame(self, t):
        k = max(j for j, (_, t0, _, _) in enumerate(self.tl) if t >= t0 - 1e-9)
        name, t0, d, kw = self.tl[k]; lt = t - t0
        img = self.rendu(name, lt, d, kw)
        if k > 0 and lt < XF:                                         # fondu enchaîné
            pn, p0, pd, pk = self.tl[k - 1]
            img = Image.blend(self.rendu(pn, pd + lt, pd, pk), img, ease(lt / XF))
        return img

    def rendu(self, name, lt, dur, kw):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf); ops = Ops()
        self.scene(name, lt, dur, kw, cr, ops)
        buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
        im = Image.fromarray(buf[:, :, [2, 1, 0, 3]].copy(), "RGBA"); ops.draw(im)
        return im.convert("RGB")

    # ---------- son ----------
    def audio(self, work, wav):
        tr = Track(self.total)
        for name, t0, d, kw in self.tl:
            if t0 > 0: tr.add(tr.sfx, WHOOSH, t0, 0.08)
            if not self.apercu:
                for key, off in self.voix_debut(name, kw): tr.add(tr.voice, load(f"{work}/{key}.wav"), t0 + off)
        tr.sfx *= self.c.get("volume_bruitages", 0.3)
        if self.apercu: tr.voice[:100] = 1e-4
        mixdown(tr, wav, music_gain=0.35 if self.c.get("musique", True) else 0.0, soft=True, chords=CHORDS, bpm=78)


def main(src):
    c = json.load(open(src)); base = os.path.dirname(os.path.abspath(src))
    nom = os.path.basename(src)[:-5]; work = f"/tmp/enigmatik/{nom}"; os.makedirs(work, exist_ok=True)
    o = EnqueteBaton(c, base); o.voix(work); o.plan()
    out = os.path.join(base, "..", "videos", nom + ".mp4"); out = os.path.abspath(out)
    if "--images" in sys.argv:
        for name, t0, d, kw in o.tl: o.frame(t0 + d * 0.7).save(f"{work}/plan_{t0:05.1f}_{name}.jpg", quality=85)
        print(work); return
    o.audio(work, f"{work}/mix.wav")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", f"{work}/mix.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    for f in range(int(o.total * FPS)): p.stdin.write(o.frame(f / FPS).tobytes())
    p.stdin.close(); p.wait(); os.replace(out + ".tmp.mp4", out)
    print(json.dumps({"video": out, "duree": round(o.total, 1), "apercu": o.apercu}))
    if o.total < MIN_DUR: print(f"ATTENTION : vidéo de {o.total:.1f} s, moins de {MIN_DUR:.0f} s")


if __name__ == "__main__":
    if "--texte" in sys.argv:
        c = json.load(open(sys.argv[1])); print(EnqueteBaton(c, ".").texte_a_lire())
    else: main(sys.argv[1])
