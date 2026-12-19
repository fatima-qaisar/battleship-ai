# Battleship – Adaptive AI Game

A Python-based implementation of the classic **Battleship** strategy game, featuring an adaptive AI opponent that learns from previous matches and adjusts its strategies based on player behavior.

## Overview

Battleship is a turn-based strategy game in which the player competes against an AI opponent. Each player has a fleet of ships placed on a 10×10 grid. The objective is to locate and sink all of the opponent's ships before they sink yours.

Unlike a traditional Battleship game with fixed AI behavior, this project incorporates an adaptive opponent model that analyzes historical gameplay data to make more informed decisions.

## Features

- **Interactive GUI:** Play using a graphical interface built with Python and Tkinter.
- **10×10 Game Board:** Two separate grids for the player and AI.
- **Ship Placement:** Place ships manually on your board.
- **AI Opponent:** Compete against an AI that selects attacks and places ships strategically.
- **Adaptive AI:** Uses historical match data to identify player tendencies and adjust its strategy.
- **Player History:** Saves completed match information for future analysis.
- **Opponent Modeling:** Builds attack heatmaps and ship-placement patterns from previous matches.
- **Game Management:** Supports saving and loading game states.

## How the Adaptive AI Works

The adaptive AI uses historical gameplay information to build an opponent model.

It analyzes two main aspects:

**1. Player Attack Patterns**
- Records the coordinates attacked by the player.
- Builds an attack heatmap based on frequently targeted positions.
- Uses these patterns to anticipate player behavior.

**2. Player Ship Placement Patterns**
- Analyzes the coordinates of previously placed ships.
- Identifies tendencies such as edge placement, center placement, and horizontal orientation.
- Uses these patterns to improve its own ship-placement strategy.

The opponent model also calculates a confidence score based on the number of previous matches analyzed. As more matches are recorded, the model has more historical information available to guide its decisions.

## Technologies Used

- **Python** – Core programming language
- **Tkinter** – Graphical user interface
- **JSON** – Match history and game-state storage
- **Git & GitHub** – Version control and project collaboration

## Project Structure

```text
PROJECT/
│
├── main.py                  # Application entry point
├── ui.py                    # Graphical user interface
├── game.py                  # Game logic and turn management
├── board.py                 # Board representation and attack handling
├── config.py                # Game constants and fleet configuration
├── ship_placement.py        # Ship placement functionality
├── adaptive_ai.py           # Adaptive AI decision-making
├── opponent_model.py        # Opponent behavior analysis
├── player_history.py        # Historical match data management
│
├── player_history.json      # Saved gameplay history (generated)
├── requirements.txt         # Project dependencies (if included)
└── README.md                # Project documentation
```

*Note: Adjust the file names above if your actual repository uses a different structure.*

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- Tkinter (usually included with standard Python installations)

### 1. Clone the Repository

```bash
git clone https://github.com/fatima-qaisar/ai-project.git
```

### 2. Navigate to the Project Directory

```bash
cd ai-project
```

### 3. Create a Virtual Environment (Recommended)

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

### 4. Install Dependencies

If a `requirements.txt` file is provided:

```bash
pip install -r requirements.txt
```

Otherwise, install any external dependencies required by the project.

### 5. Run the Game

```bash
python main.py
```

Replace `main.py` with your actual application entry-point filename if necessary.

## Gameplay

1. Launch the application.
2. Place your fleet of ships on your 10×10 grid.
3. Begin the match against the AI opponent.
4. Select coordinates on the opponent's board to launch attacks.
5. Alternate turns with the AI.
6. Continue until all ships belonging to one player have been sunk.

Completed matches contribute to the historical dataset used by the adaptive opponent model.

## Future Improvements

- More advanced AI prediction and attack strategies.
- Improved opponent modeling with additional behavioral patterns.
- Enhanced graphical interface and animations.
- Difficulty levels with different AI strategies.
- More detailed match statistics and performance analysis.

## Contributors
- Tayyaba Riaz
- Syeda Zainab Gillani
- Fatima Qaiser

Developed as part of an Artificial Intelligence course project at **COMSATS University Islamabad, Lahore Campus**.

