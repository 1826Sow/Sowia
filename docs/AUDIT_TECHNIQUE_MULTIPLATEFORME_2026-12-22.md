# SOW IA — audit technique multiplateforme (22 décembre 2026)

## Résultat de l'inspection du dépôt

Cette inspection porte sur les fichiers applicatifs et contrats disponibles sur la branche de travail. Elle ne constitue pas un test sur appareils ni un audit de sécurité.

### Architecture effectivement visible

- Le point d'entrée web est `app.py`, une application Streamlit. Il configure la page, installe la localisation, puis charge les modules d'authentification Supabase et de gestion de session.
- Les fonctionnalités métier restent dans l'application Streamlit et ses modules Python. Le site web est donc le client fonctionnel principal.
- Le client Android documenté est une application Kotlin/Gradle qui ouvre le site Streamlit dans un WebView sécurisé. Il n'est pas décrit comme un client natif complet.
- Le contrat Android précise que plusieurs endpoints mobiles proposés (santé, chat, projets, PDF) sont des contrats de conception et non des endpoints déclarés déployés.
- Le contrat Android exige PKCE, jetons utilisateur, RLS et aucune clé `service_role` dans le client.
- La documentation existante indique que la compilation Android, la signature AAB, les tests physiques et les parcours OAuth/fichiers doivent être vérifiés séparément.

## Décision technique

Ne pas créer immédiatement des exécutables Electron/Tauri qui encapsulent simplement Streamlit. Une telle enveloppe ne rendrait pas automatiquement l'authentification OAuth compatible et pourrait casser les fenêtres de connexion, les rappels OAuth, les sélecteurs de fichiers et les téléchargements.

La voie sûre est :

1. Conserver l'application Streamlit et l'application Android existantes.
2. Valider et documenter les contrats serveur réellement déployés pour l'identité, les conversations, les projets et les PDF.
3. Stabiliser un client web responsive et vérifier objectivement la possibilité PWA (manifest, service worker, installation, cache, mises à jour et authentification).
4. Construire ensuite les clients desktop/iPadOS sur des flux d'identité et d'API documentés, sans recopier les secrets ni contourner RLS.
5. Produire des packages de test par CI, puis les valider sur Windows, macOS, Linux, tablettes Android et iPad avant d'annoncer leur disponibilité.

## Matrice de validation avant publication

| Domaine | Vérification obligatoire | État après inspection documentaire |
|---|---|---|
| Android existant | package, signature, installation, login, PDF | À préserver ; tests physiques non réalisés ici |
| Tablettes Android | responsive, clavier, tactile, PDF | Non vérifié |
| iPadOS | Safari/PWA ou client natif, OAuth, fichiers | Non vérifié |
| Windows/macOS/Linux | installateur, OAuth externe, session sécurisée, mise à jour | Aucun installateur produit |
| Web/PWA | manifest, service worker, installation, cache, mises à jour | PWA non confirmée |
| Données | isolation multi-compte, historique, mémoire, projets, RLS | À tester sur les parcours réels |
| PDF | import, taille/type, export, téléchargement, reprise | À tester sur chaque cible |

## Garde-fous de livraison

- Ne pas toucher à l'identifiant Android `com.sowkeys.sowia`, au certificat de signature, à la fiche Play Console ou à l'application installée.
- Ne pas modifier les secrets de production, les URI OAuth, les projets Supabase ou les politiques RLS pendant ce chantier sans plan de migration et autorisation explicite.
- Ne pas embarquer de clé `service_role`, de clé fournisseur IA ou de secret de paiement.
- Ne pas annoncer Windows, macOS, Linux ou iPadOS comme disponibles avant livraison et validation de leurs paquets.
- Aucun service payant ni compte développeur payant ne doit être engagé sans accord explicite.
- La fusion dans `main` reste distincte de la préparation de cette branche.

## Conclusion

Le socle existant permet de conserver l'accès web et l'application Android. Il ne justifie pas encore de déclarer les versions ordinateur ou iPad installables. Le prochain travail de code doit d'abord établir des contrats serveur réellement opérationnels et une authentification multi-client testable ; c'est la condition pour livrer des clients supplémentaires sans fragiliser Android ni les données existantes.
