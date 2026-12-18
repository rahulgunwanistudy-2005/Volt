<script lang="ts">
  let {size = 22}: {size?: number} = $props();
</script>

<!-- A V whose right stroke runs on like a tick: a decision, checked. -->
<svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" class="mark">
  <path d="M3 6.5 L10 19 L21.5 2.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="square" stroke-linejoin="miter" />
  <path d="M7.5 6.5 L10.6 12.2" fill="none" stroke="currentColor" stroke-width="1.2" opacity=".55" />
</svg>

<style>
  .mark { display: block; flex: none; }
</style>
