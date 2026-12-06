# SOW IA — Vérification des colonnes et contraintes des objets partagés (TEST)

Date : 2026-12-05
Projet : `SOWIA - TEST` (`mrbmoavotzcuzvnhfjla`), PostgreSQL 17.11
Méthode : catalogue PostgreSQL en lecture seule (`information_schema.columns`, `pg_constraint`, `pg_trigger`).
Aucune ligne métier n'a été lue. Aucun INSERT, UPDATE, DELETE, DDL, test de suppression ou changement de schéma n'a été exécuté.

## Résultat principal

La proposition conservatoire est confirmée par la structure réelle : les identifiants des participants sont majoritairement NOT NULL. Il n'est donc pas possible de simplement remplacer l'identifiant du compte fermé par NULL dans les objets relationnels sans changement de schéma et de règle métier. Un transfert d'identité ne doit pas être improvisé.

## Vérifications par table

| Table | Colonnes Auth / nullabilité observée | Conséquence technique |
|---|---|---|
| `sowia_business_club_meetings` | `organizer_user_id`, `sender_user_id`, `recipient_user_id`, `invitee_user_id` : NOT NULL | Aucun rôle participant ne peut être neutralisé par NULL. Les quatre FK CASCADE rendent une suppression Auth dangereuse pour la réunion entière. |
| `sowia_business_club_requests` | `sender_user_id`, `recipient_user_id` : NOT NULL ; `message` NOT NULL ; statut par défaut `En attente` | La demande est bilatérale et son contenu ne peut pas être effacé par simple nullification des participants. Une fermeture ou conservation doit être spécifiée par état métier. |
| `sowia_global_connection_requests` | `requester_id`, `recipient_id`, `requester_profile_id`, `recipient_profile_id`, `message` : NOT NULL ; statut par défaut `pending` | Les deux côtés et les deux profils sont obligatoires. La ligne ne peut pas être transformée en demande unilatérale par NULL. |
| `sowia_night_exchange_offers` | `sender_user_id`, `recipient_user_id` : NOT NULL ; `integration_reviewed_by` nullable | Les deux participants sont obligatoires. Le reviewer est nullable et sa FK est SET NULL ; aucun trigger non interne n'a été retourné pour cette table dans l'inspection ciblée. Le comportement réel de SET NULL reste à reproduire dans un environnement jetable avant toute décision. |
| `sowia_global_project_members` | `user_id`, `invited_by` : NOT NULL | La suppression de l'invitant peut rencontrer NO ACTION ; le retrait d'un membre et la conservation de la preuve d'invitation sont deux sujets distincts. |
| `sowia_global_project_contributions` | `contributor_id` : NOT NULL ; description et type NOT NULL | L'auteur ne peut pas être mis à NULL. Trigger AFTER INSERT écrit un événement d'audit. Ne pas supprimer ni réattribuer une contribution sans règle validée. |
| `sowia_global_project_audit` | `actor_id` : NOT NULL | La référence d'acteur est obligatoire et FK NO ACTION. Un compte peut rester bloqué par des événements d'audit ; ne pas modifier ces événements automatiquement. |
| `sowia_global_project_milestones` | `created_by` et `owner_label` : NOT NULL | Créateur et libellé de propriétaire sont obligatoires. Trigger d'audit sur INSERT et changement de statut ; pas de transfert silencieux. |
| `sowia_nex_deals` | `created_by` NOT NULL ; `counterparty_user_id` nullable ; états proposés : proposed, accepted, in_progress, completed, cancelled, disputed | Le créateur est une référence RESTRICT obligatoire. La contrepartie peut être absente mais, si renseignée, est RESTRICT. Les statuts montrent qu'une revue métier dépend de l'état réel du deal, qui n'a pas été consulté. |
| `sowia_nex_missions` | `requester_user_id`, `provider_user_id` : NOT NULL ; statuts proposed, accepted, in_progress, delivered, completed, cancelled, disputed | Les deux rôles sont obligatoires et RESTRICT. Une mission doit être clôturée ou soumise à revue selon son état ; aucune ligne métier n'a été lue. |
| `sowia_nex_trades` / `sowia_nex_ledger` | Acheteur/vendeur et utilisateur du ledger NOT NULL ; FK Auth RESTRICT | Données financières et références d'acteurs à préserver ; triggers immuables sur trades et ledger. Aucune mutation n'est acceptable dans le parcours de fermeture. |
| `sowia_nex_share_classes` | `issuer_user_id` NOT NULL ; FK Auth RESTRICT | L'émetteur est requis ; pas de nullification possible. Une règle de succession ou de conservation nécessiterait une conception métier et juridique distincte. |
| `sowia_nex_deal_events` | `actor_user_id` nullable ; `deal_id` NOT NULL ; trigger BEFORE UPDATE OR DELETE append-only | Bien que l'acteur soit nullable, la FK SET NULL peut être rejetée par le trigger immuable. Ce conflit a déjà été reproduit dans le probe PostgreSQL synthétique ; ne pas tenter en hébergé. |

## Triggers observés

- Réunions et demandes Business Club : triggers de mise à jour des horodatages et notifications lors des changements de statut.
- Contributions GLOBAL : trigger d'audit après insertion.
- Jalons GLOBAL : triggers d'audit après insertion et changement de statut.
- Deals Night Exchange : trigger d'ajout d'événement d'audit à la création.
- Événements de deal : trigger immuable avant UPDATE/DELETE.
- Ledger et trades : triggers immuables avant UPDATE/DELETE et protections contre TRUNCATE.

Ces triggers rendent les actions de clôture plus complexes qu'un simple DELETE/UPDATE. Les notifications ne doivent pas être déclenchées artificiellement par une procédure de fermeture sans règle explicite.

## Conséquences de conception

1. **Aucune nullification générique.** Les participants de meetings, requests, connection requests, memberships, contributions, audit et milestones sont NOT NULL.
2. **Aucune suppression Auth comme nettoyage.** Les CASCADE multi-participants peuvent supprimer l'objet complet ; RESTRICT/NO ACTION bloquent d'autres cas.
3. **Pas de transfert implicite de rôle.** Organisateur, invitant, contributeur, créateur, émetteur, acheteur ou vendeur ne sont pas interchangeables.
4. **Distinguer fermeture fonctionnelle et suppression de données.** Annuler une demande ouverte ou clôturer une mission est une opération métier qui peut déclencher des notifications et doit être décidée séparément.
5. **Ne pas manipuler les preuves financières.** Trades, ledger, deals et événements doivent suivre une politique de conservation validée.
6. **Le dry-run doit signaler les blocages.** Une seule référence non résolue doit maintenir la demande en revue ; pas de suppression Auth.
7. **Les lignes et états réels restent inconnus.** Cet audit ne permet pas de savoir si des comptes ont actuellement des demandes, réunions, deals ou transactions actives.

## Prochain test sûr

La prochaine étape technique doit être un harnais PostgreSQL jetable reproduisant exactement les colonnes NOT NULL, les FK CASCADE/RESTRICT/NO ACTION/SET NULL et les triggers pertinents. Les scénarios doivent utiliser des identités et lignes synthétiques, vérifier les effets sur le participant restant et ne jamais se connecter à Supabase hébergé. Pour les notifications, le test doit prouver qu'une action de fermeture ne déclenche pas d'effet externe non voulu.

## Limites et sûreté

- Le projet consulté est uniquement SOWIA TEST.
- Requêtes de catalogue uniquement ; aucun contenu métier consulté.
- Aucun compte fictif ou réel créé.
- Aucune DDL/DML, migration, suppression, modification de trigger, policy ou privilège.
- Production, Render, secrets, clés, certificats et paramètres sensibles non consultés.
- Branche `main`, import PDF et correctifs existants non modifiés.


## Exécution du harnais FK partagé — 2026-12-05

Le probe synthétique `tests/integration/shared_data_fk_behavior_probe.sql` a été ajouté au workflow PostgreSQL jetable. Le run GitHub Actions `47573234760` s'est terminé avec la conclusion `success`. Les étapes suivantes ont toutes réussi :

- 12 tests unitaires de la machine d'état de fermeture ;
- probe de cycle de vie PayPal et de contrainte historique ;
- 20 revendications concurrentes pour un même événement (un gagnant) ;
- harnais synthétique d'isolation RLS à deux comptes ;
- probe ACL du trigger ;
- probe FK des objets partagés ;
- reproduction du conflit FK SET NULL / trigger append-only ;
- probe de durcissement SECURITY DEFINER.

Le test FK partagé confirme les comportements SQL synthétiques attendus : une colonne participant NOT NULL refuse NULL ; une FK SET NULL sur un reviewer nullable préserve l'offre ; une référence NO ACTION bloque la suppression de l'invitant ; les FK CASCADE suppriment la ligne bilatérale entière. Ce dernier résultat confirme pourquoi l'orchestrateur de fermeture doit bloquer cette voie tant qu'une disposition métier sûre n'existe pas.

Run : https://github.com/1826Sow/Sowia/actions/runs/47573234760

**Limite :** succès du harnais synthétique, pas preuve d'un parcours complet via Supabase/PostgREST et pas validation des règles métier réelles. Aucun compte hébergé n'a été supprimé ni modifié.
