<script setup>
defineProps({ name: { type: String, required: true } })

const paths = {
  news: 'M4 5h14v15H5a2 2 0 0 1-2-2V6a1 1 0 0 1 1-1ZM18 9h3v9a2 2 0 0 1-2 2M7 9h7M7 13h7M7 17h4',
  agent: 'M7 8h10a3 3 0 0 1 3 3v6a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3v-6a3 3 0 0 1 3-3ZM12 4v4M9 14h.01M15 14h.01M2 13v3M22 13v3',
  history: 'M3 12a9 9 0 1 1 2.6 6.4M3 5v7h7M12 7v5l4 2',
  rss: 'M4 4a16 16 0 0 1 16 16M4 11a9 9 0 0 1 9 9M5 19h.01',
  search: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14Zm5-2 4 4',
  settings: 'M4 7h5m4 0h7M4 17h9m4 0h3M9 4v6m8 4v6',
  chevron: 'm6 9 6 6 6-6',
  plus: 'M12 5v14M5 12h14',
  close: 'm6 6 12 12M18 6 6 18',
  arrow: 'M5 12h13m-5-5 5 5-5 5',
  send: 'M12 19V5m-6 6 6-6 6 6',
  chat: 'M21 11.5a8.5 8.5 0 0 1-8.5 8.5H4l1.5-4A8.5 8.5 0 1 1 21 11.5Z',
  external: 'M13 5h6v6m0-6-9 9m6-1v6H5V8h6',
}
</script>

<template>
  <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor"
    stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path :d="paths[name]" />
  </svg>
</template>
