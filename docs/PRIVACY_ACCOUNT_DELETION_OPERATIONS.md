# SOW IA — Procédure interne de traitement des demandes de suppression

Date : 7 décembre 2026  
Statut : procédure opératoire provisoire ; traitement manuel obligatoire tant que l'orchestrateur automatisé n'est pas développé et audité.

## Canaux de demande

- Dans l'application : Paramètres → « Demander la suppression de mon compte par e-mail ».
- Hors application : page publique `/delete-account.html`, qui ouvre un e-mail vers `sowkeys7@gmail.com`.
- Contact confidentialité : `sowkeys7@gmail.com`.

Le bouton et la page publique transmettent une demande. Ils ne suppriment pas automatiquement le compte et ne doivent jamais être présentés comme une suppression instantanée.

## Traitement d'une demande

1. **Accuser réception** sans confirmer à un tiers si une adresse possède un compte.
2. **Vérifier le contrôle du compte** : privilégier un message reçu depuis l'adresse e-mail déjà associée au compte ou une procédure de vérification indépendante. Ne jamais demander le mot de passe, un code MFA, un access token, un refresh token ou une clé API.
3. **Identifier le compte** uniquement après vérification. Si la personne n'a plus accès à l'adresse, définir une vérification alternative proportionnée et ne pas divulguer d'informations avant validation.
4. **Préparer un inventaire en lecture seule** des données associées, des PDF privés, des sessions, des abonnements, des données collaboratives et des références financières.
5. **Évaluer les catégories** :
   - données privées pouvant être effacées ;
   - contenus partagés nécessitant une décision distincte afin de ne pas supprimer les données d'autres personnes ;
   - écritures et preuves financières ou de sécurité pouvant être soumises à une obligation de conservation ;
   - copies détenues par les prestataires, pour lesquelles ne promettre une suppression distante que si un mécanisme est effectivement disponible.
6. **Ne pas exécuter de suppression Auth générique**. Les audits ont relevé des FK, des cascades multi-utilisateurs, des références RESTRICT/NO ACTION et un conflit avec un événement immuable.
7. **Escalader en revue manuelle** toute incertitude sur une FK, un objet partagé, un abonnement, une écriture financière, une obligation de conservation ou un fournisseur externe.
8. **Exécuter uniquement les opérations approuvées**, avec une liste d'autorisation par table/objet et contrôle de propriété. Ne jamais désactiver RLS, triggers, contraintes ou contrôles de privilèges pour forcer la suppression.
9. **Vérifier le résultat** et conserver seulement une trace minimale de la demande, des décisions, des étapes et du résultat, avec une durée de conservation définie et validée.
10. **Confirmer par écrit** les catégories supprimées et celles conservées, les motifs et la durée prévue lorsque celle-ci est connue et validée.

## Données à ne jamais demander par e-mail

- mot de passe ou code de connexion ;
- jeton de session, access token ou refresh token ;
- clé API, secret Supabase ou identifiant de service ;
- PDF privé ou contenu de conversation ;
- pièce d'identité non nécessaire ou non sollicitée par un canal sécurisé.

## Limites actuelles

- Aucun endpoint public de suppression ni orchestrateur backend n'est déployé.
- Aucun effacement Auth ou SQL n'est déclenché par le lien e-mail.
- Les durées de conservation et les exceptions doivent être validées juridiquement/comptablement.
- L'export personnel existant est partiel ; ne pas le présenter comme exhaustif.
- Les actions de suppression de compte doivent rester bloquées tant que les audits FK, Storage, données partagées, sessions, abonnements et données financières ne sont pas clos.

## Critères pour remplacer la procédure manuelle

Un flux automatisé ne pourra être activé qu'après :
- un endpoint serveur authentifié et un canal externe vérifié contre l'énumération de comptes ;
- un inventaire exhaustif et une matrice de disposition approuvée ;
- un traitement des FK et objets partagés prouvé sur environnement de test ;
- un mécanisme d'annulation/état PayPal vérifié ;
- des tests d'isolation entre deux comptes fictifs, d'idempotence, de reprise et de sécurité ;
- une validation des durées et exceptions de conservation ;
- des tests de non-régression de connexion, session, PDF, mémoire, recherche et documents.

Aucune clé `service_role` ne doit être intégrée à Android, au navigateur ou au dépôt. Aucune migration destructive ne doit être appliquée à la base de production dans le cadre de cette procédure.
