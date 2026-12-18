<script lang="ts">
  import type {Snippet} from 'svelte';
  // A number that explains itself: hover or focus shows how it was computed or where it came from.
  let {why, children, href}: {why: string; children: Snippet; href?: string} = $props();
  const uid = $props.id();
  const id = 'why-' + uid;
</script>

<span class="figure">
  {#if href}
    <a {href} target="_blank" rel="noreferrer" aria-describedby={id} class="trigger">{@render children()}</a>
  {:else}
    <button type="button" aria-describedby={id} class="trigger">{@render children()}</button>
  {/if}
  <span {id} role="tooltip" class="tip">{why}</span>
</span>

<style>
  .figure { position: relative; display: inline-block; }
  button.trigger { background: none; border: 0; padding: 0; font: inherit; }
  .trigger { text-decoration: underline dotted var(--mist); text-underline-offset: 4px; cursor: help; color: inherit; }
  a.trigger { cursor: pointer; }
  .tip {
    position: absolute; left: 0; bottom: calc(100% + 8px); z-index: 20; width: max-content; max-width: min(340px, 80vw);
    padding: 9px 11px; border-radius: var(--radius-s); background: var(--ink); color: var(--paper);
    font: 400 12.5px/1.45 var(--sans); letter-spacing: 0; text-align: left; white-space: normal;
    opacity: 0; pointer-events: none; transform: translateY(3px); transition: opacity .12s, transform .12s;
  }
  .figure:hover .tip, .trigger:focus-visible + .tip { opacity: 1; transform: none; }
</style>
