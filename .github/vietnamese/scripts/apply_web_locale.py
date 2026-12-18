#!/usr/bin/env python3
"""Add a Vietnamese locale to the pinned @deepseek-ai/dsh-client-locale package.

The package registers English dictionaries centrally.  We extend that registration
path so every English dictionary also gets a Vietnamese dictionary.  Untranslated
values remain English, and Vietnamese lookups fall back to English before the key.
The sibling web-en.json inventory is required so a partial translation map cannot
silently enter the rootfs.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def main() -> int:
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} DSH_CLIENT_LOCALE_PACKAGE WEB_VI_JSON", file=sys.stderr)
        return 2

    package = Path(sys.argv[1]).resolve()
    translations_path = Path(sys.argv[2]).resolve()
    client_path = package / "lib/client.js"
    index_path = package / "lib/index.js"
    translations = json.loads(translations_path.read_text(encoding="utf-8"))
    if not isinstance(translations, dict) or not translations:
        raise RuntimeError("web-vi.json must be a non-empty object")
    if any(not isinstance(key, str) or not key or not isinstance(value, str) or not value for key, value in translations.items()):
        raise RuntimeError("every Vietnamese translation must be a non-empty string")
    source_path = translations_path.with_name("web-en.json")
    source_strings = json.loads(source_path.read_text(encoding="utf-8"))
    if not isinstance(source_strings, list) or any(not isinstance(value, str) or not value for value in source_strings):
        raise RuntimeError("web-en.json must be a list of non-empty English strings")
    if len(source_strings) != len(set(source_strings)):
        raise RuntimeError("web-en.json contains duplicate English strings")
    if set(source_strings) != set(translations):
        missing = len(set(source_strings) - set(translations))
        extra = len(set(translations) - set(source_strings))
        raise RuntimeError(f"web translation coverage mismatch: {missing} missing, {extra} extra")

    client = client_path.read_text(encoding="utf-8")
    index = index_path.read_text(encoding="utf-8")

    locale_ids = 'const LOCALE_IDS = ["zh", "en"];'
    client = replace_once(client, locale_ids, 'const LOCALE_IDS = ["zh", "en", "vi"];', "client locale IDs")
    index = replace_once(index, locale_ids, 'const LOCALE_IDS = ["zh", "en", "vi"];', "host locale IDs")

    old_locales = '''const LOCALES = Object.freeze([{
			id: "zh",
			label: "中文"
		}, {
			id: "en",
			label: "English"
		}]);'''
    new_locales = '''const LOCALES = Object.freeze([{
			id: "zh",
			label: "中文"
		}, {
			id: "en",
			label: "English"
		}, {
			id: "vi",
			label: "Tiếng Việt"
		}]);'''
    client = replace_once(client, old_locales, new_locales, "locale choices")

    settings_anchor = '\t\tconst SETTINGS_NS = "settings.locale";'
    translation_code = settings_anchor + "\n" + (
        "\t\t// Added by DSHIOS's Vietnamese localization patch.\n"
        "\t\tconst VI_TRANSLATIONS = Object.freeze("
        + json.dumps(translations, ensure_ascii=False, separators=(",", ":"))
        + ");\n"
        "\t\tfunction translateViValue(value) {\n"
        "\t\t\tif (typeof value === \"string\") {\n"
        "\t\t\t\treturn Object.prototype.hasOwnProperty.call(VI_TRANSLATIONS, value) ? VI_TRANSLATIONS[value] : value;\n"
        "\t\t\t}\n"
        "\t\t\tif (Array.isArray(value)) return value.map(translateViValue);\n"
        "\t\t\tif (value && typeof value === \"object\") {\n"
        "\t\t\t\treturn Object.fromEntries(Object.entries(value).map(([key, child]) => [key, translateViValue(child)]));\n"
        "\t\t\t}\n"
        "\t\t\treturn value;\n"
        "\t\t}"
    )
    client = replace_once(client, settings_anchor, translation_code, "translation registry anchor")

    old_lookup = 'return locales?.get(this.snapshot.active)?.[key] ?? locales?.get("zh")?.[key];'
    new_lookup = '''const active = locales?.get(this.snapshot.active)?.[key];
				if (active !== void 0) return active;
				const fallback = this.snapshot.active === "vi" ? "en" : "zh";
				return locales?.get(fallback)?.[key];'''
    client = replace_once(client, old_lookup, new_lookup, "locale fallback")

    old_pairs = 'const pairs = typeof localeOrDicts === "string" ? [[localeOrDicts, dict]] : Object.entries(localeOrDicts);'
    new_pairs = old_pairs + '''
				const english = pairs.find(([locale]) => locale === "en");
				if (english && !pairs.some(([locale]) => locale === "vi")) {
					pairs.push(["vi", translateViValue(english[1])]);
				}'''
    client = replace_once(client, old_pairs, new_pairs, "dictionary registration")

    client_path.write_text(client, encoding="utf-8")
    index_path.write_text(index, encoding="utf-8")
    for path in (client_path, index_path):
        subprocess.run(["node", "--check", str(path)], check=True)
    runtime_test = Path(__file__).with_name("test_web_locale.cjs")
    if not runtime_test.is_file():
        raise RuntimeError(f"missing web locale runtime test: {runtime_test}")
    subprocess.run(["node", str(runtime_test), str(package)], check=True)
    print(f"Vietnamese web locale enabled with {len(translations)} translations")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        print(f"Vietnamese web localization failed: {error}", file=sys.stderr)
        raise SystemExit(1)
