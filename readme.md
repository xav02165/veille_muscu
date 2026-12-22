# 🏋️ Veille Muscu — Tableau de bord de veille automatisée

Application web développée avec **Django** permettant d'agréger des vidéos de musculation depuis des flux RSS YouTube, d'en extraire les transcriptions, de filtrer automatiquement les contenus hors-sujet (diététique, compléments, etc.) et de générer des résumés structurés grâce à l'IA **Gemini (`gemini-3.5-flash-lite`)**.

---

## ✨ Fonctionnalités

- **Collecte automatisée (RSS / YouTube)** : Récupère les vidéos récentes de vos sources actives via `feedparser` avec prévention automatique des doublons (`url_origine`).
- **Extraction de contenu** : Récupère la transcription YouTube en français ou en anglais via `youtube-transcript-api`, avec repli automatique sur la description RSS si la transcription est indisponible.
- **Filtrage et résumé IA (Gemini)** :
  - Utilise **`gemini-3.5-flash-lite`** via l'API REST Google Generative Language.
  - Classe automatiquement chaque vidéo selon `statut_filtre` : `retenu`, `ignore` ou `brut`.
  - Génère un résumé structuré en 4 sections : *Objectif*, *Points clés*, *Application* et *Limites / nuances*.
- **Tableau de bord web (thème sombre)** :
  - Affichage des fiches par ordre antéchronologique.
  - Filtres combinables : **recherche texte**, **statut** (`retenu`, `ignore`, `tous`) et **source**.
  - Compteurs synthétiques de fiches retenues et ignorées.
- **Actions en un clic (POST protégé par CSRF)** :
  - **Collecter & résumer (IA)** : lance un lot borné de collecte + résumé IA directement depuis l'en-tête (fenêtre configurable : 1, 3, 7 ou 30 jours).
  - **Re-résumer** : relance individuellement l'analyse Gemini sur une fiche spécifique (utile en cas de pic de charge API / erreur HTTP `503`).
- **Interface d'administration Django (`/admin/`)** : gestion des sources RSS et inspection/édition manuelle des fiches.

---

## 🛠️ Stack technique

- **Backend** : Python 3.14+ / Django 6.x
- **Base de données** : SQLite (`db.sqlite3`)
- **Collecte** : `feedparser`, `youtube-transcript-api`
- **IA** : Google Gemini API (`gemini-3.5-flash-lite`)
- **Frontend** : HTML5 / CSS3 intégré (sans dépendance externe)

---

## 📂 Architecture du projet

```text
veille_muscu/
├── config/
│   ├── settings.py
│   └── urls.py                  # Branchement de l'app veille et de /admin/
├── veille/
│   ├── management/
│   │   └── commands/
│   │       ├── tester_collecte.py   # Test CLI de la collecte RSS/YouTube
│   │       └── tester_resume.py     # Test CLI du filtrage/résumé Gemini
│   ├── services/
│   │   ├── collecte.py          # Parsing RSS, déduplication, transcription YouTube
│   │   └── resume.py            # Appel API Gemini, filtrage et gestion d'erreurs/retry
│   ├── templates/
│   │   └── veille/
│   │       └── tableau_de_bord.html # Interface web complète (filtres, actions, badges)
│   ├── admin.py
│   ├── models.py                # Modèles Source et Fiche
│   ├── urls.py                  # Routes tableau_de_bord, lancer_veille, resumer_fiche
│   └── views.py                 # Vues GET/POST et messages de retour Django
├── .env                         # Clé API GEMINI_API_KEY (non versionné)
├── .gitignore
├── db.sqlite3                   # Base locale (non versionnée)
└── manage.py
```

---

## ⚙️ Installation & Configuration

### 1. Cloner le projet et activer l'environnement virtuel

```powershell
git clone <url-du-depot>
cd veille_muscu
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Installer les dépendances

```powershell
pip install django feedparser youtube-transcript-api python-dotenv
```

### 3. Configurer la clé API Gemini

Créez un fichier `.env` à la racine du projet (au même niveau que `manage.py`) et ajoutez votre clé obtenue sur [Google AI Studio](https://aistudio.google.com/) :

```env
GEMINI_API_KEY=AIza...
```

> ⚠️ **Sécurité** : ne commitez **jamais** votre fichier `.env` ni `db.sqlite3`. Vérifiez qu'ils figurent bien dans `.gitignore`.

Pour vérifier que la clé est correctement chargée :

```powershell
python manage.py shell -c "import os; k=os.getenv('GEMINI_API_KEY',''); print(len(k), k.startswith('AIza'))"
```

### 4. Appliquer les migrations et créer un superutilisateur

```powershell
python manage.py migrate
python manage.py createsuperuser
```

---

## 🚀 Utilisation

### Lancer le serveur web

```powershell
python manage.py runserver 8001
```

- **Tableau de bord** : `http://127.0.0.1:8001/`
- **Administration Django** : `http://127.0.0.1:8001/admin/`

### Ajouter des sources YouTube

Dans `/admin/`, ajoutez des entrées **Source** avec l'URL du flux RSS YouTube :
```text
https://www.youtube.com/feeds/videos.xml?channel_id=ID_DE_LA_CHAINE
```

### Commandes CLI utiles

```powershell
# Tester la collecte sur les 7 derniers jours (3 vidéos max par source)
python manage.py tester_collecte --jours 7 --limite 3

# Tester le résumé IA sur un lot contrôlé
python manage.py tester_resume --limite 10
```

---

## 🩺 Dépannage rapide

| Symptôme | Cause probable | Solution |
| :--- | :--- | :--- |
| `Erreur HTTP 404` | Ancien modèle Gemini non disponible | Vérifier que `veille/services/resume.py` appelle bien `gemini-3.5-flash-lite`. |
| `Erreur HTTP 400` | Clé API mal formatée ou payload invalide | Vérifier `.env` (pas d'espaces ni de guillemets autour de la clé). |
| `Erreur HTTP 503` | Pic de charge temporaire côté Google | Cliquer sur le bouton **Re-résumer** sur la fiche concernée. |
| `GEMINI_API_KEY absente` | Variable non chargée au démarrage | Vérifier la présence du `.env` à la racine et son chargement dans `manage.py`. |
| Requête qui tourne longtemps | Appel réseau sans timeout ou lot trop grand | Limiter la taille du lot web (`limite`) et vérifier les timeouts réseau (`30s`). |

---

## 🔒 Bonnes pratiques

- Toujours effectuer les actions de collecte et d'appel IA en **POST** avec protection CSRF (`{% csrf_token %}`).
- Si l'application est exposée en dehors de `127.0.0.1`, protéger les vues `lancer_veille` et `resumer_fiche` avec `@login_required`.