"""
TicketRepository
工單資料儲存存取

Responsibilities:
- Persist upload/analysis progress to JSON
- Provide latest progress snapshot to services
- Centralize file handling for TicketService
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from core import load_config, log_error


class TicketRepository:
    """Persist ticket-processing metadata (e.g., upload progress) to disk."""

    def __init__(self, progress_file: Optional[str] = None):
        config = load_config()
        self.progress_path = Path(progress_file or config.get("UPLOAD_PROGRESS_FILE", "upload_progress.json"))
        self.progress_path.parent.mkdir(parents=True, exist_ok=True)

    def save_progress(self, message: str, current: int, total: int) -> Dict:
        """Persist the latest progress snapshot."""
        progress_data = {
            "message": message,
            "current": current,
            "total": total,
            "percentage": round((current / total * 100), 2) if total > 0 else 0,
            "timestamp": datetime.now().isoformat()
        }

        try:
            with self.progress_path.open("w", encoding="utf-8") as fp:
                json.dump(progress_data, fp, ensure_ascii=False, indent=2)
        except Exception as exc:  # pragma: no cover - I/O failure handling
            log_error(f"Failed to persist upload progress: {exc}")
        return progress_data

    def get_progress(self) -> Dict:
        """Return the last saved progress snapshot."""
        if not self.progress_path.exists():
            return {"progress": "", "percentage": 0}

        try:
            with self.progress_path.open("r", encoding="utf-8") as fp:
                data = json.load(fp)
        except Exception as exc:  # pragma: no cover - corrupted file scenario
            log_error(f"Failed to read progress file: {exc}")
            return {"progress": "", "percentage": 0}

        return {
            "progress": data.get("message", ""),
            "percentage": data.get("percentage", 0)
        }

    def clear_progress(self):
        """Remove the progress file (used in tests/cleanup)."""
        if self.progress_path.exists():
            try:
                self.progress_path.unlink()
            except Exception as exc:  # pragma: no cover - cleanup best-effort
                log_error(f"Failed to remove progress file: {exc}")
