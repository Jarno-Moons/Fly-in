from src.graph import Graph
from src.models import Zone, Connection
from math import ceil


class Pathfinder:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def find_shortest_path(
        self,
        excluded_zones: set[str] | None = None,
        excluded_connections: set[Connection] | None = None,
    ) -> list[Zone]:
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

    def find_multiple_paths(self) -> list[list[Zone]]:
        paths: list[list[Zone]] = []
        excluded_zones: set[str] = set()
        while True:
            path = self.find_shortest_path(excluded_zones)
            if not path:
                break
            paths.append(path)
            if len(path) == 2:
                break
            for zone in path[1:-1]:
                excluded_zones.add(zone.zone_name)
        return paths

    def calculate_path_cost(self, path: list[Zone]) -> int:
        total_cost: int = 0
        for zone in path[1:]:
            if zone.zone_type == "restricted":
                total_cost += 1
            total_cost += 1
        return total_cost

    def calculate_path_capacity(self, path: list[Zone]) -> int:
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

    def calculate_arrival_time(
        self, cost: int, capacity: int, assigned: int
    ) -> int:
        arrival_time = cost + ceil((assigned + 1) / capacity) - 1
        return arrival_time

    def distribute_drones(
        self, paths: list[list[Zone]], nb_drones: int
    ) -> list[int]:
        assigned_counts = [0] * len(paths)
        costs: list[int] = []
        capacities: list[int] = []
        for path in paths:
            costs.append(self.calculate_path_cost(path))
            capacities.append(self.calculate_path_capacity(path))
        if not paths:
            return []
        for _ in range(nb_drones):
            best_path_index: int | None = None
            earliest_arrival = float("inf")
            for i in range(len(paths)):
                arrival_time = self.calculate_arrival_time(
                    costs[i], capacities[i], assigned_counts[i]
                )
                if arrival_time < earliest_arrival:
                    earliest_arrival = arrival_time
                    best_path_index = i
            if best_path_index is not None:
                assigned_counts[best_path_index] += 1
        return assigned_counts

    def find_alternative_paths(self) -> list[list[Zone]]:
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
