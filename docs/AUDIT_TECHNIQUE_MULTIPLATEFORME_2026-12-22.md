# SOW IA — audit technique multiplateforme (22 décembre 2026)

## Périmètre et état

Audit documentaire du code présent sur la branche `feature/multiplatform-distribution-foundation-2026-12-22`. Il ne constitue pas un test sur appareil physique ni une validation de production.

- Client web : application Streamlit (`app.py`).
- Client Android existant : enveloppe Kotlin/Gradle avec WebView sécurisé, identifiant `com.sowkeys.sowia`.
- Préproduction : Render Free, Frankfurt, `https://sowia-multiplatform-3pgv.onrender.com`.
- La PR #584 reste en brouillon, ouverte et non fusionnée.
- Aucun installateur Windows/macOS/Linux n'a été produit ; aucune PWA/iPadOS installable n'est confirmée.

## Parcours d'identité réellement présents dans le code

- Le flux GitHub utilise Supabase OAuth avec PKCE. Le vérificateur PKCE à usage unique est stocké dans SQLite côté serveur, lié à un identifiant aléatoire du navigateur, avec expiration de 600 secondes.
- Le flux e-mail/mot de passe utilise le client Supabase et conserve les jetons de session côté serveur dans SQLite (`data/sowia_oauth.db`), sous un identifiant de navigateur dérivé d'un identifiant aléatoire stocké dans localStorage. Les jetons ne sont pas écrits dans localStorage.
- Si le composant navigateur ne peut pas fournir son identifiant, le code bascule vers le stockage de session Streamlit.
- Les tests unitaires vérifient la séparation des identifiants de navigateur, la persistance du vérificateur PKCE entre deux clients, la suppression du vérificateur et les contrôles de callback. Ils ne remplacent pas un test OAuth réel sur chaque client.

### Conséquence pour les nouveaux clients

Les clients desktop et iPad ne doivent pas simplement partager ou copier les jetons du navigateur. Ils devront utiliser un flux OAuth/PKCE adapté à chaque plateforme, avec ouverture du navigateur système et URI de retour enregistrée, ou utiliser le client web dans un navigateur standard. Il faut valider la rotation des jetons, la reprise de session, les redirections et la déconnexion sur appareil.

Le stockage des sessions web dépend actuellement du fichier SQLite local `data/sowia_oauth.db`. Le service Render Free de préproduction n'a pas de disque persistant configuré : une recréation/redémarrage d'instance peut donc entraîner une reconnexion nécessaire. Ce stockage local ne doit pas être pris pour un magasin de sessions partagé entre plusieurs instances.

## Données, historique et mémoire

En mode cloud authentifié (`cloud_mode`), `app.py` délègue les conversations, l'historique et la mémoire à `cloud_storage.py`, qui utilise Supabase et ajoute des filtres explicites par utilisateur et espace de travail. Les espaces `personal` et `professional` sont distincts.

En mode local/fallback, `storage.py` utilise SQLite local. Ce mode local n'est pas un mécanisme de synchronisation entre appareils. Les nouveaux clients devront rester sur le mode cloud authentifié pour partager les mêmes données et ne devront pas créer de base locale parallèle présentée comme synchronisée.

Les tests présents couvrent les filtres de propriétaire et d'espace de travail, les conversations, la mémoire et l'isolation. Le harnais PostgreSQL synthétique de la CI a réussi ; les tests avec de vrais comptes Supabase sont ignorés sur les pull requests afin de ne pas exposer les secrets.

## Documents PDF

- Le bucket privé utilisé par le code est `sowia-files`.
- Les chemins sont structurés par identifiant utilisateur et espace de travail.
- La limite applicative est de 10 Mo et 500 pages ; le code valide la signature PDF, le contenu lisible, le chiffrement et la limite de pages.
- Le transfert navigateur utilise une URL signée Supabase à durée limitée, et le serveur re-télécharge/vérifie le document après transfert.
- Les fonctions de téléchargement et de suppression vérifient que le chemin appartient à l'utilisateur et à l'espace courant.
- Les tests unitaires couvrent les URL signées, les transferts, la validation, les limites, le cloisonnement des chemins et les téléchargements. Ils utilisent des clients fictifs : ils ne prouvent pas encore le parcours complet sur appareil avec un compte réel.

Les clients desktop/iPad doivent utiliser le sélecteur de fichiers natif ou le navigateur standard, conserver le transfert privé signé, et vérifier import, téléchargement, export, annulation et reprise réseau.

## Résultats de vérification connus

| Contrôle | Résultat | Limite |
|---|---|---|
| Navigateur Chromium sur préproduction, run 51016154837 | Réussi | Vérifie l'écran, les langues et les champs ; aucun identifiant soumis |
| Largeurs 390, 768, 1024 et 1366 px, run 51015747496 | Réussi | Responsive Chromium uniquement, pas de tests sur appareils physiques |
| 6 langues | Réussi | Français, anglais, espagnol, chinois, allemand et arabe |
| Tests PostgreSQL synthétiques RLS, run 51016166880 | Réussi | Environnement de test isolé, pas le projet Supabase de production |
| Tests Python, run 51016154863 | 1 642 réussis, 4 ignorés | Compilation réussie ; le job reste en échec sur les contrôles de dépendances |
| Audit des dépendances | Bloqué | `pip-audit` et le seuil Pillow empêchent la validation finale |
| OAuth réel multi-client | Non validé | Les tests unitaires ne remplacent pas les retours OAuth réels |
| PDF réel multi-client | Non validé | Les tests PDF utilisent des doubles/fakes ; test réel requis |
| Installateurs Windows/macOS/Linux | Non produits | Aucun artefact de distribution |
| iPadOS/PWA | Non confirmé | Manifeste, service worker et installation non validés |

## Blocage Pillow — état exact

L'avis officiel GitHub GHSA-rr9w-vmjp-9cg9, publié le 21 décembre 2026, indique :
- versions affectées : Pillow <= 13.0.0 ;
- version corrigée annoncée : Pillow 13.1.0.

Le dépôt Pillow planifie la version 13.1.0 pour le 2 janvier 2027 ; PyPI ne publie encore que 13.0.0 lors de ce relevé. Le verrou du dépôt contient `pillow==13.0.0`, donc la version corrigée n'est pas encore disponible dans le canal PyPI stable.

Le scénario décrit implique ImageMath avec une image mode-I construite spécialement et une opération de division/modulo par -1. L'inspection n'a pas identifié d'appel à `PIL.ImageMath` dans le dépôt, mais cette observation ne remplace pas une mise à jour corrigée ni un audit réussi.

La CI :
- laisse s'exécuter l'installation, la compilation et les tests même si les audits échouent ;
- garde l'échec final obligatoire si l'audit, le verrou ou le plancher Pillow échoue ;
- exige Pillow >=13.1.0 dans la contrainte directe et dans le verrou.

**Ne pas installer une version inexistante, ne pas utiliser une préversion non vérifiée et ne pas neutraliser le contrôle.** Après publication stable de 13.1.0, mettre à jour `requirements.txt` et `requirements.lock`, puis relancer l'ensemble de la CI.

Sources officielles :
- Avis GitHub Pillow : https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9
- Calendrier de sortie 13.1.0 : https://github.com/python-pillow/Pillow/issues/10276
- PyPI : https://pypi.org/project/pillow/

## Ordre de réalisation recommandé

1. Stabiliser le socle web authentifié et traiter le blocage de dépendance.
2. Faire un test réel supervisé de connexion GitHub/PKCE et e-mail, callback, rafraîchissement et déconnexion sur navigateur desktop et Android WebView existant, sans changer le certificat Android.
3. Faire un test réel d'import, téléchargement et export PDF avec deux comptes de test distincts.
4. Confirmer les données cloud partagées (conversations, mémoire, projets et documents) entre deux clients connectés au même compte.
5. Évaluer une PWA pour iPadOS et tablettes uniquement après vérification du manifeste, service worker, installation et flux de fichiers.
6. Construire ensuite les installateurs desktop par CI, puis tester chaque paquet sur son système cible et publier ses empreintes SHA-256.

## Garde-fous

- Préserver l'application Android `com.sowkeys.sowia`, sa signature et sa fiche Google Play.
- Ne pas modifier les secrets, URI OAuth, projets Supabase, politiques RLS ou déploiement web de production.
- Ne jamais intégrer de clé `service_role`, de clé fournisseur IA ou de secret de paiement dans un client.
- Aucun service payant ni compte développeur payant sans accord explicite.
- Ne pas fusionner cette PR ni publier de nouveau client avant validation des critères d'acceptation.


## Vérification HTTP directe de la préproduction Render (22 décembre 2026, 10:16 CET)

Contrôle effectué après le déploiement du commit `9784fb65178ac596e043c584d2751068f77729e8`.

- `GET /` : réponse Streamlit, page HTML initiale servie ; le contenu applicatif est rendu par JavaScript.
- `GET /_stcore/health` : réponse `ok`.
- `GET /manifest.json` : le chemin renvoie le manifeste d'assets interne de Streamlit (bundle), pas un Web App Manifest PWA avec `name`, `start_url`, `display` et icônes installables.
- `GET /service-worker.js` et `GET /sw.js` : renvoient le shell HTML Streamlit, pas un service worker JavaScript.
- `GET /_stcore/agent/openapi.json` : indique explicitement que l'Agent API Streamlit est désactivée (`x-streamlit-agent-api: disabled`). Elle reste désactivée ; aucune activation n'a été tentée.
- Le navigateur automatisé CI a réussi les vérifications de rendu et de responsive, mais sans authentification ni transfert de fichier réel.

**Conclusion PWA :** cette préproduction n'est pas démontrée comme PWA installable. Le fait que `/manifest.json` existe ne suffit pas : c'est le manifeste d'assets de Streamlit. Ne pas annoncer une installation iPad/desktop en mode application avant d'avoir livré un vrai manifeste web, un service worker et passé les critères d'installation et de fonctionnement hors ligne retenus. Cette vérification HTTP ne remplace pas un test Chrome/Safari sur appareil réel.
