from src.models import Zone, Connection


def test_connection() -> None:

    roof1 = Zone("Roof1", (0, 0), "normal", "red", 1)
    roof2 = Zone("Roof2", (1, 0), "normal", "blue", 1)
    connection = Connection(roof1, roof2, 1)
    destination1 = connection.get_destination(roof1)
    assert destination1 is roof2, f"Expected {roof2}, but got {destination1}"
    destination2 = connection.get_destination(roof2)
    assert destination2 is roof1, f"Expected {roof1}, but got {destination2}"

    roof3 = Zone("Roof3", (2, 0), "normal", "green", 1)
    try:
        connection.get_destination(roof3)
    except ValueError as e:
        print("Caught expected exception:", e)
    else:
        assert False, (
            "Expected ValueError for a zone not part of the connection"
        )


def test_capacity() -> None:
    roof1 = Zone("Roof1", (0, 0), "normal", "red", 1)
    roof2 = Zone("Roof2", (1, 0), "normal", "blue", 1)
    connection = Connection(roof1, roof2, 2)

    assert connection.current_drones == 0, (
        "Expected current_drones to be 0 initially"
    )
    assert connection.has_capacity() is True, (
        "Expected connection to have capacity initially"
    )

    assert connection.enter() is True, (
        "Expected connection to allow first drone to enter"
    )
    assert connection.current_drones == 1, (
        "Expected current_drones to be 1 after one drone enters"
    )
    assert connection.has_capacity() is True, (
        "Expected connection to be True after one drone enters"
    )

    assert connection.enter() is True, (
        "Expected connection to allow second drone to enter"
    )
    assert connection.current_drones == 2, (
        "Expected current_drones to be 2 after two drones enter"
    )
    assert connection.has_capacity() is False, (
        "Expected connection to be False after two drones enter"
    )

    assert connection.enter() is False, (
        "Expected connection to not allow third drone to enter"
    )
    assert connection.current_drones == 2, (
        "Expected current_drones to remain 2 after third drone tries to enter"
    )
    assert connection.has_capacity() is False, (
        "Expected connection to be False after three drones enter"
    )

    connection.exit()
    assert connection.current_drones == 1, (
        "Expected current_drones to be 1 after one drone exits"
    )
    assert connection.has_capacity() is True, (
        "Expected connection to have capacity after one drone exits"
    )

    connection.exit()
    assert connection.current_drones == 0, (
        "Expected current_drones to be 0 after two drones exit"
    )
    assert connection.has_capacity() is True, (
        "Expected connection to have capacity after two drones exit"
    )

    try:
        connection.exit()
    except ValueError as e:
        print("Caught expected exception:", e)
    else:
        assert False, "Expected ValueError when trying to exit with no drones"


if __name__ == "__main__":
    test_capacity()
