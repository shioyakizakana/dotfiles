import { repositoryLinks } from './repository-links.mjs';
import { createSidebar } from './sidebar.mjs';
import { mermaidBlocks } from './mermaid.mjs';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const development = [
  { text: 'Git運用規約の案内', link: '/development/git-workflow' },
  { text: 'mainの変更取り込み手順案', link: '/development/main-merge-guide' },
];

const docsRoot = fileURLToPath(new URL('../', import.meta.url));
const publishing = process.env.DOTFILES_DOCS_PAGES === '1';
const publishedPages = publishing
  ? new Set(JSON.parse(readFileSync(new URL('./published-pages.json', import.meta.url), 'utf8')))
  : null;

if (publishing && existsSync(new URL('../public', import.meta.url))) {
  throw new Error('Pagesのビルドでは docs/public の一括配信を許可していません');
}

export default {
  ...(publishing ? {
    base: '/dotfiles/',
    outDir: '.vitepress/dist-pages',
    srcExclude: readdirSync(docsRoot, { recursive: true })
      .filter((file) => file.endsWith('.md') && !publishedPages.has(file))
      .map((file) => file.replace(/[\\*?()[\]{}!]/g, '\\$&')),
    buildEnd({ pages }) {
      if (pages.length !== publishedPages.size || pages.some((page) => !publishedPages.has(page))) {
        throw new Error('Pagesのビルド対象が公開確認済みの文書一覧と一致しません');
      }
    },
  } : {}),
  lang: 'ja',
  title: 'dotfiles',
  description: '設定と運用の手順',
  rewrites: { 'README.md': 'index.md' },
  markdown: {
    config(md) {
      repositoryLinks(md, publishedPages);
      mermaidBlocks(md);
    },
  },
  themeConfig: {
    nav: [
      { text: '文書案内', link: '/' },
      { text: '開発', items: development },
    ],
    search: {
      provider: 'local',
      options: {
        miniSearch: {
          options: {
            // 単語辞書の違うNodeとブラウザでも同じ日本語索引を使う。
            tokenize: (text) => {
              const groups = text.normalize('NFKC').split(/([\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}ー]+)/u);
              return groups.flatMap((group, index) => {
                // 捕捉した日本語列は奇数位置、それ以外の言語は偶数位置に並ぶ。
                if (index % 2 === 0) return group.match(/[\p{L}\p{N}_]+/gu) ?? [];
                const characters = [...group];
                return characters.flatMap((character, index) => index + 1 < characters.length
                  ? [character, character + characters[index + 1]] : [character]);
              });
            },
          },
          searchOptions: { combineWith: 'AND' },
        },
        translations: {
          button: { buttonText: '文書を検索', buttonAriaLabel: '文書を全文検索' },
          modal: {
            displayDetails: '詳細を表示',
            resetButtonTitle: '検索をリセット',
            backButtonTitle: '検索を閉じる',
            noResultsText: '該当する文書がありません',
            footer: {
              selectText: '選択', selectKeyAriaLabel: 'Enter',
              navigateText: '移動', navigateUpKeyAriaLabel: '上矢印', navigateDownKeyAriaLabel: '下矢印',
              closeText: '閉じる', closeKeyAriaLabel: 'Escape',
            },
          },
        },
      },
    },
    sidebar: createSidebar(docsRoot, publishedPages),
  },
};
