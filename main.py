import sys

from src.graph import Graph
from src.parser import Parser
from src.simulation import Simulation, SimulationConfig


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python3 main.py <map_file>", file=sys.stderr)
        sys.exit(1)
    file_path = sys.argv[1]
    try:
        graph = Graph()
        config = SimulationConfig()
        parsed = Parser(graph, config)
        parsed.parse(file_path)
        simulation = Simulation(graph, config)
        simulation.run()
    except (ValueError, OSError, RuntimeError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
