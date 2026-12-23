## Résumé

Ce rapport présente un mini-projet de rétro-ingénierie mené sur l’exécutable Windows du jeu libre AssaultCube 1.3.0.2. Nous y étudions comment un assistant fondé sur un grand modèle de langage (LLM), guidé par la compétence **REA** (*Reverse Engineer Anything*) et relié par le protocole **MCP** à un serveur d’analyse **Ghidra**, peut aider à comprendre un programme dont on ne possède que le binaire.

La première partie expose les notions nécessaires : la rétro-ingénierie, ce que la compilation efface, l’analyse statique et dynamique, Ghidra et le fonctionnement d’un décompilateur. La deuxième partie explique ce qu’est un LLM, pourquoi il ne suffit pas seul, et comment les agents et le protocole MCP lui donnent accès à de vrais outils. La troisième partie décrit REA : la compétence, le serveur, la méthode d’enquête qu’ils imposent et leur modèle de preuves traçables.

La dernière partie rend compte de notre travail : l’installation et la validation du serveur Ghidra pour REA, l’import et l’auto-analyse de l’exécutable (3 416 fonctions, 3 927 chaînes), puis six résultats : l’identification du binaire, la structure du joueur, la table des armes, la logique de tir, le calcul des dégâts, et les formats des replays (`.dmo`) et des cartes (`.cgz`). Pour prouver notre compréhension, nous avons construit trois outils Python : un lecteur de replays, un éditeur de labyrinthes dont les cartes s’ouvrent dans le jeu d’origine, et un générateur de replay synthétique. Les 38 tests automatisés réussissent, et le jeu d’origine accepte les fichiers produits.

**Mots-clés :** rétro-ingénierie, décompilation, Ghidra, grand modèle de langage, agent, Model Context Protocol, REA, AssaultCube, format de fichier.

<!-- toc -->

# 1. Introduction

## 1.1 Contexte et problématique

Un programme distribué sous forme d’exécutable ne contient plus ce qui le rendait lisible pour ses auteurs : noms de variables, structures de données, commentaires. Pourtant, il faut souvent comprendre ce qu’il fait : pour lire un format de fichier non documenté, analyser un logiciel suspect, maintenir un outil dont le code source est perdu ou créer un logiciel compatible. C’est l’objet de la **rétro-ingénierie**.

Ce travail est long et demande une grande expertise. Les **grands modèles de langage** (LLM) savent expliquer du code, reconnaître des motifs et écrire des scripts, mais ils ne voient pas le binaire et peuvent affirmer avec assurance des choses fausses. Notre question est donc la suivante :

> Comment un assistant LLM, équipé de la compétence REA et relié à un serveur Ghidra, peut-il nous aider à comprendre un exécutable de manière **fiable et vérifiable** ?

## 1.2 Objectifs

Nous nous sommes fixé six objectifs :

1. installer et valider la chaîne d’analyse REA + Ghidra ;
2. identifier l’exécutable : format, architecture, compilateur, bibliothèques ;
3. retrouver la structure du joueur et des armes en mémoire ;
4. expliquer le tir, la dispersion, le recul et le calcul des dégâts ;
5. spécifier les formats des replays (`.dmo`) et des cartes (`.cgz`) ;
6. construire des outils Python qui prouvent cette compréhension.

Le dernier objectif sert de critère de réussite : **comprendre un format, c’est pouvoir l’écrire**, et le jeu d’origine doit accepter les fichiers produits.

## 1.3 Cadre et organisation du rapport

Le travail est pédagogique et reste local : analyse **statique** de l’exécutable, sans débogueur attaché au jeu, sans injection, sans triche et sans multijoueur. L’exécutable n’a jamais été modifié ; son empreinte SHA-256 a été vérifiée avant et après l’analyse.

Les chapitres 2 à 4 présentent les notions (rétro-ingénierie, IA, REA). Les chapitres 5 à 8 décrivent la mise en œuvre, les résultats, les outils et leur validation. Le chapitre 9 discute les limites, le chapitre 10 conclut. Les références sont numérotées entre crochets, par exemple [1].

# 2. La rétro-ingénierie logicielle

## 2.1 Définition

Chikofsky et Cross ont proposé la définition de référence : la rétro-ingénierie est « le processus d’analyse d’un système visant à identifier ses composants et leurs relations, et à en créer des représentations sous une autre forme ou à un niveau d’abstraction plus élevé » [1].

L’ingénierie directe va de l’idée vers le produit : on spécifie, on programme, on compile. La rétro-ingénierie suit le chemin inverse : elle part du produit fini, ici un exécutable, et remonte vers son comportement, sa structure, puis une spécification. Son but est de **comprendre**, pas de copier [2].

La démarche ressemble à celle des sciences expérimentales :

| Étape | Exemple dans notre projet |
| --- | --- |
| Observer | Deux cartes presque identiques s’affichent différemment dans le jeu. |
| Supposer | Un octet particulier du fichier code une répétition de cases. |
| Prédire | Si cette hypothèse est juste, le décodeur du jeu doit lire un compteur puis copier une case. |
| Vérifier | Lire la fonction dans Ghidra, puis écrire une carte et la charger dans le jeu. |

## 2.2 Usages et cadre légal

La rétro-ingénierie sert dans de nombreux domaines :

- **Interopérabilité** : lire ou écrire un format fermé, créer un outil compatible. Notre lecteur de replays en est un exemple.
- **Sécurité** : analyser un logiciel malveillant, rechercher et corriger une vulnérabilité, auditer un binaire.
- **Maintenance** : comprendre un logiciel dont le code source est perdu, migrer d’anciens formats.
- **Préservation** : faire revivre un logiciel ancien. OpenRCT2, par exemple, réimplémente le jeu *RollerCoaster Tycoon 2* [19].
- **Vérification** : comparer deux versions d’un programme ou vérifier qu’il fait ce qu’il annonce.
- **Enseignement** : comprendre le compilateur, la mémoire, les conventions d’appel et le C++ compilé.

En Europe, la directive 2009/24/CE sur la protection juridique des programmes d’ordinateur autorise, à son article 6, la décompilation lorsqu’elle est indispensable pour obtenir les informations nécessaires à l’interopérabilité [17]. Notre projet porte sur un jeu libre dont le code source est public, dans un cadre pédagogique, local et hors ligne.

## 2.3 De la source au binaire : ce que la compilation efface

Pour comprendre la difficulté, il faut suivre ce que fait un compilateur. La figure 1 en donne un exemple illustratif.

<figure><img src="evidence/showcase/figures/rapport/fig-compilation.png" alt="Chaîne de compilation"><figcaption>Figure 1. Du code C++ au fichier exécutable. Exemple illustratif : la traduction réelle dépend du compilateur et des options d’optimisation.</figcaption></figure>

Une ligne lisible comme `player->health -= dmg;` devient une instruction x86 qui soustrait une valeur à l’adresse `ESI + 0xEC`, puis six octets de code machine. À la fin, le fichier exécutable au format PE (*Portable Executable*) [15] ne contient plus :

- les noms des variables, des fonctions et des classes ;
- les types et les structures de données ;
- les commentaires et l’organisation en fichiers ;
- les boucles et les conditions, devenues de simples sauts.

En revanche, il contient toujours les instructions exactes, les constantes, les chaînes de caractères, la liste des bibliothèques importées et certaines métadonnées, comme les en-têtes PE ou les informations de type du C++ (RTTI). Le travail du rétro-ingénieur consiste à **reconstruire ce qui a été perdu à partir de ce qui reste**.

## 2.4 Analyse statique et analyse dynamique

| Critère | Analyse statique | Analyse dynamique |
| --- | --- | --- |
| Principe | Lire le binaire sans l’exécuter | Observer le programme pendant son exécution |
| Outils | Désassembleur, décompilateur : Ghidra, IDA, Binary Ninja | Débogueur (x64dbg, WinDbg), traceurs, Frida |
| Avantages | Couvre tout le code ; aucun risque ; reproductible | Valeurs réelles ; comportement concret |
| Limites | Types et valeurs devinés ; chemins complexes | Ne voit que les chemins exécutés ; protections anti-débogage |

Nous avons choisi l’**analyse statique** avec Ghidra. Pour valider nos conclusions sans attacher de débogueur au jeu, nous avons écrit des fichiers (cartes, replays) et observé si le jeu d’origine les lisait comme prévu. C’est une validation par l’expérience, qui ne touche pas au processus.

## 2.5 Les outils du rétro-ingénieur

| Outil | Exemples | Rôle |
| --- | --- | --- |
| Éditeur hexadécimal | HxD, ImHex | Voir et comparer les octets bruts d’un fichier |
| Désassembleur | objdump, Ghidra | Traduire le code machine en instructions assembleur |
| Décompilateur | Ghidra, IDA + Hex-Rays, Binary Ninja | Reconstruire un pseudo-code proche du C |
| Débogueur | x64dbg, WinDbg, GDB | Exécuter pas à pas, lire la mémoire (non utilisé ici) |
| Outils de format | PE-bear, pefile, REA | Lire en-têtes, sections, imports, RTTI |
| Scripts | Python | Vérifications indépendantes, parseurs, générateurs |

## 2.6 Ghidra

Ghidra est un framework de rétro-ingénierie développé par la NSA et publié en open source en 2019 sous licence Apache 2.0 [5]. Il est écrit en Java, avec un décompilateur natif en C++. Il prend en charge de nombreuses architectures (x86, x64, ARM, MIPS, PowerPC…) et formats (PE, ELF, Mach-O…) [4].

Une analyse Ghidra suit cinq étapes :

1. **Import** : le *loader* lit l’en-tête du fichier pour déterminer l’architecture, les sections et les imports.
2. **Auto-analyse** : des analyseurs découvrent les fonctions, les références croisées, les chaînes et les types.
3. **Désassemblage** : chaque octet de code devient une instruction.
4. **Décompilation** : les instructions deviennent du pseudo-C.
5. **Annotation** : l’analyste renomme, type et commente.

Ghidra possède un **mode headless**, sans interface graphique, piloté par des scripts. C’est ce mode que REA utilise dans notre projet.

## 2.7 Comment fonctionne la décompilation

La figure 2 suit une instruction réelle de notre exécutable, à l’adresse `0x0047FB09`, qui lit la santé du joueur.

<figure><img src="evidence/showcase/figures/rapport/fig-decompilation.png" alt="Étapes de la décompilation"><figcaption>Figure 2. Les étapes de la décompilation, appliquées à une instruction réelle d’ac_client.exe.</figcaption></figure>

Le décompilateur traduit d’abord chaque instruction dans un langage intermédiaire indépendant du processeur, le **P-code** [21]. Il construit ensuite le **graphe de flot de contrôle**, c’est-à-dire les blocs de code reliés par des sauts, et analyse le **flot de données** pour savoir quelle valeur dépend de quelle autre. Enfin, il structure ces blocs en `if`, `while` et `for`, une technique formalisée dès les travaux de Cifuentes [3].

Le résultat reste une **hypothèse lisible**. Les noms sont génériques (`FUN_004c7200`, `iVar6`, `param_1`), les types sont devinés et les structures C++ apparaissent comme de simples décalages. Dans notre projet, Ghidra présentait par exemple un cast `char` trompeur pour la santé ; l’instruction `MOV ECX, dword ptr [ESI + 0xEC]` montre qu’il s’agit d’un **entier de 32 bits**. Le pseudo-code oriente la lecture ; l’assembleur tranche.

# 3. L’intelligence artificielle au service de la rétro-ingénierie

## 3.1 Les grands modèles de langage

Un grand modèle de langage est un réseau de neurones de type **Transformer** [6], entraîné sur d’immenses corpus de texte et de code. Il découpe le texte en **tokens** (mots, morceaux de mots, symboles) et, à chaque étape, estime quels tokens peuvent suivre compte tenu de tout le contexte. Il en choisit un, l’ajoute et recommence. À grande échelle apparaissent des capacités de raisonnement, d’écriture de code et d’explication [7].

<figure><img src="evidence/showcase/figures/rapport/fig-tokens.png" alt="Figure 3"><figcaption>Figure 3. Découpage d’une phrase en tokens, puis probabilités du token suivant (valeurs illustratives).</figcaption></figure>

Le point essentiel pour nous est que **le contexte guide la réponse**. Si l’on fournit au modèle le vrai code décompilé du jeu, ses explications s’appuient sur ce code plutôt que sur sa mémoire.

## 3.2 Atouts et limites pour la rétro-ingénierie

| Atouts | Limites quand il est seul |
| --- | --- |
| Connaît les idiomes x86 et les conventions des compilateurs | Ne voit pas le binaire : sans outil, il invente (hallucination) |
| Reconnaît des formats : gzip `1F 8B`, PE `MZ`, compression RLE | Répond avec la même assurance, qu’il ait raison ou tort |
| Propose des hypothèses et des noms parlants | Contexte limité : impossible de lire 1,6 Mo de code machine |
| Écrit rapidement des scripts de vérification | Ne peut pas prouver ce qu’il affirme |
| Explique un pseudo-code obscur en langage clair | Peut confondre deux versions d’un même logiciel |

Des travaux de recherche confirment ce potentiel : LLM4Decompile entraîne des modèles à décompiler du code binaire [12], et Pearce et ses collègues ont évalué la capacité des LLM à répondre à des questions de rétro-ingénierie [13]. Ces mêmes travaux soulignent que les réponses doivent être vérifiées. La solution que nous avons suivie consiste à donner au LLM des **outils** qui lisent vraiment le binaire, et à exiger des **preuves**.

## 3.3 Des chatbots aux agents

Un **agent** est un LLM capable d’appeler des outils et d’enchaîner plusieurs étapes. Les travaux ReAct [8] et Toolformer [9] ont montré l’intérêt de cette boucle : le modèle **raisonne** et choisit la prochaine question, **agit** en appelant un outil, puis **observe** le résultat réel, qui revient dans son contexte.

<figure><img src="evidence/showcase/figures/rapport/fig-agent.png" alt="Boucle d’un agent"><figcaption>Figure 4. La boucle raisonner – agir – observer, illustrée par un extrait réel de notre enquête sur le chargement des cartes.</figcaption></figure>

Dans notre projet, pour savoir où le jeu lit ses cartes, l’agent a recherché le message de chargement de carte parmi les chaînes (adresse `0x005541C0`), suivi sa référence vers le chargeur (`0x004B7CF6`), décompilé ce chargeur, puis la fonction qu’il appelle (`0x004B6540`). Chaque étape s’appuie sur un résultat observé dans le binaire.

## 3.4 Le protocole MCP

Pour qu’un agent appelle un outil, il faut un langage commun. Le **Model Context Protocol** (MCP) est un protocole ouvert publié par Anthropic en novembre 2024 [10]. Sa documentation le compare à « un port USB-C pour les applications d’IA » : un standard unique pour brancher des outils sur des modèles.

<figure><img src="evidence/showcase/figures/rapport/fig-mcp.png" alt="Architecture MCP"><figcaption>Figure 5. Un client MCP (l’agent) dialogue avec un serveur MCP (REA), qui pilote des moteurs d’analyse locaux.</figcaption></figure>

Un serveur MCP déclare ses outils avec un nom, une description et un schéma JSON de paramètres. Le client les découvre (`tools/list`) puis les appelle (`tools/call`) ; les messages suivent JSON-RPC, sur l’entrée-sortie standard ou HTTP. Voici l’appel réel qui a ouvert l’exécutable du jeu dans Ghidra :

```json
{ "method": "tools/call",
  "params": {
    "name": "open_binary",
    "arguments": {
      "path": "...\\AssaultCube 1.3.0.2\\bin_win32\\ac_client.exe",
      "provider_id": "ghidra" } } }
```

# 4. REA — Reverse Engineer Anything

## 4.1 Présentation

REA est un projet open source composé de deux éléments complémentaires [11] :

- **le serveur REA**, distribué sous forme de paquet npm (`rea-agents`, version 6.9.0 dans notre projet) et exécuté sous Node.js. C’est un serveur MCP qui expose environ 255 outils d’analyse et pilote des moteurs comme Ghidra, IDA, JADX ou Binwalk. Il enregistre chaque résultat sous forme de preuve ;
- **la compétence REA**, un fichier d’instructions `SKILL.md` (version 62) accompagné de guides de référence. L’agent la charge lorsque la tâche l’exige ; elle lui indique quel outil choisir, dans quel ordre, et quelles règles de preuve respecter.

<figure><img src="evidence/showcase/figures/rapport/fig-rea-hub.png" alt="Figure 6"><figcaption>Figure 6. Le serveur REA au centre de plusieurs moteurs d’analyse ; dans notre projet, seul Ghidra est utilisé.</figcaption></figure>

Le serveur donne à l’agent les moyens d’agir ; la compétence lui donne la méthode. REA couvre bien plus que les exécutables Windows : binaires natifs (PE, ELF, Mach-O), applications .NET, applications Android, applications Electron et JavaScript, firmware, WebAssembly, captures réseau et applications Python empaquetées.

## 4.2 Qu’est-ce qu’une compétence ?

Une **compétence** (*skill*) est un dossier d’instructions que l’agent charge seulement lorsque la tâche le demande [20]. Elle transforme un modèle généraliste en spécialiste. La compétence REA s’organise en cinq grands blocs :

| Bloc | Contenu |
| --- | --- |
| Router la cible | Choisir le premier outil selon la cible : exécutable PE → `open_binary` avec Ghidra ; APK → outil Android ; archive ASAR → analyse JavaScript. |
| Se connecter | Ne lancer de diagnostic que si nécessaire ; en cas de problème, diagnostiquer la cause réelle et réparer avec `rea doctor`. |
| Planifier | Transformer la demande en liste de questions et de preuves attendues. |
| Prouver | Citer les identifiants de preuve, conserver les limites et les inconnues. |
| Terminer | Fermer le binaire, exporter les preuves, résumer les résultats en langage clair. |

Sans la compétence, le modèle aurait les outils mais pas la méthode ; sans le serveur, il aurait la méthode mais aucun moyen de l’appliquer.

## 4.3 La méthode d’enquête

Pour les enquêtes qui couvrent plusieurs sujets, la compétence impose une démarche en sept étapes. Le tableau suivant montre comment nous l’avons appliquée.

| # | Règle de la compétence REA | Application dans notre projet |
| --- | --- | --- |
| 1 | Transformer la demande en checklist de questions | Identité du binaire, joueur, armes, dégâts, replays, cartes |
| 2 | Inspecter la session et réutiliser l’analyse existante | Une seule auto-analyse Ghidra (721 s), réutilisée ensuite |
| 3 | Partir du plus petit aperçu utile et suivre chaque question | Chaîne → référence croisée → fonction → pseudo-code |
| 4 | Lire les ressources avec des parseurs adaptés | En-têtes PE, imports, RTTI, octets de la table des armes |
| 5 | Corroborer avec le bon type de preuve | Assembleur pour les tailles, lecture Python, source officielle |
| 6 | Découper en questions indépendantes | Joueur, armes, replays et cartes traités séparément |
| 7 | Tenir un registre des conclusions | Chaque résultat lié à un identifiant de preuve |

Avant de conclure, la compétence demande de revenir à la checklist et de marquer chaque question comme répondue, partielle ou non résolue. Le tableau de validation du chapitre 8 applique cette règle.

## 4.4 Le modèle de preuves

Chaque résultat d’un outil REA devient un **enregistrement de preuve** (*Evidence*) avec un identifiant unique. Voici un extrait réel : la décompilation de la fonction qui décode le terrain des cartes ([fichier complet](evidence/showcase/decoder-ghidra.json)).

<figure><img src="evidence/showcase/figures/rapport/fig-evidence.png" alt="Figure 7"><figcaption>Figure 7. Un enregistrement de preuve REA réel, annoté. L’identifiant complet est ev_d71f15e3937f415c782077717c72a50525cc8cf4acd1ea13c547f71b42fe605f.</figcaption></figure>

Cet enregistrement indique sur quel fichier porte la preuve (son empreinte SHA-256), quel moteur l’a produite et dans quelle version, quelle opération a été demandée et avec quels paramètres. Les preuves conservent aussi leurs **limites** et leurs **inconnues** : par exemple, un inventaire de fonctions est marqué « couverture exhaustive inconnue ». Elles s’exportent dans un *bundle* ; le nôtre contient 40 enregistrements ([bundle](evidence/phase2/rea-evidence-bundle.json)). Ainsi, chaque affirmation de ce rapport renvoie à une preuve qu’un tiers peut vérifier.

## 4.5 Pourquoi REA est puissant

<figure><img src="evidence/showcase/figures/rapport/fig-harvey.png" alt="Figure 8"><figcaption>Figure 8. Comparaison d’un LLM seul, de Ghidra seul et de l’agent équipé de REA. Disque plein : oui ; demi-disque : partiel ; cercle vide : non.</figcaption></figure>

En résumé, le LLM apporte l’intuition et la vitesse, Ghidra apporte la vérité du binaire, et REA relie les deux en gardant la trace de chaque résultat. L’analyste reste indispensable : il choisit les questions, contrôle les conclusions et décide de ce qui est prouvé.

## 4.6 Architecture de notre chaîne d’analyse

<figure><img src="evidence/showcase/figures/rapport/fig-architecture.png" alt="Architecture de la chaîne d’analyse"><figcaption>Figure 9. La chaîne d’analyse du projet : de la question de l’équipe jusqu’à l’exécutable, puis le retour des preuves vers le rapport et les outils.</figcaption></figure>

L’équipe pose une question. **Codex**, l’agent LLM utilisé, charge la compétence REA et choisit les outils. Il communique en MCP, par l’entrée-sortie standard, avec le serveur REA (Node.js 24.22.3). REA lance **Ghidra 12.2** en mode headless, avec le JDK Temurin 25. Ghidra analyse `ac_client.exe`, qui n’est jamais modifié. Les résultats remontent sous forme de preuves JSON, sont rangés dans un bundle, puis servent à rédiger le rapport technique et à construire les outils Python, qui fonctionnent ensuite sans REA ni Ghidra.

# 5. Mise en œuvre : le serveur Ghidra pour REA

## 5.1 La cible : AssaultCube 1.3.0.2

AssaultCube est un jeu de tir à la première personne libre et gratuit, fondé sur le moteur Cube. Nous avons analysé la version Windows 1.3.0.2 ; son exécutable `ac_client.exe` fait 1 631 744 octets. Nous l’avons choisi pour trois raisons :

- son **code source est public** [14] : il permet de vérifier nos interprétations, sans être pris pour une preuve absolue sur le binaire exact ;
- il se joue **en local et hors ligne**, sans serveur tiers ;
- il manipule des **formats de fichiers** intéressants : l’exécutable contient les règles, les cartes `.cgz` décrivent les niveaux, et les replays `.dmo` enregistrent des événements datés.

## 5.2 Installation et configuration (phase 1)

Le diagnostic initial montrait que REA 6.9.0 était déjà enregistré auprès de Codex, mais que Ghidra et Java étaient absents (`GHIDRA_INSTALL_DIR` et `JAVA_HOME` non définis). Nous avons procédé en cinq étapes ([guide détaillé](evidence/technical/PHASE1_SETUP.md)) :

1. **Téléchargement** de Ghidra 12.2 PUBLIC et du JDK Temurin 25.0.5, la version de Java exigée par cette version de Ghidra. Les empreintes SHA-256 des archives ont été vérifiées avant extraction ([manifeste](evidence/phase1/download-manifest.json)).
2. **Configuration** : deux variables d’environnement, réservées au serveur REA, ont été ajoutées dans `config.toml` après sauvegarde du fichier. Aucune variable système n’a été modifiée.
3. **Vérification** avec `rea doctor --client codex --provider ghidra --json` : 12 contrôles sur 12 réussis, notamment Node.js, la version de Ghidra, le lanceur headless, le décompilateur natif Windows x64, le JDK et l’enregistrement auprès de Codex ([diagnostic](evidence/phase1/doctor-ghidra.json)).
4. **Test du lanceur headless** : Ghidra démarre sans interface graphique ([sortie](evidence/phase1/headless-startup.txt)).
5. **Reconnexion** du client pour que le serveur REA charge la nouvelle configuration.

```toml
[mcp_servers.rea.env]
GHIDRA_INSTALL_DIR = '...\rea-tools\ghidra_12.2_PUBLIC'
JAVA_HOME          = '...\rea-tools\jdk-25.0.5+8'
```

## 5.3 Import et auto-analyse (phase 2)

L’agent a appelé l’outil `open_binary`. REA a lancé Ghidra en mode headless, qui a importé le fichier PE et exécuté l’auto-analyse par défaut, sans désactiver aucun analyseur.

Le premier démarrage a dépassé le délai de 330 secondes. Nous avons porté ce budget à 900 secondes. Lors de la tentative suivante, le délai du client a expiré, mais la tentative toujours en cours a été conservée et sa réponse récupérée, plutôt que de lancer une analyse en double. Ghidra a signalé une analyse réussie, avec 721 secondes de temps d’analyse ([journal](evidence/phase2/ghidra-analysis.log)).

| Mesure | Valeur |
| --- | --- |
| Fonctions découvertes | 3 416 |
| Chaînes de caractères définies | 3 927 |
| Bibliothèques (DLL) importées | 13 |
| Temps d’analyse Ghidra | 721 s |
| Preuves exportées | 40 |

REA a aussi signalé ses limites : l’analyse des paramètres a expiré pour la fonction `FUN_00482390`, et Ghidra 12.2 a été accepté alors que le pont de REA avait été vérifié avec la version 12.1.4. Ces comptes sont des résultats de découverte : ils ne garantissent pas que toutes les fonctions ont été trouvées.

# 6. Résultats de l’analyse

## 6.1 Identification de l’exécutable

| Propriété | Valeur observée |
| --- | --- |
| Format | PE32 : exécutable Windows 32 bits, processeur x86 |
| SHA-256 | `5b588e6ff7710fa0170553506a50bfa14750ccb438a154e4ea0e0b1ba621cefb` |
| Base et point d’entrée | image chargée en `0x00400000`, entrée en `0x0042E5F3` |
| Compilateur | Microsoft Visual C++ (éditeur de liens 14.31), RTTI C++, tables virtuelles |
| Date COFF | 25 mars 2022 (métadonnée déclarée, non authentifiée) |
| Sections | `.text`, `.rdata`, `.data`, `_RDATA`, `.rsrc` |
| Bibliothèques | SDL2 (fenêtre, entrées), OpenGL (rendu), OpenAL/Vorbis (son), Winsock (réseau), zlib (compression) |

<figure><img src="evidence/showcase/figures/rapport/fig-pe.png" alt="Figure 11"><figcaption>Figure 10. Organisation du fichier ac_client.exe sur disque, à l’échelle : le code (.text) occupe près des trois quarts du fichier.</figcaption></figure>

Les imports de zlib (`inflateInit2_`, `deflateInit2_`, `crc32`) nous ont orientés vers les fichiers compressés : replays et cartes. Un import prouve une dépendance déclarée, pas que chaque fonction est effectivement appelée ([en-têtes](evidence/phase2/pe-header-independent.json), [imports](evidence/phase2/pe-imports.json)).

## 6.2 Méthode de navigation et catégories de preuves

Dans un binaire de plus de 3 400 fonctions sans noms, il faut des points d’entrée. Notre méthode part d’une **chaîne de caractères** liée au sujet (un message de chargement, le nom d’une arme). Les **références croisées** indiquent la fonction qui l’utilise ; on la **décompile** ; on lit l’**assembleur** lorsqu’un type ou une taille est ambigu ; on relit les **octets** directement dans le fichier avec Python ; enfin, on compare avec le **code source officiel** de la même version.

Nous avons distingué trois catégories de preuves, qui ne doivent jamais être confondues :

| Catégorie | Ce qu’elle établit | Sa limite |
| --- | --- | --- |
| Preuve REA (canonique) | Ce que Ghidra a renvoyé pour ce binaire et cette adresse | Types et flot de contrôle parfois inférés |
| Lecture binaire indépendante | Octets exacts du fichier, valeurs de tables, RTTI | Vérification locale, sans identifiant REA |
| Code source officiel | Noms, sémantique du protocole, structures | Ne prouve pas que le binaire vient exactement de ce code |

## 6.3 La structure du joueur

En C++, un objet est un bloc de mémoire dans lequel chaque champ se trouve à un **décalage** fixe. Nous avons retrouvé les champs suivants dans l’objet joueur (`playerent`) :

| Décalage | Taille | Signification | Preuve principale |
| --- | --- | --- | --- |
| `0x000` | 4 | Pointeur de table virtuelle | RTTI, appels virtuels |
| `0x004`–`0x00C` | 3 × 4 | Position x, y, z (float) | La fonction de tir copie l’origine du tir |
| `0x010`–`0x018` | 3 × 4 | Vitesse x, y, z (float) | Additions flottantes de la physique |
| `0x0E8` | 4 | Seconde table virtuelle (`playerstate`) | RTTI et thunk d’ajustement |
| `0x0EC` | 4 | Santé (entier 32 bits) | Instruction en `0x0047FB09` |
| `0x0F0` | 4 | Armure (entier 32 bits) | Instruction en `0x0047FB4E` |
| `0x364` | 4 | Adresse de l’arme sélectionnée | Fonctions de propriété et de sélection |

<figure><img src="evidence/showcase/figures/rapport/fig-memory.png" alt="Figure 12"><figcaption>Figure 11. Carte mémoire partielle de l’objet joueur, preuve par l’assembleur et héritage multiple révélé par le RTTI.</figcaption></figure>

La taille des champs santé et armure est établie par l’assembleur ([fichier](evidence/phase2/player-properties.asm.txt)) :

```text
0x0047FB09: MOV ECX, dword ptr [ESI + 0xEC]    ; santé
0x0047FB4E: MOV ECX, dword ptr [ESI + 0xF0]    ; armure
```

Les métadonnées RTTI montrent en outre un **héritage multiple** [18] : `playerent` hérite de `dynent`/`physent` au décalage 0 et de `playerstate` au décalage `0xE8`. Une petite fonction d’ajustement (*thunk*), en `0x0041C514`, soustrait justement `0xE8` au pointeur `this` avant d’appeler le destructeur en `0x0041C240`, ce qui confirme cette organisation de façon indépendante ([résumé RTTI](evidence/phase2/rtti-summary.md)).

La structure reste volontairement **partielle** : seuls les champs prouvés sont nommés, et les zones intermédiaires sont marquées comme inconnues.

## 6.4 La table des paramètres des armes

La table commence à l’adresse `0x0056BCC0`. Elle contient neuf fiches de 104 octets (`0x68`), une par arme ; la fonction de dégâts y accède en calculant `numéro_arme × 0x68`. Les 936 octets lus via REA ont été comparés un à un avec une lecture directe du fichier : ils sont identiques ([lecture indépendante](evidence/phase2/gun-table-independent.json)). Les noms des champs ont été attribués grâce à la déclaration du code source officiel [14].

| Paramètre | Pistolet-mitrailleur (ID 4) | Fusil d’assaut (ID 6) |
| --- | --- | --- |
| Temps de rechargement | 1 650 ms | 2 000 ms |
| Délai entre deux tirs | 80 ms | 120 ms |
| Dégâts de base | 16 | 22 |
| Perforation | 0 | 0 |
| Dispersion stockée | 45 | 18 |
| Recul stocké | 15 | 30 |
| Capacité du chargeur | 30 | 20 |
| Tir automatique | oui | oui |

<figure><img src="evidence/showcase/figures/rapport/fig-weapons.png" alt="Figure 13"><figcaption>Figure 12. Paramètres des deux armes, lus dans la table de l’exécutable (barres normalisées par paramètre).</figcaption></figure>

Du délai entre deux tirs, on déduit une cadence théorique de 60 000 / 80 = 750 coups par minute pour le pistolet-mitrailleur et 60 000 / 120 = 500 pour le fusil d’assaut. C’est une conséquence arithmétique, pas une mesure en jeu.

## 6.5 La logique de tir, de dispersion et de recul

La fonction de tir se trouve en `0x004C7200`. Sa sortie brute dans Ghidra est difficile à lire ([pseudo-code complet](evidence/phase2/gun-attack.c)) :

```c
iVar6 = (DAT_0057f10c - piVar3[0x7b]) - **(int **)((int)this + 0x18);
if (-1 < iVar6) {
  ...
  if (**(int **)((int)this + 0x14) != 0) {
    piVar3[0xdd] = (int)this;
    *(int *)((int)this + 0x1c) = *(int *)((int)this + 0x1c) + 1;
```

En suivant les décalages (`+0x14` : référence au chargeur, `+0x18` : référence au délai d’attente, `+0x1C` : compteur de tirs), nous en avons tiré l’interprétation simplifiée suivante :

```c
elapsed = now - owner_last_action - *gunwait;
if (elapsed < 0) return false;          // délai pas encore écoulé
*gunwait = 0;
if (attacking && *magazine != 0) {
    ++shots;                            // compteur de tirs consécutifs
    attackphysics(from, to);            // trajectoire, dispersion, recul
    *gunwait = info->attack_delay_ms;   // armer le délai suivant
    --*magazine;                        // consommer une balle
    return true;
}
```

La dispersion effective dépend du nombre de tirs consécutifs ([fusil](evidence/phase2/assault-dynspread.c), [pistolet-mitrailleur](evidence/phase2/subgun-dynspread.c)) :

<figure><img src="evidence/showcase/figures/rapport/fig-spread.png" alt="Figure 14"><figcaption>Figure 13. Dispersion effective selon le nombre de tirs consécutifs, pour le pistolet-mitrailleur (noir) et le fusil d’assaut (rouge).</figcaption></figure>

Pour le fusil, le recul de la caméra suit `min((tirs / 3)² + 2,5 ; 5)` : il augmente à chaque tir puis plafonne. La dispersion stockée dans la table ne suffit donc pas à décrire le comportement réel ; il faut lire le code qui l’utilise.

## 6.6 Le calcul des dégâts et de l’armure

La fonction `0x0041C130` applique les dégâts à un joueur ([pseudo-code](evidence/phase2/playerstate-damage.c)). Elle travaille sur la partie `playerstate` de l’objet : ses champs `this+4` et `this+8` correspondent à la santé (`+0xEC`) et à l’armure (`+0xF0`) de l’objet complet. Pour une armure `A` positive, le calcul peut s’écrire :

```text
si A <= 25 : ad = trunc(0,64 × A)
si A <= 50 : ad = trunc(0,68 × A) − 1
sinon      : ad = trunc(0,16 × A) + 25

perte_armure = trunc(ad × dégâts / 100)
absorbé      = trunc(perte_armure − perte_armure × perforation / 100)
perte_santé  = dégâts − absorbé
```

**Exemple.** Un tir de fusil d’assaut (22 points, perforation nulle) atteint un joueur qui a 100 de santé et 100 d’armure. Le coefficient vaut `ad = 0,16 × 100 + 25 = 41`. L’armure perd `trunc(41 × 22 / 100) = 9` points et la santé perd `22 − 9 = 13` points. Le joueur termine avec **87 de santé et 91 d’armure**.

<figure><img src="evidence/showcase/figures/rapport/fig-damage.png" alt="Figure 15"><figcaption>Figure 14. Répartition d’un tir de 22 points entre armure et santé, et état du joueur après le tir.</figcaption></figure>

Ce résultat a une conséquence directe pour notre lecteur de replays : le message `SV_DAMAGE` enregistre les **dégâts entrants**, alors que ses champs santé et armure décrivent l’état après réduction. Additionner ces dégâts donne donc des « dégâts entrants », pas la « santé perdue ». Sans cette analyse, la statistique aurait été mal nommée.

## 6.7 Le format des replays (.dmo)

<figure><img src="evidence/showcase/figures/rapport/fig-replay.png" alt="Structure d’un fichier replay"><figcaption>Figure 15. Structure d’un fichier replay d’AssaultCube, reconstituée à partir des fonctions de lecture et d’écriture du jeu.</figcaption></figure>

**Compression.** Le fichier est compressé en gzip [16] : le lecteur compilé en `0x0042B480` vérifie les octets `1F 8B` et la méthode `08`, et l’ouverture en `0x0042B6C0` utilise zlib en mode DEFLATE brut ([lecteur gzip](evidence/phase2/gzip-read-header.c)).

**En-tête.** Une fois décompressé, le fichier commence par un en-tête de **428 octets** :

| Position | Taille | Champ |
| --- | --- | --- |
| 0 | 16 | `ASSAULTCUBE_DEMO`, sans zéro final |
| 16 | 4 | Version du format (2) |
| 20 | 4 | Protocole (1300) |
| 24 | 80 | Description |
| 104 | 322 | Liste des joueurs |
| 426 | 2 | Alignement ajouté par le compilateur |
| 428 | — | Début du premier bloc |

Les champs déclarés totalisent 426 octets, mais les fonctions compilées de lecture (`0x00497E10`) et d’écriture (`0x00498990`) utilisent toutes deux `0x1AC`, soit **428 octets**. Un lecteur écrit à partir du seul code source se serait décalé de deux octets et aurait mal lu tout le reste du fichier.

**Blocs.** Chaque bloc commence par trois entiers de 4 octets : le temps en millisecondes, le canal et la longueur `N` des données qui suivent. Le canal 0 transporte les positions, le canal 1 les messages, le canal 2 les fichiers ([écriture des blocs](evidence/phase2/demo-frame-writer.c)). Un bloc final optionnel (temps −1, canal −1, longueur 88) contient un condensat Tiger de 24 octets et une signature de 64 octets ; notre lecteur reconnaît sa forme mais ne l’authentifie pas.

**Entiers des messages.** À l’intérieur des messages, les entiers utilisent un encodage compact, confirmé dans la fonction d’écriture en `0x0051DB60` ([assembleur](evidence/phase2/putint.asm.txt)) :

| Premier octet | Suite | Valeur | Taille totale |
| --- | --- | --- | --- |
| autre que `80`/`81` | — | entier signé 8 bits | 1 |
| `80` | 2 octets | entier signé 16 bits | 3 |
| `81` | 4 octets | entier signé 32 bits | 5 |

Par exemple, 127 s’écrit `7F`, et 128 s’écrit `80 80 00`. Le rapport technique détaille les autres encodages et la liste des messages décodés ([rapport technique](evidence/technical/REPORT.md)).

## 6.8 Le format des cartes (.cgz)

Ce résultat est au centre de notre démonstration. L’enquête a suivi trois adresses ([chaîne de preuves](evidence/showcase/map-evidence.md)) :

1. le message de chargement de carte se trouve en `0x005541C0` ;
2. sa référence mène au chargeur, en `0x004B7CF6`, qui vérifie la marque `ACMP` puis appelle `FUN_004B6540` ;
3. `FUN_004B6540` décode le terrain, une grille de 64 × 64 = 4 096 cases.

Voici un extrait de la sortie réelle de Ghidra obtenue via REA :

```c
else if (bVar10 == 0xff) {
  ...
  for (uVar9 = (uint)*pbVar12; uVar9 != 0; uVar9 = uVar9 - 1) {
    *(undefined4 *)param_2 = *(undefined4 *)pbVar8;
    ...
    param_2 = param_2 + 0x10;
  }
```

Quand le décodeur rencontre l’octet `0xFF`, il lit l’octet suivant comme un compteur, puis copie la case précédente (16 octets) autant de fois, en avançant de `0x10` à chaque copie. C’est une **compression par plages** (*run-length encoding*, RLE). Nous l’avons confirmé dans l’assembleur : le compteur est lu en `0x004B6899`, la case est recopiée par les instructions de `0x004B68A0` à `0x004B68AF`, et le compteur diminue en `0x004B68AC`.

<figure><img src="evidence/showcase/figures/rapport/fig-rle.png" alt="Figure 16"><figcaption>Figure 16. Décodage réel des octets qui couvrent F7 dans les deux cartes. Fermée : 1 case décrite et 3 copies couvrent exactement x = 28 à 31.</figcaption></figure>

Dans nos cartes, une case pleine (un mur) commence par l’octet `00`, une case ouverte par `04`. La carte complète se compose d’une marque `ACMP`, d’un en-tête (version, taille, nombre d’entités), des entités (points de départ, lumières) et du terrain, le tout compressé en gzip.

# 7. Les outils réalisés

## 7.1 Le lecteur de replays `dmo_parser.py`

[`dmo_parser.py`](dmo_parser.py) est un lecteur de replays en Python qui n’utilise que la bibliothèque standard ; il ne dépend ni de REA, ni de Ghidra, ni du jeu. Il fonctionne en cinq étapes :

1. **décompresser** le fichier gzip par morceaux, en vérifiant le CRC et en bornant la taille ;
2. **valider** l’en-tête de 428 octets (version 2, protocole 1300) ;
3. **découper** chaque bloc à sa longueur exacte ;
4. **décoder** les messages du canal 1 : changement de carte, dégâts, morts, rechargements ;
5. **résumer** en texte ou en JSON, en indiquant honnêtement la couverture du décodage.

Pour résister à des fichiers malformés, il impose des limites (256 Mio décompressés, 16 Mio par bloc, nombre de messages borné). Face à un message qu’il ne sait pas décoder, il ne devine pas : il signale une couverture partielle, et le mode `--strict` refuse le fichier. Les codes de sortie distinguent un fichier valide (0), une erreur de données (2) et une syntaxe non prise en charge en mode strict (3).

Voici la sortie réelle sur notre fichier d’exercice, un replay synthétique fabriqué pour tester le lecteur ([sortie complète](examples/SAMPLE_OUTPUT.txt)) :

```text
> python dmo_parser.py examples/synthetic_match.dmo
SYNTHETIC TEACHING FIXTURE - not a recorded game
Validation: gzip integrity, 428-byte header and record framing passed
Format: demo version 2, protocol 1300
Map: ac_desert | Mode: Deathmatch (2) | Revision: 7
Recorded game-time span: 02:00.000 (includes intermission)
Normal records: 6 | Channels: 1=6
Decoded messages: 20 | Fully decoded message frames: 6/6
  Kills: 2 | Deaths: 3 | Suicides: 1
  Damage messages: 2 | Incoming hit damage: 38 (not health loss)
  Reloads: 1 | Shot-effect messages: 2
```

33 tests automatisés vérifient les encodages, l’en-tête, la détection de corruption, les limites, les messages imbriqués et les codes de sortie ([tests](tests/test_dmo_parser.py)).

## 7.2 L’éditeur de labyrinthes et l’expérience F7

Le deuxième outil utilise le résultat du paragraphe 6.8 dans l’autre sens : **écrire** des cartes. L’éditeur ([`showcase/maze.py`](showcase/maze.py)) propose une grille de 12 × 12 cases.

<figure><img src="evidence/showcase/figures/editeur-f7.png" alt="Éditeur de labyrinthes"><figcaption>Figure 17. L’éditeur de labyrinthes. La case F7 est encadrée en rouge ; « Build level » construit la carte et « Show evidence » affiche les octets de la case sélectionnée.</figcaption></figure>

La construction d’une carte suit cinq étapes :

1. l’utilisateur dessine les murs sur la grille 12 × 12 ; l’éditeur vérifie qu’un chemin existe du départ (B7) à l’arrivée (K7) ;
2. chaque case du dessin devient un carré de 4 × 4 cases du jeu, dans une grille de 64 × 64 bordures comprises ;
3. le terrain est encodé avec les plages `FF n`, puis l’éditeur ajoute la marque `ACMP`, l’en-tête et les entités (départ, lumières) et compresse le tout ;
4. un **lecteur indépendant** ([`showcase/maze_reader.py`](showcase/maze_reader.py)) relit le fichier écrit et vérifie les 4 096 cases ;
5. le jeu d’origine charge la carte.

L’encodeur tient en quelques lignes, parce que le décodeur a été compris :

```python
def encode_terrain(cells):
    data = bytearray()
    for record, run in groupby(cells):
        data.extend(record)
        remaining = sum(1 for _ in run) - 1
        while remaining:
            count = min(remaining, 255)
            data.extend((255, count))      # FF n : répéter n fois
            remaining -= count
    return bytes(data)
```

**L’expérience F7.** Nous avons construit deux cartes qui ne diffèrent que par la case F7. La prédiction était la suivante : avec F7 ouverte, le plus court trajet de B7 à K7 fait 9 déplacements ; avec F7 fermée, il faut un détour de 15 déplacements par F4, et un mur doit apparaître devant le joueur.

<figure><img src="evidence/showcase/figures/rapport/fig-plans.png" alt="Figure 18"><figcaption>Figure 18. Les deux plans et le plus court chemin : 9 déplacements par F7 ouverte, 15 par F4 quand F7 est fermée.</figcaption></figure>

<figure><img src="evidence/showcase/figures/runtime-pair.jpg" alt="Les deux cartes dans le jeu"><figcaption>Figure 19. Les deux cartes affichées par le jeu d’origine depuis le même point de départ (14, 34) : le passage, puis le mur.</figcaption></figure>

Au niveau des octets, nous avons examiné le point (30, 34), situé au centre de F7, dans le terrain décompressé :

| Carte | Octets qui couvrent le point | Case recopiée | Résultat |
| --- | --- | --- | --- |
| F7 ouverte | `FF 27` en position 1 954 : 39 copies | type `04` (ouverte), en position 1 945 | passage |
| F7 fermée | `FF 03` en position 1 991 : 3 copies | type `00` (pleine), en position 1 988 | mur |

Les positions changent d’un fichier à l’autre parce que les plages de répétition se découpent différemment selon les cases voisines. Pour retrouver F7, le lecteur suit donc les plages jusqu’aux coordonnées voulues, au lieu de chercher à une position fixe.

## 7.3 Un replay écrit par Python : la formation « M2 »

Le troisième outil inverse le lecteur de replays. Le script [`examples/make_choreography.py`](examples/make_choreography.py) écrit le replay d’une partie qui n’a jamais eu lieu : 24 joueurs fictifs partent d’une ellipse et se déplacent pour former les lettres « M2 ».

<div class="gallery"><figure><img src="examples/choreography_formation.png" alt="Formation M2"><figcaption>Figure 20a. Positions relues dans le fichier, vues du dessus.</figcaption></figure><figure><img src="examples/choreography_scoreboard.jpg" alt="Tableau des scores"><figcaption>Figure 20b. Le jeu d’origine annonce les 24 joueurs fictifs.</figcaption></figure></div>

Le script écrit l’en-tête de 428 octets, un premier bloc qui charge la carte `ac_douze` et déclare les 24 joueurs, puis 241 blocs horodatés de positions, une toutes les 100 millisecondes, sur 24 secondes. Le jeu d’origine reconnaît le replay, charge la carte et annonce les 24 clients ([protocole](examples/CHOREOGRAPHIE.md)). Savoir lire un format, puis l’écrire et le faire accepter par le programme d’origine, constitue la meilleure preuve de compréhension.

# 8. Validation

| Question | Vérification | Résultat |
| --- | --- | --- |
| Le format des replays est-il compris ? | 33 tests et un fichier synthétique | Oui |
| Le format des cartes est-il compris ? | Relecture indépendante des 4 096 cases et 5 tests | Oui |
| Le jeu accepte-t-il nos cartes ? | Journal du jeu : chargement en 50 ms puis 3 ms | Oui |
| Le mur apparaît-il en F7 ? | Deux captures prises depuis le même point de départ | Oui |
| Le replay « M2 » est-il lu ? | Carte chargée, 24 joueurs annoncés | Oui |
| Les octets lus par REA sont-ils ceux du fichier ? | 936 octets de la table des armes comparés | Identiques |
| Le joueur est-il bloqué en F7 ? | Essai à pied dans le jeu | Non conclu (à faire en direct) |

Les **38 tests automatisés** réussissent : 33 pour le lecteur de replays et 5 pour le labyrinthe ([tests du labyrinthe](tests/test_maze.py), [validation](evidence/showcase/validation.json)). La commande de vérification est :

```text
python -B -m unittest discover -s tests -q
Ran 38 tests ... OK
```

Sur le poste de démonstration (Intel HD Graphics 520), deux cartes supplémentaires ont été construites et vérifiées en 29,4 ms et 16,2 ms, puis lues par le jeu en 35 ms et 15 ms. Ces temps mesurent la construction du fichier et sa lecture par le jeu, pas le rendu.

Le test de collision à pied n’a pas pu être automatisé : les entrées clavier simulées ne déplaçaient pas le joueur de façon fiable. Les captures prouvent l’affichage du mur, pas encore le blocage du joueur ; cet essai reste à faire en direct.

# 9. Limites et éthique

**Limites techniques.**

- Les noms et les types proposés par Ghidra sont des hypothèses ; nous avons vérifié les plus importants dans l’assembleur et dans les octets du fichier.
- Les structures reconstruites sont partielles : seuls les champs prouvés sont nommés.
- Aucun vrai replay de partie n’a été fourni : le lecteur est validé sur un fichier synthétique.
- Les condensats et signatures des replays sont reconnus mais pas authentifiés.
- Le test de collision n’est pas automatisé.
- Les résultats concernent une seule version du jeu (1.3.0.2) ; la concordance avec le code source corrobore nos interprétations sans prouver que le binaire en est issu à l’identique.

**Cadre éthique.** Le travail est pédagogique, local et hors ligne. Le jeu est libre et son code source public. Nous n’avons pratiqué aucune triche, aucune injection dans le processus et aucune modification de serveur ; l’exécutable n’a jamais été modifié. Le travail s’inscrit dans l’esprit de la directive 2009/24/CE [17] : comprendre un programme pour interagir avec ses formats, non le contourner.

# 10. Conclusion et perspectives

Ce projet nous a permis de parcourir toute la chaîne de la rétro-ingénierie assistée par l’IA, de l’installation d’un serveur d’analyse jusqu’à des outils qui fonctionnent.

Nous en retenons trois idées. D’abord, la rétro-ingénierie reconstruit le sens que la compilation a effacé, et chaque hypothèse doit être vérifiée : par l’assembleur, par les octets du fichier et par l’expérience. Ensuite, un LLM seul devine ; avec REA, il interroge réellement Ghidra, et chaque réponse devient une preuve traçable liée à l’empreinte du binaire. C’est cette combinaison qui rend l’assistant fiable : le modèle apporte l’intuition et la vitesse, Ghidra la vérité du binaire, et REA la méthode et la traçabilité. Enfin, notre critère de réussite est atteint : nous avons obtenu six résultats, construit trois outils validés par 38 tests, et le jeu d’origine accepte les cartes et le replay que nous avons écrits.

Plusieurs prolongements sont possibles : tester le lecteur sur un vrai replay obtenu légitimement, réaliser l’essai de collision dans les deux cartes, étendre le décodage à davantage de messages, et appliquer la même méthode à d’autres logiciels ou formats de fichiers.

# Références

1. E. J. Chikofsky et J. H. Cross. « Reverse Engineering and Design Recovery: A Taxonomy ». *IEEE Software*, vol. 7, n° 1, p. 13-17, 1990.
2. E. Eilam. *Reversing: Secrets of Reverse Engineering*. Wiley, 2005.
3. C. Cifuentes. *Reverse Compilation Techniques*. Thèse de doctorat, Queensland University of Technology, 1994.
4. C. Eagle et K. Nance. *The Ghidra Book: The Definitive Guide*. No Starch Press, 2020.
5. National Security Agency. *Ghidra Software Reverse Engineering Framework*. [github.com/NationalSecurityAgency/ghidra](https://github.com/NationalSecurityAgency/ghidra)
6. A. Vaswani et al. « Attention Is All You Need ». *Advances in Neural Information Processing Systems (NeurIPS)*, 2017.
7. T. Brown et al. « Language Models are Few-Shot Learners ». *NeurIPS*, 2020.
8. S. Yao et al. « ReAct: Synergizing Reasoning and Acting in Language Models ». *International Conference on Learning Representations (ICLR)*, 2023.
9. T. Schick et al. « Toolformer: Language Models Can Teach Themselves to Use Tools ». *NeurIPS*, 2023.
10. Anthropic. *Model Context Protocol* : spécification et documentation, 2024. [modelcontextprotocol.io](https://modelcontextprotocol.io/docs/getting-started/intro)
11. REA — Reverse Engineer Anything (paquet npm `rea-agents`). [github.com/morluto/rea](https://github.com/morluto/rea)
12. H. Tan, Q. Luo, J. Li et Y. Zhang. « LLM4Decompile: Decompiling Binary Code with Large Language Models ». *EMNLP*, 2024.
13. H. Pearce et al. « Pop Quiz! Can a Large Language Model Help With Reverse Engineering? ». arXiv:2202.01142, 2022.
14. AssaultCube, code source officiel de la version 1.3.0.2, commit `1ece5af`. [github.com/assaultcube/AC](https://github.com/assaultcube/AC/tree/1ece5af7533983bb8f827616381d282470793d90)
15. Microsoft. *PE Format*. [learn.microsoft.com/windows/win32/debug/pe-format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format)
16. P. Deutsch. *RFC 1951 : DEFLATE Compressed Data Format* et *RFC 1952 : GZIP File Format*. IETF, 1996.
17. Directive 2009/24/CE du Parlement européen et du Conseil du 23 avril 2009 concernant la protection juridique des programmes d’ordinateur, article 6.
18. I. Skochinsky. « Reversing Microsoft Visual C++ Part II: Classes, Methods and RTTI ». OpenRCE, 2006.
19. OpenRCT2, réimplémentation libre de *RollerCoaster Tycoon 2*. [github.com/OpenRCT2/OpenRCT2](https://github.com/OpenRCT2/OpenRCT2)
20. Anthropic. « Equipping agents for the real world with Agent Skills ». Anthropic Engineering, 2025.
21. Ghidra. *P-Code Reference Manual*, documentation fournie avec Ghidra.

# Annexe A — Repères techniques

| Élément | Adresse ou valeur | Preuve |
| --- | --- | --- |
| Lecture de la santé | `0x0047FB09` | [assembleur](evidence/phase2/player-properties.asm.txt) |
| Thunk d’héritage | `0x0041C514` (soustrait `0xE8`) | [RTTI](evidence/phase2/rtti-summary.md) |
| Fonction de tir | `0x004C7200` | [pseudo-code](evidence/phase2/gun-attack.c) |
| Physique du tir | `0x004C8BA0` | [pseudo-code](evidence/phase2/weapon-attackphysics.c) |
| Calcul des dégâts | `0x0041C130` | [pseudo-code](evidence/phase2/playerstate-damage.c) |
| Table des armes | `0x0056BCC0`, 9 × 104 octets | [lecture indépendante](evidence/phase2/gun-table-independent.json) |
| Lecture des replays | `0x00497E10` | [pseudo-code](evidence/phase2/demo-playback-setup.c) |
| Écriture des replays | `0x00498990` | [pseudo-code](evidence/phase2/demo-record-setup.c) |
| Écriture des entiers | `0x0051DB60` | [assembleur](evidence/phase2/putint.asm.txt) |
| Chargeur de cartes | `0x004B7CF6` | [preuve REA](evidence/showcase/loader-ghidra.json) |
| Décodeur du terrain | `0x004B6540` | [preuve REA](evidence/showcase/decoder-ghidra.json) |

Les identifiants complets des preuves REA figurent dans l’[index des fonctions](evidence/phase2/dossier-index.json) et dans le [rapport technique](evidence/technical/REPORT.md). Chaque fichier de pseudo-code commence par l’identifiant de la preuve dont il est issu.

# Annexe B — Reproduire les résultats

Depuis le dossier du projet :

```text
# Tests automatisés (38)
python -B -m unittest discover -s tests -q

# Lecteur de replays sur le fichier d'exercice
python dmo_parser.py examples/synthetic_match.dmo --strict
python dmo_parser.py examples/synthetic_match.dmo --json

# Éditeur de labyrinthes (interface graphique)
python -m showcase.maze

# Construire une carte d'exemple sans interface
python -m showcase.maze --sample open --name ese_rehearsal

# Régénérer le replay « M2 »
python examples/make_choreography.py

# Vérifier l'environnement REA + Ghidra
.\evidence\technical\check_rea.ps1
```

Dans le jeu, la commande `/loadmap ese_maze_open` puis `/loadmap ese_maze_closed` charge les deux cartes de l’expérience F7, et `/demo ese_choreography` lance le replay « M2 ».
