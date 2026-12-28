
import math
import traci


COMM_RANGE = 100 #dist range for now 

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

from dataclasses import dataclass

# A Message is a small container for the fields we need.
# @dataclass saves us from writing the boring __init__ code ourselves.
@dataclass
class Message:
    msg_id: str          # unique id, so cars can recognise duplicates later
    sender: str          # which car created it
    event_type: str      # "event" for now
    event_edge: str      # road segment (edge) where the event is
    created_time: float  # simulation time when it was made (for expiry later)
    hop_count: int = 0   # how many relays so far (unused until relaying)

# inbox[car] = list of messages that car has received
inbox = {}

def send(sender, message, neighbours):
    # deliver a copy of the message to each neighbour of the sender
    for receiver in neighbours[sender]:
        inbox.setdefault(receiver, []).append(message)

# start SUMO with your config file and open the GUI
traci.start(["sumo-gui", "-c", "existing_configuration.sumocfg"])

message_sent = False   # makes the test run only once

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

    if not message_sent:
            for car in positions:
                if len(neighbours[car]) > 0:
                    msg = Message(
                        msg_id=f"{car}-{step}",
                        sender=car,
                        event_type="event",
                        event_edge=traci.vehicle.getRoadID(car),   # the road the car is on now
                        created_time=traci.simulation.getTime(),
                    )
                    send(car, msg, neighbours)
                    print(f"\n>>> step {step}: {car} sent {msg.msg_id}", flush=True)
                    print(f">>> sender's neighbours: {neighbours[car]}", flush=True)
                    for rcv, messages in inbox.items():
                        print(f">>> {rcv} received {len(messages)} message(s)", flush=True)
                    message_sent = True
                    break
    
traci.close()                                   # close sumo 