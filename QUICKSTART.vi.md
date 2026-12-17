# RollPilot 0.2.0rc8 · chạy thử offline

**Chưa phải GA.** Bản này phân tích ảnh đã lưu sau trận, không đăng nhập, không can thiệp game, không tự bấm roll. Không cần đưa ảnh cá nhân lên mạng.

## Arena mô phỏng · tự chơi hoặc tập từng vòng

1. Giải nén, mở Terminal tại thư mục chứa `play.py`. Với Python 3.12, chạy `python3 play.py` (Windows: `py -3.12 play.py`). Không cần cài thư viện. Nếu đã cài RollPilot RC8, dùng `rollpilot arena-live`.
2. Mở đường dẫn hiện trong Terminal trên **chính máy đó**. Chọn **Tập từng vòng**, tự đoán chi hay giữ mảnh rồi bấm **Vòng kế** để xem Pilot làm gì và vì sao.
3. Chọn **Tự chơi** hoặc **Tiếp tục** để xem trận chạy tự động. Có thể tạm dừng, đổi tốc độ hoặc chơi lại cùng seed. Bấm Ctrl+C trong Terminal để tắt hẳn.

Mỗi vòng chỉ được tính khi đến lượt. Đây là đấu trường hư cấu, không kết nối TFT. Mỗi lần chạy dùng một đường dẫn riêng trên `127.0.0.1`; chỉ mở một tab. [Chi tiết](docs/ARENA_LIVE.md)

## Nhập đội hình bằng form, không cần sửa JSON

Mở **RollPilot-RC7.html** bằng trình duyệt có JavaScript. Bản xem trước tệp có thể không chạy form. Chọn **Điền ví dụ → Đối chiếu sau trận** để xem một trận mẫu.

Với trận của bạn, chọn **Sửa đội hình → Nhập lại** nếu đang xem ví dụ. Điền đúng bản đã chơi, hạng cuối và xác nhận trận đã kết thúc ở Set 19. Nhập tên tiếng Anh, mỗi tướng một dòng. **Chưa rõ** là chưa ghi trang bị, **Không đồ** xác nhận không có đồ, **Nhập đồ** nhận tối đa 3 món cách nhau bằng dấu chấm phẩy (;).

Bản này chỉ hỗ trợ **Set 19 · 19.2 · en_US**. Mở **Nguồn & phiên bản** để xem dữ liệu tham khảo. **Xuất JSON** hiển thị bản ghi để bạn tự sao chép. Tệp không tự lưu; **Nhập lại** xoá dữ liệu trên form.

Tạo tệp mới từ mã nguồn nếu cần:

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot meta-form --html RollPilot-RC7.html
```

## Đối chiếu sau trận · TFT 19.2

Mở **meta-review/sample.html** trong gói RC6 để xem ví dụ giả lập, không phải dữ liệu của bạn.

Tạo bản sao của `examples/final-board-19.2.json`. Xóa dòng `"example": true,`, điền hạng cuối và tên tiếng Anh của các tướng trên bàn khi trận đã kết thúc. Không điền tên tài khoản. Bỏ trường `items` nếu không nhớ đồ; `[]` nghĩa là đã xác nhận không có đồ.

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot meta-review tran-da-xong.json --html doi-chieu.html --json
```

Mở **doi-chieu.html**. Số 3/3 chỉ nghĩa là trùng ba tên chủ lực, không phải xác suất thắng. Bản này chỉ có **Set 19 · 19.2 · en_US**; khác patch sẽ dừng, không tự lấy bản gần nhất. [Nguồn](docs/META_REVIEW.md)

## So sánh Tempo gốc với bản hạ dự trữ

Trong gói RC5, mở **tempo-study/report.html** để xem ngay. Chọn **Đổi thắng/thua** để xem seed 940078 ở vòng 6: bản thử thắng vòng đó nhưng về hạng 5, bản gốc về nhất. Trên **cùng 100 seed mới**, bản gốc thắng 18 trận, bản thử thắng 17 trận. Cả hai bị loại sớm 1 lần. **Giữ bản gốc**.

Để chạy lại từ mã nguồn, cài [uv](https://docs.astral.sh/uv/) rồi chạy trong thư mục có `pyproject.toml`:

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot tempo-ab --output tempo-study-new
```

Mở **tempo-study-new/report.html**. Có thể lọc theo thay đổi dự trữ, hành động hoặc kết quả về nhất. `matches.csv` và `decisions.jsonl` gồm cả 450 trận phát triển và 200 trận kiểm định. Không so trực tiếp với tỷ lệ RC4 vì khác seed. [Chi tiết](reports/tempo-ab.md).

## Thử ngay

Giải nén gói, vào thư mục mã nguồn. Cài [uv](https://docs.astral.sh/uv/) nếu máy chưa có. Chạy:

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot demo trial
```

Mở **trial/review.html**. Trên Mac: `open trial/review.html`. Dùng thư mục mới nếu chạy lần nữa. Ảnh mẫu là các hình tự tạo để kiểm tra phần mềm, **không phải tướng TFT**.

| Ô | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Kết quả | Trùng mục tiêu | Chưa rõ | Trống | Trùng mục tiêu | Khác |

## Mô phỏng một trận từ đầu đến cuối

```sh
uv run --locked rollpilot simulate --seed 42 --style expand --html replay.html
```

Mở **replay.html**. Tám đội hư cấu tự đấu, có mua mảnh, ghép đội, cân đối dự trữ và bị loại. Với seed 42 và `expand`, Pilot xếp **#1 sau 11 vòng**. Đổi `--style` sang `forge` (ưu tiên ghép) hoặc `tempo` (giữ nhịp); đổi seed để thử trận khác. Chọn tên file mới mỗi lần hoặc thêm `--json` để nhận dữ liệu. Đây là mô phỏng riêng, không phải bot chơi TFT thật. [Luật và nguồn tham khảo](docs/ARENA.md).

## Trình phát Arena v2 và 100 trận giữ riêng

```sh
uv run --locked rollpilot simulate --rules v2 --seed 42 --style tempo --player arena-monitor.html
uv run --locked rollpilot evaluate --output arena-v2-holdout
```

Mở **arena-monitor.html** để phát/tạm dừng, đổi tốc độ, bước vòng và xem HP, mảnh, quầy và bảng đấu. File chỉ phát lại một trận đã mô phỏng, không kết nối TFT. Mở **arena-v2-holdout/report.html** để xem số trận về nhất, Top 4, hạng trung bình và số lần bị loại trước hoặc vào cuối vòng 6. [Quy trình 100 seed giữ riêng](docs/ARENA_V2.md).

## So sánh ba hướng qua 600 trận mô phỏng

```sh
uv run --locked rollpilot benchmark --output arena-benchmark
```

Mở **arena-benchmark/report.html**. Có 120 seed phát triển và 80 seed giữ riêng. `matches.csv` lưu kết quả từng trận; `decisions.jsonl` lưu lý do, đội hình và chi tiêu theo vòng. Dùng thư mục mới khi chạy lại. [Quy trình và phép thử tiếp theo](docs/BENCHMARK.md). Không phải dữ liệu hoặc tỷ lệ thắng TFT.

## Thử với ảnh công khai cũ

Lệnh đầu tải ba ảnh hướng dẫn BlueStacks, kiểm tra mã SHA-256 rồi tạo hồ sơ riêng. Lệnh sau đọc một ảnh đã lưu. Chỉ dùng để minh họa: ảnh Set 3 đã qua cắt và đổi kích thước, không tính vào kiểm thử bản mới.

```sh
uv run --locked python scripts/prepare_public_shop_demo.py
uv run --locked rollpilot inspect reports/generated/public-shop/beginner.png --profile reports/generated/public-shop/profile.json
```

Kết quả: ô trống, Malphite, Graves, Zoe, chưa rõ. Không có ảnh của bên thứ ba trong gói tải về.

## Kiểm tra điều kiện phát hành

```sh
uv run --locked python scripts/release_check.py --json
```

Trạng thái hiện tại là **blocked**, mã thoát 1. Chưa có hồ sơ nhận diện và bộ ảnh gốc 1280 × 720 của cùng một bản TFT Mobile tiếng Anh đã kiểm chứng. Ít nhất 30 ảnh kiểm định phải khác các ảnh hiệu chỉnh. Còn cần 5 người thử lần đầu, 3 ảnh Android xác nhận sau kiểm định và rà soát đăng ký Riot trước phát hành cho người chơi. Xem `docs/RELEASE.md` và `reports/rc-verification.md`. Mã nguồn không tự xuất bản hoặc gửi ảnh đi.
