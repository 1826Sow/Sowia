# SOW IA — Inventaire exhaustif des clés étrangères vers auth.users (TEST)

Date : 2026-12-05
Projet consulté : `SOWIA - TEST` (`mrbmoavotzcuzvnhfjla`), PostgreSQL 17.11
Méthode : requêtes de catalogue PostgreSQL en lecture seule (`pg_constraint`, `pg_class`, `pg_namespace`, `pg_attribute`).
Statut : inventaire structurel uniquement ; aucune ligne métier lue, aucune écriture exécutée.

## Résumé chiffré

Le catalogue TEST retourne **61 clés étrangères** vers `auth.users` :
- schéma `auth` : 10 références (9 CASCADE, 1 SET NULL) ;
- schéma `public` : 51 références (36 CASCADE, 3 NO ACTION, 10 RESTRICT, 2 SET NULL).

Détail du schéma `public` :
| Action ON DELETE | Nombre de FK | Nombre de tables |
|---|---:|---:|
| CASCADE | 36 | 30 |
| NO ACTION | 3 | 3 |
| RESTRICT | 10 | 7 |
| SET NULL | 2 | 2 |

Aucune contrainte retournée n'est DEFERRABLE.

## Risque majeur : CASCADE sur les objets multi-utilisateurs

La présence de `ON DELETE CASCADE` ne signifie pas que la ligne enfant appartient exclusivement au compte supprimé. Plusieurs tables contiennent plusieurs références vers `auth.users`. La suppression d'un seul utilisateur peut donc supprimer la ligne relationnelle complète et affecter l'autre partie :

| Table | Références Auth | Risque si un seul participant ferme son compte |
|---|---|---|
| `sowia_business_club_meetings` | invitee, organizer, recipient, sender — toutes CASCADE | La réunion entière peut être supprimée |
| `sowia_business_club_requests` | recipient, sender — CASCADE | La demande entière peut être supprimée |
| `sowia_global_connection_requests` | recipient, requester — CASCADE | La demande de connexion entière peut être supprimée |
| `sowia_night_exchange_offers` | recipient et sender — CASCADE ; reviewer SET NULL | L'offre entière peut être supprimée |

Autres tables multi-références :
- `sowia_global_project_members` : `user_id` CASCADE et `invited_by` NO ACTION ; une suppression peut être bloquée si la personne est l'invitant d'autres membres.
- `sowia_nex_deals` : créateur et contrepartie RESTRICT.
- `sowia_nex_missions` : fournisseur et demandeur RESTRICT.
- `sowia_nex_trades` : acheteur et vendeur RESTRICT.

**Conséquence :** ne jamais utiliser la suppression Auth comme mécanisme générique de nettoyage. Même si la suppression est finalement permise, les cascades peuvent supprimer des objets partagés dont d'autres comptes ont besoin. La machine de fermeture doit inventorier et traiter ces objets explicitement avant la suppression Auth.

## Tables publiques avec CASCADE

Les 30 tables distinctes concernées sont :
- Agents et activité : `sowia_agent_activity_events`, `sowia_agent_conversations`, `sowia_agent_memory_items`, `sowia_agent_messages`, `sowia_agent_usage_events`, `sowia_agent_usage_monthly`, `sowia_agents`.
- Business Club : `sowia_business_club_meetings`, `sowia_business_club_notifications`, `sowia_business_club_profiles`, `sowia_business_club_requests`, `sowia_business_opportunities`.
- Conversations et accès : `sowia_conversations`, `sowia_entitlements`, `sowia_memory_items`, `sowia_messages`, `sowia_projects`, `sowia_relationship_events`.
- GLOBAL : `sowia_global_connection_requests`, `sowia_global_profiles`, `sowia_global_project_contributions`, `sowia_global_project_members`, `sowia_global_projects`.
- Growth : `sowia_growth_leads`.
- Night Exchange : `sowia_nex_orders`, `sowia_nex_positions`, `sowia_nex_wallets`, `sowia_night_exchange_apps`, `sowia_night_exchange_events`, `sowia_night_exchange_offers`.

Cette liste indique les tables avec au moins une FK CASCADE vers Auth ; elle ne prouve pas qu'une ligne existe pour un utilisateur donné et ne constitue pas un inventaire de données utilisateur.

## Références NO ACTION — trois blocages potentiels

- `sowia_global_project_audit.actor_id`
- `sowia_global_project_members.invited_by`
- `sowia_global_project_milestones.created_by`

Elles peuvent bloquer la suppression d'un compte tant que des références subsistent. Les conserver sans arbitrage peut aussi conserver un identifiant personnel. Une décision de traitement, de minimisation et de durée est nécessaire ; ne pas contourner ces contraintes.

## Références RESTRICT — dix FK dans sept tables

- `sowia_nex_app_verification_events.actor_user_id`
- `sowia_nex_deals.counterparty_user_id`
- `sowia_nex_deals.created_by`
- `sowia_nex_ledger.user_id`
- `sowia_nex_mission_events.actor_user_id`
- `sowia_nex_missions.provider_user_id`
- `sowia_nex_missions.requester_user_id`
- `sowia_nex_share_classes.issuer_user_id`
- `sowia_nex_trades.buyer_user_id`
- `sowia_nex_trades.seller_user_id`

Ces relations sont des bloqueurs explicites tant qu'une règle de conservation ou une stratégie d'identité découplée n'est pas définie. Les écritures du grand livre et les échanges doivent rester intacts.

## Références SET NULL — deux FK publiques

- `sowia_nex_deal_events.actor_user_id` : le trigger append-only rejette UPDATE/DELETE. Le probe synthétique déjà passé montre que l'action FK SET NULL peut être rejetée et faire échouer la suppression parente.
- `sowia_night_exchange_offers.integration_reviewed_by` : à vérifier séparément ; aucune conclusion n'est tirée ici sur les triggers ou sur la présence de lignes.

## Références Auth internes

Les tables du schéma `auth` observées sont :
- CASCADE : `identities`, `mfa_factors`, `mfa_recovery_code_sets`, `oauth_authorizations`, `oauth_consents`, `one_time_tokens`, `sessions`, `webauthn_challenges`, `webauthn_credentials`.
- SET NULL : `scim_users`.

Ces références internes ne remplacent pas la vérification des mécanismes de révocation et de suppression gérés par Supabase Auth.

## Décisions de conception

1. Écarter toute suppression Auth comme « cascade de nettoyage ».
2. Prévoir un traitement individuel des lignes partagées avant l'étape Auth, avec vérification des autres participants.
3. Classer les références RESTRICT et NO ACTION comme blocages tant qu'une disposition approuvée n'est pas enregistrée.
4. Traiter les SET NULL avec les triggers réels et des tests synthétiques dédiés ; ne jamais désactiver les triggers.
5. Pour chaque ligne multi-utilisateur, définir si elle doit être conservée, transférée, clôturée ou expurgée, et comment l'autre participant est protégé.
6. Refaire cet inventaire avant toute migration ou suppression réelle : le schéma TEST peut diverger de la production.

## Limites et sûreté

- Le projet interrogé est exclusivement `SOWIA - TEST`, état `ACTIVE_HEALTHY`.
- Requêtes de catalogue uniquement ; aucun SELECT de lignes applicatives.
- Aucune DDL/DML, aucun changement de contrainte, aucune création de compte, aucun test destructif.
- Le projet de production n'a pas été consulté.
- Aucun secret, clé ou paramètre de déploiement n'a été lu.
