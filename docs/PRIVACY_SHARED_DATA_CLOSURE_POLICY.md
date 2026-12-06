# SOW IA — Politique de traitement des objets partagés lors d'une fermeture de compte

Date : 2026-12-05
Branche : `feature/privacy-account-rights`
Statut : proposition de règles conservatoires ; aucune règle destructive implémentée.

## Objectif

Empêcher qu'une fermeture de compte supprime ou altère un objet encore utile à un autre utilisateur. Ce document traduit l'inventaire des FK Auth de TEST en dispositions métier provisoires. Il ne vaut ni validation juridique ni autorisation de modifier les données hébergées.

## Règles de décision

1. **Préserver l'objet partagé par défaut.** Une demande de fermeture ne doit jamais déclencher la suppression de toute une ligne multi-utilisateur par cascade.
2. **Dissocier l'identité de l'objet.** Retirer l'accès ou les références au compte demandeur seulement si le schéma et la règle métier le permettent sans perte de preuve ni atteinte aux autres participants.
3. **Ne pas inventer d'anonymisation.** Un UUID, un pseudonyme ou un nom masqué peut rester réidentifiant.
4. **Pas de transfert implicite.** Un organisateur, propriétaire, émetteur ou responsable ne peut pas être remplacé automatiquement par un autre participant.
5. **Arrêt en cas d'incertitude.** Si une référence non nullable, une FK RESTRICT/NO ACTION, un trigger immuable ou une obligation de conservation bloque le traitement, passer en revue manuelle.
6. **Auth en dernier.** La suppression Auth est interdite tant qu'une ligne partagée ou une référence personnelle n'a pas de disposition approuvée.
7. **Aucune modification de trigger, FK, RLS ou privilège pour contourner un blocage.**

## Matrice provisoire par objet

| Objet / table | Risque observé | Disposition conservatoire proposée | Décision nécessaire avant automatisation |
|---|---|---|---|
| Réunions Business Club — `sowia_business_club_meetings` | Plusieurs rôles Auth (invité, organisateur, destinataire, expéditeur) en CASCADE ; la ligne entière peut disparaître | Préserver la réunion pour les autres participants ; examiner séparément chaque rôle et l'accès du compte demandeur | Déterminer si la réunion peut être clôturée, si l'organisateur peut être remplacé, quelles références sont nullables et quelles données doivent rester visibles |
| Demandes Business Club — `sowia_business_club_requests` | Expéditeur et destinataire en CASCADE | Conserver la demande et son état pour l'autre partie ; retirer uniquement les données propres au demandeur si c'est techniquement et légalement possible | Définir le sort d'une demande ouverte, acceptée, refusée ou expirée ; règles de conservation des échanges |
| Demandes de connexion GLOBAL — `sowia_global_connection_requests` | Demandeur et destinataire en CASCADE | Ne pas supprimer la demande entière par cascade ; fermer ou archiver le lien fonctionnel si nécessaire, sans effacer l'historique de l'autre compte | Définir les statuts de clôture et le minimum d'historique conservable |
| Offres Night Exchange — `sowia_night_exchange_offers` | Expéditeur et destinataire en CASCADE ; évaluateur via SET NULL | Bloquer le traitement automatique ; préserver l'offre et les preuves liées jusqu'à une règle approuvée | Examiner état de l'offre, ordres/trades liés, nullabilité, contraintes et exigences de preuve |
| Membres de projets GLOBAL — `sowia_global_project_members` | `user_id` en CASCADE et `invited_by` en NO ACTION | Retirer seulement l'adhésion du demandeur si cela ne détruit pas la ligne d'un autre membre ; sinon revue manuelle | Examiner invitations en attente, historique, rôle, propriétaire du projet et éventuel transfert approuvé |
| Contributions GLOBAL — `sowia_global_project_contributions` | Données collaboratives et références d'auteur ; audit séparé | Préserver le projet et les contributions nécessaires aux autres membres ; ne pas réattribuer l'auteur automatiquement | Définir une règle d'attribution minimisée, de conservation du contenu et de retrait des données personnelles |
| Audit GLOBAL — `sowia_global_project_audit` | `actor_id` en NO ACTION | Ne pas modifier/supprimer les événements d'audit ; classer comme blocage jusqu'à stratégie d'identité et conservation validée | Évaluer pseudonymisation réellement non réidentifiante, durée et base de conservation ; validation indépendante requise |
| Jalons GLOBAL — `sowia_global_project_milestones` | `created_by` en NO ACTION | Préserver le jalon et son historique ; ne pas substituer le créateur | Définir si l'identifiant de créateur doit être conservé, minimisé ou remplacé pour les nouveaux jalons |
| Deals Night Exchange — `sowia_nex_deals` | Créateur et contrepartie en RESTRICT ; événements append-only associés | Bloquer la fermeture Auth automatique si une référence existe ; préserver deal et événements | Règles contractuelles/comptables, fin de cycle, conservation, identité d'acteur |
| Missions Night Exchange — `sowia_nex_missions` | Prestataire et demandeur en RESTRICT | Bloquer jusqu'à clôture métier et décision de conservation | Définir le traitement des missions ouvertes, terminées et contestées |
| Trades et grand livre — `sowia_nex_trades`, `sowia_nex_ledger`, `sowia_nex_share_classes` | Acheteur/vendeur/émetteur/utilisateur en RESTRICT ; journaux immuables | Ne jamais supprimer ni modifier les écritures ; fermeture Auth mise en attente si la référence empêche la suppression | Revue juridique/comptable, durée légale, minimisation et séparation future de l'identité Auth |
| Événements Night Exchange — `sowia_nex_deal_events` | FK actor SET NULL incompatible avec le trigger append-only déjà reproduit en test synthétique | Ne pas tenter la suppression Auth tant que ce conflit n'a pas une solution validée ; ne pas désactiver le trigger | Étudier le modèle d'identité des nouveaux événements et le traitement historique sans mutation non autorisée |
| Notifications et événements dérivés | Peut contenir des références ou du contenu destiné à plusieurs comptes | Déterminer si notification individuelle supprimable ou événement partagé ; pas de suppression par table entière | Inventorier les FK, le contenu, les destinataires et les règles de rétention avant toute automatisation |

## Ordre de traitement proposé

1. Créer un inventaire dry-run des lignes associées au compte, sans lire ni exporter les lignes d'autres utilisateurs au-delà des métadonnées strictement nécessaires.
2. Classer chaque ligne : privée, partagée, financière/immuable, audit, ou inconnue.
3. Pour chaque objet partagé, vérifier les participants et l'état métier à l'aide d'une procédure serveur à privilèges minimaux.
4. Appliquer uniquement une action explicitement autorisée par une règle documentée : préserver, clôturer, retirer un lien d'accès, ou soumettre à revue manuelle.
5. Recalculer les références restantes et vérifier qu'aucune donnée d'un tiers n'a été supprimée.
6. Si un lien Auth non résolu subsiste, conserver la demande en attente ou en revue manuelle. Ne pas forcer la suppression.
7. Ne demander la suppression Auth qu'après validation de toutes les catégories et des références restantes.

## Données minimales de journalisation

Pour chaque objet traité, journaliser uniquement : identifiant opaque de demande, type d'objet, identifiant technique non exposé au demandeur, disposition appliquée, statut, horodatage et code d'erreur non sensible. Ne pas recopier le contenu, les messages, les PDF, les coordonnées des autres participants ou les secrets dans le journal.

## Tests obligatoires avant implémentation

- Un compte A ferme son compte alors qu'il est l'expéditeur d'une demande reçue par B : la demande et l'historique nécessaires à B restent cohérents.
- A ferme son compte alors qu'il est destinataire d'une demande créée par B : l'objet de B n'est pas supprimé.
- A est organisateur d'une réunion avec B : aucune suppression de la réunion ni réattribution silencieuse.
- A est membre d'un projet dont B est propriétaire : les données et accès de B restent intacts.
- A est invitant d'un autre membre : le blocage NO ACTION est géré sans contournement.
- A a un trade, une mission ou un événement immuable : les preuves ne sont ni modifiées ni supprimées.
- La même demande est reprise après interruption : aucune double action et aucun effet sur B.
- Le rapport final distingue clairement données supprimées, préservées, clôturées et en attente de revue.

Ces tests doivent d'abord utiliser un PostgreSQL jetable et des identités synthétiques. Le harnais RLS existant vérifie la logique de politiques synthétiques, mais ne prouve pas le comportement des flux réels Supabase/PostgREST.

## Informations encore nécessaires

Avant d'écrire une migration ou une fonction :
- relever la nullabilité, les contraintes CHECK/UNIQUE, les triggers et les policies exactes de chaque table ;
- lire les règles métier actuelles et les parcours UI associés ;
- identifier les états et dépendances des offres, demandes, réunions, projets et deals ;
- obtenir une validation métier pour les transferts/clôtures ;
- obtenir une revue juridique/comptable pour les audits, transactions et durées de conservation ;
- vérifier le schéma production séparément, sans y effectuer de test destructif.

## Périmètre et garanties

- Ce document ne modifie aucune donnée ni aucun comportement de l'application.
- Aucune migration, DDL, DML, RPC, trigger, policy ou permission n'a été modifiée.
- Aucun compte réel ni aucune donnée métier n'a été supprimé ou consulté.
- Aucun secret, clé, certificat ou paramètre de déploiement n'a été lu ou modifié.
- `main`, Render, Supabase hébergé et l'import PDF restent intacts.


## Vérification du schéma réel TEST

Les colonnes, nullabilités, contraintes et triggers des tables prioritaires ont été examinés en lecture seule dans `docs/PRIVACY_SHARED_SCHEMA_CONSTRAINT_AUDIT.md`. Plusieurs rôles participants sont NOT NULL : aucune stratégie de nullification générique n'est possible. Les transferts de rôle et clôtures métier nécessitent donc des décisions séparées. Aucun contenu de ligne métier n'a été lu et aucune mutation n'a été exécutée.
