# Une case, un mur

**Khoumari Adam · M2 ESE**

Quand je ferme une case sur mon dessin, comment puis-je savoir qu’AssaultCube affichera un mur au même endroit ?
<figure><img src="evidence/showcase/figures/couloir-f7.jpg" alt="Figure 1. Depuis le même point de départ, regardez la zone encadrée au centre de chaque vue."><figcaption>Figure 1. Depuis le même point de départ, regardez la zone encadrée au centre de chaque vue.</figcaption></figure>
### Résumé

J’ai choisi de suivre la case F7 depuis un quadrillage jusqu’à son affichage dans le jeu. Un assistant équipé de REA a interrogé Ghidra pour retrouver comment AssaultCube lit le terrain. Un éditeur Python écrit ensuite deux cartes, et un second lecteur vérifie ce qu’elles contiennent. Les captures ci-dessus montrent le résultat.

Le projet aborde aussi les données du joueur et les replays. Un dernier exemple inverse le sens de lecture : Python écrit les positions de 24 joueurs fictifs et le jeu accepte la scène.


<!-- page -->

## Comment remonter du mur à la règle ?

La rétro-ingénierie consiste à étudier un objet ou un programme existant pour comprendre comment il fonctionne. Ici, on part du jeu installé et des cartes qu’il lit. On cherche les instructions qui donnent un sens à une petite partie d’un fichier.

| Étape | Application au projet |
| --- | --- |
| Observer | Le même endroit peut contenir une ouverture ou un mur. |
| Poser une question | Quelle donnée fait la différence et où le jeu la lit-il ? |
| Examiner | Comparer les fichiers et lire les instructions correspondantes. |
| Prédire | Si la case F7 devient pleine, le jeu doit afficher un mur. |
| Vérifier | Relire le fichier avec un outil indépendant et charger les deux cartes. |

### Trois fichiers, trois rôles

**L’exécutable** Windows contient les instructions du jeu. Il applique notamment les règles de déplacement et lit les cartes.

**La carte** au format `.cgz` décrit le niveau. Elle contient les surfaces, des références aux textures et des informations comme les points de départ et les lumières.

**Le replay** au format `.dmo` conserve des événements datés. Il sert à revoir une scène.

Une porte appartient donc à la carte. Les règles qui déterminent si le joueur peut s’y déplacer appartiennent au programme. Une position enregistrée appartient au replay.

### Pourquoi AssaultCube ?

La copie Windows fournie permet de relier un fichier réel aux instructions d’un programme réel. Le code source public donne un autre moyen de vérifier les interprétations. La démonstration se joue en local dans un labyrinthe original.
<!-- page -->

## Comment un LLM construit-il une réponse ?

L’**intelligence artificielle** désigne plusieurs familles de méthodes. Un système peut reconnaître la parole, choisir une action ou produire du texte. Un **grand modèle de langage** (*Large Language Model*, ou **LLM**) appartient à cette dernière famille. Il peut aussi produire du code, qui s’écrit lui-même comme une suite de symboles.

### Une phrase qui se construit

Pendant l’entraînement, le modèle ajuste de nombreux paramètres à partir d’exemples. Lorsqu’il répond, il découpe le texte en petites unités appelées *tokens*. Un token peut être un mot, un morceau de mot ou un signe. À chaque étape, il estime quelles suites sont plausibles compte tenu de la question et du texte déjà produit.
<figure class="phrase"><div class="line"><small>01</small>Dans le couloir, je vois un…</div><div class="line"><small>02</small>Dans le couloir, je vois un <b>mur</b>…</div><div class="line"><small>03</small>Dans le couloir, je vois un mur <b>de briques.</b></div><figcaption>Figure 2. Exemple pédagogique. Les mots ajoutés rendent le mécanisme visible. Le découpage exact dépend du modèle.</figcaption></figure>
### Que change le contexte ?

« Que signifie FF ? » est une question trop large. Si j’ajoute que les données représentent un terrain, que plusieurs cases sont identiques et que le lecteur avance dans un fichier, la recherche devient plus précise. Le modèle peut alors proposer un encodage par répétition. Pour savoir si cette idée tient, il reste à trouver ce que fait le jeu quand il lit cet octet. [Cours sur les modèles de langage](https://developers.google.com/machine-learning/crash-course/llm/transformers)

<!-- page -->

## Comment départager deux réponses plausibles ?

À la lecture d’un fichier inconnu, l’octet `FF` pourrait signaler la fin d’une ligne. Il pourrait aussi signifier « réutiliser la case précédente ». Ces deux lectures conduisent à des prédictions différentes. C’est là que le modèle devient utile pendant une enquête : je peux lui demander quelle observation permettrait de trancher.

| Si mon hypothèse est juste… | Je devrais retrouver dans le programme… |
| --- | --- |
| `FF` marque une fin de ligne. | Un changement de ligne ou de position quand le lecteur rencontre ce code. |
| `FF` annonce une répétition. | La lecture d’un nombre, puis plusieurs copies de la même case. |

Ces deux hypothèses constituent un exemple pédagogique. La seconde correspond au comportement identifié dans le décodeur. Un texte très assuré du modèle aurait donné la même impression dans les deux cas. La différence vient du résultat renvoyé par Ghidra et du contrôle sur les cartes.

### Ce que je peux demander à l’assistant
| Ce que le modèle peut faire | Ce qu’une personne peut vérifier |
| --- | --- |
| Suggérer des mots-clés pour une recherche | Vérifier que le programme contient ces mots et déterminer où il les utilise. |
| Proposer le sens d’un octet | Lire les instructions qui utilisent cet octet. |
| Rédiger un lecteur de fichiers | Comparer son résultat aux deux cartes et au jeu. |
| Reformuler une explication technique | Relier chaque affirmation à une observation précise. |

Le même échange permet de passer d’une hypothèse à un programme de vérification en Python. Si le décompte des cases diverge, le fichier donne un contre-exemple précis à examiner.

<!-- page -->

## Qui fait quoi entre ma question et Ghidra ?

**REA** signifie **Reverse Engineer Anything**. Sa compétence donne à l’assistant une méthode de travail. Le serveur REA transmet les demandes à des outils locaux et renvoie leurs résultats. Ces échanges suivent **MCP**, un protocole qui décrit comment demander un résultat à un outil. [Projet REA](https://github.com/morluto/rea) · [Documentation MCP](https://modelcontextprotocol.io/docs/getting-started/intro)

Dans ce projet, **Ghidra** examine l’exécutable. Son **décompilateur** représente les instructions sous une forme proche du C. Les noms proposés peuvent être approximatifs. Une instruction du programme permet de vérifier les détails importants. [Projet Ghidra](https://github.com/NationalSecurityAgency/ghidra)

<figure class="diagram"><div class="step"><b>Adam → assistant</b><span>Je demande comment le jeu sait combien de cases identiques reconstruire.</span></div><div class="step"><b>Assistant → REA</b><span>La compétence fournit la démarche. L’assistant choisit une recherche, puis demande un extrait de fonction.</span></div><div class="step"><b>Serveur REA → Ghidra</b><span>MCP transporte la demande. Ghidra lit les instructions de la copie Windows.</span></div><div class="step"><b>Ghidra → assistant → Adam</b><span>Le résultat revient avec la fonction et son pseudo-code. Je peux comparer la lecture proposée aux octets de F7.</span></div><figcaption>Figure 3. La demande part vers les outils locaux. Au retour, l’adresse permet de retrouver le passage étudié.</figcaption></figure>


### Ce que signifie « décompiler »

Le processeur exécute des instructions courtes. Ghidra les regroupe en conditions, en lectures et en boucles qu’une personne peut examiner. Un nom comme `bVar10` est un nom de travail. L’opération réalisée avec la variable permet d’en proposer le rôle. Dans la fonction étudiée, sa comparaison avec `0xff` donne un point de départ.

<!-- page -->

## Trois indices dans le décodeur

Un message de chargement de carte mène au chargeur du jeu. À l’adresse `0x004B7BD2`, celui-ci appelle la fonction `0x004B6540`. C’est à cet endroit que REA a demandé à Ghidra la représentation en pseudo-code. Voici trois lignes conservées de cette sortie, avec les lignes intermédiaires omises.
<figure class="diagram"><div class="step"><b>01 · Reconnaître</b><span><code>else if (bVar10 == 0xff) {</code><br>Le lecteur prend cette branche lorsqu’il rencontre la valeur 255.</span></div><div class="step"><b>02 · Compter</b><span><code>for (uVar9 = (uint)*pbVar12; uVar9 != 0; uVar9 = uVar9 - 1) {</code><br>Le compteur reçoit une valeur lue en mémoire, puis diminue d’une unité à chaque tour.</span></div><div class="step"><b>03 · Avancer</b><span><code>param_2 = param_2 + 0x10;</code><br>Après la copie, la destination avance de 16 octets. Voilà la place occupée par une case reconstruite en mémoire.</span></div><figcaption>Figure 4. Extraits textuels du résultat REA/Ghidra. Les noms des variables sont ceux de la décompilation.</figcaption></figure>
### Pourquoi recouper avec les instructions ?

À `0x004B6899`, les instructions lisent le nombre de copies. Les opérations à `0x004B68A0` et `0x004B68A9` recopient les données de la case précédente, puis le compteur diminue à `0x004B68AC`. On peut désormais prédire ce qu’un lecteur indépendant devra reconstruire. [Chaîne de preuves](evidence/showcase/map-evidence.md) · [Sortie originale de Ghidra via REA](evidence/showcase/decoder-ghidra.json)

<!-- page -->

## Recréer une interface à partir de son aspect

Le projet public *Screenshot to Code* prend une capture, une maquette ou un enregistrement d’écran et demande à un modèle de produire du code d’interface. Le navigateur exécute ce nouveau code. On peut ensuite comparer le résultat avec l’écran de départ. [Dépôt des auteurs](https://github.com/abi/screenshot-to-code)
<figure><img src="evidence/showcase/figures/comparaison-interface.jpg" alt="Figure 5. Comparaison publiée par les auteurs de Screenshot to Code. Repérez le titre du journal, les colonnes et la photographie centrale dans les deux rendus."><figcaption>Figure 5. Comparaison publiée par les auteurs de Screenshot to Code. Repérez le titre du journal, les colonnes et la photographie centrale dans les deux rendus.</figcaption></figure>
### Qu’est-ce qu’une image permet de retrouver ?

L’image renseigne sur la place du titre, l’ordre des rubriques et l’organisation des colonnes. Si je veux vérifier le résultat, je peux l’afficher à la même largeur et comparer ces éléments. Pour évaluer une interaction, il faut aussi l’exercer, par exemple ouvrir une rubrique, puis observer la page qui s’affiche.

Le système qui sélectionne et publie les articles reste invisible dans une capture. Générer une page d’apparence familière et retrouver le fonctionnement de son serveur sont deux questions différentes. Dans notre projet, la photo du mur pose le même problème : pour expliquer son origine, il faut une autre observation.

<!-- page -->

## Recréer le comportement d’un jeu

*OpenRCT2* est une réimplémentation libre de *RollerCoaster Tycoon 2*. Le projet rend à nouveau utilisables les mécanismes d’un jeu de gestion de parc et les étend. C’est un exemple de reconstruction de fonctionnalités à partir d’un logiciel existant. Le dépôt décrit les données du jeu d’origine nécessaires pour le faire fonctionner. [Dépôt OpenRCT2](https://github.com/OpenRCT2/OpenRCT2)
<figure><img src="evidence/showcase/figures/openrct2.jpg" alt="Figure 6. Vue de parc publiée par OpenRCT2 dans son dépôt. Le comportement d’une attraction demande un essai en mouvement, au-delà de cette image."><figcaption>Figure 6. Vue de parc publiée par OpenRCT2 dans son dépôt. Le comportement d’une attraction demande un essai en mouvement, au-delà de cette image.</figcaption></figure>
### Trois résultats que l’on peut effectivement vérifier

| Projet | Résultat | Comparaison possible |
| --- | --- | --- |
| Screenshot to Code | Du nouveau code affiche une interface. | Afficher les deux versions et jouer une interaction précise. |
| OpenRCT2 | Une nouvelle implémentation exécute le jeu de gestion. | Rejouer une situation connue et comparer l’évolution du parc. |
| Mon éditeur AssaultCube | Une carte produite en Python s’ouvre dans le jeu existant. | Charger deux cartes depuis le même départ et comparer F7. |

L’usage d’un modèle est documenté dans le premier projet. Le second illustre la réimplémentation à l’échelle d’un jeu. Le troisième permet de montrer exactement où REA est intervenu dans ce travail.

<!-- page -->

## Quelle donnée dois-je modifier ?

Un **octet** représente une petite unité de données. On le note souvent avec deux caractères en hexadécimal. Par exemple, `FF` représente 255. La carte est compressée avec **gzip**. On la décompresse pour observer les octets que le jeu interprète.

| Partie | Rôle |
| --- | --- |
| Marque `ACMP` | Permet au chargeur de reconnaître le format. |
| En-tête | Donne la version, la taille et le nombre d’objets. |
| Objets du niveau | Décrivent les points de départ et les lumières. |
| Terrain | Décrit les cases pleines et ouvertes, avec des codes de répétition. |

### Une case du dessin devient seize cases du jeu

Le dessin compte 12 cases sur 12. Chaque case devient une zone de 4 sur 4 dans le monde du jeu. La carte complète compte 64 cases sur 64, bordures comprises. La case F7 correspond aux coordonnées x=28 à 31 et y=32 à 35.

### Deux façons de réduire la taille

Gzip réduit la taille du fichier sur disque. À l’intérieur du fichier décompressé, le terrain a aussi un raccourci : lorsqu’une case est identique à la précédente, le code `FF` indique combien de copies le jeu doit produire. Une case pleine commence par `00`. Une case ouverte de nos cartes commence par `04`.

Le décodeur indépendant retrouve cette information même quand la case inspectée est située au milieu d’une série de répétitions. [Lecteur de carte](showcase/maze_reader.py)
### Pourquoi chercher dans le programme ?

Une carte est compressée. Modifier un caractère au hasard peut changer des données de compression avant même d’atteindre le terrain. Je pars donc du dessin, j’écris la structure attendue, puis je compresse le résultat. La règle qui interprète les cases reste dans l’exécutable : l’éditeur agit sur le niveau chargé par le jeu.

<!-- page -->

## Dessiner et relire la même case

Le petit éditeur propose un quadrillage de 12 sur 12. On peut ajouter ou effacer des murs à la souris ou au clavier. Le départ et l’arrivée sont protégés. Le programme vérifie qu’un chemin existe avant de générer le niveau.

| Étape | Exemple pour F7 |
| --- | --- |
| Dessin | L’utilisateur choisit si la case est ouverte ou pleine. |
| Conversion | Le programme détermine les seize cases du jeu correspondantes. |
| Écriture | Il écrit l’en-tête, les objets et le terrain, puis compresse le tout. |
| Relecture | Un lecteur indépendant vérifie toutes les cases avant de valider le résultat. |
| Chargement | AssaultCube lit la nouvelle carte et affiche le niveau. |

<figure><img src="evidence/showcase/figures/editeur-f7.png" alt="Figure 7. Capture de l’éditeur du projet. F7 est entourée au centre. À droite, « Build level » construit la carte et « Show evidence » donne les octets de la sélection."><figcaption>Figure 7. Capture de l’éditeur du projet. F7 est entourée au centre. À droite, « Build level » construit la carte et « Show evidence » donne les octets de la sélection.</figcaption></figure>
On commence avec F7 ouverte. Je conserve le départ et l’arrivée, puis je ferme cette case dans la seconde version. Le lecteur de contrôle reçoit le fichier effectivement écrit et reconstruit le terrain indépendamment du dessin affiché.

<!-- page -->

## Prédire le trajet avant de lancer le jeu

Le trajet direct part de B7 et longe la ligne 7 jusqu’à K7. Sans mur en F7, il faut neuf déplacements d’une case à l’autre. Si F7 est fermé, le meilleur trajet sur la grille fait quinze déplacements en passant par F4.

### Ce que fait le public

1. Choisir une case à modifier sur le plan.
2. Générer le niveau et ouvrir la carte dans le jeu.
3. Prédire le résultat depuis le point de départ, puis essayer le trajet.
4. Ouvrir la vue des preuves pour voir comment la case a été écrite dans le fichier.

### Pourquoi une seule case ?

Une seule modification permet de comparer les résultats. Le jeu peut accepter un fichier sans interpréter toutes ses données comme prévu. Pour F7, on veut vérifier précisément ce que le jeu construit à l’emplacement choisi.

<figure><img src="evidence/showcase/figures/doorway-plan.png" alt="Figure 8. Du départ B7 à l’arrivée K7, le chemin direct traverse F7. Quand elle ferme, le passage F4 est toujours disponible."><figcaption>Figure 8. Du départ B7 à l’arrivée K7, le chemin direct traverse F7. Quand elle ferme, le passage F4 est toujours disponible.</figcaption></figure>
Le calcul part de B7 et visite les cases voisines accessibles. La première fois qu’il atteint K7, le nombre de déplacements donne la longueur du plus court trajet sur la grille. Chaque déplacement relie deux cases qui partagent un côté.

<!-- page -->

## Lire F7 dans deux fichiers différents

Une case du dessin occupe seize petites cases dans le monde du jeu. Pour comparer les fichiers, je choisis un point situé à l’intérieur des deux zones F7, aux coordonnées (30, 34). Je cherche l’enregistrement qui couvre ce point dans le terrain décompressé.
<figure class="diagram"><div class="step"><b>F7 ouverte · position 1 954</b><span><strong>FF 27</strong> · 27 en hexadécimal vaut 39. Le décodeur ajoute 39 copies de la case décrite en dernier. Son enregistrement commence en position 1 945 par <code>04</code>, le type ouvert de cette carte.</span></div><div class="step"><b>F7 fermée · position 1 991</b><span><strong>FF 03</strong> · Le décodeur ajoute trois copies. La case précédente commence en position 1 988 par <code>00</code>, le type plein.</span></div><figcaption>Figure 9. Deux extraits couvrent le même point du terrain. Les positions en octets se comptent après décompression du fichier.</figcaption></figure>
### Pourquoi les positions changent-elles ?

Le fichier décrit le terrain dans l’ordre. Modifier un groupe de cases peut fractionner une série identique ou en créer une nouvelle. Pour retrouver F7, le lecteur suit les séries jusqu’aux coordonnées voulues. Chercher toujours au même numéro d’octet donnerait une réponse fragile.

Le nombre après `FF` renseigne sur la longueur de la série. C’est le type de la case copiée qui nous dit si F7 contient un mur. Cette distinction explique pourquoi deux extraits qui commencent pareil peuvent donner deux images très différentes. [Relevé des deux cartes](evidence/showcase/map-evidence.md) · [Lecteur indépendant](showcase/maze_reader.py)

<!-- page -->

## Ce que montre l’écran du jeu

Le jeu d’origine a chargé les deux cartes au même point (14, 34). Pour comparer le mur, j’utilise le même cadrage. On retrouve les côtés en briques dans les deux vues. C’est l’espace devant le joueur qui change.
<figure><img src="evidence/showcase/figures/couloir-detail.jpg" alt="Figure 10. Détails agrandis des captures d’origine. À gauche, la ligne du sol se prolonge dans l’ouverture. À droite, les briques traversent cette zone."><figcaption>Figure 10. Détails agrandis des captures d’origine. À gauche, la ligne du sol se prolonge dans l’ouverture. À droite, les briques traversent cette zone.</figcaption></figure>
### Ce qui est établi

Le journal confirme quels niveaux ont été ouverts, et les images montrent le résultat au départ. Le lecteur de fichiers confirme de son côté le type des cases en F7. Ces observations sont complémentaires. Une capture seule ne donne ni le contenu des octets ni la longueur du détour.

### Ce qu’il reste à essayer devant le jury

Le test de collision demande de déplacer le joueur dans les deux cartes. Les entrées clavier automatisées n’ont pas produit un déplacement suffisamment fiable. Pendant la démonstration, on peut tenter le passage direct, puis le détour par F4, et décrire le résultat observé sur place. [Journal des chargements](evidence/showcase/capture-pair.log) · [Conditions de vérification](evidence/showcase/validation.json)

<!-- page -->

## Des positions enregistrées dessinent « M2 »

Un replay garde une suite d’événements datés. Une fois le format compris, on peut parcourir cette chaîne dans l’autre sens. Python place 24 joueurs fictifs sur une ellipse, puis calcule les positions successives qui les amènent sur les deux lettres. Aucune personne n’a joué cette scène.

<div class="gallery"><figure><img src="examples/choreography_formation.png" alt="Formation M2 reconstruite"><figcaption>Figure 11a. Les points sont les positions relues dans le fichier, vues du dessus.</figcaption></figure><figure><img src="examples/choreography_scoreboard.jpg" alt="Tableau des joueurs dans AssaultCube"><figcaption>Figure 11b. Capture en jeu. Le tableau permet de contrôler la présence des joueurs fictifs.</figcaption></figure></div>

Le générateur fournit une position toutes les 100 millisecondes. La scène dure 24 secondes. Les positions sont regroupées dans 241 blocs horodatés et la formation se met en place vers 8,4 secondes. L’animation et le jeu utilisent le même fichier. [Protocole de la chorégraphie](examples/CHOREOGRAPHIE.md) · [Générateur](examples/make_choreography.py) · [Animation](examples/choreography.gif)

### À quoi d’autre sert cette méthode ?
| Autre application | Comment vérifier le résultat |
| --- | --- |
| Ouvrir un ancien format de fichier | Comparer plusieurs fichiers dont le contenu est connu. |
| Comparer deux versions d’un logiciel | Leur donner la même entrée, observer la différence et retrouver la partie du programme concernée. |
| Créer un outil compatible | Écrire un nouveau fichier et vérifier son interprétation dans le logiciel d’origine. |

La carte et le replay suivent la même démarche. Comprendre comment un programme lit ses fichiers permet ensuite d’en produire de nouveaux.

<!-- page -->

## Lire un replay et en tirer des statistiques

Le lecteur en ligne de commande répond à une autre question : que contient un fichier de partie que l’on me remet ? Il vérifie la compression, reconnaît l’en-tête, puis parcourt les blocs datés. Il regroupe les événements qu’il sait décoder par type.

```text
python dmo_parser.py examples/synthetic_match.dmo
```

| Champ du fichier d’exercice | Résultat du lecteur |
| --- | --- |
| Carte et mode | ac_desert · Deathmatch (combat à mort) |
| Intervalle de temps enregistré | 2 min 00 s, phase de fin comprise |
| Blocs et messages | 6 blocs ordinaires, 20 messages décodés |
| Événements comptés | 2 éliminations, 3 morts, dont 1 suicide |

Cet exemple a été fabriqué pour tester le lecteur. Il est distinct du replay de la chorégraphie. Les deux éliminations et le suicide expliquent les trois morts, selon les événements présents dans ce petit fichier. Pour un fichier plus complexe, le lecteur indique aussi la couverture de décodage du canal des messages.

### Un contrôle simple devant la classe

Lire le nom de la carte dans la sortie, puis chercher le message de changement de carte. Lire ensuite la durée, calculée entre les temps minimal et maximal des blocs. C’est ainsi qu’un nombre affiché se rattache à une donnée vérifiable. [Sortie complète de référence](examples/SAMPLE_OUTPUT.txt) · [Résultat structuré](examples/synthetic_summary.json)

<!-- page -->

## Où le jeu range-t-il la santé et les armes ?

Un programme peut décrire un joueur par plusieurs champs rangés dans un même bloc. Pour retrouver un champ, on mesure sa distance depuis le début du bloc : c’est son **décalage**. Dans la copie Windows analysée, la santé est située à `0x0EC`, soit 236 octets après le début de l’objet joueur.

| Donnée dans le jeu | Pistolet-mitrailleur | Fusil d’assaut |
| --- | ---: | ---: |
| Intervalle de tir réglé dans la simulation | 80 ms | 120 ms |
| Dégâts de base de la simulation | 16 | 22 |
| Dispersion / recul enregistrés | 45 / 15 | 18 / 30 |
| Capacité du chargeur virtuel | 30 | 20 |

Ces valeurs proviennent de deux lignes de la table des armes du jeu. L’intervalle règle le délai avant le prochain tir autorisé. La dispersion et le recul sont des paramètres distincts que le programme lit pendant la simulation. Les détails des champs et des fonctions figurent dans le rapport technique. [Table des armes](evidence/phase2/gun-table-independent.json) · [Analyse détaillée](evidence/technical/REPORT.md)

### Exemple de calcul

Un joueur virtuel commence avec 100 points de santé et 100 points d’armure. Dans le cas étudié, un impact de 22 points et une perforation nulle produisent 9 points de perte d’armure et 13 de perte de santé. Le résultat est donc **91 d’armure et 87 de santé**. Le lecteur de replay distingue les dégâts entrants d’une perte de santé effectivement appliquée. [Fonction de dégâts](evidence/phase2/playerstate-damage.c)

<!-- page -->

## Quelles preuves avons-nous réunies ?

| Question | Vérification |
| --- | --- |
| Le fichier correspond-il au plan ? | Le lecteur indépendant retrouve les 4 096 cases de la carte. |
| Le jeu d’origine reconnaît-il la carte ? | Le journal du jeu confirme le chargement des cartes générées. |
| Le jeu affiche-t-il la différence à F7 ? | Deux captures prises depuis le même point montrent le passage et le mur. |
| Le détour existe-t-il ? | Le contrôle de trajet sur la grille trouve un chemin de 15 déplacements par F4. |
| Le joueur est-il bloqué au même endroit ? | L’essai à pied reste à faire lors d’une répétition manuelle. |

### Résultats mesurés

Les **38 tests automatisés** ont réussi. Cinq couvrent le labyrinthe, notamment la relecture complète, les répétitions et les fichiers incomplets. Les 33 autres portent sur le lecteur de replays. [Tests du labyrinthe](tests/test_maze.py) · [Tests du lecteur](tests/test_dmo_parser.py)

Le jeu d’origine a chargé les deux cartes du passage F7 depuis le point (14, 34). Le journal indique 50 ms pour lire la première, puis 3 ms pour la seconde. Deux autres plans générés ont été préparés en 29,4 ms et 16,2 ms, puis lus par le jeu en 35 ms et 15 ms. Les mesures ont été faites sur une machine équipée d’un Intel HD Graphics 520. [Relevé de validation](evidence/showcase/validation.json)

Ces temps mesurent la construction du fichier et la lecture interne par le jeu. Les captures confirment le rendu. Les essais automatisés de déplacement n’ont pas permis de vérifier de façon fiable le passage à pied.

<!-- page -->

## Ce que je retiens de cette enquête

Au début, je peux seulement montrer deux images et demander pourquoi le couloir a changé. À la fin, je peux désigner une case sur le dessin, retrouver les octets qui la couvrent et montrer où le jeu les interprète. Si quelqu’un conteste l’explication, nous avons un fichier et une expérience à examiner ensemble.

### Pourquoi le LLM et REA sont utiles ensemble

Le modèle aide à formuler plusieurs lectures possibles et à choisir une question précise. REA permet de soumettre cette question à des outils qui voient réellement l’exécutable. Le retour de Ghidra donne au modèle une nouvelle matière à expliquer et à la personne qui mène l’enquête un résultat qu’elle peut vérifier. Dans ce projet, la boucle se termine lorsque le fichier écrit par Python donne l’effet prédit dans le jeu.

### Où je placerais la prochaine vérification

Je referais l’essai à pied depuis le même départ dans les deux cartes. Je garderais le cadrage, la direction et le trajet identiques jusqu’à F7. Cela ajouterait une observation sur la collision à celles déjà acquises sur le contenu du fichier et l’affichage du mur.

### Trois réponses que je peux défendre à l’oral

- **Qu’ai-je réalisé ?** Un éditeur de cartes compatibles, un lecteur de replays et une scène fictive lisible par le jeu.
- **Où REA intervient-il ?** Dans l’analyse de l’exécutable, notamment pour relier le chargeur de cartes à la fonction qui développe les répétitions.
- **Quelle est ma meilleure vérification ?** Elle combine une relecture indépendante des 4 096 cases et les deux captures prises au même point.

Les annexes qui suivent regroupent les adresses, les commandes et les références permettant de reproduire ces vérifications.

<!-- page -->

## Annexe A · Repères du binaire et du replay

### Identification de l’exécutable

AssaultCube 1.3.0.2 est un exécutable Windows PE 32 bits. Son empreinte SHA-256 est `5b588e6ff7710fa0170553506a50bfa14750ccb438a154e4ea0e0b1ba621cefb`. [Analyse détaillée](evidence/technical/REPORT.md) · [Index REA](evidence/phase2/dossier-index.json)

| Champ du joueur | Position en octets |
| --- | --- |
| Coordonnées x, y, z | `0x004`, `0x008`, `0x00C` |
| Santé | `0x0EC` |
| Armure | `0x0F0` |
| Adresse de l’arme sélectionnée | `0x364` |

La table des armes commence à `0x0056BCC0`. Les 936 octets lus via REA correspondent à la lecture directe de l’exécutable. Dans la simulation, un impact de 22 points sans perforation laisse 87 points de santé et 91 d’armure à partir de 100 dans chaque catégorie. [Table des armes](evidence/phase2/gun-table-independent.json) · [Calcul des dégâts](evidence/phase2/playerstate-damage.c)

### Structure du replay

La marque `ASSAULTCUBE_DEMO` ouvre un en-tête décompressé de 428 octets. Les fonctions situées à `0x00497E10` et `0x00498990` utilisent cette taille. Chaque bloc ordinaire contient un temps, un numéro de canal et une taille sur quatre octets chacun. Le canal 0 transporte les positions et le canal 1 les messages. [Fonction de lecture](evidence/phase2/demo-playback-setup.c) · [Validation du lecteur](evidence/phase3/validation.json)

### Les octets au centre de F7

Pour la case (30, 34), le plan ouvert utilise `FF 27` à la position 1 954 et reprend le type `04` à la position 1 945. Le plan fermé utilise `FF 03` à la position 1 991 et reprend le type `00` à la position 1 988. Ces positions se comptent depuis le début du fichier décompressé. [Preuves pour F7](evidence/showcase/map-evidence.md)

<!-- page -->

## Annexe B · Reproduire la démonstration

1. Depuis le dossier du projet, lancer `python -m showcase.maze`.
2. Générer le premier niveau et tenter le trajet direct à travers F7.
3. Revenir à l’éditeur, fermer F7 et générer une seconde carte.
4. Recharger la carte dans le jeu, reprendre le même trajet et essayer le détour par F4.
5. Comparer la case F7 dans les deux fichiers avec **Show evidence**.
6. Pour montrer l’autre expérience, ouvrir le replay avec `/demo ese_choreography`.

Pour vérifier l’ensemble avec Python, exécuter `python -B -m unittest discover -s tests -q`. Les fichiers générés portent des noms distincts, ce qui permet de conserver le plan avant et après la modification.

Dans la fenêtre de l’éditeur, **Build level** écrit la carte et **Launch level** l’ouvre. Si le jeu fonctionne déjà, coller la commande `/loadmap` copiée par l’éditeur. **Show evidence** affiche les données de la case sélectionnée. [Guide de l’éditeur](showcase/README.md)

### Documents de référence

- [Dossier de preuves du chargement des cartes](evidence/showcase/map-evidence.md)
- [Vérifications et mesures sur le poste](evidence/showcase/validation.json)
- [Rapport technique initial](evidence/technical/REPORT.md) · [Lecteur Python de replays](dmo_parser.py)
- [Chargeur et décodeur des cartes dans le code source](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/worldio.cpp)
- [Déclaration de l’en-tête des cartes](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/world.h)
- [Documentation de l’éditeur AssaultCube](https://assault.cubers.net/docs/mapediting2.html)

L’expérience suit une seule case du dessin jusqu’à son affichage dans le jeu. Le résultat s’appuie sur la comparaison des deux fichiers, les instructions examinées avec REA et les deux vues prises dans AssaultCube.
Les liens vers les preuves utilisent les dossiers du projet. Pour les suivre depuis le PDF, conserver le rapport dans le dossier `output` à côté de l’arborescence fournie.
