from src.graph import Graph
from src.parser import Parser
from src.simulation import SimulationConfig
from pathlib import Path

from tempfile import TemporaryDirectory


def test_read_file() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    parsed.parse("src/tests/test_input.txt")


def test_parse_nb_drones() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    assert config.nb_drones == 0
    parsed.parse_nb_drones("5", 1)
    assert config.nb_drones == 5


def test_invalid_nb_drones() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    test_cases = [
        ("0", 1, "Number of drones must be positive"),
        ("-1", 2, "Number of drones must be positive"),
        ("abc", 3, "Invalid number of drones"),
        ("5.5", 4, "Invalid number of drones"),
        ("", 5, "Invalid number of drones"),
    ]
    for data, line_number, error_message in test_cases:
        try:
            parsed.parse_nb_drones(data, line_number)
        except ValueError as e:
            assert (
                str(e)
                == f"ERROR: Line({line_number}): {error_message}: {data}"
            )
        else:
            assert False, (
                f"Expected ValueError for invalid number of drones: {data}"
            )
        assert config.nb_drones == 0, (
            f"Number of drones should remain 0 after invalid input: {data}"
        )


def test_duplicate_nb_drones() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    parsed.parse_nb_drones("5", 1)
    try:
        assert config.nb_drones == 5
        parsed.parse_nb_drones("10", 2)
    except ValueError as e:
        assert str(e) == "ERROR: Line(2): Number of drones already set: 10"
    else:
        assert False, "Expected ValueError for duplicate number of drones"
    assert config.nb_drones == 5, (
        "Number of drones should remain 5 after duplicate input"
    )


def test_missing_nb_drones() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    with TemporaryDirectory() as directory:
        test_file_path = f"{directory}/test_missing_nb_drones.txt"
        with open(test_file_path, "w") as f:
            f.write("#start_hub: A\n")
        try:
            parsed.parse(test_file_path)
        except ValueError as e:
            assert str(e) == ("ERROR: Number of drones must be set.")
        else:
            assert False, "Expected ValueError for missing number of drones"
    assert config.nb_drones == 0
    assert len(graph.zones) == 0


def test_invalid_instruction_order() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    with TemporaryDirectory() as directory:
        test_file_path = f"{directory}/test_invalid_instruction_order.txt"
        with open(test_file_path, "w") as f:
            f.write("start_hub: A 0 0\n")
            f.write("nb_drones: 5\n")
        try:
            parsed.parse(test_file_path)
        except ValueError as e:
            assert (
                str(e)
                == "\nERROR: Line(1): Number of drones must be set before any other instructions."
            )
        else:
            assert False, "Expected ValueError for missing number of drones"
    assert config.nb_drones == 0
    assert len(graph.zones) == 0


def test_parse_zone() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    parsed.parse_zone(
        "hub",
        "roof_1 3 4 [color=red zone=restricted max_drones=2]",
        1,
    )
    assert "roof_1" in graph.zones
    zone = graph.zones["roof_1"]
    assert zone.zone_name == "roof_1"
    assert zone.zone_location == (3, 4)
    assert zone.zone_type == "restricted"
    assert zone.zone_color == "red"
    assert zone.drone_max_occupancy == 2
    assert zone.hub_type == "hub"
    assert zone.current_drone_occupancy == 0
    assert zone.connections == {}


def test_parse_zone_defaults() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    parsed.parse_zone("hub", "roof_2 5 6", 1)
    zone = graph.zones["roof_2"]
    assert "roof_2" in graph.zones
    assert zone.zone_name == "roof_2"
    assert zone.zone_location == (5, 6)
    assert zone.zone_type == "normal"
    assert zone.zone_color is None
    assert zone.drone_max_occupancy == 1
    assert zone.hub_type == "hub"
    assert zone.current_drone_occupancy == 0
    assert zone.connections == {}


def test_invalid_parse_zone() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    test_cases = [
        (
            "hub",
            "roof_1 3",
            "ERROR: Line(1): ['roof_1', '3'] must have zone_name and 2 coordinates.",
        ),
        (
            "hub",
            "roof_1 abc 4",
            "ERROR: Line(1): Both values must be integers.",
        ),
        (
            "hub",
            "roof-1 3 4",
            "ERROR: Line(1): No '-' allowed in zone names: roof-1.",
        ),
        (
            "hub",
            "roof_1 3 4 color=red]",
            "ERROR: Line(1): Invalid metadata: ['color=red]'] must start with '[' and end with ']'.",
        ),
        (
            "hub",
            "roof_1 3 4 [color=red",
            "ERROR: Line(1): Invalid metadata: ['[color=red'] must start with '[' and end with ']'.",
        ),
        (
            "hub",
            "roof_1 3 4 [color]",
            "ERROR: Line(1): Invalid metadata: ['color'] Expected key=value format.",
        ),
        (
            "hub",
            "roof_1 3 4 [color=]",
            "ERROR: Line(1): Invalid metadata: ['color', ''] Expected key=value format.",
        ),
        (
            "hub",
            "roof_1 3 4 [=red]",
            "ERROR: Line(1): Invalid metadata: ['', 'red'] Expected key=value format.",
        ),
        (
            "hub",
            "roof_1 3 4 [speed=5]",
            "ERROR: Line(1): Metadata key: speed not allowed.",
        ),
        (
            "hub",
            "roof_1 3 4 [color=red color=green]",
            "ERROR: Line(1): Duplicate metadata is not allowed.",
        ),
        (
            "hub",
            "roof_1 3 4 [zone=banana]",
            "ERROR: Line(1): Zonetype: banana not allowed.",
        ),
        (
            "hub",
            "roof_1 3 4 [max_drones=abc]",
            "ERROR: Line(1): max_drones must be a valid integer.",
        ),
        (
            "hub",
            "roof_1 3 4 [max_drones=0]",
            "ERROR: Line(1): max_drones must be positive.",
        ),
        (
            "hub",
            "roof_1 3 4 [max_drones=-2]",
            "ERROR: Line(1): max_drones must be positive.",
        ),
    ]
    for instruction, data, error in test_cases:
        try:
            parsed.parse_zone(instruction, data, 1)
        except ValueError as e:
            assert str(e) == error, f"\nExpected: {error}\nReceived: {str(e)}"
        else:
            assert False, f"Expected a ValueError for: {data}"
        assert graph.zones == {}


def test_duplicate_parse_zones() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    parsed.parse_zone("hub", "roof_1 3 4", 1)
    zone = graph.zones["roof_1"]
    try:
        parsed.parse_zone("hub", "roof_1 5 6", 2)
    except ValueError as e:
        assert (
            str(e) == "ERROR: Line(2): Zone with name 'roof_1' already exists."
        )
    else:
        assert False, "Expected a ValueError."
    assert len(graph.zones) == 1
    assert zone.zone_location == (3, 4)
    assert zone is graph.zones["roof_1"]


def test_missing_start_hub() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    with TemporaryDirectory() as directory:
        test_file_path = f"{directory}/test_missing_start_hub.txt"
        with open(test_file_path, "w") as f:
            f.write("nb_drones: 5\n")
            f.write("hub: roof_1 3 4\n")
            f.write("end_hub: goal 10 10")
        try:
            parsed.parse(test_file_path)
        except ValueError as e:
            assert str(e) == "ERROR: Start hub must be defined."
        else:
            assert False, "Expected ValueError for missing start_hub"
    assert graph.start_hub is None
    assert graph.end_hub is not None
    assert len(graph.zones) == 2
    assert config.nb_drones == 5


def test_missing_end_hub() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    with TemporaryDirectory() as directory:
        test_file_path = f"{directory}/test_missing_end_hub.txt"
        with open(test_file_path, "w") as f:
            f.write("nb_drones: 5\n")
            f.write("start_hub: start 0 0\n")
            f.write("hub: roof_1 3 4\n")
        try:
            parsed.parse(test_file_path)
        except ValueError as e:
            assert str(e) == "ERROR: End hub must be defined."
        else:
            assert False, "Expected ValueError for missing end_hub."
    assert graph.start_hub is not None
    assert graph.end_hub is None
    assert len(graph.zones) == 2
    assert config.nb_drones == 5


def test_parse_complete_map() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    with TemporaryDirectory() as directory:
        test_file_path = f"{directory}/test_map.txt"
        with open(test_file_path, "w") as f:
            f.write("# Test map\n\n")
            f.write("nb_drones: 5\n")
            f.write("start_hub: start 0 0 [color=green]\n")
            f.write("hub: roof_1 3 4 [zone=restricted max_drones=2]\n")
            f.write("end_hub: goal 10 10 [color=yellow]\n")
            f.write("connection: start-roof_1 [max_link_capacity=2]\n")
            f.write("connection: roof_1-goal\n")
        parsed.parse(test_file_path)
    assert config.nb_drones == 5
    assert len(graph.zones) == 3
    assert graph.start_hub is graph.zones["start"]
    assert graph.end_hub is graph.zones["goal"]
    assert graph.zones["start"].zone_color == "green"
    assert graph.zones["goal"].zone_color == "yellow"
    assert graph.zones["roof_1"].zone_type == "restricted"
    assert graph.zones["roof_1"].drone_max_occupancy == 2
    assert len(graph.zones["start"].connections) == 1
    assert len(graph.zones["goal"].connections) == 1
    assert len(graph.zones["roof_1"].connections) == 2
    start = graph.zones["start"]
    connection_a = start.connections["roof_1"]
    assert connection_a.max_link_capacity == 2
    roof_1 = graph.zones["roof_1"]
    connection_b = roof_1.connections["goal"]
    assert connection_b.max_link_capacity == 1


def test_parse_connection() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    parsed.parse_zone("hub", "roof_1 0 0", 1)
    parsed.parse_zone("hub", "roof_2 0 0", 1)
    parsed.parse_connection("roof_1-roof_2 [max_link_capacity=2]", 1)
    zone_a = graph.zones["roof_1"]
    zone_b = graph.zones["roof_2"]
    assert "roof_1" in zone_b.connections
    assert "roof_2" in zone_a.connections
    connection_a = zone_a.connections["roof_2"]
    connection_b = zone_b.connections["roof_1"]
    assert connection_a is connection_b
    assert connection_a.max_link_capacity == 2
    assert connection_a.current_drones == 0


def test_parse_connection_defaults() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    parsed.parse_zone("hub", "roof_1 0 0", 1)
    parsed.parse_zone("hub", "roof_2 0 0", 1)
    parsed.parse_connection("roof_1-roof_2", 1)
    zone_a = graph.zones["roof_1"]
    connection_a = zone_a.connections["roof_2"]
    assert connection_a.max_link_capacity == 1


def test_invalid_parse_connections() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    parsed.parse_zone("hub", "roof_1 0 0", 1)
    parsed.parse_zone("hub", "roof_2 0 0", 1)
    test_cases = [
        ("", "ERROR: Line(1): Connection between two zones must be defined."),
        (
            "roof_1",
            "ERROR: Line(1): Both zones must be defined for a valid connection.",
        ),
        (
            "roof_1-",
            "ERROR: Line(1): Both zones must be defined for a valid connection.",
        ),
        (
            "-roof_2",
            "ERROR: Line(1): Both zones must be defined for a valid connection.",
        ),
        (
            "roof_1-roof_2-roof_3",
            "ERROR: Line(1): Both zones must be defined for a valid connection.",
        ),
        (
            "roof_1--roof_2",
            "ERROR: Line(1): Both zones must be defined for a valid connection.",
        ),
        (
            "roof_1-roof_2 max_link_capacity=2]",
            (
                "ERROR: Line(1): Invalid metadata: ['max_link_capacity=2]'] "
                "must start with '[' and end with ']'."
            ),
        ),
        (
            "roof_1-roof_2 [max_link_capacity=2",
            (
                "ERROR: Line(1): Invalid metadata: ['[max_link_capacity=2'] "
                "must start with '[' and end with ']'."
            ),
        ),
        (
            "roof_1-roof_2 [max_link_capacity=2 max_link_capacity=3]",
            "ERROR: Line(1): Duplicate metadata is not allowed.",
        ),
        (
            "roof_1-roof_2 [max_link_capacity]",
            (
                "ERROR: Line(1): Invalid metadata: ['max_link_capacity'] "
                "Expected key=value format."
            ),
        ),
        (
            "roof_1-roof_2 [max_link_capacity=]",
            (
                "ERROR: Line(1): Invalid metadata: ['max_link_capacity', ''] "
                "Expected key=value format."
            ),
        ),
        (
            "roof_1-roof_2 [=2]",
            (
                "ERROR: Line(1): Invalid metadata: ['', '2'] "
                "Expected key=value format."
            ),
        ),
        (
            "roof_1-roof_2 [color=red]",
            (
                "ERROR: Line(1): "
                "Invalid metadata expected max_link_capacity=int format."
            ),
        ),
        (
            "roof_1-roof_2 [max_link_capacity=abc]",
            "ERROR: Line(1): max_link_capacity must be a valid integer.",
        ),
        (
            "roof_1-roof_2 [max_link_capacity=2.5]",
            "ERROR: Line(1): max_link_capacity must be a valid integer.",
        ),
        (
            "roof_1-roof_2 [max_link_capacity=0]",
            "ERROR: Line(1): max_link_capacity must be positive.",
        ),
        (
            "roof_1-roof_2 [max_link_capacity=-2]",
            "ERROR: Line(1): max_link_capacity must be positive.",
        ),
        (
            "roof_1-roof_3",
            "ERROR: Line(1): Both zones must exist in the graph.",
        ),
        (
            "roof_3-roof_2",
            "ERROR: Line(1): Both zones must exist in the graph.",
        ),
    ]
    for data, error in test_cases:
        try:
            parsed.parse_connection(data, 1)
        except ValueError as e:
            assert str(e) == error, f"Expected: {error} \ngot {e}."
        else:
            assert False, "Expected ValueError."
        assert graph.zones["roof_1"].connections == {}
        assert graph.zones["roof_2"].connections == {}


def test_duplicate_parse_connections() -> None:
    graph = Graph()
    config = SimulationConfig()
    parsed = Parser(graph, config)
    parsed.parse_zone("hub", "roof_1 0 0", 1)
    parsed.parse_zone("hub", "roof_2 0 0", 1)
    parsed.parse_connection("roof_1-roof_2 [max_link_capacity=2]", 1)
    zone_a = graph.zones["roof_1"]
    zone_b = graph.zones["roof_2"]
    connection_a = zone_a.connections["roof_2"]
    connection_b = zone_b.connections["roof_1"]
    test_cases = [
        (
            "roof_1-roof_2 [max_link_capacity=5]",
            (
                "ERROR: Line(2): Connection between 'roof_1' "
                "and 'roof_2' already exists."
            ),
        ),
        (
            "roof_2-roof_1",
            (
                "ERROR: Line(2): Connection between 'roof_2' "
                "and 'roof_1' already exists."
            ),
        ),
    ]
    for data, error in test_cases:
        try:
            parsed.parse_connection(data, 2)
        except ValueError as e:
            assert str(e) == error, f"Expected: {error} got {e}."
        else:
            assert False, "Expected ValueError."
        assert len(graph.zones["roof_1"].connections) == 1
        assert len(graph.zones["roof_2"].connections) == 1
        assert zone_a.connections["roof_2"] is connection_a
        assert zone_b.connections["roof_1"] is connection_b
        assert connection_a.max_link_capacity == 2


def test_provided_maps() -> None:
    map_files = list(Path("maps").rglob("*.txt"))
    assert len(map_files) > 0, "No map files found."
    for file_path in map_files:
        graph = Graph()
        config = SimulationConfig()
        parsed = Parser(graph, config)
        parsed.parse(str(file_path))
        assert len(graph.zones) >= 2
        assert config.nb_drones > 0
        assert graph.start_hub is not None
        assert graph.end_hub is not None
        print(f"Success: {file_path}")


if __name__ == "__main__":
    test_read_file()
    test_parse_nb_drones()
    test_invalid_nb_drones()
    test_duplicate_nb_drones()
    test_missing_nb_drones()
    test_invalid_instruction_order()
    test_parse_zone()
    test_parse_zone_defaults()
    test_invalid_parse_zone()
    test_duplicate_parse_zones()
    test_missing_start_hub()
    test_missing_end_hub()
    test_parse_complete_map()
    test_parse_connection()
    test_parse_connection_defaults()
    test_invalid_parse_connections()
    test_duplicate_parse_connections()
    test_provided_maps()
    print("All tests passed.")
