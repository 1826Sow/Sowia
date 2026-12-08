# SOW IA — traitement des signalements de réponses IA

## Statut et périmètre

La migration `20261208000100_sowia_ai_response_reports.sql` crée la table `public.sowia_ai_response_reports`.

- Les utilisateurs authentifiés peuvent uniquement déposer un signalement pour leur propre compte.
- Les utilisateurs ordinaires ne peuvent ni lire les signalements ni modifier leur statut.
- La table contient le texte signalé (jusqu'à 8 000 caractères) et peut donc contenir des données personnelles ou sensibles copiées dans une réponse.
- Le dépôt de code n'installe pas à lui seul une équipe de modération, une astreinte ou une notification. Tant qu'un responsable n'a pas été désigné et que cette procédure n'est pas activée, ne pas annoncer un délai de traitement garanti.

## Procédure opérateur (console Supabase)

À exécuter uniquement dans le projet Supabase concerné, par un opérateur explicitement autorisé, depuis Supabase Dashboard → SQL Editor. Ne jamais exposer la clé `service_role` dans Android, le navigateur, Streamlit ou GitHub.

### 1. Consulter les signalements en attente

```sql
select id, created_at, user_id, workspace_id, session_id, reason, details, reported_content, status
from public.sowia_ai_response_reports
where status = 'pending'
order by created_at asc
limit 100;
```

Le résultat est confidentiel. Ne pas le copier dans des tickets publics, des journaux CI ou des conversations non autorisées.

### 2. Prendre en charge un signalement

Remplacer `123` par l'identifiant exact vérifié :

```sql
update public.sowia_ai_response_reports
set status = 'reviewing'
where id = 123 and status = 'pending';
```

### 3. Clôturer après examen

Choisir `resolved` si une action corrective a été prise, ou `dismissed` si le signalement n'est pas retenu :

```sql
update public.sowia_ai_response_reports
set status = 'resolved'
where id = 123 and status = 'reviewing';
```

Ne pas clôturer un signalement sans l'avoir examiné. Documenter séparément toute action corrective sans recopier inutilement le contenu sensible.

## Contrôles avant ouverture au public

- [ ] Désigner les personnes autorisées à examiner les signalements.
- [ ] Définir les horaires et le délai cible de traitement, puis publier uniquement un engagement réellement tenu.
- [ ] Tester le dépôt depuis un compte utilisateur de test dans `SOWIA - TEST`.
- [ ] Vérifier qu'un autre compte ne peut pas lire, modifier ou supprimer les signalements.
- [ ] Tester la procédure opérateur sur des données fictives dans `SOWIA - TEST`.
- [ ] Définir une durée de conservation et un processus de purge approuvés avant d'activer le flux en production.
- [ ] Vérifier séparément la modération côté fournisseur IA. Les instructions système ne constituent pas un filtre indépendant et ne garantissent pas le blocage de toutes les sorties dangereuses.

## Limites actuelles

Cette procédure est manuelle. Aucun tableau de bord de modération, système de notification, SLA, purge automatique ou filtre indépendant côté fournisseur n'est inclus dans cette PR. Ne pas présenter ces fonctions comme disponibles tant qu'elles n'ont pas été développées et testées.
