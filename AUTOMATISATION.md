# Production quotidienne — Enigmatik (TikTok @enigmatik.1)

Mode d'emploi suivi chaque jour par la tâche programmée. **Une vidéo par jour, publiée à 12 h 00 (heure de Paris)
sur TikTok (@enigmatik.1) et YouTube Shorts (chaîne Enigmatik).**
On alterne : `jours = (date du jour − 2026-11-29)` en jours → **pair = ENQUÊTE**, **impair = QUIZ**
(30/11 quiz, 01/12 enquête, 02/12 quiz, 03/12 enquête…).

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

## 1. Crédits ElevenLabs
`account_get_usage` : reste = `character_limit − character_count`. Il faut **au moins 1 400** pour une enquête,
**900** pour un quiz. Sinon : ne rien générer, envoyer un message clair (crédits épuisés, date de recharge) et s'arrêter.

## 2A. QUIZ → `contenu/<date>_enigmes.json`
Exemples validés par l'utilisateur : `contenu/2026-11-28_enigmes.json` et `contenu/2026-11-30_enigmes.json`.
```json
{
 "type": "enigmes", "date": "AAAA-MM-JJ",
 "voix_elevenlabs": {"voice_id": "eaGBbHXreemvYFjnRcMw", "nom": "Tomas", "model_id": "eleven_v4"},
 "accroche": {"texte": "Seulement 1 % des gens peuvent répondre à ces questions !"},
 "milieu": {"texte": "N'hésite pas à t'abonner pour plus de quiz !"},
 "fin": {"texte": "C'est fini ! Écris ton score sur cinq en commentaire, pour le classement !"},
 "enigmes": [ … 5 énigmes … ],
 "legende": "Seulement 1 % trouvent les 5 réponses 🧠 Ton score en commentaire 👇 #enigme #cassetete #logique #quiz #fyp"
}
```
- **Accroche** (lue au début, affichée en gros) : provocante, du type « Seulement 1 % des gens… », « Impossible de
  trouver les 5 réponses… », à varier chaque jour, ≤ 60 caractères pour tenir sur 2 lignes.
- **Milieu** (lu entre l'énigme 3 et 4) : invitation à s'abonner, à varier. **Fin** : score sur 5 en commentaire pour le classement.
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
- La voix lit SEULEMENT : accroche, « Énigme N. question », « Réponse : … ! », milieu, fin. Jamais les cases,
  propositions, symboles ni l'explication.
- Doublons : `python3 pipeline/doublons.py contenu/<date>_enigmes.json` → si DOUBLONS, remplacer et relancer.
- Texte à faire lire : `python3 pipeline/enigme_audio.py contenu/<date>_enigmes.json --texte`

## 2B. ENQUÊTE → `contenu/<date>_enquete.json`
Exemple validé : `contenu/2026-11-29_enquete.json` (le musée). Style : personnages en couleur sur fond violet,
**voix seule (pas de musique, pas de bruitages)**.

**Règles de l'énigme (les plus importantes) :**
- Un vol (ou une disparition) et **3 suspects**, dont **un seul ment**. Le mensonge contredit un **fait clairement dit
  dans le récit avant les interrogatoires** (heure, météo, coupure, porte fermée, info que personne ne pouvait
  connaître…). Les deux autres alibis sont cohérents. Pas d'ambiguïté possible : relire en se demandant
  « un spectateur malin pourrait-il accuser quelqu'un d'autre ? ».
- **Ne jamais donner la solution** dans la vidéo (réponse en commentaire). L'accroche défie le spectateur
  (« Si tu trouves le voleur, tu es plus fort que l'inspecteur. », à varier).
- **Jamais deux fois la même astuce** : lire `historique_enquetes.json` (champ `astuce`) et inventer un mécanisme neuf.
- **Décor différent des 2 dernières enquêtes** (`decor` de l'historique). Décors disponibles et objet volé :
  `musee` (diamant), `train` (mallette), `hotel` (argent du coffre), `bateau` (collier), `boulangerie` (caisse).
- Personnages (`acc`, tous différents, cohérents avec le décor) : `gardien`, `menage`, `guide`, `controleur`,
  `voyageuse`, `chef`, `serveur`, `touriste`, `capitaine`, `marin`, `boulanger`, `livreur`, `patronne`, `secretaire`,
  `jardinier`, `cliente`, `receptionniste`, `musicien`. L'inspecteur est toujours là (ne pas le mettre en suspect).
- Texte lu total (accroche + récit + intros + répliques + carnet + fin) : **1 000 à 1 250 caractères**
  (≈ 65-75 s de vidéo). Récit : **7 à 9 phrases courtes**, une par plan.
- **Chiffres** : dès qu'une phrase contient des chiffres (heures…), ajouter `tts` avec les nombres en toutes lettres
  (« vingt-trois heures trente-huit »). Le `texte` affiché garde « 23 h 38 ».

```json
{
 "type": "enquete_baton", "date": "AAAA-MM-JJ", "decor": "train",
 "titre": ["L'ÉNIGME", "DU TRAIN DE NUIT"],
 "voix_elevenlabs": {"voice_id": "eaGBbHXreemvYFjnRcMw", "nom": "Tomas", "model_id": "eleven_v4"},
 "musique": false, "volume_bruitages": 0.0,
 "accroche": "…",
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
 "fin": "Et toi ? Qui a volé … ? Écris ta réponse en commentaire, et abonne-toi pour la prochaine enquête !",
 "question_fin": "Qui a volé … ?",
 "reponse": "… (pour le commentaire épinglé, jamais affiché)",
 "legende": "… 🔍 Qui ment ? Ta réponse en commentaire 👇 #enquete #enigme #detective #mystere #fyp"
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
Les interrogatoires, l'écran « Les indices » et l'écran final sont automatiques. Les indices ne doivent pas donner
la réponse directement. Texte à faire lire : `python3 pipeline/enquete_baton.py contenu/<date>_enquete.json --texte`

## 3. La voix (ElevenLabs, une seule prise)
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
python3 pipeline/enquete_baton.py contenu/<date>_enquete.json   # enquête
python3 pipeline/enquete_baton.py contenu/<date>_enquete.json --images   # enquête : 1 image par plan dans /tmp/enigmatik/<date>_enquete/
```
- Quiz : ouvrir `verif.jpg` (chemin affiché) avec Read. Enquête : ouvrir 4 ou 5 images de plans avec Read.
  Vérifier : texte lisible, rien ne déborde, bonnes étiquettes, pas de faute.
- Durée ≥ 62 s (affichée à la fin du rendu). Sinon allonger le texte et refaire la voix (le signaler).
- `transcription inattendue` / `alignement impossible` : la voix ne correspond pas au texte → vérifier le texte envoyé.

## 5. Historique (anti-doublons)
- Quiz : `python3 pipeline/doublons.py contenu/<date>_enigmes.json --ajouter`
- Enquête : ajouter une entrée à `historique_enquetes.json` (date, titre, decor, objet, suspects, coupable, astuce).

## 6. Mettre en ligne
```bash
git add contenu videos historique.json historique_enquetes.json
git commit -m "Vidéo du <date> (<type>)"
git -c push.negotiate=true push origin main
git rev-parse HEAD
```
Lien public **épinglé au commit** : `https://raw.githubusercontent.com/LaQlture/enigmatik-videos/<commit>/videos/<fichier>.mp4`
→ vérifier `curl -sIL -o /dev/null -w "%{http_code}"` = 200.

## 7. Programmer sur Buffer
`create_post` : `channelId` d'enigmatik.1, `mode: customScheduled`, `dueAt: <date>T12:00:00+01:00` (+02:00 l'été),
`schedulingType: automatic`, `text` = `legende` (**5 hashtags maximum**), `assets: [{video: {url: <lien>}}]`,
`metadata: {tiktok: {isAiGenerated: true}}`. Si 12 h est déjà passé : programmer 15 minutes plus tard et le signaler.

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
