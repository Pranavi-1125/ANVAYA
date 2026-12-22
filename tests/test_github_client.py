import pytest

from src.integrations.github_client import GitHubClient, GitHubClientError


def test_repository_metadata_requires_repository():
    client = GitHubClient("", "")
    with pytest.raises(GitHubClientError):
        client.repository_metadata()
