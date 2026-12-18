<script lang="ts">
  import {compare, curves, money, type Card, type Kind} from '../model';

  let {card, hourly, volume, quality, max, tone = 'paper', title}:
    {card: Card; hourly: number; volume: number; quality: number; max: number; tone?: 'paper' | 'field'; title?: string} = $props();

  const W = 640;
  const H = 340;
  const pad = {top: 24, right: 112, bottom: 40, left: 64};

  let series = $derived(curves(card, hourly, quality, max));
  let now = $derived(compare(card, hourly, volume, quality));
  let values = $derived([0, ...[...series.values()].flat().map((point) => point.value)]);
  let low = $derived(Math.min(...values));
  let high = $derived(Math.max(...values));
  let span = $derived(high - low || 1);
  let top = $derived(high + span * 0.08);
  let bottom = $derived(low - span * 0.08);
  const x = (v: number) => pad.left + (v / max) * (W - pad.left - pad.right);
  let y = $derived((v: number) => pad.top + ((top - v) / (top - bottom)) * (H - pad.top - pad.bottom));

  /** Volumes where the top-ranked option changes: the break-even points the founder can act on. */
  let flips = $derived.by(() => {
    const found: {volume: number; from: Kind; to: Kind}[] = [];
    let previous: Kind | undefined;
    for (let v = 0; v <= max; v++) {
      const leader = compare(card, hourly, v, quality).winner;
      if (leader.blocked) continue;
      if (previous && leader.kind !== previous) found.push({volume: v, from: previous, to: leader.kind});
      previous = leader.kind;
    }
    return found;
  });

  function path(points: {volume: number; value: number}[]) {
    return points.map((p, i) => `${i ? 'L' : 'M'}${x(p.volume).toFixed(1)} ${y(p.value).toFixed(1)}`).join(' ');
  }
  function belowZero(points: {volume: number; value: number}[]) {
    const clipped = points.map((p) => ({...p, value: Math.min(p.value, 0)}));
    return `${path(clipped)} L${x(clipped.at(-1)!.volume)} ${y(0)} L${x(clipped[0].volume)} ${y(0)} Z`;
  }
  let ticks = $derived.by(() => {
    const step = niceStep((top - bottom) / 4);
    const out: number[] = [];
    for (let v = Math.ceil(bottom / step) * step; v <= top; v += step) out.push(Math.round(v) || 0);
    return out;
  });
  function niceStep(raw: number) {
    const power = 10 ** Math.floor(Math.log10(raw || 1));
    return [1, 2, 2.5, 5, 10].map((m) => m * power).find((m) => m >= raw) ?? 10 * power;
  }
  let xticks = $derived(Array.from({length: 5}, (_, i) => Math.round((max * i) / 4)));
  let winnerPoint = $derived(now.winner.value === null || now.winner.blocked ? null : {x: x(volume), y: y(Number(now.winner.value))});
  let summary = $derived(`${now.winner.blocked ? 'No option clears the quality bar' : now.winner.kind + ' ranks first'} at ${volume} a month.` +
    (flips.length ? ' ' + flips.map((f) => `${f.to} overtakes ${f.from} at ${f.volume} a month.`).join(' ') : ' The ranking does not change between 0 and ' + max + ' a month.'));
  // Label positions at the right edge, nudged apart so they never overlap.
  let labels = $derived.by(() => {
    const items = [...series.entries()].map(([kind, points]) => ({kind, y: y(points.at(-1)!.value)}))
      .sort((a, b) => a.y - b.y);
    for (let i = 1; i < items.length; i++) if (items[i].y - items[i - 1].y < 16) items[i].y = items[i - 1].y + 16;
    return items;
  });
</script>

<figure class="chart {tone}">
  {#if title}<figcaption class="caption">{title}</figcaption>{/if}
  <svg viewBox="0 0 {W} {H}" role="img" aria-label={summary}>
    <defs>
      <pattern id="hatch-{tone}" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
        <line x1="0" y1="0" x2="0" y2="7" class="hatch" stroke-width="1.2" />
      </pattern>
    </defs>
    {#each ticks as tick (tick)}
      <line x1={pad.left} x2={W - pad.right} y1={y(tick)} y2={y(tick)} class={tick === 0 ? 'zero' : 'grid'} />
      <text x={pad.left - 10} y={y(tick) + 4} text-anchor="end" class="tick num">{money(tick).replace('.00', '')}</text>
    {/each}
    {#each xticks as tick (tick)}
      <text x={x(tick)} y={H - pad.bottom + 20} text-anchor="middle" class="tick num">{tick}</text>
    {/each}
    <text x={W - pad.right} y={H - 6} text-anchor="end" class="tick">tasks a month</text>

    {#each [...series.entries()] as [kind, points] (kind)}
      {#if kind !== 'Keep' && points.some((p) => p.value < 0)}
        <path d={belowZero(points)} fill="url(#hatch-{tone})" opacity=".9" />
      {/if}
    {/each}
    {#each flips as flip (flip.volume + flip.to)}
      <line x1={x(flip.volume)} x2={x(flip.volume)} y1={pad.top} y2={H - pad.bottom} class="flip" />
      <text x={x(flip.volume) + 6} y={pad.top + 12} class="flip-label">{flip.to} from {flip.volume}</text>
    {/each}
    {#each [...series.entries()] as [kind, points] (kind)}
      <path d={path(points)} fill="none" class:lead={kind === now.winner.kind} class="line" />
    {/each}
    {#each labels as label (label.kind)}
      <text x={W - pad.right + 10} y={label.y + 4} class="end" class:lead={label.kind === now.winner.kind}>{label.kind}</text>
    {/each}
    <line x1={x(volume)} x2={x(volume)} y1={pad.top} y2={H - pad.bottom} class="now" />
    {#if winnerPoint}
      <circle cx={winnerPoint.x} cy={winnerPoint.y} r="7" class="dot" />
      <circle cx={winnerPoint.x} cy={winnerPoint.y} r="3" class="dot-core" />
    {/if}
  </svg>
  <p class="visually-hidden">{summary}</p>
</figure>

<style>
  .chart { --c-ink: var(--ink); --c-muted: var(--mist); --c-grid: var(--rule); --c-hatch: var(--olive); margin: 0; }
  .chart.field { --c-ink: #ffffff; --c-muted: rgba(255,255,255,.55); --c-grid: rgba(255,255,255,.14); --c-hatch: rgba(255,255,255,.4); }
  svg { width: 100%; height: auto; display: block; overflow: visible; }
  .caption { font-size: var(--step--1); color: var(--c-muted); margin-bottom: 6px; }
  .grid { stroke: var(--c-grid); stroke-width: 1; }
  .zero { stroke: var(--c-muted); stroke-width: 1; }
  .tick { fill: var(--c-muted); font-size: 12px; font-family: var(--sans); }
  .tick.num { font-family: var(--mono); }
  .hatch { stroke: var(--c-hatch); }
  .line { stroke: var(--c-muted); stroke-width: 1.5; transition: d .35s ease; }
  .line.lead { stroke: var(--c-ink); stroke-width: 2.25; }
  .end { fill: var(--c-muted); font-size: 12.5px; font-family: var(--sans); }
  .end.lead { fill: var(--c-ink); font-weight: 600; }
  .flip { stroke: var(--c-ink); stroke-dasharray: 3 4; stroke-width: 1; opacity: .7; }
  .flip-label { fill: var(--c-ink); font-size: 12px; font-family: var(--sans); }
  .now { stroke: var(--c-grid); stroke-width: 1; }
  .dot { fill: var(--volt); stroke: #16170b; stroke-width: 1.5; transition: cx .3s ease, cy .3s ease; }
  .dot-core { fill: #16170b; transition: cx .3s ease, cy .3s ease; }
</style>
