"""
File Download Data Class
文件下载数据类

Provides a clean abstraction for file downloads,
separating file metadata from HTTP response handling.

Following Linus philosophy:
- Simple: Just a data container
- Clear: Explicit file information
- Decoupled: Service returns data, Blueprint handles HTTP
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class FileDownload:
    """
    File download information container

    Attributes:
        path: Absolute path to the file
        filename: Download filename (what user sees)
        mimetype: Optional MIME type (auto-detected if None)
        as_attachment: Whether to force download vs display
    """
    path: str
    filename: str
    mimetype: Optional[str] = None
    as_attachment: bool = True

    def __post_init__(self):
        """Validate file download information"""
        if not self.path:
            raise ValueError("File path cannot be empty")
        if not self.filename:
            raise ValueError("Filename cannot be empty")
