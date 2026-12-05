# SOW IA — Plan de mise en conformité : confidentialité et droits des utilisateurs

Statut : cadrage initial, non déployé. Cette note est préparatoire ; elle ne constitue ni une politique de confidentialité publiée ni une garantie que les fonctions décrites sont déjà disponibles.

## Garde-fous

- Ne jamais modifier les secrets, clés, certificats, paramètres Render ou configurations de production dans ce chantier.
- Ne pas modifier le parcours d'authentification existant avant d'avoir cartographié ses dépendances et ajouté des tests.
- Préserver explicitement l'import PDF et ses correctifs existants.
- Ne jamais exposer une clé Supabase `service_role` dans l'application Android, le navigateur ou le dépôt.
- Toute suppression doit être limitée au compte authentifié, vérifiée côté serveur et conçue pour être idempotente.
- Aucun déploiement, aucune migration sur la base de production et aucune publication juridique ne sont inclus dans ce chantier.

## État initial relevé lors de l'audit

- Un mécanisme d'export existe dans `personal_data_export.py`, couvrant plusieurs catégories de données utilisateur et les PDF privés.
- Des suppressions ciblées existent pour certains éléments (notamment conversations et mémoires d'agents).
- L'audit initial n'a pas identifié de procédure complète de suppression du compte ni de page Web publique de demande de suppression.
- L'export existant ne doit pas être présenté comme exhaustif avant comparaison avec l'ensemble du schéma, des migrations, des espaces fonctionnels et du stockage.
- Les mécanismes de compte et d'inscription doivent être réexaminés avant d'affirmer que l'inscription publique autonome est ouverte.

## Étapes de réalisation

### 1. Cartographie exhaustive, en lecture seule
- Inventorier les tables, vues, fonctions, politiques RLS, triggers, buckets et chemins de stockage.
- Relier chaque donnée à son propriétaire et à sa finalité.
- Recenser les prestataires et flux externes réellement actifs (IA, recherche, paiement, e-mail, hébergement, télémétrie éventuelle).
- Distinguer données de compte, contenu utilisateur, journaux techniques et données soumises à une conservation légale.
- Identifier les données locales Android / navigateur et les permissions effectivement utilisées.

### 2. Export des données
- Comparer l'export actuel à l'inventaire exhaustif.
- Ajouter uniquement les catégories manquantes, avec filtrage strict par utilisateur.
- Tester l'export avec données fictives de plusieurs comptes pour vérifier l'absence de fuite inter-comptes.
- Documenter limites, formats et erreurs ; ne pas exporter de secrets ni de jetons d'authentification.

### 3. Suppression sécurisée du compte
- Concevoir un flux serveur authentifié, avec revalidation de l'identité et confirmation explicite.
- Exécuter les suppressions dans un ordre défini : données applicatives, objets de stockage, puis compte Auth.
- Traiter les dépendances, cascades, données partagées et éventuelles obligations légales avant toute suppression.
- Conserver uniquement les traces minimales nécessaires à la sécurité et à la preuve de traitement, avec durée et accès définis.
- Tester l'idempotence, les reprises après échec et l'isolation entre comptes.

### 4. Demande Web externe
- Fournir une page publique accessible sans connexion à l'application.
- Vérifier l'identité du demandeur sans demander son mot de passe ni exposer de données.
- Permettre de soumettre et suivre une demande de suppression ; expliquer les éventuelles exceptions légales.
- Publier l'URL seulement après tests et disponibilité effective.

### 5. Politique de confidentialité et Google Play
- Rédiger la politique à partir des flux réellement vérifiés, pas d'hypothèses.
- Décrire collecte, finalités, partage, sécurité, conservation, droits et contact.
- Vérifier la cohérence entre politique, application, formulaire Sécurité des données et pratiques des prestataires.
- Ne déclarer une fonction de suppression disponible dans Play Console qu'après validation complète.

### 6. Validation avant fusion
- Tests unitaires et d'intégration ; tests de non-régression de connexion, session, PDF, mémoire, recherche et documents.
- Tests avec au moins deux comptes fictifs.
- Revue de sécurité des fonctions privilégiées et des politiques RLS.
- Revue juridique/RGPD indépendante pour les durées de conservation et les exceptions.
- Fusion dans `main` et déploiement uniquement après revue et autorisation distincte.

## Critères d'acceptation

- Un utilisateur ne peut exporter ni supprimer que ses propres données.
- L'export couvre toutes les catégories personnelles identifiées et les fichiers associés.
- La suppression retire les données applicatives et les fichiers concernés, puis le compte d'authentification, sans affecter les autres utilisateurs.
- Une demande Web peut être soumise sans réinstaller l'application.
- Les exceptions de conservation sont limitées, documentées et communiquées.
- Les tests de non-régression confirment que les fonctions existantes, en particulier l'import PDF, restent opérationnelles.

## Hors périmètre à ce stade

- Aucune modification de la base Supabase de production.
- Aucun changement des secrets ou paramètres d'hébergement.
- Aucun déploiement ni publication sur Google Play.
- Aucune déclaration de conformité définitive avant audit et validation.


## Complément — orchestration de fermeture de compte

Une spécification détaillée de machine d'états a été ajoutée dans `docs/PRIVACY_ACCOUNT_CLOSURE_STATE_MACHINE.md` (commit `a1320afcdd5b2354d6c529204fa6c247eb1622b8`).

Elle formalise :
- réauthentification et demande Web sans énumération de comptes ;
- export préalable et inventaire dry-run ;
- suivi idempotent des actions externes PayPal ;
- suppression par liste d'autorisation des données privées et fichiers ;
- revue distincte des contenus partagés et des journaux financiers ;
- blocage contrôlé en cas de FK ou d'événement append-only ;
- suppression Auth en toute dernière étape ;
- reprise après interruption, traçabilité minimale et critères de tests AC-01 à AC-15.

Cette spécification ne constitue pas une implémentation. Elle n'ajoute aucune fonction destructive et n'autorise aucune migration hébergée. Les décisions de conservation, d'anonymisation et de traitement des preuves financières restent soumises à une revue juridique/comptable.


## Vérification automatisée du garde-fou

Le modèle pur de transitions et ses 12 tests unitaires sont documentés dans `docs/PRIVACY_ACCOUNT_CLOSURE_STATE_TESTS.md`. Exécution vérifiée : workflow GitHub Actions `47572526790`, résultat `success`, avec `12 passed`. Cette réussite concerne le modèle en mémoire et les probes synthétiques CI ; elle ne constitue pas un test de suppression Auth ni une validation des données réelles hébergées.


## Audit exhaustif des clés étrangères Auth

L'inventaire du catalogue `SOWIA - TEST` est enregistré dans `docs/PRIVACY_AUTH_FOREIGN_KEY_CLOSURE_AUDIT.md`. Il met en évidence des cascades sur des lignes multi-utilisateurs (réunions, demandes et offres), ainsi que des références RESTRICT/NO ACTION bloquantes. La suppression Auth ne doit donc jamais être utilisée comme nettoyage générique.


## Politique conservatoire des données partagées

La proposition de traitement par catégorie est documentée dans `docs/PRIVACY_SHARED_DATA_CLOSURE_POLICY.md`. Elle impose la préservation par défaut des objets multi-utilisateurs, interdit les transferts ou suppressions implicites et place en revue manuelle les références qui ne peuvent pas être résolues sans risque. Ce document est une règle de conception uniquement ; aucune suppression ni modification de schéma n'est implémentée.


## Couverture actuelle de l'export personnel

La revue de code et les lacunes confirmées sont consignées dans `docs/PRIVACY_EXPORT_COVERAGE_GAPS.md`. Le module exporte actuellement 10 tables allowlistées et les PDF privés de l'espace sélectionné, mais ne couvre pas encore GLOBAL, Business Club, Night Exchange, abonnements/paiements, analytics et journaux pertinents. Le workflow `47573438532` a exécuté les 4 tests existants de l'export avec succès. Cette réussite confirme le filtrage propriétaire/espace et les limites testées, pas l'exhaustivité RGPD. Aucun export réel ni accès aux données hébergées n'a été effectué.


## Parcours utilisateur de suppression — lacune confirmée

La revue ciblée de `app.py`, du client Android `SupabaseAuthClient.kt` et de l'arborescence des Edge Functions est documentée dans `docs/PRIVACY_ACCOUNT_DELETION_UI_GAP.md`. Aucun parcours complet de demande de fermeture n'a été identifié dans ces éléments. Le client Android expose une déconnexion et une suppression de note, mais pas de suppression de compte Auth. Il faut donc créer une demande publique vérifiée et un orchestrateur serveur ; ne jamais remplacer cela par un appel direct de suppression Auth depuis le client.
