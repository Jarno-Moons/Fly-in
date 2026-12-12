class Zone:
    def __init__(
        self,
        zone_name: str,
        zone_location: tuple[int, int],
        zone_type: str = "normal",
        zone_color: str | None = None,
        drone_max_occupancy: int = 1,
        hub_type: str = "hub",
    ) -> None:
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
        Checks if the zone is not blocked and has capacity for more drones.

        Returns: True if the zone has capacity, False otherwise.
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
    def __init__(
        self, zone_a: Zone, zone_b: Zone, max_link_capacity: int = 1
    ) -> None:
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity
        self.current_drones = 0

    def get_destination(self, current_zone: Zone) -> Zone:
        """
        Returns the destination zone given the current zone.

        Args:
            current_zone (Zone): The current zone,
            from which the drone is moving.

        Returns: the destination zone given the current zone.

        Raises:
            ValueError:
                If the current zone is not part of this connection,
              raises a ValueError.
        """
        if current_zone is self.zone_a:
            return self.zone_b
        elif current_zone is self.zone_b:
            return self.zone_a
        else:
            raise ValueError("Current zone is not part of this connection.")

    def has_capacity(self) -> bool:
        """
        Checks if the connection has capacity for more drones.

        Returns: True if the connection has capacity, False otherwise.
        """
        return self.current_drones < self.max_link_capacity

    def enter(self) -> bool:
        """
        Increments the current drone count on the connection.

        Returns: True if the drone successfully entered the connection,
        False otherwise.
        """
        if self.has_capacity():
            self.current_drones += 1
            return True
        else:
            return False

    def exit(self) -> None:
        """
        Decrements the current drone count on the connection.

        Raises:
            ValueError: If there are no drones to exit the connection,
        """
        if self.current_drones > 0:
            self.current_drones -= 1
        else:
            raise ValueError("No drones to exit the connection.")
