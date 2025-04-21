"""
GPT Prompt Management Utilities
GPT 提示詞管理工具

Functions:
- get_all_prompts: 取得所有提示詞
- save_prompt: 儲存提示詞
- delete_prompt: 刪除提示詞
- get_prompt_map: 取得提示詞映射
- save_prompt_map: 儲存提示詞映射
"""

import os
import json

# Configuration constants
GPT_DATA_DIR = "gpt_data"
PROMPT_FILE = os.path.join(GPT_DATA_DIR, "gpt_prompts.json")
MAP_FILE = os.path.join(GPT_DATA_DIR, "gpt_prompt_map.json")


def ensure_gpt_data_dir():
    """Ensure GPT data directory exists"""
    os.makedirs(GPT_DATA_DIR, exist_ok=True)


def read_json(path, default=None):
    """
    Read JSON file with default fallback

    Args:
        path: File path
        default: Default value if file not found

    Returns:
        Parsed JSON data or default value
    """
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    return default if default is not None else {}


def write_json(path, obj):
    """
    Write object to JSON file

    Args:
        path: File path
        obj: Object to write
    """
    ensure_gpt_data_dir()
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def get_all_prompts():
    """
    Get all GPT prompts as a flat list

    Returns:
        list: List of prompt dicts with 'name' and 'text' fields
              [{"name": "prompt1", "text": "..."}, ...]
    """
    all_data = read_json(PROMPT_FILE, {})

    # Convert flat key-value structure to list
    # Expected format: {"prompt_name": "prompt_text", ...}
    result = []
    for name, text in all_data.items():
        if isinstance(text, str):
            result.append({
                "name": name,
                "text": text
            })
        elif isinstance(text, list):
            # Legacy format: convert list to individual prompts
            for idx, prompt_text in enumerate(text):
                result.append({
                    "name": f"{name}_{idx}",
                    "text": prompt_text
                })
        elif isinstance(text, dict):
            # Nested dict format
            for sub_name, sub_text in text.items():
                result.append({
                    "name": f"{name}_{sub_name}",
                    "text": sub_text
                })

    return result


def save_prompt(prompt_name, prompt_text):
    """
    Save a new prompt with name and text

    Args:
        prompt_name: Prompt name (unique identifier)
        prompt_text: Prompt text to save

    Returns:
        tuple: (success: bool, message: str, all_prompts: list)
    """
    if not prompt_name or not prompt_text:
        return False, '❌ 缺少 prompt_name 或 prompt_text', None

    all_prompts = read_json(PROMPT_FILE, {})

    # Check if prompt name already exists
    if prompt_name in all_prompts:
        return False, f'⚠️ Prompt 名稱 "{prompt_name}" 已存在', None

    # Save as flat key-value structure
    all_prompts[prompt_name] = prompt_text
    write_json(PROMPT_FILE, all_prompts)

    return True, 'success', get_all_prompts()


def delete_prompt(prompt_name):
    """
    Delete a prompt by name

    Args:
        prompt_name: Prompt name to delete

    Returns:
        tuple: (success: bool, message: str, all_prompts: list)
    """
    all_prompts = read_json(PROMPT_FILE, {})

    if prompt_name not in all_prompts:
        return False, f'找不到 Prompt "{prompt_name}"', None

    # Delete the prompt
    del all_prompts[prompt_name]
    write_json(PROMPT_FILE, all_prompts)

    # Also remove from mapping if it's being used
    mapping = read_json(MAP_FILE, {})
    modified = False
    for key, value in list(mapping.items()):
        if isinstance(value, dict) and value.get('prompt') == prompt_name:
            del mapping[key]
            modified = True
        elif value == prompt_name:
            del mapping[key]
            modified = True

    if modified:
        write_json(MAP_FILE, mapping)

    return True, 'success', get_all_prompts()


def get_prompt_map():
    """
    Get prompt mapping configuration

    Returns:
        dict: Prompt mapping configuration
    """
    return read_json(MAP_FILE, {})


def save_prompt_map(mapping_data):
    """
    Save prompt mapping configuration

    Args:
        mapping_data: Mapping configuration to save

    Returns:
        tuple: (success: bool, message: str)
    """
    if not mapping_data:
        return False, 'Invalid mapping data'

    write_json(MAP_FILE, mapping_data)
    return True, 'success'


def get_prompt_for_use(use_type):
    """
    取得對應的 prompt

    Args:
        use_type: prompt 類型

    Returns:
        dict: {'prompt': str, 'model': str}
    """
    mapping = read_json(MAP_FILE, {})
    all_prompts = read_json(PROMPT_FILE, {})
    mapped_key = mapping.get(use_type, use_type)
    prompt_list = all_prompts.get(mapped_key, [])

    if isinstance(prompt_list, list):
        prompt_text = prompt_list[0] if prompt_list else ''
    else:
        prompt_text = prompt_list

    model = mapping.get(mapped_key, {}).get("model", "") if isinstance(mapping.get(mapped_key), dict) else ""

    return {'prompt': prompt_text, 'model': model}
