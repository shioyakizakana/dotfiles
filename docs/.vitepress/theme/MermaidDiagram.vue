<script setup>
import { onMounted, ref, useId, watch } from 'vue';

const props = defineProps({ code: { type: String, required: true } });
const id = 'mermaid-' + useId();
const svg = ref('');
const failed = ref(false);

onMounted(() => {
  watch(() => props.code, async (code, _, onCleanup) => {
    let cancelled = false;
    onCleanup(() => { cancelled = true; });
    svg.value = '';
    failed.value = false;
    try {
      const { default: mermaid } = await import('mermaid');
      mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'neutral', suppressErrorRendering: true });
      const rendered = await mermaid.render(id, code);
      if (!cancelled) svg.value = rendered.svg;
    } catch {
      if (!cancelled) failed.value = true;
    }
  }, { immediate: true });
});
</script>

<template>
  <figure class="mermaid-diagram" aria-label="Mermaidの図">
    <div v-if="svg" v-html="svg" />
    <template v-else>
      <p v-if="failed" role="alert">Mermaidの描画に失敗しました。ソースを表示します。</p>
      <slot />
    </template>
  </figure>
</template>

<style scoped>
.mermaid-diagram {
  overflow-x: auto;
  padding: 1rem;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  background: #fff;
  color: #1f2328;
}
.mermaid-diagram :deep(svg) {
  display: block;
  max-width: 100%;
  height: auto;
  margin: auto;
}
</style>
