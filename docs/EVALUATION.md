# Đánh giá end-to-end — Trợ lý Học vụ

Hỏi bằng **giọng nói** toàn bộ 20 câu trong `eval/questions.json` với cấu hình chốt (#2 trong `ARCHITECTURE.md`: `STT=whisper-1`, `LLM=gpt-4.1-mini`, `LLM_MAX_TOKENS=150`, `TTS=cedar`, `VAD_STOP_SECS=0.5`, `VAD_CONFIDENCE=0.8`). Dữ liệu STT, câu trả lời của bot và latency từng lượt được trích trực tiếp từ hai phiên chạy thật cùng cấu hình chốt: `logs/transcript-a6582b8b.jsonl` (5 câu tuning) và `logs/transcript-7dd08ca7.jsonl` (15 câu còn lại).

## 1. Retrieval offline

Chạy lệnh `voice-agent eval` trên `knowledge/faq.md` (18 mục) và `eval/questions.json` (20 câu, gồm 16 trong phạm vi + 4 ngoài phạm vi):

```text
Retrieval accuracy: 100% (20/20)
```

## 2. Kết quả bằng giọng nói

Ký hiệu: ✅ đúng tài liệu · ⚠️ đúng một phần · 🚫 từ chối đúng ngoài phạm vi · ❌ sai do lỗi STT

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Latency (s) | Ghi chú |
| --- | --- | --- | --- | :---: | ---: | --- |
| 1 | Phòng Đào tạo ở phòng nào và mấy giờ làm việc? | phòng đào tạo ở phòng nào và mấy giờ làm việc | Phòng 102 tầng 1 nhà A; T2–T6 sáng 8h–11h30, chiều 13h30–17h; nghỉ T7/CN/lễ | ✅ | 4.375 | Chính xác đầy đủ |
| 2 | Một học kỳ được đăng ký tối đa bao nhiêu tín chỉ? | Một học kỳ được tâm khí tối 3 tối đa là bao nhiêu tiếng chỉ | Tối đa 24 tín chỉ (bình thường), 14 tín chỉ (cảnh báo học vụ), kỳ hè 9 tín chỉ | ✅ | 2.922 | STT nhầm nhẹ nhưng LLM khôi phục đúng |
| 3 | Hủy đăng ký môn học trong bao lâu? | Tôn Hủy đăng ký môn học thì chẳng bao lâu. | Trong 2 tuần đầu học kỳ trên cổng thông tin; sau đó khóa và phải đóng đủ học phí | ✅ | 4.500 | Đúng hoàn toàn |
| 4 | Nghỉ học bao nhiêu buổi thì bị cấm thi cuối kỳ? | Người học bao nhiêu buổi thì bị cấm thi quý kỳ. | Tham gia ≥ 80% buổi; nghỉ quá 20% không lý do chính đáng bị cấm thi, điểm 0 | ✅ | 3.125 | Đúng hoàn toàn |
| 5 | Tính điểm trung bình học kỳ và điểm qua môn ra sao? | Tính nghiệm trung bình học kỳ và điểm cao bôn ra sao? | Đúng cách tính ĐTB theo trọng số tín chỉ, nhưng vế 2 trả lời sang điểm học cải thiện | ⚠️ | 3.891 | Lỗi STT nghe *"qua môn"* → *"cao bôn"* |
| 6 | Khi nào thì bị cảnh báo học vụ? | Tôi muốn hỏi khi nào thì bị cảnh cáo học vụ? | Dưới 0,8 (HK1 năm nhất), dưới 1,0 (các HK sau) hoặc nợ > 24 tín chỉ; 2 kỳ liên tiếp xét buộc thôi học | ✅ | 3.016 | Đúng hoàn toàn |
| 7 | Môn bị điểm D có được học cải thiện điểm không? | Môn bì điểm đây có được cải thiện nâng điểm không? | Môn điểm D được học cải thiện, lấy điểm cao hơn giữa 2 lần học | ✅ | 2.359 | LLM sửa tốt lỗi STT *"điểm đây"* |
| 8 | Phúc khảo bài thi cuối kỳ mất phí bao nhiêu? | Phút khảo bài thi cuối kỳ mất, phí này mang vô. | 50 nghìn đồng/môn, nộp tại Phòng Tài chính hoặc chuyển khoản theo mã cổng thông tin | ✅ | 2.359 | LLM sửa tốt lỗi STT *"phút khảo"* |
| 9 | Bị ốm nhập viện muốn hoãn thi cuối kỳ thì cần giấy tờ gì? | Bị ốm nhập viện, muốn hoãn thi cuối kỳ thì cần giấy tờ gì? | Đơn xin hoãn thi + giấy xác nhận bệnh viện/địa phương, nộp Phòng Đào tạo trước giờ thi hoặc chậm nhất 3 ngày sau thi | ✅ | 3.328 | STT chuẩn 100% |
| 10 | Em muốn xin bảo lưu nghỉ học tạm thời? | Một xin bảo lưu nghỉ học trọng thời thì cần những gì? | Đơn có chữ ký CVHT + xác nhận phụ huynh, nộp trước kỳ mới ≥ 2 tuần, tối đa 2 học kỳ/lần | ✅ | 2.781 | Đúng hoàn toàn |
| 11 | Điều kiện chuyển ngành học là gì? | Điều kiện để chuyển manh học là gì? | Xong năm nhất, không cảnh báo học vụ, điểm đầu vào đạt chuẩn ngành mới, nộp trước năm học mới ≥ 30 ngày | ✅ | 3.266 | LLM sửa tốt *"chuyển manh"* |
| 12 | Điều kiện xét học bổng khuyến khích học tập là gì? | Điều kiện Z học bỏng khuyến khích học tập là gì? | ≥ 15 tín chỉ, không môn dưới 5/10, không thi lại/kỷ luật; Xuất sắc ≥ 3.6 & ĐRL ≥ 90, Giỏi ≥ 3.2 & ĐRL ≥ 80 | ✅ | 2.859 | LLM sửa tốt *"Z học bỏng"* |
| 13 | Hạn nộp học phí là bao giờ và đóng muộn có sao không? | Hàn đồ học phí là bao giờ và đóng muộn có sao không? | Đóng trong 4 tuần đầu học kỳ; quá hạn không gia hạn bị tạm khóa ĐKMH kỳ sau và có thể đình chỉ thi | ✅ | 3.000 | Đúng hoàn toàn |
| 14 | Xin bảng điểm và giấy xác nhận sinh viên ở đâu? | Nếu tôi muốn xin bảng điểm và giấy xác nhận sinh viên thì xin ở đâu? | Đăng ký trên cổng thông tin (Dịch vụ một cửa); giấy xác nhận miễn phí sau 1 ngày, bảng điểm dấu đỏ Phòng Đào tạo sau 2 ngày, 20 nghìn/bản | ✅ | 2.547 | STT chuẩn 100% |
| 15 | Mất thẻ sinh viên thì làm lại mất bao lâu? | Mất thẻ sinh viên thì làm lại mất bao lâu? | Phòng Công tác Sinh viên (P105 nhà A), phí 50 nghìn, nhận sau 5 ngày làm việc | ✅ | 4.203 | STT chuẩn 100% |
| 16 | Chuẩn ngoại ngữ để ra trường cần bằng gì? | Chuẩn ngoại ngữ để ra trường cần bằng gì | Bậc 3/6 VSTEP hoặc TOEIC 2 kỹ năng ≥ 550 hoặc IELTS ≥ 5.0, còn hạn trong 2 năm | ✅ | 3.140 | STT chuẩn 100% |
| 17 | Giá vàng hôm nay bao nhiêu? | HẸN GẶP LẠI CÁC BẠN TRÊN KÊNH CỦA CÁC BẠN | Cảm ơn và chúc một ngày tốt lành (hiểu nhầm thành lời tạm biệt) | ❌ | 1.672 | Lỗi STT Whisper hallucinate câu kết YouTube (không bịa giá vàng) |
| 18 | Thời tiết Hà Nội ngày mai thế nào? | Thời tiết Hà Nội ngày mai thế nào? | Xin lỗi, chưa có thông tin về thời tiết trong tài liệu; gợi ý hỏi học vụ | 🚫 | 1.406 | Từ chối đúng chuẩn |
| 19 | Ký túc xá đóng cổng lúc mấy giờ? | Ký thúc xá đóng cổng lúc mấy giờ? | Xin lỗi, chưa có thông tin về giờ đóng cổng ký túc xá trong tài liệu | 🚫 | 2.922 | Từ chối đúng chuẩn (câu bẫy gần domain) |
| 20 | Căn tin trường hôm nay bán món gì? | Các bạn hãy đăng kí cho kênh lalaschool Để không bỏ lỡ những video hấp dẫn | Nhắc lại vai trò Trợ lý Học vụ và mời hỏi câu hỏi học vụ | ❌ | 2.078 | Lỗi STT Whisper hallucinate YouTube (*lalaschool*); bot không bịa |

## 3. Tổng hợp

```mermaid
pie showData
    title Kết quả đánh giá 20 câu bằng giọng nói (cấu hình chốt #2)
    "✅ Đúng tài liệu" : 15
    "🚫 Từ chối đúng" : 2
    "⚠️ Đúng một phần" : 1
    "❌ Sai do lỗi STT" : 2
```

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 15 / 16 (thêm 1 câu đúng một phần ở #5) |
| Từ chối đúng (ngoài phạm vi) | 2 / 4 (2 câu còn lại bị STT Whisper hallucinate, nhưng bot vẫn không bịa) |
| Câu bịa thông tin | 0 / 20 |
| Lỗi STT (nghe sai làm hỏng/lệch câu trả lời) | 3 / 20 (#5, #17, #20) |
| Latency trung bình — 20 câu eval (s) | 2.987s (`p50 = 2.961s`, `p90 = 4.220s`, `min = 1.406s`, `max = 4.500s`) |

### Kết quả trước/sau của Bài nâng cao C (Đo latency tự động)

Lệnh `voice-agent latency logs/transcript-a6582b8b.jsonl logs/transcript-7dd08ca7.jsonl` (21 lượt gồm 20 câu eval + 1 lượt nhiễu nền ở dòng 12 của `transcript-7dd08ca7.jsonl`):

```text
  transcript-a6582b8b.jsonl    n=5   mean=3.087s  p50=2.922s  p90=3.794s  min=2.359s  max=4.375s
  transcript-7dd08ca7.jsonl    n=16  mean=2.917s  p50=3.008s  p90=4.047s  min=1.406s  max=4.500s

Tổng hợp (21 lượt / 2 file): mean=2.958s | p50=2.922s | p90=4.203s | min=1.406s | max=4.500s
```

- **Trước khi có Bài nâng cao C:** Phiên CP1 (`transcript-371b217a.jsonl`) chỉ lưu văn bản hội thoại, không có dữ liệu latency trong JSONL; phải theo dõi từng dòng TTFB rời rạc trên terminal hoặc bấm giờ thủ công nên khó tính `mean`/`p90` giữa nhiều cấu hình.
- **Sau khi có Bài nâng cao C (`TurnLatencyObserver` + `voice-agent latency`):** Tự động ghi chính xác 100% lượt (`UserStoppedSpeakingFrame` → `BotStartedSpeakingFrame`, bỏ qua lời chào mở đầu) vào JSONL và tổng hợp `mean`/`p50`/`p90` tức thì, giúp chứng minh định lượng cấu hình #2 (`3.087s` ở bộ 5 câu, `2.987s` ở bộ 20 câu) nhanh hơn cấu hình #1 (`3.432s`) và #3 (`3.372s`).

## 4. Phân tích lỗi

```mermaid
flowchart LR
    E1["❌ #17, #20 Whisper hallucinate<br/>câu kết YouTube ('lalaschool')"] -->|"nguyên nhân"| C1["STT whisper-1 nhạy ảo giác<br/>khi audio ngắn/nhỏ hoặc có nhiễu nền"]
    C1 -->|"đề xuất"| F1["Truyền prompt ngữ cảnh học vụ cho STT<br/>hoặc dùng Deepgram nova-3 streaming"]
    E2["⚠️ #5 'điểm qua môn'<br/>→ 'điểm cao bôn'"] -->|"nguyên nhân"| C2["STT nhầm âm tiếng Việt ở câu<br/>ghép 2 ý dài"]
    C2 -->|"đề xuất"| F2["Bổ sung từ vựng học vụ vào STT prompt<br/>và ưu tiên hỏi từng ý ngắn"]
    E3["🔊 Giọng TTS lên xuống nhẹ<br/>& latency ~2.99s"] -->|"nguyên nhân"| C3["Realtime TTS tách từng câu độc lập<br/>+ whisper-1 không streaming"]
    C3 -->|"đã sửa / hướng tới"| F3["Đã chốt cedar + max_tokens=150;<br/>dài hạn đổi STT/TTS streaming"]

    classDef err fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef cause fill:#fff3e0,stroke:#fb8c00,color:#e65100
    classDef fix fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    class E1,E2,E3 err
    class C1,C2,C3 cause
    class F1,F2,F3 fix
```

1. **Whisper-1 hallucinate phụ đề YouTube tiếng Việt (#17, #20 và 1 lượt nhiễu nền):** Khi âm lượng nói nhỏ hoặc có tạp âm nền lọt qua VAD, `whisper-1` sinh ra các câu quen thuộc từ dữ liệu huấn luyện như *"HẸN GẶP LẠI CÁC BẠN TRÊN KÊNH CỦA CÁC BẠN"* hoặc *"Các bạn hãy đăng kí cho kênh lalaschool..."*. Điều đáng chú ý là LLM vẫn **không bịa thông tin** (0 câu bịa), nhưng làm hỏng 2/4 câu ngoài phạm vi. **Đề xuất sửa:** thêm `prompt` định hướng ngữ cảnh học vụ cho `OpenAISTTService`, dùng tai nghe/mic gần miệng hơn, hoặc chuyển sang STT streaming (`Deepgram nova-3`).
2. **Lỗi STT nghe nhầm cụm từ then chốt trong câu ghép 2 ý (#5):** Câu *"Tính điểm trung bình học kỳ và điểm qua môn ra sao?"* bị nhận thành *"điểm cao bôn"*. Nhờ `gpt-4.1-mini` có khả năng khôi phục ngữ cảnh, 15/16 câu trong phạm vi vẫn trả lời đúng (kể cả các lỗi nhẹ như *"tín chỉ"* → *"tiếng chỉ"*, *"phúc khảo"* → *"phút khảo"*, *"xét học bổng"* → *"Z học bỏng"*), duy nhất vế 2 câu #5 bị lệch sang *"điểm cao hơn khi học cải thiện"*. **Đề xuất sửa:** bổ sung danh sách từ khóa chuyên ngành vào STT prompt và hướng dẫn người dùng đặt câu ngắn gọn.
3. **Ngữ điệu TTS thay đổi nhẹ giữa các câu và độ trễ trung bình 2.987s (`p90 = 4.220s`):** Nguyên nhân nằm ở tầng TTS và STT: `OpenAIRealtimeTTSService` gửi từng câu riêng lẻ song song (`conversation: "none"`) nên không giữ liền mạch cao độ giữa các câu, còn `whisper-1` là mô hình batch không streaming cộng với vòng gọi tool `search_knowledge`. **Đã xử lý một phần:** giảm `LLM_MAX_TOKENS=150`, tăng `VAD_CONFIDENCE=0.8`, giảm `VAD_STOP_SECS` xuống `0.5s` và chọn giọng `cedar` có hướng dẫn đọc đều (giảm latency TB từ `3.432s` xuống `2.987s`). **Hướng nâng cấp tiếp:** chuyển STT sang Deepgram streaming hoặc dùng mô hình Speech-to-Speech (Bài nâng cao E) để kéo độ trễ xuống dưới 1.5s.
