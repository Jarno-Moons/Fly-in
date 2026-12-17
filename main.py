import sys

from src.graph import Graph
from src.parser import Parser
from src.simulation import Simulation, SimulationConfig


def main() -> None:
    """
    Run the Fly-in application in terminal or graphical mode.

    Validate command-line arguments, parse the input map and
        initialize the simulation. Run the simulation in the
            selected display mode.

    Report input and simulation errors to standard error
        and terminate with a nonzero exit status.

    Raises:
        SystemExit: If command-line arguments are invalid
            or an application error occurs.
    """
    if len(sys.argv) not in (2, 3):
        print("Usage: python3 main.py <map_file> [--gui]", file=sys.stderr)
        sys.exit(1)
    file_path = sys.argv[1]
    gui_mode: bool = False
    if len(sys.argv) == 3:
        if "--gui" != sys.argv[2]:
            print(f"ERROR: Unknown argument '{sys.argv[2]}'", file=sys.stderr)
            sys.exit(1)
        gui_mode = True
    try:
        graph = Graph()
        config = SimulationConfig()
        parsed = Parser(graph, config)
        parsed.parse(file_path)
        simulation = Simulation(graph, config)
        if gui_mode:
            from src.visualizer import Visualizer

            simulation.initialize_drones()
            visualizer = Visualizer(simulation)
            visualizer.run()
        else:
            simulation.run()
    except (ValueError, OSError, RuntimeError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
