from src.graph import Graph
from src.pathfinding import Pathfinder
from src.drone import Drone
from src.models import Connection, Zone


class SimulationConfig:
    def __init__(self) -> None:
        """
        Initialize the SimulationConfig with default values.
        """
        self.nb_drones = 0


class Simulation:
    def __init__(self, graph: Graph, config: SimulationConfig) -> None:
        """
        Runs the simulation.
        """
        self.graph = graph
        self.config = config
        self.pathfinder: Pathfinder = Pathfinder(graph)
        self.drones: list[Drone] = []
        self.turn: int = 0

    def initialize_drones(self) -> None:
        paths = self.pathfinder.find_alternative_paths()
        if not paths:
            raise ValueError("ERROR: No valid path between start and end hub.")
        assigned_counts = self.pathfinder.distribute_drones(
            paths, self.config.nb_drones
        )
        drone_id: int = 1
        for i, path in enumerate(paths):
            for _ in range(assigned_counts[i]):
                drone = Drone(drone_id, path)
                self.drones.append(drone)
                drone_id += 1
        start = self.graph.start_hub
        if start is None:
            raise ValueError("ERROR: No start hub defined.")
        start.current_drone_occupancy = len(self.drones)

    def all_drones_arrived(self) -> bool:
        for drone in self.drones:
            if not drone.has_arrived():
                return False
        return True

    def run(self) -> None:
        self.initialize_drones()
        while not self.all_drones_arrived():
            self.step()

    def process_turn(self) -> bool:
        ordered_drones: list[Drone] = sorted(
            self.drones,
            key=lambda drone: (
                self.can_finish_next_turn(drone),
                drone.path_index,
            ),
            reverse=True,
        )
        used_connections: list[Connection] = []
        movements: list[str] = []
        movement_occurred = False
        for drone in ordered_drones:
            if drone.has_arrived():
                continue
            if drone.is_in_transit():
                next_zone = drone.get_next_zone()
                connection = drone.current_connection
                if next_zone is None or connection is None:
                    continue
                next_zone.reserved_capacity -= 1
                next_zone.current_drone_occupancy += 1
                connection.exit()
                drone.finish_transit()
                movements.append(f"D{drone.drone_id}-{next_zone.zone_name}")
                movement_occurred = True
                continue
            current_zone = drone.get_current_zone()
            next_zone = drone.get_next_zone()
            if current_zone is None or next_zone is None:
                continue
            connection = current_zone.connections[next_zone.zone_name]
            if not connection.has_capacity():
                continue
            if next_zone.zone_type == "restricted":
                if not self.can_reserve_capacity(next_zone):
                    continue
            elif not next_zone.has_capacity():
                continue
            if next_zone.zone_type == "restricted":
                current_zone.current_drone_occupancy -= 1
                next_zone.reserved_capacity += 1
                connection.enter()
                drone.start_transit(connection)
                movements.append(
                    f"D{drone.drone_id}-{current_zone.zone_name}-{next_zone.zone_name}"
                )
                movement_occurred = True
                continue
            current_zone.current_drone_occupancy -= 1
            next_zone.current_drone_occupancy += 1
            connection.enter()
            drone.advance()
            movements.append(f"D{drone.drone_id}-{next_zone.zone_name}")
            movement_occurred = True
            used_connections.append(connection)
        for used_connection in used_connections:
            used_connection.exit()
        if movement_occurred:
            print(" ".join(movements))
        return movement_occurred

    def can_reserve_capacity(self, zone: Zone) -> bool:
        if zone.zone_type == "blocked":
            return False
        if zone.has_capacity():
            return True
        guaranteed_departures = 0
        for drone in self.drones:
            next_zone = drone.get_next_zone()
            if drone.get_current_zone() is not zone:
                continue
            if next_zone is None or next_zone is not self.graph.end_hub:
                continue
            if next_zone.zone_type in ("blocked", "restricted"):
                continue
            connection = zone.connections[next_zone.zone_name]
            if guaranteed_departures < connection.max_link_capacity:
                guaranteed_departures += 1
        predicted_occupancy = (
            zone.current_drone_occupancy
            + zone.reserved_capacity
            - guaranteed_departures
        )
        return predicted_occupancy < zone.drone_max_occupancy

    def can_finish_next_turn(self, drone: Drone) -> bool:
        if drone.has_arrived() or drone.is_in_transit():
            return False
        next_zone = drone.get_next_zone()
        if next_zone is None:
            return False
        if next_zone is not self.graph.end_hub:
            return False
        return next_zone.zone_type not in ("blocked", "restricted")

    def step(self) -> None:
        if self.all_drones_arrived():
            return
        self.turn += 1
        if not self.process_turn():
            raise RuntimeError("ERROR: Deadlock detected. No drones can move")

    def reset(self) -> None:
        self.turn = 0
        self.drones.clear()
        for zone in self.graph.zones.values():
            zone.current_drone_occupancy = 0
            zone.reserved_capacity = 0
            for connection in zone.connections.values():
                connection.current_drones = 0
        self.initialize_drones()
