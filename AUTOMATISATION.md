> **ARRÊT TOTAL demandé par l'utilisateur le 04/12/2026 à 00 h 32 : ne plus rien générer ni programmer pour Enigmatik (vidéos, carrousels, analyses). Tâches programmées désactivées.**

# Production quotidienne — Enigmatik (TikTok @enigmatik.1)

Mode d'emploi suivi chaque jour par la tâche programmée. **Une vidéo par jour, publiée à 12 h 00 (heure de Paris)
sur TikTok (@enigmatik.1) et YouTube Shorts (chaîne Enigmatik).**
**Rythme depuis le 03/12 (décision de l'utilisateur) : 1 ENQUÊTE par jour, tous les jours. Plus de quiz**
(les enquêtes marchent 2 fois mieux ; on veut les analyser seules). Ne JAMAIS remplacer une enquête par un quiz,
même faute de crédits : voir l'étape 1. Les sections « quiz » plus bas ne servent plus que si l'utilisateur le redemande.

**Les 4 règles qui viennent des stats (à respecter dans chaque vidéo) :**
1. **Tout se joue dans les 3 premières secondes** (les gens partaient après 6 à 8 s) : la vidéo démarre directement
   sur l'énigme 1 (quiz) ou sur l'objet disparu avec une phrase choc (enquête). Le montage le fait tout seul ;
   le texte doit suivre : accroche courte et percutante.
2. **Le commentaire se demande tôt** (presque personne ne voit la fin) : phrase « commentaire » après l'énigme 1
   (quiz), phrase « appel » juste avant les interrogatoires (enquête : un seul message, en sous-titre).
3. **Une raison de partager** : dans la légende (quiz et enquête) ; pour le quiz, aussi le champ « partage »
   affiché sur l'écran du milieu (non lu). Pas de ligne de partage à l'écran dans les enquêtes.
4. **Textes courts** (budget de crédits ElevenLabs, voir étape 1) : quiz ≤ 700 caractères lus, enquête ≤ 920.

Fichiers du jour : quiz → `contenu/<date>_enigmes.json` / `videos/<date>_enigmes.mp4` ;
enquête → `contenu/<date>_enquete.json` / `videos/<date>_enquete.mp4`.

## 0. Avant tout
```bash
bash pipeline/setup.sh
```
- Buffer : `get_account` (organisation « My organization »), `list_channels` → chaîne TikTok **enigmatik.1**
  (**jamais la.qlture**). `list_posts` sur enigmatik.1 avec `status: ["scheduled","sent"]` et `dueAt` = aujourd'hui :
  s'il y a déjà un post pour aujourd'hui → **s'arrêter** (rien à faire).
- Si la vidéo du jour existe déjà dans `videos/` (fabriquée à l'avance) → aller directement à l'étape 6.

## 1. Crédits ElevenLabs (budget du mois)
`account_get_usage` : `reste = character_limit − character_count` ; date de recharge = `next_character_count_reset_unix`
(heure de Paris). `jours = nombre de vidéos encore à faire avant la recharge, aujourd'hui compris` (si la recharge
tombe avant 9 h 30 un jour donné, ce jour-là ne compte pas). `moyenne = reste ÷ jours`.
- Si `reste ≥ 1 000` → enquête (≤ 920 caractères lus, mesurés avec `--texte`).
- Sinon : ne rien générer, ne PAS faire de quiz à la place, envoyer un message clair : crédits épuisés, date de
  recharge, et proposer de passer au forfait ElevenLabs « Creator » (l'utilisateur décide), puis s'arrêter.
- Dans le résumé de chaque jour, indiquer `reste` et le nombre d'enquêtes encore possibles (`reste ÷ 950`) avant la
  recharge ; si ce nombre est inférieur à `jours`, prévenir l'utilisateur dès maintenant (le compte ElevenLabs est
  aussi utilisé par Revers, qui consomme ~2 700 crédits par épisode).

## 2A. QUIZ → `contenu/<date>_enigmes.json`
Exemples validés par l'utilisateur : `contenu/2026-11-28_enigmes.json` et `contenu/2026-11-30_enigmes.json`.
```json
{
 "type": "enigmes", "date": "AAAA-MM-JJ",
 "voix_elevenlabs": {"voice_id": "eaGBbHXreemvYFjnRcMw", "nom": "Tomas", "model_id": "eleven_v4"},
 "accroche": {"texte": "Seulement 1 % trouvent les 5 réponses !"},
 "commentaire": {"texte": "Note tes réponses en commentaire !"},
 "milieu": {"texte": "N'hésite pas à t'abonner pour plus de quiz !"},
 "partage": {"texte": "Envoie ce quiz à quelqu'un qui se croit malin"},
 "fin": {"texte": "Alors, combien sur cinq ?"},
 "enigmes": [ … 5 énigmes … ],
 "legende": "Seulement 1 % trouvent les 5 réponses 🧠 Envoie-le à quelqu'un qui se croit malin 👀 Ton score en commentaire 👇 #enigme #cassetete #logique #quiz #fyp"
}
```
- **Ouverture** : il n'y a plus d'écran d'accroche. L'énigme 1 est à l'écran dès la première image, l'accroche est
  lue par-dessus et affichée dans un bandeau en haut. Donc l'**énigme 1 doit intriguer tout de suite** (un piège visuel,
  pas une question molle) et l'**accroche** doit être courte : ≤ 50 caractères, provocante (« Seulement 1 % trouvent
  les 5 réponses ! », « Personne n'a eu 5/5 hier… »), à varier chaque jour.
- **Commentaire** (lu juste après la réponse 1, affiché dans le bandeau) : appel à noter ses réponses / son score en
  commentaire, ≤ 40 caractères, à varier (« Note tes réponses en commentaire ! », « Écris ton score au fur et à mesure ! »).
- **Milieu** (lu entre l'énigme 3 et 4) : invitation à s'abonner, à varier. **Partage** (affiché sur l'écran du
  milieu, NON lu) : ≤ 50 caractères, défi à envoyer à quelqu'un, à varier. **Fin** : très courte (« Alors, combien sur cinq ? »).
- **Plafond : ≤ 700 caractères lus** (vérifier : `python3 pipeline/enigme_audio.py contenu/<date>_enigmes.json --texte | python3 -c "import sys; print(len(sys.stdin.read()))"`).
  Si ça dépasse, raccourcir les énoncés (devinette/logique) ou les phrases d'accroche.
- **Niveau : ADULTE, difficile.** Le niveau « CM2 » a été refusé. Viser des pièges (priorité des opérations, suites
  non évidentes, intrus qui demande une vraie connaissance, logique avec piège, devinette de lettres…).
  5 énigmes de difficulté croissante, **au moins 3 formats différents**.
- Formats :
  - `suite` : 4 à 8 cases (≤ 4 caractères), la dernière `"?"`. Nombres ou lettres ; `consigne` facultative.
  - `intrus` : 4 propositions (≤ 13 caractères), `ans` = position (0 à 3, à varier), `reponse` = ce mot.
  - `symboles` : 3 ou 4 lignes ; `triangle`, `cercle`, `carre`, `etoile`, `losange`, `hexagone` ; `+`, `-`, `×` ;
    dernière ligne finit par `"?"` ; `valeurs` obligatoire (le programme recalcule tout).
  - `devinette` / `logique` : `texte` ≤ 210 caractères.
- `explication` ≤ 110 caractères, `reponse` ≤ 22. **Une seule réponse indiscutable** : refaire chaque calcul en python.
- `tts_reponse` si la réponse se lit autrement (« moins 8 », « la lettre S »).
- La voix lit SEULEMENT : accroche, « Énigme N. question », « Réponse : … ! », commentaire, milieu, fin. Jamais les
  cases, propositions, symboles, l'explication ni la phrase de partage.
- Doublons : `python3 pipeline/doublons.py contenu/<date>_enigmes.json` → si DOUBLONS, remplacer et relancer.
- Texte à faire lire : `python3 pipeline/enigme_audio.py contenu/<date>_enigmes.json --texte`

## 2B. ENQUÊTE → `contenu/<date>_enquete.json`
**DA depuis le 04/12 : « stickman articulé »** (validée par l'utilisateur le 03/12), rendue par `pipeline/enquete_stick.py`
(même JSON, même texte lu, même découpage de voix que l'ancienne DA ; ne plus utiliser `enquete_baton.py`). Le montage fait
tout seul : tampon « DISPARU » + phrase choc sur la 1re image, inspecteur (liseré doré) au début et à la fin, sous-titres
mot à mot calés sur la voix, actions des suspects, frise « Reprenons », fin qui boucle sur la 1re image, bruits très
discrets (pas, tampon, clochette). Champs en plus, à remplir :
- `"frise"` (fortement conseillé) : les déclarations à comparer, SANS la réponse, dans l'ordre de l'heure :
  `[{"heure": "6 h 42", "qui": 1, "texte": "Livreur : « J'entre. »"}, …]` (`qui` = place du suspect, 0, 1 ou 2), ≤ 5 lignes
  courtes ; `"frise_titre"` : une ligne neutre (« 22 h 30 : qui dit quoi ? »). Sans frise, les 3 alibis en bref (`court`).
- `"action"` (facultatif, par suspect) : ce qu'il fait pendant son témoignage, cohérent avec son alibi :
  `comptoir`, `plateau`, `tabouret`, `petrit`, `sac`, `montre`, `telephone` (sinon choisi selon son rôle).
Contrôle visuel : la 1re image (`plan_000_premiere_image.jpg`), un interrogatoire, la frise et la fin.

**Enquête écrite à l'avance** : si `contenu/<date>_enquete.json` existe déjà (champ `ecrite_a_l_avance: true`,
validée par l'utilisateur le 03/12 pour les enquêtes du 04 au 07/12), NE PAS la réécrire : contrôler seulement la
longueur (`--texte`), puis passer à la voix (étape 3). Reprendre `place_coupable` et la réponse dans l'historique.

**Niveau : TRÈS DIFFICILE (demande de l'utilisateur, 03/12 : « à la limite de l'impossible »).** Le modèle validé :
- « Un seul ment » : aucun témoignage n'est faux pris seul ; on trouve le menteur en COMPARANT les témoignages
  entre eux (si X mentait, Y et Z diraient vrai tous les deux… et ils se contredisent → impossible), ou en croisant
  un fait du récit avec plusieurs témoignages (ex. : nombre de sonneries d'une clochette).
- Le menteur ne doit jamais être disculpé par les témoignages vrais (sinon il ne peut pas être le voleur).
- Idéalement le menteur accuse quelqu'un d'autre, ou un innocent a l'air louche : l'intuition doit se tromper.
- INTERDIT : le récit énonce un fait et un suspect le contredit directement (brouillard / « j'admirais la vue »,
  panne / « je lisais sous ma lampe ») : trop facile.
- Vérifier en python que la solution est UNIQUE (tester chaque suspect comme menteur, comme dans
  `contenu/2026-12-04_enquete.json` → champ `reponse`), et que le coupable avait l'occasion de voler.
Exemple validé : `contenu/2026-11-29_enquete.json` (le musée). Style : personnages en couleur sur fond violet,
**voix seule (pas de musique, pas de bruitages)**.

**Règles de l'énigme (les plus importantes) :**
- Un vol (ou une disparition) et **3 suspects**, dont **un seul ment**. Le mensonge contredit un **fait clairement dit
  dans le récit avant les interrogatoires** (heure, météo, coupure, porte fermée, info que personne ne pouvait
  connaître…). Les deux autres alibis sont cohérents. Pas d'ambiguïté possible : relire en se demandant
  « un spectateur malin pourrait-il accuser quelqu'un d'autre ? ».
- **Place du coupable tirée au sort** (03/12 : le coupable était le 3e suspect dans 4 enquêtes sur 5, ça se devine) :
  `python3 -c "import random; print(random.choice([p for p in (1, 2, 3) if p != DERNIERE]))"` avec DERNIERE =
  `place_coupable` de la dernière entrée de `historique_enquetes.json`. Ranger les suspects pour que le coupable soit à
  cette place, et noter `place_coupable` dans l'historique. Le coupable ne doit se distinguer en RIEN des autres
  (même longueur de réplique, même ton) : seul l'indice le trahit.
- Les couleurs des personnages sont données automatiquement par leur place (bleu, vert, corail), jamais par leur rôle.
- **Ne jamais donner la solution** dans la vidéo (réponse en commentaire). Les spectateurs écrivent le **nom** du
  suspect en commentaire (pas de lettres A/B/C). L'utilisateur ajoute lui-même un sondage dans les commentaires :
  le résumé final lui donne la question et les 3 noms à mettre dans le sondage.
- **Accroche = phrase choc** lue sur la toute première image, où l'on voit déjà l'objet disparu : 2 ou 3 phrases
  très courtes, ≤ 60 caractères au total, 1re phrase ≤ 24 caractères (elle s'affiche en grand et en jaune).
  Ex. : « Un diamant a disparu. 3 suspects. Un seul ment. », « Le coffre est vide. Qui ment ? ». À varier.
- **Appel** (lu juste avant le 1er interrogatoire ; à l'écran les 3 suspects avec leur nom et cette phrase en
  sous-titre, rien d'autre) : ≤ 70 caractères, ex. « Écoute bien leurs réponses, et écris le nom du menteur en commentaire ! ».
- **Fin** courte : « Alors, qui a volé … ? Abonne-toi pour la prochaine enquête ! ». L'écran final affiche la
  question, les 3 suspects et « TA RÉPONSE EN COMMENTAIRE ».
- **Jamais deux fois la même astuce** : lire `historique_enquetes.json` (champ `astuce`) et inventer un mécanisme neuf.
- **Décor différent des 2 dernières enquêtes** (`decor` de l'historique). Décors disponibles et objet volé :
  `musee` (diamant), `train` (mallette), `hotel` (argent du coffre), `bateau` (collier), `boulangerie` (caisse).
- Personnages (`acc`, tous différents, cohérents avec le décor) : `gardien`, `menage`, `guide`, `controleur`,
  `voyageuse`, `chef`, `serveur`, `touriste`, `capitaine`, `marin`, `boulanger`, `livreur`, `patronne`, `secretaire`,
  `jardinier`, `cliente`, `receptionniste`, `musicien`. L'inspecteur est toujours là (ne pas le mettre en suspect).
- Texte lu total (accroche + récit + appel + intros + répliques + carnet + fin) :
  **800 à 920 caractères MAXIMUM** (budget de crédits ; ≈ 60-65 s de vidéo). Récit : **6 à 8 phrases courtes**,
  une par plan ; répliques des suspects ≤ 110 caractères. Mesurer avec
  `python3 pipeline/enquete_stick.py contenu/<date>_enquete.json --texte | python3 -c "import sys; print(len(sys.stdin.read()))"`.
- **Chiffres** : dès qu'une phrase contient des chiffres (heures…), ajouter `tts` avec les nombres en toutes lettres
  (« vingt-trois heures trente-huit »). Le `texte` affiché garde « 23 h 38 ».

```json
{
 "type": "enquete_baton", "date": "AAAA-MM-JJ", "decor": "train",
 "titre": ["L'ÉNIGME", "DU TRAIN DE NUIT"],
 "voix_elevenlabs": {"voice_id": "eaGBbHXreemvYFjnRcMw", "nom": "Tomas", "model_id": "eleven_v4"},
 "musique": false, "volume_bruitages": 0.0,
 "accroche": "Une mallette a disparu. 3 suspects. Un seul ment.",
 "appel": {"texte": "Écoute bien leurs réponses, et écris le nom du menteur en commentaire !"},
 "recit": [
  {"texte": "…", "tts": "…(si chiffres)", "plan": "lieu", "ecran": "2 h 10", "passant": "controleur"},
  {"texte": "…", "plan": "objet", "etat": "vide", "perso": "voyageuse", "etiquette": "VIDE !"},
  {"texte": "…", "plan": "objet", "etat": "disparu", "perso": "voyageuse", "entre": false, "etiquette": "DISPARUE !", "ecran": "La mallette"},
  {"texte": "…", "plan": "document", "titre": "Registre du train", "ligne": "Arrêt à Dijon : 1 h 45"},
  {"texte": "…", "plan": "perso", "perso": "controleur", "bulle": "…", "ecran": "…"},
  {"texte": "…", "plan": "reunion", "ecran": "Le lendemain"},
  {"texte": "Il leur dit : « … »", "plan": "annonce", "bulle": "…"},
  {"texte": "Puis il les interroge, un par un.", "plan": "interroge"}
 ],
 "suspects": [
  {"acc": "controleur", "nom": "Le contrôleur", "court": "…", "intro": "Le contrôleur, d'abord :", "dit": "…", "tts": "…(si chiffres)"},
  {"acc": "…", "nom": "…", "court": "…", "intro": "…", "dit": "…"},
  {"acc": "…", "nom": "…", "court": "…", "intro": "Et enfin, … :", "dit": "…"}
 ],
 "carnet": "L'inspecteur sourit. L'un d'eux vient de se trahir.",
 "indices": ["indice 1 (≤ 40 caractères)", "indice 2"],
 "fin": "Alors, qui a volé … ? Abonne-toi pour la prochaine enquête !",
 "question_fin": "Qui a volé … ?",
 "reponse": "… (pour le commentaire épinglé, jamais affiché)",
 "legende": "… 🔍 Qui ment ? Écris son nom en commentaire 👇 Envoie-la à quelqu'un qui se croit malin 👀 #enquete #enigme #detective #mystere #fyp"
}
```
Plans possibles (`plan`) :
- `lieu` : extérieur du décor ; `ecran` = gros texte jaune (heure, lieu) ; `passant` = petit personnage qui marche.
- `objet` : lieu du vol ; `etat` = `normal` | `vide` | `disparu` (contour en pointillés) ; `perso` (entre en marchant,
  `"entre": false` pour qu'il soit déjà là) ; `etiquette` = pastille corail sur l'objet ; `ecran` = titre.
- `document` : fiche avec `titre` et une `ligne` surlignée en jaune (≤ 30 caractères) — l'indice clé.
- `perso` : un personnage seul avec `bulle` (≤ 60 caractères) et `ecran`.
- `titre` : gros texte seul (`ecran`).
- `reunion` (l'inspecteur arrive devant les 3 suspects, `ecran`), `annonce` (l'inspecteur parle : `bulle`),
  `interroge` (étiquettes des noms).
L'ouverture (objet disparu + accroche), l'écran d'appel (les 3 suspects), les interrogatoires, l'écran « Les indices »
et l'écran final (allongé tout seul, sans voix, pour atteindre 62 s) sont automatiques. Les indices ne doivent pas donner
la réponse directement. Texte à faire lire : `python3 pipeline/enquete_stick.py contenu/<date>_enquete.json --texte`

## 3. La voix (ElevenLabs, une seule prise)
**Déjà fait ?** Si le JSON du jour contient déjà `"audio"` et `"mots"` et que les fichiers existent dans `contenu/voix/`,
NE PAS régénérer la voix (crédits). Si `videos/<date>_enquete.mp4` existe aussi, ne pas refaire la vidéo : passer à l'étape 5.
1. `creative_generate_speech` : `prompt` = le texte à faire lire (exactement), `model_id: eleven_v4`,
   `voice_id: eaGBbHXreemvYFjnRcMw` (Tomas), `generations_count: 1`. **Ne jamais relancer une génération réussie.**
   Si l'erreur dit que les générations sont occupées (rien n'est facturé) : `sleep 180` puis une seule nouvelle tentative.
2. Attendre (`sleep 20` en bash) puis `creative_get_flow_run_status` (flow_id + session_ids) jusqu'à `all_completed`.
3. Télécharger `content_url` : `curl -sS -o contenu/voix/<date>_<type>.mp3 "<url>"` (type = enigmes ou enquete).
4. `creative_transcribe_audio` avec `connect_from: [<node_id de la voix>]`, `model_id: eleven_scribe_v1` (gratuit),
   attendre, `creative_get_flow_run_status`, puis `curl -sS -o contenu/voix/<date>_<type>_mots.json "<words_download_url>"`.
5. Ajouter au JSON : `"audio": "voix/<date>_<type>.mp3"`, `"mots": "voix/<date>_<type>_mots.json"`.

## 4. Fabriquer et contrôler
```bash
python3 pipeline/make.py contenu/<date>_enigmes.json            # quiz
python3 pipeline/enquete_stick.py contenu/<date>_enquete.json   # enquête (DA stickman articulé, depuis le 04/12)
python3 pipeline/enquete_stick.py contenu/<date>_enquete.json --images   # enquête : 1 image par plan dans /tmp/enigmatik/<date>_enquete_stick/
```
- Quiz : ouvrir `verif.jpg` (chemin affiché) avec Read (1re vignette = première image de la vidéo). Enquête : ouvrir 4 ou 5 images de plans avec Read.
  Vérifier : texte lisible, rien ne déborde, bonnes étiquettes, pas de faute.
- Quiz : durée ≥ 62 s (sinon make.py s'arrête : allonger un peu les énoncés en restant ≤ 700 caractères).
  Enquête : l'écran final s'allonge tout seul (jusqu'à 6 s) pour atteindre 62 s ; si le rendu
  affiche « ATTENTION … moins de 62 s », publier quand même et le signaler dans le résumé (ne pas refaire la voix).
- Contrôle de l'ouverture : la 1re image doit montrer l'énigme 1 (quiz) ou l'objet disparu + l'accroche (enquête).
- `transcription inattendue` / `alignement impossible` : la voix ne correspond pas au texte → vérifier le texte envoyé.

## 5. Historique (anti-doublons)
- Quiz : `python3 pipeline/doublons.py contenu/<date>_enigmes.json --ajouter`
- Enquête : ajouter une entrée à `historique_enquetes.json` (date, titre, decor, objet, suspects, coupable,
  place_coupable, astuce).

## 6. Mettre en ligne
```bash
git add contenu videos historique.json historique_enquetes.json numeros.json
git commit -m "Vidéo du <date> (<type>)"
git -c push.negotiate=true push origin main
git rev-parse HEAD
```
Lien public **épinglé au commit** : `https://raw.githubusercontent.com/LaQlture/enigmatik-videos/<commit>/videos/<fichier>.mp4`
→ vérifier `curl -sIL -o /dev/null -w "%{http_code}"` = 200.

## 7. Programmer sur Buffer
**Attention :** les carrousels d'énigmes ne passent plus par Buffer (rappels Buffer « notification » à 8 h, voir CARROUSELS.md).
Si d'anciens posts à images traînent sur enigmatik.1, ils ne comptent pas : seule une VIDÉO prévue à 12 h veut dire que la vidéo du jour est déjà programmée.
**Short déjà publié ?** Si le JSON du jour contient `"youtube_publie"`, la vidéo est DÉJÀ sur YouTube : programmer
seulement TikTok, ne PAS créer de post YouTube (ni le « réparer » s'il manque dans Buffer pour ce jour).
`create_post` : `channelId` d'enigmatik.1, `mode: customScheduled`, `dueAt: <date>T12:00:00+01:00` (+02:00 l'été),
`schedulingType: automatic`, `text` = `legende` (**5 hashtags maximum**), `assets: [{video: {url: <lien>}}]`,
`metadata: {tiktok: {isAiGenerated: true}}`. La légende contient toujours une invitation à partager
(« Envoie-la à quelqu'un qui se croit malin 👀 », à varier) et une question pour les commentaires.

**Numéro de la série** : la légende COMMENCE par « Enquête n°X » ou « Quiz n°X », avec X = valeur de `numeros.json`
(`enquete` ou `quiz`) + 1. Écrire « n° » et JAMAIS « #X » (sinon TikTok le compte comme un hashtag).
Ex. : « Enquête n°4 🔍 Un diamant a disparu… Qui ment ? Écris son nom en commentaire 👇 Envoie-la à quelqu'un qui se
croit malin 👀 #enquete #enigme #detective #mystere #fyp ».
**Hashtags : 5 MAXIMUM au total**, comptés en python avant de programmer (`len(re.findall(r"#\w", legende)) <= 5`) ;
au-delà, en retirer. Le même numéro va dans le titre YouTube (« Enquête n°4 : qui a volé le diamant ? 🔍 #shorts »).
Après la programmation réussie sur TikTok : mettre à jour `numeros.json` (+1 sur la bonne série) et le committer.
Si 12 h est déjà passé : programmer 15 minutes plus tard et le signaler.

**Aussi sur YouTube Shorts** (même vidéo, même heure) : chaîne YouTube **« Enigmatik »** dans `list_channels`
(service `youtube`, nom Enigmatik — n'utiliser aucune autre chaîne YouTube). Second `create_post` avec ce `channelId`,
mêmes `mode`, `dueAt`, `schedulingType`, `assets`, `text` = la légende, et
`metadata: {youtube: {type: "short", title: <titre>, categoryId: "24", madeForKids: false, isAiGenerated: true, privacy: "public"}}`.
Titre (≤ 90 caractères, sans hashtag de plus que `#shorts`) : accrocheur et propre à la vidéo, par ex.
« Seul 1 % trouve les 5 réponses 🧠 #shorts » (quiz) ou « Qui a volé le diamant ? Un seul ment… 🔍 #shorts » (enquête).
Si la publication YouTube échoue, ne pas bloquer TikTok : le signaler dans le résumé.
**Limite YouTube** (chaîne neuve) : environ 2 Shorts par 24 h glissantes. Ne jamais programmer plus d'un Short par
jour automatiquement, et ne pas ajouter de Short à une autre heure que 12 h. Si un post YouTube passe en erreur
« daily posting limit », ne pas le relancer : le signaler dans le résumé.

## 8. En cas de problème
Ne jamais publier une vidéo défectueuse, une énigme douteuse, une enquête ambiguë ou un doublon. Si une étape échoue
après une nouvelle tentative, s'arrêter et expliquer clairement.

## 9. Résumé final (en français, court)
Type, titre/thème, durée, heure de publication, crédits ElevenLabs restants, et **la réponse à épingler en
commentaire** (enquête : le coupable et pourquoi ; quiz : les 5 réponses).
Enquête : ajouter aussi le **sondage à poster en commentaire** (l'utilisateur le crée lui-même dans TikTok) :
la question (= `question_fin`) et les 3 options = les noms des suspects, courts (« Le gardien », « La femme de ménage »…).
