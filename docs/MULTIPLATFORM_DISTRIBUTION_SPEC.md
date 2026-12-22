# SOW IA — spécification de distribution multiplateforme

## Décision de préservation
Cette évolution est additive. L'application Android existante (identifiant `com.sowkeys.sowia`, signature et fiche Google Play) ne doit être ni supprimée, ni remplacée, ni renommée. L'application web Streamlit reste le socle fonctionnel de référence. Supabase Auth, les données par compte, les politiques RLS et le stockage privé restent les services communs.

## Cibles
| Cible | Livrable attendu | Statut initial |
|---|---|---|
| Android téléphone | Application Android existante | À préserver ; aucune modification de signature |
| Tablettes Android | Interface web adaptée et application Android compatible grand écran | À tester |
| Windows | Installateur téléchargeable | À construire |
| macOS | Paquet installable | À construire |
| Linux | Paquet installable | À construire |
| iPadOS | Web responsive/installable si compatible ; application native si nécessaire | À évaluer |
| Navigateur | Accès HTTPS à l'application web | Déjà présent |

## Architecture
- Un produit, un compte, un ensemble de données ; pas de duplication des historiques.
- L'URL web publique existante reste l'entrée de référence.
- Toute enveloppe desktop/native doit gérer OAuth/PKCE, les redirections, les liens externes et la session sans exposer de clé fournisseur, de clé Supabase service_role ou de secret.
- Ne pas supposer que le site Streamlit est déjà une PWA : vérifier manifeste, service worker, installation, cache, mises à jour et comportement hors ligne avant de l'annoncer.
- Ne pas enfermer le flux OAuth dans une fenêtre embarquée non validée. Un simple WebView/Electron autour du site n'est pas accepté comme livrable tant que connexion GitHub/Supabase et sélection/téléchargement de fichiers ne passent pas.
- Les PDF importés, exports, bibliothèque, historique, mémoire et déconnexion doivent fonctionner sur chaque cible.

## Sécurité et coûts
- Priorité aux solutions gratuites et aux artefacts construits par CI.
- Aucun nouvel abonnement, certificat payant, compte développeur payant ou service payant sans accord explicite.
- Ne jamais modifier les secrets de production, le certificat Android permanent, l'identifiant d'application ou les paramètres OAuth en place sans plan de migration et autorisation.
- Les applications clientes n'embarquent que les paramètres publics nécessaires ; RLS demeure la frontière d'accès aux données.
- Les artefacts de test ne sont pas des versions de production.

## Critères d'acceptation obligatoires
1. Android actuel toujours installable et sa signature inchangée.
2. Connexion, rappel OAuth, reprise de session et déconnexion testés.
3. Import PDF, téléchargement et export testés.
4. Historique, mémoire et espaces de travail isolés entre comptes.
5. Tests sur différentes tailles d'écran, clavier/souris et tactile.
6. Builds CI reproductibles pour chaque OS annoncé ; empreintes SHA-256 publiées.
7. Procédure de mise à jour et retour arrière documentée.
8. Aucun secret présent dans les artefacts ou journaux.
9. Publication annoncée seulement après validation réelle de chaque paquet.

## État
Cette branche établit le périmètre et les critères de livraison. Elle ne contient pas encore d'installateurs et ne déclare aucune nouvelle plateforme disponible. L'application Android existante et le site web restent inchangés.
