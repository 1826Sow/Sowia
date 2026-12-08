# SOW IA — traitement des signalements de réponses IA

## Statut et périmètre

La migration `20261208105825_sowia_ai_response_reports.sql` crée la table `public.sowia_ai_response_reports`.

- Les utilisateurs authentifiés peuvent uniquement déposer un signalement pour leur propre compte.
- Les utilisateurs ordinaires ne peuvent ni lire les signalements ni modifier leur statut.
- La table contient le texte signalé (jusqu'à 8 000 caractères) et peut donc contenir des données personnelles ou sensibles copiées dans une réponse.
- Le centre SOWIA GLOBAL ADMIN & MODERATION comporte désormais un onglet « Signalements IA ». Il est visible uniquement aux comptes dont le JWT Supabase contient `app_metadata.sowia_admin = true` ou `app_metadata.role = admin`. Les politiques RLS appliquent le même contrôle côté base.
- Les sorties IA bloquées automatiquement sont enregistrées comme signalements `unsafe_content` pour examen. Le texte conservé peut être sensible ; seuls les administrateurs autorisés peuvent le consulter.
- Le dépôt de code ne crée pas une équipe humaine, une astreinte ou une notification. Un administrateur doit consulter régulièrement la file. Ne pas annoncer un délai de traitement garanti avant qu'un responsable et une cadence aient été décidés.

## Activation du compte administrateur

Réutiliser le compte qui possède déjà l'accès à « SOWIA GLOBAL ADMIN & MODERATION ». La page et les nouvelles politiques de la file IA reconnaissent les mêmes claims administrateur.

Si le compte propriétaire n'a pas encore le claim, un propriétaire du projet doit ouvrir Supabase Dashboard → Authentication → Users, sélectionner le compte concerné, puis ajouter `"sowia_admin": true` dans **Raw App Meta Data**, en conservant les autres champs existants. Ne jamais placer ce rôle dans User Metadata, car l'utilisateur pourrait le modifier lui-même. Après modification, renouveler la session pour obtenir un JWT actualisé.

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

## Modération indépendante des sorties IA

- Le chemin Android/Edge Function et le chemin Streamlit contrôlent la réponse générée avant de l'enregistrer ou de l'afficher.
- Le contrôle utilise uniquement l'endpoint OpenAI Moderation `omni-moderation-latest`, gratuit et sans consommation du quota mensuel de l'API. Il réutilise la clé `OPENAI_API_KEY` déjà prévue dans la configuration ; aucun modèle Groq payant n'est appelé pour la modération. Un préfiltre local bloque les formulations explicites à haut risque évoquant du CSAM avant tout envoi à l'API ; le contenu brut de ces cas est masqué dans la file de revue, y compris lorsqu'un utilisateur dépose lui-même un signalement. Une décision positive du classificateur `sexual/minors` bloque la réponse, même si elle contient des mots de prévention, d'éducation ou de droit : ces mots ne constituent pas une preuve suffisante de contexte sûr.
- La réponse candidate (jusqu'à 3 500 caractères) est envoyée à OpenAI pour contrôle, y compris lorsqu'elle a été générée par Groq. L'historique complet, les mémoires et la demande utilisateur ne sont pas envoyés par cette étape de modération. Ce transfert supplémentaire vers OpenAI doit être indiqué dans la politique de confidentialité et évalué pour la déclaration Data Safety.
- Si la clé OpenAI est absente, si l'endpoint est indisponible ou si la décision est invalide, le système échoue en mode fermé : la réponse candidate n'est pas affichée.
- La consigne système évite aussi les grossièretés sexuelles gratuites et les insultes sexuelles. Le classifieur OpenAI distingue toutefois les contenus sexuels destinés à exciter des contenus d'éducation sexuelle et de bien-être ; il ne remplace pas le questionnaire IARC et ne garantit pas l'absence de tout juron. Aucun basculement vers un modèle de modération payant n'est prévu.
- Le classifieur est un filtre indépendant, pas une garantie absolue. Il doit être testé par red-team et surveillé contre les faux positifs/négatifs.

## Conséquence pour Google Play Data Safety

La documentation Google Play classe les messages instantanés et le contenu de chat dans **Messages → Other in-app messages**. SOW IA conserve déjà l'historique de chat et la nouvelle table de signalements peut conserver une copie d'une réponse. La catégorie Messages ne doit donc pas rester déclarée comme non collectée si cette fonctionnalité est incluse dans l'APK publié.

- Déclarer la collecte des messages/chat lorsque la version publiée conserve ces contenus dans Supabase.
- Les identifiants de compte associés aux conversations et signalements relèvent aussi de la catégorie Personal info → User IDs si ces identifiants sont collectés.
- Décrire le traitement par le fournisseur IA effectivement utilisé et vérifier la qualification « partage » selon les définitions Google et les contrats du fournisseur ; ne pas supposer qu'un transfert à un prestataire est automatiquement exempt.
- La réponse candidate est transmise à OpenAI pour modération même si elle a été générée par Groq. Cette transmission supplémentaire doit être divulguée et évaluée comme traitement par un autre fournisseur.
- La durée de conservation des signalements n'étant pas définie, ne pas annoncer une suppression automatique ni une durée précise.

Référence officielle : https://support.google.com/googleplay/android-developer/answer/10787469

## Contrôles avant ouverture au public

- [ ] Désigner les personnes autorisées à examiner les signalements.
- [ ] Définir les horaires et le délai cible de traitement, puis publier uniquement un engagement réellement tenu.
- [ ] Tester le dépôt depuis un compte utilisateur de test dans `SOWIA - TEST`.
- [ ] Vérifier qu'un autre compte ne peut pas lire, modifier ou supprimer les signalements.
- [ ] Tester la procédure opérateur sur des données fictives dans `SOWIA - TEST`.
- [ ] Définir une durée de conservation et un processus de purge approuvés avant d'activer le flux en production.
- [ ] Vérifier que le secret `OPENAI_API_KEY` est présent dans l'environnement Supabase Edge Functions ; la variable Render ne configure pas automatiquement Supabase. Si elle manque, le parcours mobile bloque volontairement les réponses non contrôlées.
- [ ] Vérifier le classifieur avec un jeu de tests multilingue et des scénarios adversariaux ; contrôler aussi les faux positifs sur les demandes éducatives, médicales, historiques et de prévention.
- [ ] Confirmer que le compte administrateur voit l'onglet « Signalements IA » et peut passer un signalement fictif de pending à reviewing puis resolved dans SOWIA - TEST.
- [ ] Définir une cadence de revue humaine et une durée de conservation avant ouverture publique.

## Limites actuelles

Le tableau de bord de revue IA et le filtre indépendant de sortie sont inclus dans cette PR. La revue humaine reste manuelle ; aucun système de notification, SLA ou purge automatique n'est inclus. Ne pas présenter ces fonctions comme disponibles tant qu'elles n'ont pas été développées et testées.
