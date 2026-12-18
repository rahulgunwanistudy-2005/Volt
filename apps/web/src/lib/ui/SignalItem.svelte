<script lang="ts">
  import type {Signal} from '../model';
  import Figure from './Figure.svelte';
  // One trigger: what kind it is, what happened, and why it scored where it did.
  let {signal, hideAnswer = false, open, compact = false}:
    {signal: Signal; hideAnswer?: boolean; open?: (workflow: string) => void; compact?: boolean} = $props();
</script>

<div class="signal" class:compact>
  <div class="top">
    <span class="pill quiet">{signal.kind}</span>
    {#if signal.score !== null}<Figure why={signal.why}><span class="num small muted">score {signal.score.toFixed(1)}</span></Figure>{/if}
  </div>
  {#if signal.workflow && open}
    <button class="link" onclick={() => open?.(signal.workflow ?? '')}>{signal.title}</button>
  {:else}
    <p class="title">{signal.title}</p>
  {/if}
  <p class="small muted">{hideAnswer ? 'Worth a decision this week. Open it to make your gut call first.' : signal.detail}</p>
</div>

<style>
  .signal { display: grid; gap: 6px; align-content: start; }
  .top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .title { font-weight: 500; }
  .link { background: none; border: 0; padding: 0; font: 500 var(--step-0) var(--sans); color: var(--ink); text-align: left; text-decoration: underline; text-underline-offset: 3px; cursor: pointer; }
</style>
