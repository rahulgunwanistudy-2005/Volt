<script lang="ts">
  import type {Snippet} from 'svelte';
  let {title, children, actions}: {title: string; children?: Snippet; actions?: Snippet} = $props();
</script>

<header class="head">
  <h1 id="page-heading" tabindex="-1">{title}</h1>
  <div class="side">
    {#if children}<div class="lede">{@render children()}</div>{/if}
    {#if actions}<div class="row">{@render actions()}</div>{/if}
  </div>
</header>

<style>
  .head { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); padding-block: clamp(24px, 3.5vw, 44px) clamp(20px, 3vw, 32px); }
  h1 { font-size: var(--step-4); padding-right: clamp(16px, 4vw, 56px); outline: none; }
  .side { border-left: 1px solid var(--rule); padding-left: clamp(16px, 4vw, 56px); display: grid; gap: 18px; align-content: start; }
  .lede { font-size: var(--step-0); }
  @media (max-width: 760px) {
    .head { grid-template-columns: 1fr; gap: 14px; }
    .side { border-left: 0; padding-left: 0; }
  }
</style>
