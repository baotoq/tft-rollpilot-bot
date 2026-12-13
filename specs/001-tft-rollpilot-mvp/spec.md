# Feature Specification: TFT RollPilot MVP

**Feature Branch**: `codex/001-tft-rollpilot-mvp`  
**Created**: 2026-12-13  
**Status**: Draft  
**Input**: “mvp cho tft roll pilot”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Kiểm tra năm ô cửa hàng từ ảnh đã lưu (Priority: P1)

Người chơi đưa ảnh chụp toàn màn hình TFT Mobile đã lưu để biết tướng nào đang xuất hiện và đối chiếu từng kết quả với ảnh gốc.

**Why this priority**: Kết quả có vị trí rõ ràng giúp người chơi kiểm tra dữ liệu dùng để quyết định roll.

**Independent Test**: Dùng ảnh đã gán nhãn theo từng ô, đối chiếu vị trí và trạng thái của cả năm ô với ảnh gốc. Có thể kiểm tra luồng này khi thiết bị Android đã ngắt kết nối.

**Acceptance Scenarios**:

1. **Given** ảnh 1280 × 720 có năm ô cửa hàng hiển thị rõ, **When** người chơi yêu cầu đọc cửa hàng, **Then** hệ thống trả năm kết quả theo thứ tự từ trái sang phải, mỗi kết quả chỉ rõ vùng ảnh gốc và tên tướng hoặc trạng thái ô trống đã xác nhận.
2. **Given** cửa hàng vẫn định vị được nhưng một ô bị che hoặc mờ, **When** người chơi yêu cầu đọc cửa hàng, **Then** hệ thống vẫn trả kết quả theo đúng thứ tự và đánh dấu ô đó là “Chưa xác định”.
3. **Given** ảnh sai kích thước, tệp ảnh không đọc được hoặc ảnh không định vị được cửa hàng, **When** người chơi yêu cầu đọc cửa hàng, **Then** hệ thống báo đúng loại lỗi và không đưa ra khuyến nghị.

### User Story 2 - Quyết định có nên roll tiếp (Priority: P1)

Người chơi cung cấp danh sách tướng đang tìm và nhận khuyến nghị roll hoặc dừng cho cửa hàng hiện tại, kèm lý do để tự quyết định thao tác trong game.

**Why this priority**: Người chơi cần biết khi nào đã thấy tướng mục tiêu và khi nào cần kiểm tra lại ảnh trước khi roll.

**Independent Test**: Đưa trực tiếp năm kết quả ô và danh sách mục tiêu vào bước ra quyết định. Kiểm chứng các kết quả Dừng, Roll tiếp và Chưa đủ thông tin khi không cung cấp ảnh và không kết nối thiết bị.

**Acceptance Scenarios**:

1. **Given** ít nhất một ô chứa tướng mục tiêu, **When** hệ thống đánh giá kết quả, **Then** hệ thống trả “Dừng” và chỉ rõ tất cả các ô đã khớp, kể cả khi có ô khác chưa xác định.
2. **Given** cả năm ô đều đã xác định và không có tướng mục tiêu, **When** hệ thống đánh giá kết quả, **Then** hệ thống trả “Roll tiếp” và cho biết đã kiểm tra đủ năm ô.
3. **Given** chưa thấy tướng mục tiêu và ít nhất một ô chưa xác định, **When** hệ thống đánh giá kết quả, **Then** hệ thống trả “Chưa đủ thông tin” và chỉ rõ các ô cần kiểm tra lại.
4. **Given** danh sách mục tiêu thiếu, rỗng hoặc chứa tên ngoài danh mục được hỗ trợ, **When** người chơi yêu cầu khuyến nghị, **Then** hệ thống báo lỗi danh sách và cho biết tên không hợp lệ nếu có.
5. **Given** một ảnh đã lưu hợp lệ và danh sách mục tiêu hợp lệ, **When** người chơi yêu cầu phân tích và nhận khuyến nghị, **Then** hệ thống trả kết quả từng ô và khuyến nghị tương ứng trong cùng một lần xử lý, kể cả khi thiết bị Android đã ngắt kết nối.

### Edge Cases

- Một tướng mục tiêu có thể xuất hiện ở nhiều ô. Kết quả nêu từng vị trí khớp.
- Ô trống đã xác nhận được tính là ô đã xác định. Ô bị che, mờ hoặc có tướng không nhận diện được có trạng thái “Chưa xác định”.
- Ảnh đúng kích thước nhưng đang hiển thị màn hình khác hoặc thiếu vùng cửa hàng nhận lỗi “Không định vị được cửa hàng”.
- Tên mục tiêu trùng nhau sau khi chuẩn hóa được tính như một mục tiêu. Khác biệt về chữ hoa, chữ thường và khoảng trắng ở hai đầu tên không làm thay đổi kết quả.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Hệ thống PHẢI nhận ảnh TFT Mobile đã lưu ở độ phân giải ngang 1280 × 720 px và phân biệt ba lỗi đầu vào: tệp không đọc được, sai kích thước và không định vị được cửa hàng. Đầu vào lỗi không sinh khuyến nghị.
- **FR-002** — Khi định vị được cửa hàng, hệ thống PHẢI trả đúng năm ô, đánh số 1–5 từ trái sang phải, và cung cấp vùng tương ứng trên ảnh gốc cho từng ô.
- **FR-003** — Mỗi ô PHẢI mang đúng một trạng thái: tên tướng đã nhận diện, ô trống đã xác nhận hoặc “Chưa xác định”.
- **FR-004** — Người chơi PHẢI có thể đọc kết quả từng ô mà chưa cần danh sách mục tiêu. Để nhận khuyến nghị, người chơi PHẢI cung cấp ít nhất một tên tướng thuộc danh mục được hỗ trợ. Hệ thống PHẢI so khớp tên sau khi bỏ khoảng trắng hai đầu và bỏ qua chữ hoa, chữ thường, đồng thời chỉ rõ các tên ngoài danh mục khi báo lỗi.
- **FR-005** — Nếu tìm thấy ít nhất một tướng mục tiêu, hệ thống PHẢI trả “Dừng” và liệt kê các ô khớp. Nếu không có ô khớp và cả năm ô đều đã xác định, hệ thống PHẢI trả “Roll tiếp”. Nếu không có ô khớp và có ô chưa xác định, hệ thống PHẢI trả “Chưa đủ thông tin” và liệt kê các ô chưa xác định.
- **FR-006** — Với một ảnh và danh sách mục tiêu hợp lệ, hệ thống PHẢI cung cấp năm kết quả ô và khuyến nghị trong cùng một lần xử lý. Luồng ảnh đã lưu PHẢI chạy được khi không kết nối Android và tuyệt đối không gửi thao tác đến thiết bị.
- **FR-007** — Bước ra quyết định PHẢI kiểm thử được chỉ với năm kết quả ô và danh sách mục tiêu, độc lập với ảnh và thiết bị.
- **FR-008** — Nghiệm thu PHẢI đối chiếu vị trí, trạng thái và tên tướng của cả năm ô với nhãn trên bộ ảnh lưu trước khi thử trên Android. Lần xác nhận trực tiếp dùng cùng độ phân giải và ghi lại cấu hình thiết bị, độ phân giải cùng kết quả đối chiếu.

### Key Entities *(include if feature involves data)*

- **Ảnh cửa hàng** — Ảnh chụp TFT Mobile đã lưu, có kích thước và năm vùng cửa hàng cần đối chiếu.
- **Kết quả ô** — Số thứ tự, vùng trên ảnh gốc và trạng thái nhận diện, kèm tên nếu nhận diện được tướng.
- **Danh sách mục tiêu** — Các tên tướng người chơi muốn tìm trong lượt phân tích.
- **Khuyến nghị** — Kết quả Dừng, Roll tiếp hoặc Chưa đủ thông tin, kèm lý do và các ô liên quan.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Trên ít nhất 30 ảnh cửa hàng đã lưu, gán nhãn và dành riêng cho nghiệm thu, 100% ảnh có đủ năm kết quả gắn đúng ô theo thứ tự. Ít nhất 95% số ô có tướng trong danh mục và hiển thị rõ được nhận diện đúng tên. 100% số ô trống đã xác nhận và ô không thể đọc có đúng trạng thái tương ứng.
- **SC-002** — 100% ca quyết định dựng sẵn cho kết quả và lý do đúng, gồm có mục tiêu, có mục tiêu kèm ô chưa xác định, đủ năm ô nhưng không có mục tiêu và thiếu thông tin khi không có mục tiêu. Mỗi loại lỗi đầu vào trong FR-001 và FR-004 có ít nhất một ca nghiệm thu và không sinh khuyến nghị.
- **SC-003** — Ít nhất 95% lượt phân tích ảnh hợp lệ trên cấu hình nghiệm thu trả năm kết quả ô và khuyến nghị trong vòng 3 giây kể từ lúc gửi đủ ảnh và danh sách mục tiêu.
- **SC-004** — Ít nhất 4 trong 5 người thử lần đầu đối chiếu đúng ô liên quan và giải thích đúng lý do của cả ba kết quả Dừng, Roll tiếp và Chưa đủ thông tin mà không cần hướng dẫn trực tiếp.
- **SC-005** — Sau khi đạt nghiệm thu trên ảnh đã lưu, hoàn tất một lần xác nhận trên thiết bị hoặc trình giả lập Android với ít nhất ba ảnh cửa hàng hợp lệ. Cả ba ảnh có đủ năm ô đúng thứ tự và khuyến nghị khớp với kết quả đối chiếu thủ công.

## Assumptions

- Chọn 1280 × 720 px, màn hình ngang, làm cấu hình nghiệm thu duy nhất cho MVP. Ảnh hợp lệ là ảnh chụp toàn màn hình, không cắt hoặc đổi kích thước.
- MVP hỗ trợ một bộ tướng và một ngôn ngữ hiển thị. Nghiệm thu cần ghi rõ phiên bản TFT Mobile, bộ tướng, ngôn ngữ, danh mục tên được hỗ trợ và các ảnh dùng cho từng nhóm ca.
- Bộ ảnh nghiệm thu bao phủ cửa hàng đọc rõ, ô trống xác nhận được, ô chưa xác định, tướng mục tiêu lặp lại, ảnh sai độ phân giải, ảnh không có cửa hàng và tệp không đọc được. Hạng mục SC-001 dùng nhóm ảnh hợp lệ định vị được cửa hàng.
- Phạm vi sản phẩm kết thúc ở khuyến nghị cho một trạng thái cửa hàng. Người chơi tự bấm roll hoặc mua tướng. Chụp trực tiếp phục vụ xác nhận trên Android. Tự thao tác, chạy liên tục trong trận, quản lý vàng, xây đội hình và hỗ trợ nhiều độ phân giải nằm ngoài MVP.
