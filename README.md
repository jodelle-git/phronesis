# Phronesis Commune : le poste de pilotage du maire

## Lancer en local
    pip install -r requirements.txt
    python make_hash.py            # génère le hash du mot de passe du maire
    # créer .streamlit/secrets.toml à partir de secrets.toml.example (sans DATABASE_URL = base SQLite locale)
    streamlit run app.py

## Mettre en ligne
1. Créer un NOUVEAU dépôt GitHub et y pousser ce dossier (le fichier secrets.toml n'est jamais poussé : voir .gitignore).
2. Créer une NOUVELLE base sur Neon (région la plus proche de l'hébergement) et copier sa chaîne de connexion.
3. Sur share.streamlit.io : New app, choisir le dépôt, fichier principal app.py.
4. Dans Settings > Secrets, coller le contenu de secrets.toml.example rempli (MAYOR_USERNAME, MAYOR_PASSWORD_HASH, DATABASE_URL).
5. Au premier lancement, les tables et les données de démonstration fictives sont créées automatiquement.

Option : SHOW_COST = "false" dans les secrets retire le champ « coût estimatif indicatif ».
