#!/usr/bin/env python3
"""Validate DSHIOS Vietnamese maps, patched source, and compiled app resources."""

from __future__ import annotations

import argparse
from collections import Counter
import json
import plistlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_WEB_STRINGS = 613
EXPECTED_NATIVE_STRINGS = 129
EXPECTED_PERMISSION_STRINGS = 10
STRING_LINE = re.compile(r'^\s*("(?:\\.|[^"\\])*")\s*=\s*("(?:\\.|[^"\\])*")\s*;\s*$')
LOCALIZED_LITERAL = re.compile(r'DSHLocalized\(\s*(@"(?:\\.|[^"\\])*")\s*\)', re.DOTALL)
WEB_PLACEHOLDER = re.compile(r'\{[^{}]+\}')
NATIVE_FORMAT = re.compile(r'%%|%@|%(?:\.\d+)?\d*[a-zA-Z]')


class ValidationError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        require(key not in result, f'duplicate JSON key: {key!r}')
        result[key] = value
    return result


def load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object)


def load_mapping(path: Path) -> dict[str, str]:
    value = load_json(path)
    require(isinstance(value, dict) and bool(value), f'{path}: expected a non-empty object')
    require(
        all(isinstance(key, str) and key and isinstance(item, str) and item for key, item in value.items()),
        f'{path}: every key and value must be a non-empty string',
    )
    return value


def parse_strings(path: Path) -> dict[str, str]:
    rows: list[tuple[str, str]] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip() or (line.startswith('/*') and line.endswith('*/')):
            continue
        match = STRING_LINE.fullmatch(line)
        require(match is not None, f'{path}: invalid .strings line: {line[:120]!r}')
        rows.append((json.loads(match.group(1)), json.loads(match.group(2))))
    result = dict(rows)
    require(len(result) == len(rows), f'{path}: duplicate string keys')
    return result


def load_plist(path: Path) -> object:
    try:
        with path.open('rb') as handle:
            return plistlib.load(handle)
    except Exception as plist_error:
        # Xcode normally compiles .strings to binary plists. plutil also covers
        # OpenStep-format strings if a future Xcode leaves them uncompiled.
        result = subprocess.run(
            ['plutil', '-convert', 'json', '-o', '-', str(path)],
            capture_output=True,
            text=True,
        )
        require(result.returncode == 0, f'{path}: cannot read plist: {plist_error}; {result.stderr}')
        return json.loads(result.stdout)


def validate_maps() -> tuple[dict[str, str], dict[str, str]]:
    web_source = load_json(ROOT / 'web-en.json')
    require(isinstance(web_source, list), 'web-en.json must be a list')
    require(
        all(isinstance(value, str) and value for value in web_source),
        'web-en.json must contain only non-empty strings',
    )
    require(len(web_source) == len(set(web_source)), 'web-en.json contains duplicates')
    require(len(web_source) == EXPECTED_WEB_STRINGS, f'expected {EXPECTED_WEB_STRINGS} web source strings')

    web = load_mapping(ROOT / 'web-vi.json')
    require(len(web) == EXPECTED_WEB_STRINGS, f'expected {EXPECTED_WEB_STRINGS} web translations')
    require(set(web) == set(web_source), 'web translation keys do not match the reviewed English inventory')
    for english, vietnamese in web.items():
        require(
            Counter(WEB_PLACEHOLDER.findall(english)) == Counter(WEB_PLACEHOLDER.findall(vietnamese)),
            f'web placeholder mismatch: {english!r}',
        )

    native = load_mapping(ROOT / 'native-vi.json')
    require(len(native) == EXPECTED_NATIVE_STRINGS, f'expected {EXPECTED_NATIVE_STRINGS} native translations')
    for english, vietnamese in native.items():
        require(
            Counter(NATIVE_FORMAT.findall(english)) == Counter(NATIVE_FORMAT.findall(vietnamese)),
            f'native format mismatch: {english!r}',
        )
    return web, native


def validate_resources(native: dict[str, str]) -> tuple[dict[str, str], dict[str, str]]:
    english = parse_strings(ROOT / 'app/en.lproj/Localizable.strings')
    vietnamese = parse_strings(ROOT / 'app/vi.lproj/Localizable.strings')
    require(english == {key: key for key in native}, 'English Localizable.strings must be an exact fallback map')
    require(vietnamese == native, 'Vietnamese Localizable.strings does not match native-vi.json')

    info_en = parse_strings(ROOT / 'app/en.lproj/InfoPlist.strings')
    info_vi = parse_strings(ROOT / 'app/vi.lproj/InfoPlist.strings')
    require(len(info_en) == EXPECTED_PERMISSION_STRINGS, 'unexpected English permission string count')
    require(set(info_en) == set(info_vi), 'English/Vietnamese permission keys differ')
    require(
        all(key.endswith('UsageDescription') for key in info_en),
        'InfoPlist.strings contains a non-usage-description key',
    )
    return info_en, info_vi


def validate_source(source_root: Path, native: dict[str, str], info_en: dict[str, str]) -> None:
    app = source_root / 'app'
    info = load_plist(app / 'Info.plist')
    require(isinstance(info, dict), 'Info.plist must contain a dictionary')
    usage = {key: value for key, value in info.items() if key.endswith('UsageDescription')}
    require(usage == info_en, 'English InfoPlist.strings differs from Info.plist usage descriptions')
    require({'en', 'vi'}.issubset(set(info.get('CFBundleLocalizations', []))), 'Info.plist must declare en and vi')

    xcconfig = (app / 'AppDSH.xcconfig').read_text(encoding='utf-8')
    require('DEVELOPMENT_LANGUAGE = en' in xcconfig, 'English must be the development/fallback language')
    require('MARKETING_VERSION = 1.0.16' in xcconfig, 'unexpected marketing version')
    require('CURRENT_PROJECT_VERSION = 19' in xcconfig, 'Vietnamese build must use build number 19')
    require((app / 'DSHLocalization.h').is_file(), 'DSHLocalization.h is missing')
    require(parse_strings(app / 'vi.lproj/Localizable.strings') == native, 'patched vi.lproj is stale')
    require(parse_strings(app / 'vi.lproj/InfoPlist.strings') == parse_strings(ROOT / 'app/vi.lproj/InfoPlist.strings'), 'patched InfoPlist.strings is stale')

    generator = (source_root / 'scripts/gen-xcode-project.rb').read_text(encoding='utf-8')
    require('new_variant_group(name)' in generator, 'Xcode generator has no localized variant groups')
    require("variant_group.last_known_file_type = 'text.plist.strings'" in generator, 'variant group file type is missing')
    rootfs = (source_root / 'scripts/build-rootfs.sh').read_text(encoding='utf-8')
    require('apply_web_locale.py' in rootfs and 'web-vi.json' in rootfs, 'rootfs does not apply the web locale')
    for name in ['apply_web_locale.py', 'test_web_locale.cjs', 'web-vi.json', 'web-en.json']:
        require((source_root / 'scripts' / name).is_file(), f'missing rootfs localization input: {name}')

    for path in list(app.glob('*.m')) + list(app.glob('*.h')):
        source = path.read_text(encoding='utf-8')
        for match in LOCALIZED_LITERAL.finditer(source):
            try:
                key = json.loads(match.group(1)[1:])
            except json.JSONDecodeError as error:
                raise ValidationError(f'{path}: invalid Objective-C localized literal: {error}') from error
            require(key in native, f'{path}: localized literal is absent from native-vi.json: {key!r}')

    confirmation = (app / 'DSHCallConfirmation.m').read_text(encoding='utf-8')
    require('message:displayDetail ?: DSHLocalized(detail)' in confirmation, 'confirmation display/canonical split is missing')
    for path in app.glob('*.m'):
        source = path.read_text(encoding='utf-8')
        require('confirmTitle:DSHLocalized' not in source, f'{path}: localized title would enter the canonical log')
        require('detail:DSHLocalized' not in source, f'{path}: localized detail would enter the canonical log')
        require('action:DSHLocalized' not in source, f'{path}: agent refusal text must not be localized')

    activity = (app / 'DSHActivityViewController.m').read_text(encoding='utf-8')
    require('DSHLocalized(entry.detail)' not in activity, 'dynamic activity details must remain verbatim')
    require('DSHLocalized(entry.result)' not in activity, 'dynamic activity results must remain verbatim')
    root = (app / 'DSHRootViewController.m').read_text(encoding='utf-8')
    require('storyboardWithName:@"Terminal"' in root, 'Terminal storyboard resource name must remain stable')
    require('storyboardWithName:DSHLocalized' not in root, 'storyboard resource names must not be localized')

    regression = (source_root / 'tests/DSHTests/DSHActivityLogTests.m').read_text(encoding='utf-8')
    require('testLocalizedDisplayDetailDoesNotRewriteTheCanonicalRecord' in regression, 'canonical-log regression test is missing')
    ui_tests = (source_root / 'tests/DSHUITests/DSHLaunchUITests.m').read_text(encoding='utf-8')
    require('self.app.launchArguments = @[@"-AppleLanguages", @"(en)"' in ui_tests, 'English UI tests are not locale-pinned')
    print(f'Patched source validated: {source_root}')


def validate_app(app: Path, native: dict[str, str], info_en: dict[str, str], info_vi: dict[str, str]) -> None:
    expected = {
        'en': ({key: key for key in native}, info_en),
        'vi': (native, info_vi),
    }
    for locale, (localizable, info_strings) in expected.items():
        localizable_path = app / f'{locale}.lproj/Localizable.strings'
        info_path = app / f'{locale}.lproj/InfoPlist.strings'
        require(localizable_path.is_file(), f'missing compiled resource: {localizable_path}')
        require(info_path.is_file(), f'missing compiled resource: {info_path}')
        require(load_plist(localizable_path) == localizable, f'compiled {locale} Localizable.strings is incomplete or stale')
        require(load_plist(info_path) == info_strings, f'compiled {locale} InfoPlist.strings is incomplete or stale')

    info = load_plist(app / 'Info.plist')
    require(isinstance(info, dict), 'compiled Info.plist must contain a dictionary')
    require(info.get('CFBundleDevelopmentRegion') == 'en', 'compiled app does not use English as its development region')
    require(info.get('CFBundleShortVersionString') == '1.0.16', 'compiled app has the wrong marketing version')
    require(info.get('CFBundleVersion') == '19', 'compiled app has the wrong build number')
    require({'en', 'vi'}.issubset(set(info.get('CFBundleLocalizations', []))), 'compiled app does not declare Vietnamese')
    print(f'Compiled app localization validated: {app} (1.0.16 build 19)')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, help='patched dsh-ios source tree')
    parser.add_argument('--app', type=Path, help='compiled DSH.app bundle')
    args = parser.parse_args()
    try:
        _web, native = validate_maps()
        info_en, info_vi = validate_resources(native)
        print(f'Maps validated: {EXPECTED_WEB_STRINGS} web and {EXPECTED_NATIVE_STRINGS} native translations')
        if args.source_root:
            validate_source(args.source_root.resolve(), native, info_en)
        if args.app:
            validate_app(args.app.resolve(), native, info_en, info_vi)
        return 0
    except (OSError, ValidationError, json.JSONDecodeError, plistlib.InvalidFileException) as error:
        print(f'Localization validation failed: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
