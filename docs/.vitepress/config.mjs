import { repositoryLinks } from './repository-links.mjs';
const development = [
  { text: 'Git運用規約の案内', link: '/development/git-workflow' },
  { text: 'mainの変更取り込み手順案', link: '/development/main-merge-guide' },
];

export default {
  lang: 'ja',
  title: 'dotfiles',
  description: '設定と運用の手順',
  rewrites: { 'README.md': 'index.md' },
  markdown: { config: repositoryLinks },
  themeConfig: {
    nav: [
      { text: '文書案内', link: '/' },
      { text: '開発', items: development },
    ],
    sidebar: [
      { text: '開発・Git運用', items: development },
      {
        text: '既存の運用手順',
        items: [
          { text: 'PRの変更手順', link: '/testing/pull-requests' },
          { text: 'Git hooks', link: '/testing/git-hooks' },
          { text: '共通検証', link: '/testing/checks' },
        ],
      },
    ],
  },
};
