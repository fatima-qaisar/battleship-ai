class Ship:
    def __init__(self, name, length):
        self.name = name
        self.length = length
        self.coordinates = []
        self.hits = 0

    # A ship sinks if it has taken as many hits as its length.
    def is_sunk(self):
        return self.hits >= self.length