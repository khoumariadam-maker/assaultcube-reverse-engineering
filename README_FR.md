# Rétro-ingénierie assistée par l’IA : AssaultCube, REA et Ghidra

**KHOUMARI Adam · SELLAMI Houssem · HAMZA Sofiane · BELARIBI Mohamed — Master 2 ESE**
Mini-projet de rétro-ingénierie sur AssaultCube 1.3.0.2, en local.

| Support | Ouvrir |
| --- | --- |
| Rapport (36 pages, figures et références) | [Rapport PDF](output/Rapport_REA_AssaultCube.pdf) |
| Présentation avec notes pour l’oral (45 diapositives) | [PowerPoint](output/Presentation_REA_AssaultCube.pptx) |
| Diapositives à projeter | [Présentation PDF](output/Presentation_REA_AssaultCube.pdf) |
| Démonstration de secours | [Vidéo MP4](output/showcase_backup.mp4) |

L’ancienne version des supports est conservée dans [output/ancienne_version](output/ancienne_version).

Le PowerPoint utilise la police **Inter**, comme la version d’origine : installer les fichiers `Inter-Regular.ttf`, `Inter-Bold.ttf` et `Inter-Black.ttf` du dossier [presentation/assets](presentation/assets) (clic droit → Installer) sur l’ordinateur de présentation. Les PDF contiennent déjà la police.

## Démonstration

Depuis la racine du projet, lancer `python -m showcase.maze` pour ouvrir l’éditeur de labyrinthes. Le [guide de démonstration](showcase/README.md) décrit la génération et le chargement des deux cartes. `python dmo_parser.py examples/synthetic_match.dmo` lance le lecteur de replays.

La commande `python -B -m unittest discover -s tests -q` exécute les 38 tests du labyrinthe et du lecteur de replays.

## Régénérer les supports

```text
python presentation/.build/build_deck.py      # présentation PPTX + PDF
python presentation/.build/build_report.py    # rapport PDF (après la présentation)
```

Le contenu de la présentation est dans [build_deck.py](presentation/.build/build_deck.py) (notes de l’oral dans [notes.json](presentation/.build/notes.json)) et celui du rapport dans [RAPPORT.md](RAPPORT.md). Les preuves REA et Ghidra sont dans [evidence](evidence), notamment le [rapport technique](evidence/technical/REPORT.md) et la [chaîne de preuves des cartes](evidence/showcase/map-evidence.md).
