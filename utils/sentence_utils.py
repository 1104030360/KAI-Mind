"""
Sentence Database Utilities
句子資料庫管理工具

Functions:
- get_all_sentences: 取得所有句子
- save_sentence: 儲存新句子
- delete_sentence: 刪除句子
- edit_sentence: 編輯句子
"""

import os
import json

# Configuration constants
SENTENCE_DIR = os.path.join("data", "sentences")


def ensure_sentence_dir():
    """Ensure sentence directory exists"""
    os.makedirs(SENTENCE_DIR, exist_ok=True)


def ensure_default_files():
    """
    確保預設的句子檔案存在

    如果 data/sentences/*.json 不存在，則建立空檔案
    此函數在模組載入時自動執行
    """
    ensure_sentence_dir()

    categories = ['high_risk', 'escalate', 'multi_user']
    for category in categories:
        filepath = get_file_path(category)
        if not os.path.exists(filepath):
            # 建立空的句子列表（使用 {"text": "..."} 格式）
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump([], f, ensure_ascii=False, indent=2)


def get_file_path(tag):
    """
    Get file path for a specific tag

    Args:
        tag: Sentence tag (high_risk, escalate, multi_user)

    Returns:
        str: Full path to JSON file
    """
    return os.path.join(SENTENCE_DIR, f"{tag}.json")


def get_all_sentences(tag=None):
    """
    Get sentences from the sentence database.

    Args:
        tag: Optional tag name. Returns sentences for the tag when provided,
             otherwise returns all sentences grouped with their tags.

    Returns:
        list: List of sentence strings when tag specified,
              otherwise list of dicts with text and tag.
    """
    ensure_sentence_dir()

    if tag:
        if tag not in ["high_risk", "escalate", "multi_user"]:
            return []
        path = get_file_path(tag)
        if not os.path.exists(path):
            return []
        with open(path, encoding='utf-8') as f:
            sentences = json.load(f)
        return [entry.get("text", "") for entry in sentences if entry.get("text")]

    result = []
    for current_tag in ["high_risk", "escalate", "multi_user"]:
        path = get_file_path(current_tag)
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                sentences = json.load(f)
                for entry in sentences:
                    result.append({"text": entry["text"], "tag": current_tag})
    return result


def save_sentence(text, tag):
    """
    Save a new sentence to the database

    Args:
        text: Sentence text
        tag: Sentence tag (high_risk, escalate, multi_user)

    Returns:
        tuple: (success: bool, message: str, data: list)
    """
    ensure_sentence_dir()

    if tag not in ["high_risk", "escalate", "multi_user"]:
        return False, "invalid tag", None

    path = get_file_path(tag)
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    else:
        data = []

    # Check for duplicates
    if any(d['text'] == text for d in data):
        return False, "duplicate", None

    # Add new sentence
    data.append({"text": text})
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return True, "success", get_all_sentences()


def delete_sentence(text, tag):
    """
    Delete a sentence from the database

    Args:
        text: Sentence text to delete
        tag: Sentence tag (high_risk, escalate, multi_user)

    Returns:
        tuple: (success: bool, message: str, data: list)
    """
    if tag not in ["high_risk", "escalate", "multi_user"] or not text:
        return False, "invalid input", None

    path = get_file_path(tag)
    if not os.path.exists(path):
        return False, "not found", None

    with open(path, encoding='utf-8') as f:
        data = json.load(f)

    new_data = [d for d in data if d['text'] != text]
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(new_data, f, ensure_ascii=False, indent=2)

    return True, "success", get_all_sentences()


def edit_sentence(old_text, new_text, tag):
    """
    Edit a sentence in the database

    Args:
        old_text: Original sentence text
        new_text: New sentence text
        tag: Sentence tag (high_risk, escalate, multi_user)

    Returns:
        tuple: (success: bool, message: str, data: list)
    """
    if tag not in ["high_risk", "escalate", "multi_user"] or not old_text or not new_text:
        return False, "invalid input", None

    path = get_file_path(tag)
    if not os.path.exists(path):
        return False, "not found", None

    with open(path, encoding='utf-8') as f:
        data = json.load(f)

    updated = False
    for d in data:
        if d['text'] == old_text:
            d['text'] = new_text
            updated = True
            break

    if not updated:
        return False, "not found", None

    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return True, "success", get_all_sentences()


# ==================== Module Initialization ====================

# 模組載入時自動確保目錄和預設檔案存在
ensure_default_files()
