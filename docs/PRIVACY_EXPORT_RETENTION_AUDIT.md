# SOW IA — Audit export, conservation et fournisseurs

Date : 2026-12-05
Branche : `feature/privacy-account-rights`
Périmètre : lecture seule du code d'export, droits des agents, recherche Web et migrations financières. Aucun secret ni donnée réelle consulté.

## 1. Export personnel : couverture actuellement démontrée

Le module `personal_data_export.py` produit un JSON authentifié et limité au propriétaire connecté. Il filtre les tables par `user_id`, limite les données au workspace personnel ou professionnel, pagine les tables par 500 lignes et inclut les PDF privés.

Tables incluses explicitement dans la liste d'autorisation :
- conversations et messages ;
- mémoires ;
- projets ;
- agents, mémoires d'agents, conversations et messages d'agents ;
- growth leads ;
- préférences de langue.

Les PDF sont inclus en base64, dans la limite de 10 Mo par fichier et 50 Mo au total. Si la liste de fichiers atteint 1 000 objets ou si le volume dépasse 50 Mo, l'export échoue plutôt que de présenter un export incomplet.

## 2. Lacunes de couverture à résoudre avant de déclarer l'export complet

L'export n'inclut pas actuellement, dans sa liste explicite :
- profil de compte et paramètres autres que la préférence de langue ;
- demandes de connexion, messages privés, notifications et activités GLOBAL ;
- données Business Club et collaborations ;
- données Night Exchange (applications, propositions, ordres, positions, portefeuilles et autres données de marché) ;
- historique des paiements, abonnements et droits associés ;
- journaux d'utilisation, événements, analyses et données de sécurité ;
- autres éventuelles tables personnelles découvertes dans l'inventaire Supabase.

Les exclusions déclarées par le code sont les mots de passe et jetons d'authentification, clés et secrets, identifiants/charges utiles de paiement, et données de tiers non contrôlées par SOW IA. Les données de paiement ne doivent pas être simplement ignorées dans la conception : l'export doit distinguer les informations personnelles accessibles à l'utilisateur des secrets de paiement et des pièces comptables qui peuvent devoir être conservées.

**Conclusion :** l'export actuel est un export ciblé utile, mais il ne satisfait pas encore le critère d'export intégral de toutes les données personnelles du compte.

## 3. Recherche Web et destinataires externes

Le code `websearch.py` utilise :
- Tavily lorsque `TAVILY_API_KEY` est configurée ;
- sinon le paquet `ddgs`, qui interroge des moteurs publics.

La requête de recherche est transmise au fournisseur sélectionné. Les résultats sont normalisés et limités en nombre, longueur et format d'URL. Le code n'enregistre pas lui-même les requêtes dans ce module. Les journaux éventuels de l'hébergeur ou du fournisseur ne sont pas établis par cette lecture de code.

Le module de recherche ne permet pas de confirmer la région de traitement, la durée de conservation côté fournisseur, ni les conditions contractuelles effectives. Ces éléments doivent être confirmés dans les comptes et contrats du déploiement.

L'Assistant utilise des fournisseurs IA identifiés dans l'audit précédent (Groq ou OpenAI selon configuration). Il faut documenter le type de contenu transmis et vérifier séparément les paramètres de conservation/entraînement applicables à chaque compte fournisseur. Ne jamais supposer que la présence d'une intégration indique qu'elle est active.

## 4. Conservation : ce que le dépôt ne permet pas encore de fixer

La lecture effectuée ne permet pas d'établir des durées de conservation approuvées pour :
- conversations, messages et mémoires ;
- fichiers PDF et copies temporaires ;
- journaux techniques et de sécurité ;
- événements d'utilisation et analytics ;
- sessions et vérificateurs PKCE ;
- événements de paiement, remboursements et abonnements ;
- données de collaboration impliquant plusieurs utilisateurs.

Aucune durée ne doit être inventée dans la politique de confidentialité. Il faut définir une matrice de conservation, propriétaire par catégorie, déclencheur de purge, exceptions légales, et preuve de suppression. Les durées comptables et de paiement doivent être validées par un professionnel compétent avant adoption.

## 5. Point technique à traiter avec prudence : registre financier

La migration `20261110000100_sowia_financial_ledger.sql` crée `sowia_financial_transactions.user_id` avec une référence à `auth.users(id) ON DELETE CASCADE`, tandis que l'inventaire a relevé un déclencheur protégeant les écritures financières contre certaines modifications/suppressions.

Ces éléments doivent être réconciliés sur le schéma effectivement déployé avant toute procédure de fermeture de compte. Ne pas déduire qu'une suppression Auth déclenchera une suppression réussie de la ligne financière : le déclencheur, les autres FK, les fonctions et la configuration en production peuvent modifier le résultat. Ne pas désactiver les protections d'immutabilité.

Le principe de conception recommandé est de préserver les pièces strictement nécessaires à une obligation légale, de minimiser/anonymiser les autres identifiants lorsque cela est licite et techniquement cohérent, et de rendre transparentes ces exceptions à l'utilisateur. Cela exige validation juridique/comptable.

## 6. Décisions d'architecture avant développement

1. Construire une matrice exhaustive table → données personnelles → propriétaire → workspace → export → suppression/anonymisation → exception de conservation.
2. Distinguer les données strictement personnelles, les contenus partagés et les enregistrements financiers immuables.
3. Définir les durées à partir des finalités et obligations applicables, et non de valeurs arbitraires.
4. Ajouter des tests d'export avec au moins deux utilisateurs fictifs, pour prouver qu'aucune donnée d'un autre compte ne fuit.
5. Tester les exports volumineux et l'intégrité des PDF, sans changer le mécanisme d'import existant.
6. Concevoir une fermeture de compte idempotente, avec réauthentification, export préalable, traitement des abonnements, suppression des objets privés, traitement des contenus partagés, conservation minimale justifiée, puis suppression Auth en dernier.
7. Purger/invalider les sessions côté serveur et effacer les jetons, préférences et cookies WebView du terminal après confirmation de la fermeture.
8. Publier la politique de confidentialité seulement après validation des prestataires actifs, finalités, bases légales, transferts, durées et contacts.

## 7. Garde-fous et état

- Audit en lecture seule.
- Aucun secret consulté.
- Aucun compte réel interrogé.
- Aucun schéma Supabase modifié.
- Aucun code applicatif modifié.
- Aucun déploiement ou merge.
- Branche `main` inchangée.
- Correctif PDF et paramètres Render préservés.

Ce document est un relevé technique du dépôt, pas une détermination juridique des durées de conservation ou des obligations comptables.
