# Kịch bản bộ phát triển v3 (4 chủ đề) — hướng dẫn cho chủ dự án

Hạn: xong trước **15/11/2026** để thu âm cuối tuần. Một giọng (bạn), đọc cả hai bên của mỗi cuộc trò chuyện.

## Nội dung

| Tệp | Chủ đề | Thể loại (dt.py) | Câu vi / en |
|---|---|---|---|
| topic1.md | Họp đồng bộ dự án IT (Linh ∥ Mark) | work | 45 / 46 |
| topic2.md | Quầy lễ tân khách sạn (Thảo ∥ bà Hayes) | conversation | 42 / 38 |
| topic3.md | Hai người bạn bàn chuyện cuối tuần (Minh ∥ Sam) | conversation | 47 / 44 |
| topic4.md | Buổi nói chuyện về lưu trữ năng lượng mặt trời (Hoa ∥ Rivera) | lecture | 36 / 46 |

Chủ đề 4 là bài giảng nên phần tiếng Việt (người dẫn chương trình) vẫn ít hơn tiếng Anh; đã thêm câu cho Hoa để hướng vi→en đỡ mỏng.

Tất cả nhân vật, số liệu, tổ chức đều hư cấu.

## Cách đọc và sửa

- Mỗi lượt: `## t1-01 · vi · Linh` (mã lượt · ngôn ngữ nói · người nói), rồi các câu `N. câu nguồn || bản dịch tham chiếu`.
- `terms:` là thuật ngữ cần dịch nhất quán, các cách dịch chấp nhận được cách nhau bằng `/`.
- Bản dịch tham chiếu do tôi soạn nháp (không dùng envit5 hay OPUS). Bạn **sửa trực tiếp** phần sau `||`.
- `||*` đánh dấu **câu nguồn** bạn tự viết lại (làm rõ 10/11/2026). Kết quả chốt: 36 câu nguồn tiếng Việt (chủ đề 1-2), không câu nguồn tiếng Anh. Bản dịch tham chiếu của **mọi** câu, kể cả sau `||*`, do AI soạn. Tập con này chỉ kiểm thiên lệch phong cách câu nguồn, không kiểm thiên lệch tham chiếu (`eval_protocol.md` mục 3).
- (Hướng dẫn cũ, giữ để tham khảo cho bộ kiểm tra) Khi viết bản dịch tham chiếu, viết như người Việt (hoặc Anh) thật sẽ nói trong tình huống đó, không dịch sát từng chữ: COMET so với tham chiếu, tham chiếu sách vở sẽ phạt bản dịch tự nhiên. Ví dụ: "Mình chuyển họp sang thứ Sáu được không?" tốt hơn "Bạn có phiền nếu chúng ta chuyển cuộc họp này sang thứ Sáu không?".
- Sửa **câu nguồn** thoải mái nếu nghe không tự nhiên khi bạn đọc; sửa luôn bản tham chiếu tương ứng.
- Đừng đổi tiêu đề `## tX-NN · ...` và đừng xóa `||`, công cụ đọc theo khuôn này.

Kiểm tra sau khi sửa:
```
python .reviews\tools\v3_script_tool.py check .plans\owner\v3_dev
```

## Cách thu âm

- Mỗi **lượt** là một mục thu (dt.py thu từng mục: Enter bắt đầu, Enter dừng). Đọc cả lượt liền một mạch, tốc độ tự nhiên, ngắt hơi ở dấu chấm như khi nói thật; đừng đọc từng câu rời.
- Đổi giọng/khẩu khí giữa các nhân vật một chút cho tự nhiên nhưng đừng diễn.
- Thu ở nơi yên tĩnh, cùng micro với bản 2.0 để so sánh công bằng. Ghi tên micro như các lần trước.
- Chia tập: cả 4 chủ đề là tập **phát triển** (split theo chủ đề qua `--split-file`). Hai chủ đề tập kiểm tra bạn tự viết sau, giữ kín.
- Chuyển kịch bản sang định dạng dt.py:
```
python .reviews\tools\v3_script_tool.py build .plans\owner\v3_dev <thư_mục_ra>
```
  Ra `topicN_turns.jsonl` (khóa đúng khuôn script của dt.py: sentence_id = mã lượt) và `sentences.jsonl` (mức câu, dùng để chấm), và `eval_sentences.jsonl` (đúng kiểu `text_eval_sentence` của hợp đồng 2.1.0: **tệp duy nhất đưa cho `bench text-eval`**).
- Đã kiểm trên Linux (09/11): hàm đọc kịch bản của dt.py (`load_script`) chấp nhận cả 4 tệp `topicN_turns.jsonl`, 20 mục mỗi tệp, 0 lỗi. Phần thu âm và `build-manifest` chưa chạy; bạn chạy `dt.py check-script` trên Windows trước khi thu. Nếu có gì bị từ chối, báo tôi.
