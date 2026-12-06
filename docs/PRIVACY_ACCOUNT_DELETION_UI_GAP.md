# SOW IA — État du parcours de suppression de compte côté interface

Date : 2026-12-05  
Branche : `feature/privacy-account-rights`

## Vérifications ciblées

### Interface Streamlit — Paramètres

Dans `app.py`, la section `page == "Paramètres"` présente :
- le téléchargement de l'export JSON des données actuellement prises en charge ;
- les préférences d'accessibilité.

Aucun bouton, formulaire ou lien de demande de fermeture de compte n'a été identifié dans cette section. La copie de l'export a été corrigée séparément pour indiquer clairement que la couverture n'est pas encore exhaustive.

### Client Android

Dans `android/app/src/main/java/com/sowkeys/sowia/SupabaseAuthClient.kt`, la revue ciblée identifie :
- une méthode de déconnexion via `/auth/v1/logout` ;
- une méthode de suppression de note mémoire ;
- aucun appel de suppression de l'utilisateur Auth ni de demande de fermeture de compte dans ce fichier.

### Edge Functions du dépôt

L'arborescence actuelle expose les fonctions `mobile-chat`, `mobile-health`, `paypal-one-time` et `paypal-webhook`. Aucune fonction dédiée à la demande ou à l'orchestration de fermeture de compte n'a été identifiée dans cette arborescence.

## Conclusion opérationnelle

Le dépôt ne montre pas encore de parcours complet de demande de suppression de compte accessible à l'utilisateur. La déconnexion et la suppression ponctuelle d'une note ne constituent pas une suppression de compte.

Il manque au minimum :
1. une page publique accessible sans connexion pour déposer une demande, sans révéler si une adresse e-mail correspond à un compte ;
2. une vérification de propriété du compte par un canal contrôlé ;
3. une interface authentifiée de réauthentification et d'export préalable ;
4. un dossier de fermeture idempotent et suivi côté serveur ;
5. l'orchestrateur qui bloque les objets partagés, les contraintes FK et les écritures financières à conserver ;
6. la suppression de l'identité Auth en dernière étape, après vérification des prérequis ;
7. une confirmation de fin ou de conservation résiduelle compréhensible.

## Décision de sécurité

Ne pas ajouter un bouton qui appelle directement `auth.admin.deleteUser`, ne pas supprimer un compte depuis le client Android et ne pas traiter la déconnexion comme une suppression. Le service privilégié devra rester côté serveur, avec identité vérifiée, liste d'actions autorisées, journal minimal et tests à deux comptes.

Aucun code de suppression n'a été ajouté. Aucun compte, aucune session, aucune donnée Supabase et aucun fichier n'a été supprimé ou modifié. Cette revue est limitée aux fichiers cités et à l'arborescence GitHub ; elle ne prétend pas prouver l'absence de mécanisme hors dépôt.
