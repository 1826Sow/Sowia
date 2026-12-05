# SOW IA — Tests du garde-fou de machine d'états de fermeture

Date : 2026-12-05
Branche : `feature/privacy-account-rights`
Statut : modèle pur et tests unitaires ajoutés ; exécution CI à confirmer.

## Fichiers

- `privacy_account_closure_state.py` : table des transitions et contrôles de garde.
- `tests/test_privacy_account_closure_state.py` : tests unitaires du modèle.

## Propriétés contrôlées

- Les transitions non autorisées sont rejetées.
- Les états terminaux ne peuvent pas être réouverts.
- Une reprise après échec doit revenir vers une phase de traitement, pas sauter directement à la réussite.
- Le passage à `auth_deletion_pending` exige huit indicateurs explicitement égaux à `True` : données privées, Storage, sessions, abonnements, données partagées, clés étrangères, décisions de conservation et actions externes.
- `completed` exige la confirmation explicite qu'aucune donnée ne reste conservée.
- `completed_with_retention` exige une confirmation explicite de la conservation.

## Limites

Ce modèle ne fait que valider une transition en mémoire. Il ne prouve pas qu'une vérification réelle a été effectuée et ne doit pas être utilisé comme autorisation suffisante pour supprimer Auth. Les indicateurs devront être alimentés par des contrôles serveur fiables, puis audités indépendamment.

Aucune base de données, API, fonction Auth, Storage, PayPal, fichier utilisateur ou ressource réseau n'est appelée. Aucune suppression n'est possible depuis ce module.

## Exécution

Commande prévue : `pytest -q tests/test_privacy_account_closure_state.py`.

Résultat : à renseigner après exécution réelle. Aucun résultat n'est présumé.
