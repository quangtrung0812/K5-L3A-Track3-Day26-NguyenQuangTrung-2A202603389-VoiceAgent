"""Pipecat observer đo độ trễ giữa UserStoppedSpeakingFrame và BotStartedSpeakingFrame."""

from __future__ import annotations

import time
from collections.abc import Callable

from loguru import logger
from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
from pipecat.observers.base_observer import BaseObserver, FramePushed

from .transcript import TranscriptLogger


class TurnLatencyObserver(BaseObserver):
    """Ghi nhận thời điểm user ngừng nói đến lúc bot bắt đầu phát âm thanh đầu tiên.

    Chỉ đo sau khi có ``UserStoppedSpeakingFrame``, nên lời chào mở đầu (greeting) không bị tính
    nhầm vào độ trễ phản hồi.
    """

    def __init__(
        self,
        transcript: TranscriptLogger | None = None,
        *,
        monotonic_source: Callable[[], float] = time.monotonic,
        wall_time_source: Callable[[], float] = time.time,
        **kwargs,
    ):
        super().__init__(observe_every_push=False, **kwargs)
        self._transcript = transcript
        self._monotonic = monotonic_source
        self._wall_time = wall_time_source
        self._user_stopped_mono: float | None = None
        self._user_stopped_ts: float | None = None
        self.latencies: list[float] = []

    async def on_push_frame(self, data: FramePushed):
        frame = data.frame
        if isinstance(frame, UserStoppedSpeakingFrame):
            self._user_stopped_mono = self._monotonic()
            self._user_stopped_ts = self._wall_time()
        elif isinstance(frame, BotStartedSpeakingFrame) and self._user_stopped_mono is not None:
            bot_started_mono = self._monotonic()
            bot_started_ts = self._wall_time()
            latency_s = round(max(0.0, bot_started_mono - self._user_stopped_mono), 3)
            user_stopped_ts = (
                self._user_stopped_ts if self._user_stopped_ts is not None else bot_started_ts
            )
            self._user_stopped_mono = None
            self._user_stopped_ts = None

            self.latencies.append(latency_s)
            logger.info("Turn latency (user stop -> bot start): {:.3f}s", latency_s)
            if self._transcript is not None:
                self._transcript.write_latency(
                    latency_s,
                    user_stopped_ts=user_stopped_ts,
                    bot_started_ts=bot_started_ts,
                )
