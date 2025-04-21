"""
Ticket Service
工單處理服務

Handles:
- File validation
- Excel processing
- Ticket analysis
- Duplicate detection
- Risk scoring integration

Following Linus philosophy:
- Simple: Clear separation of concerns
- Practical: Use existing functions from Analysis.py during migration
- No breaking changes: Maintain same behavior
"""

import os
import json
import pandas as pd
import numpy as np
import asyncio
import time
import traceback
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from core import (
    ValidationError, log_info, log_error, log_exception, LogContext
)
from utils.data_utils import (
    safe_value, make_json_serializable, deduplicate_by_id_and_time,
    FIELD_MAPPING
)
# Phase 1-4: Removed COM dependencies (is_file_locked, save_and_close_excel, ensure_excel_opened)
# Now using ExcelClient + ManualSyncStrategy instead
from utils.config_utils import get_sync_target_path, read_sync_path
from repositories.ticket_repository import TicketRepository


# Column alias mapping: canonical name -> list of accepted aliases
COLUMN_ALIASES = {
    'record_id': ['Record ID', 'Incident number', 'ID', 'id', 'record_id', 'recordId'],  # KAI Mind + legacy support
    'component': ['Configuration item', 'Component', 'component', 'configurationItem', 'configuration_item'],
    'affected_entity': ['Role/Component', 'Role_Component', 'affected_entity', 'affectedEntity', 'role_component'],
    'opened': ['Opened', 'opened', 'Created', 'created_at', 'open_time']
}

# Required columns with descriptions
REQUIRED_COLUMNS = {
    'component': '設備配置項目',
    'affected_entity': '角色/元件',
    'opened': '開單時間'
}


def find_column_name(df_columns: list, canonical_name: str) -> Optional[str]:
    """Find the actual column name in dataframe that matches any alias."""
    aliases = COLUMN_ALIASES.get(canonical_name, [canonical_name])
    for alias in aliases:
        if alias in df_columns:
            return alias
    return None


def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column names to use canonical names."""
    rename_map = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in df.columns and alias != canonical:
                rename_map[alias] = canonical
                break
    if rename_map:
        df = df.rename(columns=rename_map)
    return df


class TicketService:
    """
    Ticket processing service

    Responsibilities:
    - Validate uploaded files
    - Process Excel files
    - Check for duplicates
    - Coordinate ticket analysis workflow
    - Integrate with RiskService for scoring
    """

    def __init__(
        self,
        ticket_repo: Optional[TicketRepository] = None,
        ai_utils=None,
        risk_service=None,
        excel_client=None,
        sync_strategy=None
    ):
        """
        Initialize TicketService

        Args:
            ticket_repo: TicketRepository instance
            ai_utils: AI utilities module (from gpt_utils)
            risk_service: RiskService instance
            excel_client: ExcelClient instance (Phase 1-4: OpenPyXL-only)
            sync_strategy: SyncStrategy instance (Phase 1-4: Manual-first)
        """
        self.ticket_repo = ticket_repo or TicketRepository()
        self.ai_utils = ai_utils

        # Initialize RiskService if not provided
        if risk_service is None:
            from services.risk_service import RiskService
            risk_service = RiskService()
        self.risk_service = risk_service

        # Phase 1-4: Initialize ExcelClient and SyncStrategy
        if excel_client is None:
            from utils.excel_client import get_excel_client
            excel_client = get_excel_client()
        self.excel_client = excel_client

        if sync_strategy is None:
            from utils.sync_strategy import get_sync_strategy
            sync_strategy = get_sync_strategy()
        self.sync_strategy = sync_strategy

        log_info(f"TicketService initialized: excel_client={type(excel_client).__name__}, "
                 f"sync_strategy={type(sync_strategy).__name__}")

    @property
    def progress_file(self) -> str:
        """Get progress file path (for backward compatibility with tests)"""
        return str(self.ticket_repo.progress_path)

    @progress_file.setter
    def progress_file(self, value: str):
        """Set progress file path (for backward compatibility with tests)"""
        from pathlib import Path
        self.ticket_repo.progress_path = Path(value)

    # ==================== File Validation ====================

    def validate_uploaded_file(self, file_path: str) -> Dict:
        """
        Validate uploaded Excel file

        Args:
            file_path: Path to uploaded file

        Returns:
            {
                "valid": True/False,
                "error": "error message" (if invalid)
            }

        Raises:
            ValidationError: If file validation fails
        """
        try:
            # Check file exists
            if not os.path.exists(file_path):
                raise ValidationError("FILE_NOT_FOUND", "檔案不存在")

            # Check file extension
            if not file_path.lower().endswith('.xlsx'):
                raise ValidationError("FILE_INVALID_FORMAT", "請上傳 .xlsx 檔案")

            # Check file size
            file_size = os.path.getsize(file_path)
            max_size = 10 * 1024 * 1024  # 10MB
            if file_size > max_size:
                raise ValidationError(
                    "FILE_TOO_LARGE",
                    f"檔案大小超過 {max_size / (1024*1024):.0f}MB",
                    details={"file_size": file_size, "max_size": max_size}
                )

            # Try to read Excel to validate structure
            try:
                df = pd.read_excel(file_path, nrows=1)
                if df.empty:
                    raise ValidationError("FILE_EMPTY", "檔案內容為空")

                log_info(
                    f"File validated: {file_path}, "
                    f"size: {file_size} bytes"
                )
                return {"valid": True}

            except ValidationError:
                # Re-raise ValidationError without wrapping
                raise
            except Exception as e:
                raise ValidationError(
                    "EXCEL_PROCESSING_ERROR",
                    f"無法讀取 Excel 檔案: {str(e)}"
                )

        except ValidationError:
            raise
        except Exception as e:
            log_exception(f"File validation error: {str(e)}")
            raise ValidationError("INTERNAL_SERVER_ERROR", f"檔案驗證失敗: {str(e)}")

    def preview_file(self, file, max_rows: int = 50) -> Dict:
        """
        Preview Excel file without processing

        Args:
            file: FileStorage object from Flask request
            max_rows: Maximum rows to return (default: 50)

        Returns:
            {
                "columns": ["col1", "col2", ...],
                "rows": [{...}, {...}, ...]
            }

        Raises:
            ValidationError: If file cannot be read
        """
        try:
            if not file:
                raise ValidationError("FILE_MISSING", "未提供檔案")

            df = pd.read_excel(file)
            columns = df.columns.tolist()
            rows = (
                df.head(max_rows)
                .fillna('')
                .astype(str)
                .to_dict(orient='records')
            )

            log_info(f"Preview Excel: {file.filename}, {len(rows)} rows")

            return {
                'columns': columns,
                'rows': rows
            }

        except ValidationError:
            raise
        except Exception as e:
            log_exception(f"Preview error: {str(e)}")
            raise ValidationError(
                "EXCEL_PROCESSING_ERROR",
                f"Excel 預覽失敗: {str(e)}"
            )

    # ==================== Duplicate Detection ====================

    def check_duplicate_tickets(self, ticket_ids: List[str]) -> float:
        """
        Check duplicate rate among ticket IDs

        Args:
            ticket_ids: List of ticket IDs

        Returns:
            Duplicate rate (0.0 to 1.0)

        Note: ≥0.80 is considered high duplicate rate
        """
        if not ticket_ids or len(ticket_ids) == 0:
            return 0.0

        unique_ids = set(ticket_ids)
        duplicate_rate = 1.0 - (len(unique_ids) / len(ticket_ids))

        log_info(
            f"Duplicate check: {len(ticket_ids)} total, "
            f"{len(unique_ids)} unique, "
            f"rate: {duplicate_rate:.2%}"
        )

        return duplicate_rate

    # ==================== Ticket Processing ====================

    def process_uploaded_file(
        self,
        file_path: str,
        weights: Optional[Dict] = None,
        resolution_priority: Optional[List[str]] = None,
        summary_priority: Optional[List[str]] = None
    ) -> Dict:
        """
        Process uploaded Excel file (complete workflow)

        Workflow:
        1. Validate file
        2. Read Excel (handle column priority)
        3. Check for duplicates
        4. Extract problem summaries (AI)
        5. Extract solutions (AI + actionability check)
        6. Calculate risk scores (RiskService)
        7. Save to database (TicketRepository)
        8. Return results

        Args:
            file_path: Path to Excel file
            weights: Weight configuration (optional)
            resolution_priority: Resolution column priority (optional)
            summary_priority: Summary column priority (optional)

        Returns:
            {
                "status": "success",
                "data": [...],
                "duplicate_rate": 0.15,
                "processed_count": 100
            }
        """
        with LogContext(f"Processing uploaded file: {file_path}"):
            try:
                # Validate file first
                self.validate_uploaded_file(file_path)

                # Run async processing
                result = asyncio.run(self._process_uploaded_file_async(
                    file_path,
                    weights,
                    resolution_priority,
                    summary_priority
                ))

                log_info(
                    f"Analysis complete: {len(result.get('data', []))} "
                    "records processed"
                )

                return result

            except ValidationError:
                raise
            except Exception as e:
                log_exception(f"Process uploaded file error: {str(e)}")
                raise ValidationError(
                    "EXCEL_PROCESSING_ERROR",
                    f"處理檔案時發生錯誤: {str(e)}"
                )

    # ==================== Progress Tracking ====================

    def _update_progress(self, message: str, current: int = 0, total: int = 0):
        """
        Update progress to file (共享狀態，不依賴全域變數)

        Args:
            message: Progress message
            current: Current progress
            total: Total items
        """
        try:
            self.ticket_repo.save_progress(message, current, total)
            log_info(f"Progress updated: {message}")

        except Exception as e:
            log_error(f"Failed to update progress: {str(e)}")

    def get_upload_progress(self, session_id: str = None) -> Dict:
        """
        Get upload/analysis progress

        Args:
            session_id: Session ID (for future session-based tracking)

        Returns:
            {
                "progress": "正在處理第 10 筆...",
                "percentage": 45
            }
        """
        try:
            return self.ticket_repo.get_progress()
        except Exception as e:
            log_error(f"Get upload progress error: {str(e)}")
            return {
                "progress": "",
                "percentage": 0
            }

    # ==================== Async Processing ====================

    async def _process_uploaded_file_async(
        self,  # pragma: no cover - async AI/IO pipeline
        file_path: str,
        weights: Optional[Dict] = None,
        resolution_priority: Optional[List[str]] = None,
        summary_priority: Optional[List[str]] = None
    ) -> Dict:
        """
        Async implementation of ticket processing
        Extracted from Analysis.analyze_excel_async()
        """
        import time
        from SmartScoring import load_embeddings

        start_time = time.time()
        self._update_progress("🟩 開始分析 Excel 檔案...", 0, 100)
        log_info("🟩 開始分析 Excel 檔案...")

        # Load weight configurations from config_loader
        from core import get_config_loader
        config_loader = get_config_loader()

        # Load component weights (risk weights)
        default_weights = config_loader.get_risk_weights_config()
        weights = {**default_weights, **(weights or {})}
        log_info(f"使用細項權重配置: {weights}")

        # Load overall weights (severity + frequency weights)
        try:
            overall_weights = config_loader.get_weight_config()
            log_info(f"使用總體權重配置: {overall_weights}")
        except Exception as e:
            log_error(f"載入總體權重配置失敗，使用預設值: {str(e)}")
            overall_weights = None

        # Load embeddings for risk scoring
        self._update_progress("🟩 讀取語句庫與嵌入向量...", 10, 100)
        log_info("🟩 讀取語句庫與嵌入向量...")
        high_risk_examples, high_risk_embeddings = load_embeddings(
            "high_risk"
        )
        escalation_examples, escalation_embeddings = (
            load_embeddings("escalate")
        )
        multi_user_examples, multi_user_embeddings = (
            load_embeddings("multi_user")
        )
        self._update_progress("✅ 語句庫與嵌入向量載入完成", 20, 100)
        log_info("✅ 語句庫與嵌入向量載入完成")

        # Read Excel file
        df = pd.read_excel(file_path)
        log_info(f"✅ 成功載入檔案，共 {len(df)} 筆資料，開始欄位前處理")

        # Validate required columns using alias system
        missing_columns = []
        for canonical_name, col_desc in REQUIRED_COLUMNS.items():
            found_col = find_column_name(df.columns.tolist(), canonical_name)
            if found_col is None:
                # Show all accepted aliases in error message
                aliases = COLUMN_ALIASES.get(canonical_name, [canonical_name])
                alias_str = ' / '.join(aliases[:3])  # Show first 3 aliases
                missing_columns.append(f"{alias_str} ({col_desc})")

        if missing_columns:
            available_cols = ', '.join(df.columns.tolist()[:10])
            error_msg = (
                f"❌ Excel 檔案缺少必要欄位：\n\n"
                f"缺少的欄位：\n"
                f"{chr(10).join('  - ' + col for col in missing_columns)}\n\n"
                f"檔案中的欄位：{available_cols}...\n\n"
                f"💡 提示：請上傳原始的資料 Excel 檔案，而非系統產生的分析結果檔案"
            )
            log_error(error_msg)
            raise ValidationError("MISSING_REQUIRED_COLUMNS", error_msg)

        log_info("✅ 必要欄位驗證通過")

        # Normalize column names to canonical form
        df = normalize_column_names(df)
        log_info("✅ 欄位名稱正規化完成")

        # Column priority fallback
        resolution_priority = (
            resolution_priority or [
                'Description', 'Short description', 'Close notes'
            ]
        )
        summary_priority = (
            summary_priority or [
                'Short description', 'Description'
            ]
        )

        # Combine fields with priority
        df['resolution_input'] = df.apply(
            lambda row: self._combine_fields_with_priority(
                row, resolution_priority, 16000
            ),
            axis=1
        )
        df['summary_input'] = df.apply(
            lambda row: self._combine_fields_with_priority(
                row, summary_priority, 16000
            ),
            axis=1
        )
        log_info("✅ Resolution / Summary 欄位內容合併完畢，準備進行逐列分析")

        # Calculate frequency statistics (using canonical column names after normalization)
        component_counts = df['affected_entity'].value_counts()
        configuration_item_counts = df['component'].value_counts()
        configuration_item_max = configuration_item_counts.max()
        df['opened'] = pd.to_datetime(df['opened'], errors='coerce')
        analysis_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        log_info("⏳ 正在分析所有資料，請稍候…")

        # Process all rows asynchronously
        tasks = [
            self._analyze_row_async(
                row, idx, df, weights,
                component_counts,
                configuration_item_counts,
                configuration_item_max,
                analysis_time,
                high_risk_examples, high_risk_embeddings,
                escalation_examples, escalation_embeddings,
                multi_user_examples, multi_user_embeddings,
                row['resolution_input'], row['summary_input'],
                overall_weights
            )
            for idx, row in df.iterrows()
        ]

        # Collect results with progress tracking
        results = []
        total = len(tasks)
        finished = 0
        for coro in asyncio.as_completed(tasks):
            res = await coro
            finished += 1
            # Update progress (30% to 90% range for analysis)
            self._update_progress(
                f"分析進度：第 {finished} / {total} 筆",
                finished,
                total
            )
            log_info(f"分析進度：第 {finished} / {total} 筆")
            if res:
                results.append(res)

        # Handle empty results
        if not results:
            log_error("⚠️ 所有資料都無法分析，請檢查欄位是否缺失")
            return {
                'data': [],
                'analysisTime': analysis_time
            }

        # Risk level assignment using RiskService
        all_scores = [r['impactScore'] for r in results]
        score_range = max(all_scores) - min(all_scores)
        score_std = np.std(all_scores)

        log_info(
            f"📈 分群判斷指標：count={len(all_scores)}, "
            f"range={score_range:.2f}, stddev={score_std:.2f}"
        )

        # Determine risk levels using RiskService (KMeans or fixed)
        risk_level_map = self.risk_service.determine_risk_levels(
            all_scores, use_kmeans=True
        )

        # Apply risk levels to results
        for i, r in enumerate(results):
            r['riskLevel'] = risk_level_map[i]

        total_time = time.time() - start_time
        avg_time = total_time / len(results)
        self._update_progress(f"✅ 分析完成！總耗時 {total_time:.2f} 秒", 100, 100)
        log_info(f"✅ 分析完成！總耗時 {total_time:.2f} 秒，平均每筆 {avg_time:.2f} 秒")

        return {
            'data': results,
            'analysisTime': analysis_time
        }

    async def _analyze_row_async(
        self,  # pragma: no cover - external AI services
        row, idx, df, weights,
        component_counts, configuration_item_counts, configuration_item_max,
        analysis_time,
        high_risk_examples, high_risk_embeddings,
        escalation_examples, escalation_embeddings,
        multi_user_examples, multi_user_embeddings,
        resolution_text, summary_input,
        overall_weights: Optional[Dict] = None
    ):
        """
        Analyze single ticket row
        Extracted from Analysis.analyze_row_async()

        Args:
            overall_weights: Optional overall severity/frequency weight config
        """
        from SmartScoring import load_embeddings  # noqa: F401

        try:
            # Get original fields
            desc = str(row.get('Description', 'not filled')).strip()
            short_desc = (
                str(row.get('Short Description', 'not filled'))
                .strip()
            )
            close_notes = str(row.get('Close notes', 'not filled')).strip()

            # Skip if all empty
            if not (desc or short_desc or close_notes):
                log_info(f"⚠️ 第 {idx+1} 筆內容全為空白，略過分析")
                return None

            # Calculate component scores using RiskService
            component_scores = self.risk_service.calculate_component_scores(
                summary_input,
                high_risk_examples, high_risk_embeddings,
                escalation_examples, escalation_embeddings,
                multi_user_examples, multi_user_embeddings
            )
            keyword_score = component_scores["keyword_score"]
            user_impact_score = component_scores["user_impact_score"]
            escalation_score = component_scores["escalation_score"]

            # Calculate frequency components using RiskService (canonical column names)
            role_comp = row.get('affected_entity', 'not filled')
            config_raw = configuration_item_counts.get(
                row.get('component'), 0
            )
            role_comp_count = component_counts.get(role_comp, 0)

            # Time cluster count
            this_time = row.get('opened', 'not filled')
            if pd.isnull(this_time):
                time_cluster_count = 1
            else:
                others = df[df['affected_entity'] == role_comp]
                close_events = others[
                    (others['opened'] >=
                     this_time - pd.Timedelta(hours=24)) &
                    (others['opened'] <=
                     this_time + pd.Timedelta(hours=24))
                ]
                time_cluster_count = len(close_events)

            frequency_components = (
                self.risk_service.calculate_frequency_components(
                    config_raw,
                    configuration_item_max,
                    role_comp_count,
                    time_cluster_count
                )
            )
            component_freq = (
                frequency_components["component_freq"]
            )
            entity_freq = frequency_components["entity_freq"]
            time_cluster_score = frequency_components["time_cluster_score"]

            # Calculate composite scores using RiskService
            severity_score, frequency_score, impact_score = (
                self.risk_service.calculate_risk_scores(
                    keyword_score,
                    user_impact_score,
                    escalation_score,
                    component_freq,
                    entity_freq,
                    time_cluster_score,
                    weights,
                    overall_weights  # 新增：使用總體權重配置
                )
            )
            risk_level = self.risk_service.get_risk_level(impact_score)

            # Phase 3: Call new multi-stage algorithm for enhanced risk assessment
            # This provides both new fields (final_score, risk_level_cn) and legacy fields
            try:
                frequency_data = {
                    "component_freq": component_freq,
                    "entity_freq": entity_freq / 3.0,  # Normalize to 0-1
                    "temporal_cluster": time_cluster_score / 3.0  # Normalize to 0-1
                }
                new_algo_result = self.risk_service.calculate_risk_with_new_algorithm(
                    summary_input, frequency_data
                )
            except Exception as new_algo_err:
                log_error(f"New algorithm failed, using legacy: {new_algo_err}")
                new_algo_result = None

            # AI analysis (solution and summary)
            ai_suggestion, ai_summary = await self._extract_ai_analysis(
                resolution_text, summary_input, source_id=f"Row#{idx+1}"
            )

            # ✅ 重要對應說明：Excel 第一欄會對應到結果的 'id' 欄位
            # 此 ID 會用於：1. 預覽表格顯示 2. 分析結果表格 3. 資料庫主鍵識別
            # 支援多種欄位名稱變體以提高相容性（標準化後為 record_id）
            result = {
                'id': self._safe_value(
                    row.get('record_id') or  # 標準化後的正規名稱（優先）
                    row.get('Record ID') or  # KAI Mind 新格式
                    row.get('Incident number') or  # Legacy 格式
                    row.get('Incident Number') or  # 變體格式
                    row.get('incident number') or  # 小寫格式
                    row.get('Incident') or
                    row.get('Number') or
                    row.get('ID') or
                    row.get('id')
                ),
                'component': self._safe_value(
                    row.get('component')
                ),
                'affected_entity': self._safe_value(
                    row.get('affected_entity')
                ),
                'subcategory': self._safe_value(row.get('Subcategory')),
                'problem': self._safe_value(ai_summary),
                'originalShortDescription': self._safe_value(short_desc),
                'originalDescription': self._safe_value(desc),
                # Legacy fields (backward compatible)
                'severityScore': self._safe_value(severity_score),
                'frequencyScore': self._safe_value(frequency_score),
                'impactScore': self._safe_value(impact_score),
                'severityScoreNorm': round(severity_score / 10, 2),
                'frequencyScoreNorm': round(frequency_score / 20, 2),
                'impactScoreNorm': round(impact_score / 30, 2),
                'riskLevel': risk_level,
                'solution': self._safe_value(ai_suggestion or '無提供解法'),
                'location': self._safe_value(row.get('Location')),
                'opened': row.get('Opened'),
                'analysisTime': analysis_time,
                'weights': {k: round(v / 10, 2) for k, v in weights.items()},
                'usedResolutionInput': self._safe_value(resolution_text),
                'usedSummaryInput': self._safe_value(summary_input),
            }

            # Phase 3: Add new algorithm fields if available
            if new_algo_result:
                result.update({
                    # New fields (Phase 3)
                    'final_score': new_algo_result.get('final_score'),
                    'risk_level': new_algo_result.get('risk_level'),
                    'risk_level_cn': new_algo_result.get('risk_level_cn'),
                    'severity_details': new_algo_result.get('severity_details'),
                    'frequency_details': new_algo_result.get('frequency_details'),
                    'explanation': new_algo_result.get('explanation'),
                })

            return result

        except Exception as e:
            log_error(f"❌ 分析第 {idx + 1} 筆失敗：{str(e)}")
            return None

    # ==================== Helper Methods ====================

    def _combine_fields_with_priority(
        self, row: pd.Series, field_order: List[str], limit: int
    ) -> str:
        """
        Combine multiple fields with priority, respecting character limit

        Args:
            row: DataFrame row
            field_order: List of field names in priority order
            limit: Maximum character limit

        Returns:
            Combined text string
        """
        parts = []
        for f in field_order:
            if f in row and pd.notna(row[f]):
                value = str(row[f]).strip()
                parts.append(f"{f}: {value}")

        combined = "\n".join(parts)

        # Trim from lowest priority if exceeds limit
        while len(combined) > limit and len(parts) > 1:
            parts.pop()
            combined = "\n".join(parts)

        return combined.strip()

    async def _extract_ai_analysis(
        self, resolution_text: str, summary_input: str,
        source_id: str = ""
    ) -> Tuple[str, str]:
        """
        Extract AI solution and summary using Power Automate + Ollama fallback
        Wraps gpt_utils.analyze_with_ai_builder_then_fallback()

        Args:
            resolution_text: Resolution/solution text
            summary_input: Problem summary text
            source_id: Source identifier for logging

        Returns:
            (ai_suggestion, ai_summary) tuple
        """
        from gpt_utils import analyze_with_ai_builder_then_fallback

        return await analyze_with_ai_builder_then_fallback(
            resolution_text, summary_input, source_id
        )

    def _safe_value(self, val):
        """
        Convert value to safe string for JSON serialization

        Args:
            val: Any value

        Returns:
            Safe string representation
        """
        return safe_value(val)

    def _calculate_summary(self, results: List[Dict]) -> Dict:
        """
        Calculate summary statistics for analysis results
        計算分析結果的摘要統計

        Args:
            results: List of analyzed ticket dictionaries

        Returns:
            Summary dict with total and risk level counts
            {
                "total": int,
                "high_risk": int,
                "medium_risk": int,
                "low_risk": int,
                "ignore": int
            }
        """
        return {
            "total": len(results),
            "high_risk": len([r for r in results if r.get('riskLevel') == '高風險']),
            "medium_risk": len([r for r in results if r.get('riskLevel') == '中風險']),
            "low_risk": len([r for r in results if r.get('riskLevel') == '低風險']),
            "ignore": len([r for r in results if r.get('riskLevel') == '忽略'])
        }

    def _save_tickets_to_db(
        self, tickets: List[Dict]
    ):  # pragma: no cover - db side effect
        """
        Save processed tickets to database

        TODO: Implement in Week 2 Day 7 (after TicketRepository is ready)
        """
        pass

    # ==================== High-level Upload Workflow ====================

    def upload_and_analyze(
        self,  # pragma: no cover - file IO + async
        file,
        weights: Optional[Dict] = None,
        resolution_priority: Optional[List[str]] = None,
        summary_priority: Optional[List[str]] = None
    ) -> Dict:
        """
        Complete upload and analysis workflow (high-level API for routes)

        Args:
            file: FileStorage object from Flask request
            weights: Weight configuration (optional)
            resolution_priority: Resolution column priority (optional)
            summary_priority: Summary column priority (optional)

        Returns:
            {
                "data": [...],
                "uid": "result_20251104_123456",
                "weights": {...},
                "jsonFilename": "result_20251104_123456.json"
            }

        Raises:
            ValidationError: If validation or processing fails
        """
        from utils.validation_utils import is_allowed_file

        # Validate file
        if not file or file.filename == '':
            raise ValidationError("FILE_MISSING", "未選擇檔案")

        if not is_allowed_file(file.filename):
            raise ValidationError("FILE_INVALID_FORMAT", "請上傳 .xlsx 檔案")

        # Save file
        # Phase 12 Emergent Fix: Add random suffix to prevent UID collision
        import secrets
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        random_suffix = secrets.token_hex(3)  # 6 hex chars for uniqueness
        uid = f"result_{timestamp}_{random_suffix}"
        original_filename = f"original_{timestamp}_{random_suffix}.xlsx"
        original_path = os.path.join('uploads', original_filename)

        os.makedirs('uploads', exist_ok=True)

        try:
            file.save(original_path)
            log_info(f"File saved: {original_path}")
        except Exception as e:
            raise ValidationError(
                "FILE_SAVE_ERROR", f"儲存檔案失敗: {str(e)}", status_code=500)

        # Process file
        try:
            analysis_result = self.process_uploaded_file(
                original_path,
                weights=weights,
                resolution_priority=resolution_priority,
                summary_priority=summary_priority
            )

            analysis_result['file'] = file.filename

            # Save analysis files (Phase 1-4: capture sync result)
            sync_result = self.save_analysis_files(analysis_result, uid)

            log_info(
                f"✅ Analysis complete: {len(analysis_result['data'])} records")

            # Trigger KB rebuild (async)
            self._trigger_kb_rebuild()

            # Read saved JSON
            results = self._load_analysis_results(uid)

            # Phase 1-4: Include sync result in response for UI display
            response = {
                'data': results[:100],  # First 100 records only
                'uid': uid,
                'weights': weights,
                'jsonFilename': f"{uid}.json"
            }

            # Add sync information if available
            if sync_result and sync_result.get('status') == 'success':
                response['sync'] = {
                    'unclustered_path': sync_result.get('unclustered_path'),
                    'sync_target_path': sync_result.get('sync_target_path'),
                    'cloud_path': sync_result.get('cloud_path'),
                    'sync_status': sync_result.get('sync_result', {}).get('sync_status'),
                    'message': sync_result.get('sync_result', {}).get('message'),
                    'manual_sync_required': sync_result.get('sync_result', {}).get('sync_status') == 'manual_pending'
                }
            elif sync_result and sync_result.get('status') == 'error':
                response['sync'] = {
                    'sync_status': 'error',
                    'error': sync_result.get('error')
                }

            return response

        except ValidationError:
            raise
        except Exception as e:
            log_exception(f"Analysis error: {str(e)}")
            raise ValidationError("EXCEL_PROCESSING_ERROR",
                                  f"分析時發生錯誤: {str(e)}", status_code=500)

    def _trigger_kb_rebuild(self):
        """Trigger knowledge base rebuild in background"""
        try:
            import subprocess
            import sys

            script_path = os.path.join(os.path.dirname(
                os.path.dirname(__file__)), "build_kb.py")
            subprocess.Popen([sys.executable, script_path])
            log_info("Triggered KB rebuild in background")
        except Exception as e:
            log_error(f"KB rebuild trigger failed: {str(e)}")
            # Don't interrupt main flow

    def _load_analysis_results(self, uid: str) -> List[Dict]:
        """Load analysis results from JSON file"""
        json_path = os.path.join('json_data', f"{uid}.json")

        if os.path.exists(json_path):
            with open(json_path, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                return loaded.get('data', [])
        else:
            log_error(f"Analysis file not found: {json_path}")
            return []

    # ==================== File Management ====================

    def list_uploaded_files(self) -> List[str]:
        """
        List all uploaded files in uploads directory

        Returns:
            List of filenames
        """
        try:
            upload_folder = 'uploads'

            if not os.path.exists(upload_folder):
                return []

            files = os.listdir(upload_folder)
            log_info(f"Listed {len(files)} uploaded files")

            return files

        except Exception as e:
            log_error(f"List uploaded files error: {str(e)}")
            return []

    # ==================== Phase 1-4: Sync Management ====================

    def _handle_sync_result(self, status) -> Dict:
        """
        Handle sync operation result

        Args:
            status: SyncStatus object from sync_strategy

        Returns:
            Dict with sync result info
        """
        from utils.sync_status import SyncState

        if status.state == SyncState.MANUAL_PENDING:
            # Log pending sync
            self._log_pending_sync(status)
            # Notify user
            self._notify_manual_sync_required(status)
            log_info(f"Manual sync required: {status.local_path} -> {status.cloud_path}")
            return {
                "sync_status": "manual_pending",
                "message": status.message
            }
        elif status.state == SyncState.FAILED:
            log_error(f"Sync failed: {status.error}")
            self._log_pending_sync(status)
            # Phase 1-4: Notify user about sync failure (per spec requirement)
            self._notify_sync_failed(status)
            return {
                "sync_status": "failed",
                "error": status.error,
                "message": status.message
            }
        elif status.state == SyncState.SYNCED:
            log_info(f"Sync successful: {status.local_path}")
            return {
                "sync_status": "synced",
                "message": "File synchronized successfully"
            }
        else:
            log_info(f"Sync status: {status.state.value}")
            return {
                "sync_status": status.state.value,
                "message": status.message
            }

    def _log_pending_sync(self, status, requested_by="system"):
        """Log pending sync to pending_sync.json (Phase 1-4 enhanced)"""
        try:
            from utils.pending_sync import log_pending_sync
            log_pending_sync(status, requested_by=requested_by, service="ticket")
            log_info(f"Logged pending sync: {status.local_path} (by {requested_by})")
        except Exception as e:
            log_error(f"Failed to log pending sync: {e}")

    def _notify_manual_sync_required(self, status):
        """Notify user that manual sync is required"""
        print("⚠️  MANUAL SYNC REQUIRED")

    def _notify_sync_failed(self, status):
        """Notify user that sync operation failed (Phase 1-4)"""
        print("❌ SYNC OPERATION FAILED")
        print(f"Error: {status.error}")
        print(f"Local file: {status.local_path}")
        if status.cloud_path:
            print(f"Target path: {status.cloud_path}")
        print("\nThe file has been logged in pending_sync.json for manual review.")

    def save_analysis_files(
        self, result: Dict, uid: str
    ):  # pragma: no cover - fs side effects
        """
        Save analysis results to JSON and Excel files and sync database
        Phase 1-4: OpenPyXL-only flow, no COM dependencies

        Args:
            result: Analysis result dict with 'data', 'weights', etc.
            uid: Unique identifier (e.g., "result_20251104_123456")

        Raises:
            Exception: If file operations fail
        """
        from pathlib import Path
        from utils.resource_manager import safe_excel_operation

        basedir = Path(__file__).parent.parent.resolve()

        os.makedirs('json_data', exist_ok=True)
        os.makedirs('excel_result_Unclustered', exist_ok=True)

        # Calculate summary before saving
        summary = self._calculate_summary(result.get('data', []))

        # Prepare JSON data with summary
        json_data = {
            **result,
            "summary": summary
        }

        # Save JSON
        json_path = basedir / 'json_data' / f"{uid}.json"
        log_info(f"Saving JSON: {json_path}")
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(make_json_serializable(json_data),
                      f, ensure_ascii=False, indent=2)
        log_info("✅ JSON file saved successfully")

        # Prepare DataFrame
        df = pd.DataFrame(result['data'])
        log_info(f"Initial columns: {df.columns.tolist()}")

        # Keep required columns
        columns_to_keep = list(FIELD_MAPPING.keys())
        for col in columns_to_keep:
            if col not in df.columns:
                log_info(f"⚠️ Missing column {col}, adding empty column")
                df[col] = ""

        df = df[columns_to_keep]

        # Deduplicate
        df = deduplicate_by_id_and_time(df)

        # Rename columns
        df = df.rename(columns=FIELD_MAPPING)

        # Reorder columns
        sync_columns_ordered = [
            FIELD_MAPPING[k] for k in FIELD_MAPPING
            if FIELD_MAPPING[k] in df.columns
        ]
        df = df[sync_columns_ordered]

        log_info(f"Final columns: {df.columns.tolist()}")

        # Phase 1-4: Save Unclustered Excel using ExcelClient
        log_info("📋 [OpenPyXL-only flow] Starting Excel operations with cross-platform OpenPyXL client")
        excel_filename = f"{uid}_Unclustered.xlsx"
        excel_path = basedir / 'excel_result_Unclustered' / excel_filename
        excel_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with safe_excel_operation(excel_path, max_retries=3) as filepath:
                write_result = self.excel_client.write_excel(
                    filepath, df, mode="overwrite", sheet_name="Sheet1"
                )
                if not write_result.get("success"):
                    raise Exception(f"Unclustered Excel write failed: {write_result.get('error')}")

                # Apply formatting
                self.excel_client.apply_formatting(filepath, {
                    "auto_width": True,
                    "freeze_panes": "A2",
                    "header_style": {
                        "font_bold": True,
                        "fill_color": "4F81BD",
                        "font_color": "FFFFFF"
                    }
                })

            log_info(f"✅ Unclustered analysis report saved: {excel_path}")
        except Exception as e:
            log_error(f"Failed to save Unclustered Excel: {e}")
            # Continue with sync attempt even if local save failed
            pass

        # Phase 1-4: Sync to SharePoint/OneDrive (optional)
        # Check if sync path is configured
        configured_sync_path = read_sync_path()
        if not configured_sync_path:
            log_info("⏭️ Sync path not configured, skipping sync to OneDrive/SharePoint")
            return {
                "unclustered_path": str(excel_path) if 'excel_path' in locals() else None,
                "sync_target_path": None,
                "cloud_path": None,
                "sync_result": {"sync_status": "skipped", "message": "同步路徑未設定，已跳過同步"},
                "status": "success"
            }

        try:
            sync_target_path = Path(get_sync_target_path())
            log_info(f"Sync target path: {sync_target_path}")

            # Ensure folder exists
            sync_target_path.parent.mkdir(parents=True, exist_ok=True)

            # Use safe_excel_operation for file handling
            with safe_excel_operation(sync_target_path, max_retries=3) as filepath:
                # Read existing data if file exists
                if filepath.exists():
                    log_info("Reading existing data for merge")
                    old_df = pd.read_excel(filepath, sheet_name="Sheet1", engine="openpyxl")
                    log_info(f"Historical data: {len(old_df)} records")
                    combined_df = pd.concat([old_df, df], ignore_index=True)
                    combined_df = deduplicate_by_id_and_time(combined_df)
                else:
                    log_info("New file, using current data only")
                    combined_df = df

                log_info(f"Writing {len(combined_df)} records to {filepath}")

                # Write using ExcelClient (OpenPyXL-only)
                write_result = self.excel_client.write_excel(
                    filepath, combined_df, mode="overwrite"
                )

                if not write_result.get("success"):
                    raise Exception(f"Excel write failed: {write_result.get('error')}")

                # Apply formatting
                format_result = self.excel_client.apply_formatting(filepath, {
                    "auto_width": True,
                    "freeze_panes": "A2",
                    "header_style": {
                        "font_bold": True,
                        "fill_color": "4F81BD",
                        "font_color": "FFFFFF"
                    }
                })

                if format_result.get("success"):
                    log_info("✅ Excel formatting applied")

            log_info(f"✅ Local file saved: {sync_target_path}")

            # Phase 1-4: Sync to cloud using ManualSyncStrategy
            cloud_path = str(sync_target_path)  # Same path for manual sync
            sync_status = self.sync_strategy.sync_to_cloud(
                str(sync_target_path), cloud_path
            )

            # Handle sync result
            sync_result = self._handle_sync_result(sync_status)
            log_info(f"Sync result: {sync_result}")

            # Return sync result for API/UI
            return {
                "unclustered_path": str(excel_path),
                "sync_target_path": str(sync_target_path),
                "cloud_path": cloud_path,
                "sync_result": sync_result,
                "status": "success"
            }

        except Exception as e:
            log_error(f"Failed to save/sync Excel: {e}")
            traceback.print_exc()
            # Return error status
            return {
                "unclustered_path": str(excel_path) if 'excel_path' in locals() else None,
                "sync_target_path": None,
                "cloud_path": None,
                "sync_result": {"sync_status": "error", "error": str(e)},
                "status": "error",
                "error": str(e)
            }
