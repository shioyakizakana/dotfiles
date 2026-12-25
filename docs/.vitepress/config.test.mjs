import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { createMarkdownRenderer } from 'vitepress';
import config from './config.mjs';

const docsRoot = fileURLToPath(new URL('../', import.meta.url));
const md = await createMarkdownRenderer(docsRoot, config.markdown);
const env = (file) => ({ path: fileURLToPath(new URL(file, import.meta.url)) });

for (const [name, source, file, expected] of [
  ['docs内', '[案内](../README.md)', '../development/git-workflow.md', './../README.html'],
  ['リポジトリ内のMarkdown', '[規約](../../AGENTS.md#規約)', '../development/git-workflow.md', 'https://github.com/shioyakizakana/dotfiles/blob/main/AGENTS.md#%E8%A6%8F%E7%B4%84'],
  ['設定ファイル', '[設定](../home/a%20b.tmpl?raw=1#例)', '../README.md', 'https://github.com/shioyakizakana/dotfiles/blob/main/home/a%20b.tmpl?raw=1#%E4%BE%8B'],
  ['アンカー', '[節](#例)', '../README.md', '#例'],
  ['外部URL', '[外部](https://example.com/a.md)', '../README.md', 'https://example.com/a.md'],
  ['ルート相対', '[トップ](/)', '../README.md', '/'],
]) {
  test(name, () => assert.ok(md.render(source, env(file)).includes(`href="${expected}"`)));
}

test('rewrite後も元ファイルを基準にする', () => {
  const context = env('../index.md');
  context.realPath = env('../README.md').path;
  assert.match(md.render('[規約](../AGENTS.md)', context), /blob\/main\/AGENTS\.md/);
});

test('リポジトリの外への参照は失敗する', () => {
  assert.throws(() => md.render('[外](../../outside.md)', env('../README.md')), /リポジトリ外/);
});
