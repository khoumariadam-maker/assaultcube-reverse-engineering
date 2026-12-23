# Un replay d’une partie qui n’a jamais eu lieu

**Khoumari Adam · M2 ESE**

> « Cette scène ressemble à un enregistrement. Pourtant, personne n’a joué. Le fichier a été écrit en Python. »

1. Projeter [l’animation](choreography.gif) jusqu’à ce que les 24 points forment « M2 ». Chaque point vient d’un paquet de position relu dans le fichier.
2. Ouvrir AssaultCube en mode local et entrer `/demo ese_choreography`. La scène dure 24 secondes. La formation se met en place vers 8,4 secondes et reste en place jusqu’à la fin. La touche **Tab** montre les clients fictifs. La touche **Espace** change le mode spectateur.
3. Montrer [le générateur Python](make_choreography.py). Il place les joueurs de départ sur une ellipse, calcule leur trajet vers les lettres et encode leurs coordonnées dix fois par seconde. Pour reconstruire le fichier, lancer `python .\examples\make_choreography.py` depuis la racine du projet.

Le projet précédent retrouvait les événements à partir du fichier. Cette expérience suit le chemin inverse. Elle écrit un en-tête de 428 octets, un premier bloc qui charge `ac_douze` et établit 24 joueurs fictifs, puis 241 blocs horodatés qui contiennent leurs positions. Le jeu d’origine a reconnu le replay, chargé la carte et annoncé les 24 clients. [Lecture des replays](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/server.cpp#L1217) · [Lecture des positions](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/clients2c.cpp#L113).
