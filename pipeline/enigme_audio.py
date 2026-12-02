"""Vidéo « Énigmes » avec la voix ElevenLabs (Tomas).

Ce que la voix lit, dans l'ordre (une seule prise ElevenLabs par vidéo) :
  accroche (« Seulement 1 % des gens… »), puis pour chaque énigme « Énigme N. <question> » et « Réponse : … ! »,
  juste après la réponse 1 la phrase « commentaire » (« Note tes réponses en commentaire ! »),
  entre l'énigme 3 et l'énigme 4 la phrase « milieu » (« N'hésite pas à t'abonner pour plus de quiz ! »),
  et à la fin la phrase « fin » (courte : « Alors, combien sur cinq ? »).
Ouverture (depuis le 01/12) : PAS d'écran d'accroche séparé. L'énigme 1 est à l'écran dès la première image ;
l'accroche est lue par-dessus et affichée en bandeau en haut, puis le bandeau laisse la place à « ÉNIGME 1/5 ».
La phrase « commentaire » s'affiche dans le même bandeau après la réponse 1. « partage » (texte seul, non lu)
s'affiche sur l'écran du milieu.
  Jamais les propositions, les cases, les symboles ni l'explication.

Champs en plus du format de enigme.py :
  "accroche": {"texte": "..."}   "commentaire": {"texte": "..."}   "milieu": {"texte": "..."}   "fin": {"texte": "..."}
  (+ "tts" si lu autrement)       "partage": {"texte": "Envoie ce quiz à quelqu'un qui se croit malin"} (affiché, non lu)
  "audio": "voix/<date>_enigmes.mp3"      "mots": "voix/<date>_enigmes_mots.json" (transcription words.json)
Sans "audio", la vidéo est fabriquée SANS voix (aperçu pour valider les énigmes avant de payer la voix).
Texte à faire lire : python3 pipeline/enigme_audio.py contenu/<date>_enigmes.json --texte
Bruitages : « volume_bruitages » (0.3 par défaut), transitions encore plus discrètes.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from enigme import Enigmes, CHORDS, TEMPS, DARK, wrap2, CX, CX0, CW
from enquete_audio import _tokens, point_calme, charger_mots

MUET = {"intro": 2.6, "mid": 2.6, "outro": 2.6}      # durée des écrans sans voix (s)


def question(e, i):
    f = e["format"]
    if e.get("tts"): q = e["tts"]
    elif f == "suite": q = e.get("consigne", "Quel nombre complète la suite ?")
    elif f == "intrus": q = "Trouve l'intrus !"
    elif f == "symboles": q = "Chaque symbole cache un nombre. Combien vaut la dernière ligne ?"
    else: q = e["texte"]
    return f"Énigme {i}. {q}"


def lignes(c):
    """Toutes les phrases lues, dans l'ordre : (clé, texte)."""
    out = [("intro", c["accroche"].get("tts", c["accroche"]["texte"]))] if c.get("accroche") else []
    for i, e in enumerate(c["enigmes"], 1):
        out += [(f"q{i}", question(e, i)), (f"a{i}", f"Réponse : {e.get('tts_reponse', e['reponse'])} !")]
        if i == 1 and c.get("commentaire"): out.append(("cta", c["commentaire"].get("tts", c["commentaire"]["texte"])))
        if i == 3 and c.get("milieu"): out.append(("mid", c["milieu"].get("tts", c["milieu"]["texte"])))
    if c.get("fin"): out.append(("outro", c["fin"].get("tts", c["fin"]["texte"])))
    return out


def texte_a_lire(c):
    return "\n\n".join(t for _, t in lignes(c))


class EnigmesAudio(Enigmes):
    def __init__(self, c, work, base):
        super().__init__(c, work); self.base = base; self.apercu = not c.get("audio")

    def voices(self):
        c, w = self.c, self.work
        self.DUR = dict(MUET)
        if self.apercu:                                   # aperçu sans voix : durées estimées
            for k, t in lignes(c):
                if k[0] in "qa": self.DUR[k] = round(0.9 + len(t) / 15, 2) if k[0] == "q" else 1.7
                elif k in ("intro", "cta"): self.DUR[k] = round(0.3 + len(t) / 15, 2)
            return
        src = os.path.join(self.base, c["audio"]); mots = charger_mots(os.path.join(self.base, c["mots"]))
        full = load(src); total = len(full) / SR
        seq = [(tk, m["start"]) for m in mots for tk in _tokens(m["text"])[:1]]
        keys = [k for k, _ in lignes(c)]; st = {}
        rep = {"enigme": [t for tk, t in seq if tk == "enigme"], "reponse": [t for tk, t in seq if tk == "reponse"]}
        if len(rep["enigme"]) != 5 or len(rep["reponse"]) != 5:
            raise SystemExit(f"transcription inattendue : {len(rep['enigme'])} « énigme » et {len(rep['reponse'])} « réponse » (5 attendus)")
        for i in range(5): st[f"q{i+1}"] = rep["enigme"][i]; st[f"a{i+1}"] = rep["reponse"][i]
        if "intro" in keys: st["intro"] = 0.0
        if "cta" in keys:                                  # 1er mot de la phrase « commentaire », entre réponse 1 et énigme 2
            mot1 = _tokens(dict(lignes(c))["cta"])[0]
            st["cta"] = next(t for tk, t in seq if tk == mot1 and st["a1"] < t < st["q2"])
        if "mid" in keys:                                  # 1er mot de la phrase du milieu, après la réponse 3
            mot1 = _tokens(dict(lignes(c))["mid"])[0]
            st["mid"] = next(t for tk, t in seq if tk == mot1 and st["a3"] < t < st["q4"])
        if "outro" in keys:                                # 1er mot de la phrase de fin, après la réponse 5
            mot1 = _tokens(dict(lignes(c))["outro"])[0]
            st["outro"] = next(t for tk, t in seq if tk == mot1 and t > st["a5"] + 0.3)
        for a, b in zip(keys, keys[1:]): assert st[a] < st[b], f"ordre inattendu entre {a} et {b}"
        cut = {k: point_calme(full, st[k]) for k in keys}
        for j, k in enumerate(keys):
            a = cut[k]; b = cut[keys[j + 1]] if j + 1 < len(keys) else total
            seg = full[int(a * SR): int(b * SR)]
            env = np.convolve(np.abs(seg), np.ones(441) / 441, mode="same")          # silences de début/fin retirés
            nz = np.nonzero(env > 0.03 * env.max())[0]
            if len(nz): seg = seg[max(0, nz[0] - int(0.04 * SR)): min(len(seg), nz[-1] + int(0.15 * SR))]
            p = f"{w}/{k}.wav"
            open(p + ".f32", "wb").write(seg.astype(np.float32).tobytes())
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", p + ".f32", p], check=True)
            os.remove(p + ".f32"); d = round(len(seg) / SR, 3)
            self.DUR[k] = max(MUET[k], d + 0.3) if k in ("mid", "outro") else d

    # ---------- zone visible TikTok (02/12) ----------
    # Sur un téléphone, TikTok rogne ~50 px de chaque côté, la barre de recherche / les onglets cachent le haut
    # (~225 px), les boutons sont à droite (x > 890 entre y 930 et 1600) et la légende en bas (y > 1575).
    # Le contenu dessiné (x 50-950, y 165-1350) est donc réduit (×0.89) et recalé dans x 85-890, y 320-1375.
    SAFE_S, SAFE_X, SAFE_Y = 0.89, 85 - 0.89 * 50, 320 - 0.89 * 165

    def _safe(self, im):
        if not hasattr(self, "_safe_mask"):
            w, h = round(im.width * self.SAFE_S), round(im.height * self.SAFE_S); f = 30
            m = Image.new("L", (w, h), 255); dm = ImageDraw.Draw(m)
            for k in range(f):                                  # bords fondus : pas de couture avec le fond
                v = int(255 * k / f); dm.rectangle([k, k, w - 1 - k, h - 1 - k], outline=v)
            self._safe_mask = m
        m = self._safe_mask; out = self.BG.copy().convert("RGBA")
        out.paste(im.resize(m.size, Image.LANCZOS), (round(self.SAFE_X), round(self.SAFE_Y)), m)
        return out

    def frame_fn(self, name):
        f = super().frame_fn(name)
        return lambda t: self._safe(f(t))

    # ---------- ouverture directe sur l'énigme 1 ----------
    def timing(self, i):
        if i != 1: return super().timing(i)
        qd, ad = self.DUR["q1"], self.DUR["a1"]
        t_voice = (0.15 + self.DUR["intro"] + 0.2) if "intro" in self.DUR and self.c.get("accroche") else 0.25
        t_cd = max(t_voice + qd + 0.3, 1.6); t_rev = t_cd + TEMPS[0]; t_ans = t_rev + 0.25; end = t_ans + ad + 0.8
        T = dict(t_voice=t_voice, t_cd=t_cd, t_rev=t_rev, t_ans=t_ans, n=TEMPS[0])
        if "cta" in self.DUR:
            T["t_cta"] = t_ans + ad + 0.35; end = T["t_cta"] + self.DUR["cta"] + 0.7
        T["end"] = round(end * FPS) / FPS
        return T

    def timeline(self):
        r = lambda x: round(x * FPS) / FPS
        tl = []
        for i in range(1, 6):
            tl.append((f"q{i}", self.timing(i)["end"]))
            if i == 3: tl.append(("mid", r(0.3 + self.DUR["mid"] + 0.6)))
        tl.append(("outro", r(0.3 + self.DUR["outro"] + 1.6)))
        return tl

    def bandeau(self, im, texte, a, sc=1.0):
        """Bandeau jaune en haut de l'écran (à la place de « ÉNIGME N/5 »), 2 lignes maximum."""
        if a <= 0: return
        for sz in (56, 50, 44, 40, 36):
            lines = wrap2(texte.upper(), font(sz, "Black"), CW - 60)
            if len(lines) <= 2: break
        h = 150 if len(lines) == 2 else 112
        img, p = rr_image(CW + 20, h, 34, self.A1)
        dl = ImageDraw.Draw(img); lh = int(sz * 1.18); y0 = p + h / 2 - (len(lines) - 1) * lh / 2
        for k, ln in enumerate(lines): dl.text((p + (CW + 20) / 2, y0 + k * lh), ln, font=font(sz, "Black"), fill=DARK, anchor="mm")
        paste(im, img, CX0 - 10 - p, 240 - h / 2 - p, alpha=min(1, a), scale=sc)

    def draw_q(self, i, t, A, T):
        im = super().draw_q(i, max(t, min(1.4, T["t_cd"] - 0.05)) if i == 1 else t, A, T)   # énigme 1 complète dès la 1re image
        if i != 1: return im
        acc = self.c.get("accroche")
        if acc:                                             # accroche lue par-dessus l'énigme 1
            fin = T["t_voice"] + 0.15
            a = 1.0 if t < fin else 1 - (t - fin) / 0.3
            self.bandeau(im, acc["texte"], a, 1.06 - 0.06 * ease_out(t / 0.25))
        if "t_cta" in T and t >= T["t_cta"] - 0.1:         # appel au commentaire après la réponse 1
            lp = (t - T["t_cta"] + 0.1) / 0.3
            self.bandeau(im, self.c["commentaire"]["texte"], lp * 1.5, 0.85 + 0.15 * ease_back(lp))
        return im

    def check_frames(self):
        out = [("q1", 0.6)]
        for i in range(1, 6):
            T = self.timing(i); out += [(f"q{i}", T["t_cd"] + 1.3), (f"q{i}", T["t_rev"] + 1.5)]
            if i == 1 and "t_cta" in T: out.append(("q1", T["t_cta"] + 0.8))
        return out + [("mid", 2.4), ("outro", 3.0)]

    def draw_intro(self, t):
        acc = self.c.get("accroche")
        if not acc: return super().draw_intro(t)
        h = self.hook; self.hook = (h[0], "", h[2])
        im = super().draw_intro(t); self.hook = h
        for sz in (58, 52, 46, 40):                         # tient toujours sur 2 lignes
            lines = wrap2(acc["texte"].upper(), font(sz, "Black"), CW)
            if len(lines) <= 2: break
        lay = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        for k, ln in enumerate(lines):
            dl.text((CX, 50 + k * int(sz * 1.24)), ln, font=font(sz, "Black"), fill=WHITE, anchor="mm", stroke_width=6, stroke_fill=(8, 8, 18))
        paste(im, lay, 0, 830, alpha=min(1, t * 4), scale=1.06 - 0.06 * ease_out(t / 0.3))
        return im

    def audio(self, tl, wav):
        total = sum(d for _, d in tl); tr = Track(total); t0 = 0.0; w = self.work
        voix = lambda k: (not self.apercu) and os.path.exists(f"{w}/{k}.wav")
        WH = 0.1                                           # transitions (whoosh) très discrètes
        for name, dur in tl:
            if name in ("intro", "mid", "outro"):
                tr.add(tr.sfx, WHOOSH, t0, WH)
                if voix(name): tr.add(tr.voice, load(f"{w}/{name}.wav"), t0 + 0.2)
                if name == "outro": tr.add(tr.sfx, DING, t0 + 1.2, 0.25)
            else:
                i = int(name[1:]); T = self.timing(i)
                if i > 1: tr.add(tr.sfx, WHOOSH, t0, WH)
                if i == 1 and voix("intro"): tr.add(tr.voice, load(f"{w}/intro.wav"), t0 + 0.15)
                if voix(f"q{i}"): tr.add(tr.voice, load(f"{w}/q{i}.wav"), t0 + T["t_voice"])
                for k in range(T["n"]):
                    tr.add(tr.sfx, TICK if k % 2 == 0 else TOCK, t0 + T["t_cd"] + k, 0.45 if T["n"] - k > 2 else 0.7)
                tr.add(tr.sfx, DING, t0 + T["t_rev"], 0.45)
                if voix(f"a{i}"): tr.add(tr.voice, load(f"{w}/a{i}.wav"), t0 + T["t_ans"])
                if "t_cta" in T and voix("cta"): tr.add(tr.voice, load(f"{w}/cta.wav"), t0 + T["t_cta"])
            t0 += dur
        tr.sfx *= self.c.get("volume_bruitages", 0.3)
        if self.apercu: tr.voice[:100] = 1e-4               # piste voix vide (évite une division par zéro)
        mixdown(tr, wav, chords=CHORDS, bpm=92)


if __name__ == "__main__" and "--texte" in sys.argv:
    print(texte_a_lire(json.load(open(sys.argv[1]))))
