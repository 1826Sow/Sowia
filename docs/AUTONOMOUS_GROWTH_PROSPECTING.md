# SOW IA — Prospection commerciale planifiée

Ce worker est conçu pour une exécution quotidienne indépendante de l'application
Streamlit. Il recherche des pistes publiques et les enregistre dans la table
existante `public.sowia_growth_leads`.

## Garde-fous

- Les résultats sont des pistes à vérifier, pas des clients acquis.
- Aucun email, formulaire, appel, achat ou paiement n'est envoyé automatiquement.
- Les URL sont limitées à HTTP(S), les doublons par propriétaire sont ignorés.
- Les entrées sont écrites dans l'espace personnel du propriétaire SOW IA.
- La clé Supabase service-role est exclusivement une variable secrète Render.
- Le worker n'utilise ni ne modifie les secrets GitHub, les secrets de l'application
  principale, les clés Android, ni les paramètres du service Render principal.

## Configuration Render

Créer un Cron Job Python sur la branche dédiée, région Frankfurt, plan Starter,
avec la commande de build `pip install -r requirements-growth-worker.txt`, la commande de
démarrage `python growth_prospecting_worker.py` et le calendrier UTC
`0 8 * * *` (tous les jours à 08:00 UTC).

Variables requises dans les paramètres privés du nouveau Cron Job :
- `SUPABASE_URL`: URL du projet Supabase principal.
- `SUPABASE_SERVICE_ROLE_KEY`: clé service-role du projet Supabase principal.
- `SOWIA_OWNER_USER_ID`: UUID auth.users du compte propriétaire du CRM.

Variables facultatives :
- `SOWIA_MARKETS`: marchés séparés par des virgules.
- `SOWIA_MAX_RESULTS_PER_QUERY`: 1 à 10, défaut 5.

Ne jamais placer de clé secrète dans Git, dans un fichier de configuration versionné,
dans les logs, ou dans l'application cliente. Le service ne doit pas être lancé
avant que les trois variables requises soient configurées et vérifiées.

## Résultat

Chaque exécution journalise le nombre de pistes examinées et de nouvelles pistes
insérées. Les responsables doivent vérifier les pistes avant toute prise de contact.
