
import math
import traci


COMM_RANGE = 30 #dist range for now 

def distance(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

def find_neighbours(positions):
    neighbours = {car: [] for car in positions}
    ids = list(positions)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a, b = ids[i], ids[j]
            if distance(positions[a], positions[b]) <= COMM_RANGE:
                neighbours[a].append(b)
                neighbours[b].append(a)
    return neighbours

# start SUMO with your config file and open the GUI
traci.start(["sumo-gui", "-c", "existing_configuration.sumocfg"])

for step in range(100):            # one loop for everything
    traci.simulationStep()

    # 1. read position and speed of every car that is on the map right now
    positions = {}
    speeds = {}
    for car in traci.vehicle.getIDList():
        positions[car] = traci.vehicle.getPosition(car)   # (x, y) in metres
        speeds[car] = traci.vehicle.getSpeed(car)         # metres per second

    # 2. neighbours, using the positions we just read
    neighbours = find_neighbours(positions)
    
    if step % 10 == 0:
        print(f"--- step {step} ---", flush=True)
        for car in positions:
            x, y = positions[car]
            print(f"{car} | pos=({x:.0f}, {y:.0f}) | speed={speeds[car]:.1f} m/s | neighbours={neighbours[car]}", flush=True)


traci.close()                                   # close sumo 