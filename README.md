# DSHIOS — bản build IPA cho Gbox

Repository này build **DSHIOS unsigned IPA** trực tiếp từ source GitHub của [everettjf/dsh-ios](https://github.com/everettjf/dsh-ios), để cài bằng Gbox trên iPhone/iPad.

- Source được ghim tại commit `bac298478545db7bb8762e82ba3db52f50ac6a5d`.
- Workflow: [Build DSHIOS unsigned IPA](.github/workflows/build-ipa.yml).
- Runner: `macos-15` (Apple Silicon), chọn Xcode 26.3. Quick Start của source khuyến nghị Xcode 27; workflow dùng image/Xcode cũ hơn để tránh tình trạng runner macOS ARM64 bị queued, và sẽ kiểm tra kết quả build thực tế. Rootfs arm64 được cache dùng chung giữa các image; executable emulator trên macOS không được tái sử dụng chéo image.
- Đầu ra: file `.ipa` **chưa ký** và file `.sha256` trong Actions artifact.
- Không có Apple ID, mật khẩu, `.p12` hoặc `.mobileprovision` trong repository/workflow.

## Tải bản đã build

- **[Tải DSHIOS-1.0.16-18-unsigned-bac2984.ipa](https://github.com/TradingLeak/Deepseek-Herness/releases/download/DSHIOS-1.0.16-18-unsigned-bac2984/DSHIOS-1.0.16-18-unsigned-bac2984.ipa)** (85.387.117 byte, khoảng 81.4 MiB).
- [Trang Release và file checksum](https://github.com/TradingLeak/Deepseek-Herness/releases/tag/DSHIOS-1.0.16-18-unsigned-bac2984).
- [Run build/release thành công](https://github.com/TradingLeak/Deepseek-Herness/actions/runs/50378652326).
- SHA-256: `f2f5da325519482ab99ee90de835699eb6d43950f37760a98316bb7ee37826b6`.

Bản này đã qua kiểm tra cấu trúc IPA, `unzip -t` và xác thực SHA-256 trên GitHub; chưa được thử cài trên thiết bị vật lý của bạn.

## Build lại trên GitHub

1. Mở tab **Actions** của repository.
2. Chọn **Build DSHIOS unsigned IPA** → **Run workflow**.
3. Giữ nguyên `source_commit` trừ khi muốn build một commit khác của `everettjf/dsh-ios`.
4. Sau khi run thành công, tải IPA từ **Releases** hoặc artifact có tên `DSHIOS-...-unsigned-....ipa`.

Job `publish` chạy riêng trên Ubuntu, tải artifact, kiểm tra lại ZIP/SHA-256 rồi tạo hoặc cập nhật GitHub Release với cả IPA và file checksum. Artifact chỉ là bản sao lưu và được giữ 14 ngày.

## Cài bằng Gbox

1. Tải file `.ipa` về iPhone/iPad và lưu vào **Files**.
2. Mở **Gbox → Files**, nhập IPA.
3. Chọn IPA → **Sign**, dùng certificate `.p12` + `.mobileprovision` hợp lệ của bạn.
4. Chọn **Install Signed App** và chờ hoàn tất.
5. Nếu iOS báo **Untrusted Developer**, vào **Settings → General → VPN & Device Management** và tin cậy certificate đó.

IPA được build với `CODE_SIGNING_ALLOWED=NO`; Gbox phải ký lại trước khi cài. Certificate chia sẻ có thể bị Apple thu hồi, khiến app ngừng mở và cần ký/cài lại.

## Lưu ý khi sử dụng

- DSHIOS là dự án thử nghiệm; hiệu năng còn hạn chế vì chạy Alpine/Node/DSH trong iSH-ARM64.
- Yêu cầu iPhone/iPad arm64, iOS/iPadOS 16 trở lên. Lần mở đầu tiên cần nhập rootfs và có thể mất khoảng 30 giây hoặc lâu hơn.
- Cần DeepSeek API key trong harness để dùng model.
- HealthKit và các entitlement đặc biệt phụ thuộc vào provisioning profile mà Gbox dùng để ký. Nếu certificate/profile không cấp các entitlement này, những tính năng tương ứng có thể không hoạt động; các chức năng khác không nên bị ảnh hưởng.
- Chỉ cài IPA từ nguồn bạn tin cậy và chỉ cấp các quyền thiết bị mà bạn thực sự muốn sử dụng.

## Nguồn và giấy phép

Source gốc: https://github.com/everettjf/dsh-ios (GPL-3.0). Workflow tải source theo commit, build rootfs, biên dịch và đóng gói `Payload/DSH.app` thành IPA chưa ký. Bản build áp dụng patch nhỏ [ci-host-uname.patch](.github/patches/ci-host-uname.patch) để cắt hostname đúng giới hạn 65 byte của Linux khi hostname của macOS runner dài hơn; patch này tránh tràn bộ nhớ trong `sys_uname` và không thay đổi tính năng của app.
