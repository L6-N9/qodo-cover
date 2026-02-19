# GitHub Organization-wide Setup

The `cover-agent-setup` tool allows you to automatically set up the Qodo Cover Agent across all repositories in your GitHub organizations.

## How it works

The tool iterates through all repositories you have access to, identifies projects matching a target language (default: Python), and adds a GitHub Actions workflow (`.github/workflows/qodo-cover.yml`) to each repository.

The workflow is configured to run `cover-agent-full-repo` on every pull request to the main branch.

## Usage

### Prerequisites

1.  **GitHub Personal Access Token**: You need a PAT with `repo` and `workflow` scopes.
2.  **LLM API Key**: You need an API key for your chosen LLM (e.g., OpenAI). This key should be added as a secret in your GitHub Organization or individual repositories.

### Running the Setup

Install the package first:

```shell
pip install git+https://github.com/Codium-ai/cover-agent.git
```

Run the setup tool:

```shell
cover-agent-setup --token YOUR_GITHUB_TOKEN --model gpt-4o --secret-name OPENAI_API_KEY
```

### Options

-   `--token`: (Required) Your GitHub Personal Access Token.
-   `--org`: (Optional) Limit the setup to a specific organization.
-   `--language`: (Optional) Target language. Currently defaults to "Python".
-   `--model`: (Optional) The LLM model to be used in the workflows (default: `gpt-4o`).
-   `--secret-name`: (Optional) The name of the GitHub secret containing your LLM API key (default: `OPENAI_API_KEY`).
-   `--test-command`: (Optional) Override the default test command.
-   `--coverage-path`: (Optional) Override the default coverage report path.
-   `--dry-run`: (Optional) List the repositories that would be affected without making any changes.

## Secrets Management

To ensure the GitHub Action works across all repositories, it is recommended to add your LLM API key (e.g., `OPENAI_API_KEY`) as an **Organization Secret** in your GitHub organization settings. Make sure to grant the secret access to the desired repositories.
