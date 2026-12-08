from src.graph import Graph
from src.models import Zone


def test_add_zone() -> None:
    graph = Graph()
    zone1 = Zone(zone_name="Zone1", zone_location=(0, 0))
    assert len(graph.zones) == 0
    assert "Zone1" not in graph.zones
    graph.add_zone(zone1)
    assert "Zone1" in graph.zones
    assert graph.zones["Zone1"] is zone1
    assert len(graph.zones) == 1


def test_add_duplicate_zone() -> None:
    graph = Graph()
    zone1 = Zone(zone_name="Zone1", zone_location=(0, 0))
    zone2 = Zone(zone_name="Zone1", zone_location=(1, 1))
    graph.add_zone(zone1)
    try:
        graph.add_zone(zone2)
    except ValueError as e:
        assert str(e) == "Zone with name 'Zone1' already exists."
    else:
        assert False, "Incorrect accept for duplicate zone name"
    assert len(graph.zones) == 1
    assert graph.zones["Zone1"] is zone1


def test_add_connection() -> None:
    graph = Graph()
    zone1 = Zone(zone_name="Zone1", zone_location=(0, 0))
    zone2 = Zone(zone_name="Zone2", zone_location=(1, 1))
    graph.add_zone(zone1)
    graph.add_zone(zone2)
    assert len(zone1.connections) == 0
    assert len(zone2.connections) == 0
    graph.add_connection("Zone1", "Zone2", max_link_capacity=2)
    assert "Zone2" in zone1.connections
    assert len(zone1.connections) == 1
    assert len(zone2.connections) == 1
    assert "Zone1" in zone2.connections
    connection = zone1.connections["Zone2"]
    reference1 = zone2.connections["Zone1"]
    assert connection is reference1
    assert connection.zone_a is zone1
    assert connection.zone_b is zone2
    assert connection.max_link_capacity == 2
    assert connection.current_drones == 0


def test_duplicate_connection() -> None:
    graph = Graph()
    zone1 = Zone(zone_name="Zone1", zone_location=(0, 0))
    zone2 = Zone(zone_name="Zone2", zone_location=(1, 1))
    graph.add_zone(zone1)
    graph.add_zone(zone2)
    graph.add_connection("Zone1", "Zone2", max_link_capacity=2)
    original_connection = zone1.connections["Zone2"]
    try:
        graph.add_connection("Zone1", "Zone2", max_link_capacity=3)
    except ValueError as e:
        assert str(e) == (
            "Connection between 'Zone1' and 'Zone2' already exists."
        )
    else:
        assert False, "Incorrect accept for duplicate connection"
    assert len(zone1.connections) == 1
    assert len(zone2.connections) == 1
    assert original_connection is zone1.connections["Zone2"]
    connection = zone1.connections["Zone2"]
    reference1 = zone2.connections["Zone1"]
    assert connection is reference1
    assert connection.zone_a is zone1
    assert connection.zone_b is zone2
    assert connection.max_link_capacity == 2
    assert connection.current_drones == 0


def test_reverse_connection() -> None:
    graph = Graph()
    zone1 = Zone(zone_name="Zone1", zone_location=(0, 0))
    zone2 = Zone(zone_name="Zone2", zone_location=(1, 1))
    graph.add_zone(zone1)
    graph.add_zone(zone2)
    graph.add_connection("Zone1", "Zone2", max_link_capacity=2)
    original_connection = zone1.connections["Zone2"]
    try:
        graph.add_connection("Zone2", "Zone1", max_link_capacity=3)
    except ValueError as e:
        assert str(e) == (
            "Connection between 'Zone2' and 'Zone1' already exists."
        )
    else:
        assert False, "Incorrect accept for duplicate connection"
    assert len(zone1.connections) == 1
    assert len(zone2.connections) == 1
    assert original_connection is zone1.connections["Zone2"]
    connection = zone1.connections["Zone2"]
    reference1 = zone2.connections["Zone1"]
    assert connection is reference1
    assert connection.zone_a is zone1
    assert connection.zone_b is zone2
    assert connection.max_link_capacity == 2
    assert connection.current_drones == 0


def test_missing_zone_connection() -> None:
    graph = Graph()
    test_cases = [
        ("Zone1", "Zone2", 2),
        ("Zone2", "Zone1", 2),
        ("Zone3", "Zone4", 2),
    ]
    zone1 = Zone(zone_name="Zone1", zone_location=(0, 0))
    graph.add_zone(zone1)
    for zone_a_name, zone_b_name, max_link_capacity in test_cases:
        try:
            graph.add_connection(zone_a_name, zone_b_name, max_link_capacity)
        except ValueError as e:
            assert str(e) == "Both zones must exist in the graph."
        else:
            assert False, "Incorrect accept for missing zone connection"
        assert len(graph.zones) == 1
        assert len(zone1.connections) == 0


def test_invalid_max_link_capacity() -> None:
    graph = Graph()
    test_cases = [
        ("Zone1", "Zone2", 0),
        ("Zone1", "Zone2", -1),
        ("Zone1", "Zone2", -5),
    ]
    zone1 = Zone(zone_name="Zone1", zone_location=(0, 0))
    zone2 = Zone(zone_name="Zone2", zone_location=(1, 1))
    graph.add_zone(zone1)
    graph.add_zone(zone2)
    for zone_a_name, zone_b_name, max_link_capacity in test_cases:
        try:
            graph.add_connection(zone_a_name, zone_b_name, max_link_capacity)
        except ValueError as e:
            assert str(e) == "max_link_capacity must be at least 1."
        else:
            assert False, "Incorrect accept for invalid max_link_capacity"
        assert len(zone1.connections) == 0
        assert len(zone2.connections) == 0


def test_hub_references() -> None:
    graph = Graph()
    assert graph.start_hub is None
    assert graph.end_hub is None
    zone = Zone("regular_zone", (3, 4))
    graph.add_zone(zone)
    assert zone is graph.zones["regular_zone"]
    assert graph.start_hub is None
    assert graph.end_hub is None
    zone1 = Zone("start", (0, 0), hub_type="start_hub")
    graph.add_zone(zone1)
    assert graph.start_hub is zone1
    assert graph.end_hub is None
    zone2 = Zone("goal", (10, 10), hub_type="end_hub")
    graph.add_zone(zone2)
    assert zone2 is graph.end_hub
    assert graph.start_hub is zone1
    assert zone1 is graph.zones["start"]
    assert zone2 is graph.zones["goal"]
    assert len(graph.zones) == 3


def test_duplicate_hubs() -> None:
    graph = Graph()
    zone1 = Zone("start", (0, 0), hub_type="start_hub")
    zone2 = Zone("goal", (0, 0), hub_type="end_hub")
    zone3 = Zone("start2", (5, 5), hub_type="start_hub")
    graph.add_zone(zone1)
    graph.add_zone(zone2)
    try:
        graph.add_zone(zone3)
    except ValueError as e:
        assert (
            str(e) == "Start_hub already exists, duplicates are not allowed."
        )
    else:
        assert False, "Expected ValueError."
    assert len(graph.zones) == 2
    assert graph.start_hub is zone1
    assert graph.end_hub is zone2
    assert "start2" not in graph.zones
    zone4 = Zone("goal2", (15, 15), hub_type="end_hub")
    try:
        graph.add_zone(zone4)
    except ValueError as e:
        assert str(e) == "End_hub already exists, duplicates are not allowed."
    else:
        assert False, "Expected ValueError."
    assert len(graph.zones) == 2
    assert graph.start_hub is zone1
    assert graph.end_hub is zone2
    assert "goal2" not in graph.zones


if __name__ == "__main__":
    test_add_zone()
    test_add_duplicate_zone()
    test_add_connection()
    test_duplicate_connection()
    test_reverse_connection()
    test_missing_zone_connection()
    test_hub_references()
    test_duplicate_hubs()
    print("All tests passed.")
