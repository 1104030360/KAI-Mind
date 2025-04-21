"""
Validation Utilities
驗證工具函數

Handles:
- File validation
- Input validation
- Format validation

Following Linus philosophy:
- Simple: Clear validation logic
- Reusable: Common validation functions
"""

from typing import Set, Optional


def is_allowed_file(filename: str, allowed_extensions: Optional[Set[str]] = None) -> bool:
    """
    Check if file has allowed extension

    Args:
        filename: File name to check
        allowed_extensions: Set of allowed extensions (default: {'xlsx'})

    Returns:
        bool: True if file extension is allowed

    Examples:
        >>> is_allowed_file('data.xlsx')
        True
        >>> is_allowed_file('data.csv')
        False
        >>> is_allowed_file('data.csv', {'csv', 'xlsx'})
        True
    """
    if not filename:  # Handle None or empty string
        return False

    if allowed_extensions is None:
        allowed_extensions = {'xlsx'}

    if '.' not in filename:
        return False

    ext = filename.rsplit('.', 1)[1].lower()
    return ext in allowed_extensions


def validate_weight_sum(weights: dict, tolerance: float = 0.0001):
    """
    Validate that weight values sum to 1.0

    Args:
        weights: Dictionary of weight values
        tolerance: Acceptable deviation from 1.0

    Raises:
        ValueError: If weights are invalid
        KeyError: If required keys are missing

    Examples:
        >>> validate_weight_sum({'a': 0.6, 'b': 0.4})
        # No error
        >>> validate_weight_sum({'a': 0.5, 'b': 0.6})
        Traceback (most recent call last):
        ValueError: Weight sum must equal 1.0
    """
    if not isinstance(weights, dict):
        raise ValueError("Weights must be a dictionary")

    # Check for negative weights
    if any(v < 0 for v in weights.values()):
        raise ValueError("Weights cannot be negative")

    # Check weight sum
    total = sum(weights.values())
    if abs(total - 1.0) > tolerance:
        raise ValueError(f"Weight sum must equal 1.0 (got {total:.4f})")


def validate_non_empty(value: any, field_name: str = "field") -> str:
    """
    Validate that a value is not empty

    Args:
        value: Value to check
        field_name: Name of field for error message

    Returns:
        str: The value if valid

    Raises:
        ValueError: If value is None or empty string
    """
    if value is None or (isinstance(value, str) and value.strip() == ''):
        raise ValueError(f"{field_name} 不能為空")
    return value


def validate_file_size(file_size: int, max_size_mb: int = 10) -> bool:
    """
    Validate file size is within limit

    Args:
        file_size: File size in bytes
        max_size_mb: Maximum allowed size in MB

    Returns:
        bool: True if within limit
    """
    max_size_bytes = max_size_mb * 1024 * 1024
    return file_size <= max_size_bytes


def parse_upload_parameters(request_form) -> dict:
    """
    Parse upload request parameters

    Args:
        request_form: Flask request.form object

    Returns:
        dict: {
            'weights': dict or None,
            'resolution_priority': list,
            'summary_priority': list
        }

    Raises:
        ValueError: If parameter parsing fails
    """
    import json

    result = {
        'weights': None,
        'resolution_priority': [],
        'summary_priority': []
    }

    # Parse weights
    weights_raw = request_form.get('weights')
    if weights_raw:
        try:
            result['weights'] = json.loads(weights_raw)
        except Exception as e:
            raise ValueError(f"權重解析失敗: {str(e)}")

    # Parse field priorities
    try:
        result['resolution_priority'] = json.loads(
            request_form.get('resolution_priority', '[]')
        )
        result['summary_priority'] = json.loads(
            request_form.get('summary_priority', '[]')
        )
    except Exception as e:
        raise ValueError(f"欄位順位解析失敗: {str(e)}")

    return result


def validate_session_title(title: str, max_length: int = 100):
    """
    Validate session title

    Args:
        title: Session title to validate
        max_length: Maximum allowed length (default: 100)

    Raises:
        ValueError: If title is invalid
        TypeError: If title is None

    Examples:
        >>> validate_session_title("Valid Title")
        # No error
        >>> validate_session_title("")
        Traceback (most recent call last):
        ValueError: Session title cannot be empty
        >>> validate_session_title("A" * 101)
        Traceback (most recent call last):
        ValueError: Session title cannot exceed 100 characters
        >>> validate_session_title("Invalid<>Title")
        Traceback (most recent call last):
        ValueError: Session title contains invalid characters: < >
    """
    # Check for None
    if title is None:
        raise TypeError("Session title cannot be None")

    # Check for empty or whitespace-only
    if not title or not title.strip():
        raise ValueError("Session title cannot be empty")

    # Check length
    if len(title) > max_length:
        raise ValueError(f"Session title cannot exceed {max_length} characters")

    # Check for invalid characters (file system unsafe characters)
    # Note: Only strict filesystem-unsafe chars, not ':', '@', '$', etc.
    invalid_chars = set('<>"/\\|?*')
    found_invalid = [c for c in title if c in invalid_chars]

    if found_invalid:
        invalid_str = ' '.join(found_invalid)
        raise ValueError(f"Session title contains invalid characters: {invalid_str}")
