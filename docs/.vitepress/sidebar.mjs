import { readdirSync, readFileSync } from 'node:fs';
import path from 'node:path';

const categories = {
  agents: '規約・エージェント',
  development: '開発・Git運用',
  'development-directory': '開発ディレクトリ',
  reviews: '監査・履歴',
  setup: '構築・設定',
  testing: '検証・運用',
};

// shortcut: 一覧は起動・ビルド時に生成する。文書追加の即時反映が必要なら監視を追加する。
export function createSidebar(root, publishedPages) {
  function readDirectory(directory, relative = '') {
    return readdirSync(directory, { withFileTypes: true })
      .filter((entry) => !entry.name.startsWith('.'))
      .sort((a, b) => a.name.localeCompare(b.name, 'en'))
      .flatMap((entry) => {
        const file = path.join(directory, entry.name);
        const route = relative + entry.name;
        if (entry.isDirectory()) {
          const items = readDirectory(file, route + '/');
          return items.length ? [{ text: categories[entry.name] ?? entry.name, collapsed: true, items }] : [];
        }
        if (!entry.isFile() || !entry.name.endsWith('.md')) return [];
        if (publishedPages && !publishedPages.has(route)) return [];
        const title = readFileSync(file, 'utf8').match(/^# (.+)$/m)?.[1] ?? entry.name.slice(0, -3);
        return [{ text: title, link: route === 'README.md' ? '/' : '/' + route.slice(0, -3) }];
      });
  }
  const items = readDirectory(root);
  const pages = items.filter((item) => item.link);
  return [
    ...(pages.length ? [{ text: '案内・引き継ぎ', collapsed: true, items: pages }] : []),
    ...items.filter((item) => item.items),
  ];
}
