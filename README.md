# Battleship – Adaptive AI Game

A Battleship game for the desktop (Python + Tkinter) where you play against a computer opponent. You choose from four opponents, and the hardest one **learns from the way you play** and uses that to beat you.

Built for the Artificial Intelligence course at **COMSATS University Islamabad, Lahore Campus**.

---

## What we made

- A full Battleship game on a 10×10 grid with a graphical interface.
- A start screen where you choose your opponent: Easy, Medium, Hard or Expert.
- Manual or random ship placement, with rotate (R key or button).
- Save and load a game, and a Main Menu button to change opponent.
- Four AI opponents, each smarter than the last.
- An Expert AI that remembers how you played in past games and adapts to you.

---

## How to run

You need Python 3.10 or later with Tkinter (it comes with the normal Python installer). No other packages are needed.

```bash
git clone https://github.com/fatima-qaisar/ai-project.git
cd ai-project
python main.py
```

To skip the start screen and play a specific opponent:

```bash
python main.py --ai probability     # random | hunt_target | probability | adaptive
```

To run the tests:

```bash
python -m unittest discover -s tests
```

---

## How to play

1. Choose an opponent on the start screen.
2. Place your ships on **Your Fleet**. Press **R** to rotate, or click **Randomize Fleet**.
3. Click on **Enemy Waters** to fire. You go first, then the AI.
4. The first player to sink all the other's ships wins.

The fleet is: Carrier (5), Battleship (4), Cruiser (3), Submarine (2) and Destroyer (1). Ships can touch each other but cannot overlap.

---

## The four opponents

| Level | Name | How it plays |
|---|---|---|
| Easy | Random | Fires at any cell it has not shot at yet. |
| Medium | Hunt & Target | Searches the board in a checkerboard pattern. After a hit, it keeps firing along that line until the ship sinks. |
| Hard | Probability | Works out where the remaining ships could still be and fires at the most likely cell. |
| Expert | Adaptive | Does what Hard does, and also uses what it has learned about you. |

No AI cheats. Each one only sees what a human player would see: which cells were hits or misses, and which ships have sunk.

### How the Hard AI decides

1. For each ship that is still afloat, it lists every place that ship could still fit on the board.
2. It rules out places that overlap a miss or a ship that has already sunk.
3. It combines the ships into complete layouts where no two ships overlap and every hit so far is explained.
4. Each cell is scored by how many of these layouts it appears in, and the AI fires at the highest-scoring cell.

When there are too many layouts to count one by one, it checks a large random sample of them instead. This is why Hard and Expert take a fraction of a second to fire.

### How the Expert AI learns

After every finished game, your shots and ship positions are saved to `data/history/player_history.json`. The AI builds a profile of you from that history:

- **Where you hide ships** (for example, near the edges, or in the centre).
- **Where you like to shoot.**
- **Which direction you place ships** (horizontal or vertical).

It then uses the profile in two ways:

- **Shooting:** it takes the Hard AI's scores and raises the scores of cells where you usually hide ships.
- **Hiding:** it places its own ships in areas where you rarely shoot, with some randomness so it is not predictable.

The AI trusts the profile more as it sees more games. With no history it plays like the Hard AI, and after 5 games it uses the profile fully. A new game always uses the latest matches.

To see what the AI has learned about you:

```bash
python -m ai.adaptive.report
```

---

## Project structure

```text
ai-project/
├── main.py                     # starts the game
├── config.py                   # grid size and fleet
│
├── engine/                     # game rules
│   ├── board.py                #   grid and attacks
│   ├── ship.py                 #   ships and sinking
│   ├── ship_placement.py       #   placing ships
│   └── game.py                 #   turns, winner, save/load
│
├── ai/
│   ├── strategies.py           # the four opponents behind one interface
│   ├── board_info.py           # what the AI is allowed to see
│   ├── conventional/
│   │   ├── random_ai.py        #   Easy
│   │   ├── hunt_target.py      #   Medium
│   │   └── probability.py      #   Hard
│   └── adaptive/
│       ├── player_history.py   #   saves finished matches
│       ├── opponent_model.py   #   builds the profile of the player
│       ├── adaptive_ai.py      #   Expert
│       └── report.py           #   shows what the AI has learned
│
├── ui/                         # the interface
│   ├── start_screen.py         #   opponent selection
│   ├── main_window.py          #   the game screen
│   ├── board_view.py           #   drawing the boards
│   ├── placement_view.py       #   rotate / randomize buttons
│   ├── components.py           #   buttons
│   └── styles.py               #   colours
│
├── evaluation/                 # tools to test how good the AIs are
├── tests/                      # unit tests
└── data/history/               # saved matches
```

---

## Limitations

- The Expert AI needs a few games before it learns much about you. Until then it plays like the Hard AI.
- It treats all saved games equally, so a habit you have already dropped still affects it for a while.
- When the Hard and Expert AIs have too many possible layouts to count, they check a random sample, so their choice can differ slightly from one game to the next. They also pause for a moment before firing.
- We tested the learning mostly against simulated players with fixed habits, not many real people.
- The game is single-player and runs on one computer only.

---

## Future improvements

- Make recent games count more than old ones, so the AI adapts faster when your style changes.
- Speed up the Hard and Expert AIs.
- Test the Expert AI with more real players.
- Add match statistics, such as accuracy and shots per game.
- Add animations and sound effects.
- Add two-player and online modes.

---

## Contributors

- Tayyaba Riaz
- Syeda Zainab Gillani
- Fatima Qaisar