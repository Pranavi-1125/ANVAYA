import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    database_path: Path = Path("./data/anvaya.db")
    repository: str = ""
    github_token: str = ""
    sonar_host_url: str = "https://sonarcloud.io"
    sonar_token: str = ""
    sonar_project_key: str = ""
    execution_approval: bool = False
    max_workers: int = 4
    poll_interval_seconds: float = 300
    autonomous_duration_seconds: float = 21600
    omega_enabled: bool = False
    omega_endpoint: str = ""
    omega_api_key: str = ""
    omega_entry_id: str = ""
    tirion_enabled: bool = False
    tirion_executable: str = "tirion"
    agent_retries: int = 2

    @classmethod
    def load(cls) -> "Settings":
        load_dotenv()
        return cls(
            database_path=Path(os.getenv("ANVAYA_DB_PATH", "./data/anvaya.db")),
            repository=os.getenv("ANVAYA_REPOSITORY", ""),
            github_token=os.getenv("ANVAYA_GITHUB_TOKEN", ""),
            sonar_host_url=os.getenv("ANVAYA_SONAR_HOST_URL", "https://sonarcloud.io"),
            sonar_token=os.getenv("ANVAYA_SONAR_TOKEN", ""),
            sonar_project_key=os.getenv("ANVAYA_SONAR_PROJECT_KEY", ""),
            execution_approval=os.getenv("ANVAYA_EXECUTION_APPROVAL", "false").lower() == "true",
            max_workers=max(1, int(os.getenv("ANVAYA_MAX_WORKERS", "4"))),
            poll_interval_seconds=float(os.getenv("ANVAYA_POLL_INTERVAL_SECONDS", "300")),
            autonomous_duration_seconds=float(os.getenv("ANVAYA_AUTONOMOUS_DURATION_SECONDS", "21600")),
            omega_enabled=os.getenv("ANVAYA_OMEGA_ENABLED", "false").lower() == "true",
            omega_endpoint=os.getenv("ANVAYA_OMEGA_ENDPOINT", ""),
            omega_api_key=os.getenv("ANVAYA_OMEGA_API_KEY", ""),
            omega_entry_id=os.getenv("ANVAYA_OMEGA_ENTRY_ID", ""),
            tirion_enabled=os.getenv("ANVAYA_TIRION_ENABLED", "false").lower() == "true",
            tirion_executable=os.getenv("ANVAYA_TIRION_EXECUTABLE", "tirion"),
            agent_retries=max(0, int(os.getenv("ANVAYA_AGENT_RETRIES", "2"))),
        )
