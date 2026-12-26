import path from 'node:path';
import { fileURLToPath } from 'node:url';

const docsRoot = fileURLToPath(new URL('../', import.meta.url));
const repositoryRoot = path.dirname(docsRoot.replace(/\/$/, ''));
const githubRoot = 'https://github.com/shioyakizakana/dotfiles/blob/main/';

// Markdownの相対リンクを保ち、公開ページとGitHub上のソースへ生成時だけ振り分ける。
export function repositoryLinks(md) {
  const renderLink = md.renderer.rules.link_open;
  md.renderer.rules.link_open = (tokens, index, options, env, self) => {
    const token = tokens[index];
    const href = token.attrGet('href');
    if (href && !/^(?:[a-z][a-z\d+.-]*:|[\/#])/i.test(href)) {
      const [, pathname, suffix] = href.match(/^([^?#]*)(.*)$/);
      const target = path.resolve(path.dirname(env.realPath ?? env.path), decodeURI(pathname));
      const relative = path.relative(docsRoot, target);
      const extension = path.extname(target);
      const sourceFile = extension && !['.md', '.html'].includes(extension);
      if (relative === '..' || relative.startsWith(`..${path.sep}`) || sourceFile) {
        const repositoryPath = path.relative(repositoryRoot, target);
        if (repositoryPath === '..' || repositoryPath.startsWith(`..${path.sep}`)) {
          throw new Error(`リポジトリ外へのリンク: ${href}`);
        }
        token.attrSet('href', githubRoot + repositoryPath.split(path.sep).map(encodeURIComponent).join('/') + suffix);
      } else if (target === path.resolve(docsRoot, 'README.md')) {
        token.attrSet('href', '/' + suffix);
      }
    }
    return renderLink(tokens, index, options, env, self);
  };
}
