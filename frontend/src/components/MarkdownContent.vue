<script setup>
import { computed } from 'vue'

import { renderMarkdown } from '../markdown'

const props = defineProps({ content: { type: String, required: true } })
const html = computed(() => renderMarkdown(props.content))
</script>

<template>
  <div class="markdown-content" v-html="html"></div>
</template>

<style scoped>
.markdown-content { min-width: 0; line-height: 1.7; overflow-wrap: anywhere; }
.markdown-content :deep(> :first-child) { margin-top: 0; }
.markdown-content :deep(> :last-child) { margin-bottom: 0; }
.markdown-content :deep(p) { margin-block: .65em; white-space: normal; }
.markdown-content :deep(h1), .markdown-content :deep(h2), .markdown-content :deep(h3),
.markdown-content :deep(h4), .markdown-content :deep(h5), .markdown-content :deep(h6) {
  margin-block: 1em .45em; font-size: 1em; line-height: 1.5;
}
.markdown-content :deep(h1) { font-size: 1.25em; }
.markdown-content :deep(h2) { font-size: 1.15em; }
.markdown-content :deep(ul), .markdown-content :deep(ol) { margin-block: .65em; padding-left: 1.6em; }
.markdown-content :deep(li + li) { margin-top: .25em; }
.markdown-content :deep(a) { color: var(--accent); text-decoration: underline; text-underline-offset: 3px; }
.markdown-content :deep(blockquote) { margin: .8em 0; padding: .1em 1em; border-left: 3px solid var(--border); color: var(--muted); }
.markdown-content :deep(code) { padding: .1em .3em; border-radius: 4px; background: var(--background); font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: .9em; }
.markdown-content :deep(pre) { max-width: 100%; overflow-x: auto; padding: 12px; border: 1px solid var(--rule); border-radius: var(--radius); background: var(--background); white-space: pre; }
.markdown-content :deep(pre code) { padding: 0; background: none; overflow-wrap: normal; }
.markdown-content :deep(table) { display: block; max-width: 100%; overflow-x: auto; border-collapse: collapse; margin-block: 1em; }
.markdown-content :deep(th), .markdown-content :deep(td) { padding: 7px 10px; border: 1px solid var(--border); text-align: left; }
.markdown-content :deep(th) { background: var(--background); }
.markdown-content :deep(hr) { border: 0; border-top: 1px solid var(--border); margin-block: 1em; }
</style>
