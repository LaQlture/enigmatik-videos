> **ARRÊT TOTAL demandé par l'utilisateur le 04/12/2026 à 00 h 32 : ne plus rien générer ni programmer pour Enigmatik (vidéos, carrousels, analyses). Tâches programmées désactivées.**

# Carrousels photo TikTok Enigmatik — 2 par jour, ÉNIGMES, sans voix (aucun crédit ElevenLabs)

Décidé le 03/12 : 2 carrousels par jour pour gagner des abonnés en attendant la monétisation.
**Les carrousels sont des ÉNIGMES** (3 énigmes + leurs réponses). Les ENQUÊTES restent en VIDÉO uniquement — jamais
d'enquête en carrousel.

**Livraison (validée le 03/12 au soir après un test réussi) : RAPPEL BUFFER à 8 h 00 (heure de Paris), JAMAIS de
publication automatique.** `schedulingType: "notification"` : Buffer enregistre les 8 images dans la galerie du
téléphone de l'utilisateur et lui envoie la notification ; il choisit la musique et publie lui-même sur TikTok
« enigmatik.1 ». La légende est mise dans le post Buffer (il n'a rien à écrire). Jamais YouTube, jamais la.qlture.

Suivi dans `historique_carrousels.json` : `date` = jour où le carrousel doit être publié, `envoye_le` = jour où le rappel Buffer a
été programmé (null = pas encore programmé). Les fichiers `carrousels/<date>_<n>.json` gardent le nom du jour
où ils ont été fabriqués : c'est l'historique qui fait foi pour la date de publication.

## Format (validé le 03/12) — 8 images
1. couverture (inspecteur + gros « ? » + accroche) → 2. énigme 1 → 3. réponse 1 → 4. énigme 2 → 5. réponse 2
→ 6. énigme 3 → 7. réponse 3 → 8. « Combien sur 3 ? » + abonne-toi.
Modèles : `carrousels/2026-12-04_1.json` et `carrousels/2026-12-04_2.json` (`"type": "enigmes"`).

## Chaque soir (tâche « Carrousels Enigmatik », 20 h 41)
1. Date cible = demain (Paris). Compter dans `historique_carrousels.json` les carrousels prévus à cette date : il en
   faut 2. Ceux déjà fabriqués mais pas encore envoyés (`envoye_le` null) sont envoyés tels quels ; fabriquer seulement
   ceux qui manquent. Si 2 posts à images sont déjà prévus demain sur enigmatik.1 dans Buffer → ne rien faire.
2. Pour chaque carrousel à fabriquer, écrire `carrousels/<date du jour de fabrication>_<n>.json` avec 3 énigmes.
   - **Difficulté croissante** dans chaque carrousel : énigme 1 faisable (accroche), énigme 2 piège d'intuition,
     énigme 3 vraiment dure (la plupart échouent). Jamais d'énigme « d'enfant ».
   - **3 catégories différentes par carrousel**, à varier entre :
     `Allumettes` (visuel `allumettes`), `Suite` / `Parking` (visuel `suite`), `Logique` / `Devinette` / `Calcul` /
     `Piège` (sans visuel : `visuel` absent → l'inspecteur qui réfléchit).
   - **Allumettes** : `{"type":"allumettes","expr":"8+3-4=0","solution":"9+3-4=8","deplacee":[indice, segment]}`
     (chiffres 7 segments a-g, `+` = h+v, `-` = h). `deplacee` = caractère et segment où l'allumette ARRIVE (doré).
     **Obligatoire** : vérifier avec le solveur (ci-dessous) que l'équation de départ est fausse et qu'il existe
     **UNE SEULE** solution en déplaçant une allumette.
   - **Suite** : `{"type":"suite","termes":[...,"?"],"solution":[...]}` — règle unique et vérifiée en python
     (calculer chaque terme). Termes > 3 caractères → affichage en colonne automatiquement (6 termes max).
   - Logique / devinette : une seule réponse défendable ; vérifier le raisonnement (calcul en python si chiffré).
   - **Anti-doublon** : jamais une énigme déjà dans `historique_carrousels.json` NI dans `historique.json` (anciens
     quiz vidéo : machines, escargot, raquette/balle, train/tunnel, père de Marie, doubler le 2e, etc.), ni une
     simple variante chiffrée de l'une d'elles.
   - Textes : `question` ≤ 150 caractères, `reponse` courte (≤ 20 caractères), `explication` ≤ 150 caractères
     (3 lignes max), `categorie` 1 mot. `accroche` : 2 phrases courtes, jamais de « x % des gens » ni de fait
     invérifiable.
   - `serie` : « ÉNIGMES N°X » (X = `numeros.json` → `carrousel` + 1), `score` : « COMBIEN SUR 3 ? ».
   - `legende` : « Énigmes n°X 🧠 … Ton score en commentaire 👇 » + **5 hashtags MAX** (ex. #enigme #cassetete
     #logique #defi #fyp). Toujours « n°X », jamais « #X ».
3. `python3 pipeline/carrousel.py carrousels/<fichier>.json` → 8 images. Ouvrir avec Read une planche réduite des
   8 images : texte lisible, rien qui se chevauche, rien de coupé, rien sous y ≈ 1560 ni à droite de x 890 entre
   y 930 et 1600 (boutons TikTok).
4. Commit + push, puis liens épinglés au commit :
   `https://raw.githubusercontent.com/LaQlture/enigmatik-videos/<commit>/carrousels/<fichier>/01.png` … `08.png`
   → vérifier un code 200 pour chaque image. Buffer `create_post` pour chaque carrousel de demain : `channelId`
   d'enigmatik.1 (6b08d5d08541f09ecbb9b47c), `schedulingType: "notification"`, `mode: "customScheduled"`,
   `dueAt: <date>T08:00:00+01:00` (+02:00 l'été), `text` = la légende, `assets` = les 8 images dans l'ordre
   (`{"image": {"url": …, "metadata": {"altText": …}}}`). Buffer refuse deux posts identiques trop rapprochés.
5. Mettre à jour `historique_carrousels.json` (numero, date de publication, envoye_le, et pour chaque énigme :
   categorie, cle, reponse) et `numeros.json` (`carrousel`), puis commit + `git -c push.negotiate=true push origin main`.
6. Résumé : pour chaque carrousel de demain, les 3 énigmes et leurs réponses (une ligne chacune).

## Solveur allumettes (à coller dans /tmp/solve.py)
```python
SEG = {"0":"abcdef","1":"bc","2":"abged","3":"abgcd","4":"fgbc","5":"afgcd","6":"afgedc","7":"abc","8":"abcdefg","9":"abcdfg","+":"hv","-":"h"}
INV = {frozenset(v): k for k, v in SEG.items()}
def ok(e):
    l, r = e.split("=")
    try: return eval(l) == int(r)
    except Exception: return False
def moves(e):
    out = []
    for i, ch in enumerate(e):
        if ch == "=": continue
        for s in SEG[ch]:
            rem = frozenset(SEG[ch]) - {s}
            if rem not in INV: continue
            e1 = e[:i] + INV[rem] + e[i+1:]
            for j, c2 in enumerate(e1):
                if c2 == "=": continue
                for t in "abcdefghv":
                    add = frozenset(SEG[c2]) | {t}
                    if t in SEG[c2] or add not in INV: continue
                    e2 = e1[:j] + INV[add] + e1[j+1:]
                    if ok(e2): out.append((e2, j, t))
    return out
# garder seulement si not ok(expr) et len(set(m[0] for m in moves(expr))) == 1 ; deplacee = [j, t]
```
