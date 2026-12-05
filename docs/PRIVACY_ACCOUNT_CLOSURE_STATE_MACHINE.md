# SOW IA — Machine d'états et orchestration de fermeture de compte

Date : 2026-12-05
Branche : `feature/privacy-account-rights`
Statut : spécification de conception uniquement ; aucune fonctionnalité destructive implémentée.

## Objectif

Définir un parcours reprenable et vérifiable pour une demande de fermeture de compte, sans cascade SQL générique, sans suppression prématurée de l'identité Supabase Auth et sans altération des journaux financiers ou collaboratifs.

Cette spécification complète :
- `docs/PRIVACY_ACCOUNT_RIGHTS_PLAN.md`
- `docs/PRIVACY_DATA_INVENTORY.md`
- `docs/PRIVACY_DATA_TREATMENT_MATRIX.md`
- `docs/PRIVACY_TEST_SCHEMA_PRIVILEGE_REVIEW.md`

## Règles absolues

1. L'identité du demandeur est déterminée par une session serveur vérifiée, jamais par un `user_id` fourni par le client.
2. Toute demande est liée à un identifiant opaque aléatoire ; aucun jeton, mot de passe, contenu de conversation, PDF ou secret ne figure dans le journal d'orchestration.
3. Une fermeture n'est jamais considérée comme terminée si une catégorie requise est en échec, en attente ou non évaluée.
4. Supabase Auth est la dernière étape, après rapprochement des références FK, Storage, sessions, partages, paiements et écritures immuables.
5. Les triggers append-only, les contraintes FK, RLS et les protections du grand livre ne sont jamais désactivés pour faire passer une suppression.
6. Les étapes externes (PayPal, fournisseur IA, e-mail) sont suivies séparément ; un timeout ne signifie pas que l'opération a échoué.
7. Les données conservées et les durées ne sont déterminées qu'après validation juridique/comptable et vérification des obligations applicables.
8. Le processus doit être idempotent : une reprise ne doit ni doubler une annulation, ni supprimer les données d'un autre compte, ni perdre la preuve d'une étape déjà réussie.

## Machine d'états proposée

| État | Signification | Condition de sortie |
|---|---|---|
| `requested` | Demande reçue, non exécutée | Identité et session confirmées |
| `reauth_required` | Réauthentification nécessaire | Réauthentification récente validée |
| `identity_verified` | Demandeur lié à l'identité vérifiée | Récapitulatif des données présenté |
| `export_pending` | Export demandé ou en cours | Export prêt, explicitement refusé ou indisponible avec explication |
| `review_pending` | Inventaire dry-run et exceptions en cours d'examen | Chaque catégorie a une disposition documentée |
| `external_actions_pending` | Annulation PayPal ou demandes prestataires en attente | Résultat externe confirmé ou exception documentée |
| `private_cleanup_pending` | Suppression des données privées autorisées | Toutes les tâches privées prévues sont confirmées |
| `shared_data_review` | Contenus collaboratifs à arbitrer | Propriétaire, participants et décision de traitement documentés |
| `retention_hold` | Blocage par preuve financière, audit, litige ou obligation à confirmer | Décision validée et traitement conforme défini |
| `auth_deletion_ready` | Toutes les vérifications préalables sont satisfaites | Vérification finale sans FK ou résidu bloquant |
| `auth_deletion_pending` | Suppression Auth lancée, résultat non encore confirmé | Confirmation de l'état Auth |
| `completed` | Toutes les tâches applicables sont terminées | Récapitulatif remis au demandeur |
| `completed_with_retention` | Fermeture terminée, données précisément listées conservées sur base validée | Récapitulatif des catégories et motifs remis |
| `failed_retryable` | Incident technique temporaire | Reprise après contrôle de l'état réel |
| `manual_review_required` | Conflit de données, FK, audit ou décision métier/juridique | Résolution documentée ; aucune suppression forcée |
| `cancelled` | Demande annulée avant les étapes irréversibles | Confirmation de l'annulation |

Les états `completed` et `completed_with_retention` sont terminaux. Un échec ou un timeout ne doit jamais être converti automatiquement en succès.

## Phases d'exécution

### Phase A — Demande et identité

- Accepter la demande depuis l'application ou une page publique accessible sans connexion.
- Pour une demande authentifiée, exiger une réauthentification récente.
- Pour une demande Web externe, créer une demande non divulguante et envoyer un mécanisme de vérification à l'adresse déjà associée au compte ; ne jamais demander le mot de passe.
- Empêcher l'énumération des comptes : la réponse publique ne révèle pas si une adresse existe.
- Créer un identifiant de demande opaque, stocker seulement les métadonnées minimales et horodater les transitions.

### Phase B — Export et simulation

- Proposer un export avant suppression.
- Générer un inventaire en mode dry-run avec table, catégorie, nombre de lignes/objets, propriétaire vérifié et disposition proposée.
- Ne pas inclure le contenu des données dans le journal d'orchestration.
- Présenter à l'utilisateur les catégories destinées à être supprimées, conservées ou soumises à une revue.
- Ne pas traiter un export incomplet comme un export complet.

### Phase C — Dépendances externes

- Vérifier l'état des abonnements PayPal et distinguer abonnement, paiement ponctuel, remboursement et preuve comptable.
- Demander l'annulation d'un renouvellement actif selon un flux serveur authentifié.
- Stocker l'identifiant externe nécessaire au suivi, le résultat et l'horodatage, sans conserver de secret PayPal dans le journal.
- En cas de timeout, interroger l'état réel auprès du prestataire avant toute nouvelle action.
- Pour les fournisseurs IA/recherche/e-mail, ne promettre une suppression distante que si un mécanisme contractuel et technique est confirmé.

### Phase D — Données privées et fichiers

- Construire une liste d'autorisation par table et par catégorie ; aucune découverte dynamique suivie d'un DELETE générique.
- Vérifier le propriétaire à chaque opération côté serveur.
- Supprimer les objets Storage sous le préfixe confirmé de l'utilisateur, après validation du chemin et des références.
- Supprimer les lignes privées par lots idempotents, dans un ordre déterminé par les dépendances.
- Conserver un compte de lignes traitées et un résultat, sans copier leur contenu.
- Préserver le fonctionnement actuel de l'import PDF ; les tests doivent utiliser des fichiers synthétiques et vérifier l'intégrité byte-à-byte.

### Phase E — Données partagées, audit et finance

- Ne jamais supprimer un projet, message ou événement dont d'autres utilisateurs dépendent sans règle métier explicite.
- Déterminer pour chaque objet si le contenu de l'utilisateur peut être retiré, si l'objet doit être transféré, ou s'il doit être conservé avec une attribution minimisée.
- Les décisions de transfert/anonymisation doivent être validées par les responsables métier et, lorsque nécessaire, un professionnel juridique.
- Ne pas modifier les grands livres immuables et ne pas neutraliser leurs triggers.
- Une référence d'acteur conservée dans un audit n'est pas automatiquement anonymisée parce que l'interface masque son nom.
- Toute obligation de conservation doit être qualifiée, limitée à ce qui est nécessaire, assortie d'une durée et d'un contrôle d'accès.

### Phase F — Auth en dernier

Avant toute suppression Auth, le contrôle final doit confirmer :
- aucune donnée privée autorisée à supprimer ne reste ;
- les objets Storage concernés sont traités ;
- les sessions et refresh tokens sont révoqués ou invalidés ;
- les abonnements ont un état vérifié ;
- les contenus partagés ont une décision documentée ;
- toutes les références FK restantes ont été évaluées ;
- les données conservées disposent d'une justification validée ;
- aucune opération externe n'est dans un état inconnu.

Si une FK, un trigger immuable ou une référence historique bloque la suppression, passer à `manual_review_required` ou `retention_hold`. Ne pas supprimer la contrainte et ne pas désactiver le trigger.

## Blocage technique déjà démontré : événement Night Exchange

Le projet TEST contient :
- `sowia_nex_deal_events.actor_user_id` avec FK `ON DELETE SET NULL` vers `auth.users(id)` ;
- un trigger `BEFORE UPDATE OR DELETE` qui rejette toute mutation de l'événement append-only avec SQLSTATE `42501`.

Le probe synthétique CI `47571891236` a confirmé que l'action FK `SET NULL` peut être rejetée par le trigger et que la suppression du parent est alors annulée. La suppression Auth ne doit donc pas être tentée avant résolution documentée de ce conflit.

Options à étudier, sans en choisir une avant revue :
- conserver une référence d'acteur pseudonymisée si une base légale et une architecture appropriées le permettent ;
- concevoir pour les nouveaux événements une identité d'acteur découplée de l'identifiant Auth, avec preuve d'audit et politique de conservation ;
- examiner séparément le traitement des événements historiques immuables, sans les modifier ni les supprimer avant validation métier/juridique.

Une valeur UUID, même remplacée dans l'interface par un libellé neutre, peut rester une donnée personnelle si elle permet une réidentification. Ne pas appeler cela « anonymisation » sans analyse de réidentifiabilité.

## Modèle minimal de suivi proposé

Le stockage de suivi devra se limiter à des champs de contrôle tels que :
- identifiant de demande opaque ;
- identifiant interne du compte, accessible uniquement au service de traitement ;
- état courant et horodatages ;
- version de la machine d'états ;
- étapes effectuées, compteurs, tentatives et codes d'erreur non sensibles ;
- référence de corrélation aléatoire ;
- décision de conservation validée et référence documentaire, sans contenu personnel superflu.

Ne pas stocker dans ce suivi :
- mot de passe, access token, refresh token, clé API ou secret ;
- contenu de conversation, mémoire ou PDF ;
- payload complet PayPal ;
- justificatif d'identité ;
- données d'autres participants.

## Matrice de tests avant toute implémentation

| ID | Test | Résultat attendu |
|---|---|---|
| AC-01 | Demande avec session ancienne | Réauthentification exigée |
| AC-02 | Deux comptes A/B | A ne peut ni exporter ni supprimer les données de B |
| AC-03 | Demande Web pour adresse inconnue | Réponse non révélatrice, aucun compte créé |
| AC-04 | Répétition de la même demande | Même demande retrouvée, aucun double effet |
| AC-05 | Timeout lors d'une annulation PayPal | État vérifié auprès du prestataire avant retry |
| AC-06 | Échec Storage au milieu d'un lot | Reprise sûre, fichiers déjà traités non dommageables |
| AC-07 | Projet partagé | Données des autres membres intactes |
| AC-08 | FK RESTRICT | Arrêt contrôlé et escalade, aucun contournement |
| AC-09 | Événement append-only avec FK SET NULL | Arrêt contrôlé, journal intact |
| AC-10 | Grand livre immuable | Aucun UPDATE/DELETE tenté |
| AC-11 | Interruption après chaque phase | Reprise idempotente et état cohérent |
| AC-12 | Révocation de session | Jetons invalidés, aucune session résiduelle autorisée |
| AC-13 | Dernière étape Auth | Interdite tant qu'une étape requise est non résolue |
| AC-14 | Confirmation finale | Liste claire des catégories supprimées et conservées |
| AC-15 | Non-régression PDF | Import, lecture et export PDF inchangés |

Tous ces tests doivent d'abord être réalisés sur un PostgreSQL jetable ou un projet Supabase TEST avec comptes fictifs dédiés. Aucun test destructif ne doit être réalisé avec le compte réel du propriétaire du projet.

## Décisions restant ouvertes

1. Politique juridique/comptable de conservation des données PayPal et Night Exchange.
2. Règle métier pour les contributions et messages dans les espaces collaboratifs.
3. Stratégie pour les références d'acteurs dans les événements immuables historiques.
4. Fournisseurs réellement actifs, mécanismes de suppression distante et délais contractuels.
5. Durées de conservation approuvées et contact privacy officiel.
6. Modalités exactes de vérification des demandes Web externes.

## État de sûreté

- Aucun code applicatif modifié par cette spécification.
- Aucune migration appliquée, ni au projet TEST ni à la production.
- Aucun compte réel, aucune ligne métier et aucun fichier réel supprimés.
- Aucun secret, clé, certificat ou paramètre de déploiement consulté ou modifié.
- Aucune fusion, aucun déploiement, aucune publication juridique.
- Branche `main`, import PDF et correctifs existants préservés.


## Complément critique — clés étrangères vers Supabase Auth

L'inventaire exhaustif du catalogue TEST est consigné dans `docs/PRIVACY_AUTH_FOREIGN_KEY_CLOSURE_AUDIT.md`. Il relève 51 FK du schéma `public` vers `auth.users` : 36 CASCADE, 3 NO ACTION, 10 RESTRICT et 2 SET NULL.

Plusieurs lignes relationnelles ont plusieurs références utilisateur (réunions Business Club, demandes Business Club, demandes de connexion GLOBAL, offres Night Exchange). Une suppression Auth peut donc effacer la ligne partagée entière via CASCADE, même si un autre participant est encore concerné.

**Règle renforcée :** l'étape Auth ne doit jamais servir de nettoyage automatique. Les lignes multi-utilisateurs doivent être traitées explicitement avant Auth. Les FK NO ACTION et RESTRICT restent des blocages jusqu'à décision validée. Les FK SET NULL doivent être testées avec leurs triggers réels.
