# SIS — Société Immobilière Sahélienne

Site vitrine de SIS (Niamey, Niger). La page d'accueil raconte la construction d'une villa au fil du défilement, puis laisse le visiteur personnaliser la cuisine, la salle de bain et la cour avant de demander un devis sur WhatsApp.

## Démarrer

Node.js 20 ou supérieur.

```bash
npm install
npm run dev
```

`npm run build` produit le site statique dans `dist` (déployé par Vercel).

## Organisation

- `index.html`, `a-propos.html`, `services.html`, `biens.html`, `contact.html` : une page HTML par adresse.
- `gabarits/` : en-tête, menu, pied de page et appel final, insérés par `vite.config.js`.
- `src/chantier.js` : séquence du chantier. Elle se joue seule, cède au défilement du visiteur puis reprend. `src/pieces.js` : pièces configurables, qui défilent seules jusqu'au premier choix.
- `public/rendus/` : images générées. `paysage/` et `portrait/` contiennent la séquence du chantier.
- `rendu/` : scènes Blender qui fabriquent ces images.
- `backend/` : API Express de base, non utilisée par le site.

## Refaire les images

Python 3.13 et le paquet `bpy` (Blender 5.3) suffisent. Compter environ 25 s par image sur 4 cœurs.

```bash
pip install bpy==5.3.1 pillow
python rendu/plan.py sortie/fixes paysage 64 1600
python rendu/plan.py sortie/fixes portrait 32 900
python rendu/rendre_chantier.py sortie/seqL paysage 97 20 1280
python rendu/rendre_chantier.py sortie/seqP portrait 73 20 648
python rendu/interieurs.py sortie/fixes cuisine 48 1600
python rendu/interieurs.py sortie/fixes cuisine 32 720 - portrait
python rendu/convertir.py sortie
```

Les deux commandes `interieurs.py` sont à refaire avec `bain` et `cour`. Les rendus interrompus reprennent où ils se sont arrêtés. Si le nombre d'images ou le calendrier de `Villa.etat()` change, ajuster `SEQUENCES` et `BORNES` dans `src/chantier.js`.

## Contenu

Toutes les images sont des illustrations de synthèse, pas des annonces. Une annonce réelle ne doit être ajoutée qu'après validation par SIS (photos autorisées, localisation, superficie, prix, disponibilité, justificatifs).
