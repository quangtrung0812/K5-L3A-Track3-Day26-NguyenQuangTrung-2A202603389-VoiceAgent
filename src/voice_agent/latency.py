"""Phân tích độ trễ hội thoại từ file transcript JSONL (không import Pipecat)."""

from __future__ import annotations

import glob
import math
from dataclasses import dataclass
from pathlib import Path

from .transcript import read_transcript


@dataclass(frozen=True)
class LatencyStats:
    count: int
    mean_s: float
    p50_s: float
    p90_s: float
    min_s: float
    max_s: float


def percentile(values: list[float], p: float) -> float:
    """Tính phân vị thứ ``p`` (0..100) bằng nội suy tuyến tính."""
    if not values:
        raise ValueError("Danh sách latency rỗng")
    if not 0 <= p <= 100:
        raise ValueError(f"Phân vị p phải trong [0, 100], nhận {p}")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (p / 100) * (len(ordered) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    weight = rank - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def summarize_latencies(values: list[float]) -> LatencyStats:
    if not values:
        raise ValueError("Không có mẫu latency nào để tổng hợp")
    return LatencyStats(
        count=len(values),
        mean_s=sum(values) / len(values),
        p50_s=percentile(values, 50),
        p90_s=percentile(values, 90),
        min_s=min(values),
        max_s=max(values),
    )


def expand_transcript_paths(patterns: list[str]) -> list[Path]:
    """Mở rộng glob (quan trọng trên Windows PowerShell vì shell không tự mở rộng wildcard)."""
    resolved: list[Path] = []
    seen: set[Path] = set()
    for pattern in patterns:
        matches = (
            sorted(Path(m) for m in glob.glob(pattern))
            if any(ch in pattern for ch in "*?[")
            else [Path(pattern)]
        )
        for path in matches:
            if path.is_file() and path not in seen:
                seen.add(path)
                resolved.append(path)
    return resolved


def extract_latencies(path: Path) -> list[float]:
    """Đọc các giá trị ``latency_s`` hợp lệ từ một file transcript JSONL."""
    values: list[float] = []
    for row in read_transcript(path):
        raw = row.get("latency_s")
        if isinstance(raw, (int, float)) and not isinstance(raw, bool) and raw >= 0:
            values.append(float(raw))
    return values
