"""Build the presentation: output/Presentation_REA_AssaultCube.pptx and .pdf.

Design system of the original deck. Speaker notes live in notes.json (one per slide).
Run:  python presentation/.build/build_deck.py [--png]
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck_engine import C, FONT_BLACK, Slide, overflow_check, render_html, render_pptx  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BUILD = Path(__file__).resolve().parent
OUT = ROOT / "output"
EV = ROOT / "evidence" / "showcase"
FIG = EV / "figures"
EX = ROOT / "examples"
NAME = "Presentation_REA_AssaultCube"
TITLE = "Rétro-ingénierie assistée par l’IA : AssaultCube, REA et Ghidra"
AUTHORS = ["KHOUMARI ADAM", "SELLAMI HOUSSEM", "HAMZA SOFIANE", "BELARIBI MOHAMED"]
FOOT = " · ".join(AUTHORS) + ", M2 ESE"
NOTES = json.loads((BUILD / "notes.json").read_text(encoding="utf-8"))
TOTAL = len(NOTES)
L, R, W = 72, 1208, 1136

slides: list[Slide] = []


def new(title, kicker, *, title_size=None):
    s = Slide(title=title, notes=NOTES[len(slides)])
    n = len(slides) + 1
    s.caption(L, 34, 800, kicker, color=C["red"])
    s.text(1060, 34, 148, 22, f"{n:02d} / {TOTAL}", 15, bold=True, color=C["gray"], align="right")
    size = title_size or (46 if len(title) <= 44 else 40)
    s.text(L, 70, W, 64, title, size, font=FONT_BLACK)
    s.rule(L, 674, W)
    s.caption(L, 685, 900, FOOT, size=13)
    slides.append(s)
    return s


def divider(num, title, topics, motif_caption, motif, motif_note=""):
    s = Slide(title=f"Partie {num} — {title}", notes=NOTES[len(slides)])
    n = len(slides) + 1
    s.caption(L, 34, 800, f"Partie {num}", color=C["red"])
    s.text(1060, 34, 148, 22, f"{n:02d} / {TOTAL}", 15, bold=True, color=C["gray"], align="right")
    s.text(62, 96, 600, 270, f"{num:02d}", 230, font=FONT_BLACK, color=C["red"], lh=1.0)
    s.text(L, 362, W, 84, title, 62, font=FONT_BLACK, lh=1.05)
    s.rect(L, 452, 96, 6, C["red"])
    s.text(L, 478, W, 34, topics, 22, color=C["gray"])
    s.rule(L, 552, W)
    s.caption(L, 568, W, motif_caption)
    motif(s, L, 598)
    if motif_note:
        s.text(L, 640, W, 24, motif_note, 14, color=C["light"])
    s.rule(L, 674, W)
    s.caption(L, 685, 900, FOOT, size=13)
    slides.append(s)


def chips(s, x, y, items, *, size=17, h=34, gap=8, mono=False, fill=C["soft"], color=C["ink"], pad=12,
          char=0.6, accent_idx=(), accent_fill=C["pink"], accent_color=C["red"], bold=True):
    """Row of small labels. Width is estimated from the character count."""
    for i, it in enumerate(items):
        w = len(it) * size * char + 2 * pad
        on = i in accent_idx
        s.rect(x, y, w, h, accent_fill if on else fill)
        s.text(x, y + (h - size * 1.2) / 2, w, size * 1.3, it, size, bold=bold, mono=mono, align="center",
               color=accent_color if on else color)
        x += w + gap
    return x


def line(s, x1, y1, x2, y2, width=2, color=C["mid"]):
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy) or 1
    nx, ny = -dy / d * width / 2, dx / d * width / 2
    s.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)


def dot_number(s, x, y, n, d=40, fill=C["ink"], size=18):
    s.oval(x, y, d, d, fill)
    s.text(x, y + (d - size * 1.2) / 2 + 1, d, size * 1.3, str(n), size, bold=True, color=C["white"], align="center")


def plan(s, x, y, side, closed, *, labels=True, coordinates=True, route=True):
    """The classroom maze, drawn as in the original deck, with the shortest route."""
    u = side / 12
    s.rect(x - 1, y - 1, side + 2, side + 2, C["ink"])
    s.rect(x, y, side, side, C["white"])
    for i in range(1, 12):
        s.rect(x + i * u, y, 1, side, C["line"])
        s.rect(x, y + i * u, side, 1, C["line"])
    for row in range(1, 13):
        if row in (4, 7):
            continue
        s.rect(x + 5 * u, y + (row - 1) * u, u, u, C["ink"])
    s.rect(x + 5 * u, y + 6 * u, u, u, C["red"])
    if not closed:
        s.rect(x + 5 * u + 3, y + 6 * u + 3, u - 6, u - 6, C["white"])
    if route:
        if closed:
            cells = ([(c, 6) for c in range(1, 5)] + [(4, r) for r in (5, 4, 3)] + [(5, 3), (6, 3)]
                     + [(6, r) for r in (4, 5, 6)] + [(c, 6) for c in range(7, 11)])
        else:
            cells = [(c, 6) for c in range(1, 11)]
        for (c1, r1), (c2, r2) in zip(cells, cells[1:]):
            x1, y1 = x + (c1 + .5) * u, y + (r1 + .5) * u
            x2, y2 = x + (c2 + .5) * u, y + (r2 + .5) * u
            s.rect(min(x1, x2) - 1.5, min(y1, y2) - 1.5, abs(x2 - x1) + 3, abs(y2 - y1) + 3, C["red"])
    if labels:
        for col, lab in ((1, "S"), (10, "D")):
            s.rect(x + col * u + 2, y + 6 * u + 2, u - 4, u - 4, C["white"])
            s.text(x + col * u, y + 6 * u + u * .18, u, u * .8, lab, u * .55, bold=True, align="center")
    if coordinates:
        for i in range(12):
            s.text(x + i * u, y - 22, u, 18, chr(65 + i), 12, bold=True, color=C["gray"], align="center")
            s.text(x - 26, y + i * u + (u - 15) / 2, 22, 18, str(i + 1), 12, bold=True, color=C["gray"],
                   align="right")


def hexmotif(values, accent=()):
    def draw(s, x, y):
        chips(s, x, y, values, size=17, h=32, gap=6, mono=True, char=0.58, accent_idx=accent, pad=9)
    return draw


# =============================================================================
# 1. Title
# =============================================================================
s = Slide(title=TITLE, notes=NOTES[0])
s.caption(L, 62, 560, "Rétro-ingénierie d’AssaultCube · M2 ESE")
s.text(67, 140, 580, 170, "Rétro-ingénierie\nassistée par l’IA", 60, font=FONT_BLACK, lh=1.05)
s.text(L, 320, 520, 96, "Analyse d’AssaultCube avec un agent LLM, la compétence REA et un serveur Ghidra", 24)
s.rule(L, 448, 520)
s.caption(L, 466, 520, "Réalisé par", color=C["red"])
s.text(L, 496, 520, 124, AUTHORS, 22, bold=True, gap=0.1)
s.caption(L, 636, 520, "Master 2 ESE · Décembre 2026")
s.image(EV / "open.jpg", 655, 62, 553, 280, alt="Salle générée, passage F7 ouvert")
s.image(EV / "closed.jpg", 655, 372, 553, 280, alt="Même salle, passage F7 fermé")
s.caption(686, 344, 400, "F7 ouverte")
s.caption(686, 654, 400, "F7 fermée", color=C["red"])
slides.append(s)

# =============================================================================
# 2. Plan
# =============================================================================
s = new("Plan de la présentation", "Sommaire")
plan_rows = [
    ("01", "La rétro-ingénierie", "Définition, usages, compilation, statique et dynamique, Ghidra, décompilation"),
    ("02", "L’IA au service du reverse", "Grands modèles de langage, limites, agents, protocole MCP"),
    ("03", "REA — Reverse Engineer Anything", "Compétence, serveur, méthode d’enquête, preuves, pourquoi c’est puissant"),
    ("04", "Notre projet sur AssaultCube", "Serveur Ghidra, analyse d’ac_client.exe, six résultats, trois outils, validation"),
]
for i, (num, t, d) in enumerate(plan_rows):
    y = 168 + i * 106
    s.rule(L, y, W)
    s.text(L, y + 16, 110, 70, num, 50, font=FONT_BLACK, color=C["red"])
    s.text(200, y + 18, 1000, 38, t, 28, bold=True)
    s.text(200, y + 56, 1000, 30, d, 20, color=C["gray"])
s.rule(L, 592, W)
s.caption(200, 612, 1000, "Puis : limites et éthique · conclusion · références · questions")

# =============================================================================
# PART 1
# =============================================================================
divider(1, "La rétro-ingénierie", "Définition · usages · compilation · statique et dynamique · Ghidra · décompilation",
        "Les 16 premiers octets d’ac_client.exe", hexmotif(
            ["4D", "5A", "90", "00", "03", "00", "00", "00", "04", "00", "00", "00", "FF", "FF", "00", "00"],
            accent=(0, 1)), "4D 5A = « MZ » : la signature de tout exécutable Windows. C’est là que commence l’analyse.")

s = new("Qu’est-ce que la rétro-ingénierie ?", "Partie 1 · Rétro-ingénierie")
s.rect(L, 168, 5, 96, C["red"])
s.text(96, 166, 1112, 72, "« Le processus d’analyse d’un système visant à identifier ses composants et leurs "
       "relations, et à en créer des représentations à un niveau d’abstraction plus élevé. »", 23)
s.caption(96, 242, 1000, "E. J. Chikofsky et J. H. Cross, IEEE Software, 1990 [1]")
s.caption(L, 290, 400, "Ingénierie directe")
s.flow(L, 316, W, 56, [("Idée",), ("Spécification",), ("Code source",), ("Exécutable",)], gap=56, title_size=19)
s.caption(L, 392, 400, "Rétro-ingénierie", color=C["red"])
s.flow(L, 418, W, 56, [("Exécutable",), ("Comportement",), ("Structure",), ("Spécification",)], gap=56,
       title_size=19, highlight=[0])
s.rule(L, 500, W)
s.caption(L, 514, W, "La démarche, comme en sciences expérimentales")
for i, (t, d) in enumerate((("Observer", "un comportement du programme"), ("Supposer", "une explication possible"),
                            ("Prédire", "ce que l’on devrait trouver"), ("Vérifier", "dans le code, par l’expérience"))):
    x = L + i * 290
    s.text(x, 544, 60, 50, f"{i + 1}", 38, font=FONT_BLACK, color=C["red"])
    s.text(x + 50, 548, 220, 30, t, 22, bold=True)
    s.text(x + 50, 578, 220, 60, d, 17, color=C["gray"])

s = new("Pourquoi faire de la rétro-ingénierie ?", "Partie 1 · Rétro-ingénierie")
uses = [("Interopérabilité", "Lire et écrire un format fermé. Ex. : notre lecteur de replays."),
        ("Sécurité", "Analyser un logiciel malveillant, trouver une vulnérabilité, auditer."),
        ("Maintenance", "Comprendre un logiciel dont le code source est perdu."),
        ("Préservation", "Faire revivre un logiciel ancien. Ex. : OpenRCT2 [19]."),
        ("Vérification", "Comparer deux versions, vérifier ce qu’un programme fait."),
        ("Enseignement", "Comprendre le compilateur, la mémoire, le C++ compilé.")]
for i, (t, d) in enumerate(uses):
    x = L + (i % 3) * 388
    y = 168 + (i // 3) * 176
    s.rule(x, y, 360)
    s.text(x, y + 14, 80, 50, f"0{i + 1}", 36, font=FONT_BLACK, color=C["red"])
    s.text(x, y + 62, 360, 34, t, 24, bold=True)
    s.text(x, y + 98, 350, 70, d, 18, color=C["gray"])
s.rect(L, 532, W, 124, C["pink"])
s.caption(96, 548, 1000, "Cadre légal et éthique", color=C["red"])
s.text(96, 578, 1090, 74, ["La directive européenne **2009/24/CE (art. 6)** autorise la décompilation "
                           "indispensable à l’interopérabilité [17].",
                           "Notre projet : jeu libre, analyse **statique**, en **local**, sans triche ni injection."],
       19, gap=0.25)

s = new("Ce que la compilation efface", "Partie 1 · Rétro-ingénierie")
s.flow(L, 168, W, 150, [("Code C++", "`player->health -= dmg;`\nnoms, types"),
                        ("Compilateur", "MSVC optimise, choisit les registres"),
                        ("Assembleur x86", "`SUB [ESI+0xEC], EAX`\nun décalage"),
                        ("Code machine", "`29 86 EC 00 00 00`\n6 octets"),
                        ("Exécutable PE", "ac_client.exe\n1 631 744 octets")],
       gap=30, title_size=19, body_size=15, highlight=[4])
s.text(L, 326, W, 20, "Exemple illustratif : la traduction réelle dépend du compilateur et des options.", 14,
       color=C["light"])
s.caption(L, 366, 540, "Perdu à la compilation", color=C["red"])
s.caption(668, 366, 540, "Toujours présent dans le binaire")
lost = ["Noms des variables, fonctions, classes", "Types et structures de données",
        "Commentaires, organisation en fichiers", "Boucles et conditions (devenues des sauts)"]
kept = ["Les instructions exactes exécutées", "Constantes et chaînes de caractères",
        "Bibliothèques importées (zlib, OpenGL…)", "Métadonnées : en-têtes PE, RTTI du C++"]
for i, (a, b) in enumerate(zip(lost, kept)):
    y = 396 + i * 46
    s.rule(L, y, 540)
    s.text(L, y + 11, 540, 30, a, 19)
    s.rule(668, y, 540)
    s.text(668, y + 11, 540, 30, b, 19)
s.rule(L, 580, W, C["ink"])
s.text(L, 598, W, 60, "Le travail du rétro-ingénieur : {{reconstruire ce qui a été perdu à partir de ce qui reste}}.",
       25, bold=True)

s = new("Analyse statique ou dynamique ?", "Partie 1 · Rétro-ingénierie")
s.table(L, 168, W, [2, 4, 4], [
    ["Critère", "Analyse statique", "Analyse dynamique"],
    ["Principe", "Lire le binaire **sans l’exécuter**", "Observer le programme **pendant son exécution**"],
    ["Outils", "Désassembleur, décompilateur : Ghidra, IDA, Binary Ninja", "Débogueur (x64dbg, WinDbg), traceurs, Frida"],
    ["Avantages", "Couvre tout le code ; aucun risque ; reproductible", "Valeurs réelles ; comportement concret"],
    ["Limites", "Types et valeurs devinés ; chemins complexes", "Seulement les chemins exécutés ; anti-débogage"],
], size=19, h=320)
s.rect(L, 516, W, 140, C["pink"])
s.rect(L, 516, 5, 140, C["red"])
s.caption(100, 532, 1000, "Notre choix", color=C["red"])
s.text(100, 562, 1090, 90, ["**Analyse statique** de l’exécutable avec Ghidra, pilotée par REA.",
                            "**Validation par l’expérience** : nous écrivons des fichiers et vérifions que le jeu "
                            "d’origine les lit comme prévu. Aucun débogueur, exécutable jamais modifié."], 19, gap=0.25)

s = new("La boîte à outils du rétro-ingénieur", "Partie 1 · Rétro-ingénierie")
tools = [("Éditeur hexadécimal", "HxD, ImHex", "Voir et comparer les octets bruts."),
         ("Désassembleur", "objdump, Ghidra", "Code machine → instructions assembleur."),
         ("Décompilateur", "Ghidra, IDA + Hex-Rays, Binary Ninja", "Assembleur → pseudo-code proche du C."),
         ("Débogueur", "x64dbg, WinDbg, GDB", "Exécution pas à pas. Non utilisé ici."),
         ("Outils de format", "PE-bear, pefile, REA", "En-têtes, sections, imports, RTTI."),
         ("Scripts", "Python", "Vérifications indépendantes, parseurs.")]
for i, (t, ex, d) in enumerate(tools):
    x = L + (i % 3) * 388
    y = 168 + (i // 3) * 196
    hl = t == "Décompilateur"
    if hl:
        s.rect(x - 14, y, 388, 180, C["pink"])
        s.rect(x - 14, y, 388, 4, C["red"])
    else:
        s.rule(x, y, 360)
    s.caption(x, y + 18, 350, ex, color=C["red"] if hl else C["gray"], size=13)
    s.text(x, y + 46, 360, 36, t, 26, bold=True)
    s.text(x, y + 88, 340, 80, d, 19, color=C["gray"])
s.rule(L, 572, W, C["ink"])
s.text(L, 590, W, 64, "Dans notre projet, le **décompilateur Ghidra** fait le gros du travail ; Python relit les "
       "octets du fichier pour confirmer chaque résultat important.", 20)

s = new("Ghidra : le framework de la NSA", "Partie 1 · Rétro-ingénierie")
s.bullets(L, 168, 520, 340, [
    "Développé par la **NSA**, **open source depuis 2019** (Apache 2.0) [4][5]",
    "Java ; décompilateur natif en C++",
    "x86, x64, ARM, MIPS, PowerPC…",
    "Formats PE, ELF, Mach-O…",
    "Interface graphique et **mode headless** piloté par scripts",
    "Scripts Java et Python, API complète"], 20, gap=0.5)
s.caption(660, 168, 540, "Les étapes d’une analyse", color=C["red"])
steps = [("Import", "le loader lit l’en-tête : architecture, sections, imports"),
         ("Auto-analyse", "fonctions, références croisées, chaînes, types"),
         ("Désassemblage", "chaque octet de code devient une instruction"),
         ("Décompilation", "les instructions deviennent du pseudo-C"),
         ("Annotation", "l’analyste renomme, type et commente")]
s.vrule(679, 214, 260, C["line"], 2)
for i, (t, d) in enumerate(steps):
    y = 200 + i * 64
    dot_number(s, 660, y, i + 1, 40, C["red"] if i == 3 else C["ink"])
    s.text(718, y - 1, 490, 26, t, 20, bold=True)
    s.text(718, y + 25, 490, 26, d, 16, color=C["gray"])
s.rect(L, 540, W, 116, C["soft"])
s.rect(L, 540, 5, 116, C["red"])
s.text(100, 558, 1090, 90, ["**Dans notre projet :** Ghidra 12.2 tourne en mode headless, sans interface. Le "
                            "serveur REA le lance, lui transmet les demandes de l’agent et renvoie les résultats."], 20)

s = new("Comment fonctionne la décompilation ?", "Partie 1 · Rétro-ingénierie")
s.flow(L, 168, W, 96, [("Octets", "`8B 8E EC 00 00 00`"), ("Instruction", "`MOV ECX,[ESI+0xEC]`"),
                       ("P-code", "`ECX = LOAD(ESI+0xEC)`"), ("Flot de contrôle", "blocs, sauts, boucles"),
                       ("Pseudo-C", "variables, if, for")], gap=26, title_size=18, body_size=14, highlight=[4])
s.caption(L, 288, 556, "Listing Ghidra — assembleur x86 (réel)")
s.caption(652, 288, 556, "Décompilation Ghidra — pseudo-C (réel)")
s.code(L, 314, 556, 236, "\n".join([
    "0047fb05  TEST  EAX, EAX",
    "0047fb07  JNZ   0x0047fb1e",
    "0047fb09  MOV   ECX, dword ptr [ESI + {{0xec}}]",
    "0047fb0f  CALL  0x004d68a0",
    "0047fb14  POP   ESI",
    "  ...",
    "0047fb4e  MOV   ECX, dword ptr [ESI + {{0xf0}}]",
    "0047fb54  CALL  0x004d68a0",
]), 15)
s.code(652, 314, 556, 236, "\n".join([
    "if (uVar4 == 0) {",
    "  uVar11 = FUN_004d68a0(",
    "    {{(char)}}*(undefined4 *)((int)pvVar9 + 0xec));",
    "  return uVar11;",
    "}",
    'pcVar7 = "armour";',
    "  ...",
]), 15)
s.arrow(631, 420, 18, 22, fill=C["red"])
s.text(L, 570, W, 90, ["Le `(char)` est une **erreur de type** du décompilateur : l’instruction lit un `dword`, "
                       "soit un entier de **32 bits**. Noms génériques (`FUN_004d68a0`, `pvVar9`), types devinés : "
                       "le pseudo-code est une hypothèse, {{l’assembleur tranche}}."], 19)


# =============================================================================
# PART 2
# =============================================================================
def token_motif(s, x, y):
    chips(s, x, y, ["Dans", " le", " couloir", ",", " je", " vois", " un", " …"], size=17, h=32, gap=6,
          accent_idx=(7,), char=0.62)


divider(2, "L’IA au service du reverse", "Grands modèles de langage · atouts et limites · agents et outils · protocole MCP",
        "Un texte découpé en tokens", token_motif, "Un LLM prédit le token suivant, un par un, à partir de tout le contexte.")

s = new("Qu’est-ce qu’un grand modèle de langage ?", "Partie 2 · Intelligence artificielle")
s.bullets(L, 168, 520, 360, [
    "Réseau de neurones **Transformer** [6], entraîné sur du texte **et du code**",
    "Découpe le texte en **tokens**",
    "Prédit le token suivant, un par un, selon tout le **contexte**",
    "Raisonnement, code, explications émergent à grande échelle [7]",
    "GPT, Claude, Gemini, Llama…"], 20, gap=0.5)
s.caption(640, 168, 568, "1 · Découpage en tokens")
chips(s, 640, 198, ["Dans", " le", " couloir", ",", " je", " vois", " un"], size=18, h=36, gap=6, char=0.62)
s.caption(640, 262, 568, "2 · Token suivant (probabilités illustratives)", color=C["red"])
for i, (word, p) in enumerate((("mur", 0.62), ("ennemi", 0.21), ("passage", 0.09), ("joueur", 0.05))):
    y = 296 + i * 50
    s.text(640, y + 4, 120, 30, word, 21, bold=i == 0)
    wbar = 330 * p / 0.62
    s.rect(770, y + 6, wbar, 26, C["red"] if i == 0 else C["mid"])
    s.text(780 + wbar, y + 6, 80, 28, f"{int(p * 100)} %", 18, bold=i == 0, color=C["ink"] if i == 0 else C["gray"])
s.rect(L, 540, W, 116, C["pink"])
s.text(96, 560, 1090, 84, "Idée clé : {{le contexte guide la réponse}}. Si l’on donne au modèle le vrai code "
       "décompilé du jeu, ses explications s’appuient sur ce code plutôt que sur sa mémoire.", 22)

s = new("Ce que le LLM apporte, et ses limites", "Partie 2 · Intelligence artificielle")
s.caption(L, 168, 540, "Atouts pour le reverse")
s.caption(668, 168, 540, "Limites quand il est seul", color=C["red"])
good = ["Connaît les idiomes x86 et les compilateurs", "Reconnaît des formats : gzip `1F 8B`, PE `MZ`",
        "Propose des hypothèses et des noms parlants", "Écrit vite des scripts de vérification",
        "Explique un pseudo-code obscur [12][13]"]
bad = ["Ne **voit pas** le binaire : il invente", "Même assurance, qu’il ait raison ou tort",
       "Contexte limité : pas 1,6 Mo de code machine", "Ne peut pas **prouver** ce qu’il affirme",
       "Peut confondre deux versions d’un logiciel"]
for i, (a, b) in enumerate(zip(good, bad)):
    y = 198 + i * 60
    s.rule(L, y, 540)
    s.text(L, y + 16, 30, 30, "+", 22, bold=True, color=C["ink"])
    s.text(L + 34, y + 16, 506, 30, a, 20)
    s.rule(668, y, 540)
    s.text(668, y + 16, 30, 30, "–", 22, bold=True, color=C["red"])
    s.text(668 + 34, y + 16, 506, 30, b, 20)
s.rect(L, 528, W, 128, C["pink"])
s.rect(L, 528, 5, 128, C["red"])
s.text(100, 548, 1090, 96, "Solution : donner au LLM des {{outils}} qui lisent vraiment le binaire, et exiger "
       "des {{preuves}} pour chaque affirmation.", 27, bold=True)

s = new("Du chatbot à l’agent", "Partie 2 · Intelligence artificielle")
s.text(L, 156, 560, 30, "La boucle raisonner – agir – observer [8][9]", 20, color=C["gray"])
cx = 330
s.rect(cx - 100, 204, 200, 96, C["ink"])
s.text(cx - 100, 220, 200, 30, "1 · Raisonner", 22, bold=True, color=C["white"], align="center")
s.text(cx - 90, 254, 180, 40, "choisir la question", 16, color=C["mid"], align="center")
s.rect(cx + 60, 432, 200, 96, C["red"])
s.text(cx + 60, 448, 200, 30, "2 · Agir", 22, bold=True, color=C["white"], align="center")
s.text(cx + 70, 482, 180, 40, "appeler un outil", 16, color=C["pink"], align="center")
s.rect(cx - 260, 432, 200, 96, C["soft"])
s.text(cx - 260, 448, 200, 30, "3 · Observer", 22, bold=True, align="center")
s.text(cx - 250, 482, 180, 40, "lire le résultat réel", 16, color=C["gray"], align="center")
s.arrow(cx + 140, 316, 36, 100, "down")
s.arrow(cx - 46, 462, 92, 34, "left")
s.arrow(cx - 178, 316, 36, 100, "up")
s.text(L, 556, 540, 100, "Un **agent** est un LLM qui appelle des outils et enchaîne les étapes. Chaque résultat "
       "revient dans son contexte.", 19)
s.code(640, 168, 568, 392, "\n".join([
    "# Où le jeu lit-il les cartes ?",
    "",
    "→ chercher le message de chargement",
    "← chaîne trouvée en 0x005541C0",
    "",
    "→ références croisées vers 0x005541C0",
    "← utilisée en 0x004B7CF6 (chargeur)",
    "",
    "→ décompiler le chargeur",
    '← vérifie "ACMP", appelle FUN_004B6540',
    "",
    "→ décompiler FUN_004B6540",
    "← {{else if (bVar10 == 0xff) { ... }}}",
]), 16, label="Extrait réel de notre enquête (→ action, ← observation)")
s.text(640, 576, 568, 80, "Chaque étape s’appuie sur un résultat **observé dans le binaire**, pas sur la mémoire "
       "du modèle.", 19)

s = new("MCP : relier le modèle aux outils", "Partie 2 · Intelligence artificielle")
s.flow(L, 168, W, 116, [("Client MCP", "l’agent LLM : Codex, Claude, Cursor…"),
                        ("Protocole MCP", "JSON-RPC via stdio ou HTTP"),
                        ("Serveur MCP", "REA : ~255 outils d’analyse"),
                        ("Moteurs locaux", "Ghidra, IDA, JADX, Binwalk…")], gap=44, highlight=[2])
s.bullets(L, 312, 540, 250, [
    "Protocole **ouvert**, publié par Anthropic en **novembre 2024** [10]",
    "« Un port USB-C pour les applications d’IA »",
    "Le serveur déclare ses outils : nom, description, **schéma JSON**",
    "Le client les liste (`tools/list`) puis les appelle (`tools/call`)"], 19, gap=0.45)
s.code(652, 312, 556, 250, "\n".join([
    '{ "method": "tools/call",',
    '  "params": {',
    '    "name": "{{open_binary}}",',
    '    "arguments": {',
    '      "path": "...\\\\ac_client.exe",',
    '      "provider_id": "{{ghidra}}" } } }',
]), 16.5, label="Appel réel : ouvrir l’exécutable dans Ghidra")
s.rule(L, 584, W, C["ink"])
s.text(L, 600, W, 56, "Sans MCP, chaque outil demanderait une intégration spécifique ; avec MCP, l’agent "
       "découvre et appelle les outils de REA comme des fonctions.", 19)

# =============================================================================
# PART 3
# =============================================================================
divider(3, "REA — Reverse Engineer Anything", "La compétence · le serveur · la méthode d’enquête · les preuves · pourquoi c’est puissant",
        "Identifiant d’une preuve REA réelle (décodeur des cartes)", lambda s, x, y: chips(
            s, x, y, ["ev_d71f15e3937f415c782077717c72a50525cc8cf4acd1ea13c547f71b42fe605f"], size=17, h=32,
            mono=True, char=0.55, pad=12),
        "Chaque résultat d’outil reçoit un identifiant unique, lié à l’empreinte du binaire analysé.")

s = new("REA : un serveur et une compétence", "Partie 3 · REA")
s.caption(L, 168, 520, "Le serveur — les mains")
s.text(L, 194, 520, 36, "rea-agents 6.9.0", 26, bold=True)
s.bullets(L, 236, 520, 110, ["Serveur **MCP**, ~**255 outils**, sous Node.js",
                             "Pilote les moteurs ; enregistre chaque **preuve**"], 18, gap=0.3)
s.rule(L, 352, 520)
s.caption(L, 368, 520, "La compétence — le savoir-faire", color=C["red"])
s.text(L, 394, 520, 36, "SKILL.md, version 62", 26, bold=True)
s.bullets(L, 436, 520, 110, ["Chargée par l’agent quand la tâche l’exige",
                             "Quel outil, dans quel ordre ; règles de preuve"], 18, gap=0.3)
hx, hy = 925, 360
engines = [("Ghidra", -90), ("IDA", -30), ("JADX", 30), ("Binwalk", 90), ("WABT", 150), ("TShark", 210)]


def _engine_pos(ang):
    return hx + 205 * math.cos(math.radians(ang)), hy + 160 * math.sin(math.radians(ang))


for name, ang in engines:
    ex, ey = _engine_pos(ang)
    line(s, hx, hy, ex, ey, 2, C["mid"])
for name, ang in engines:
    ex, ey = _engine_pos(ang)
    on = name == "Ghidra"
    s.rect(ex - 62, ey - 20, 124, 40, C["pink"] if on else C["soft"])
    if on:
        s.rect(ex - 62, ey - 20, 124, 3, C["red"])
    s.text(ex - 62, ey - 11, 124, 24, name, 17, bold=True, align="center", color=C["red"] if on else C["ink"])
s.oval(hx - 66, hy - 66, 132, 132, C["red"])
s.text(hx - 66, hy - 26, 132, 38, "REA", 28, font=FONT_BLACK, color=C["white"], align="center")
s.text(hx - 66, hy + 12, 132, 22, "serveur MCP", 13, bold=True, color=C["pink"], align="center")
s.caption(L, 568, W, "Ce que REA sait analyser [11]")
chips(s, L, 600, ["PE · ELF · Mach-O", ".NET", "Android", "Electron / JS", "Firmware", "WebAssembly",
                  "Captures réseau", "Python empaqueté"], size=15, h=40, gap=8, char=0.56, accent_idx=(0,), pad=11)

s = new("Qu’est-ce qu’une « compétence » ?", "Partie 3 · REA")
s.text(L, 162, W, 70, ["Un dossier d’instructions (SKILL.md + guides) que l’agent charge **seulement quand la tâche "
                       "le demande** [20]. Il transforme un modèle généraliste en spécialiste."], 21)
blocks = [("Router", "PE → `open_binary` + Ghidra ; APK → Android ; ASAR → JavaScript"),
          ("Se connecter", "Diagnostiquer seulement si besoin ; réparer avec `rea doctor`"),
          ("Planifier", "Transformer la demande en questions et preuves attendues"),
          ("Prouver", "Citer les identifiants de preuve, garder limites et inconnues"),
          ("Terminer", "Fermer le binaire, exporter les preuves, résumer")]
for i, (t, d) in enumerate(blocks):
    x = L + i * 230
    if i == 3:
        s.rect(x - 12, 250, 226, 290, C["pink"])
        s.rect(x - 12, 250, 226, 4, C["red"])
    else:
        s.rule(x, 250, 200)
    s.big_step(f"0{i + 1}", t, d, x, 266, 196, n_size=40, name_size=23, desc_size=17, color=C["red"], h=270)
s.rule(L, 562, W, C["ink"])
s.text(L, 580, W, 76, "Sans la compétence, le modèle aurait les outils {{mais pas la méthode}} ; sans le serveur, "
       "il aurait la méthode mais rien pour l’appliquer.", 21, bold=True)

s = new("La méthode d’enquête imposée par REA", "Partie 3 · REA")
s.table(L, 166, W, [0.45, 5, 5.2], [
    ["#", "Règle de la compétence REA", "Application dans notre projet"],
    ["1", "Transformer la demande en **checklist de questions**", "Binaire, joueur, armes, dégâts, replays, cartes"],
    ["2", "Inspecter la session, **réutiliser** l’analyse", "Une seule auto-analyse Ghidra (721 s)"],
    ["3", "Partir du **plus petit aperçu utile**", "Chaîne → référence → fonction → pseudo-code"],
    ["4", "Lire avec des **parseurs adaptés**", "En-têtes PE, imports, RTTI, table des armes"],
    ["5", "**Corroborer** avec le bon type de preuve", "Assembleur, lecture Python, source officielle"],
    ["6", "Découper en **questions indépendantes**", "Joueur, armes, replays, cartes séparés"],
    ["7", "Tenir un **registre des conclusions**", "Chaque résultat lié à un Evidence ID (40)"],
], size=18.5, h=420, aligns=["center", "left", "left"])
s.text(L, 604, W, 52, "Avant de conclure, REA demande de revenir à la checklist : chaque question est "
       "{{répondue, partielle ou non résolue}}.", 19)

s = new("Le modèle de preuves", "Partie 3 · REA")
s.code(L, 166, 610, 420, "\n".join([
    "{",
    '  "evidence_id": "ev_d71f15e3...fe605f",',
    '  "subject": {',
    '    "name": "ac_client.exe",',
    '    "digest": { "sha256":',
    '        "5b588e6f...a621cefb" },',
    '    "format": "pe", "architecture": "x86"',
    "  },",
    '  "provider": { "id": "ghidra",',
    '                "version": "12.2" },',
    '  "operation": "procedure_pseudo_code",',
    '  "parameters": { "procedure": "0x4b6540" },',
    '  "normalized_result":',
    '    "uint __fastcall FUN_004b6540(...)"',
    "}",
]), 16, label="Extrait réel — evidence/showcase/decoder-ghidra.json")
lh = 16 * 1.32
marks = [(1, "Identifiant unique de la preuve"), (5, "Empreinte SHA-256 du fichier analysé"),
         (8, "Moteur et version qui l’ont produite"), (10, "Opération et paramètres demandés"),
         (12, "Résultat brut renvoyé par Ghidra")]
for k, (li, label) in enumerate(marks):
    dot_number(s, 640, 166 + 40 + li * lh - 4, k + 1, 28, C["red"], 14)
for k, (li, label) in enumerate(marks):
    y = 172 + k * 76
    dot_number(s, 714, y, k + 1, 34, C["red"], 16)
    s.text(762, y + 4, 446, 60, label, 20, bold=True)
    if k < 4:
        s.rule(762, y + 62, 446)
s.rect(L, 600, W, 56, C["pink"])
s.text(96, 614, 1090, 32, "Conséquence : chaque affirmation renvoie à une preuve {{vérifiable par un tiers}}. "
       "40 preuves exportées dans notre bundle.", 19, bold=True)

s = new("Pourquoi REA est puissant", "Partie 3 · REA")
cols = [("LLM seul", 610), ("Ghidra seul", 810), ("Agent + REA + Ghidra", 1060)]
s.rect(960, 166, 248, 434, C["pink"])
s.rect(960, 166, 248, 4, C["red"])
for name, cxx in cols:
    s.caption(cxx - 90, 182, 230, name, color=C["red"] if cxx == 1060 else C["gray"])
crit = [("Accès réel au binaire", (0, "devine"), (1, "oui"), (1, "oui")),
        ("Questions en langage naturel", (1, "oui"), (0, "non"), (1, "oui")),
        ("Parcourir 3 416 fonctions", (0, "impossible"), (.5, "manuel"), (1, "ciblé")),
        ("Expliquer, écrire du code", (1, "oui"), (0, "non"), (1, "oui")),
        ("Traçabilité", (0, "aucune"), (.5, "projet Ghidra"), (1, "Evidence ID")),
        ("Reproductibilité", (0, "faible"), (.5, "moyenne"), (1, "bundle")),
        ("Accessible sans expertise", (1, "mais douteux"), (0, "expert"), (.5, "encadré"))]
for i, (c, *vals) in enumerate(crit):
    y = 214 + i * 55
    s.rule(L, y, W)
    s.text(L, y + 16, 440, 28, c, 20, bold=True)
    for (lvl, lab), (_, cxx) in zip(vals, cols):
        s.ball(cxx - 76, y + 28, 13, lvl)
        s.text(cxx - 52, y + 16, 150, 26, lab, 16, color=C["gray"])
s.rule(L, 600, W)
s.ball(L + 12, 630, 9, 1)
s.text(L + 28, 619, 60, 22, "oui", 15, color=C["gray"])
s.ball(L + 92, 630, 9, .5)
s.text(L + 108, 619, 80, 22, "partiel", 15, color=C["gray"])
s.ball(L + 192, 630, 9, 0)
s.text(L + 208, 619, 60, 22, "non", 15, color=C["gray"])
s.text(330, 616, 878, 50, "Le LLM : intuition et vitesse. Ghidra : la vérité du binaire. "
       "{{REA relie les deux et garde la trace.}}", 19, bold=True)

s = new("L’architecture de notre chaîne d’analyse", "Partie 3 · REA")
s.caption(L, 168, W, "Aller : la question descend jusqu’au binaire")
s.flow(L, 196, W, 124, [("Équipe", "pose la question, vérifie"), ("Codex", "agent LLM + compétence REA v62"),
                        ("Serveur REA", "rea-agents 6.9.0, Node.js 24"), ("Ghidra 12.2", "headless, JDK Temurin 25"),
                        ("ac_client.exe", "PE32 x86, jamais modifié")], gap=40, highlight=[2], body_size=15)
s.text(L + 2 * 195 + 40 - 85, 326, 170, 20, "MCP · stdio", 13, bold=True, color=C["red"], align="center")
s.arrow(1145, 330, 30, 48, "down")
s.caption(L, 386, W, "Retour : les preuves remontent", color=C["red"])
s.flow(L, 414, W, 110, [("Preuves JSON", "pseudo-code, chaînes, octets"), ("Bundle", "40 enregistrements"),
                        ("Rapport technique", "chaque affirmation liée"), ("Outils Python", "sans REA ni Ghidra")],
       gap=44, body_size=15)
s.rule(L, 552, W, C["ink"])
s.text(L, 570, W, 86, ["L’empreinte SHA-256 de l’exécutable est vérifiée **avant et après** l’analyse : le "
                       "fichier analysé est bien celui du jeu, et il n’a pas été modifié."], 20)

# =============================================================================
# PART 4
# =============================================================================
divider(4, "Notre projet sur AssaultCube", "Cible et objectifs · serveur Ghidra · analyse · six résultats · trois outils · validation",
        "Signature d’un replay AssaultCube, une fois décompressé", hexmotif(
            ["41", "53", "53", "41", "55", "4C", "54", "43", "55", "42", "45", "5F", "44", "45", "4D", "4F"],
            accent=tuple(range(16))), "« ASSAULTCUBE_DEMO » : 16 octets, sans zéro final, au début de chaque replay.")

s = new("La cible : AssaultCube 1.3.0.2", "Partie 4 · Notre projet")
s.image(EV / "open.jpg", L, 168, 548, 308, alt="AssaultCube, carte générée par notre éditeur")
s.caption(L, 484, 548, "Carte générée par notre éditeur, jeu d’origine")
s.bullets(660, 168, 548, 320, [
    "FPS **libre**, moteur Cube",
    "Windows **1.3.0.2** : `ac_client.exe`, 1 631 744 octets",
    "**Code source public** : pour vérifier nos interprétations [14]",
    "Jeu **local et hors ligne**",
    "Des formats de fichiers riches"], 20, gap=0.5)
for i, (t, d) in enumerate((("ac_client.exe", "les règles du jeu, le chargement des fichiers"),
                            ("Carte  .cgz", "le niveau : murs, sols, départs, lumières"),
                            ("Replay  .dmo", "le journal daté d’une partie"))):
    x = L + i * 388
    s.rule(x, 530, 360, C["red"] if i == 0 else C["ink"], 2)
    s.text(x, 546, 360, 34, t, 24, bold=True)
    s.text(x, 584, 360, 60, d, 18, color=C["gray"])

s = new("Les objectifs du projet", "Partie 4 · Notre projet")
objs = [("Installer", "la chaîne REA + Ghidra et la valider"), ("Identifier", "format, architecture, compilateur"),
        ("Retrouver", "la structure du joueur et des armes"), ("Expliquer", "tir, dispersion, recul, dégâts"),
        ("Spécifier", "les formats replay (.dmo) et carte (.cgz)"), ("Construire", "des outils qui prouvent la compréhension")]
for i, (t, d) in enumerate(objs):
    x = L + (i % 3) * 388
    y = 166 + (i // 3) * 170
    s.rule(x, y, 360)
    s.big_step(f"{i + 1}", t, d, x, y + 12, 350, n_size=40, name_size=24, desc_size=18, color=C["red"], h=150)
s.rect(L, 514, W, 142, C["pink"])
s.caption(96, 530, 1000, "Critère de réussite et cadre", color=C["red"])
s.text(96, 560, 1090, 92, ["Comprendre un format, c’est pouvoir **l’écrire** : le jeu d’origine doit accepter nos fichiers.",
                           "Analyse **statique** uniquement : pas de débogueur sur le jeu, pas d’injection, pas de triche."],
       19, gap=0.3)

s = new("Phase 1 — Mise en place du serveur Ghidra", "Partie 4 · Notre projet")
p1 = [("Diagnostic", "REA 6.9.0 enregistré ; Ghidra et Java absents"),
      ("Téléchargement", "Ghidra 12.2 + JDK Temurin 25, SHA-256 vérifiés"),
      ("Configuration", "deux variables réservées à REA, après sauvegarde"),
      ("Vérification", "`rea doctor` : **12/12 contrôles réussis**"),
      ("Test headless", "Ghidra démarre sans interface")]
s.vrule(L + 19, 186, 290, C["line"], 2)
for i, (t, d) in enumerate(p1):
    y = 170 + i * 72
    dot_number(s, L, y, i + 1, 40, C["red"] if i == 3 else C["ink"])
    s.text(L + 58, y - 2, 520, 28, t, 21, bold=True)
    s.text(L + 58, y + 26, 520, 40, d, 17, color=C["gray"])
s.code(668, 166, 540, 160, "\n".join([
    "[mcp_servers.rea.env]",
    "GHIDRA_INSTALL_DIR = '...\\rea-tools\\",
    "                     ghidra_12.2_PUBLIC'",
    "JAVA_HOME = '...\\rea-tools\\jdk-25.0.5+8'"]), 15.5, label="config.toml de Codex")
s.code(668, 342, 540, 178, "\n".join([
    "> rea doctor --client codex \\",
    "             --provider ghidra --json",
    '  "healthy": {{true}}',
    "  12 contrôles : {{12 réussis}}",
    "  Node · Ghidra · décompilateur natif",
    "  JDK · registre Codex · …"]), 15.5, label="Vérification")
s.rule(L, 548, W, C["ink"])
s.text(L, 566, W, 90, ["**Bonne pratique :** aucune variable système modifiée, configuration sauvegardée avant "
                       "édition, archives vérifiées par empreinte (`evidence/technical/PHASE1_SETUP.md`)."], 19)

s = new("Phase 2 — Import et auto-analyse", "Partie 4 · Notre projet")
s.flow(L, 166, W, 90, [("open_binary", "appel MCP de l’agent"), ("REA", "lance Ghidra headless"),
                       ("Import PE", "loader, sections, imports"), ("Auto-analyse", "analyseurs par défaut")],
       gap=44, body_size=15)
for i, (v, lab) in enumerate((("3 416", "fonctions découvertes"), ("3 927", "chaînes de caractères"),
                              ("13", "bibliothèques importées"), ("721 s", "temps d’analyse"))):
    x = L + i * 290
    s.text(x, 278, 280, 66, v, 54, font=FONT_BLACK, color=C["red"] if i == 0 else C["ink"])
    s.text(x, 346, 270, 26, lab, 18, color=C["gray"])
s.rule(L, 394, W)
s.caption(L, 410, 560, "Délais de démarrage de l’analyse", color=C["red"])
for i, (lab, v, col) in enumerate((("1er délai (dépassé)", 330, C["mid"]), ("Analyse Ghidra", 721, C["red"]),
                                   ("Nouveau budget", 900, C["ink"]))):
    y = 444 + i * 64
    s.text(L, y, 300, 24, lab, 17, bold=True)
    wbar = 300 * v / 900
    s.rect(L, y + 28, wbar, 22, col)
    s.text(L + wbar + 10, y + 28, 80, 24, f"{v} s", 17, bold=True, color=C["gray"] if col == C["mid"] else col)
s.caption(668, 410, 540, "Limites signalées par REA", color=C["red"])
s.bullets(668, 442, 540, 210, ["Paramètres non analysés pour `FUN_00482390`",
                               "Ghidra 12.2 accepté ; pont vérifié sur 12.1.4",
                               "Comptes de découverte : exhaustivité inconnue",
                               "La tentative en cours a été récupérée, pas relancée"], 18, gap=0.4)

s = new("Identification de l’exécutable", "Partie 4 · Notre projet")
s.caption(L, 166, 660, "Organisation du fichier PE (taille sur disque, à l’échelle)")
sections = [("En-têtes", 1024), (".text — code", 1193984), (".rdata", 283136), (".data", 73728),
            ("_RDATA", 10240), (".rsrc", 69632)]
total = sum(v for _, v in sections)
x = L
fills = [C["ink"], C["red"], C["dark"], C["light"], C["mid"], C["line"]]
for i, (lab, v) in enumerate(sections):
    w = max(3, W * v / total)
    s.rect(x, 194, w - 2, 52, fills[i])
    if w > 110:
        s.text(x + 10, 206, w - 20, 26, lab, 17, bold=True, color=C["white"] if i < 3 else C["ink"])
        s.text(x + 2, 254, w - 4, 20, f"{v / 1024:,.0f} Kio".replace(",", " "), 14, color=C["gray"])
    x += w
s.text(R - 470, 168, 470, 20, "petites sections : .data 72 · _RDATA 10 · .rsrc 68 · en-têtes 1 Kio", 14, color=C["gray"], align="right")
s.table(L, 292, W, [2.4, 7], [
    ["Propriété", "Valeur observée"],
    ["Format", "PE32 : Windows 32 bits, processeur x86"],
    ["SHA-256", "`5b588e6ff7710fa0170553506a50bfa14750ccb438a154e4ea0e0b1ba621cefb`"],
    ["Base, entrée", "image en `0x00400000`, point d’entrée `0x0042E5F3`"],
    ["Compilateur", "Microsoft Visual C++ (éditeur de liens 14.31), RTTI, tables virtuelles"],
    ["Date COFF", "25 mars 2022 (déclarée, non authentifiée)"],
], size=17.5, h=250)
s.caption(L, 562, W, "Familles de bibliothèques importées (13 DLL)")
chips(s, L, 592, ["SDL2 · fenêtre", "OpenGL · rendu", "OpenAL / Vorbis · son", "Winsock · réseau",
                  "zlib · compression", "Windows · système"], size=16, h=38, gap=8, char=0.56, accent_idx=(4,))
s.text(L, 638, W, 24, "zlib (`inflateInit2_`, `crc32`) nous a orientés vers les fichiers compressés : replays et cartes.",
       15, color=C["gray"])

s = new("Notre méthode de navigation", "Partie 4 · Notre projet")
s.flow(L, 166, W, 104, [("Chaîne", "message"), ("Référence", "qui l’utilise ?"), ("Fonction", "point d’entrée"),
                        ("Pseudo-code", "décompilé"), ("Assembleur", "tailles, types"), ("Octets", "relus en Python"),
                        ("Source", "corroboration")], gap=26, title_size=16, body_size=13.5, highlight=[3])
s.caption(L, 298, W, "Trois catégories de preuves, jamais confondues", color=C["red"])
s.table(L, 328, W, [2.5, 4.2, 4.2], [
    ["Catégorie", "Ce qu’elle établit", "Sa limite"],
    ["Preuve REA", "Ce que Ghidra a renvoyé pour ce binaire et cette adresse", "Types et flot parfois inférés"],
    ["Lecture indépendante", "Octets exacts, valeurs de tables, RTTI", "Vérification locale, sans ID REA"],
    ["Source officielle", "Noms, sémantique, structures", "Ne prouve pas l’identité exacte du binaire"],
], size=18, h=232)
s.text(L, 588, W, 68, "Exemple : les 936 octets de la table des armes lus via REA ont été {{comparés un à un}} "
       "avec une lecture Python directe du fichier : identiques.", 20)

s = new("Résultat 1 — La structure du joueur", "Partie 4 · Résultats")
s.caption(L, 160, W, "Carte mémoire de l’objet playerent (champs prouvés ; largeurs non proportionnelles)")
segs = [("0x000", "vtable", 90, C["dark"]), ("0x004", "position x y z", 170, C["ink"]),
        ("0x010", "vitesse x y z", 160, C["ink"]), ("0x01C", "…", 90, "hatch"),
        ("0x0E8", "vtable 2", 110, C["dark"]), ("0x0EC", "santé", 120, C["red"]), ("0x0F0", "armure", 120, C["red"]),
        ("0x0F4", "armes", 100, C["dark"]), ("0x0FC", "…", 90, "hatch"), ("0x364", "arme", 86, C["ink"])]
x = L
for off, lab, w, col in segs:
    if col == "hatch":
        s.rect(x, 210, w - 3, 56, C["soft"])
        s.text(x, 228, w - 3, 22, "inconnu", 13, color=C["light"], align="center")
    else:
        s.rect(x, 210, w - 3, 56, col)
        s.text(x + 4, 226, w - 11, 26, lab, 16, bold=True, color=C["white"], align="center")
    s.text(x, 188, w, 20, off, 13, mono=True, color=C["gray"])
    x += w
s.code(L, 296, 556, 120, "\n".join(["0x0047FB09  MOV ECX, dword ptr [ESI + {{0xEC}}]",
                                   "0x0047FB4E  MOV ECX, dword ptr [ESI + {{0xF0}}]"]), 15.5,
       label="Assembleur réel : deux lectures de 32 bits")
s.text(L, 428, 556, 100, ["`dword` = 4 octets : santé et armure sont des **entiers 32 bits**, contrairement au "
                          "`(char)` du décompilateur."], 18)
s.caption(668, 296, 540, "Héritage multiple C++ révélé par le RTTI [18]", color=C["red"])
s.rect(668, 328, 540, 50, C["ink"])
s.text(668, 340, 540, 30, "playerent", 20, bold=True, color=C["white"], align="center")
s.vrule(798, 378, 22, C["mid"], 2)
s.vrule(1076, 378, 22, C["mid"], 2)
s.rect(668, 400, 262, 64, C["soft"])
s.text(668, 410, 262, 50, "dynent / physent\nà +0x00", 17, bold=True, align="center", gap=0)
s.rect(946, 400, 262, 64, C["pink"])
s.text(946, 410, 262, 50, "playerstate\nà +0xE8", 17, bold=True, align="center", gap=0, color=C["red"])
s.text(668, 478, 540, 60, "Le thunk `0x0041C514` soustrait `0xE8` à `this` puis appelle le destructeur : "
       "confirmation indépendante.", 17, color=C["gray"])
s.rule(L, 564, W, C["ink"])
s.text(L, 580, W, 76, "Structure **partielle** volontairement : seuls les champs prouvés sont nommés, les zones "
       "intermédiaires restent marquées « inconnu ».", 20)

s = new("Résultat 2 — La table des armes", "Partie 4 · Résultats")
s.rect(310, 170, 14, 14, C["ink"])
s.text(330, 166, 260, 22, "Pistolet-mitrailleur (ID 4)", 15, bold=True)
s.rect(580, 170, 14, 14, C["red"])
s.text(600, 166, 220, 22, "Fusil d’assaut (ID 6)", 15, bold=True, color=C["red"])
params = [("Rechargement", 1650, 2000, " ms"), ("Délai entre tirs", 80, 120, " ms"), ("Dégâts", 16, 22, ""),
          ("Dispersion", 45, 18, ""), ("Recul", 15, 30, ""), ("Chargeur", 30, 20, ""),
          ("Cadence théorique", 750, 500, " /min")]
for i, (lab, a, b, unit) in enumerate(params):
    y = 200 + i * 58
    s.rule(L, y, 760)
    s.text(L, y + 16, 230, 28, lab, 18, bold=True)
    m = max(a, b)
    for j, (v, col) in enumerate(((a, C["ink"]), (b, C["red"]))):
        wbar = 380 * v / m
        s.rect(310, y + 8 + j * 22, wbar, 16, col)
        s.text(318 + wbar, y + 5 + j * 22, 110, 20, f"{v:,}{unit}".replace(",", " "), 14, bold=True, color=col)
s.rule(L, 606, 760)
facts = [("0x0056BCC0", "adresse de la table"), ("9 × 104 octets", "une fiche par arme"),
         ("936 octets", "lus via REA = lecture directe"), ("gun_id × 0x68", "accès dans la fonction de dégâts")]
for i, (t, d) in enumerate(facts):
    y = 200 + i * 100
    s.rule(870, y, 338)
    s.text(870, y + 14, 338, 34, t, 24, bold=True, color=C["red"] if i == 2 else C["ink"])
    s.text(870, y + 52, 338, 40, d, 17, color=C["gray"])
s.text(L, 618, W, 40, "Cadence = 60 000 ms ÷ délai : conséquence arithmétique, pas une mesure en jeu. Noms des "
       "champs tirés de la source officielle [14].", 15, color=C["gray"])

s = new("Résultat 3 — La logique de tir", "Partie 4 · Résultats")
s.code(L, 166, 540, 250, "\n".join([
    "iVar6 = (DAT_0057f10c - piVar3[0x7b])",
    "        - **(int **)((int)this + 0x18);",
    "if (-1 < iVar6) {",
    "  ...",
    "  if (**(int **)((int)this + 0x14) != 0) {",
    "    piVar3[0xdd] = (int)this;",
    "    *(int *)((int)this + 0x1c) =",
    "         *(int *)((int)this + 0x1c) + 1;"]), 14.5, label="Sortie brute de Ghidra — FUN_004c7200")
s.arrow(624, 278, 32, 30, fill=C["red"])
s.code(668, 166, 540, 250, "\n".join([
    "elapsed = now - last_action - *gunwait;",
    "if (elapsed < 0) return false;",
    "if (attacking && *magazine != 0) {",
    "  ++shots;",
    "  attackphysics(from, to);",
    "  *gunwait = info->attack_delay;",
    "  --*magazine;  return true;",
    "}"]), 14.5, label="Notre interprétation (simplifiée)")
s.caption(L, 436, 400, "Dispersion selon les tirs consécutifs", color=C["red"])
spread = [("0", 18, 45), ("1", 23, 50), ("2", 33, 55), ("3 et +", 55, 70)]
base = 626
for i, (lab, ar, smg) in enumerate(spread):
    gx = L + 20 + i * 150
    for j, (v, col) in enumerate(((smg, C["ink"]), (ar, C["red"]))):
        hbar = 130 * v / 70
        s.rect(gx + j * 48, base - hbar, 40, hbar, col)
        s.text(gx + j * 48 - 10, base - hbar - 22, 60, 20, str(v), 14, bold=True, color=col, align="center")
    s.text(gx - 10, base + 6, 108, 20, lab, 14, bold=True, color=C["gray"], align="center")
s.rule(L, base, 620, C["ink"])
s.rect(500, 441, 12, 12, C["ink"])
s.text(518, 436, 50, 20, "PM", 14, bold=True)
s.rect(570, 441, 12, 12, C["red"])
s.text(588, 436, 80, 20, "fusil", 14, bold=True, color=C["red"])
s.rect(740, 466, 468, 190, C["soft"])
s.caption(764, 482, 420, "Recul de la caméra (fusil)")
s.text(764, 516, 420, 34, "min((tirs / 3)² + 2,5 ; 5)", 22, bold=True, mono=True)
s.text(764, 566, 420, 80, "Le recul augmente à chaque tir puis plafonne : d’où l’intérêt des rafales courtes.", 17,
       color=C["gray"])

s = new("Résultat 4 — Dégâts et armure", "Partie 4 · Résultats")
s.code(L, 166, 560, 280, "\n".join([
    "# coefficient selon l'armure A",
    "A <= 25 : ad = trunc(0,64 × A)",
    "A <= 50 : ad = trunc(0,68 × A) - 1",
    "sinon   : ad = trunc(0,16 × A) + 25",
    "",
    "perte_armure = trunc(ad × dégâts / 100)",
    "perte_santé  = dégâts - absorbé"]), 16, label="Formule reconstruite — FUN_0041c130")
s.caption(668, 166, 540, "Exemple : un tir de fusil, 22 points", color=C["red"])
s.text(668, 196, 540, 26, "Les 22 points se répartissent ainsi :", 17, color=C["gray"])
s.rect(668, 228, 540 * 9 / 22, 50, C["dark"])
s.rect(668 + 540 * 9 / 22, 228, 540 * 13 / 22, 50, C["red"])
s.text(678, 241, 200, 26, "9 · armure", 18, bold=True, color=C["white"])
s.text(678 + 540 * 9 / 22, 241, 300, 26, "13 · santé", 18, bold=True, color=C["white"])
s.text(668, 286, 540, 22, "ad = 0,16 × 100 + 25 = 41 ;  trunc(41 × 22 / 100) = 9", 15, color=C["gray"])
for i, (lab, after, col) in enumerate((("Santé", 87, C["red"]), ("Armure", 91, C["dark"]))):
    y = 330 + i * 62
    s.text(668, y, 120, 26, lab, 18, bold=True)
    s.rect(790, y + 2, 340, 24, C["soft"])
    s.rect(790, y + 2, 340 * after / 100, 24, col)
    s.text(1140, y - 2, 68, 30, f"{after}", 22, font=FONT_BLACK, color=col, align="right")
    s.text(790, y + 30, 340, 20, f"100 → {after}", 13, color=C["gray"])
s.rect(L, 476, W, 180, C["pink"])
s.caption(96, 492, 1000, "Conséquence pour le lecteur de replays", color=C["red"])
s.text(96, 522, 1090, 126, ["Le message `SV_DAMAGE` contient les **dégâts entrants** (22) ; ses champs santé et "
                            "armure décrivent l’état **après** réduction.",
                            "Notre lecteur affiche donc « dégâts entrants », et non « santé perdue » : sans cette "
                            "analyse, la statistique aurait été fausse."], 19, gap=0.3)

s = new("Résultat 5 — Le format des replays", "Partie 4 · Résultats")
s.rect(L, 166, W, 260, C["white"], stroke=C["ink"], stroke_w=1.5)
s.caption(L + 18, 178, 900, "Fichier .dmo = gzip (1F 8B 08) · contenu décompressé :")
hdr = [("ASSAULTCUBE_DEMO", "16 o", 220), ("version", "4", 100), ("protocole", "4", 110),
       ("description", "80 o", 220), ("liste des joueurs", "322 o", 340), ("align.", "2", 64)]
x = L + 18
s.caption(L + 18, 206, 600, "En-tête : 428 octets", color=C["red"])
for i, (lab, size, w) in enumerate(hdr):
    s.rect(x, 232, w - 3, 46, C["pink"] if i in (0, 5) else C["soft"])
    s.text(x + 4, 244, w - 11, 24, lab, 15, bold=True, align="center", color=C["red"] if i == 5 else C["ink"])
    s.text(x, 282, w - 3, 18, size, 13, color=C["gray"], align="center")
    x += w
s.caption(L + 18, 316, 600, "Puis des blocs datés")
x = L + 18
for k in range(2):
    for lab, w in (("temps", 70), ("canal", 66), ("long. N", 76), ("données (N)", 130)):
        s.rect(x, 342, w - 2, 46, C["ink"] if lab == "données (N)" else C["dark"])
        s.text(x + 2, 355, w - 6, 22, lab, 13, bold=True, color=C["white"], align="center")
        x += w
    x += 10
s.text(x, 350, 40, 30, "…", 24, bold=True, color=C["gray"])
x += 44
s.rect(x, 342, R - 18 - x, 46, C["pink"])
s.text(x + 6, 346, R - 18 - x - 12, 40, "bloc final : −1 · −1 · 88\ncondensat + signature", 12.5, bold=True,
       color=C["red"], align="center", gap=0)
s.text(L + 18, 396, 1100, 22, "temps, canal, longueur : 4 octets chacun · canal 0 = positions, 1 = messages, 2 = fichiers",
       14, color=C["gray"])
s.caption(L, 446, 500, "Entiers dans les messages")
s.table(L, 474, 500, [1.2, 2.6, 0.8], [["1er octet", "Valeur", "Taille"], ["autre", "entier 8 bits", "1"],
                                       ["`80`", "+ 2 octets (16 bits)", "3"], ["`81`", "+ 4 octets (32 bits)", "5"]],
        size=16, h=150, aligns=["left", "left", "center"])
s.rect(620, 446, 588, 210, C["pink"])
s.rect(620, 446, 5, 210, C["red"])
s.caption(646, 462, 540, "Le piège des 428 octets", color=C["red"])
s.text(646, 492, 540, 160, ["Les champs déclarés font **426 octets** ; le compilateur ajoute **2 octets "
                            "d’alignement**. Lecture (`0x00497E10`) et écriture (`0x00498990`) utilisent `0x1AC` = **428**.",
                            "Un lecteur écrit d’après le seul code source serait décalé de 2 octets."], 17, gap=0.3)

s = new("Outil 1 — Le lecteur dmo_parser.py", "Partie 4 · Nos outils")
pipe = [("Décompresser", "gzip par morceaux, CRC vérifié, taille bornée"),
        ("Valider", "en-tête 428 octets, version 2, protocole 1300"),
        ("Découper", "chaque bloc à sa longueur exacte"),
        ("Décoder", "carte, dégâts, morts, rechargements"),
        ("Résumer", "texte ou JSON, couverture honnête")]
s.vrule(L + 17, 182, 270, C["line"], 2)
for i, (t, d) in enumerate(pipe):
    y = 166 + i * 66
    dot_number(s, L, y, i + 1, 36, C["ink"], 16)
    s.text(L + 52, y - 2, 440, 26, t, 19, bold=True)
    s.text(L + 52, y + 23, 460, 40, d, 15.5, color=C["gray"])
s.code(600, 166, 608, 330, "\n".join([
    "> python dmo_parser.py synthetic_match.dmo",
    "SYNTHETIC TEACHING FIXTURE - not a recorded game",
    "Validation: gzip, 428-byte header, framing passed",
    "Format: demo version 2, protocol 1300",
    "Map: {{ac_desert}} | Mode: {{Deathmatch (2)}}",
    "Recorded game-time span: {{02:00.000}}",
    "Normal records: 6 | Decoded messages: 20",
    "  Kills: {{2}} | Deaths: {{3}} | Suicides: {{1}}",
    "  Incoming hit damage: 38 (not health loss)",
    "  Reloads: 1 | Shot-effect messages: 2"]), 14, label="Sortie réelle (extrait) — examples/SAMPLE_OUTPUT.txt")
s.rule(L, 520, W)
for i, (v, lab) in enumerate((("33", "tests automatisés"), ("0", "dépendance externe"),
                              ("256 Mio", "limite de décompression"), ("0 / 2 / 3", "codes de sortie"))):
    x = L + i * 290
    s.text(x, 536, 280, 60, v, 46, font=FONT_BLACK, color=C["red"] if i == 0 else C["ink"])
    s.text(x, 598, 270, 50, lab, 17, color=C["gray"])

s = new("Résultat 6 — Comment le jeu lit ses cartes", "Partie 4 · Résultats")
chain = [("0x005541C0", "message de chargement (chaîne)"), ("0x004B7CF6", "chargeur : vérifie « ACMP »"),
         ("0x004B6540", "décodeur du terrain 64 × 64")]
for i, (a, b) in enumerate(chain):
    y = 166 + i * 82
    s.rect(L, y, 440, 66, C["pink"] if i == 2 else C["soft"])
    if i == 2:
        s.rect(L, y, 5, 66, C["red"])
    s.text(L + 18, y + 8, 410, 26, a, 20, bold=True, mono=True, color=C["red"] if i == 2 else C["ink"])
    s.text(L + 18, y + 36, 410, 24, b, 15.5, color=C["gray"])
    if i < 2:
        s.arrow(L + 210, y + 68, 20, 12, "down")
s.code(540, 166, 668, 232, "\n".join([
    "else if (bVar10 == {{0xff}}) {",
    "  ...",
    "  for (uVar9 = (uint)*pbVar12; uVar9 != 0;",
    "       uVar9 = uVar9 - 1) {",
    "    *(undefined4 *)param_2 = *(undefined4 *)pbVar8;",
    "    ...",
    "    param_2 = param_2 + {{0x10}};",
    "  }"]), 15, label="Sortie réelle de Ghidra via REA — FUN_004b6540 (extrait)")
s.caption(L, 420, W, "Décodage réel des octets qui couvrent F7 (fichiers décompressés)", color=C["red"])
rows = [("F7 ouverte · position 1 945", ["04", "00", "0C", "01", "28", "1B", "00", "01", "00"], ["FF", "27"],
         40, False, "1 case décrite + 39 copies (0x27) = 40 cases ouvertes consécutives, dont les 4 de F7"),
        ("F7 fermée · position 1 988", ["00", "01", "00"], ["FF", "03"], 4, True,
         "1 case décrite + 3 copies = 4 cases pleines : x = 28 à 31, exactement la largeur de F7")]
for i, (lab, rec, rep, n, solid, note) in enumerate(rows):
    y = 452 + i * 104
    s.text(L, y, 400, 22, lab, 15, bold=True, color=C["gray"])
    x = chips(s, L, y + 28, rec, size=15, h=32, gap=4, mono=True, char=0.58, pad=6)
    x = chips(s, x + 8, y + 28, rep, size=15, h=32, gap=4, mono=True, char=0.58, pad=6, accent_idx=(0, 1))
    s.arrow(x + 8, y + 34, 32, 20, fill=C["red"])
    cx0 = x + 52
    size = 12 if n > 10 else 26
    for k in range(n):
        s.rect(cx0 + k * (size + 2), y + 28 + (32 - size) / 2, size, size,
               C["ink"] if solid else (C["red"] if k == 0 else C["white"]),
               stroke=None if solid or k == 0 else C["mid"], stroke_w=1)
    s.text(L, y + 68, W, 24, note, 15.5, color=C["ink"])

s = new("Outil 2 — L’éditeur de labyrinthes", "Partie 4 · Nos outils")
s.image(FIG / "editeur-f7.png", L, 166, 500, 344, alt="Éditeur de labyrinthes", border=True)
s.text(L, 518, 500, 40, "F7 sélectionnée (cadre rouge), plus court chemin en pointillés.", 14, color=C["gray"])
s.caption(608, 166, 600, "Une case du dessin = 4 × 4 cases du jeu", color=C["red"])
s.rect(608, 204, 66, 66, C["ink"])
s.arrow(690, 226, 40, 22, fill=C["red"])
for r_ in range(4):
    for c_ in range(4):
        s.rect(746 + c_ * 17, 204 + r_ * 17, 15, 15, C["ink"])
s.text(840, 206, 368, 70, "12 × 12 → grille 64 × 64 bordures comprises = **4 096 cases**", 18)
steps2 = ["Dessin et vérification d’un chemin B7 → K7", "Encodage : plages `FF n`, en-tête `ACMP`, entités, gzip",
          "Relecture par un lecteur **indépendant** des 4 096 cases", "Chargement par le jeu d’origine"]
for i, t in enumerate(steps2):
    y = 290 + i * 34
    s.text(608, y, 30, 26, str(i + 1), 18, font=FONT_BLACK, color=C["red"])
    s.text(640, y + 1, 568, 28, t, 16.5)
s.code(608, 434, 600, 222, "\n".join([
    "def encode_terrain(cells):",
    "    data = bytearray()",
    "    for record, run in groupby(cells):",
    "        data.extend(record)",
    "        remaining = sum(1 for _ in run) - 1",
    "        while remaining:",
    "            count = min(remaining, 255)",
    "            data.extend(({{255}}, count))  # FF n",
    "            remaining -= count"]), 13.5, label="Code réel — showcase/maze.py")
s.text(L, 566, 500, 90, "L’encodeur tient en quelques lignes **parce que le décodeur a été compris**.", 19)

s = new("L’expérience F7 : une case, un mur", "Partie 4 · Nos outils")
s.caption(L + 30, 166, 300, "F7 ouverte · 9 pas")
s.caption(L + 370, 166, 320, "F7 fermée · 15 pas par F4", color=C["red"])
plan(s, L + 30, 214, 300, False)
plan(s, L + 370, 214, 300, True)
s.text(L, 536, 690, 30, "Prédiction sur la grille, avant de lancer le jeu", 17, bold=True)
s.text(L, 566, 690, 90, ["F7 ouverte : `FF 27` copie une case ouverte (`04`).",
                         "F7 fermée : `FF 03` copie une case pleine (`00`)."], 17, color=C["gray"], gap=0.25)
s.image(EV / "open.jpg", 788, 166, 420, 236, alt="F7 ouverte dans le jeu")
s.image(EV / "closed.jpg", 788, 420, 420, 236, alt="F7 fermée dans le jeu")
s.rect(788, 166, 120, 28, C["ink"])
s.text(796, 171, 110, 20, "OUVERTE", 13, bold=True, color=C["white"])
s.rect(788, 420, 120, 28, C["red"])
s.text(796, 425, 110, 20, "FERMÉE", 13, bold=True, color=C["white"])

s = new("Outil 3 — Un replay écrit par Python", "Partie 4 · Nos outils")
s.image(EX / "choreography_formation.png", L, 166, 548, 286, alt="Formation M2 vue du dessus")
s.image(EX / "choreography_scoreboard.jpg", 660, 166, 548, 308, alt="Tableau des scores")
s.caption(L, 460, 548, "Positions relues dans le fichier, vue du dessus")
s.caption(660, 482, 548, "Le jeu d’origine annonce les 24 joueurs fictifs")
for i, (v, lab) in enumerate((("24", "joueurs fictifs"), ("241", "blocs horodatés"), ("100 ms", "entre deux positions"),
                              ("24 s", "de scène"))):
    x = L + i * 290
    s.rule(x, 520, 260)
    s.text(x, 532, 280, 56, v, 44, font=FONT_BLACK, color=C["red"] if i == 0 else C["ink"])
    s.text(x, 590, 270, 26, lab, 17, color=C["gray"])
s.text(L, 626, W, 32, "Lire un format, puis {{l’écrire}} et le faire accepter par le programme d’origine.", 18,
       bold=True)

s = new("Validation : ce qui est prouvé", "Partie 4 · Validation")
s.table(L, 166, 820, [3.2, 3.5, 1.4], [
    ["Question", "Vérification", "Résultat"],
    ["Format replay compris ?", "33 tests + fichier synthétique", "{{Oui}}"],
    ["Format carte compris ?", "4 096 cases relues + 5 tests", "{{Oui}}"],
    ["Le jeu accepte nos cartes ?", "Journal : 50 ms puis 3 ms", "{{Oui}}"],
    ["Le mur apparaît en F7 ?", "2 captures, même départ", "{{Oui}}"],
    ["Le replay « M2 » est lu ?", "Carte chargée, 24 joueurs", "{{Oui}}"],
    ["Octets REA = fichier ?", "936 octets comparés", "{{Identiques}}"],
    ["Joueur bloqué en F7 ?", "Essai à pied", "À faire en direct"],
], size=17.5, h=420, aligns=["left", "left", "center"])
s.rect(920, 166, 288, 420, C["soft"])
s.rect(920, 166, 288, 4, C["red"])
s.caption(944, 192, 240, "Tests automatisés", color=C["red"])
s.text(940, 236, 260, 110, "38/38", 76, font=FONT_BLACK, color=C["ink"])
s.text(944, 340, 240, 30, "réussis", 24, bold=True)
s.rule(944, 390, 240)
s.text(944, 404, 240, 160, ["**33** pour le lecteur de replays", "**5** pour le labyrinthe",
                            "`python -B -m unittest discover -s tests`"], 16, color=C["gray"], gap=0.5)
s.text(L, 606, W, 50, "Poste Intel HD Graphics 520 : deux cartes supplémentaires construites et vérifiées en 29,4 "
       "et 16,2 ms, lues par le jeu en 35 et 15 ms.", 16, color=C["gray"])

s = new("Limites et éthique", "Partie 4 · Bilan")
s.caption(L, 166, 540, "Limites techniques")
s.caption(668, 166, 540, "Cadre éthique", color=C["red"])
lim = ["Noms et types de Ghidra = **hypothèses**", "Structures **partielles** : champs prouvés",
       "Aucun **vrai replay** de partie testé", "Signatures reconnues, **non authentifiées**",
       "Collision **non automatisée**", "Une seule version (1.3.0.2)"]
eth = ["Usage **pédagogique**, local, hors ligne", "Jeu **libre**, code source public",
       "Aucune triche, aucune **injection**", "Aucune attaque de serveur",
       "Exécutable **jamais modifié**", "Directive 2009/24/CE [17]"]
for i, (a, b) in enumerate(zip(lim, eth)):
    y = 196 + i * 58
    s.rule(L, y, 540)
    s.text(L, y + 16, 540, 30, a, 20)
    s.rule(668, y, 540)
    s.text(668, y + 16, 540, 30, b, 20)
s.rule(L, 560, W, C["ink"])
s.text(L, 580, W, 76, "Notre but était de {{comprendre}} un programme, pas de le contourner.", 28, bold=True)

s = new("Conclusion", "Conclusion")
concl = [("La rétro-ingénierie reconstruit le sens effacé", "Chaque hypothèse est vérifiée : assembleur, octets, expérience."),
         ("Un LLM seul devine ; avec REA, il interroge Ghidra", "Chaque réponse devient une preuve traçable : l’IA devient fiable."),
         ("De l’exécutable aux outils qui fonctionnent", "6 résultats · 3 outils · 38 tests · des fichiers acceptés par le jeu.")]
for i, (t, d) in enumerate(concl):
    y = 166 + i * 108
    s.rule(L, y, W)
    s.text(L, y + 12, 80, 80, str(i + 1), 60, font=FONT_BLACK, color=C["red"])
    s.text(170, y + 18, 1038, 36, t, 26, bold=True)
    s.text(170, y + 58, 1038, 30, d, 19, color=C["gray"])
s.rect(L, 500, W, 156, C["soft"])
s.caption(96, 518, 1000, "Perspectives", color=C["red"])
s.bullets(96, 550, 520, 100, ["Tester le lecteur sur un **vrai replay**", "Réaliser l’**essai de collision**"], 20,
          gap=0.4)
s.bullets(668, 550, 520, 100, ["Étendre le décodage des **messages**", "Appliquer la méthode à **d’autres logiciels**"],
          20, gap=0.4)

REFS = [
    "E. J. Chikofsky, J. H. Cross. « Reverse Engineering and Design Recovery: A Taxonomy ». IEEE Software, 7(1), 1990.",
    "E. Eilam. Reversing: Secrets of Reverse Engineering. Wiley, 2005.",
    "C. Cifuentes. Reverse Compilation Techniques. Thèse, Queensland University of Technology, 1994.",
    "C. Eagle, K. Nance. The Ghidra Book: The Definitive Guide. No Starch Press, 2020.",
    "National Security Agency. Ghidra. github.com/NationalSecurityAgency/ghidra",
    "A. Vaswani et al. « Attention Is All You Need ». NeurIPS, 2017.",
    "T. Brown et al. « Language Models are Few-Shot Learners ». NeurIPS, 2020.",
    "S. Yao et al. « ReAct: Synergizing Reasoning and Acting in Language Models ». ICLR, 2023.",
    "T. Schick et al. « Toolformer: Language Models Can Teach Themselves to Use Tools ». NeurIPS, 2023.",
    "Anthropic. Model Context Protocol, spécification, 2024. modelcontextprotocol.io",
    "REA — Reverse Engineer Anything (npm rea-agents). github.com/morluto/rea",
    "H. Tan et al. « LLM4Decompile: Decompiling Binary Code with Large Language Models ». EMNLP, 2024.",
    "H. Pearce et al. « Pop Quiz! Can a Large Language Model Help With Reverse Engineering? ». arXiv:2202.01142.",
    "AssaultCube, code source officiel, commit 1ece5af. github.com/assaultcube/AC",
    "Microsoft. PE Format. learn.microsoft.com/windows/win32/debug/pe-format",
    "P. Deutsch. RFC 1951 (DEFLATE) et RFC 1952 (GZIP). IETF, 1996.",
    "Directive 2009/24/CE concernant la protection juridique des programmes d’ordinateur, art. 6.",
    "I. Skochinsky. « Reversing Microsoft Visual C++ Part II: Classes, Methods and RTTI ». OpenRCE, 2006.",
    "OpenRCT2, réimplémentation libre de RollerCoaster Tycoon 2. github.com/OpenRCT2/OpenRCT2",
    "Anthropic. « Equipping agents for the real world with Agent Skills ». Anthropic Engineering, 2025.",
    "Ghidra. P-Code Reference Manual. Documentation fournie avec Ghidra.",
]
for part, (start, chunk) in enumerate(((0, REFS[:11]), (11, REFS[11:]))):
    s = new(f"Références ({part + 1}/2)", "Références")
    for i, ref in enumerate(chunk):
        y = 162 + i * 45
        s.rule(L, y, W)
        s.text(L, y + 11, 60, 26, f"[{start + i + 1}]", 17, bold=True, color=C["red"])
        s.text(L + 64, y + 11, W - 64, 30, ref, 17)

s = Slide(title="Merci", notes=NOTES[len(slides)])
s.text(1060, 34, 148, 22, f"{TOTAL:02d} / {TOTAL}", 15, bold=True, color=C["gray"], align="right")
s.text(62, 130, 1100, 170, "Merci", 150, font=FONT_BLACK, lh=1.0)
s.rect(L, 318, 96, 6, C["red"])
s.text(L, 348, W, 40, "Questions · démonstration en direct de l’éditeur de labyrinthes", 26, color=C["gray"])
s.rule(L, 430, W)
s.caption(L, 450, 500, "Réalisé par", color=C["red"])
s.text(L, 480, 540, 130, AUTHORS, 22, bold=True, gap=0.1)
s.caption(668, 450, 500, "Démonstration")
s.text(668, 480, 540, 130, ["`python -m showcase.maze`", "`/loadmap ese_maze_open`", "`/demo ese_choreography`"],
       20, gap=0.35)
s.rule(L, 674, W)
s.caption(L, 685, 900, FOOT, size=13)
slides.append(s)

assert len(slides) == TOTAL, f"notes for {TOTAL} slides, built {len(slides)}"


def main():
    OUT.mkdir(exist_ok=True)
    pptx = OUT / f"{NAME}.pptx"
    render_pptx(slides, pptx, author=", ".join(AUTHORS), title=TITLE)
    htmlfile = BUILD / "deck.html"
    render_html(slides, htmlfile, TITLE)
    from playwright.sync_api import sync_playwright
    import pymupdf
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(htmlfile.as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        bad = overflow_check(page)
        page.pdf(path=str(BUILD / "deck-draft.pdf"), print_background=True, prefer_css_page_size=True)
        browser.close()
    with pymupdf.open(BUILD / "deck-draft.pdf") as doc:
        assert len(doc) == len(slides), (len(doc), len(slides))
        doc.set_metadata(dict(doc.metadata, title=TITLE, author=", ".join(AUTHORS)))
        doc.set_toc([[1, sd.title, i + 1] for i, sd in enumerate(slides)])
        doc.save(OUT / f"{NAME}.pdf", garbage=4, deflate=True)
        if "--png" in sys.argv:
            png = BUILD / "deck-png"
            png.mkdir(exist_ok=True)
            for i, pg in enumerate(doc):
                pg.get_pixmap(matrix=pymupdf.Matrix(1, 1)).save(png / f"s{i + 1:02d}.png")
    if bad:
        print("OVERFLOW:")
        for b in bad:
            print("  ", b)
    print(f"{len(slides)} slides -> {pptx.name}, {NAME}.pdf")


if __name__ == "__main__":
    main()
