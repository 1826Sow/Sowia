# SOW IA — Matrice de traitement des données pour les droits utilisateurs

Date : 2026-12-05
Branche : `feature/privacy-account-rights`
Statut : matrice de conception préliminaire, fondée sur l'inventaire Supabase et les audits du dépôt. La ligne signalements IA décrit la PR 582 en brouillon ; elle n'est pas encore déployée en production.
Important : cette matrice ne déclenche aucune suppression et ne fixe pas de durée légale sans validation.

## Principes non négociables

1. Ne jamais supprimer un compte par une cascade générique ou un simple `DELETE auth.users`.
2. Toujours vérifier l'identité côté serveur et dériver le propriétaire de la session vérifiée.
3. Ne jamais supprimer, modifier ou réattribuer les écritures financières immuables pour contourner une FK.
4. Ne jamais supprimer le contenu appartenant à un autre utilisateur dans les espaces collaboratifs.
5. Conserver RLS, triggers, contraintes et politiques Storage ; toute évolution exige des tests isolés.
6. Rendre export et suppression idempotents, traçables avec un minimum de données et reprenables après incident.
7. Ne publier aucune durée de conservation non confirmée.

## Matrice de traitement par famille

| Famille / zone | Données typiques identifiées | Export utilisateur | Fermeture de compte envisagée | État / risque |
|---|---|---|---|---|
| Supabase Auth | e-mail, identifiant, métadonnées Auth, facteurs de connexion | Exporter les données de profil communicables ; jamais les mots de passe, secrets ou jetons | Supprimer Auth en dernier, après réconciliation de toutes les références | À spécifier ; risque de FK |
| Profil et préférences | profil, langue, paramètres, droits | Exporter les champs personnels accessibles | Supprimer les préférences privées ; traiter séparément les droits et factures | Couverture export partielle |
| Assistant IA | conversations, messages, titres, métadonnées | Exporter les contenus du compte | Supprimer les conversations privées ; traiter les copies fournisseur selon contrats | Tables et flux connus ; rétention fournisseur à vérifier |
| Assistant IA — signalements et modération | identifiant utilisateur, espace, session, motif, détails facultatifs, réponse signalée, statut, date ; réponse candidate envoyée au fournisseur de modération | À ajouter à l'export selon périmètre et droits | Supprimer les rapports privés selon une durée approuvée ; traiter séparément les contenus partagés ou nécessaires à la sécurité | Nouvelle table `sowia_ai_response_reports` ; accès admin RLS ; rétention/purge non définies |
| Mémoire | mémoires personnelles et mémoires d'agents | Exporter le contenu et métadonnées | Supprimer les mémoires privées du compte | Fonctions de suppression partielle existantes |
| Projets et agents | descriptions, configurations, livrables, événements | Exporter les éléments dont le compte est propriétaire | Supprimer les projets privés ; traiter les projets partagés avec règles de propriété | Dépendances à cartographier |
| Documents Storage | PDF, nom, chemin, dates, métadonnées | Exporter les PDF privés et métadonnées | Supprimer les objets du propriétaire après validation des chemins et références | Bucket privé, limite 10 Mo ; export limité à 50 Mo |
| Android / WebView | jetons, identifiant navigateur, cookies, préférences, cache | Exporter uniquement les données utilisateur pertinentes, pas les secrets de session | Invalider sessions serveur, puis effacer jetons, préférences et cookies locaux | Audit de code fait ; cycle complet à implémenter |
| Sessions serveur | sessions e-mail, PKCE verifier, identifiant navigateur en SQLite | Pas d'export des secrets de session | Révoquer les sessions du compte ; expirer les vérificateurs et nettoyer les lignes associées | Règles exactes à finaliser |
| Recherche Web | requêtes envoyées à Tavily ou DDGS | Requêtes éventuellement liées à l'historique si enregistrées ailleurs | Supprimer les historiques locaux ; demander traitement fournisseur selon conditions | Pas de stockage identifié dans le module de recherche ; logs tiers inconnus |
| Assistant / IA externe | messages et contexte transmis à Groq ou OpenAI selon configuration | Exporter la copie conservée par SOW IA | Effacer les copies SOW IA ; examiner options contractuelles fournisseur | Fournisseur actif, région et rétention à confirmer |
| Analytics / usage | événements, compteurs, statistiques | Exporter les données personnelles rattachées, si elles sont communicables | Supprimer ou agréger/anonymiser lorsque licite | Schéma à inventorier champ par champ |
| GLOBAL / social | profils, connexions, messages, notifications | Exporter données personnelles et contenus propres | Retirer les données privées ; anonymiser les références nécessaires ; ne pas effacer l'autre partie | Risque de données partagées |
| Collaborations | projets, membres, contributions, audits, jalons, décisions | Exporter les contributions du compte et métadonnées communicables | Transférer propriété ou conserver contenu partagé avec pseudonymisation si validé ; jamais supprimer le projet des autres | Règles métier à définir |
| Business Club | profils, demandes, réunions, opportunités, notifications | Exporter les données du compte | Retirer profil et données privées ; préserver les données de tiers et obligations contractuelles | À cartographier précisément |
| Night Exchange / marché | applications, ordres, positions, portefeuilles, classes de parts, transactions | Exporter les informations personnelles et historiques communicables | Conserver les écritures immuables légalement nécessaires ; supprimer ou anonymiser les données non nécessaires lorsque licite | Risque élevé : FK RESTRICT et triggers |
| Paiements / PayPal | commandes, abonnements, événements webhook, montants, remboursements, identifiants fournisseur | Exporter les données personnelles communicables et statut de paiement | Annuler abonnement actif ; conserver preuves strictement nécessaires ; minimiser les identifiants si légalement permis | Validation comptable/juridique requise |
| Sécurité / audit | acteur, approbateur, événements, incidents | Exporter les informations communicables | Conserver le minimum requis pour sécurité/obligations ; anonymiser si approprié | Références historiques à préserver |
| Journaux d'hébergement | logs Render, erreurs, accès, métriques | À déterminer selon présence d'identifiants personnels | Politique de purge dépend de l'hébergeur et de sa configuration | Configuration et durée inconnues |
| E-mail / notifications | e-mails transactionnels, destinataires, contenu et statut | Exporter les données conservées par SOW IA qui sont liées au compte | Supprimer les files et journaux non nécessaires ; prestataire selon contrat | Prestataire actif et rétention à confirmer |

## Règles d'arbitrage

### A. Suppression directe
Applicable uniquement aux données privées détenues exclusivement par le compte, dont la suppression n'affecte aucun tiers et n'est pas empêchée par une obligation légale ou une contrainte technique valide.

### B. Données partagées
Ne pas supprimer aveuglément les lignes partagées. Définir, par objet :
- propriétaire principal et participants ;
- contenu rédigé par le compte fermé ;
- contenu nécessaire à l'historique ou aux droits d'un autre participant ;
- possibilité de retrait, remplacement par une mention neutre ou anonymisation ;
- notification éventuelle des autres participants.

### C. Données financières et comptables
Les écritures de marché NEX et certaines écritures PayPal sont immuables ou protégées par FK. Les préserver tant que leur conservation est légalement requise. L'anonymisation éventuelle doit être conçue sans altérer la preuve, l'intégrité, les relations ou les contrôles d'audit, et validée par un professionnel juridique/comptable.

### D. Données chez les prestataires
Distinguer :
- données stockées par SOW IA ;
- données transmises temporairement pour exécuter un service ;
- journaux et copies conservés par le sous-traitant ;
- données légalement conservées par le prestataire.
Ne pas promettre une suppression immédiate chez un fournisseur sans mécanisme contractuel vérifié.

## Parcours cible de fermeture (à développer uniquement après tests)

1. L'utilisateur initie la demande depuis l'application ou une page Web publique dédiée.
2. Le serveur authentifie le compte, exige une réauthentification récente et crée un identifiant de demande opaque.
3. Le système propose l'export et affiche les catégories qui seront supprimées ou conservées, avec les exceptions.
4. Les abonnements PayPal actifs sont identifiés et leur annulation est confirmée ; une fermeture ne doit pas laisser un renouvellement non voulu.
5. Un inventaire des objets privés et lignes propriétaires est généré en mode simulation, sans suppression.
6. Les données privées supprimables et les fichiers sont supprimés par lots idempotents.
7. Les données partagées suivent leurs règles dédiées ; les données financières sont conservées/minimisées selon décision validée.
8. Les sessions serveur sont révoquées et les sessions Auth sont invalidées.
9. L'identité Auth est supprimée en dernier seulement si aucun blocage ou résidu non résolu ne subsiste.
10. L'utilisateur reçoit une confirmation et un récapitulatif des données conservées et du motif, sans révéler de données de tiers.

Le processus doit gérer les reprises : chaque étape possède un état, un nombre de tentatives, un résultat et un identifiant de corrélation aléatoire. Le journal de suppression ne doit pas contenir le contenu des conversations, PDF, jetons ou secrets.

## Plan de tests isolés obligatoire

Environnement : projet Supabase de test uniquement, comptes fictifs A et B, données synthétiques sans données personnelles réelles.

| Test | Précondition | Résultat attendu |
|---|---|---|
| Isolation export | A et B ont des données différentes | L'export A ne contient aucune donnée de B |
| Isolation Storage | PDF de A et B dans leurs préfixes | A ne peut exporter ni supprimer le PDF de B |
| Projet partagé | A et B sont membres du même projet | Fermeture A ne supprime pas les données propres à B |
| Conversation | conversations privées de A et B | Seules les conversations de A sont supprimées |
| Mémoire agent | agents et mémoires séparés | Aucun accès inter-comptes |
| FK restrictives | références NEX présentes | Simulation s'arrête proprement, sans contournement |
| Trigger immuable | écritures financières synthétiques | UPDATE/DELETE refusés comme prévu |
| PayPal | abonnement de test ou mock | Annulation idempotente et état vérifié |
| Interruption | échec entre deux étapes | Reprise sans double traitement ni suppression supplémentaire |
| Réauthentification | session expirée ou ancienne | Fermeture refusée jusqu'à réauthentification |
| Session locale | WebView + Android | Jetons, cookies et identifiant de session invalidés après confirmation |
| Export PDF | fichier synthétique valide | PDF exporté byte-à-byte, limites respectées |
| Export volumineux | plus de seuils | Échec explicite, jamais d'export partiel présenté comme complet |

## Informations encore nécessaires avant une politique publique

- Paramètres de rétention réels des fournisseurs IA, recherche, e-mail, hébergement et paiement.
- Durées et obligations comptables applicables aux paiements et opérations de marché.
- Finalités, bases légales, destinataires et transferts internationaux.
- Adresse de contact privacy/support officiellement choisie.
- Vérification des fonctions et schémas effectivement déployés en production.
- Validation juridique de la matrice et des exceptions de conservation.

## État de sûreté

- Cette matrice est documentaire et ne modifie aucun comportement de l'application.
- Aucune migration, requête destructive, modification RLS, trigger, secret ou paramètre de production.
- Aucun déploiement, merge ou changement de la branche `main`.
- Import PDF et correctifs existants préservés.
- Les prochaines étapes restent des tests en environnement isolé et une revue de conception ; aucun traitement réel de suppression n'est autorisé par ce document.
