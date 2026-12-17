import pygame

from src.models import Connection, Zone
from src.simulation import Simulation
from src.drone import Drone


class Visualizer:
    """
    Provide an interactive graphical visualization of the simulation.

    Display zones, connections, drone positions and capacity
        information using Pygame. Support playback controls,
            manual turn progression, zooming and camera movement.
    """

    def __init__(
        self,
        simulation: Simulation,
    ) -> None:
        """
        Initialize the graphical interface and playback settings.

        Configure the display, map scaling, camera, font and
            simulation playback controls.

        Args:
            simulation: Simulation instance to visualize.
        """
        pygame.init()
        display_info = pygame.display.Info()
        self.simulation = simulation
        self.graph = simulation.graph
        self.width = int(display_info.current_w * 0.8)
        self.height = int(display_info.current_h * 0.8)
        self.padding = 80
        self.bounds = self.calculate_bounds()
        self.scale = self.calculate_scale()
        self.screen = pygame.display.set_mode(
            (self.width, self.height), pygame.RESIZABLE
        )
        self.running = True
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("dejavusans", 25)
        self.zoom: float = 1.0
        self.offset_x: int = 0
        self.offset_y: int = 0
        self.dragging: bool = False
        self.show_labels: bool = True
        self.paused: bool = True
        self.turn_interval: int = 500
        self.last_turn_time: int = 0
        pygame.display.set_caption("Fly-in")

    def run(self) -> None:
        """
        Run the graphical interface and handle user interactions.

        Process keyboard and mouse events, update the simulation
            and render the interface at a maximum of 60 frames per
                second.

        Release Pygame resources when the interface closes or
            an exception occurs.
        """
        try:
            while self.running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                    elif event.type == pygame.VIDEORESIZE:
                        self.width = event.w
                        self.height = event.h
                        self.scale = self.calculate_scale()
                    elif event.type == pygame.MOUSEWHEEL:
                        self.zoom = self.zoom + (event.y * 0.5)
                        self.zoom = min(self.zoom, 10.0)
                        self.zoom = max(self.zoom, 1.0)
                    elif (
                        event.type == pygame.MOUSEBUTTONDOWN
                        and event.button == 1
                    ):
                        self.dragging = True
                    elif (
                        event.type == pygame.MOUSEBUTTONUP
                        and event.button == 1
                    ):
                        self.dragging = False
                    elif event.type == pygame.MOUSEMOTION and self.dragging:
                        dx, dy = event.rel
                        self.offset_x += dx
                        self.offset_y += dy
                    elif (
                        event.type == pygame.KEYDOWN
                        and event.key == pygame.K_r
                    ):
                        self.zoom = 1.0
                        self.offset_x = 0
                        self.offset_y = 0
                    elif (
                        event.type == pygame.KEYDOWN
                        and event.key == pygame.K_l
                    ):
                        self.show_labels = not self.show_labels
                    elif (
                        event.type == pygame.KEYDOWN
                        and event.key == pygame.K_SPACE
                    ):
                        self.paused = not self.paused
                        self.last_turn_time = pygame.time.get_ticks()
                    elif (
                        event.type == pygame.KEYDOWN
                        and event.key == pygame.K_n
                        and self.paused
                        and not self.simulation.all_drones_arrived()
                    ):
                        self.simulation.step()
                    elif event.type == pygame.KEYDOWN and (
                        event.key
                        in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS)
                    ):
                        self.turn_interval = max(self.turn_interval - 100, 100)
                    elif event.type == pygame.KEYDOWN and (
                        event.key in (pygame.K_MINUS, pygame.K_KP_MINUS)
                    ):
                        self.turn_interval = min(
                            self.turn_interval + 100, 2000
                        )
                    elif (
                        event.type == pygame.KEYDOWN
                        and event.key == pygame.K_ESCAPE
                    ):
                        self.running = False
                    elif (
                        event.type == pygame.KEYDOWN
                        and event.key == pygame.K_p
                    ):
                        self.simulation.reset()
                        self.paused = True
                        self.last_turn_time = pygame.time.get_ticks()
                if not self.running:
                    break
                self.update_simulation()
                self.screen.fill((17, 23, 32))
                self.draw_connections()
                self.draw_zones()
                self.draw_drones()
                self.draw_controls()
                self.draw_information_panel()
                pygame.display.flip()
                self.clock.tick(60)
        finally:
            pygame.quit()

    def calculate_bounds(self) -> tuple[int, int, int, int]:
        """
        Calculate the coordinate boundaries of the graph.

        Returns:
            Tuple containing the minimum and maximum X coordinates
                followed by the minimum and maximum Y coordinates.
        """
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
        """
        Calculate the base scale required to fit the map.

        Consider the map dimensions, window dimensions and padding
            while preserving the map's aspect ratio.

        Returns:
            Scaling factor for converting map coordinates to pixels.
        """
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
        """
        Convert map coordinates into screen coordinates.

        Apply map centering, scaling, zoom and camera offsets.
        Invert the Y-axis to match the screen coordinate system.

        Args:
            coordinates: Original X and Y map coordinates.

        Returns:
            Tuple containing the converted screen coordinates.
        """
        effective_scale = self.scale * self.zoom
        x, y = coordinates
        min_x, max_x, min_y, max_y = self.bounds
        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2
        screen_x = (
            (x - center_x) * effective_scale + self.width / 2 + self.offset_x
        )
        screen_y = (
            self.height / 2 - (y - center_y) * effective_scale + self.offset_y
        )
        return int(screen_x), int(screen_y)

    def draw_zones(self) -> None:
        """
        Draw all graph zones on the screen.

        Use each zone's configured or default color and adjust
            its radius according to the current zoom level.

        Display zone names and occupancy when labels are enabled.
        """
        radius = int(20 * self.zoom)
        radius = min(radius, 50)
        radius = max(radius, 12)
        for zone in self.graph.zones.values():
            color = self.get_zone_color(zone)
            converted = self.map_to_screen(zone.zone_location)
            pygame.draw.circle(self.screen, color, converted, radius)
            if not self.show_labels:
                continue
            x, y = converted
            label_y = y + radius + 5
            self.draw_text(zone.zone_name, (x, label_y))
            capacity_text = self.get_capacity_text(zone)
            capacity_y = label_y + self.font.get_height() + 4
            self.draw_text(capacity_text, (x, capacity_y))

    def draw_connections(self) -> None:
        """
        Draw all unique connections between zones.

        Track already drawn connections to avoid rendering
            bidirectional connections twice.

        Display current connection occupancy and maximum capacity
            when labels are enabled.
        """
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
                start_x, start_y = start_pos
                end_x, end_y = end_pos
                middle_x = (start_x + end_x) // 2
                middle_y = (start_y + end_y) // 2
                capacity_text = (
                    f"{connection.current_drones} / "
                    f"{connection.max_link_capacity}"
                )
                if self.show_labels:
                    self.draw_text(
                        capacity_text,
                        (middle_x, (middle_y - 20)),
                        background=True,
                    )

    def get_zone_color(self, zone: Zone) -> pygame.Color:
        """
        Retrieve the display color of a zone.

        Fall back to the default zone color when no custom color
            is specified or the configured color is invalid.

        Args:
            zone: Zone whose display color is requested.

        Returns:
            Pygame color used to render the zone.
        """
        if zone.zone_color is None:
            return self.get_default_zone_color(zone)
        try:
            return pygame.Color(zone.zone_color)
        except ValueError:
            return self.get_default_zone_color(zone)

    def get_default_zone_color(self, zone: Zone) -> pygame.Color:
        """
        Determine the default display color of a zone.

        Select a color based on the zone's hub role or movement type.

        Args:
            zone: Zone whose default color is requested.

        Returns:
            Pygame color associated with the zone.
        """
        if zone.hub_type == "start_hub":
            return pygame.Color("green")
        if zone.hub_type == "end_hub":
            return pygame.Color("yellow")
        if zone.zone_type == "blocked":
            return pygame.Color("red")
        if zone.zone_type == "restricted":
            return pygame.Color("orange")
        if zone.zone_type == "priority":
            return pygame.Color("deepskyblue")
        return pygame.Color("gray")

    def draw_text(
        self,
        text: str,
        position: tuple[int, int],
        background: bool = False,
    ) -> None:
        """
        Render text at the specified screen position.

        Args:
            text: String to display.
            position: Screen coordinates of the text's top center.
            background: Whether to draw a background behind the text.
        """
        text_surface = self.font.render(text, True, (226, 232, 240))
        text_rect = text_surface.get_rect(midtop=position)
        if background:
            background_rect = text_rect.inflate(10, 4)
            pygame.draw.rect(
                self.screen, (38, 52, 68), background_rect, border_radius=5
            )
        self.screen.blit(text_surface, text_rect)

    def get_capacity_text(self, zone: Zone) -> str:
        """
        Format the current occupancy and capacity of a zone.

        Represent blocked zones with zero capacity and start
            and end hubs with unlimited capacity.

        Args:
            zone: Zone whose occupancy information is requested.

        Returns:
            Formatted occupancy and capacity string.
        """
        if zone.zone_type == "blocked":
            return "0 / 0"
        if zone.hub_type in ("start_hub", "end_hub"):
            return f"{zone.current_drone_occupancy} / ∞"
        return f"{zone.current_drone_occupancy} / {zone.drone_max_occupancy}"

    def get_drone_position(
        self,
        drone: Drone,
    ) -> tuple[int, int] | None:
        """
        Calculate the screen position of a drone.

        Place travelling drones at the midpoint of their current
            connection and other drones at their current zone.

        Args:
            drone: Drone whose screen position is requested.

        Returns:
            Screen coordinates of the drone, or None if no
                position is available.
        """
        current_zone = drone.get_current_zone()
        connection = drone.current_connection
        if connection is not None:
            start_pos = self.map_to_screen(connection.zone_a.zone_location)
            end_pos = self.map_to_screen(connection.zone_b.zone_location)
            start_x, start_y = start_pos
            end_x, end_y = end_pos
            middle_x = (start_x + end_x) // 2
            middle_y = (start_y + end_y) // 2
            return (middle_x, middle_y)
        if current_zone is None:
            return None
        return self.map_to_screen(current_zone.zone_location)

    def draw_drones(self) -> None:
        """
        Draw active drones and their identifiers.

        Skip drones that have reached their destination or
            do not have a valid screen position.
        """
        for drone in self.simulation.drones:
            if drone.has_arrived():
                continue
            position = self.get_drone_position(drone)
            if position is None:
                continue
            self.draw_drone_icon(position)
            x, y = position
            drone_id: str = f"D{drone.drone_id}"
            self.draw_text(drone_id, (x, (y - 40)))

    def draw_controls(self) -> None:
        """
        Draw the control panel at the bottom of the window.

        Display available keyboard shortcuts and mouse controls
            for interacting with the visualization.
        """
        color = (28, 37, 50)
        panel_height = 165
        panel_y = self.height - panel_height
        left_column = self.width // 4
        right_column = self.width * 3 // 4
        panel_rect = pygame.Rect(0, panel_y, self.width, panel_height)
        pygame.draw.rect(self.screen, color, panel_rect)
        self.draw_text("CONTROLS", (self.width // 2, panel_y + 10))
        self.draw_text("Space  -Play / Pause", (left_column, panel_y + 35))
        self.draw_text("N  -Next turn", (right_column, panel_y + 35))
        self.draw_text("+  -Increase speed", (left_column, panel_y + 60))
        self.draw_text("-  -Decrease speed", (right_column, panel_y + 60))
        self.draw_text("R  -Reset view", (left_column, panel_y + 85))
        self.draw_text("L  -Toggle labels", (right_column, panel_y + 85))
        self.draw_text("Scroll  -Zoom", (left_column, panel_y + 110))
        self.draw_text("Left click  -Drag", (right_column, panel_y + 110))
        self.draw_text("Esc - Exit", (left_column, panel_y + 135))
        self.draw_text("P  -Replay", (right_column, panel_y + 135))

    def draw_drone_icon(
        self,
        position: tuple[int, int],
    ) -> None:
        """
        Draw a scalable drone icon at a screen position.

        Render the drone's body, arms, propellers, cockpit and
            indicator light using Pygame drawing primitives.

        Args:
            position: Screen coordinates of the drone's center.
        """
        x, y = position
        icon_scale = max(0.6, min(self.zoom, 2.5))
        arm_length = int(12 * icon_scale)
        arm_color = (148, 163, 184)
        propeller_radius = int(6 * icon_scale)
        propeller_color = (56, 189, 248)
        body_width = int(12 * icon_scale)
        body_height = int(18 * icon_scale)
        body_x = x - body_width // 2
        body_y = y - body_height // 2
        body_color = (56, 189, 248)
        pygame.draw.line(
            self.screen,
            arm_color,
            (x - arm_length, y - arm_length),
            (x + arm_length, y + arm_length),
            max(1, int(3 * icon_scale)),
        )
        pygame.draw.line(
            self.screen,
            arm_color,
            (x + arm_length, y - arm_length),
            (x - arm_length, y + arm_length),
            max(1, int(3 * icon_scale)),
        )
        propeller_positions: list[tuple[int, int]] = [
            (x - arm_length, y - arm_length),
            (x + arm_length, y - arm_length),
            (x - arm_length, y + arm_length),
            (x + arm_length, y + arm_length),
        ]
        for propeller_position in propeller_positions:
            pygame.draw.circle(
                self.screen,
                propeller_color,
                propeller_position,
                propeller_radius,
                width=max(1, int(2 * icon_scale)),
            )
        body_rect = pygame.Rect(body_x, body_y, body_width, body_height)
        pygame.draw.rect(
            self.screen,
            body_color,
            body_rect,
            border_radius=int(4 * icon_scale),
        )
        pygame.draw.rect(
            self.screen,
            (15, 23, 42),
            body_rect,
            width=max(1, int(2 * icon_scale)),
            border_radius=int(4 * icon_scale),
        )
        cockpit_rect = pygame.Rect(
            x - int(4 * icon_scale),
            y - int(6 * icon_scale),
            int(8 * icon_scale),
            int(5 * icon_scale),
        )
        pygame.draw.rect(
            self.screen,
            (15, 23, 42),
            cockpit_rect,
            border_radius=max(1, int(2 * icon_scale)),
        )
        pygame.draw.circle(
            self.screen,
            (34, 197, 94),
            (x, y + int(5 * icon_scale)),
            int(2 * icon_scale),
        )

    def update_simulation(self) -> None:
        """
        Advance the simulation according to the playback interval.

        Skip updates when playback is paused or all drones have
            arrived. Process the next turn when sufficient time has
                elapsed since the previous update.

        Raises:
            RuntimeError: If the simulation detects a deadlock
                or an inconsistent movement state.
        """
        if self.paused:
            return
        if self.simulation.all_drones_arrived():
            return
        current_time = pygame.time.get_ticks()
        elapsed_time = current_time - self.last_turn_time
        if elapsed_time >= self.turn_interval:
            self.simulation.step()
            self.last_turn_time = current_time

    def draw_information_panel(self) -> None:
        """
        Draw the simulation information panel.

        Display the current turn, number of delivered drones,
            configured playback speed and simulation status.
        """
        color = (28, 37, 50)
        panel_height = 60
        rect = pygame.Rect(0, 0, self.width, panel_height)
        pygame.draw.rect(self.screen, color, rect)
        delivered_drones = 0
        for drone in self.simulation.drones:
            if drone.has_arrived():
                delivered_drones += 1
        playback_speed = 1000 / self.turn_interval
        current_turn = self.simulation.turn
        total_drones = self.simulation.config.nb_drones
        if self.simulation.all_drones_arrived():
            status = "Completed"
        elif self.paused:
            status = "Paused"
        else:
            status = "Playing"
        self.draw_text("Turn", (self.width // 8, 10))

        self.draw_text(str(current_turn), (self.width // 8, 30))
        self.draw_text("Delivered", (self.width * 3 // 8, 10))
        self.draw_text(
            f"{delivered_drones} / {total_drones}",
            (self.width * 3 // 8, 30),
        )
        self.draw_text("Speed", (self.width * 5 // 8, 10))
        self.draw_text(
            f"{playback_speed:.1f} turns/s",
            (self.width * 5 // 8, 30),
        )
        self.draw_text("Status", (self.width * 7 // 8, 10))
        self.draw_text(status, (self.width * 7 // 8, 30))
