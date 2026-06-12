#################################################################################
# COMMANDS                                                                      #
#################################################################################

.PHONY: lint check_lint test conda_update

lint: ## Run ruff linter and formatter
	conda run -n experimentation ruff check --fix .
	conda run -n experimentation ruff format .

lint_check: ## Check code formatting and linting without making changes
	conda run -n experimentation ruff check .
	conda run -n experimentation ruff format --diff --check .

test: ## Run all tests with pytest
	conda run -n experimentation python -m pytest

conda_update:
	conda env update --prune
