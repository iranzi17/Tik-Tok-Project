from pathlib import Path
from typing import Protocol


class VideoProvider(Protocol):
    def acquire(self, request: dict) -> Path: ...


class ImportedVideo:
    """No network or payments. Accept only rights-reviewed moving local assets."""

    def acquire(self, request: dict) -> Path:
        path = Path(request["path"])
        if (
            request.get("rights_status") != "cleared"
            or not request.get("license")
            or not request.get("source_url")
        ):
            raise ValueError("Asset requires clearance, license and original source URL")
        if not path.is_file():
            raise FileNotFoundError(path)
        return path


class UnavailableProvider:
    def __init__(self, name: str):
        self.name = name

    def acquire(self, request: dict) -> Path:
        raise RuntimeError(
            f"{self.name}: live adapter not enabled; credentials, current API validation "
            "and explicit paid-generation authorization required"
        )
