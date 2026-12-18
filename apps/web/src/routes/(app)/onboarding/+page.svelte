<script lang="ts">
  import {api, money, type Profile, type View} from '../../../lib/model';
  import {ledger} from '../../../lib/state.svelte';
  import PageHead from '../../../lib/ui/PageHead.svelte';
  import SetupSteps from '../../../lib/ui/SetupSteps.svelte';

  let view = $derived(ledger.view);
  let profile = $state<Profile>({name: 'My business', stage: 'Exploring', team: 1, revenue: '', budget: null, goal: '', interruptions: 3});
  let synced = $state(false);
  let kind = $state<'usage' | 'calendar'>('usage');
  let file = $state<File>();
  $effect(() => { if (view && !synced) { profile = {...view.profile}; synced = true; } });

  function confirm(event: SubmitEvent & {currentTarget: HTMLFormElement}, key: string) {
    event.preventDefault();
    const tool = new FormData(event.currentTarget).get('tool') || null;
    void ledger.run(() => api<View>('workspace/mapping', 'PUT', {key, tool}), 'Mapping confirmed.');
  }
  function evidence(event: SubmitEvent) {
    event.preventDefault();
    if (!file) { ledger.error = 'Choose a file to process.'; return; }
    const chosen = file;
    void ledger.run(() => api<View>('workspace/upload/' + kind, 'POST', chosen), kind === 'usage' ? 'Usage export processed.' : 'Calendar processed. Titles were used for categories, then dropped.');
  }
</script>

<svelte:head><title>Set up · Volt</title></svelte:head>

<PageHead title="Set up your workspace">
  Confirm what each charge is, tell Volt a little about the business, and add usage or calendar exports if you have them. Each step is yours to check.
  {#snippet actions()}<a class="btn primary" href="/workflow/">Continue to the workflow map</a>{/snippet}
</PageHead>

{#if ledger.view}<SetupSteps view={ledger.view} current="/onboarding/" />{/if}

{#if view}
  <div class="stack-lg">
    {#if view.audit.charges.length}
      <section class="stack" aria-labelledby="merchants">
        <div class="between"><h2 id="merchants" class="h3">Confirm your merchants</h2><p class="small muted">Suggested matches stay out of findings until you confirm them.</p></div>
        <ul class="merchants">
          {#each view.audit.charges as charge (charge.key)}
            <li>
              <form onsubmit={(e) => confirm(e, charge.key)}>
                <div>
                  <p class="desc">{charge.lines.at(-1)?.descriptor}</p>
                  <p class="small muted">{money(charge.monthly, charge.currency)} a month, {charge.cadence}. {charge.match === 'confirmed' ? 'Confirmed by you.' : charge.match === 'alias' ? 'Matched by name.' : charge.match === 'suggested' ? 'Suggested match. Please check.' : 'Not matched.'}</p>
                </div>
                <label class="field"><span class="visually-hidden">Tool for {charge.lines.at(-1)?.descriptor}</span>
                  <select name="tool" value={charge.tool ?? ''}>
                    <option value="">Not an AI or software tool</option>
                    {#each ledger.catalogue?.tools ?? [] as tool (tool.id)}<option value={tool.id}>{tool.name}</option>{/each}
                  </select>
                </label>
                <button class="btn" type="submit" disabled={ledger.pending}>Confirm</button>
              </form>
            </li>
          {/each}
        </ul>
      </section>
    {:else}
      <section class="sheet stack"><h2 class="h3">Start with a statement</h2><p class="muted">Merchant confirmation needs a card or bank statement.</p><div><a class="btn" href="/audit/">Upload a statement</a></div></section>
    {/if}

    <form class="panel stack" aria-labelledby="profile" onsubmit={(e) => { e.preventDefault(); void ledger.run(() => api<View>('workspace/profile', 'PUT', profile), 'Profile saved.'); }}>
      <h2 id="profile" class="h3">Business profile</h2>
      <div class="grid-form">
        <label class="field">Business name<input bind:value={profile.name} disabled={view.sample} maxlength="80" required /></label>
        <label class="field">Stage<input bind:value={profile.stage} maxlength="80" placeholder="Pre-seed" /></label>
        <label class="field">Team size<input type="number" min="1" bind:value={profile.team} required /></label>
        <label class="field">Revenue band<input bind:value={profile.revenue} maxlength="80" placeholder="Early recurring revenue" /></label>
        <label class="field">Monthly tool budget (USD)<input type="number" min="0" value={profile.budget ?? ''} oninput={(e) => profile.budget = e.currentTarget.value === '' ? null : e.currentTarget.valueAsNumber} /></label>
        <label class="field">Interruptions allowed a week<input type="number" min="0" max="20" bind:value={profile.interruptions} required /></label>
      </div>
      <label class="field">Goal for the next 90 days<textarea bind:value={profile.goal} maxlength="300"></textarea></label>
      <div><button class="btn" type="submit" disabled={ledger.pending}>Save profile</button></div>
    </form>

    {#if !view.sample}
      <form class="panel stack" aria-labelledby="evidence" onsubmit={evidence}>
        <h2 id="evidence" class="h3">Optional evidence</h2>
        <p class="muted small">Usage exports reveal idle seats and plans near their limit. Calendar exports (ICS) give hours per category per week; attendees are dropped while reading the file.</p>
        <div class="grid-form">
          <label class="field">Kind of file<select bind:value={kind}><option value="usage">Usage export (CSV or JSON)</option><option value="calendar">Calendar export (ICS)</option></select></label>
          <label class="field">File<input type="file" accept=".csv,.json,.ics" onchange={(e) => file = e.currentTarget.files?.[0]} required /></label>
        </div>
        <div><button class="btn" type="submit" disabled={ledger.pending}>Process file</button></div>
      </form>
    {/if}
  </div>
{/if}

<style>
  .h3 { font-size: var(--step-2); }
  .merchants { list-style: none; margin: 0; padding: 0; border-top: 1px solid var(--rule); }
  .merchants li { border-bottom: 1px solid var(--rule); }
  .merchants form { display: grid; grid-template-columns: minmax(0, 1fr) minmax(200px, 280px) auto; gap: 16px; align-items: center; padding: 12px 0; }
  .desc { font-family: var(--mono); font-size: var(--step--1); }
  @media (max-width: 760px) { .merchants form { grid-template-columns: 1fr; gap: 8px; } }
</style>
