<script lang="ts">
  import {api, compare, kinds, money, type Card, type Decision, type Kind} from './model';

  let {card, gut, pending, date, saveGut, saveDecision, decisions, facts}:
    {card: Card; gut: Kind | undefined; pending: boolean; date: string; saveGut: (kind: Kind) => void;
     saveDecision: (input: Pick<Decision, 'action' | 'option' | 'reason' | 'until'>) => void;
     decisions: Decision[]; facts: {tool: string; field: string; value: string; url: string; quote: string; retrieved: string; stale: boolean}[]} = $props();

  let volumeOverride = $state<number | undefined>();
  let hourlyOverride = $state<number | undefined>();
  let qualityOverride = $state<number | undefined>();
  let reason = $state('');
  let until = $state('');
  let action = $state<Decision['action']>('Adopt');
  let selected = $state<Kind | ''>('');
  let explanation = $state<{sentences:string[]; method:string; review_note:string | null}>();
  let explaining = $state(false);
  async function generateExplanation() {
    explaining = true;
    try {
      explanation = await api('workspace/explain/' + card.step.id, 'POST');
    } catch {
      explanation = {sentences:card.explanation,method:'deterministic',review_note:'The explanation request was unavailable.'};
    } finally {
      explaining = false;
    }
  }
  let volume = $derived(volumeOverride ?? card.step.volume);
  let hourly = $derived(hourlyOverride ?? Number(card.step.hourly));
  let quality = $derived(qualityOverride ?? card.step.quality);
  let comparison = $derived(compare(card, hourly, volume, quality));
  let chosen = $derived(selected || card.winner.kind);
  let history = $derived(decisions.filter((d) => d.workflow === card.step.id));
  let relevantFacts = $derived(facts.filter((fact) => card.options.some((option) =>
    option.label.toLowerCase().includes(fact.tool.toLowerCase()))));
</script>

<article class="card stack">
  <div>
    <p class="footnote">{card.step.job} / {card.step.audience}</p>
    <h2>{card.step.title}</h2>
    <p class="muted">{card.step.note}</p>
  </div>
  {#if !gut}
    <fieldset>
      <legend>Your gut call</legend>
      <p>What would you do before seeing the comparison?</p>
      <div class="actions mt-3">
        {#each kinds as kind (kind)}
          <button disabled={pending} onclick={() => saveGut(kind)}>{kind}</button>
        {/each}
      </div>
    </fieldset>
  {:else}
    <div>
      <div class="standout" aria-live="polite">
        <span>{comparison.winner.blocked ? 'Needs your review' : comparison.winner.kind}
          <small class="block">{comparison.winner.label}</small>
        </span>
        {#if comparison.winner.value !== null && !comparison.winner.blocked}
          <span class="numbers" title="Hours saved × hourly value − change in spend − allocated switching cost">
            {money(comparison.winner.value)}<small> / mo</small>
          </span>
        {/if}
      </div>
      {#if card.flip}
        <p><strong>Break-even at {card.flip.volume} per month.</strong> At the original settings, {card.flip.option} first beats {card.flip.against} at that volume.</p>
      {/if}
      <p class="footnote mt-1">Gut call: {gut}. {card.confidence}.</p>
    </div>

    <!-- svelte-ignore a11y_no_noninteractive_tabindex (Keyboard scrolling for the comparison table) -->
    <div class="table-scroll" tabindex="0" role="region" aria-label="Five-option comparison">
      <table>
        <thead><tr><th scope="col">Option</th><th scope="col" class="amount">Monthly value</th><th scope="col">Assessment</th></tr></thead>
        <tbody>
          {#each comparison.options as option (option.kind)}
            <tr class:winner={option.kind === comparison.winner.kind && !option.blocked}>
              <td><strong>{option.kind}</strong><small>{option.label}</small></td>
              <td class="amount numbers" title={option.value === null ? '' : `${option.hours_saved} h saved × ${money(hourly)} − (${money(option.cost ?? 0)} − ${money(card.step.current.cost)}) − ${money(option.switching ?? 0)} ÷ ${card.step.payback}`}>{option.value === null ? '—' : money(option.value)}</td>
              <td>{option.blocked ?? (option.kind === comparison.winner.kind ? 'Recommended' : 'Eligible')}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    {#if comparison.alternative}
      <p><strong>Best case for the runner-up.</strong> {comparison.alternative.label} takes {comparison.alternative.minutes} minutes per task, costs {money(comparison.alternative.cost ?? 0)} monthly and has a quality estimate of {comparison.alternative.quality} of 3.</p>
    {/if}

    <fieldset>
      <legend>What if?</legend>
      <div class="sliders">
        <label>Tasks / month <span class="numbers">{volume}</span>
          <input type="range" min="0" max={Math.max(card.step.volume * 2, (card.flip?.volume ?? 10) + 10)} value={volume} oninput={(e) => volumeOverride = e.currentTarget.valueAsNumber} />
        </label>
        <label>Hourly value <span class="numbers">{money(hourly)}</span>
          <input type="range" min="0" max={Math.max(200, Number(card.step.hourly) * 2)} value={hourly} oninput={(e) => hourlyOverride = e.currentTarget.valueAsNumber} />
        </label>
        <label>Quality bar <span class="numbers">{quality} / 3</span>
          <input type="range" min="1" max="3" value={quality} oninput={(e) => qualityOverride = e.currentTarget.valueAsNumber} />
        </label>
      </div>
      <button class="quiet mt-2" onclick={() => {volumeOverride = undefined; hourlyOverride = undefined; qualityOverride = undefined;}}>Reset assumptions</button>
    </fieldset>

    <details>
      <summary>How we decided</summary>
      <p>{(explanation?.sentences ?? card.explanation).join(' ')}</p>
      {#if explanation}<p class="footnote" aria-live="polite">{explanation.method}{explanation.review_note ? ' · ' + explanation.review_note : ''}</p>{/if}
      <button class="mt-2" disabled={explaining} onclick={generateExplanation}>{explaining ? 'Checking explanation' : 'Request model explanation'}</button>
      <p class="muted mt-2">{card.caveat}</p>
      <p class="muted">Current time is {card.step.measured ? 'measured' : 'estimated'}. Alternatives use estimates and a {card.step.payback}-month switching payback.</p>
      {#each relevantFacts as fact (fact.tool + fact.field)}
        <p class="mt-2"><a href={fact.url} target="_blank" rel="noreferrer" title={`${fact.quote} · ${fact.retrieved}`}>{fact.quote}</a> <span class="footnote">{fact.stale ? 'Refresh needed' : 'Retrieved'} {fact.retrieved}</span></p>
      {/each}
    </details>

    <form class="stack" onsubmit={(event) => {event.preventDefault(); saveDecision({action,option:chosen,reason:action === 'Reject' ? reason : null,until:action === 'Defer' ? until : null});}}>
      <div class="form-grid">
        <label>Founder action
          <select bind:value={action}>{#each ['Adopt','Pilot','Defer','Reject'] as item (item)}<option value={item}>{item}</option>{/each}</select>
        </label>
        <label>Option
          <select bind:value={selected}><option value="">Original recommendation</option>{#each kinds as kind (kind)}<option value={kind}>{kind}</option>{/each}</select>
        </label>
        {#if action === 'Reject'}
          <label>Reason<select bind:value={reason} required><option value="">Choose a reason</option>{#each ['Quality','Switching effort','Data policy','Cost','Timing','Already tried'] as item (item)}<option>{item}</option>{/each}</select></label>
        {:else if action === 'Defer'}
          <label>Review again on<input type="date" bind:value={until} min={date} required /></label>
        {/if}
      </div>
      <div class="actions"><button class="primary" disabled={pending} type="submit">Record decision</button><span class="footnote">This records your choice in the ledger.</span></div>
    </form>
    {#if history.length}
      <details>
        <summary>Decision history ({history.length})</summary>
        {#each history.toReversed() as item, i (i)}
          <p class="rule-row"><span>{item.action} · {item.option}{item.reason ? ' · ' + item.reason : ''}</span><time class="numbers">{item.at}</time></p>
        {/each}
      </details>
    {/if}
  {/if}
</article>
