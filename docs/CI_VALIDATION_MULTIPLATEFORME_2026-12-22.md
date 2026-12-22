# SOW IA — relevé CI multiplateforme (22 décembre 2026)

Ce relevé concerne la branche de préparation `feature/multiplatform-distribution-foundation-2026-12-22` et la PR #584. Il ne valide pas la production ni des appareils physiques.

## Résultats confirmés

| Contrôle | Exécution | Résultat |
|---|---:|---|
| Navigateur Chromium sur préproduction Render | 51016679782 | Réussi |
| Responsive Chromium aux largeurs 390, 768, 1024 et 1366 px | 51015747496 | Réussi |
| Langues (français, anglais, espagnol, chinois, allemand, arabe) | 51015747496 et 51016154837 | 6/6 réussies |
| Détection des champs e-mail/mot de passe, bouton VALIDER et récupération | 51015747496 | Réussi ; aucun identifiant soumis |
| Harnais PostgreSQL synthétique RLS à deux comptes | 51016685905 | Réussi |
| Tests Python | 51016679781 | Tests réussis (détail de comptage du run précédent : 1 642 réussis, 4 ignorés) |
| Compilation Python | 51016679781 | Réussie |
| Audit dépendances / verrou / seuil Pillow | 51016679781 | Échec bloquant |
| Tests Supabase réels avec comptes | PR #584 | Ignorés par conception sur les PR |

Le run navigateur 51016679782 a terminé avec succès : aucune erreur de navigation, console, requête échouée ou réponse HTTP 4xx/5xx n'a été relevée. Il vérifie l'interface et les contrôles visibles ; il ne soumet pas d'identifiants et ne prouve donc pas une authentification de bout en bout.

Le run responsive 51015747496 a vérifié que la largeur du document et du body correspond à chaque viewport et que le conteneur Streamlit est visible. Cela ne vaut pas test sur téléphone, tablette ou ordinateur physique.

## Pourquoi le job qualité échoue

Le dépôt verrouille actuellement `pillow==13.0.0`. L'avis officiel GitHub GHSA-rr9w-vmjp-9cg9 indique que les versions <=13.0.0 sont affectées et nomme 13.1.0 comme version corrigée. Le ticket de version amont planifie la sortie Pillow 13.1.0 au 2 janvier 2027 ; PyPI ne propose encore que 13.0.0 lors de ce relevé.

Le contrôle indépendant de CI constate explicitement :
- version verrouillée : 13.0.0 ;
- plancher direct >=13.1.0 : non satisfait ;
- audits pip-audit : échec ;
- compilation et 1 642 tests : réussis ;
- contrôle final : échec volontaire et bloquant.

Les étapes d'audit sont configurées pour ne pas interrompre prématurément le job : cela permet aux tests de s'exécuter, mais ne transforme pas les contrôles de sécurité en succès. Le contrôle final examine leurs résultats et maintient l'échec du job.

Ne pas contourner l'alerte, ne pas inventer une version, ne pas installer une préversion non vérifiée. Après publication officielle de Pillow 13.1.0 sur PyPI, mettre à jour `requirements.txt` et `requirements.lock`, puis relancer l'audit, la compilation et les tests.

Sources :
- Avis officiel Pillow : https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9
- Calendrier de version 13.1.0 : https://github.com/python-pillow/Pillow/issues/10276
- Publication PyPI : https://pypi.org/project/pillow/

## État de la livraison

- Render Free de préproduction : LIVE à Francfort, autoDeploy désactivé.
- Le navigateur et le responsive Chromium sont validés sur les exécutions indiquées.
- Les tests RLS synthétiques et les tests Python passent.
- Le contrôle de dépendance reste bloquant.
- OAuth réel multi-client et flux PDF réel sur appareils restent à valider.
- Aucun installateur Windows, macOS ou Linux n'a été produit.
- PWA/iPadOS installable non confirmée.
- Android `com.sowkeys.sowia`, sa signature et sa production restent inchangés.
- PR #584 toujours en brouillon, ouverte et non fusionnée.

## Étapes suivantes

1. Attendre la publication stable de Pillow 13.1.0 et mettre à jour les deux fichiers de dépendances.
2. Valider sur des comptes de test les parcours OAuth/PKCE, e-mail, callback, rafraîchissement et déconnexion.
3. Valider import, téléchargement et export PDF sur navigateur desktop et Android.
4. Confirmer l'accès partagé aux conversations, mémoire, projets et documents via Supabase.
5. Évaluer PWA/iPadOS et construire les paquets desktop seulement après validation des contrats d'identité et de fichiers.

## Vérification de préproduction après déploiement

Le déploiement Render `dep-dcl3pkvlk1mc73f3te6g` du commit `9784fb65178ac596e043c584d2751068f77729e8` est terminé avec le statut `live` le 22 décembre 2026 à 09:03:50 UTC. Le service `sowia-multiplatform-3pgv` reste sur l'offre Free à Francfort, avec le déploiement automatique désactivé.

Contrôles HTTP effectués après ce déploiement :
- `https://sowia-multiplatform-3pgv.onrender.com/` répond et sert l'enveloppe HTML Streamlit ; le contenu applicatif est rendu par JavaScript dans un navigateur.
- `https://sowia-multiplatform-3pgv.onrender.com/_stcore/health` répond `ok`.
- Les journaux du nouveau processus confirment le démarrage du serveur Streamlit et l'état Render `Your service is live`.

Ces contrôles ne valident pas à eux seuls une connexion réelle ni un import/export PDF. Le navigateur CI n'a pas soumis d'identifiants.
