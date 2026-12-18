<script lang="ts">
  import {money, type Decision, type View} from './model';
  let {decision, workspace, pending, save}:
    {decision:Decision; workspace:View; pending:boolean; save:(path:string, payload:unknown)=>void} = $props();

  function formData(event: SubmitEvent & {currentTarget: HTMLFormElement}, kind: 'pilot' | 'outcome') {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const payload: Record<string, string | number> = {decision_id: decision.id};
    for (const [key, value] of data) {
      payload[key] = key === 'note' || key === 'monthly_cost' ? String(value) : Number(value);
    }
    save('workspace/' + kind, payload);
  }

  let days = $derived(Math.floor((Date.parse(workspace.audit.as_of) - Date.parse(decision.at)) / 86400000));
  let result = $derived(workspace.pilots?.[decision.id]);
</script>

{#if decision.action === 'Pilot'}
  <details class="disclose">
    <summary>Founder-run pilot scorecard</summary>
    <p>Run the same task both ways. Remove the tool names before asking a reviewer to score each output.</p>
    <form class="stack pad" onsubmit={(e) => formData(e,'pilot')}>
      <div class="grid-form">
        <label class="field">Current minutes<input type="number" name="baseline_minutes" min="0" max="60000" required value={result?.baseline_minutes ?? ''} /></label>
        <label class="field">Pilot minutes<input type="number" name="trial_minutes" min="0" max="60000" required value={result?.trial_minutes ?? ''} /></label>
        <label class="field">Current quality (1–3)<input type="number" name="baseline_quality" min="1" max="3" required value={result?.baseline_quality ?? ''} /></label>
        <label class="field">Pilot quality (1–3)<input type="number" name="trial_quality" min="1" max="3" required value={result?.trial_quality ?? ''} /></label>
      </div>
      <label class="field">Reviewer note<textarea name="note" maxlength="300" value={result?.note ?? ''}></textarea></label>
      <div class="row"><button class="btn" disabled={pending} type="submit">Save pilot scorecard</button>
        {#if result}<span class="small muted">Time change: {result.baseline_minutes - result.trial_minutes} min saved per task.</span>{/if}
      </div>
    </form>
  </details>
{:else if decision.action === 'Adopt'}
  {#each ([30, 90] as const) as checkpoint (checkpoint)}
    {@const outcome = workspace.outcomes?.find((item) => item.decision_id === decision.id && item.checkpoint === checkpoint)}
    {#if checkpoint <= days}
      <details class="disclose">
        <summary>{checkpoint}-day outcome{outcome ? ' · recorded' : ' · due'}</summary>
        <form class="stack pad" onsubmit={(e) => formData(e,'outcome')}>
          <input type="hidden" name="checkpoint" value={checkpoint} />
          <div class="grid-form">
            <label class="field">Measured monthly minutes<input type="number" min="0" max="10000000" name="monthly_minutes" value={outcome?.monthly_minutes ?? ''} required /></label>
            <label class="field">Actual monthly cost (USD)<input type="number" min="0" max="1000000" step="0.01" name="monthly_cost" value={outcome?.monthly_cost ?? ''} required /></label>
          </div>
          <label class="field">Outcome note<textarea name="note" value={outcome?.note ?? ''} maxlength="300"></textarea></label>
          <div class="row"><button class="btn" disabled={pending} type="submit">Save outcome</button>{#if outcome}<span class="small muted">{outcome.monthly_minutes} minutes and {money(outcome.monthly_cost)} per month.</span>{/if}</div>
        </form>
      </details>
    {/if}
  {/each}
{/if}

<style>
  .pad { padding-bottom: 18px; }
</style>
