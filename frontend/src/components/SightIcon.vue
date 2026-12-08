<script setup>
import {
  ArrowRight,
  ArrowUp,
  Contrast,
  ChevronDown,
  ExternalLink,
  History,
  Languages,
  MessageCircle,
  Plus,
  Radio,
  Rss,
  Search,
  SlidersHorizontal,
  Sparkles,
  X,
} from '@lucide/vue'

defineProps({ name: { type: String, required: true } })

const icons = {
  news: Radio,
  agent: Sparkles,
  history: History,
  rss: Rss,
  search: Search,
  settings: SlidersHorizontal,
  chevron: ChevronDown,
  plus: Plus,
  close: X,
  arrow: ArrowRight,
  send: ArrowUp,
  chat: MessageCircle,
  external: ExternalLink,
  theme: Contrast,
  language: Languages,
}
</script>

<template>
  <component
    :is="icons[name]"
    :size="18"
    :stroke-width="1.5"
    aria-hidden="true"
    focusable="false"
  />
</template>
