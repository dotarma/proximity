<p align="right">
  <a href="README.md">English</a> | <b>Tiếng Việt</b>
</p>

# Proximity — Bộ Con Trỏ Super-HD Đa Cỡ (Chữ Thập Từ Trường & Dot Morphing)

Bộ con trỏ độc bản kế thừa tinh thần dòng **Cross Series**: bốn cánh kim vát nhọn hội tụ bằng khoảng hở từ trường quanh chấm tâm nổi (`.`) — đi kèm các phiên bản đặc biệt **Dynamic Morphing Dot (`.` & `▪`)** thuần dấu chấm không dùng chữ thập.

Mỗi bộ đều nhúng sẵn độ phân giải **Super-HD đa cỡ (`32×32`, `48×48`, `64×64` + HiDPI `96 / 128 / 256 px`)** và animation **`.ani` 60 FPS** (`JifRate = 1`).

---

## 1. Proximity Dot — Dynamic Morphing (`.`)
`Proximity-Dot-White` · `Proximity-Dot-Black`

Không còn chữ thập — chỉ một **dấu chấm `.` duy nhất** biến hình mượt ở 60 FPS bằng **SDF lỏng metaball**: tách giọt vệ tinh xoay quỹ đạo (`working.ani`), biến hình tách-nhập giọt lỏng (`busy.ani`) và vòng halo hút từ tính (`link.ani`).

![Proximity Dot Dynamic Morphing 1920x1080](previews/proximity_dot_1920x1080.gif)

---

## 2. Proximity Dot Square — Dynamic Square Morphing (`▪`)
`Proximity-Dot-Square-White` · `Proximity-Dot-Square-Black`

Phiên bản **chấm vuông (`▪`)** chuẩn trực giao 100% không góc bo tròn — vệ tinh vuông chạy quanh quỹ đạo hình vuông 90° (`working.ani`), khối vuông giãn-tách-xoay-nhập ở 60 FPS (`busy.ani`), khung halo vuông nhịp thở (`link.ani`) và toàn bộ 17 trạng thái mang hình học góc vuông sắc cạnh.

![Proximity Dot Square Dynamic Morphing 1920x1080](previews/proximity_dot_square_1920x1080.gif)

---

## 3. Proximity Cross — Frosted Acrylic
`Proximity-Acrylic-Frost` · `Proximity-Acrylic-Smoke`

Chất liệu **kính mờ Acrylic Windows 11 xuyên thấu** với hạt kính mờ mịn, vệt sáng phản chiếu chéo, viền khúc xạ hai chiều và chấm tâm `.` phát sáng sắc nét ở chính giữa.

![Proximity Frosted Acrylic 1920x1080](previews/proximity_acrylic_1920x1080.gif)

---

## 4. Proximity Cross — Solid Monochrome
`Proximity-Solid-White` · `Proximity-Solid-Black`

Chữ thập vát Proximity với hai tông **Solid Trắng** và **Solid Đen** thuần khiết, viền đối cực mảnh sắc nét và bóng đổ mềm.

![Proximity Solid Monochrome 1920x1080](previews/proximity_solid_1920x1080.gif)

---

## 5. Proximity Cross — Invert HD
`Proximity-Invert`

Đảo màu phần cứng thật **1bpp Hardware XOR (`~ScreenColor`)** dựng giải tích lên tới `256 × 256` px, kèm hiệu ứng xoay co giãn xuyên tâm ở `busy.ani` và sao chổi vuốt nhọn 60 FPS.

![Proximity Invert HD 1920x1080](previews/proximity_invert_1920x1080.gif)

---

## Cài đặt & Chọn đa cỡ (`32 / 48 / 64 px`)

### PowerShell (không cần quyền Admin)

Chạy `Apply-Cursor.ps1` trong bất kỳ thư mục phiên bản nào kèm tuỳ chọn `-Size 32`, `-Size 48` hoặc `-Size 64`:

```powershell
# Mặc định 32x32 px:
powershell -ExecutionPolicy Bypass -File .\Proximity-Acrylic-Frost\Apply-Cursor.ps1

# Cỡ 48x48 px:
powershell -ExecutionPolicy Bypass -File .\Proximity-Dot-White\Apply-Cursor.ps1 -Size 48

# Cỡ 64x64 px:
powershell -ExecutionPolicy Bypass -File .\Proximity-Invert\Apply-Cursor.ps1 -Size 64

# Khôi phục con trỏ mặc định Windows:
powershell -ExecutionPolicy Bypass -File .\Proximity-Solid-White\Apply-Cursor.ps1 -RestoreDefault
```

Hoặc chuột phải `Install.inf` → **Install**, hay chỉnh chính xác từng pixel (`16–256 px`) trực tiếp bằng **[WCH — Windows Cursor Helper](https://github.com/dotarma/WCH)**.

---

## Tự build từ mã nguồn

Yêu cầu Python 3.10+, `numpy` và `Pillow`:

```powershell
pip install numpy pillow
python generate_proximity.py
```

---

## Hệ sinh thái Cross Series

[WCH](https://github.com/dotarma/WCH) · [cross-special](https://github.com/dotarma/cross-special) · [crossplus](https://github.com/dotarma/crossplus) · [hyphencross](https://github.com/dotarma/hyphencross) · [CHRD](https://github.com/dotarma/CHRD)

Giấy phép **MIT** — [LICENSE.vi.md](LICENSE.vi.md) | [LICENSE.md](LICENSE.md).
