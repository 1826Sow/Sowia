# SOW IA — Inventaire technique des données et risques de suppression

Date de contrôle : 2026-12-08
Projet contrôlé : Supabase `Sowia` (projet principal, région eu-west-2)
Méthode : lecture seule via catalogue PostgreSQL, schéma, politiques RLS, migrations et code des Edge Functions.
Statut : inventaire initial ; à compléter par revue des fichiers applicatifs, Android, prestataires et tests. Les nouveaux contrôles de modération et signalements décrits ci-dessous sont sur la PR 582 en brouillon ; leur migration a été appliquée uniquement à SOWIA - TEST, pas à la production.

## 1. Périmètre observé

Le schéma `public` contient plusieurs dizaines de tables. Les familles identifiées sont :

- Compte et préférences : préférences utilisateur, droits/entitlements, abonnements, blocages d'abonnement.
- Assistant et mémoire : conversations, messages, mémoires, projets, agents, conversations/messages/mémoires d'agents, événements d'activité et de consommation.
- Usage et mesure : événements analytiques, compteurs d'utilisation.
- SOW IA GLOBAL : profils publics, demandes de connexion, messages privés, notifications, projets collaboratifs, membres, contributions, jalons, audits, plans d'action, observations, alertes, analyses, prévisions, décisions et apprentissage.
- Business Club : profils, demandes, réunions, notifications, opportunités et événements relationnels.
- Night Exchange / NEX : applications, événements, ordres, positions, portefeuilles, classes de parts, transactions exécutées, grand livre et revenus du marché.
- Paiement : transactions financières, abonnements, droits Premium, catalogue PayPal, blocages et événements webhook.

Ces familles peuvent contenir des données personnelles directes ou indirectes, des contenus rédigés par les utilisateurs, des données de tiers et des traces financières. La qualification juridique de chaque champ reste à faire.

## 2. Stockage de fichiers

Le catalogue Supabase expose un seul bucket applicatif :
- `sowia-files`
- privé (`public=false`)
- limite : 10 485 760 octets
- types autorisés : `application/pdf`

Conséquence : la procédure de suppression devra inventorier et supprimer les objets appartenant au compte avant de supprimer l'identité Auth. Il faut d'abord confirmer le format exact des chemins d'objet et les éventuelles références dans les tables. Ne pas modifier le bucket ni ses politiques pendant l'audit.

## 3. Relations SQL et blocages identifiés

De nombreuses tables utilisateur ont une clé étrangère vers `auth.users` avec `ON DELETE CASCADE`. Cela ne suffit pas à prouver que la suppression d'un compte est sûre : d'autres relations sont volontairement restrictives ou conservent une attribution d'acteur.

Relations non-cascade explicitement relevées :
- `sowia_nex_ledger.user_id` référence `auth.users` avec `ON DELETE RESTRICT`.
- `sowia_nex_trades.buyer_user_id`, `seller_user_id` et `sowia_nex_share_classes.issuer_user_id` référencent `auth.users` avec `ON DELETE RESTRICT`.
- Plusieurs relations du marché NEX empêchent la suppression de transactions, ordres, classes de parts et écritures comptables (`ON DELETE RESTRICT`).
- Les audits GLOBAL conservent des références d'acteurs/approbateurs sans action de suppression explicite.
- Des événements et objets collaboratifs peuvent être liés à plusieurs utilisateurs ; une suppression en cascade aveugle pourrait affecter les autres participants.

Décision de conception obligatoire : distinguer les données privées supprimables, les contenus partagés nécessitant une règle de traitement (retrait du contenu, anonymisation ou transfert de propriété lorsque légalement et fonctionnellement approprié), et les écritures financières/comptables devant potentiellement être conservées. Les règles exactes et durées doivent être validées juridiquement avant implémentation.

## 4. Politiques RLS

Le catalogue montre des politiques RLS sur les tables applicatives publiques recensées. Le nombre et la nature des politiques varient selon les tables. La présence d'une politique ne prouve pas à elle seule que l'isolation est correcte : chaque opération SELECT/INSERT/UPDATE/DELETE doit être testée avec au moins deux comptes fictifs, notamment pour les données partagées et les RPC.

Ne pas affaiblir ni désactiver RLS pour faciliter l'export ou la suppression. Toute opération privilégiée devra être limitée côté serveur à l'identité vérifiée et testée contre les accès inter-comptes.

## 5. Prestataires et flux confirmés par les Edge Functions examinées

### Assistant mobile et modération des réponses
La fonction `mobile-chat` :
- valide le jeton Supabase auprès de `/auth/v1/user` et dérive le `user_id` du compte vérifié ;
- lit les messages de la conversation et les mémoires du même utilisateur/espace ;
- transmet le message et le contexte pertinent à Groq si la clé Groq est configurée, sinon à OpenAI ;
- enregistre les messages utilisateur et assistant dans `sowia_messages` ;
- peut transmettre le message à un modèle pour extraire des mémoires durables non sensibles.

Conséquence : la politique doit décrire le traitement des messages et du contexte par le fournisseur IA réellement configuré, ses finalités et ses conditions de traitement. Les journaux du fournisseur, régions, durées et paramètres de conservation ne sont pas établis par cet examen du code.


### Signalements et contrôle de sécurité IA
La migration `sowia_ai_response_reports` ajoute une table de signalements contenant :
- identifiant du compte, espace de travail et identifiant de session ;
- motif du signalement, précision facultative et texte de la réponse signalée (jusqu'à 8 000 caractères) ;
- statut de traitement et date de création.

Un signalement peut être créé à la demande de l'utilisateur ou automatiquement lorsqu'une réponse mobile est bloquée par le contrôle indépendant. Le texte de la réponse candidate est transmis au même fournisseur IA qui l'a générée : Groq Safeguard lorsque Groq est utilisé, ou OpenAI Moderation lorsque OpenAI est utilisé. Le classifieur Groq reçoit aussi un extrait limité de la demande récente. Aucun historique complet ni mémoire n'est transmis spécifiquement au classifieur ; le texte n'est pas envoyé à un deuxième fournisseur uniquement pour la modération.

Les utilisateurs authentifiés peuvent déposer leurs propres signalements. Seuls les comptes dont le JWT porte un claim administrateur géré côté serveur peuvent lire la file et modifier le statut. Le texte signalé peut contenir des données personnelles ou sensibles. La durée de conservation et l'automatisation de purge ne sont pas encore définies ; ne pas annoncer une durée de suppression.

### Paiement
Les fonctions de paiement examinées communiquent avec PayPal et enregistrent dans Supabase des identifiants de commande/abonnement, états, montants, devises et dates. Les webhooks enregistrent également des identifiants et états d'événements. Les éléments financiers NEX sont distincts des abonnements Premium et doivent être inventoriés séparément.

Conséquence : ne pas effacer automatiquement les preuves de transaction ou données nécessaires à une obligation légale. Définir les règles de conservation et de minimisation avec un conseil compétent. Vérifier également l'annulation d'un abonnement PayPal avant ou pendant le parcours de fermeture du compte.

### Supabase
Supabase fournit Auth, Postgres, Storage et Edge Functions dans le projet contrôlé. Les données applicatives sont donc réparties entre base, stockage objet et système Auth. Le parcours de suppression doit couvrir ces trois zones.

## 6. Fonctions Edge actives recensées

- `super-endpoint` : code consulté ; traitement de webhooks d'abonnement PayPal.
- `paypal-one-time` : création/capture de paiement PayPal, vérification de session et mise à jour des droits.
- `mobile-chat` : conversation IA, lecture/écriture des messages et mémoire.
- `paypal-webhook` : webhook PayPal récurrent, selon l'inventaire des fonctions actives.
- `swift-processor` : autre code de traitement PayPal présent dans le projet ; relation exacte avec le déploiement actif à confirmer.
- `mobile-health` : vérifie que l'appelant possède une session valide ; ne renvoie pas de données de profil.

Les fonctions de paiement manipulent des secrets serveur ; ils ne doivent jamais être copiés dans le dépôt, l'application cliente ou les documents d'audit.

## 7. Conséquences pour le futur mécanisme de suppression

Ne pas créer une simple fonction qui exécute `DELETE FROM auth.users`. Le parcours doit :

1. Authentifier et revalider le demandeur.
2. Présenter un récapitulatif des données et proposer un export.
3. Déterminer les abonnements PayPal actifs et gérer leur annulation.
4. Identifier les objets privés du bucket `sowia-files` et les supprimer de manière contrôlée.
5. Supprimer les données privées par propriétaire, dans un ordre défini et transactionnel lorsque possible.
6. Traiter séparément les données collaboratives et les références partagées.
7. Préserver uniquement les données dont la conservation est légalement nécessaire, avec minimisation/anonymisation lorsque possible et durée documentée.
8. Supprimer l'identité Supabase Auth en dernier, après vérification que les relations restantes ne bloqueront pas ou ne causeront pas de perte indue.
9. Rendre l'opération idempotente, journaliser le minimum nécessaire et gérer les échecs/reprises sans laisser un compte dans un état incohérent.

## 8. Points non encore vérifiés

- Liste exhaustive des champs et données locales Android / navigateur.
- Politiques Storage exactes et format des chemins par utilisateur.
- Fonctions SQL/RPC et triggers qui écrivent dans des tables supplémentaires.
- Fournisseurs IA réellement configurés en production et leurs paramètres contractuels de conservation.
- Fournisseurs de recherche Web, e-mail, hébergement, métriques et éventuels SDK tiers réellement actifs.
- Durées de conservation, bases légales, sous-traitants, transferts internationaux et obligations comptables.
- Possibilité actuelle d'inscription publique autonome : le code applicatif et les règles Auth doivent être rapprochés de la configuration réelle.

## 9. Garde-fous maintenus

- Audit en lecture seule ; aucune requête de modification exécutée.
- Aucune migration appliquée.
- Aucun secret, clé, certificat ou paramètre de production lu/copier dans ce document.
- Aucun changement de bucket ou de politique RLS.
- Aucun changement de code applicatif, d'authentification ou d'import PDF.
- Aucun déploiement et aucune fusion dans `main`.

Ce document est un inventaire technique de travail, pas une politique de confidentialité destinée à publication et pas une certification de conformité.


## 10. Compléments issus de l'examen des triggers, RPC et Storage

### Storage
Les trois politiques observées sur `storage.objects` autorisent la lecture, l'insertion et la suppression uniquement dans le bucket `sowia-files`, avec un chemin commençant par l'UUID du compte. Les espaces autorisés sont `personal` et `professional`, ce dernier étant soumis à un contrôle d'accès. Le futur processus serveur devra respecter cette convention de chemin et vérifier les objets réels avant suppression.

### Suppressions ciblées déjà présentes
Deux fonctions SQL de suppression ont été repérées :
- `sowia_delete_my_conversation` : exige `auth.uid()`, vérifie l'espace de travail et supprime la conversation appartenant à l'utilisateur.
- `sowia_delete_my_agent_conversation` : exige `auth.uid()`, vérifie l'agent, l'espace et le propriétaire avant suppression.

Elles confirment l'existence de droits de suppression ciblés, mais ne constituent pas une suppression globale du compte.

### Données financières immuables
Des triggers renforcent explicitement l'immutabilité :
- `sowia_nex_ledger` et `sowia_nex_revenue_ledger` rejettent UPDATE et DELETE.
- `sowia_nex_trades` rejette UPDATE et DELETE.
- `sowia_financial_transactions` protège les écritures PayPal contre la suppression et la réaffectation de leur nature.

C'est une contrainte technique majeure : il ne faut ni désactiver ces triggers ni contourner les contraintes FK pour faciliter la fermeture d'un compte. Le traitement devra être conçu avec une stratégie de conservation légitime et de minimisation/anonymisation lorsque cela est autorisé, puis validé juridiquement.

### RPC privilégiées et déclencheurs
Le projet comprend des fonctions `SECURITY DEFINER` et des triggers pour les suppressions ciblées, la gouvernance, les notifications, les événements PayPal et les écritures financières. Toute nouvelle fonction privilégiée devra :
- dériver l'utilisateur de `auth.uid()` ou d'une session vérifiée côté serveur ;
- fixer un `search_path` sûr ;
- valider strictement les identifiants et les périmètres ;
- ne jamais accepter un `user_id` arbitraire fourni par le client comme preuve d'identité ;
- limiter les privilèges EXECUTE et être testée avec des comptes distincts.

## 11. Risques bloquants avant implémentation

1. **NEX / marché virtuel :** les écritures comptables et transactions sont protégées contre suppression et certaines clés étrangères utilisent RESTRICT. Un parcours de suppression ne peut pas être conçu comme une cascade générique.
2. **Données collaboratives :** messages, demandes, projets et contributions impliquent parfois plusieurs utilisateurs. Il faut définir ce qui est retiré, conservé ou anonymisé sans supprimer les données des autres participants.
3. **PayPal :** l'abonnement doit être annulé ou arrêté proprement, et les éléments de preuve de paiement traités selon les obligations applicables.
4. **Storage :** supprimer les fichiers du compte avant la suppression Auth, en vérifiant chaque chemin et les références.
5. **RPC et triggers :** les fonctions SECURITY DEFINER et triggers doivent être inclus dans la revue de sécurité ; les protections d'immutabilité doivent rester actives.

Aucune de ces protections ne doit être modifiée sans tests isolés et revue dédiée.
