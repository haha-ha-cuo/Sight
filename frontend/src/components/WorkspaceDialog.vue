<script setup>
import { onMounted, ref } from 'vue'

defineProps({ label: { type: String, required: true } })
const emit = defineEmits(['close'])
const dialog = ref(null)

onMounted(() => dialog.value.showModal())
</script>

<template>
  <dialog ref="dialog" class="workspace-dialog" :aria-label="label" @cancel.prevent="emit('close')">
    <slot />
  </dialog>
</template>
