# Suivi de collection OPCG (Snkrdunk)

## Mise en place (10 minutes)
1. Crée un dépôt GitHub (public, pour que Pages soit gratuit) et envoie-y tous ces fichiers, dont le dossier `.github`.
2. **Settings → Pages** : Source = *Deploy from a branch*, branche `main`, dossier `/ (root)`.
3. **Settings → Actions → General → Workflow permissions** : *Read and write permissions*.
4. **Actions → Relevé des prix → Run workflow** pour lancer un premier relevé. Ensuite il tourne tout seul chaque jour.
5. Ta page est sur `https://<ton-pseudo>.github.io/<nom-du-depot>/`.

## Ajouter des cartes : `cards.csv`
| colonne | contenu |
|---|---|
| product_id | le nombre dans l'URL de l'API (`/v3/products/XXXXX/...`) |
| variant_id | l'ID « 1枚 » de la carte (vide = non précisé) |
| code, name | pour l'affichage |
| condition | A, B, C, D, PSA10, PSA9, PSA8, BGS10BL, BGS10GL, BGS95, BGS9, ARS10+, ARS10, ARS9, ARS8, OTHER |
| quantity | nombre d'exemplaires |
| buy_price_jpy | prix d'achat **par carte** (optionnel) |
