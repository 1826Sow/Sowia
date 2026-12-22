# Installer SOW IA sur ordinateur, téléphone et tablette

## Une seule application web installable

SOW IA dispose d'un lanceur PWA distinct : https://sowia-launcher.onrender.com/

Le lanceur s'installe depuis le navigateur et ouvre l'application SOW IA existante. Il ne crée pas un deuxième compte et ne duplique pas les données. Utilisez le même compte SOW IA sur vos appareils. La connexion et les données de l'application nécessitent Internet.

## Android et tablettes Android
1. Ouvrir https://sowia-launcher.onrender.com/ dans Chrome.
2. Appuyer sur « Installer SOW IA » si le navigateur le propose, ou ouvrir le menu ⋮ puis « Installer l'application » / « Ajouter à l'écran d'accueil ».
3. Lancer SOW IA depuis l'icône créée.

L'application Android Google Play existante est conservée séparément ; ce lanceur ne la remplace pas.

## iPhone et iPad
1. Ouvrir le lien dans Safari.
2. Toucher le bouton Partager.
3. Choisir « Sur l'écran d'accueil », puis confirmer.
4. Ouvrir le raccourci SOW IA.

L'installation PWA sur iOS/iPadOS dépend de la version du système et des fonctions Safari disponibles.

## Windows, macOS et Linux
1. Ouvrir le lien dans une version récente de Chrome ou Edge.
2. Utiliser l'icône Installer dans la barre d'adresse ou le menu du navigateur.
3. Confirmer l'installation. L'application apparaît ensuite dans les applications du navigateur / le menu système selon l'OS.

Sur Linux, la disponibilité dépend du navigateur et de l'environnement de bureau.

## Limites à connaître
- Le lanceur et son écran d'accueil peuvent être mis en cache ; l'assistant IA, l'authentification, les PDF, l'historique et la synchronisation nécessitent une connexion Internet.
- Les fonctionnalités de la PWA dépendent du navigateur. Les notifications et certaines intégrations système ne sont pas promises.
- Ce livrable est une PWA installable, pas un installateur natif MSI/EXE, DMG/PKG ou DEB/RPM.
- L'interface Streamlit utilise désormais le client API partagé pour les lectures d'historique, mémoires, projets et documents, ainsi que les écritures de mémoire ; un repli vers Supabase est conservé si l'API est indisponible. La PWA ouvre encore l'application Streamlit et n'est pas un client natif API.
- Aucun déploiement de production ni changement de signature Android n'est effectué par cette étape.
