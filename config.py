# This is the total board size. I decided to use a 10 x 10 grid.
# We can increase it later, if you guys want.
GRID_SIZE = 10

# Each block in the grid will be represented by one of these, once the game begins.
# EMPTY means empty block where there is nothing, SHIP means there is a hidden ship there
# HIT means a successful SHIP has been hit and MISS means EMPTY water has been hit.
# PS. If you haven't alredy played this game online, I'd recommend you should. It will make it easier to understand :)
EMPTY = 0
SHIP = 1
HIT = 2
MISS = 3

# This dictionary is for the names and lengths of all the ships present in the fleet.
# There are five types of ships, and the number represent how many blocks it takes up.
FLEET = {
    "Carrier": 5,
    "Battleship": 4,
    "Cruiser": 3,
    "Submarine": 2,
    "Destroyer": 1
}