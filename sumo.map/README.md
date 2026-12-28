# Example Workflow in SUMO

This repository provides a simple example of building a SUMO scenario from scrach.

![plain_network_snapshot.png](plain_network_snapshot.png)

## Installation and setup
This workflow requires the latest development version of SUMO v1.5 (to incorporate a bug fix in the turn count router).

1. Install SUMO from [here](https://sumo.dlr.de/docs/Downloads.php#nightly_snapshots).
2. Download this repository

## Running the simulation
All files needed to run the simulation are included here.
1. Open `SUMO-GUI`
2. In the GUI, open the configuration file with `File > Open Simulation > \(thisfolder)\existing_configuration.sumocfg`
3. Run the simulation!


## Steps to generate the scenario files
Follow these steps to build the necessary files from scratch.
1. Download the OpenStreetMap datafile, `spring_street.osm`
2. Convert the OSM data with netconvert: `netconvert -c netconvert_configuration.netc.cfg`
3. Modify the existing configuration using `NETEDIT` and save the modified network as `spring_street_alternate.net.xml`
4. Generate the initial random traffic (use the modified network to ensure trips don't start or end on closed edges): `python <SUMO_HOME>/tools/randomTrips.py -n spring_street_alternate.net.xml -o random_trips.trip.xml --fringe-factor 1000 --edge-permission passenger --min-distance 50`  The option flags minimize the number of unrealistic trips in this scenario
5. Generate the initial route distribution for the existing network: `duarouter -n spring_street_baseline.net.xml --route-files random_trips.trip.xml -o random_routes.rou.xml --ignore-errors`
6. Calibrate the initial routes using existing turn counts: `python <SUMO_HOME>/tools/routeSampler.py -r random_routs.rou.xml -t existing-turns.xml -o calibrated_existing_routes.rou.xml --optimize full`
7. Obtain the trips by piping the output of the following to an xml file: `python <SUMO_HOME>/tools/route2trips.py calibrated_existing_routes.rou.xml`

These steps will generate the network and calibrated demand for the simulation.  Run the existing and baseline `sumocfg` files to get the results.


---------------------------------------------


Yes, that's the reason. The test fires **once**, at the first step where some car has a neighbour, so it happens right at the start. That's what we wanted for a test. Later, messages will be created at real events (a pothole location, say) instead.

Right now a message only travels **one hop**: the sender's direct neighbours get it, and nobody passes it on. The next step is relaying.

## The idea

Each car follows three rules when a message arrives:

1. **Duplicate cache:** if I've already seen this message id, ignore it. Without this, cars would pass the same message back and forth forever.
2. **Hop limit:** if the message has already travelled `MAX_HOPS` hops, don't pass it on.
3. **Relay:** otherwise, pass a copy to my neighbours with `hop_count` increased by 1.

## Code

Add this near your other definitions (after `send`):

```python
import copy                       # add to your imports at the top

MAX_HOPS = 3                      # a message may be passed on at most 3 times
seen = {}                         # seen[car] = set of message ids that car has already received

def broadcast(origin, message, neighbours):
    seen.setdefault(origin, set()).add(message.msg_id)   # the sender has "seen" its own message
    queue = [(origin, message)]                          # cars waiting to pass the message on

    while queue:
        car, msg = queue.pop(0)                          # take the next car in line
        if msg.hop_count >= MAX_HOPS:                    # rule 2: hop limit reached
            continue
        for nbr in neighbours[car]:
            if msg.msg_id in seen.setdefault(nbr, set()):    # rule 1: duplicate, ignore
                continue
            seen[nbr].add(msg.msg_id)
            relayed = copy.copy(msg)                     # a separate copy for this receiver
            relayed.hop_count = msg.hop_count + 1        # rule 3: one more hop
            inbox.setdefault(nbr, []).append(relayed)
            queue.append((nbr, relayed))                 # this receiver will relay it next
```

`copy.copy` matters here. Without it, changing `hop_count` would change every car's copy at once, because they would all be the same object.

In your message test, replace this line:

```python
send(car, msg, neighbours)
```

with:

```python
broadcast(car, msg, neighbours)
```

and replace the "received" printing with:

```python
for rcv, messages in inbox.items():
    print(f">>> {rcv} received it at hop {messages[0].hop_count}", flush=True)
```

## What the output should look like

```
>>> step 3: 1 sent 1-3
>>> sender's neighbours: ['10', '11', '6']
>>> 10 received it at hop 1
>>> 11 received it at hop 1
>>> 6 received it at hop 1
>>> 13 received it at hop 2
>>> 4 received it at hop 2
```

(Your cars and numbers will differ.) Check these things:

- Direct neighbours of the sender show **hop 1**.
- Cars that are not the sender's neighbours but reach it through someone else show **hop 2 or 3**. This is multi-hop relaying working.
- No car appears twice.
- Cars further than 3 hops away don't appear at all.

Then try `MAX_HOPS = 1` and `MAX_HOPS = 5` and see how the list changes. That is the quickest way to understand what the limit does.

## Weak spots to note for the report

- Everything happens inside one simulation step, so every hop is instant and we can't measure delay yet. When we get to metrics, we'll add a fixed delay per hop.
- This is plain flooding: every car relays every message once, which is wasteful. The distance-based suppression from our plan (cars far from the sender relay first, others hold back) is what reduces this overhead, and we'll add it after this works.
- Cars not within range of anyone at that step never get the message. Real mesh networks have the same problem, and it's a limit you should state.

Run it and paste the `>>>` lines you get.