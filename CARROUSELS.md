# Carrousels photo TikTok Enigmatik — 2 par jour, sans voix (aucun crédit ElevenLabs)

Décidé le 03/12 : 2 carrousels « enquête en images » par jour pour gagner des abonnés en attendant la monétisation.
Ils sont programmés dans Buffer en **RAPPEL** (`schedulingType: "notification"`) à **8 h 00** (heure de Paris) le
lendemain : l'utilisateur reçoit la notification, choisit la musique et publie lui-même quand il veut.
TikTok « enigmatik.1 » SEULEMENT — jamais YouTube, jamais la.qlture.

## Chaque soir (tâche « Carrousels Enigmatik »)
1. Date cible = demain (Paris). Si Buffer a déjà 2 posts à images prévus demain sur enigmatik.1 → ne rien faire.
2. Écrire 2 énigmes dans `carrousels/<date>_1.json` et `carrousels/<date>_2.json` (modèle : `carrousels/2026-12-04_1.json`).
   - **Niveau TRÈS DIFFICILE**, mêmes règles que les enquêtes vidéo (AUTOMATISATION.md, 2B) : « un seul ment », aucun
     témoignage faux pris seul, le menteur n'est jamais disculpé par les témoignages vrais, une fausse piste qui trompe
     l'intuition, solution UNIQUE vérifiée en python (tester chaque suspect comme menteur).
   - Varier les mécanismes : contradictions croisées, comptage (sonneries, entrées/sorties, marches…), heures qui se
     recoupent, faux sommeil / fausse absence, objets déplacés… Jamais deux fois le même mécanisme le même jour.
   - Jamais en doublon avec `historique_carrousels.json` ni avec `historique_enquetes.json` (objet + décor + mécanisme).
   - 2 décors différents (hotel, boulangerie, musee, train, bateau), différents de l'enquête vidéo du même jour si possible.
   - Place du coupable tirée au sort (`coupable` = 0, 1 ou 2), pas la même que le carrousel précédent.
   - Champs : `serie` (« ENQUÊTE EN IMAGES N°X », X = `numeros.json` → `carrousel` + 1, puis + 2), `lieu` (court, ex.
     « LE TGV »), `accroche` (2-3 phrases courtes), `contexte` (≤ 230 caractères), `regle`, 3 `suspects`
     (`acc`, `nom`, `action`, `dit` ≤ 110 caractères), `coupable`, `explication` (≤ 170 caractères, tient en 3 lignes),
     `legende` (« Enquête en images n°X 🔍 … Écris son nom AVANT de glisser 👉 » + 5 hashtags MAX, « n° » jamais « #X »).
3. `python3 pipeline/carrousel.py carrousels/<date>_<n>.json` → 8 images. Ouvrir avec Read 01, 03, 06 et 07 de chaque
   carrousel : texte lisible, rien de coupé, rien sous la légende TikTok (bas de l'image) ni sous les boutons à droite.
4. Mettre à jour `historique_carrousels.json` et `numeros.json`, puis `git add carrousels historique_carrousels.json
   numeros.json && git commit && git -c push.negotiate=true push origin main`. Liens épinglés au commit :
   `https://raw.githubusercontent.com/LaQlture/enigmatik-videos/<commit>/carrousels/<date>_<n>/01.png` … `08.png`
   → vérifier un code 200 pour chaque image.
5. Buffer `create_post` pour chaque carrousel : `channelId` d'enigmatik.1 (6b08d5d08541f09ecbb9b47c),
   `schedulingType: "notification"`, `mode: "customScheduled"`, `dueAt: <date>T08:00:00+01:00` (+02:00 l'été),
   `text` = la légende, `assets` = les 8 images dans l'ordre (`{"image": {"url": …, "metadata": {"altText": …}}}`).
6. Résumé : les 2 titres, et pour chacun la RÉPONSE (à épingler en commentaire après publication si besoin).
