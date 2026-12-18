<script lang="ts">
  import type {Bin} from '../model';
  let {before, after}: {before: Bin[]; after: Bin[]} = $props();
  const S = 300;
  const pad = 40;
  const at = (v: number) => pad + v * (S - pad * 1.5);
  const flip = (v: number) => S - pad - v * (S - pad * 1.5);
  let total = $derived(before.reduce((sum, b) => sum + b.count, 0) || 1);
  const r = (count: number) => 4 + Math.sqrt(count / total) * 16;
  let label = $derived(`Reliability diagram. Before calibration: ${before.map((b) => `${b.count} answers at ${(b.confidence * 100).toFixed(0)}% confidence were ${(b.accuracy * 100).toFixed(0)}% correct`).join('; ')}. After calibration: ${after.map((b) => `${b.count} at ${(b.confidence * 100).toFixed(0)}% confidence, ${(b.accuracy * 100).toFixed(0)}% correct`).join('; ')}.`);
</script>

<figure class="rel">
  <svg viewBox="0 0 {S} {S}" role="img" aria-label={label}>
    {#each [0, 0.25, 0.5, 0.75, 1] as t (t)}
      <line x1={at(0)} x2={at(1)} y1={flip(t)} y2={flip(t)} class="grid" />
      <text x={at(0) - 8} y={flip(t) + 4} text-anchor="end" class="tick">{t * 100}%</text>
      <text x={at(t)} y={S - pad + 18} text-anchor="middle" class="tick">{t * 100}%</text>
    {/each}
    <line x1={at(0)} y1={flip(0)} x2={at(1)} y2={flip(1)} class="ideal" />
    {#each before as bin, i (i)}
      <circle cx={at(bin.confidence)} cy={flip(bin.accuracy)} r={r(bin.count)} class="before" />
    {/each}
    {#each after as bin, i (i)}
      <circle cx={at(bin.confidence)} cy={flip(bin.accuracy)} r={r(bin.count)} class="after" />
    {/each}
    <text x={at(0.5)} y={S - 4} text-anchor="middle" class="tick">stated confidence</text>
    <text x="10" y={flip(0.5)} text-anchor="middle" class="tick" transform="rotate(-90 10 {flip(0.5)})">share correct</text>
  </svg>
  <figcaption class="small muted"><span class="key before-key"></span> before calibration <span class="key after-key"></span> after. Circle area is the number of answers. The diagonal is perfect calibration.</figcaption>
</figure>

<style>
  .rel { margin: 0; max-width: 360px; }
  svg { width: 100%; height: auto; overflow: visible; }
  .grid { stroke: var(--rule); }
  .ideal { stroke: var(--ink); stroke-dasharray: 3 4; }
  .tick { fill: var(--slate); font: 11px var(--mono); }
  .before { fill: none; stroke: var(--slate); stroke-width: 1.5; }
  .after { fill: var(--pine); fill-opacity: .85; stroke: var(--paper); }
  .key { display: inline-block; width: 10px; height: 10px; border-radius: 50%; vertical-align: -1px; margin-left: 6px; }
  .before-key { border: 1.5px solid var(--slate); }
  .after-key { background: var(--pine); }
</style>
