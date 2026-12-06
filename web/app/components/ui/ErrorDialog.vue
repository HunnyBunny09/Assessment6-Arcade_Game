<script setup lang="ts">
// A dialog box for an error. Only used where the Player build turns it on (see nuxt.config.ts errorDialog).
const props = defineProps<{ title: string; text: string }>()
const emit = defineEmits<{ close: [] }>()
const okButton = ref<HTMLButtonElement | null>(null)
onMounted(() => okButton.value?.focus())
function onKey(event: KeyboardEvent) {
  if (event.key === 'Escape' || event.key === 'Enter') { event.preventDefault(); emit('close') }
}
</script>
<template>
  <div class="backdrop" @keydown="onKey" @click.self="emit('close')">
    <div class="dialog" role="alertdialog" aria-modal="true" :aria-label="props.title">
      <h2 class="head pixel">{{ props.title }}</h2>
      <p class="msg">{{ props.text }}</p>
      <button ref="okButton" class="btn pixel" type="button" @click="emit('close')">OK</button>
    </div>
  </div>
</template>
<style scoped>
.backdrop { position: fixed; inset: 0; z-index: 50; display: grid; place-items: center; background: rgb(0 0 0 / 0.7); padding: 1rem; }
.dialog { max-width: 26rem; width: 100%; background: #14102e; border: 3px solid var(--accent, #ff4fd8); box-shadow: 0 0 0 3px #000, 6px 6px 0 #000; padding: 1.2rem; text-align: center; }
.head { font-size: 0.8rem; color: var(--accent-3, #ffd23f); margin: 0 0 0.8rem; }
.msg { margin: 0 0 1rem; line-height: 1.5; overflow-wrap: anywhere; }
</style>
