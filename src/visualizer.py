import pygame

from src.graph import Graph
from src.models import Connection


class Visualizer:
    def __init__(
        self,
        graph: Graph,
        width: int = 1000,
        height: int = 700,
    ) -> None:
        pygame.init()
        self.graph = graph
        self.width = width
        self.height = height
        self.padding = 80
        self.bounds = self.calculate_bounds()
        self.scale = self.calculate_scale()
        self.screen = pygame.display.set_mode((width, height))
        self.running = True
        self.clock = pygame.time.Clock()
        pygame.display.set_caption("Fly-in")

    def run(self) -> None:
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
            self.screen.fill((17, 23, 32))
            self.draw_connections()
            self.draw_zones()
            pygame.display.flip()
            self.clock.tick(60)
        pygame.quit()

    def calculate_bounds(self) -> tuple[int, int, int, int]:
        x_coordinates: list[int] = []
        y_coordinates: list[int] = []
        zones = self.graph.zones.values()
        for zone in zones:
            x_coordinates.append(zone.zone_location[0])
            y_coordinates.append(zone.zone_location[1])
        min_x = min(x_coordinates)
        max_x = max(x_coordinates)
        min_y = min(y_coordinates)
        max_y = max(y_coordinates)
        return (min_x, max_x, min_y, max_y)

    def calculate_scale(self) -> float:
        min_x, max_x, min_y, max_y = self.calculate_bounds()
        map_width = max(max_x - min_x, 1)
        map_height = max(max_y - min_y, 1)
        available_width = self.width - 2 * self.padding
        available_height = self.height - 2 * self.padding
        scale_x = available_width / map_width
        scale_y = available_height / map_height
        return min(scale_x, scale_y)

    def map_to_screen(
        self,
        coordinates: tuple[int, int],
    ) -> tuple[int, int]:
        x, y = coordinates
        min_x, max_x, min_y, max_y = self.bounds
        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2
        screen_x = (x - center_x) * self.scale + self.width / 2
        screen_y = self.height / 2 - (y - center_y) * self.scale
        return int(screen_x), int(screen_y)

    def draw_zones(self) -> None:
        color = (56, 189, 248)
        radius = 20
        for zone in self.graph.zones.values():
            converted = self.map_to_screen(zone.zone_location)
            pygame.draw.circle(self.screen, color, converted, radius)

    def draw_connections(self) -> None:
        color = (100, 116, 139)
        drawn_connections: set[Connection] = set()
        for zone in self.graph.zones.values():
            for connection in zone.connections.values():
                if connection in drawn_connections:
                    continue
                drawn_connections.add(connection)
                start_pos = self.map_to_screen(connection.zone_a.zone_location)
                end_pos = self.map_to_screen(connection.zone_b.zone_location)
                pygame.draw.line(self.screen, color, start_pos, end_pos, 2)
