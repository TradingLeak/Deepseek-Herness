const assert = require('assert');
const fs = require('fs');
const path = require('path');

if (!process.argv[2]) {
  console.error('usage: node test_web_locale.cjs DSH_CLIENT_LOCALE_PACKAGE');
  process.exit(2);
}
const packagePath = path.resolve(process.argv[2]);
let definition;
global.window = { __ModuleLoader__: { load(value) { definition = value; } } };
Object.defineProperty(globalThis, 'navigator', {
  value: { languages: ['vi-VN'], language: 'vi-VN' },
  configurable: true,
});
require(path.join(packagePath, 'lib/client.js'));
assert(definition, 'module loader definition was captured');
const stub = new Proxy(function () {}, { get: () => stub, apply: () => stub });
const localeExports = definition.factory(() => stub);
const ctx = { emit() {}, effect() {}, on() {} };
const locale = new localeExports.LocaleRuntime(ctx, undefined);

assert.strictEqual(locale.getLocale().active, 'vi', 'vi-VN selects Vietnamese');
assert(locale.getLocale().locales.some(item => item.id === 'vi' && item.label === 'Tiếng Việt'));
assert(fs.readFileSync(path.join(packagePath, 'lib/index.js'), 'utf8').includes('const LOCALE_IDS = ["zh", "en", "vi"];'));

locale.register('common', {
  en: { 'shared.key': 'Cancel' },
  zh: { 'shared.key': '取消' },
});
locale.register('object-test', {
  en: { cancel: 'Cancel', language: 'Language', unknown: 'Not in the translation map' },
  zh: { cancel: '取消', language: '语言', unknown: '未翻译' },
});
const objectT = locale.bind('object-test');
assert.strictEqual(objectT('cancel'), 'Hủy');
assert.strictEqual(objectT('language'), 'Ngôn ngữ');
assert.strictEqual(objectT('unknown'), 'Not in the translation map', 'unknown strings stay English');
assert.strictEqual(objectT('shared.key'), 'Hủy', 'the common namespace also has a Vietnamese dictionary');
assert.strictEqual(objectT('missing.key'), 'missing.key', 'a missing key remains visible');

locale.register('single-test', 'en', { retry: 'Retry', count: '{n} sessions' });
const singleT = locale.bind('single-test');
assert.strictEqual(singleT('retry'), 'Thử lại');
assert.strictEqual(singleT('count', { n: 3 }), '3 phiên');

locale.register('explicit-test', {
  en: { cancel: 'Cancel' },
  vi: { cancel: 'Bản dịch riêng' },
});
assert.strictEqual(locale.bind('explicit-test')('cancel'), 'Bản dịch riêng', 'an explicit vi dictionary is not overwritten');

locale.setLocale('en');
assert.strictEqual(objectT('cancel'), 'Cancel', 'English still works after switching');
assert.strictEqual(objectT('shared.key'), 'Cancel', 'common English fallback still works');
locale.setLocale('vi');
assert.strictEqual(objectT('cancel'), 'Hủy', 'Vietnamese works after switching back');
console.log('Web locale runtime tests passed');
