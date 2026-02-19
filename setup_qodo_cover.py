import os
import requests
import base64

GITHUB_API_URL = "https://api.github.com"
WORKFLOW_PATH = ".github/workflows/qodo-cover.yml"
WORKFLOW_CONTENT = """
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
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: |
          cover-agent-full-repo \
            --project-language="python" \
            --project-root="." \
            --code-coverage-report-path="coverage.xml" \
            --test-command="pytest --cov=. --cov-report=xml" \
            --model="gpt-4o"
"""

def get_headers(token):
    return {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json"
    }

def list_orgs(token):
    url = f"{GITHUB_API_URL}/user/orgs"
    resp = requests.get(url, headers=get_headers(token))
    resp.raise_for_status()
    return [org['login'] for org in resp.json()]

def list_repos(token, org=None):
    if org:
        url = f"{GITHUB_API_URL}/orgs/{org}/repos"
    else:
        url = f"{GITHUB_API_URL}/user/repos?affiliation=owner"

    repos = []
    page = 1
    while True:
        resp = requests.get(f"{url}&page={page}&per_page=100", headers=get_headers(token))
        resp.raise_for_status()
        data = resp.json()
        if not data:
            break
        repos.extend([r['full_name'] for r in data])
        page += 1
    return repos

def setup_repo(token, repo_full_name):
    print(f"Setting up {repo_full_name}...")
    # 1. Check if it's a python repo (simple check for now)
    url = f"{GITHUB_API_URL}/repos/{repo_full_name}/contents"
    resp = requests.get(url, headers=get_headers(token))
    if resp.status_code != 200:
        print(f"  Skipping: could not list contents")
        return

    contents = [f['name'] for f in resp.json()]
    if not any(f.endswith('.py') or f == 'requirements.txt' or f == 'pyproject.toml' for f in contents):
        print(f"  Skipping: Not a Python project")
        return

    # 2. Add workflow file
    workflow_url = f"{GITHUB_API_URL}/repos/{repo_full_name}/contents/{WORKFLOW_PATH}"

    # Check if exists
    resp = requests.get(workflow_url, headers=get_headers(token))
    sha = None
    if resp.status_code == 200:
        print(f"  Workflow already exists, updating...")
        sha = resp.json()['sha']

    encoded_content = base64.b64encode(WORKFLOW_CONTENT.encode()).decode()

    data = {
        "message": "Add Qodo Cover Agent workflow",
        "content": encoded_content,
        "branch": "main" # Or create a new branch and PR
    }
    if sha:
        data["sha"] = sha

    resp = requests.put(workflow_url, headers=get_headers(token), json=data)
    if resp.status_code in [200, 201]:
        print(f"  Successfully set up {repo_full_name}")
    else:
        print(f"  Failed to set up {repo_full_name}: {resp.status_code} {resp.text}")

if __name__ == "__main__":
    import sys
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        print("Please set GITHUB_TOKEN environment variable")
        sys.exit(1)

    orgs = list_orgs(token)
    all_repos = list_repos(token) # User's own repos
    for org in orgs:
        all_repos.extend(list_repos(token, org))

    print(f"Found {len(all_repos)} repositories across all organizations")
    for repo in all_repos:
        setup_repo(token, repo)
