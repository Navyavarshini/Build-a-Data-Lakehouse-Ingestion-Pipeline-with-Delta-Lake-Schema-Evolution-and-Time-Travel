from typing import Optional
from pydantic import BaseModel


class Actor(BaseModel):
    id: int
    login: str


class Repo(BaseModel):
    id: int
    name: str


class GitHubEvent(BaseModel):
    id: str
    type: str
    created_at: str
    actor: Actor
    repo: Repo

    # Phase 6 schema evolution
    device_fingerprint: Optional[str] = None