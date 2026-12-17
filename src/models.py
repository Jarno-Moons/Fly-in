class Zone:
    """
    Represent a zone in the drone navigation path.
    """

    def __init__(
        self,
        zone_name: str,
        zone_location: tuple[int, int],
        zone_type: str = "normal",
        zone_color: str | None = None,
        drone_max_occupancy: int = 1,
        hub_type: str = "hub",
    ) -> None:
        """
        Initialize a zone with its properties and simulation state.

        Args:
            zone_name: Unique name of the zone.
            zone_location: Integer coordinates of the zone.
            zone_type: Movement type of the zone.
            zone_color: Optional color used for visualization.
            drone_max_occupancy: Maximum number of drones allowed
                in the zone, except for start and end hubs.
            hub_type: Role of the zone as a regular, start or end hub.
        """
        self.zone_name = zone_name
        self.zone_location = zone_location
        self.zone_type = zone_type
        self.zone_color = zone_color
        self.drone_max_occupancy = drone_max_occupancy
        self.current_drone_occupancy: int = 0
        self.connections: dict[str, Connection] = {}
        self.hub_type = hub_type
        self.reserved_capacity: int = 0

    def has_capacity(self) -> bool:
        """
        Checks whether the zone can accept another drone.

        Blocked zones are inaccessible. Start and end hubs have
        unlimited capacity. Other zones account for both current
        occupancy and reserved capacity.

        Returns: True if the zone can accept another drone, otherwise False.
        """
        if self.zone_type == "blocked":
            return False

        if self.hub_type in ("start_hub", "end_hub"):
            return True

        return (
            self.current_drone_occupancy + self.reserved_capacity
            < self.drone_max_occupancy
        )


class Connection:
    """Represent a bidirectional connection between two zones."""

    def __init__(
        self, zone_a: Zone, zone_b: Zone, max_link_capacity: int = 1
    ) -> None:
        """
        Initialize a connection between two zones.

        Args:
            zone_a: First endpoint of the connection.
            zone_b: Second endpoint of the connection.
            max_link_capacity: Maximum number of drones allowed
            to use the connection simultaneously.
        """
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity
        self.current_drones = 0

    def get_destination(self, current_zone: Zone) -> Zone:
        """
        Return the opposite endpoint of the connection.

        Args:
            current_zone: Zone from which the drone is moving.

        Returns:
            The zone at the opposite endpoint.

        Raises:
            ValueError: If the current zone is not an endpoint
            of this connection.
        """
        if current_zone is self.zone_a:
            return self.zone_b
        elif current_zone is self.zone_b:
            return self.zone_a
        else:
            raise ValueError("Current zone is not part of this connection.")

    def has_capacity(self) -> bool:
        """
        Check whether the connection can accept another drone.

        Returns:
            True if the connection has available capacity,
            otherwise False.
        """
        return self.current_drones < self.max_link_capacity

    def enter(self) -> bool:
        """
        Occupy one available space on the connection.

        Increase the current drone count only if the connection
            has available capacity.

        Returns:
            True if the connection was successfully occupied,
                otherwise False.
        """
        if self.has_capacity():
            self.current_drones += 1
            return True
        else:
            return False

    def exit(self) -> None:
        """
        Release one occupied space on the connection.

        Decrease the current drone count by one.

        Raises:
            ValueError: If no drones are occupying the connection.
        """
        if self.current_drones > 0:
            self.current_drones -= 1
        else:
            raise ValueError("No drones to exit the connection.")
