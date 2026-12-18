<script lang="ts">
  import {onMount, type Snippet} from 'svelte';
  import {theme} from '../lib/theme.svelte';
  import './app.css';
  let {children}: {children: Snippet} = $props();
  onMount(() => theme.init());
</script>

<svelte:head>
  <meta name="theme-color" content="#1b4037" />
  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
</svelte:head>

<a class="skip" href="#main">Skip to content</a>
{@render children()}

<style>
  .skip { position: absolute; left: 12px; top: -48px; z-index: 50; padding: 8px 12px; background: var(--ink); color: var(--paper); border-radius: 6px; }
  .skip:focus { top: 12px; }
</style>
