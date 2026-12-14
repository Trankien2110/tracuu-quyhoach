# Tra cứu quy hoạch — nhiều lớp

Trang bản đồ tra cứu quy hoạch một file `index.html`, dữ liệu trong `data/`. Chạy trên mọi máy chủ tĩnh (GitHub Pages, Netlify, IIS, Nginx…).

## Các lớp

| Nhóm | Lớp | Khóa |
|---|---|---|
| Quy hoạch tổng thể | QHTT trình (ảnh quét 55 tờ QH-06B) | có |
| | QHTT phê duyệt T4 (từ file KMZ) | có |
| | QHTT mới nhất · Giao thông · Đê · Đường sắt đô thị | có |
| Quy hoạch phân khu | QHPK đang xin ý kiến (16 phân khu) | có |
| Ranh giới, phân vùng | Ranh giới phân khu · Phân chia 9 cực · Ranh giới xã, phường | có |

Tất cả các lớp đều khóa bằng một mật khẩu chung (do chủ trang đặt). Trang hỏi mật khẩu khi mở, có thể ghi nhớ trên máy.
Dữ liệu khóa được mã hóa AES-GCM 256 bit, khóa suy từ mật khẩu bằng PBKDF2-SHA256 250.000 vòng; mật khẩu không nằm trong kho.

## Đăng lên GitHub Pages

1. Tạo kho mới trên GitHub, tải lên toàn bộ thư mục này (`index.html`, `data/`, `tools/`, `README.md`).
2. Vào **Settings → Pages**, mục *Build and deployment* chọn **Deploy from a branch**, nhánh `main`, thư mục `/ (root)`.
3. Sau 1–2 phút, mở `https://<tài-khoản>.github.io/<tên-kho>/`.

Dữ liệu khoảng 245 MB, hơn 500 tệp, mỗi tệp dưới 2,5 MB (trong giới hạn của GitHub). Nếu tải lên bằng trình duyệt bị giới hạn số tệp mỗi lần, hãy tải từng thư mục con trong `data/`, hoặc dùng GitHub Desktop.
Mở thẳng `index.html` từ ổ đĩa (file://) sẽ không chạy; thử trên máy bằng `python3 -m http.server 8000` rồi mở http://localhost:8000.

## Nền bản đồ

Khi đăng lên web (có mạng), trang tự dùng nền **Vệ tinh + tên đường**; chọn nền khác trong bảng lớp: vệ tinh Google, vệ tinh Esri, Google bản đồ, nền xám nhạt Esri, bản đồ đường OSM, nền sáng, nền tối. Định vị GPS và tìm địa danh cũng chỉ chạy trên bản web. Trong bản xem của Claude các nền này bị chặn, chỉ còn nền sáng/tối.

## Thêm lớp KMZ

Có ba cách:

1. **Trên máy này** (trong trang, mục *Thêm lớp KMZ*): lớp chỉ lưu trong trình duyệt đang dùng.
2. **Dùng chung** (chỉ ở bản trên Claude): người có quyền sửa trang thêm file KMZ, mọi người mở trang đều thấy; có thể khóa bằng mật khẩu chung.
3. **Lớp cắt ô cố định** (bản tự đăng, hợp với file lớn cả thành phố). Cần Python 3 (`pip install numpy lxml`), Node.js 18+ và `unzip`:

```
sh tools/them_lop.sh duong/dan/file.kmz ma_lop "Tên lớp"                     # lớp mở
QH_PW='mật khẩu' sh tools/them_lop.sh duong/dan/file.kmz ma_lop "Tên lớp" khoa # lớp khóa
```

Lớp mới hiện trong nhóm “Lớp thêm”. Chạy lại cùng `ma_lop` để thay dữ liệu lớp đó. File KMZ cần ở WGS84, mỗi thư mục là một lớp CAD (như file xuất từ CAD2KMZ).

## Tra cứu

- Bấm bản đồ: loại đất (đọc từ tên lớp CAD), nhóm, lớp CAD gốc, diện tích ô ở mọi lớp đang bật; tọa độ VN-2000 và WGS84.
- Tọa độ VN-2000: KTT 105°00', múi 3°, k₀ = 0,9999, 7 tham số QĐ 05/2007/QĐ-BTNMT, dấu góc xoay chọn khớp tọa độ bản vẽ CAD gốc.
- Chú giải theo từng lớp: bảng chú giải bản vẽ (nếu có) và danh sách lớp CAD bật/tắt được, kèm tổng diện tích.
- Tìm tọa độ, chữ trên bản vẽ, loại đất, địa chỉ; đo khoảng cách, diện tích trên mặt phẳng VN-2000.
- Ô tìm kiếm ưu tiên tọa độ VN-2000: `2325123.45 585432.12`, `X = 2.325.123,45 Y = 585.432,12`, `Y: 585432,12 X: 2325123,45`… Dán bảng tọa độ mốc ranh (mỗi dòng một điểm, có thể kèm số hiệu điểm) để vẽ ranh, tính diện tích, chu vi và tra cứu tại tâm ranh. Tọa độ WGS84 (vĩ độ, kinh độ) vẫn nhận và được đổi sang VN-2000.
