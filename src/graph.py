from src.models import Zone, Connection


class Graph:
    def __init__(self) -> None:
        self.zones: dict[str, Zone] = {}
        self.start_hub: Zone | None = None
        self.end_hub: Zone | None = None

    def add_zone(self, zone: Zone) -> None:
        """
        Add a zone to the graph and register its hub role.

        Args:
            zone: Zone object to add to the graph.

        Raises:
            ValueError: If the zone name already exists or a start
                or end hub has already been defined for that role.
        """
        if zone.zone_name in self.zones:
            raise ValueError(
                f"Zone with name '{zone.zone_name}' already exists."
            )
        if zone.hub_type == "start_hub" and self.start_hub is not None:
            raise ValueError(
                "Start_hub already exists, duplicates are not allowed."
            )

        if zone.hub_type == "end_hub" and self.end_hub is not None:
            raise ValueError(
                "End_hub already exists, duplicates are not allowed."
            )
        self.zones[zone.zone_name] = zone
        if zone.hub_type == "start_hub":
            self.start_hub = zone
        elif zone.hub_type == "end_hub":
            self.end_hub = zone

    def add_connection(
        self, zone_a_name: str, zone_b_name: str, max_link_capacity: int = 1
    ) -> None:
        """
        Add a bidirectional connection between two existing zones.

        Store the same connection object in both endpoint zones.

        Args:
            zone_a_name: Name of the first endpoint.
            zone_b_name: Name of the second endpoint.
            max_link_capacity: Maximum simultaneous connection usage.

        Raises:
            ValueError: If either zone does not exist, the connection
            already exists, or the capacity is less than one.
        """
        if zone_a_name not in self.zones or zone_b_name not in self.zones:
            raise ValueError("Both zones must exist in the graph.")
        zone_a = self.zones[zone_a_name]
        zone_b = self.zones[zone_b_name]
        if zone_b_name in zone_a.connections:
            raise ValueError(
                f"Connection between '{zone_a_name}' and "
                f"'{zone_b_name}' already exists."
            )
        if max_link_capacity < 1:
            raise ValueError("max_link_capacity must be at least 1.")
        connection = Connection(zone_a, zone_b, max_link_capacity)
        zone_a.connections[zone_b_name] = connection
        zone_b.connections[zone_a_name] = connection
