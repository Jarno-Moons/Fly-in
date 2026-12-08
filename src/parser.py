from src.graph import Graph
from src.simulation import SimulationConfig
from src.models import Zone


class Parser:
    def __init__(self, graph: Graph, config: SimulationConfig) -> None:
        """
        Initialize the Parser with a Graph instance.
        """
        self.graph = graph
        self.config = config

    def parse(self, file_path: str) -> None:
        """
        Parse the input file and populate the graph with zones and connections.
        """
        with open(file_path, "r") as file:
            lines = file.readlines()
        zone_instructions = ("start_hub", "end_hub", "hub")
        for line_number, line in enumerate(lines, start=1):
            stripped_line = line.strip()
            if stripped_line == "" or stripped_line.startswith("#"):
                continue
            parts = stripped_line.split(":", 1)
            if len(parts) != 2:
                raise ValueError(
                    f"\nERROR: line({line_number}): Invalid line format: "
                    f"{stripped_line}"
                )
            instruction, data = parts
            instruction = instruction.strip()
            data = data.strip()
            if self.config.nb_drones == 0 and instruction != "nb_drones":
                raise ValueError(
                    f"\nERROR: Line({line_number}): Number of drones "
                    "must be set before any other instructions."
                )
            if instruction == "nb_drones":
                self.parse_nb_drones(data, line_number)
            elif instruction in zone_instructions:
                self.parse_zone(instruction, data, line_number)
            elif instruction == "connection":
                self.parse_connection(data, line_number)
            else:
                raise ValueError(
                    f"ERROR: line({line_number}): "
                    f"Unknown instruction '{instruction}': {stripped_line}"
                )
        if self.config.nb_drones == 0:
            raise ValueError("ERROR: Number of drones must be set.")
        if self.graph.start_hub is None:
            raise ValueError("ERROR: Start hub must be defined.")
        if self.graph.end_hub is None:
            raise ValueError("ERROR: End hub must be defined.")

    def parse_nb_drones(self, data: str, line_number: int) -> None:
        """
        Parse the number of drones from the data string.
        """
        if self.config.nb_drones != 0:
            raise ValueError(
                f"ERROR: Line({line_number}): "
                f"Number of drones already set: {data}"
            )
        try:
            nb_drones = int(data)
        except ValueError:
            raise ValueError(
                f"ERROR: Line({line_number}): Invalid number of drones: {data}"
            )
        if nb_drones <= 0:
            raise ValueError(
                f"ERROR: Line({line_number}): "
                f"Number of drones must be positive: {data}"
            )
        self.config.nb_drones = nb_drones

    def parse_zone(
        self, instruction: str, data: str, line_number: int
    ) -> None:
        """
        Parse a zone definition and add it to the graph.
        """
        data_parts = data.split()
        if len(data_parts) < 3:
            raise ValueError(
                f"ERROR: Line({line_number}): {data_parts} "
                "must have zone_name and 2 coordinates."
            )
        metadata_parts = self.parse_metadata(data_parts[3:], line_number)
        allowed_keys = ("color", "zone", "max_drones")
        allowed_zone_types = ("normal", "blocked", "restricted", "priority")
        zone_type = "normal"
        zone_color: str | None = None
        drone_max_capacity = 1
        for key, value in metadata_parts.items():
            if key not in allowed_keys:
                raise ValueError(
                    f"ERROR: Line({line_number}): Metadata key: "
                    f"{key} not allowed."
                )
            if key == "color":
                zone_color = value
            elif key == "zone":
                if value not in allowed_zone_types:
                    raise ValueError(
                        f"ERROR: Line({line_number}): "
                        f"Zonetype: {value} not allowed."
                    )
                zone_type = value
            elif key == "max_drones":
                drone_max_capacity = self.parse_positive_int(
                    value, key, line_number
                )
        zone_name = data_parts[0]
        if "-" in zone_name:
            raise ValueError(
                f"ERROR: Line({line_number}): "
                f"No '-' allowed in zone names: {zone_name}."
            )
        x_coord = data_parts[1]
        y_coord = data_parts[2]
        try:
            x = int(x_coord)
            y = int(y_coord)
        except ValueError:
            raise ValueError(
                f"ERROR: Line({line_number}): Both values must be integers."
            )
        zone = Zone(
            zone_name,
            (x, y),
            zone_type,
            zone_color,
            drone_max_capacity,
            instruction,
        )
        try:
            self.graph.add_zone(zone)
        except ValueError as e:
            raise ValueError(f"ERROR: Line({line_number}): {e}")

    def parse_connection(self, data: str, line_number: int) -> None:
        """
        Parse the connection between two zones.
        """
        data_parts = data.split()
        if len(data_parts) < 1:
            raise ValueError(
                f"ERROR: Line({line_number}): "
                "Connection between two zones must be defined."
            )
        connection = data_parts[0]
        zone_names = connection.split("-")
        if len(zone_names) != 2 or zone_names[0] == "" or zone_names[1] == "":
            raise ValueError(
                f"ERROR: Line({line_number}): "
                "Both zones must be defined for a valid connection."
            )
        zone_a_name, zone_b_name = zone_names
        metadata_parts = self.parse_metadata(data_parts[1:], line_number)
        max_link_capacity = 1
        if len(metadata_parts) > 1:
            raise ValueError(
                f"ERROR: Line({line_number}): Multiple metadata not allowed."
            )
        for key, value in metadata_parts.items():
            if key != "max_link_capacity":
                raise ValueError(
                    f"ERROR: Line({line_number}): "
                    "Invalid metadata expected max_link_capacity=int format."
                )
            max_link_capacity = self.parse_positive_int(
                value, key, line_number
            )
        try:
            self.graph.add_connection(
                zone_a_name, zone_b_name, max_link_capacity
            )
        except ValueError as e:
            raise ValueError(f"ERROR: Line({line_number}): {e}")

    def parse_metadata(
        self, metadata: list[str], line_number: int
    ) -> dict[str, str]:
        """
        Parse metadata into a dictionary of keys and values.
        """
        result: dict[str, str] = {}
        if len(metadata) == 0:
            return result
        if not metadata[0].startswith("[") or not metadata[-1].endswith("]"):
            raise ValueError(
                f"ERROR: Line({line_number}): "
                f"Invalid metadata: {metadata} "
                "must start with '[' and end with ']'."
            )
        metadata[0] = metadata[0][1:]
        metadata[-1] = metadata[-1][:-1]
        for string in metadata:
            parts = string.split("=", 1)
            if len(parts) < 2 or parts[0] == "" or parts[1] == "":
                raise ValueError(
                    f"ERROR: Line({line_number}): "
                    f"Invalid metadata: {parts} "
                    "Expected key=value format."
                )
            key, value = parts
            if key in result:
                raise ValueError(
                    f"ERROR: Line({line_number}): "
                    "Duplicate metadata is not allowed."
                )
            result[key] = value
        return result

    def parse_positive_int(
        self, value: str, field_name: str, line_number: int
    ) -> int:
        """
        Parse given str into valid integer.
        """
        try:
            n = int(value)
        except ValueError:
            raise ValueError(
                f"ERROR: Line({line_number}): "
                f"{field_name} must be a valid integer."
            )
        if n <= 0:
            raise ValueError(
                f"ERROR: Line({line_number}): {field_name} must be positive."
            )
        return n
