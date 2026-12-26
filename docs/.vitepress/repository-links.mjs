import { readdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const docsRoot = fileURLToPath(new URL('../', import.meta.url));
const githubRoot = 'https://github.com/shioyakizakana/dotfiles';

function outsideRoot(relative) {
  return relative === '..' || relative.startsWith(`..${path.sep}`);
}

// 大文字・小文字を区別しないファイルシステムでも、Git上の表記を要求する。
function targetKind(root, relative) {
  if (!relative) return 'directory';
  let directory = root;
  const parts = relative.split(path.sep);
  for (const [index, part] of parts.entries()) {
    const entry = readdirSync(directory, { withFileTypes: true }).find(({ name }) => name === part);
    if (!entry) return;
    if (index === parts.length - 1) {
      if (entry.isDirectory()) return 'directory';
      if (entry.isFile() || entry.isSymbolicLink()) return 'file';
      return;
    }
    if (!entry.isDirectory()) return;
    directory = path.join(directory, part);
  }
}

// Markdownの相対リンクを保ち、公開ページとGitHub上のソースへ生成時だけ振り分ける。
export function repositoryLinks(md, publishedPages, sourceRoot = docsRoot) {
  const repositoryRoot = path.dirname(path.resolve(sourceRoot));
  const renderLink = md.renderer.rules.link_open;
  md.renderer.rules.link_open = (tokens, index, options, env, self) => {
    const token = tokens[index];
    const href = token.attrGet('href');
    if (href && !/^(?:[a-z][a-z\d+.-]*:|[\/#])/i.test(href)) {
      const [, pathname, suffix] = href.match(/^([^?#]*)(.*)$/);
      const source = env.realPath ?? env.path;
      let target = path.resolve(path.dirname(source), decodeURIComponent(pathname));
      let repositoryPath = path.relative(repositoryRoot, target);
      if (outsideRoot(repositoryPath)) {
        throw new Error(`リポジトリ外へのリンク: ${href}`);
      }

      let kind = targetKind(repositoryRoot, repositoryPath);
      if (!kind && path.extname(target) === '.html' && !outsideRoot(path.relative(sourceRoot, target))) {
        target = target.slice(0, -5) + '.md';
        repositoryPath = path.relative(repositoryRoot, target);
        kind = targetKind(repositoryRoot, repositoryPath);
      }
      if (!kind) {
        const sourcePath = path.relative(repositoryRoot, source);
        throw new Error(`${sourcePath}: リンク先が存在しないか、ファイル名の表記が異なります: ${href}`);
      }

      const relative = path.relative(sourceRoot, target).split(path.sep).join('/');
      const sitePage = kind === 'file' && !outsideRoot(path.relative(sourceRoot, target))
        && path.extname(target) === '.md' && (!publishedPages || publishedPages.has(relative));
      if (!sitePage) {
        const refPath = repositoryPath.split(path.sep).map(encodeURIComponent).join('/');
        const view = kind === 'directory' ? 'tree' : 'blob';
        token.attrSet('href', `${githubRoot}/${view}/main${refPath ? '/' + refPath : ''}${suffix}`);
      } else if (relative === 'README.md') {
        token.attrSet('href', '/' + suffix);
      }
    }
    return renderLink(tokens, index, options, env, self);
  };
}
