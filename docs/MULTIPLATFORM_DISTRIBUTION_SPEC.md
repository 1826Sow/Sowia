# SOW IA — spécification de distribution multiplateforme

## Décision de préservation
Cette évolution est additive. L'application Android existante (identifiant `com.sowkeys.sowia`, signature et fiche Google Play) ne doit être ni supprimée, ni remplacée, ni renommée. L'application web Streamlit reste le socle fonctionnel de référence. Supabase Auth, les données par compte, les politiques RLS et le stockage privé restent les services communs.

## Cibles
| Cible | Livrable attendu | Statut initial |
|---|---|---|
| Android téléphone | Application Android existante + lanceur PWA | Application existante préservée ; PWA installable à tester en préproduction |
| Tablettes Android | Application web responsive / PWA | PWA installable ; validation ergonomique sur appareil réel à terminer |
| Windows | PWA installable via Chrome/Edge ; installateur natif en option ultérieure | PWA préparée ; pas de MSI/EXE natif |
| macOS | PWA installable via navigateur compatible ; paquet natif en option ultérieure | PWA préparée ; pas de DMG/PKG natif |
| Linux | PWA installable via navigateur compatible ; paquet natif en option ultérieure | PWA préparée ; pas de DEB/RPM natif |
| iPadOS | PWA via Safari / Ajouter à l’écran d’accueil | PWA préparée ; validation sur iPad réel à terminer |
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

## État au 22 décembre 2026
- Le lanceur `public-site/` possède un manifeste PWA, un service worker, un écran hors ligne limité au lanceur et une interface d’installation adaptée aux navigateurs compatibles. Guide : `docs/INSTALLER_SOWIA_MULTIPLATEFORME.md`.
- La PWA ouvre l’application web existante et réutilise le compte et les données SOW IA. L’IA, l’authentification, les PDF et la synchronisation nécessitent Internet.
- Les installateurs natifs Windows/macOS/Linux ne sont pas encore construits. Aucun binaire natif n’est annoncé.
- L’API sécurisée est déployée en préproduction isolée et le client `api/client.py` relie désormais l’interface Streamlit aux lectures partagées (historique, conversations, mémoires, projets, liste et téléchargement PDF) ainsi qu’aux écritures de mémoire. En cas d’indisponibilité, l’interface conserve son chemin Supabase existant.
- La PWA reste un lanceur installable vers l’application web, pas encore un client natif consommant directement l’API. Les paquets desktop natifs restent à construire.
- Validation utilisateur en préproduction le 22 décembre 2026 : connexion et échange de message réussis ; le message créé sur ordinateur est retrouvé sur Redmi avec le même compte ; un document PDF s’ouvre/télécharge correctement sur Redmi. Ces tests confirment les parcours exécutés sur ces appareils, pas une certification exhaustive de toutes les plateformes.
- L’application Android existante, son identifiant et sa signature ne sont pas modifiés.
- Aucun déploiement de production ni fusion n’est effectué dans cette étape.
