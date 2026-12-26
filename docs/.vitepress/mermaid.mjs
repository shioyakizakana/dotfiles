export function mermaidBlocks(md) {
  const renderFence = md.renderer.rules.fence;
  md.renderer.rules.fence = (tokens, index, options, env, self) => {
    if (tokens[index].info.trim() !== 'mermaid') return renderFence(tokens, index, options, env, self);
    const source = md.utils.escapeHtml(tokens[index].content);
    return `<MermaidDiagram code="${source}"><pre><code>${source}</code></pre></MermaidDiagram>`;
  };
}
