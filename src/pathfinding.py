from src.models import Zone, Connection
from src.graph import Graph


class Pathfinder:
    """Find valid paths and distribute drones based on estimated costs."""

    def __init__(self, graph: Graph) -> None:
        """
        Initialize the pathfinder with an existing graph.

        Args:
            graph: Graph containing the zones and connections to search.
        """
        self.graph = graph

    def find_shortest_path(
        self,
        excluded_zones: set[str] | None = None,
        excluded_connections: set[Connection] | None = None,
    ) -> list[Zone]:
        """
        Find the lowest-cost path using Dijkstra's algorithm.

        Prefer paths containing more priority zones when movement
            costs are equal.

        Args:
            excluded_zones: Optional set of zone names to avoid.
            excluded_connections: Optional set of connections to avoid.

        Returns:
            Ordered list of zones from start to end, or an empty
                list if no valid path exists.

        Raises:
            ValueError: If the start or end hub is not defined.
        """
        if excluded_zones is None:
            excluded_zones = set()
        if excluded_connections is None:
            excluded_connections = set()
        distances: dict[str, float] = {}
        previous: dict[str, str] = {}
        visited: set[str] = set()
        priority_counts: dict[str, int] = {}
        start = self.graph.start_hub
        end = self.graph.end_hub
        if start is None or end is None:
            raise ValueError("ERROR: Both start and end hub must be defined.")
        for zone_name in self.graph.zones:
            distances[zone_name] = float("inf")
            priority_counts[zone_name] = 0
        distances[start.zone_name] = 0
        while True:
            current_zone: str | None = None
            lowest_distance: float = float("inf")
            for zone_name, distance in distances.items():
                if zone_name not in visited and distance < lowest_distance:
                    current_zone = zone_name
                    lowest_distance = distance
            if current_zone is None:
                return []
            if current_zone == end.zone_name:
                break
            visited.add(current_zone)
            zone = self.graph.zones[current_zone]
            for neighbour_name, connection in zone.connections.items():
                neighbour = connection.get_destination(zone)
                if (
                    neighbour_name in visited
                    or neighbour_name in excluded_zones
                    or neighbour.zone_type == "blocked"
                    or connection in excluded_connections
                ):
                    continue
                movement_cost = 1
                if neighbour.zone_type == "restricted":
                    movement_cost = 2
                new_distance = lowest_distance + movement_cost
                new_priority_count = priority_counts[current_zone]
                if neighbour.zone_type == "priority":
                    new_priority_count += 1
                if new_distance < distances[neighbour_name] or (
                    new_distance == distances[neighbour_name]
                    and priority_counts[neighbour_name] < new_priority_count
                ):
                    distances[neighbour_name] = new_distance
                    previous[neighbour_name] = current_zone
                    priority_counts[neighbour_name] = new_priority_count
        path: list[Zone] = []
        current: str = end.zone_name
        while current != start.zone_name:
            path.append(self.graph.zones[current])
            current = previous[current]
        path.append(start)
        path.reverse()
        return path

    def calculate_path_cost(self, path: list[Zone]) -> int:
        """
        Calculate the total movement cost of a path.

        Args:
            path: Ordered list of zones along the route.

        Returns:
            Total number of turns required without waiting.
        """
        total_cost: int = 0
        for zone in path[1:]:
            if zone.zone_type == "restricted":
                total_cost += 1
            total_cost += 1
        return total_cost

    def calculate_path_capacity(self, path: list[Zone]) -> int:
        """
        Calculate the minimum capacity along a path.

        Consider intermediate zone capacities and all connection
        capacities, excluding the unlimited start and end hubs.

        Args:
            path: Ordered list of zones along the route.

        Returns:
            Minimum capacity along the path, or zero if the path
            contains fewer than two zones.
        """
        if len(path) < 2:
            return 0
        lowest_capacity = float("inf")
        for zone in path[1:-1]:
            if zone.drone_max_occupancy < lowest_capacity:
                lowest_capacity = zone.drone_max_occupancy
        for i in range(len(path) - 1):
            current_zone = path[i]
            next_zone = path[i + 1]
            connection = next_zone.connections[current_zone.zone_name]
            if connection.max_link_capacity < lowest_capacity:
                lowest_capacity = connection.max_link_capacity
        return int(lowest_capacity)

    def distribute_drones(
        self, paths: list[list[Zone]], nb_drones: int
    ) -> list[int]:
        """
        Distribute drones across paths using estimated arrival times.

        Consider movement costs, bottleneck capacities and shared
            connection congestion. Assign drones individually to the
                path with the earliest estimated arrival time.

        When estimated arrival times are equal, prefer the path
            with the lowest arrival time before shared congestion.

        Args:
            paths: List of available paths from start to end.
            nb_drones: Total number of drones to distribute.

        Returns:
            List containing the number of drones assigned to
            each path, in the same order as the input paths.
        """
        assigned_counts = [0] * len(paths)
        costs: list[int] = []
        capacities: list[int] = []
        connection_load: dict[Connection, int] = {}
        for path in paths:
            costs.append(self.calculate_path_cost(path))
            capacities.append(self.calculate_path_capacity(path))
            for connection in self.get_path_connections(path):
                connection_load[connection] = 0
        if not paths:
            return []
        for _ in range(nb_drones):
            best_path_index: int | None = None
            earliest_arrival = float("inf")
            earliest_independent_arrival = float("inf")
            for i in range(len(paths)):
                path_delay = assigned_counts[i] // capacities[i]
                connection_delay = self.calculate_path_congestion(
                    paths[i], connection_load
                )
                arrival_time = costs[i] + max(path_delay, connection_delay)
                independent_arrival = costs[i] + path_delay
                if (arrival_time < earliest_arrival) or (
                    arrival_time == earliest_arrival
                    and independent_arrival < earliest_independent_arrival
                ):
                    earliest_arrival = arrival_time
                    earliest_independent_arrival = independent_arrival
                    best_path_index = i
            if best_path_index is not None:
                assigned_counts[best_path_index] += 1
                chosen_path = paths[best_path_index]
                for connection in self.get_path_connections(chosen_path):
                    connection_load[connection] += 1
        return assigned_counts

    def find_alternative_paths(self) -> list[list[Zone]]:
        """
        Find alternative paths by excluding individual connections.

        Find the shortest path first, then repeat the search while
            excluding one connection of the original path at a time.

        Returns:
            List of unique discovered paths, or an empty list
                if no valid path exists.

        Raises:
            ValueError: If the start or end hub is not defined.
        """
        paths: list[list[Zone]] = []
        path = self.find_shortest_path()
        if not path:
            return paths
        paths.append(path)
        for i in range(len(path) - 1):
            current_zone = path[i]
            next_zone = path[i + 1]
            connection = next_zone.connections[current_zone.zone_name]
            excluded_connections = {connection}
            alternative_path = self.find_shortest_path(
                excluded_connections=excluded_connections
            )
            if alternative_path and alternative_path not in paths:
                paths.append(alternative_path)
        return paths

    def get_path_connections(self, path: list[Zone]) -> list[Connection]:
        """
        Retrieve all connections along a path in traversal order.

        Args:
            path: Ordered list of zones along the route.

        Returns:
            Ordered list of connections between consecutive zones.
        """
        connections: list[Connection] = []
        for i in range(len(path) - 1):
            current_zone = path[i]
            next_zone = path[i + 1]
            connections.append(current_zone.connections[next_zone.zone_name])
        return connections

    def calculate_path_congestion(
        self,
        path: list[Zone],
        connection_load: dict[Connection, int],
    ) -> int:
        """
        Estimate the maximum connection delay along a path.

        Calculate the estimated delay for each connection using
            its assigned drone count and maximum capacity.

        Args:
            path: Ordered list of zones along the route.
        connection_load: Number of drones assigned to each
            connection across all paths.

        Returns:
            Maximum estimated connection delay in turns.
        """
        max_delay: int = 0
        for connection in self.get_path_connections(path):
            delay = connection_load[connection] // connection.max_link_capacity
            max_delay = max(delay, max_delay)
        return max_delay
