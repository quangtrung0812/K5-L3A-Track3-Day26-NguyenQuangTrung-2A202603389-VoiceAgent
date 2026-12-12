from __future__ import annotations

from types import SimpleNamespace

import pytest
from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame

from voice_agent.cli import main as cli_main
from voice_agent.latency import (
    expand_transcript_paths,
    extract_latencies,
    percentile,
    summarize_latencies,
)
from voice_agent.observers import TurnLatencyObserver
from voice_agent.transcript import TranscriptLogger, read_transcript


def _push(frame):
    return SimpleNamespace(frame=frame)


async def test_observer_measures_turn_latency_and_ignores_greeting(tmp_path):
    mono_times = iter([10.0, 11.25, 20.0, 20.8])
    wall_times = iter([1000.0, 1001.25, 1010.0, 1010.8])
    transcript = TranscriptLogger("sess01", log_dir=tmp_path)
    observer = TurnLatencyObserver(
        transcript,
        monotonic_source=lambda: next(mono_times),
        wall_time_source=lambda: next(wall_times),
    )

    # Greeting trước khi người dùng nói không được tính vào latency.
    await observer.on_push_frame(_push(BotStartedSpeakingFrame()))
    assert observer.latencies == []

    # Lượt 1: 10.0 -> 11.25 = 1.25s
    await observer.on_push_frame(_push(UserStoppedSpeakingFrame()))
    await observer.on_push_frame(_push(BotStartedSpeakingFrame()))
    # BotStartedSpeakingFrame lặp lại không có lượt mới phải bị bỏ qua.
    await observer.on_push_frame(_push(BotStartedSpeakingFrame()))

    # Lượt 2: 20.0 -> 20.8 = 0.8s
    await observer.on_push_frame(_push(UserStoppedSpeakingFrame()))
    await observer.on_push_frame(_push(BotStartedSpeakingFrame()))

    assert observer.latencies == [1.25, 0.8]
    rows = read_transcript(transcript.path)
    assert len(rows) == 2
    assert rows[0]["event"] == "latency"
    assert rows[0]["latency_s"] == 1.25
    assert rows[0]["user_stopped_ts"] == 1000.0
    assert rows[0]["bot_started_ts"] == 1001.25
    assert rows[1]["latency_s"] == 0.8


async def test_observer_uses_latest_user_stop_before_bot_speaks():
    mono_times = iter([1.0, 2.5, 3.4])
    wall_times = iter([101.0, 102.5, 103.4])
    observer = TurnLatencyObserver(
        monotonic_source=lambda: next(mono_times),
        wall_time_source=lambda: next(wall_times),
    )

    await observer.on_push_frame(_push(UserStoppedSpeakingFrame()))
    await observer.on_push_frame(_push(UserStoppedSpeakingFrame()))
    await observer.on_push_frame(_push(BotStartedSpeakingFrame()))

    assert observer.latencies == [0.9]


def test_percentile_and_summary():
    values = [0.8, 1.0, 1.2, 1.5, 2.0]
    stats = summarize_latencies(values)
    assert stats.count == 5
    assert stats.mean_s == pytest.approx(1.3)
    assert stats.p50_s == pytest.approx(1.2)
    assert stats.p90_s == pytest.approx(1.8)
    assert stats.min_s == 0.8
    assert stats.max_s == 2.0
    assert percentile([1.5], 90) == 1.5


def test_extract_latencies_and_cli_glob(tmp_path, capsys):
    log1 = TranscriptLogger("a1", log_dir=tmp_path)
    log1.write("user", "xin chào")
    log1.write_latency(1.1, user_stopped_ts=10.0, bot_started_ts=11.1)
    log1.write_latency(1.5, user_stopped_ts=20.0, bot_started_ts=21.5)

    log2 = TranscriptLogger("b2", log_dir=tmp_path)
    log2.write_latency(2.0, user_stopped_ts=30.0, bot_started_ts=32.0)

    pattern = str(tmp_path / "transcript-*.jsonl")
    paths = expand_transcript_paths([pattern])
    assert len(paths) == 2
    assert extract_latencies(log1.path) == [1.1, 1.5]

    code = cli_main(["latency", pattern])
    out = capsys.readouterr().out
    assert code == 0
    assert "mean=1.533s" in out
    assert "p90=1.900s" in out


def test_cli_latency_fails_when_missing_or_empty(tmp_path, capsys):
    assert cli_main(["latency", str(tmp_path / "missing-*.jsonl")]) == 1
    empty_log = TranscriptLogger("empty", log_dir=tmp_path)
    empty_log.write("user", "không có latency")
    assert cli_main(["latency", str(empty_log.path)]) == 1
    capsys.readouterr()
