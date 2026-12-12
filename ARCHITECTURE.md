# Voice Agent Architecture Record — Trợ lý Học vụ

Tài liệu kiến trúc cho **Trợ lý Học vụ** (Day 26 Voice Agent — làm cá nhân). Mọi số liệu latency, kết quả đúng/sai và nhận xét đều thu từ các phiên chạy thật bằng micro và đo tự động qua `TurnLatencyObserver` (Bài nâng cao C).

## 1. System overview

- **Domain:** Quy chế đào tạo và thủ tục sinh viên bậc đại học (**Trợ lý Học vụ — Phòng Đào tạo**).
- **Người dùng mục tiêu:** Sinh viên cần tra cứu nhanh quy định học vụ bằng giọng nói trên trình duyệt (đăng ký tín chỉ, hủy môn, chuyên cần, cảnh báo học vụ, học lại/cải thiện, phúc khảo, hoãn thi, bảo lưu, chuyển ngành, học bổng, học phí, giấy xác nhận/bảng điểm, làm lại thẻ sinh viên, thực tập/khóa luận, chuẩn ngoại ngữ và xét tốt nghiệp).
- **Phạm vi trả lời:** Chỉ các nội dung có trong 18 mục của `knowledge/faq.md`.
- **Ngoài phạm vi:** Giá vàng, thời tiết, quy định ký túc xá, thực đơn căn tin hoặc quy chế riêng của trường cụ thể không có trong tài liệu → bắt buộc từ chối lịch sự và gợi ý hỏi chủ đề học vụ.

```mermaid
flowchart LR
    U(["🧑 Sinh viên"]) -->|"giọng nói"| T1["WebRTC<br/>localhost:7860/client"]
    T1 --> VAD["Silero VAD<br/>stop 0.5s · conf 0.8"]
    VAD --> STT["OpenAI STT<br/>whisper-1 · vi"]
    STT --> LLM["OpenAI LLM<br/>gpt-4.1-mini · max 150"]
    LLM <-->|"tool search_knowledge"| KB[("📚 knowledge/faq.md<br/>18 mục")]
    LLM --> TTS["OpenAI Realtime TTS<br/>cedar · speed 1.0"]
    TTS --> T2["WebRTC"] -->|"giọng nói"| U
    VAD -.->|"UserStoppedSpeakingFrame"| OBS["⏱️ TurnLatencyObserver"]
    TTS -.->|"BotStartedSpeakingFrame"| OBS
    LLM -.->|"lượt thoại"| LOG[("📝 logs/transcript-*.jsonl")]
    OBS -.->|"event=latency"| LOG

    classDef io fill:#e3f2fd,stroke:#1e88e5,color:#0d47a1
    classDef ai fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef data fill:#fff8e1,stroke:#f9a825,color:#5d4037
    class T1,T2 io
    class VAD,STT,LLM,TTS,OBS ai
    class KB,LOG data
```

### Mở rộng nâng cao (Bài nâng cao C — Đo latency tự động)

- **`src/voice_agent/observers.py` (`TurnLatencyObserver`):** Kế thừa `pipecat.observers.base_observer.BaseObserver(observe_every_push=False)`, gắn vào `PipelineWorker(observers=[latency_observer])` trong `src/voice_agent/bot.py`. Observer ghi nhận mốc thời gian `UserStoppedSpeakingFrame` và `BotStartedSpeakingFrame` (bỏ qua lời chào mở đầu khi người dùng chưa nói), tính `latency_s` và ghi trực tiếp sự kiện `{"event": "latency", "user_stopped_ts", "bot_started_ts", "latency_s"}` vào `logs/transcript-*.jsonl`.
- **`src/voice_agent/latency.py` & `src/voice_agent/cli.py` (`voice-agent latency`):** Lệnh CLI hỗ trợ glob trên cả Windows PowerShell và Unix (`voice-agent latency logs/transcript-*.jsonl`), tự động thống kê số lượt (`n`), `mean`, `p50`, `p90`, `min`, `max`.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `whisper-1` | `AGENT_LANGUAGE=vi` | Khắc phục hoàn toàn lỗi nhảy sang ngôn ngữ lạ (Thái, Đức, Trung, Na Uy, Ireland) của `gpt-4o-transcribe` ở bản baseline |
| LLM | OpenAI `gpt-4.1-mini` | `temperature=0.3`, `max_tokens=150` | Nhanh hơn `gpt-4o-mini` (~0.29s TB), xử lý tốt lỗi chính tả từ STT khi tạo truy vấn gọi tool `search_knowledge` và giữ đủ ý hơn trong giới hạn 150 tokens |
| TTS | OpenAI `gpt-realtime-2.1-mini` | `voice=cedar`, `speed=1.0`, hướng dẫn giọng đều/bình tĩnh | Giọng trầm, rõ ràng và ổn định hơn `marin`; giảm biên độ lên xuống ngữ điệu giữa các câu |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.5`, `VAD_CONFIDENCE=0.8`, `ALLOW_INTERRUPTIONS=true` | Không bị cắt lời (0 lần), lọc tạp âm tốt hơn 0.7, đồng thời nhanh hơn `0.6s` ở thử nghiệm #1 |
| Knowledge base | 18 mục quy chế học vụ (`knowledge/faq.md`) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Tìm kiếm unigram/bigram bỏ dấu tiếng Việt có trọng số IDF; đạt 100% (20/20) trên bộ eval offline |

## 3. Grounding và an toàn

```mermaid
flowchart TD
    Q["Câu hỏi từ STT"] --> C{"Chào hỏi /<br/>cảm ơn?"}
    C -->|"có"| R1["Trả lời tự nhiên<br/>không gọi tool"]
    C -->|"không"| S["search_knowledge(query)"]
    S --> F{"found == true?"}
    F -->|"có"| R2["Trả lời ≤ 3 câu ngắn<br/>chỉ từ nội dung KB"]
    F -->|"không"| R3["Từ chối lịch sự:<br/>'Xin lỗi, mình chưa có thông tin này trong tài liệu.'"]

    classDef ok fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    classDef no fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef gate fill:#fff3e0,stroke:#fb8c00,color:#e65100
    class R1,R2 ok
    class R3 no
    class C,F gate
```

- **Bắt buộc grounding qua system prompt (`src/voice_agent/prompts.py`):** Mọi câu hỏi kiến thức bắt buộc phải gọi tool `search_knowledge` trước khi trả lời và chỉ dùng dữ liệu từ `results`. Cấm markdown, emoji, gạch đầu dòng và giới hạn tối đa 3 câu ngắn để tối ưu đọc thành tiếng.
- **Xử lý `found=false`:** Khi điểm khớp IDF nhỏ hơn `KB_MIN_SCORE=0.2`, `search_knowledge` trả về `{"found": false, "results": []}`; LLM bắt buộc nói câu từ chối chuẩn và gợi ý người dùng hỏi chủ đề học vụ khác.
- **Xử lý câu mơ hồ / lỗi STT:** Khi STT nhận dạng sai hoặc câu không rõ ý, prompt hướng dẫn hỏi lại ngắn gọn để xác nhận (hoặc suy luận truy vấn đúng chủ đề nếu ngữ cảnh rõ).
- **An toàn dữ liệu và log:** `.env` và `logs/*` nằm trong `.gitignore`; `TranscriptLogger` chỉ ghi văn bản lượt thoại và mốc thời gian latency, tuyệt đối không ghi audio, không ghi API key hay thông tin cá nhân nhạy cảm.

## 4. Thí nghiệm tuning

Đo latency tự động bằng `TurnLatencyObserver` (`UserStoppedSpeakingFrame` → `BotStartedSpeakingFrame`) và tổng hợp bằng lệnh `voice-agent latency`. Các cấu hình #1, #2, #3 được hỏi cùng **5 câu cố định** (4 câu học vụ trong phạm vi + 1 câu ngoài phạm vi về ký túc xá).

| # | Thay đổi so với baseline | Latency TB (s) | p90 (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`: `STT=gpt-4o-transcribe`, `VAD_STOP=0.2`, `LLM=gpt-4.1-mini`, `MAX_TOKENS=300`, `VOICE=marin`) | 1.902 | 2.430 | 0 (14 lượt; CP1 có 2 lượt ngắt) | 2 / 14 | Phản hồi nhanh nhất nhưng `gpt-4o-transcribe` + `VAD=0.2s` liên tục nhận nhầm sang tiếng Thái, Đức, Trung, Na Uy, Ireland khi audio ngắn hoặc lẫn tiếng Anh |
| 1 | `STT_MODEL=whisper-1`, `VAD_STOP_SECS=0.6` | 3.432 | 4.203 | 0 | 5 / 5 | Hết hẳn lỗi nhảy ngôn ngữ, trả lời chuẩn 5/5 (kể cả khi nhầm *"tín chỉ"* → *"tiến sĩ"*). Đổi lại độ trễ cao nhất (~3.43s) và giọng `marin` lên xuống thất thường |
| 2 | Giữ `whisper-1`; `VAD_STOP_SECS=0.5`, `VAD_CONFIDENCE=0.8`, `LLM_MAX_TOKENS=150`, `TTS_VOICE=cedar` + chỉnh `TTS_INSTRUCTIONS` | 3.087 | 3.794 | 0 | 5 / 5 | Giảm 0.345s TB và 0.409s p90 so với #1; câu trả lời súc tích, đúng 5/5 dù STT nghe nhầm một số âm (*"phút khảo"*, *"Z học bỏng"*). Giọng `cedar` ổn định hơn `marin` |
| 3 | Giữ #2; đổi `LLM_MODEL=gpt-4o-mini`, `TTS_SPEED=1.05` | 3.372 | 3.837 | 0 | 5 / 5 | Vẫn đúng 5/5 và tốc độ đọc mượt hơn nhẹ, nhưng `gpt-4o-mini` chậm hơn `gpt-4.1-mini` (~0.285s TB), đồng thời câu học bổng bị cắt thiếu tiêu chí loại giỏi ở ngưỡng 150 tokens |

*(Ghi chú bổ sung: thử nghiệm nhanh `LLM_MODEL=gpt-4.1-nano` không phản hồi vì tài khoản OpenAI API hiện tại không mở quyền truy cập model này — đã xác minh qua `/v1/models` nên chuyển sang so sánh `gpt-4o-mini` ở #3.)*

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#7e57c2"}}}}%%
xychart-beta
    title "Latency trung bình (mean) theo cấu hình (s)"
    x-axis ["#0 baseline", "#1 whisper+0.6s", "#2 chốt", "#3 4o-mini"]
    y-axis "giây" 0 --> 4
    bar [1.902, 3.432, 3.087, 3.372]
```

**Kết luận cấu hình chốt và trade-off:** Chọn **Cấu hình #2** (`STT_MODEL=whisper-1`, `LLM_MODEL=gpt-4.1-mini`, `LLM_MAX_TOKENS=150`, `TTS_VOICE=cedar`, `TTS_SPEED=1.0`, `VAD_STOP_SECS=0.5`, `VAD_CONFIDENCE=0.8`). Dù chậm hơn bản baseline khoảng 1.18s do chuyển sang `whisper-1` và tăng thời gian chờ im lặng từ `0.2s` lên `0.5s`, đánh đổi này hoàn toàn xứng đáng vì đưa độ chính xác từ `2/14` (lỗi STT nhảy ngôn ngữ nghiêm trọng) lên `5/5` (100%), không bị cắt lời, và nhanh hơn cả #1 (`-0.345s`) lẫn #3 (`-0.285s`). Về hiện tượng giọng TTS đôi lúc thay đổi ngữ điệu nhẹ giữa các câu, nguyên nhân kiến trúc là `OpenAIRealtimeTTSService` tổng hợp từng câu độc lập song song (`conversation: "none"`), nên giữ `LLM_MAX_TOKENS=150` và `voice=cedar` giúp giảm số câu và giữ giọng đều nhất có thể.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự theo mẫu chuẩn và gợi ý hỏi chủ đề học vụ khác | Đã kiểm tra: từ chối đúng các câu giá vàng, thời tiết, giờ đóng cổng / nội quy ký túc xá, quy chế trường FPT |
| STT nghe sai / câu mơ hồ | LLM tự khôi phục truy vấn nếu đủ ngữ cảnh; nếu vô nghĩa thì hỏi lại ngắn gọn bằng tiếng Việt | Đã kiểm tra: nghe nhầm *"tín chỉ"* → *"tiến sĩ"*, *"xét học bổng"* → *"Z học bỏng"* vẫn tra đúng; câu nhiễu ngôn ngữ lạ bot hỏi lại rõ ràng |
| Người dùng ngắt lời | Dừng phát âm thanh ngay (`ALLOW_INTERRUPTIONS=true`) và nghe câu mới | Đã kiểm tra trong CP1 (`"interrupted": true` ở `transcript-371b217a.jsonl`) và kiểm tra lại trong video demo |
| Provider lỗi 401/429/timeout hoặc model không hỗ trợ | Kiểm tra sớm bằng `voice-agent check --online`; lỗi runtime ghi rõ trong log terminal | Đã kiểm tra: `voice-agent check --online` xác nhận key hợp lệ (HTTP 200); ghi nhận trường hợp `gpt-4.1-nano` không có trên tài khoản |
| Người dùng im lặng lâu | Bot giữ kết nối yên lặng, không tự phát ngôn (timeout mặc định 300s của `PipelineWorker`) | Đã quan sát trong các khoảng nghỉ giữa các lượt hỏi |

## 6. Reproducibility

- **Môi trường:** Windows 11, Python `3.12.10` (`.venv`), `pipecat-ai==1.18.0`, `openai==3.67.0`, `onnxruntime==1.32.0`, `pytest==8.4.2`, `ruff==0.17.7`.
- **Mạng & phần cứng:** Chạy local qua WebRTC (`http://localhost:7860/client`) trên trình duyệt Chrome/Edge, kết nối Wi-Fi cá nhân tới OpenAI API.
- **Lệnh kiểm tra và chạy:**
  ```powershell
  .\.venv\Scripts\voice-agent.exe check --online
  .\.venv\Scripts\voice-agent.exe eval
  .\.venv\Scripts\voice-agent.exe run
  .\.venv\Scripts\voice-agent.exe latency logs/transcript-*.jsonl
  ```
- **Cấu hình chốt trong `.env` (khác với `.env.example`):**
  - `AGENT_NAME=Trợ lý Học vụ`
  - `AGENT_GREETING=Xin chào, mình là Trợ lý Học vụ của Phòng Đào tạo. Bạn cần hỏi thông tin gì về quy chế học tập hay thủ tục sinh viên?`
  - `AGENT_PERSONA=Bạn là cán bộ tư vấn học vụ thân thiện, rõ ràng, trả lời ngắn gọn và chính xác theo quy chế đào tạo.`
  - `STT_MODEL=whisper-1`
  - `LLM_MODEL=gpt-4.1-mini`
  - `LLM_MAX_TOKENS=150`
  - `TTS_VOICE=cedar`
  - `TTS_INSTRUCTIONS=Đọc bằng tiếng Việt chuẩn, giọng đều, bình tĩnh, rõ ràng, không lên xuống đột ngột.`
  - `VAD_STOP_SECS=0.5`
  - `VAD_CONFIDENCE=0.8`
