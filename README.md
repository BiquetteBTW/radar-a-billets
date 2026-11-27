# Radar à billets ✈

Ton site perso pour suivre les prix des billets d'avion depuis tes aéroports et repérer les vraies bonnes affaires.

Chaque matin, un petit programme relève les allers-retours les moins chers vers toutes les destinations disponibles. Il les ajoute à l'historique, et la page web te montre :

- les **meilleures affaires du moment**, comparées au prix habituel de chaque trajet ;
- toutes les destinations avec un repère **Excellent / Bon prix / Habituel / Cher** et la courbe des 30 derniers jours ;
- pour chaque trajet, l'**évolution du prix jour par jour**, le prix le plus bas selon le mois de départ, et des liens vers Aviasales et Google Flights pour vérifier et réserver.

Tout tourne **gratuitement** sur GitHub : pas de serveur à louer, rien à laisser allumé chez toi.

---

## Installation (environ 20 minutes, une seule fois)

### 1. Obtenir ta clé de données (Travelpayouts)

1. Crée un compte sur <https://www.travelpayouts.com> (c'est une plateforme d'affiliation voyage). Si on te demande ton projet, indique ton site perso.
2. Dans le catalogue des programmes, rejoins le programme **Aviasales**.
3. Va dans ton profil, section **API token** (ou *Outils → API*), et copie ta clé. Garde-la pour l'étape 3.

### 2. Mettre le projet sur GitHub

1. Crée un compte sur <https://github.com> si tu n'en as pas.
2. Clique sur **New repository**, nomme-le par exemple `radar-a-billets` et choisis **Public**. GitHub Pages est gratuit pour les dépôts publics. Ta clé, elle, restera secrète.
3. Envoie les fichiers du projet :
   - **Le plus simple :** installe [GitHub Desktop](https://desktop.github.com), clone le dépôt vide, copie dedans tout le contenu du dossier `radar-a-billets`, puis fais *Commit* et *Push*.
   - **Ou par le site web :** le site de GitHub accepte 100 fichiers maximum par envoi. Envoie d'abord tout sauf le dossier `docs/drapeaux`, puis les drapeaux en 3 fois. Utilise *Add file → Upload files* et glisse les dossiers `collecteur`, `docs`, `outils` et les fichiers `config.json`, `README.md`. Attention : le dossier `.github` est caché sur Mac et Windows. Crée-le à la main avec *Add file → Create new file*, en tapant comme nom `.github/workflows/releve.yml`, puis colle le contenu du fichier `releve.yml`.

### 3. Donner ta clé à GitHub (en secret)

Dans ton dépôt, va dans **Settings → Secrets and variables → Actions → New repository secret** :
- Nom : `TRAVELPAYOUTS_TOKEN`
- Valeur : la clé copiée à l'étape 1

### 4. Lancer le premier relevé

Onglet **Actions**. Si GitHub le demande, accepte d'activer les workflows. Choisis ensuite **Relevé quotidien des prix**, puis **Run workflow**.
Au bout d'une ou deux minutes, une coche verte apparaît et un dossier `docs/data` est créé dans ton dépôt.
Ensuite, le relevé se lance tout seul **chaque matin vers 6 h**.

### 5. Mettre le site en ligne

**Settings → Pages**. Dans *Build and deployment*, choisis *Deploy from a branch*, branche `main`, dossier `/docs`, puis **Save**.
Ton site sera à l'adresse `https://TON-PSEUDO.github.io/radar-a-billets/` (GitHub l'affiche sur la même page au bout d'une minute ou deux).

Ajoute-le à l'écran d'accueil de ton téléphone : il est fait pour le mobile aussi.

---

## Ce qu'il faut savoir

- **L'historique se construit jour après jour.** Le premier jour, il n'y a pas encore de courbe. Les trajets sont alors comparés aux autres trajets de distance similaire (mention « estimé »). Au bout de 7 jours, chaque trajet est comparé à son propre prix habituel, et les repères deviennent vraiment fiables après 2 à 3 semaines.
- **Ce sont des prix « vus récemment », pas des prix en direct.** L'API renvoie les billets les moins chers trouvés par les utilisateurs d'Aviasales ces dernières 48 h. Le prix réel au moment de réserver peut varier : clique sur *Voir sur Aviasales* ou *Comparer sur Google Flights* pour vérifier.
- **Le bagage en soute n'est pas indiqué** par les données. Vérifie toujours avant de payer, surtout pour les compagnies low cost.
- **Les aéroports d'une même ville sont regroupés** : Paris (CDG + ORY), Londres (LHR, mais aussi Gatwick, Stansted…). La page affiche l'aéroport exact de chaque billet.
- J'ai remplacé **LYN** (Lyon-Bron, un aéroport d'aviation d'affaires) par **LYS** (Lyon-Saint-Exupéry).
- Le prix « habituel » d'un trajet suit le **meilleur prix toutes dates confondues** sur les 6 prochains mois : c'est le bon repère pour un voyageur flexible.

## Personnaliser

Tout se règle dans `config.json` :

| Réglage | Rôle |
|---|---|
| `aeroports` | Les codes IATA de tes aéroports de départ. Ajoute-en autant que tu veux, par exemple `"MRS"`, `"NCE"`, `"BRU"`, `"AMS"`, `"MXP"`… |
| `destinations_suivies` | Les destinations relevées **chaque jour depuis toutes tes villes**, même quand elles sont peu recherchées (voir plus bas) |
| `mois_a_l_avance` | Nombre de mois de départ surveillés (6 par défaut) |
| `duree_sejour_min_jours` / `max` | Durée de séjour acceptée (2 à 30 jours par défaut) |
| `devise` | `eur`, `chf`, `gbp`… |
| `jours_historique` | Durée de conservation de l'historique (120 jours) |

Modifie le fichier directement sur GitHub (icône crayon) : le prochain relevé en tiendra compte.

### Destinations suivies

Sans rien configurer, le site affiche déjà toutes les destinations pour lesquelles un prix récent existe. Mais les destinations lointaines ou peu demandées (Nouvelle-Zélande, Namibie…) peuvent manquer certains jours. Pour celles qui te tiennent à cœur, ajoute leur **code IATA de ville** dans `destinations_suivies` : elles auront alors un prix et un point sur la courbe tous les jours. Sur le site, elles portent l'étiquette « suivie », et la case *Mes destinations suivies* n'affiche qu'elles.

Déjà dans la liste : Auckland `AKL`, Christchurch `CHC`, Queenstown `ZQN`, Sydney `SYD`, Melbourne `MEL`, Brisbane `BNE`, Perth `PER`, Mascate `MCT`, Windhoek `WDH`.

Quelques idées dans le même esprit : Antananarivo `TNR`, Colombo `CMB`, Malé `MLE`, Seychelles `SEZ`, Tachkent `TAS`, Ulan-Bator `ULN`, Lima `LIM`, Santiago `SCL`, Ushuaïa `USH`, Nouméa `NOU`, Papeete `PPT`, Le Cap `CPT`, Kilimandjaro `JRO`, Katmandou `KTM`. Pour trouver un code, tape « code IATA » suivi du nom de la ville dans un moteur de recherche.

Chaque destination suivie ajoute environ 60 demandes par relevé (10 villes × 6 mois). Avec une vingtaine, le relevé prend 5 à 10 minutes, ce qui reste largement dans les limites gratuites de GitHub.

## Tester sur ton ordinateur (facultatif)

Il faut Python 3.9 ou plus récent, sans rien installer d'autre.

```bash
# voir le site avec des données simulées
python outils/faire_demo.py docs/data
python -m http.server -d docs 8000        # puis ouvre http://localhost:8000

# faire un vrai relevé
TRAVELPAYOUTS_TOKEN=ta_cle python collecteur/collect.py
```

Attention : `faire_demo.py docs/data` remplace les vraies données par des données simulées. Ne le lance pas dans un dossier que tu publies.

## Comment c'est fait

```
config.json                     tes réglages
collecteur/collect.py           le relevé quotidien (interroge l'API, met à jour l'historique)
.github/workflows/releve.yml    l'automatisation : lance le relevé chaque matin
docs/index.html                 le site (un seul fichier, aucune dépendance)
docs/data/routes.json           les prix du jour (créé par le relevé)
docs/data/history/*.json        l'historique par ville de départ (créé par le relevé)
docs/drapeaux/                  les drapeaux des pays (projet flag-icons, licence MIT)
outils/faire_demo.py            génère des données simulées pour tester
```

Les logos des compagnies viennent du service d'images d'Aviasales (`pics.avs.io`), le même fournisseur que les prix. Quand une compagnie n'a pas de logo, le site affiche son code à la place (AF, EK…).
