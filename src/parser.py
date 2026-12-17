from src.graph import Graph
from src.simulation import SimulationConfig
from src.models import Zone


class Parser:
    """Parse map files into a graph and simulation configuration."""

    def __init__(self, graph: Graph, config: SimulationConfig) -> None:
        """
        Initialize the parser with existing simulation objects.

        Args:
            graph: Graph to populate with zones and connections.
            config: Configuration in which to store the drone count.
        """
        self.graph = graph
        self.config = config

    def parse(self, file_path: str) -> None:
        """
        Read a map file and populate the graph and configuration.

        Process each instruction, validate its format and dispatch
            it to the appropriate parsing method.

        Args:
            file_path: Path to the input map file.

        Raises:
            OSError: If the input file cannot be opened or read.
            ValueError: If the map contains invalid instructions,
                invalid data or missing mandatory definitions.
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
        Validate and store the number of drones.

        Args:
            data: String containing the requested drone count.
                line_number: Line number used in error messages.

        Raises:
            ValueError: If the drone count is already set,
                is not an integer, or is not positive.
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
        Parse, validate and register a zone definition.

        Args:
            instruction: Hub role defined by the map instruction.
            data: Zone name, coordinates and optional metadata.
            line_number: Line number used in error messages.

        Raises:
            ValueError: If the zone definition, coordinates or
                metadata are invalid, or the graph rejects the zone.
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
        Parse, validate and register a connection definition.

        Args:
            data: Endpoint names and optional connection metadata.
            line_number: Line number used in error messages.

        Raises:
            ValueError: If the connection format, metadata or
                capacity is invalid, or the graph rejects the connection.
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
        Convert optional metadata into a dictionary of keys and values.

        Args:
            metadata: List of metadata tokens enclosed in brackets.
            line_number: Line number used in error messages.

        Returns:
            Dictionary containing the parsed metadata.

        Raises:
            ValueError: If brackets are missing, entries are malformed,
                or duplicate keys are present.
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
        Convert a string into a strictly positive integer.

        Args:
            value: String to convert into an integer.
            field_name: Name of the field being validated.
            line_number: Line number used in error messages.

        Returns:
            The validated positive integer.

        Raises:
            ValueError: If the value is not an integer or is
                less than or equal to zero.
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
