"""Data quality contracts: normalization, deduplication, and quarantine routing."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any


@dataclass
class ValidationOutcome:
    """Result of validating and normalizing a batch of raw records."""

    entity_name: str
    valid_rows: list[dict[str, Any]] = field(default_factory=list)
    quarantine_rows: list[dict[str, Any]] = field(default_factory=list)
    duplicates_removed: int = 0


def _normalize_str(val: Any, upper: bool = False) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    if s == "":
        return None
    return s.upper() if upper else s


def _parse_iso_date(val: Any) -> date | None:
    s = _normalize_str(val)
    if s is None:
        return None
    normalized = s.replace("/", "-")
    return date.fromisoformat(normalized)


def _parse_iso_ts(val: Any) -> datetime | None:
    s = _normalize_str(val)
    if s is None:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def validate_and_clean(
    entity_name: str,
    raw_rows: list[dict[str, Any]],
    pk_col: str,
    known_fks: dict[str, set[str]] | None = None,
    required_cols: tuple[str, ...] = (),
    non_negative_cols: tuple[str, ...] = (),
    date_cols: tuple[str, ...] = (),
    ts_cols: tuple[str, ...] = (),
    upper_cols: tuple[str, ...] = (),
) -> ValidationOutcome:
    """Clean formats, deduplicate by primary key, and quarantine invalid records."""
    outcome = ValidationOutcome(entity_name=entity_name)
    seen_pks: set[str] = set()
    known_fks = known_fks or {}

    for raw in raw_rows:
        row = dict(raw)
        row.pop("_ingested_batch_date", None)

        # 1. Trim whitespace and optionally uppercase identifier/enum columns
        for key in list(row.keys()):
            if isinstance(row[key], str):
                row[key] = _normalize_str(row[key], upper=(key in upper_cols))

        pk_val = row.get(pk_col)
        if not pk_val:
            outcome.quarantine_rows.append(
                {"record_key": None, "reason": f"Missing primary key '{pk_col}'", "raw_payload": raw}
            )
            continue

        # 2. Deduplicate by PK (keep first clean occurrence; duplicate tracked in metrics)
        if pk_val in seen_pks:
            outcome.duplicates_removed += 1
            continue

        # 3. Required non-null fields
        missing_req = [col for col in required_cols if row.get(col) is None or row.get(col) == ""]
        if missing_req:
            outcome.quarantine_rows.append(
                {
                    "record_key": str(pk_val),
                    "reason": f"Null required column(s): {', '.join(missing_req)}",
                    "raw_payload": raw,
                }
            )
            continue

        # 4. Date & timestamp format normalization
        bad_temporal = False
        for dcol in date_cols:
            if row.get(dcol) is not None:
                try:
                    parsed_d = _parse_iso_date(row[dcol])
                    row[dcol] = parsed_d.isoformat() if parsed_d else None
                except ValueError:
                    outcome.quarantine_rows.append(
                        {
                            "record_key": str(pk_val),
                            "reason": f"Invalid date in '{dcol}': {row[dcol]}",
                            "raw_payload": raw,
                        }
                    )
                    bad_temporal = True
                    break
        if bad_temporal:
            continue

        for tcol in ts_cols:
            if row.get(tcol) is not None:
                try:
                    parsed_ts = _parse_iso_ts(row[tcol])
                    row[tcol] = parsed_ts.isoformat() if parsed_ts else None
                except ValueError:
                    outcome.quarantine_rows.append(
                        {
                            "record_key": str(pk_val),
                            "reason": f"Invalid timestamp in '{tcol}': {row[tcol]}",
                            "raw_payload": raw,
                        }
                    )
                    bad_temporal = True
                    break
        if bad_temporal:
            continue

        # 5. Numeric non-negative check
        bad_num = False
        for ncol in non_negative_cols:
            val = row.get(ncol)
            if val is not None and val != "":
                try:
                    num = float(val)
                except (TypeError, ValueError):
                    outcome.quarantine_rows.append(
                        {
                            "record_key": str(pk_val),
                            "reason": f"Non-numeric value in '{ncol}': {val}",
                            "raw_payload": raw,
                        }
                    )
                    bad_num = True
                    break
                if num < 0:
                    outcome.quarantine_rows.append(
                        {
                            "record_key": str(pk_val),
                            "reason": f"Negative value in '{ncol}': {num}",
                            "raw_payload": raw,
                        }
                    )
                    bad_num = True
                    break
        if bad_num:
            continue

        # 6. Referential integrity check against valid parent PKs
        bad_fk = False
        for fk_col, valid_set in known_fks.items():
            fk_val = row.get(fk_col)
            if fk_val is not None and fk_val not in valid_set:
                outcome.quarantine_rows.append(
                    {
                        "record_key": str(pk_val),
                        "reason": f"Broken foreign key '{fk_col}'={fk_val}",
                        "raw_payload": raw,
                    }
                )
                bad_fk = True
                break
        if bad_fk:
            continue

        seen_pks.add(str(pk_val))
        outcome.valid_rows.append(row)

    return outcome
