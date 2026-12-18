# Vietnamese localization for DSHIOS

Bản `1.0.16 (19)` thêm tiếng Việt cho native UI và web UI của DSH, với tiếng Anh làm ngôn ngữ phát triển/fallback. IPA có hậu tố `-vi-unsigned-`; bản `1.0.16 (18)` trước đó không bị ghi đè.

## Phạm vi

- Dịch nút, nhãn, hộp thoại, accessibility label, capability description và permission usage description cố định.
- Giữ nguyên nội dung do user/model tạo, tool/capability identifier, persistence, protocol/refusal message và nhật ký kỹ thuật.
- Confirmation có hai văn bản: `title`/`detail` tiếng Anh canonical để ghi audit log, và `displayDetail` chỉ để hiển thị. Dynamic values dùng chung giá trị đã được `DSHDisplayValue` giới hạn/làm sạch.
- Activity chỉ dịch confirmation title và outcome ở lớp hiển thị; `detail`/`result` và các identifier khác giữ nguyên.
- Web tạo dictionary `vi` từ dictionary `en` khi đăng ký. Chuỗi chưa có mapping giữ tiếng Anh; lookup `vi` fallback sang `en`, rồi tới cơ chế common namespace/khóa gốc hiện có.
- Terminal, nội dung Linux/agent và các proper name/technical term không bị dịch mù.

## Files

- `web-en.json`: inventory độc lập gồm 613 chuỗi English đã extract từ các package DSH `0.1.0-rc.7` được ghim.
- `web-vi.json`: 613 mapping English → Vietnamese; key set phải khớp chính xác `web-en.json`.
- `native-vi.json`: 129 mapping native. `app/en.lproj` và `app/vi.lproj` chứa bản `.strings` tương ứng; sửa JSON phải đồng bộ cả resource.
- `app/*/InfoPlist.strings`: 10 permission usage description cho mỗi locale.
- `app/DSHLocalization.h`: lookup theo English key, fallback về chính key khi thiếu bản dịch.
- `scripts/apply_web_locale.py`: patch package `@deepseek-ai/dsh-client-locale` nguyên bản; không chạy lặp trên package đã patch.
- `scripts/test_web_locale.cjs`: runtime test cho `vi-VN`, object/string registration, placeholder, common fallback, explicit `vi`, missing key và đổi ngôn ngữ.
- `scripts/validate_localization.py`: validate map, resource, patched source và compiled app.
- `../patches/vietnamese.patch`: thay đổi có review đối với 17 file upstream, gồm generator Xcode và tests.

## Kiểm tra

Từ repository root:

```bash
python3 .github/vietnamese/scripts/validate_localization.py
python3 .github/vietnamese/scripts/validate_localization.py --source-root /path/to/patched/dsh-ios
python3 .github/vietnamese/scripts/validate_localization.py --app /path/to/DSH.app
```

Test patch web trên một bản copy **tươi** của package gốc:

```bash
python3 .github/vietnamese/scripts/apply_web_locale.py \
  /path/to/fresh/dsh-client-locale \
  .github/vietnamese/web-vi.json
```

Script web yêu cầu `web-en.json` nằm cạnh `web-vi.json` và `test_web_locale.cjs` nằm cạnh script. Workflow áp patch sau khi tải source, rebuild rootfs với cache key `v2`, chạy runtime test trên các file được extract trực tiếp từ `root.tar.gz`, compile test bundle, rồi validate `.strings` trong `DSH.app` và trong IPA trước khi publish.
