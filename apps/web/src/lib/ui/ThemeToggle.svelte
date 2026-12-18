<script lang="ts">
  import {theme} from '../theme.svelte';
</script>

<button class="btn ghost" aria-label={theme.dark ? 'Use light theme' : 'Use dark theme'} onclick={() => theme.set(!theme.dark)}>
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
    <circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="1.4" />
    <path d="M8 2 A6 6 0 0 1 8 14 Z" fill="currentColor" />
  </svg>
  <span class="label">{theme.dark ? 'Light' : 'Dark'}</span>
</button>

<style>
  @media (max-width: 520px) { .label { display: none; } }
</style>
