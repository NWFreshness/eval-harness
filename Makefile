.PHONY: check eval demo --final

# Lets `make eval -- --final` work: make sees --final as a goal, we pass it on as a flag.
FINAL := $(filter --final,$(MAKECMDGOALS))
INPUT ?= What is this project?

check:
	uv run ruff check .
	uv run ruff format --check .
	uv run pyright
	uv run pytest -q

# Dev split by default. Held-out split only: make eval -- --final
eval:
	uv run python -m evals.run $(FINAL)

# Try your own: make demo INPUT="some question"
demo: export DEMO_INPUT := $(value INPUT)
demo:
	@uv run python -m src.system "$$DEMO_INPUT"

--final:
	@:
