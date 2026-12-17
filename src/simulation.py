from src.graph import Graph
from src.pathfinding import Pathfinder
from src.drone import Drone
from src.models import Connection, Zone


class SimulationConfig:
    """Store configuration settings for the drone simulation."""

    def __init__(self) -> None:
        """Initialize the configuration with an unset drone count."""
        self.nb_drones = 0


class Simulation:
    """
    Coordinate drone movements and manage simulation resources.

    Assign paths, process simulation turns, manage zone and
        connection capacities, and coordinate restricted movements
            using capacity reservations and promised departures.
    """

    def __init__(self, graph: Graph, config: SimulationConfig) -> None:
        """
        Initialize the simulation with a graph and configuration.

        Args:
            graph: Graph containing the zones and connections.
            config: Configuration containing the number of drones.
        """
        self.graph = graph
        self.config = config
        self.pathfinder: Pathfinder = Pathfinder(graph)
        self.drones: list[Drone] = []
        self.turn: int = 0
        self.promised_departures: set[Drone] = set()
        self.promised_zone_capacity: dict[Zone, int] = {}
        self.promised_connection_capacity: dict[Connection, int] = {}

    def initialize_drones(self) -> None:
        """
        Discover paths and initialize drones at the start hub.

        Distribute drones across available paths and create them
            in round-robin order according to their assigned counts.

        Raises:
            ValueError: If no valid path exists or the start hub
                is not defined.
        """
        paths = self.pathfinder.find_alternative_paths()
        if not paths:
            raise ValueError("ERROR: No valid path between start and end hub.")
        assigned_counts = self.pathfinder.distribute_drones(
            paths, self.config.nb_drones
        )
        drone_id: int = 1
        while sum(assigned_counts) > 0:
            for i, path in enumerate(paths):
                if assigned_counts[i] > 0:
                    drone = Drone(drone_id, path)
                    self.drones.append(drone)
                    drone_id += 1
                    assigned_counts[i] -= 1
        start = self.graph.start_hub
        if start is None:
            raise ValueError("ERROR: No start hub defined.")
        start.current_drone_occupancy = len(self.drones)

    def all_drones_arrived(self) -> bool:
        """
        Check whether all drones have reached their destination.

        Returns:
            True if every drone has arrived, otherwise False.
        """
        for drone in self.drones:
            if not drone.has_arrived():
                return False
        return True

    def run(self) -> None:
        """
        Initialize and run the simulation until all drones arrive.

        Raises:
            ValueError: If drone initialization fails.
            RuntimeError: If a deadlock or inconsistent movement
                state is detected.
        """
        self.initialize_drones()
        while not self.all_drones_arrived():
            self.step()

    def process_turn(self) -> bool:
        """
        Process drone movements for a single simulation turn.

        Prioritize promised departures, drones close to delivery
            and drones further along their paths. Complete ongoing
                transits, validate capacities and reserve space for
                    restricted movements.

        Release connections used for single-turn movements and
            print all movements performed during the turn.

        Returns:
            True if at least one drone moved, otherwise False.

        Raises:
            RuntimeError: If a promised departure cannot be
                completed or a capacity inconsistency is detected.
        """
        active_promises = self.promised_departures.copy()
        ordered_drones: list[Drone] = sorted(
            self.drones,
            key=lambda drone: (
                drone in active_promises,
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
                if (
                    next_zone.hub_type not in ("start_hub", "end_hub")
                    and next_zone.current_drone_occupancy
                    >= next_zone.drone_max_occupancy
                ):
                    raise RuntimeError(
                        "ERROR: Reserved arrival would exceed zone capacity."
                    )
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
            is_promised = drone in active_promises
            self.release_promised_departure(drone)
            if not self.has_unpromised_connection_capacity(connection):
                if is_promised:
                    raise RuntimeError(
                        "ERROR: Promised departure blocked "
                        "by connection capacity."
                    )
                continue
            if next_zone.zone_type == "restricted":
                if not self.can_reserve_capacity(next_zone):
                    continue
            elif not self.has_unpromised_zone_capacity(next_zone):
                if is_promised:
                    raise RuntimeError(
                        "ERROR: Promised departure blocked by zone capacity."
                    )
                continue
            if next_zone.zone_type == "restricted":
                current_zone.current_drone_occupancy -= 1
                next_zone.reserved_capacity += 1
                connection.enter()
                drone.start_transit(connection)
                movements.append(
                    f"D{drone.drone_id}-{current_zone.zone_name}"
                    f"-{next_zone.zone_name}"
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
        """
        Determine whether a zone can accommodate a future arrival.

        If no capacity is immediately available, attempt to register
            promised departures for drones currently occupying the zone.
        Roll back newly registered promises if insufficient capacity
            can be made available.

        Args:
            zone: Destination zone requiring reserved capacity.

        Returns:
            True if capacity can be reserved, otherwise False.
        """
        if zone.zone_type == "blocked":
            return False
        if self.has_unpromised_zone_capacity(zone):
            return True
        promised_capacity = self.promised_zone_capacity.get(zone, 0)
        total_occupancy = (
            zone.current_drone_occupancy
            + zone.reserved_capacity
            + promised_capacity
        )
        required_departures = total_occupancy + 1 - zone.drone_max_occupancy
        new_promises: list[Drone] = []
        guaranteed_departures = 0
        for drone in self.drones:
            if drone.get_current_zone() is not zone:
                continue
            if drone in self.promised_departures:
                guaranteed_departures += 1
            elif self.register_promised_departure(drone):
                new_promises.append(drone)
                guaranteed_departures += 1
            if guaranteed_departures >= required_departures:
                return True
        for promise in new_promises:
            self.release_promised_departure(promise)
        return False

    def can_finish_next_turn(self, drone: Drone) -> bool:
        """
        Check whether a drone is one movement from its destination.

        Args:
            drone: Drone to evaluate.

        Returns:
            True if the drone is not in transit and can reach the
                end hub with a single-turn movement, otherwise False.
        """
        if drone.has_arrived() or drone.is_in_transit():
            return False
        next_zone = drone.get_next_zone()
        if next_zone is None:
            return False
        if next_zone is not self.graph.end_hub:
            return False
        return next_zone.zone_type not in ("blocked", "restricted")

    def step(self) -> None:
        """
        Advance the simulation by one turn.

        Do nothing if all drones have already arrived.

        Raises:
            RuntimeError: If no drone can move or an inconsistent
                movement state is detected.
        """
        if self.all_drones_arrived():
            return
        self.turn += 1
        if not self.process_turn():
            raise RuntimeError("ERROR: Deadlock detected. No drones can move")

    def reset(self) -> None:
        """
        Restore the simulation to its initial state.

        Clear drones, turn count, capacity reservations and
            promised departures. Reset zone and connection occupancy
                before initializing new drones.

        Raises:
            ValueError: If drone initialization fails.
        """
        self.turn = 0
        self.drones.clear()
        self.promised_connection_capacity.clear()
        self.promised_departures.clear()
        self.promised_zone_capacity.clear()
        for zone in self.graph.zones.values():
            zone.current_drone_occupancy = 0
            zone.reserved_capacity = 0
            for connection in zone.connections.values():
                connection.current_drones = 0
        self.initialize_drones()

    def can_depart_next_turn(self, drone: Drone) -> bool:
        """
        Check whether a drone is eligible for a promised departure.

        Only consider drones occupying a zone whose next destination
            has available capacity and requires a single-turn movement.

        Args:
            drone: Drone to evaluate.

        Returns:
            True if the drone is eligible, otherwise False.
        """
        current_zone = drone.get_current_zone()
        next_zone = drone.get_next_zone()
        if (
            drone.has_arrived()
            or drone.is_in_transit()
            or current_zone is None
            or next_zone is None
        ):
            return False
        if next_zone.zone_type in ("blocked", "restricted"):
            return False
        return next_zone.has_capacity()

    def register_promised_departure(self, drone: Drone) -> bool:
        """
        Register a planned departure for a drone.

        Validate eligibility and reserve destination zone and
            connection capacity for the planned movement.

        Args:
            drone: Drone whose departure should be registered.

        Returns:
            True if the departure was successfully registered,
                otherwise False.
        """
        if drone in self.promised_departures or not self.can_depart_next_turn(
            drone
        ):
            return False
        current_zone = drone.get_current_zone()
        next_zone = drone.get_next_zone()
        if current_zone is None or next_zone is None:
            return False
        promised_capacity = self.promised_zone_capacity.get(next_zone, 0)
        total_occupancy = (
            next_zone.current_drone_occupancy
            + next_zone.reserved_capacity
            + promised_capacity
        )
        if (
            total_occupancy >= next_zone.drone_max_occupancy
            and next_zone.hub_type not in ("start_hub", "end_hub")
        ):
            return False
        connection = current_zone.connections[next_zone.zone_name]
        promised_connections = self.promised_connection_capacity.get(
            connection, 0
        )
        if promised_connections >= connection.max_link_capacity:
            return False
        self.promised_departures.add(drone)
        promised_capacity += 1
        self.promised_zone_capacity[next_zone] = promised_capacity
        promised_connections += 1
        self.promised_connection_capacity[connection] = promised_connections
        return True

    def has_unpromised_zone_capacity(self, zone: Zone) -> bool:
        """
        Check zone capacity while accounting for promised arrivals.

        Consider current occupancy, restricted movement reservations
            and capacity allocated to promised departures.

        Args:
            zone: Zone whose available capacity is checked.

        Returns:
            True if additional capacity is available, otherwise False.
        """
        if zone.zone_type == "blocked":
            return False
        if zone.hub_type in ("start_hub", "end_hub"):
            return True
        promised_capacity = self.promised_zone_capacity.get(zone, 0)
        total_occupancy = (
            zone.current_drone_occupancy
            + zone.reserved_capacity
            + promised_capacity
        )
        return total_occupancy < zone.drone_max_occupancy

    def has_unpromised_connection_capacity(
        self, connection: Connection
    ) -> bool:
        """
        Check connection capacity while accounting for promises.

        Args:
            connection: Connection whose available capacity is checked.

        Returns:
            True if current usage and promised usage are below
                the maximum connection capacity, otherwise False.
        """
        promised_connections = self.promised_connection_capacity.get(
            connection, 0
        )
        total_usage = connection.current_drones + promised_connections
        return total_usage < connection.max_link_capacity

    def release_promised_departure(self, drone: Drone) -> None:
        """
        Remove a promised departure and release its allocated capacity.

        Do nothing if the drone has no registered departure.

        Args:
            drone: Drone whose promised departure should be released.

        Raises:
            RuntimeError: If the drone has an inconsistent position.
        """
        if drone not in self.promised_departures:
            return
        current_zone = drone.get_current_zone()
        next_zone = drone.get_next_zone()
        if current_zone is None or next_zone is None:
            raise RuntimeError("ERROR: Inconsistent simulation state.")
        connection = current_zone.connections[next_zone.zone_name]
        self.promised_departures.remove(drone)
        self.promised_zone_capacity[next_zone] -= 1
        self.promised_connection_capacity[connection] -= 1
