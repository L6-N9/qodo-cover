import unittest
from unittest.mock import MagicMock, patch
from cover_agent.github_setup import setup_repo
from github import GithubException

class TestGithubSetup(unittest.TestCase):
    def test_setup_repo_new_file(self):
        mock_repo = MagicMock()
        mock_repo.full_name = "user/repo"
        mock_repo.archived = False
        mock_repo.get_languages.return_value = {"Python": 100}
        mock_repo.language = "Python"
        mock_repo.default_branch = "main"

        # Simulate 404 for existing workflow
        mock_repo.get_contents.side_effect = GithubException(404, {"message": "Not Found"}, {})

        args = MagicMock()
        args.secret_name = "OPENAI_API_KEY"
        args.test_command = "pytest"
        args.model = "gpt-4o"
        args.language = "Python"
        args.coverage_path = "coverage.xml"

        setup_repo(mock_repo, args)

        mock_repo.create_file.assert_called_once()
        kwargs = mock_repo.create_file.call_args[1]
        self.assertEqual(kwargs['path'], ".github/workflows/qodo-cover.yml")
        self.assertIn("pytest", kwargs['content'])
        self.assertIn("python", kwargs['content'])

    def test_setup_repo_skip_archived(self):
        mock_repo = MagicMock()
        mock_repo.full_name = "user/archived-repo"
        mock_repo.archived = True

        args = MagicMock()
        setup_repo(mock_repo, args)

        mock_repo.get_languages.assert_not_called()

    def test_setup_repo_skip_non_python(self):
        mock_repo = MagicMock()
        mock_repo.full_name = "user/go-repo"
        mock_repo.archived = False
        mock_repo.get_languages.return_value = {"Go": 100}
        mock_repo.language = "Go"

        args = MagicMock()
        args.language = "Python"
        setup_repo(mock_repo, args)

        mock_repo.get_contents.assert_not_called()

if __name__ == '__main__':
    unittest.main()
