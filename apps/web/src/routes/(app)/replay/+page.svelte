<script lang="ts">
  import {api, money, shortDate, type ReplayOutcome, type ReplayResult} from '../../../lib/model';
  import PageHead from '../../../lib/ui/PageHead.svelte';

  let file = $state<File>();
  let cutoff = $state('');
  let result = $state<ReplayResult>();
  let labels = $state<Record<string, [ReplayOutcome, string]>>({});
  let running = $state(false);
  let error = $state('');
  const outcomes: ReplayOutcome[] = ['stopped', 'changed price', 'kept', 'unrelated'];
  let acted = $derived(result?.observed.filter((row) => row.inferred !== 'kept' || labels[row.key]) ?? []);

  async function run(withLabels: boolean) {
    if (!file) { error = 'Choose your statement CSV first.'; return; }
    running = true;
    error = '';
    try {
      const headers: Record<string, string> = withLabels ? {'X-Replay-Labels': encodeURIComponent(JSON.stringify({labels}))} : {};
      result = await api<ReplayResult>('replay' + (cutoff ? `?cutoff=${cutoff}` : ''), 'POST', file, headers);
      if (!withLabels) labels = {};
    } catch (failure) {
      error = failure instanceof Error ? failure.message : 'The replay could not run.';
    } finally {
      running = false;
    }
  }
  function confirm(key: string, outcome: ReplayOutcome, note = labels[key]?.[1] ?? '') { labels = {...labels, [key]: [outcome, note]}; }
</script>

<svelte:head><title>Replay · Volt</title></svelte:head>

<PageHead title="Replay">
  Would Volt have called it? Replay audits only the months of your statement before a past date, then checks its flags against what you actually did afterwards.
</PageHead>

<div class="stack-lg">
  <form class="sheet run" onsubmit={(e) => { e.preventDefault(); void run(false); }}>
    <div class="stack">
      <h2 class="h3">Replay your own statement</h2>
      <p class="muted small">Use a CSV covering at least six months. The file is read in memory, scored and discarded. Nothing is stored, and the result is shown only to you.</p>
      <div class="grid-form">
        <label class="field">Statement CSV<input type="file" accept=".csv,text/csv" onchange={(e) => file = e.currentTarget.files?.[0]} required /></label>
        <label class="field">Replay from<input type="date" bind:value={cutoff} /><span class="small muted">Leave empty for 120 days before your last row.</span></label>
      </div>
      <div><button class="btn primary lg" type="submit" disabled={running}>{running ? 'Replaying' : 'Run the replay'}</button></div>
      {#if error}<p class="notice error" role="alert">{error}</p>{/if}
    </div>
    <aside class="small how">
      <h3 class="h4">How it is scored</h3>
      <p class="muted"><strong>Hit:</strong> Volt flagged an overlap or idle tool that you later dropped or changed.</p>
      <p class="muted"><strong>False alarm:</strong> a flag on tools you kept.</p>
      <p class="muted"><strong>Miss:</strong> a tool you dropped that Volt never flagged.</p>
    </aside>
  </form>

  {#if result}
    <section class="stack" aria-labelledby="happened">
      <div class="between"><h2 id="happened" class="h3">What happened after {shortDate(result.cutoff)}</h2><p class="small muted">Through {shortDate(result.through)}, {result.statement_rows} rows</p></div>
      <p class="muted">Volt read these from the later months of your statement. Check each one: a charge can stop because a card changed, not because you cancelled.</p>
      {#if acted.length}
        <div class="scroll-x">
          <table class="ledger">
            <thead><tr><th scope="col">Tool</th><th scope="col">Volt read</th><th scope="col">What really happened</th><th scope="col">Note</th></tr></thead>
            <tbody>
              {#each acted as row (row.key)}
                <tr>
                  <td>{row.name}<span class="small muted block">last {row.last_charge}, {money(row.before)}{row.after ? ' → ' + money(row.after) : ''}</span></td>
                  <td>{row.inferred}</td>
                  <td><label class="field"><span class="visually-hidden">What happened to {row.name}</span>
                    <select value={labels[row.key]?.[0] ?? row.inferred} onchange={(e) => confirm(row.key, e.currentTarget.value as ReplayOutcome)}>
                      {#each outcomes as item (item)}<option value={item}>{item}</option>{/each}
                    </select></label></td>
                  <td><label class="field"><span class="visually-hidden">Note for {row.name}</span>
                    <input value={labels[row.key]?.[1] ?? ''} maxlength="200" placeholder="Why, in a few words" oninput={(e) => confirm(row.key, labels[row.key]?.[0] ?? row.inferred, e.currentTarget.value)} /></label></td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
        <div class="row"><button class="btn" disabled={running} onclick={() => { for (const row of acted) if (!labels[row.key]) confirm(row.key, row.inferred); void run(true); }}>Confirm outcomes and rescore</button>
          <span class="small muted">{result.unconfirmed ? `${result.unconfirmed} outcome${result.unconfirmed === 1 ? '' : 's'} not yet confirmed by you.` : 'All outcomes confirmed by you.'}</span></div>
      {:else}
        <p class="muted">Every recurring charge continued after the cutoff. Try an earlier date.</p>
      {/if}
    </section>

    <section class="score" aria-label="Replay score">
      <div><p class="small muted">Hit rate</p><p class="num big">{result.hit_rate === null ? '—' : Math.round(result.hit_rate * 100) + '%'}</p></div>
      <div><p class="small muted">Hits</p><p class="num big">{result.hits}</p></div>
      <div><p class="small muted">False alarms</p><p class="num big">{result.false_alarms}</p></div>
      <div><p class="small muted">Misses</p><p class="num big">{result.misses}</p></div>
    </section>

    <section class="stack">
      <h2 class="h3">Each flag Volt raised at the cutoff</h2>
      {#each result.flags as flag (flag.kind + flag.title)}
        <div class="flag"><span class="pill" class:volt={flag.result === 'hit'}>{flag.result}</span><div><p><strong>{flag.kind}: {flag.title}</strong></p><p class="small muted">{flag.detail}</p></div></div>
      {:else}<p class="muted">Volt raised no overlap or idle flags before the cutoff.</p>{/each}
      {#if result.missed.length}<p class="small"><strong>Missed:</strong> {result.missed.join(', ')}</p>{/if}
      <p class="small muted">To include this in the submission, save the result with your consent. Only counts and tool names are published, never amounts or other rows.</p>
    </section>
  {/if}

  <section class="split">
    <h2 class="h3">From the command line</h2>
    <div class="stack">
      <pre class="num"><code>PYTHONPATH=packages/engine uv run python -m qm.replay_statement statement.csv --labels outcomes.csv</code></pre>
      <p class="small muted">The labels file has merchant, outcome and note columns. See the <a href="https://github.com/rahulgunwanistudy-2005/QuarterMaster/blob/main/docs/replay-report.md">replay report</a> for the method.</p>
    </div>
  </section>
</div>

<style>
  .h3 { font-size: var(--step-2); }
  .h4 { font: 600 var(--step-0)/1.4 var(--sans); }
  .block { display: block; }
  .run { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: clamp(20px, 4vw, 48px); }
  .how { border-left: 1px solid var(--rule); padding-left: clamp(16px, 3vw, 32px); display: grid; gap: 8px; align-content: start; }
  .score { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border-block: 1px solid var(--rule); }
  .score > div { padding: 16px 20px 18px 0; }
  .score > div + div { border-left: 1px solid var(--rule); padding-left: 20px; }
  .big { font-size: var(--step-3); line-height: 1.1; margin-top: 4px; }
  .flag { display: grid; grid-template-columns: 110px 1fr; gap: 12px; border-top: 1px solid var(--rule); padding-top: 12px; align-items: start; }
  .split { display: grid; grid-template-columns: minmax(0, .8fr) minmax(0, 1.2fr); gap: clamp(20px, 4vw, 64px); border-top: 1px solid var(--rule); padding-top: 28px; }
  pre { margin: 0; padding: 14px 16px; background: var(--sheet); border-radius: var(--radius-s); overflow-x: auto; font-size: var(--step--1); }
  @media (max-width: 760px) {
    .run, .split { grid-template-columns: 1fr; }
    .how { border-left: 0; padding-left: 0; }
    .score { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .score > div:nth-child(3) { border-left: 0; padding-left: 0; }
  }
</style>
