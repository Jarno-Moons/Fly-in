from src.models import Zone
from src.models import Connection


class Drone:
    def __init__(self, drone_id: int, path: list[Zone]) -> None:
        self.drone_id = drone_id
        self.path = path
        self.path_index: int = 0
        self.current_connection: Connection | None = None

    def get_current_zone(self) -> Zone | None:
        if self.is_in_transit():
            return None
        return self.path[self.path_index]

    def has_arrived(self) -> bool:
        return self.path_index == len(self.path) - 1

    def get_next_zone(self) -> Zone | None:
        if self.has_arrived():
            return None
        return self.path[self.path_index + 1]

    def advance(self) -> None:
        if self.has_arrived() or self.is_in_transit():
            return
        self.path_index += 1

    def is_in_transit(self) -> bool:
        return self.current_connection is not None

    def start_transit(self, connection: Connection) -> None:
        if self.has_arrived() or self.is_in_transit():
            return
        self.current_connection = connection

    def finish_transit(self) -> None:
        if not self.is_in_transit():
            return
        self.current_connection = None
        self.advance()
