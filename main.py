import sys

from src.graph import Graph
from src.parser import Parser
from src.simulation import Simulation, SimulationConfig


def main() -> None:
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
