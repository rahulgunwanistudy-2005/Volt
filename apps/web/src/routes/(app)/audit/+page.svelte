<script lang="ts">
  import {api, money, shortDate, type View} from '../../../lib/model';
  import {ledger} from '../../../lib/state.svelte';
  import Figure from '../../../lib/ui/Figure.svelte';
  import PageHead from '../../../lib/ui/PageHead.svelte';
  import SetupSteps from '../../../lib/ui/SetupSteps.svelte';

  let file = $state<File>();
  let mapColumns = $state(false);
  let mapping = $state({date: 'Date', merchant: 'Description', amount: 'Amount', currency: '', date_order: '', charge_sign: ''});
  let view = $derived(ledger.view);
  let audit = $derived(view?.audit);
  let renewalsSoon = $derived(audit?.charges.filter((c) => c.cadence === 'annual' && c.renewal && days(c.renewal, audit.as_of) <= 30 && days(c.renewal, audit.as_of) >= 0) ?? []);
  const order = ['Plan limit', 'Renewal', 'Idle', 'Overlap'];
  let findings = $derived([...(audit?.findings ?? [])].sort((a, b) => order.indexOf(a.kind) - order.indexOf(b.kind)));

  /** What acting on a finding could save each month: an idle tool's full cost, or the cheaper of two overlapping tools. */
  function saving(finding: {kind: string; keys: string[]}) {
    const rows = audit?.charges.filter((c) => finding.keys.includes(c.key)) ?? [];
    if (finding.kind === 'Idle') return rows.reduce((sum, c) => sum + Number(c.monthly), 0);
    if (finding.kind === 'Overlap' && rows.length > 1) return Math.min(...rows.map((c) => Number(c.monthly)));
    return 0;
  }
  let savings = $derived.by(() => {
    const counted: string[] = [];
    let total = 0;
    for (const finding of findings.filter((f) => f.kind === 'Idle').concat(findings.filter((f) => f.kind === 'Overlap'))) {
      const rows = audit?.charges.filter((c) => finding.keys.includes(c.key) && !counted.includes(c.key)) ?? [];
      if (finding.kind === 'Idle') rows.forEach((c) => { counted.push(c.key); total += Number(c.monthly); });
      else if (rows.length > 1) { const cheapest = rows.reduce((a, b) => Number(a.monthly) <= Number(b.monthly) ? a : b); counted.push(cheapest.key); total += Number(cheapest.monthly); }
    }
    return total;
  });
  function days(iso: string, from: string) { return Math.round((Date.parse(iso) - Date.parse(from)) / 86400000); }

  async function upload(event: SubmitEvent) {
    event.preventDefault();
    if (!file) { ledger.error = 'Choose a CSV file to audit.'; return; }
    const headers: Record<string, string> = {};
    if (mapColumns) headers['X-Column-Mapping'] = encodeURIComponent(JSON.stringify(Object.fromEntries(Object.entries(mapping).filter(([, v]) => v))));
    const chosen = file;
    await ledger.run(() => api<View>('workspace/upload/statement', 'POST', chosen, headers), 'Statement audited. Check each merchant mapping below.');
  }
</script>

<svelte:head><title>Stack audit · Volt</title></svelte:head>

<PageHead title="Stack audit">
  
    {#if audit?.line_count}
      Every finding below points to the statement rows behind it. Spend uses recent charges and monthly equivalents for annual plans.
    {:else}
      Upload a card or bank statement as CSV. Volt finds recurring tools, overlaps, idle seats, renewals and plans near their limit. Nothing is bought or cancelled.
    {/if}
  
  {#snippet actions()}
    {#if audit?.line_count}
      <a class="btn primary" href={view?.sample ? '/today/' : '/onboarding/'}>{view?.sample ? 'Open today’s decisions' : 'Confirm merchant mappings'}</a>
    {/if}
  {/snippet}
</PageHead>

{#if ledger.view}<SetupSteps view={ledger.view} current="/audit/" />{/if}

{#if !view}
  <div class="stack"><div class="skeleton" style="height: 88px"></div><div class="skeleton" style="height: 240px"></div></div>
{:else if !audit?.line_count}
  <form class="upload sheet" onsubmit={upload}>
    <div class="stack">
      <h2 class="h3">Upload a statement</h2>
      <p class="muted small">A CSV with a date, a merchant description and an amount per row. Twelve months gives the best renewal estimates. The file is parsed in memory and only the rows are kept, for 24 hours of inactivity at most.</p>
      <label class="field">Statement CSV
        <input type="file" accept=".csv,text/csv" onchange={(e) => file = e.currentTarget.files?.[0]} required />
      </label>
      <label class="row small"><input type="checkbox" bind:checked={mapColumns} /> My columns have other names, or charges are negative numbers</label>
      {#if mapColumns}
        <div class="grid-form">
          <label class="field">Date column<input bind:value={mapping.date} required /></label>
          <label class="field">Merchant column<input bind:value={mapping.merchant} required /></label>
          <label class="field">Amount column<input bind:value={mapping.amount} required /></label>
          <label class="field">Currency column<input bind:value={mapping.currency} placeholder="Optional" /></label>
          <label class="field">Date order<select bind:value={mapping.date_order}><option value="">Detect</option><option value="MDY">Month first</option><option value="DMY">Day first</option></select></label>
          <label class="field">Charges are<select bind:value={mapping.charge_sign}><option value="">Detect</option><option value="positive">Positive</option><option value="negative">Negative</option></select></label>
        </div>
      {/if}
      <div class="row">
        <button class="btn primary lg" type="submit" disabled={ledger.pending}>{ledger.pending ? 'Auditing' : 'Run stack audit'}</button>
        <button class="btn lg" type="button" disabled={ledger.pending} onclick={() => ledger.sample()}>Use fictional Lumen instead</button>
      </div>
    </div>
    <aside class="help small">
      <h3 class="h4">Where to find the file</h3>
      <p class="muted">Most banks and card providers offer “Download transactions” or “Export to CSV” on the statement page. Choose the widest date range available.</p>
      <p><a href="https://github.com/rahulgunwanistudy-2005/QuarterMaster/blob/main/docs/recruiting.md">Export guide</a></p>
    </aside>
  </form>
{:else}
  <section class="summary" aria-label="Statement summary">
    <div class="lead-cell"><p class="small muted">Possible savings a month</p><p class="num big"><Figure why="Every idle tool's monthly cost, plus the cheaper tool in each overlap. Nothing is counted twice. Only you decide what to cancel.">{money(savings)}</Figure></p></div>
    {#each Object.entries(audit.totals) as [currency, total] (currency)}
      <div><p class="small muted">Monthly AI and software spend</p><p class="num big">{money(total, currency)}</p></div>
    {/each}
    <div><p class="small muted">Recurring tools</p><p class="num big">{audit.charges.length}</p></div>
    <div><p class="small muted">Findings to review</p><p class="num big">{audit.findings.length}</p></div>
    <div><p class="small muted">Annual renewals in 30 days</p><p class="num big">{renewalsSoon.length}</p></div>

  </section>

  <section class="stack" aria-labelledby="findings">
    <h2 id="findings" class="h3">Findings</h2>
    {#each findings as finding (finding.kind + finding.title)}
      {@const rows = audit.charges.filter((c) => finding.keys.includes(c.key))}
      <details class="disclose finding">
        <summary><span><span class="pill quiet">{finding.kind}</span> <span class="title">{finding.title}</span></span><span class="num muted">{saving(finding) ? 'save up to ' + money(saving(finding)) : money(rows.reduce((sum, c) => sum + Number(c.monthly), 0), rows[0]?.currency) + ' at stake'} / mo</span></summary>
        <div class="evidence">
          <p>{finding.detail}</p>
          <table class="ledger">
            <thead><tr><th scope="col">Tool</th><th scope="col">Latest row</th><th scope="col">Date</th><th scope="col" class="right">Charge</th></tr></thead>
            <tbody>
              {#each rows as charge (charge.key)}
                {@const line = charge.lines.at(-1)}
                <tr><td>{charge.name}</td><td class="num">Row {line?.row}</td><td class="num">{line?.date}</td><td class="num right">{money(line?.amount ?? 0, charge.currency)}</td></tr>
              {/each}
            </tbody>
          </table>
        </div>
      </details>
    {:else}
      <p class="muted">No overlaps, idle tools, upcoming annual renewals or plans near a limit were found in this statement.</p>
    {/each}
  </section>

  <section class="stack ledger-section" aria-labelledby="statement">
    <div class="between"><h2 id="statement" class="h3">Statement ledger</h2><p class="small muted">{audit.line_count} rows read, as of {shortDate(audit.as_of)}</p></div>
    <div class="scroll-x">
      <table class="ledger">
        <thead><tr><th scope="col">Merchant</th><th scope="col">Mapped to</th><th scope="col">Cadence</th><th scope="col">Renewal</th><th scope="col" class="right">Monthly</th></tr></thead>
        <tbody>
          {#each audit.charges as charge (charge.key)}
            <tr>
              <td>{charge.lines.at(-1)?.descriptor}<span class="small muted block">{charge.lines.length} rows</span></td>
              <td>{charge.name}<span class="small muted block">{charge.match === 'alias' ? 'Matched by name' : charge.match === 'confirmed' ? 'Confirmed by you' : charge.match === 'suggested' ? 'Suggested, needs your check' : 'Not matched'}</span></td>
              <td>{charge.cadence}</td>
              <td class="num">{charge.renewal ?? 'Unverified'}</td>
              <td class="num right">{money(charge.monthly, charge.currency)}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
{/if}

<style>
  .h3 { font-size: var(--step-2); }
  .h4 { font: 600 var(--step-0)/1.4 var(--sans); }
  .upload { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: clamp(20px, 4vw, 48px); }
  .help { border-left: 1px solid var(--rule); padding-left: clamp(16px, 3vw, 32px); display: grid; gap: 10px; align-content: start; }
  .summary { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); border-block: 1px solid var(--rule); margin-bottom: 40px; }
  .summary > div { padding: 18px 20px 20px 0; }
  .summary > div + div { border-left: 1px solid var(--rule); padding-left: 20px; }
  .big { font-size: var(--step-3); line-height: 1.1; margin-top: 4px; }
  .lead-cell .big { color: var(--ink); }
  .lead-cell { position: relative; }
  .lead-cell::before { content: ""; position: absolute; left: 0; right: 20px; top: -1px; height: 3px; background: var(--ink); }
  .finding .title { margin-left: 8px; }
  .finding summary .num { margin-left: auto; }
  .evidence { display: grid; gap: 12px; padding: 0 0 18px; }
  .ledger-section { margin-top: 48px; }
  .block { display: block; }
  @media (max-width: 900px) {
    .summary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .summary > div:nth-child(odd) { border-left: 0; padding-left: 0; }
    .summary > div:nth-child(n+3) { border-top: 1px solid var(--rule); }
    .upload { grid-template-columns: 1fr; }
    .help { border-left: 0; padding-left: 0; }
  }
</style>
