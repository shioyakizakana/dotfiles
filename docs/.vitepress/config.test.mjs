import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, readdirSync, rmSync, symlinkSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { createSidebar } from './sidebar.mjs';
import { repositoryLinks } from './repository-links.mjs';
import { createMarkdownRenderer, disposeMdItInstance } from 'vitepress';
import config from './config.mjs';

const docsRoot = fileURLToPath(new URL('../', import.meta.url));
const md = await createMarkdownRenderer(docsRoot, config.markdown);
const env = (file) => ({ path: fileURLToPath(new URL(file, import.meta.url)) });

for (const [name, source, file, expected] of [
  ['文書案内', '[案内](../README.md)', '../development/git-workflow.md', '/'],
  ['docs内', '[検査](../testing/checks.md)', '../development/git-workflow.md', './../testing/checks.html'],
  ['文書内の設定ソース', '[基準](instruction-budget-baseline.json)', '../agents/instruction-budget.md', 'https://github.com/shioyakizakana/dotfiles/blob/main/docs/agents/instruction-budget-baseline.json'],
  ['リポジトリ内のMarkdown', '[規約](../../AGENTS.md#規約)', '../development/git-workflow.md', 'https://github.com/shioyakizakana/dotfiles/blob/main/AGENTS.md#%E8%A6%8F%E7%B4%84'],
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

test('日本語の本文と英語を検索できる設定', () => {
  assert.equal(config.themeConfig.search.provider, 'local');
  const tokenize = config.themeConfig.search.options.miniSearch.options.tokenize;
  const words = tokenize('バックアップから認証情報を復元する。Proton Pass');
  assert.ok(words.includes('復元'));
  assert.ok(words.includes('認証'));
  assert.ok(words.includes('Proton'));
  assert.ok(!words.includes('。'));
});

test('日本語の語中を検索でき、半角表記も同じ索引へ一致する', () => {
  const tokenize = config.themeConfig.search.options.miniSearch.options.tokenize;
  assert.ok(tokenize('パスフレーズ').includes('スフ'));
  assert.deepEqual(tokenize('ﾊﾟｽﾌﾚｰｽﾞ'), tokenize('パスフレーズ'));
});

test('日本語と英字が隣接しても英語の検索語を維持する', () => {
  const tokenize = config.themeConfig.search.options.miniSearch.options.tokenize;
  const terms = tokenize('認証PATを復元する');
  assert.ok(terms.includes('PAT'));
  assert.ok(terms.includes('認証'));
  assert.ok(terms.includes('復元'));
});

function sidebarLinks(items) {
  return items.flatMap((item) => item.items ? sidebarLinks(item.items) : [item.link]);
}

function assertCollapsed(items) {
  for (const item of items) {
    if (item.items) {
      assert.equal(item.collapsed, true);
      assertCollapsed(item.items);
    }
  }
}

test('全Markdownを重複なく折りたたみカテゴリへ登録する', () => {
  const expected = readdirSync(docsRoot, { recursive: true })
    .filter((file) => file.endsWith('.md') && !file.split(path.sep).some((part) => part.startsWith('.')))
    .map((file) => file === 'README.md' ? '/' : '/' + file.slice(0, -3).split(path.sep).join('/'));
  assert.deepEqual(sidebarLinks(config.themeConfig.sidebar).sort(), expected.sort());
  assertCollapsed(config.themeConfig.sidebar);
});

test('追加文書と入れ子を検出し、ドットフォルダ・シンボリックリンクを除く', () => {
  const root = mkdtempSync(path.join(tmpdir(), 'docs-sidebar-'));
  try {
    mkdirSync(path.join(root, 'setup/nested'), { recursive: true });
    mkdirSync(path.join(root, '.vitepress'));
    writeFileSync(path.join(root, 'README.md'), '# 文書案内\n');
    writeFileSync(path.join(root, 'setup/nested/new.md'), '# 新しい手順\n');
    writeFileSync(path.join(root, '.vitepress/hidden.md'), '# 非公開\n');
    writeFileSync(path.join(root, 'settings.json'), '{}');
    symlinkSync(path.join(root, '.vitepress'), path.join(root, 'linked'), 'dir');
    const items = createSidebar(root);
    assert.deepEqual(sidebarLinks(items), ['/', '/setup/nested/new']);
    assert.deepEqual(sidebarLinks(createSidebar(root, new Set(['README.md']))), ['/']);
    assert.equal(items[1].text, '構築・設定');
    assert.equal(items[1].items[0].text, 'nested');
    assert.equal(items[1].items[0].items[0].text, '新しい手順');
    assertCollapsed(items);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test('Mermaidだけを描画用コンポーネントへ変換し、ソースをエスケープする', () => {
  const source = 'flowchart TD\n A["<script>alert(1)</script>"] --> B';
  const html = md.render('```mermaid\n' + source + '\n```', env('../README.md'));
  assert.ok(html.includes('<MermaidDiagram code='));
  assert.ok(html.includes('<pre><code>'));
  assert.ok(!html.includes('<script>'));
  assert.ok(html.includes('&lt;script&gt;'));
  assert.ok(!md.render('```python\nprint(1)\n```', env('../README.md')).includes('MermaidDiagram'));
});

test('Pagesのbaseを内部リンクだけに適用する', async () => {
  disposeMdItInstance();
  const pages = await createMarkdownRenderer(docsRoot, config.markdown, '/dotfiles/');
  assert.match(pages.render('[トップ](../README.md#情報の正本管理表)', env('../testing/checks.md')), /href="\/dotfiles\/#情報の正本管理表"/);
  assert.match(pages.render('[規約](../AGENTS.md)', env('../README.md')), /href="https:\/\/github\.com\/shioyakizakana\/dotfiles\/blob\/main\/AGENTS\.md"/);

  for (const [source, target, anchor] of [
    ['README.md', 'linux', 'tmp-directory'],
    ['development-directory/common.md', 'linux', 'xdg-base-directories'],
    ['development-directory/linux.md', 'common', 'development-data'],
    ['development-directory/windows.md', 'linux', 'git-ghq'],
    ['development-directory/windows.md', 'common', 'repository-layout'],
  ]) {
    const sourceContext = env(`../${source}`);
    const targetContext = env(`../development-directory/${target}.md`);
    const sourceHtml = pages.render(readFileSync(sourceContext.path, 'utf8'), sourceContext);
    const targetHtml = pages.render(readFileSync(targetContext.path, 'utf8'), targetContext);
    assert.ok(sourceHtml.includes(`/${target}.html#${anchor}"`), source);
    assert.ok(targetHtml.includes(`id="${anchor}"`), targetContext.path);
  }
});

test('Pagesは確認済み文書だけを公開し、除外した文書のリンクをGitHubへ向ける', async () => {
  const previous = process.env.DOTFILES_DOCS_PAGES;
  process.env.DOTFILES_DOCS_PAGES = '1';
  let pagesConfig;
  try {
    ({ default: pagesConfig } = await import('./config.mjs?pages-test'));
  } finally {
    if (previous === undefined) delete process.env.DOTFILES_DOCS_PAGES;
    else process.env.DOTFILES_DOCS_PAGES = previous;
  }
  const approved = JSON.parse(readFileSync(new URL('./published-pages.json', import.meta.url), 'utf8'));
  assert.deepEqual(sidebarLinks(pagesConfig.themeConfig.sidebar).sort(), approved.map(
    (file) => file === 'README.md' ? '/' : '/' + file.slice(0, -3),
  ).sort());
  for (const excluded of ['CODEX_HANDOFF.md', 'CODEX_TERMUX_HANDOFF.md', 'reviews/proton-pass-history.md',
    'setup/proton-pass.md', 'testing/termux-checklist.md', 'testing/yazi-public-plugins-record.md']) {
    assert.ok(pagesConfig.srcExclude.includes(excluded));
  }
  assert.doesNotThrow(() => pagesConfig.buildEnd({ pages: approved }));
  assert.throws(() => pagesConfig.buildEnd({ pages: [...approved, 'new.md'] }), /公開確認済み/);
  disposeMdItInstance();
  const pages = await createMarkdownRenderer(docsRoot, pagesConfig.markdown, '/dotfiles/');
  assert.match(pages.render('[認証](../setup/proton-pass.md?plain=1#手順)', env('../testing/checks.md')),
    /href="https:\/\/github.com\/shioyakizakana\/dotfiles\/blob\/main\/docs\/setup\/proton-pass.md\?plain=1#%E6%89%8B%E9%A0%86"/);
});

test('リポジトリ内リンクは実在する対象とファイル名の表記を検証する', async (t) => {
  const root = mkdtempSync(path.join(tmpdir(), 'docs-links-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const docs = path.join(root, 'docs');
  mkdirSync(path.join(root, 'tools'));
  mkdirSync(path.join(docs, 'guide'), { recursive: true });
  const note = '設定 メモ.toml';
  writeFileSync(path.join(docs, note), '');
  writeFileSync(path.join(docs, 'guide', 'Hidden.md'), '# 手順');
  writeFileSync(path.join(root, 'tools', 'Run'), '');
  writeFileSync(path.join(docs, 'guide', 'NOTICE'), '');
  writeFileSync(path.join(docs, 'README.md'), '# 案内');

  disposeMdItInstance();
  const renderer = await createMarkdownRenderer(docs, {
    config(md) {
      repositoryLinks(md, new Set(['README.md']), docs);
    },
  });
  t.after(disposeMdItInstance);
  const context = { path: path.join(docs, 'README.md') };
  const render = (href) => renderer.render(`[リンク](<${href}>)`, context);
  const github = 'https://github.com/shioyakizakana/dotfiles';

  await t.test('存在しないリポジトリ内ファイルは失敗する', () => {
    for (const href of ['missing.md', '../tools/missing.toml']) {
      assert.throws(() => render(href), /リンク先が存在しないか、ファイル名の表記が異なります/);
    }
  });
  await t.test('ディレクトリはGitHubのtreeへ向ける', () => {
    assert.ok(render('guide/').includes(`href="${github}/tree/main/docs/guide"`));
    assert.ok(render('../tools').includes(`href="${github}/tree/main/tools"`));
  });
  await t.test('空白と日本語を含むファイル名を符号化する', () => {
    const expected = `${github}/blob/main/docs/%E8%A8%AD%E5%AE%9A%20%E3%83%A1%E3%83%A2.toml?raw=1#%E4%BE%8B`;
    assert.ok(render(`${note}?raw=1#例`).includes(`href="${expected}"`));
    assert.ok(render(encodeURIComponent(note) + '?raw=1#例').includes(`href="${expected}"`));
  });
  await t.test('拡張子のないファイルはGitHubのblobへ向ける', () => {
    assert.ok(render('../tools/Run').includes(`href="${github}/blob/main/tools/Run"`));
    assert.ok(render('guide/NOTICE').includes(`href="${github}/blob/main/docs/guide/NOTICE"`));
  });
  await t.test('公開対象外の文書は存在を確認してGitHubへ向ける', () => {
    const expected = `${github}/blob/main/docs/guide/Hidden.md#%E6%89%8B%E9%A0%86`;
    assert.ok(render('guide/Hidden.md#手順').includes(`href="${expected}"`));
    assert.ok(render('guide/Hidden.html#手順').includes(`href="${expected}"`));
  });
  await t.test('ファイル名と親ディレクトリの大文字・小文字を区別する', () => {
    for (const href of ['../tools/run', '../Tools/Run', 'guide/hidden.md']) {
      assert.throws(() => render(href), /ファイル名の表記が異なります/);
    }
  });
});
