from pathlib import Path
from typing import Any

from git import Repo
from github import Github, GithubException


class GitHubClientError(RuntimeError):
    pass


class GitHubClient:
    def __init__(self, repository: str = "", token: str = ""):
        self.repository_name = repository
        self.token = token
        self._github = Github(token) if token else Github()

    def repository_metadata(self) -> dict[str, Any]:
        if not self.repository_name:
            raise GitHubClientError("ANVAYA_REPOSITORY is not configured")
        try:
            repository = self._github.get_repo(self.repository_name)
            return {
                "full_name": repository.full_name,
                "default_branch": repository.default_branch,
                "clone_url": repository.clone_url,
                "private": repository.private,
                "html_url": repository.html_url,
            }
        except GithubException as exc:
            raise GitHubClientError(f"GitHub API error: {exc.status} {exc.data}") from exc

    def inspect_or_clone(self, destination: str | Path) -> dict[str, Any]:
        destination = Path(destination).resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            repo = Repo(destination)
        else:
            metadata = self.repository_metadata()
            repo = Repo.clone_from(metadata["clone_url"], destination)
        return {
            "path": str(destination),
            "active_branch": repo.active_branch.name,
            "is_dirty": repo.is_dirty(untracked_files=True),
            "head_commit": repo.head.commit.hexsha,
        }

    def create_feature_branch(self, repo_path: str | Path, base_branch: str,
                              branch_name: str) -> str:
        repo = Repo(repo_path)
        if repo.is_dirty(untracked_files=True):
            raise GitHubClientError("Refusing to modify a repository with unrelated local changes")
        repo.git.fetch("origin")
        repo.git.checkout("-B", branch_name, f"origin/{base_branch}")
        return branch_name

    def commit_approved_changes(self, repo_path: str | Path, message: str,
                                approval: bool) -> str | None:
        if not approval:
            raise GitHubClientError("Code changes require explicit approval")
        repo = Repo(repo_path)
        if not repo.is_dirty(untracked_files=True):
            return None
        repo.git.add(A=True)
        commit = repo.index.commit(message)
        return commit.hexsha

    def create_pull_request(self, title: str, body: str, head: str, base: str = "") -> dict[str, Any]:
        if not self.repository_name:
            raise GitHubClientError("ANVAYA_REPOSITORY is not configured")
        try:
            repository = self._github.get_repo(self.repository_name)
            base = base or repository.default_branch
            pull = repository.create_pull(title=title, body=body, head=head, base=base)
            return {"number": pull.number, "html_url": pull.html_url}
        except GithubException as exc:
            raise GitHubClientError(f"GitHub API error: {exc.status} {exc.data}") from exc
