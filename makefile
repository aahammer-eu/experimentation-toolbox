#################################################################################
# COMMANDS                                                                      #
#################################################################################

.PHONY: lint check_lint test conda_update eval_prompts vendor_gbstats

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

eval_prompts: ## Run LLM evals; failure reasons land in evals/results.json
	conda run -n experimentation npx promptfoo@latest eval \
		-c ./evals/promptfooconfig.yaml --env-file ./evals/.env -o ./evals/results.json || true
	conda run -n experimentation python evals/show_failures.py

vendor_gbstats: ## Re-vendor GrowthBook stats engine into vendor/gbstats (SHA=<sha> to upgrade)
	bash ./vendor/vendor_gbstats.sh $(SHA)
