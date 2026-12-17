NAME	= fly-in

RED	= \033[0;31m
GREEN	= \033[0;32m
YELLOW	= \033[0;33m
RESET	= \033[0m


install:
	@printf "$(YELLOW)Installing $(NAME) dependencies...$(RESET)\n"
	uv sync
	@printf "$(GREEN)Dependencies successfully installed!$(RESET)\n"

run:
	@printf "$(YELLOW)Running $(NAME)...$(RESET)\n"
	@printf "uv run python main.py\n\n"
	@uv run python main.py $(ARGS)

debug:
	@printf "$(YELLOW)Running $(NAME) in debug mode...$(RESET)\n"
	@printf "uv run python -m pdb main.py\n\n"
	@uv run python -m pdb main.py $(ARGS)

clean:
	@printf "$(RED)Cleaning Python cache files...$(RESET)\n"
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .mypy_cache
	@printf "$(GREEN)Cache successfully cleaned!$(RESET)\n"

lint:
	@printf "$(YELLOW)Running flake8...$(RESET)\n"
	uv run flake8 . --exclude=src/tests,.venv
	@printf "$(YELLOW)Running mypy...$(RESET)\n"
	uv run mypy . --exclude 'src/tests/' \
	--warn-return-any \
	--warn-unused-ignores \
	--ignore-missing-imports \
	--disallow-untyped-defs \
	--check-untyped-defs
	@printf "$(GREEN)Lint checks passed!$(RESET)\n"

lint-strict:
	@printf "$(YELLOW)Running strict lint checks...$(RESET)\n"
	uv run flake8 . --exclude=src/tests,.venv
	uv run mypy .  --exclude 'src/tests/' --strict
	@printf "$(GREEN)Strict lint checks passed!$(RESET)\n"

.PHONY: install run debug clean lint lint-strict
