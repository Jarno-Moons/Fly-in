*This project has been created as part of the 42 curriculum by jamoons.*

# Fly-in

## Description

Fly-in is a drone traffic simulation developed in Python as
part of the 42 Common Core curriculum.

The objective is to transport multiple drones from a starting
hub to an ending hub in as few turns as possible while
respecting movement rules, zone capacities and connection
capacities.

The simulation uses a custom undirected graph representation,
a modified version of Dijkstra's shortest-path algorithm,
alternative path discovery and a congestion-aware drone
distribution strategy.

The project also includes an interactive graphical interface
built with Pygame, allowing users to visualize drone movements,
inspect capacities and control simulation playback.

### Features

- Custom object-oriented graph implementation.
- Map parsing with input validation and descriptive errors.
- Weighted pathfinding using Dijkstra's algorithm.
- Priority, restricted, normal and blocked zones.
- Alternative paths with shared zones and connections.
- Congestion-aware drone distribution.
- Zone and connection capacity management.
- Capacity reservations for restricted movements.
- Simultaneous turn-based drone movements.
- Deadlock detection.
- Terminal output and interactive graphical visualization.
- Python type annotations and documented methods.

## Instructions

### Requirements

- Python 3.10 or higher
- uv
- Pygame (installed through the project dependencies)

### Installation

Install the project dependencies from the repository root:

```bash
make install
```

### Terminal mode

Run the simulation with a map file:

```bash
uv run python main.py maps/easy/01_linear_path.txt
```

### Graphical mode

Launch the interactive Pygame visualization:

```bash
uv run python main.py maps/easy/01_linear_path.txt --gui
```

Replace the map file path with any valid Fly-in map.

### Makefile commands

| Command | Description |
|---|---|
| `make install` | Install project dependencies. |
| `make run ARGS="<map_file>"` | Run the terminal simulation. |
| `make run ARGS="<map_file> --gui"` | Launch the graphical interface. |
| `make debug ARGS="<map_file>"` | Run with the Python debugger. |
| `make clean` | Remove generated Python cache files. |
| `make lint` | Run flake8 and mypy checks. |
| `make lint-strict` | Run stricter static type checking. |

For example:

```bash
make run ARGS="maps/easy/01_linear_path.txt"
```

```bash
make run ARGS="maps/hard/03_ultimate_challenge.txt --gui"
```

## Map Format

Each map is defined in a text file containing the number
of drones, zone definitions and connections between zones.

### Instructions

| Instruction | Description |
|---|---|
| `nb_drones:` | Number of drones to deliver. |
| `start_hub:` | Starting zone. |
| `end_hub:` | Destination zone. |
| `hub:` | Intermediate zone. |
| `connection:` | Bidirectional connection between two zones. |

### Zone types

| Type | Movement cost | Description |
|---|---|---|
| Normal | 1 turn | Standard accessible zone. |
| Priority | 1 turn | Preferred when path costs are equal. |
| Restricted | 2 turns | Requires an additional turn to enter. |
| Blocked | Inaccessible | Cannot be entered by drones. |

### Optional metadata

Zones support the following metadata:

- `zone`: Movement type (default: normal).
- `color`: Display color (default: unspecified).
- `max_drones`: Maximum zone occupancy (default: 1).

Connections support:

- `max_link_capacity`: Maximum connection capacity (default: 1).

The start and end hubs have unlimited drone occupancy.

Metadata is enclosed in square brackets. Empty lines
and lines beginning with `#` are ignored.

### Input validation

The parser validates mandatory definitions, coordinates,
metadata, unique zone names, connection endpoints and
positive capacities.

Invalid input produces descriptive error messages,
including line numbers where applicable.

## Algorithm and Implementation Strategy

### Graph representation

The map is represented as a custom undirected graph
using an adjacency-list structure implemented with
Python dictionaries.

Each zone is represented by a Zone object containing
its coordinates, movement type, occupancy and
connections to neighboring zones.

Each bidirectional connection is represented by a
single Connection object shared by both endpoint zones.
This ensures that both directions use the same
connection capacity.

The graph requires O(V + E) storage, where V is the
number of zones and E is the number of connections.

No external graph or pathfinding libraries are used.

### Shortest-path algorithm

The Pathfinder implements a modified version of
Dijkstra's algorithm.

The algorithm maintains four main data structures:

- distances: Best known movement cost from the start.
- previous: Predecessors used to reconstruct the path.
- visited: Zones whose shortest distances are finalized.
- priority_counts: Number of priority zones encountered
  along the best known path.

All distances are initialized to infinity except the
starting zone, which has a distance of zero.

During each iteration, the closest unvisited zone is
selected and its neighboring zones are examined.
Blocked zones and explicitly excluded zones or
connections are ignored.

Normal and priority zones have a movement cost of one
turn, while restricted zones cost two turns.

A route is updated when a lower movement cost is found.
When two routes have equal costs, the route containing
more priority zones is preferred.

Once the destination is selected, the path is
reconstructed by following predecessors backwards
and reversing the resulting list.

The implementation uses linear selection instead of
a priority queue, resulting in a time complexity of
O(V² + E) and auxiliary space complexity of O(V).

### Alternative path discovery

Using only the shortest path can create unnecessary
congestion when multiple drones share the same route.

To discover alternatives, the Pathfinder first finds
the original shortest path. It then repeats Dijkstra's
algorithm while temporarily excluding one connection
of that original path at a time.

Valid alternatives are stored without duplicates.

Unlike excluding entire zones, this approach allows
different paths to share intermediate zones and
connections without modifying the original graph.

This strategy discovers useful alternatives without
attempting to enumerate every possible path.

### Path cost and capacity

Each discovered path is evaluated using two properties:

- Movement cost: Total turns required by a single drone
  to complete the path without waiting.
- Bottleneck capacity: Minimum capacity among all
  intermediate zones and connections along the path.

The start and end hubs are excluded from zone capacity
calculations because their occupancy is unlimited.

These properties are used to estimate the efficiency
of each path.

### Congestion-aware drone distribution

Drones are assigned individually to the path with the
lowest estimated arrival time.

The algorithm calculates the following values:

    path_delay = assigned_drones // path_capacity

    connection_delay = max(
        connection_load // connection_capacity
    )

    estimated_arrival = path_cost + max(
        path_delay, connection_delay
    )

The connection load represents the total number of
drones assigned to that connection across all paths.

This prevents overlapping paths from being treated
as completely independent routes.

When estimated arrival times are equal, the algorithm
prefers the path with the lowest arrival estimate
before shared connection congestion.

After assigning a drone, the corresponding path count
and connection loads are updated.

This greedy distribution strategy provides an estimate
of the best allocation. It does not guarantee a globally
optimal solution for every possible graph.

### Turn-based simulation

The Simulation class coordinates all drone movements
and enforces the actual zone and connection capacities.

During each turn, drones are processed in an order
based on:

1. Previously promised departures.
2. Drones one normal movement away from delivery.
3. Progress along their assigned paths.

Processing drones further along their paths first
helps release capacity for following drones.

Normal movements are completed within one turn.
Connections used for these movements remain occupied
until the end of that turn.

Drones entering restricted zones spend their first
turn travelling along the connection and arrive
during the following turn.

Delivered drones are excluded from further movement.

### Capacity reservations and promised departures

Restricted movements require additional coordination
because a drone must be able to enter its destination
during the following turn.

Before beginning restricted transit, the simulation
reserves capacity in the destination zone.

If the destination is currently full, the simulation
attempts to register promised departures for drones
already occupying that zone.

A promised departure allocates capacity in the
departing drone's next zone and connection.

These departures are prioritized during the next turn
to make space for the incoming restricted movement.

If insufficient departures can be registered, newly
created promises are rolled back and the incoming
drone waits.

The simulation tracks physical occupancy, reserved
capacity and promised capacity separately.

### Deadlock detection

If no drone can move during a turn and not all drones
have reached their destination, the simulation reports
a deadlock instead of continuing indefinitely.

Disconnected maps are detected during path discovery
and produce an error before simulation begins.

## Graphical Visualization

The project includes an interactive graphical interface
developed using Pygame.

The visualization displays:

- Zones using their map coordinates and configured colors.
- Bidirectional connections between zones.
- Zone occupancy and maximum capacity.
- Current connection occupancy and maximum capacity.
- Drone positions and unique identifiers.
- Restricted transit between zones.
- Current simulation turn and delivered drone count.
- Playback speed and simulation status.

Drones travelling towards restricted zones are drawn
at the midpoint of their current connection.

The map is automatically scaled and centered within
the window. Users can zoom and move the camera to
inspect larger or more complex maps.

The graphical interface uses the same Simulation
instance as terminal mode. Rendering is separated
from the simulation logic.

### Controls

| Control | Action |
|---|---|
| Space | Play or pause the simulation. |
| N | Advance one turn while paused. |
| + | Increase playback speed. |
| - | Decrease playback speed. |
| R | Reset the camera view. |
| L | Toggle zone and connection labels. |
| Mouse wheel | Zoom in or out. |
| Left mouse button | Drag the map. |
| P | Reset and replay the simulation. |
| Escape | Close the visualization. |

The interface starts in a paused state, allowing
users to inspect the map before running the simulation.

Manual turn progression makes it easier to observe
capacity restrictions, bottlenecks and movement decisions.

## Example Input and Output

### Input

The following example contains two drones and a simple
linear path between the start and end hubs.

```text
nb_drones: 2

start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```

### Execution

```bash
uv run python main.py maps/easy/01_linear_path.txt
```

### Expected output

```text
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

Each output line represents one simulation turn.

A normal movement is displayed as:

    D<ID>-<zone>

A drone travelling along a connection towards a
restricted zone is displayed as:

    D<ID>-<origin>-<destination>

Waiting drones are omitted from the output.

The example completes in four turns.

## Benchmark Results

The following results were obtained using the provided
Fly-in benchmark maps during development.

| Difficulty | Map | Optimal turns | Achieved turns |
|---|---|---:|---:|
| Easy | Linear Path | 4 | 4 |
| Easy | Simple Fork | 4 | 4 |
| Easy | Basic Capacity | 4 | 4 |
| Medium | Dead End Trap | 8 | 8 |
| Medium | Circular Loop | 10 | 10 |
| Medium | Priority Puzzle | 6 | 6 |
| Hard | Maze Nightmare | 13 | 13 |
| Hard | Capacity Hell | 16 | 16 |
| Hard | Ultimate Challenge | 26 | 26 |
| Challenger | The Impossible Dream | 43 | 43 |

All nine mandatory maps reached their exact optimal
number of turns during testing.

The challenger map also reached its optimum of 43 turns.

These results demonstrate the effectiveness of the
alternative path discovery, congestion-aware distribution
and capacity reservation strategies on the provided maps.

## Resources

### Documentation and references

- Python documentation:
  https://docs.python.org/3/

- Python type annotations:
  https://docs.python.org/3/library/typing.html

- Dijkstra's algorithm:
  https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm

- Graph theory:
  https://en.wikipedia.org/wiki/Graph_theory

- Pygame documentation:
  https://www.pygame.org/docs/

- uv documentation:
  https://docs.astral.sh/uv/

- Flake8 documentation:
  https://flake8.pycqa.org/

- Mypy documentation:
  https://mypy.readthedocs.io/

- PEP 8 - Python style guide:
  https://peps.python.org/pep-0008/

- PEP 257 - Docstring conventions:
  https://peps.python.org/pep-0257/

### AI usage

ChatGPT was used throughout the development of this
project as a learning assistant and programming tutor.

AI assistance included:

- Understanding the project requirements.
- Planning the project structure and class responsibilities.
- Learning graph theory and Dijkstra's algorithm.
- Exploring alternative path discovery strategies.
- Developing drone distribution and congestion estimates.
- Reasoning about simultaneous movements and capacity
  reservations.
- Debugging errors and investigating benchmark results.
- Generating test cases and identifying edge cases.
- Learning Pygame and graphical rendering techniques.
- Reviewing code quality and type annotations.
- Writing and reviewing docstrings and README documentation.
- Preparing for the peer evaluation and live coding exercise.

The development process followed a step-by-step learning
approach. AI provided explanations, hints, examples,
code review and debugging assistance.

AI-generated suggestions were reviewed, adapted and
tested during development, with an emphasis on
understanding the implementation and its design decisions.

