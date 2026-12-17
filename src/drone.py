from src.models import Zone
from src.models import Connection


class Drone:
    """Represent a drone moving along an assigned path."""

    def __init__(self, drone_id: int, path: list[Zone]) -> None:
        """
        Initialize a drone at the beginning of its assigned path.

        Args:
            drone_id: Unique identifier of the drone.
            path: Ordered list of zones from start to destination.
        """
        self.drone_id = drone_id
        self.path = path
        self.path_index: int = 0
        self.current_connection: Connection | None = None

    def get_current_zone(self) -> Zone | None:
        """
        Return the zone currently occupied by the drone.

        Returns:
            The current zone, or None if the drone is in transit.
        """
        if self.is_in_transit():
            return None
        return self.path[self.path_index]

    def has_arrived(self) -> bool:
        """
        Check whether the drone has reached its destination.

        Returns:
            True if the drone is at the final path index,
                otherwise False.
        """
        return self.path_index == len(self.path) - 1

    def get_next_zone(self) -> Zone | None:
        """
        Return the next zone along the assigned path.

        Returns:
            The next zone, or None if the drone has arrived.
        """
        if self.has_arrived():
            return None
        return self.path[self.path_index + 1]

    def advance(self) -> None:
        """
        Advance the drone to the next zone on its path.

        Do nothing if the drone has arrived or is in transit.
        """
        if self.has_arrived() or self.is_in_transit():
            return
        self.path_index += 1

    def is_in_transit(self) -> bool:
        """
        Check whether the drone is travelling along a connection.

        Returns:
            True if the drone is in transit, otherwise False.
        """
        return self.current_connection is not None

    def start_transit(self, connection: Connection) -> None:
        """
        Begin travelling along a connection.

        Do nothing if the drone has arrived or is already in transit.

        Args:
            connection: Connection used for the movement.
        """
        if self.has_arrived() or self.is_in_transit():
            return
        self.current_connection = connection

    def finish_transit(self) -> None:
        """
        Complete transit and advance to the destination zone.

        Do nothing if the drone is not currently in transit.
        """
        if not self.is_in_transit():
            return
        self.current_connection = None
        self.advance()
