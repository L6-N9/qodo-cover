import argparse
import sys
from github import Github, GithubException

WORKFLOW_TEMPLATE = """
name: Qodo Cover Agent
on:
  pull_request:
    branches: [main]

jobs:
  cover_agent:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
        with:
          fetch-depth: 0
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - name: Install Cover Agent
        run: pip install git+https://github.com/Codium-ai/cover-agent.git
      - name: Run Cover Agent
        env:
          {secret_name}: ${{{{ secrets.{secret_name} }}}}
        run: |
          cover-agent-full-repo \
            --project-language="{language}" \
            --project-root="." \
            --code-coverage-report-path="{coverage_path}" \
            --test-command="{test_command}" \
            --model="{model}"
"""

def setup_repo(repo, args):
    print(f"Checking {repo.full_name}...")

    if repo.archived:
        print(f"  Skipping {repo.full_name}: Repository is archived.")
        return

    # Check language
    languages = repo.get_languages()
    primary_language = repo.language

    # Currently cover-agent-full-repo mostly supports Python.
    # We will filter by language if provided, otherwise default to Python projects.
    target_language = args.language or "Python"

    if target_language not in languages and primary_language != target_language:
        print(f"  Skipping {repo.full_name}: Not a {target_language} project (Languages: {list(languages.keys())})")
        return

    workflow_path = ".github/workflows/qodo-cover.yml"

    # Defaults for different languages (can be expanded)
    test_command = args.test_command
    coverage_path = args.coverage_path

    if not test_command:
        if target_language == "Python":
            test_command = "pytest --cov=. --cov-report=xml"
            coverage_path = coverage_path or "coverage.xml"
        else:
            # Fallback/Default
            test_command = "make test"
            coverage_path = coverage_path or "coverage.xml"

    workflow_content = WORKFLOW_TEMPLATE.format(
        secret_name=args.secret_name,
        test_command=test_command,
        model=args.model,
        language=target_language.lower(),
        coverage_path=coverage_path
    )

    try:
        # Check if file exists
        contents = repo.get_contents(workflow_path, ref=repo.default_branch)
        if contents.decoded_content.decode() == workflow_content:
            print(f"  Workflow in {repo.full_name} is already up to date.")
            return

        print(f"  Updating workflow in {repo.full_name}...")
        repo.update_file(
            path=workflow_path,
            message="Update Qodo Cover Agent workflow",
            content=workflow_content,
            sha=contents.sha,
            branch=repo.default_branch
        )
    except GithubException as e:
        if e.status == 404:
            print(f"  Creating new workflow in {repo.full_name}...")
            repo.create_file(
                path=workflow_path,
                message="Add Qodo Cover Agent workflow",
                content=workflow_content,
                branch=repo.default_branch
            )
        else:
            raise

    print(f"  Successfully set up {repo.full_name}")

def main():
    parser = argparse.ArgumentParser(description="Setup Qodo Cover Agent across GitHub organizations")
    parser.add_argument("--token", required=True, help="GitHub Personal Access Token")
    parser.add_argument("--org", help="Limit to a specific organization")
    parser.add_argument("--language", default="Python", help="Target language (default: Python)")
    parser.add_argument("--model", default="gpt-4o", help="LLM model to use in the workflow")
    parser.add_argument("--secret-name", default="OPENAI_API_KEY", help="Name of the secret containing the LLM API key")
    parser.add_argument("--test-command", help="Command to run tests and generate coverage (optional, has defaults per language)")
    parser.add_argument("--coverage-path", help="Path to coverage report (optional, has defaults per language)")
    parser.add_argument("--dry-run", action="store_true", help="Only list repositories that would be affected")

    args = parser.parse_args()

    g = Github(args.token)

    try:
        user = g.get_user()
        print(f"Authenticated as: {user.login}")

        if args.org:
            print(f"Fetching repositories for organization: {args.org}...")
            org = g.get_organization(args.org)
            repos = org.get_repos()
        else:
            print("Fetching all repositories you have access to...")
            repos = user.get_repos()

        count = 0
        for repo in repos:
            try:
                if args.dry_run:
                    languages = repo.get_languages()
                    if args.language in languages and not repo.archived:
                        print(f"[Dry Run] Would setup: {repo.full_name}")
                else:
                    setup_repo(repo, args)
                    count += 1
            except Exception as e:
                print(f"Failed to process {repo.full_name}: {e}")

        if not args.dry_run:
            print(f"Done! Processed repositories.")

    except Exception as e:
        print(f"An error occurred: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
