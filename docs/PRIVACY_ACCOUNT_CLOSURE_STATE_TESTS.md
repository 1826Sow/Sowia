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

Résultat vérifié le 2026-12-05 :
- Workflow GitHub Actions : [47572526790](https://github.com/1826Sow/Sowia/actions/runs/47572526790) — `completed / success`.
- Pytest : `12 passed in 0.03s`.
- Les étapes SQL déjà présentes dans le même workflow ont également réussi : cycle de vie PayPal synthétique, 20 revendications concurrentes (1 gagnante / 19 rejetées), isolation RLS A/B synthétique, ACL de fonction trigger, conflit FK SET NULL sur événement immuable et durcissement SECURITY DEFINER.

Le premier lancement du workflow (run 47572328740) a échoué parce que la commande pytest était placée avant le checkout Git : le fichier de test n'était donc pas présent sur le runner. L'ordre des étapes a été corrigé dans le commit `5e162b9d82fc0a341eb5ba6753bca2fd2b811f2a`, puis le run 47572526790 a passé toutes les étapes. Aucun code applicatif n'a été exécuté contre Supabase hébergé.
