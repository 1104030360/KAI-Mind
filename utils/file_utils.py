"""
File Utilities
文件处理工具

Provides cross-platform file operations:
- Open files with default application
- File path validation and security

Following Linus philosophy:
- Simple: One function, one purpose
- Cross-platform: Works on Windows, macOS, Linux
- Secure: Path validation and error handling
"""

import os
import platform
import subprocess
from typing import Optional


def open_file(file_path: str) -> dict:
    """
    Open a file with the default application (cross-platform)
    使用默认应用打开文件（跨平台）

    Args:
        file_path: Absolute path to the file

    Returns:
        dict: {
            "status": "success" | "error",
            "message": str,
            "platform": str
        }

    Raises:
        FileNotFoundError: If file doesn't exist
        OSError: If file cannot be opened

    Examples:
        >>> open_file("/path/to/document.xlsx")
        {"status": "success", "message": "File opened", "platform": "Windows"}

    Platform Support:
        - Windows: Uses os.startfile()
        - macOS: Uses 'open' command
        - Linux: Uses 'xdg-open' command
    """
    # Validate file exists
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    # Validate it's a file, not a directory
    if not os.path.isfile(file_path):
        raise OSError(f"Path is not a file: {file_path}")

    system = platform.system()

    try:
        if system == "Windows":
            # Windows: Use os.startfile
            os.startfile(file_path)
            return {
                "status": "success",
                "message": "檔案已開啟",
                "platform": "Windows"
            }

        elif system == "Darwin":
            # macOS: Use 'open' command
            subprocess.run(['open', file_path], check=True)
            return {
                "status": "success",
                "message": "檔案已開啟",
                "platform": "macOS"
            }

        elif system == "Linux":
            # Linux: Use 'xdg-open' command
            subprocess.run(['xdg-open', file_path], check=True)
            return {
                "status": "success",
                "message": "檔案已開啟",
                "platform": "Linux"
            }

        else:
            raise OSError(f"Unsupported platform: {system}")

    except subprocess.CalledProcessError as e:
        raise OSError(f"Failed to open file: {e}")
    except Exception as e:
        raise OSError(f"Failed to open file: {e}")


def validate_file_in_directory(file_path: str, allowed_dir: str) -> bool:
    """
    Validate that a file path is within an allowed directory
    验证文件路径是否在允许的目录内

    Args:
        file_path: Path to validate
        allowed_dir: Directory that file must be within

    Returns:
        bool: True if file is in allowed directory, False otherwise

    Example:
        >>> validate_file_in_directory(
        ...     "/app/data/file.xlsx",
        ...     "/app/data"
        ... )
        True
        >>> validate_file_in_directory(
        ...     "/app/data/../etc/passwd",
        ...     "/app/data"
        ... )
        False

    Security:
        Uses os.path.realpath() to resolve symbolic links and relative paths
        Prevents path traversal attacks like "../../../etc/passwd"
    """
    real_file = os.path.realpath(file_path)
    real_dir = os.path.realpath(allowed_dir)

    return real_file.startswith(real_dir)
