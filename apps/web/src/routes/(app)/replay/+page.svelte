<script lang="ts">
  import PageHead from '../../../lib/ui/PageHead.svelte';
</script>

<svelte:head><title>Replay · Volt</title></svelte:head>

<PageHead title="Replay">
  Would Volt have called it? Replay runs the engine on a founder’s data cut off at a past date, then compares its cards with what that founder actually did afterwards.
</PageHead>

<div class="stack-lg">
  <section class="count sheet">
    <p class="num big">0</p>
    <div><p><strong>consented founders so far</strong></p><p class="muted small">Hit rate, false alarms and misses appear here once real founders take part. Synthetic cases are never shown as real ones.</p></div>
  </section>

  <section class="split">
    <h2 class="h3">How a replay works</h2>
    <ol class="steps">
      <li><strong>Consent and anonymise.</strong> A separate consent form. Personal names are removed and amounts can be bucketed on request. Replay data is stored apart and deleted after the study.</li>
      <li><strong>Cut off the past.</strong> The engine sees only workflow snapshots dated on or before the cutoff.</li>
      <li><strong>Compare with what happened.</strong> The founder fills in a sheet of the cancellations, switches and changes they actually made.</li>
      <li><strong>Score it.</strong> A hit agrees on step and action. A false alarm is a card the founder did not act on. A miss is an action Volt did not suggest.</li>
    </ol>
  </section>

  <section class="split">
    <h2 class="h3">Run it yourself</h2>
    <div class="stack">
      <pre class="num"><code>PYTHONPATH=packages/engine uv run python -m qm.replay study/private/anonymous-input.json</code></pre>
      <p class="small muted">The input format, consent form and recruiting message are in the <a href="https://github.com/rahulgunwanistudy-2005/QuarterMaster/blob/main/docs/replay-report.md">replay report</a>.</p>
    </div>
  </section>
</div>

<style>
  .h3 { font-size: var(--step-2); }
  .count { display: flex; gap: 24px; align-items: center; }
  .big { font-size: var(--step-5); line-height: 1; }
  .split { display: grid; grid-template-columns: minmax(0, .8fr) minmax(0, 1.2fr); gap: clamp(20px, 4vw, 64px); border-top: 1px solid var(--rule); padding-top: 28px; }
  .steps { margin: 0; padding-left: 1.4em; display: grid; gap: 14px; }
  pre { margin: 0; padding: 14px 16px; background: var(--sheet); border-radius: var(--radius-s); overflow-x: auto; font-size: var(--step--1); }
  @media (max-width: 760px) { .split { grid-template-columns: 1fr; } }
</style>
