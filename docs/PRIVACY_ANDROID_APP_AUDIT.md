# SOW IA — Audit Android, navigateur et application principale

Date : 2026-12-08
Note de statut : le contrôle indépendant et la file de signalements décrits dans cette mise à jour sont encore sur la PR 582 en brouillon ; aucune modification de production n'a été effectuée.
Branche de référence : `feature/privacy-account-rights`
Méthode : lecture du code et des fichiers de configuration uniquement. Aucun test sur un compte réel, aucune collecte réseau, aucune modification de production.

## 1. Android : permissions déclarées

Le manifeste Android examiné déclare :
- `INTERNET`
- `RECORD_AUDIO`

Aucune permission caméra, localisation, contacts, SMS, téléphone ou accès général aux fichiers n'a été trouvée dans le manifeste examiné.

Le microphone est demandé à la demande, lorsque la page Web intégrée le sollicite. Le code n'accorde que la ressource `RESOURCE_AUDIO_CAPTURE`, uniquement pour l'origine HTTPS du tableau de bord configurée en dur. Les autres demandes de permission Web sont refusées.

Le sélecteur PDF utilise le fournisseur de documents Android (`ACTION_OPEN_DOCUMENT`) et transmet une URI avec autorisation de lecture. Il ne demande pas l'accès général au stockage. Le filtre de type MIME est volontairement large pour compatibilité avec certains fournisseurs Android ; l'application valide ensuite le PDF côté serveur (extension/signature/lecture).

**Conséquence confidentialité :** déclarer l'usage du microphone et de l'import de documents. Ne pas déclarer caméra ou géolocalisation sur la seule base de ce manifeste.

## 2. Android : session et données locales

Le client Android :
- utilise l'URL Supabase et la clé publique publishable ;
- n'intègre pas de clé secrète Supabase ni de clé de fournisseur IA dans le code client ;
- conserve une session comprenant access token, refresh token, identifiant utilisateur et e-mail dans des préférences privées Android, avec une fonction de chiffrement présente dans le client ;
- permet de charger conversations, projets, mémoires et messages par requêtes authentifiées ;
- permet l'ajout et la suppression de mémoires individuelles ;
- appelle l'Edge Function `mobile-chat` pour l'Assistant.

La revue doit encore confirmer précisément l'implémentation cryptographique et la gestion du cycle de vie des données locales lors d'une suppression de compte. Le parcours de suppression devra invalider la session serveur et effacer les jetons locaux, ainsi que les cookies WebView associés lorsque le compte est fermé.

## 3. WebView : cookies et stockage navigateur

Le tableau de bord est ouvert dans une WebView Android avec JavaScript et DOM storage activés. Les cookies sont acceptés et synchronisés après chargement. La navigation interne est limitée à l'origine HTTPS exacte du tableau de bord (port standard 443). Les liens HTTPS vers un autre domaine sont ouverts dans le navigateur externe du téléphone lorsqu'ils proviennent du cadre principal ; les sous-pages externes intégrées et les navigations non HTTPS sont bloquées. Le contrôle d'origine utilisé pour autoriser le microphone applique la même restriction de domaine et de port.

Le code Python d'authentification utilise un identifiant de navigateur aléatoire dans `localStorage` pour retrouver une session stockée côté serveur. Les jetons d'accès et de renouvellement Supabase ne sont pas écrits dans ce `localStorage` par ce mécanisme.

Les sessions e-mail et les vérificateurs PKCE sont conservés dans SQLite côté serveur, dans `data/sowia_oauth.db`. Le code applique des permissions de fichier restrictives quand le système le permet. Les vérificateurs PKCE ont une durée de vie courte ; les lignes expirées sont nettoyées à l'accès.

**Point à vérifier :** la fermeture de compte doit également supprimer ou invalider les sessions serveur et les identifiants de navigateur concernés. Le nettoyage ne doit pas se baser uniquement sur l'adresse e-mail, mais sur les identifiants de session/propriétaire vérifiés.

## 4. Inscription et accès public : constat important

Dans `app.py`, le parcours de création de compte existe, mais il refuse toute adresse qui ne figure pas dans `SOWIA_ALLOWED_EMAILS`. La création de compte n'est donc pas ouverte à toute personne dans le code examiné.

Le compte doit également confirmer son adresse e-mail avant connexion. La politique de confidentialité et la fiche Google Play ne doivent pas affirmer que l'inscription publique libre est déjà disponible. Il faut vérifier la valeur réelle du paramètre d'autorisation et la configuration Supabase avant de décrire le déploiement effectif.

## 5. Fournisseurs externes visibles dans le code

Les éléments de code et de configuration consultés montrent :
- Supabase : authentification, base de données, stockage PDF, fonctions serveur.
- Groq ou OpenAI : traitement de messages de l'Assistant selon les secrets configurés.
- Modération indépendante : endpoint OpenAI Moderation gratuit pour chaque réponse candidate, y compris si la génération initiale utilise Groq. La réponse candidate est contrôlée avant affichage ; en cas d'indisponibilité ou si la clé OpenAI manque, elle n'est pas montrée. Ce transfert supplémentaire vers OpenAI doit être déclaré.
- Tavily : recherche Web optionnelle, activée si la clé correspondante est configurée.
- PayPal : paiements ponctuels et abonnements.
- Streamlit : hébergement de l'interface Web embarquée dans la WebView.

La PR de sécurité ajoute la table sowia_ai_response_reports : un signalement volontaire ou une sortie mobile bloquée peut conserver le texte de la réponse, un motif, un identifiant utilisateur/espace/session et un statut. La file est consultable uniquement par les administrateurs autorisés dans SOWIA GLOBAL ADMIN & MODERATION. La durée de conservation et la purge automatique ne sont pas encore définies. Ces éléments doivent être repris dans la politique de confidentialité et la déclaration Data Safety avant publication.

La liste des fournisseurs doit être finalisée à partir des secrets et contrats effectivement actifs en production, sans lire ni recopier les valeurs secrètes. La présence d'une intégration dans le dépôt ne prouve pas son activation réelle.

## 6. Fichiers et données PDF

Le stockage de documents est réservé aux PDF, limité à 10 Mo et 500 pages dans le module examiné. Les chemins d'objets sont structurés par UUID du compte et espace (`personal` ou `professional`). L'application valide le contenu avant envoi et propose une suppression individuelle du fichier.

Les PDF peuvent contenir des données personnelles ou des informations de tiers. L'export et la suppression du compte devront traiter ces fichiers, leurs métadonnées et les éventuelles copies temporaires, sans modifier le mécanisme d'import existant.

## 7. Points de conformité à traiter

1. Décrire le traitement des messages envoyés aux fournisseurs IA et de recherche.
2. Décrire l'usage du microphone et préciser si l'audio est seulement transmis en direct ou conservé ; le code examiné ne suffit pas à confirmer la politique de rétention côté fournisseur.
3. Décrire le stockage et la suppression des PDF privés.
4. Définir la purge des sessions SQLite, cookies WebView, préférences Android et jetons locaux lors de la fermeture du compte.
5. Clarifier que la création de compte est actuellement limitée aux adresses autorisées par `SOWIA_ALLOWED_EMAILS` dans le code examiné.
6. Confirmer les prestataires et configurations réellement actifs en production.
7. Réconcilier la politique de confidentialité, la déclaration Data safety Google Play et les fonctions effectivement déployées.

## 8. Garde-fous

- Un seul fichier applicatif Android a été modifié : `DashboardActivity.kt`, pour limiter la navigation de la WebView à l'origine officielle et isoler les liens externes dans le navigateur du téléphone.
- Aucune permission Android n'a été ajoutée ou élargie.
- Aucun changement du sélecteur PDF ni du parcours d'import.
- Aucun secret consulté, copié ou modifié.
- Aucun compte utilisateur ni contenu personnel interrogé.
- Aucun déploiement, aucune migration et aucune modification de production.
- Le build Android de maintenance a réussi sur la branche d'audit ; l'identifiant du package `com.sowkeys.sowia` et la signature de debug ont été vérifiés. Cet APK de debug n'est pas signé avec la clé de production et ne doit pas être présenté comme une mise à jour Play Store.

Cet audit est un relevé de code et de vérifications CI ; il ne constitue ni un test fonctionnel complet sur appareil physique, ni une validation juridique.
