<script lang="ts">
  import {api, compare, formula, kindHint, kinds, money, shortDate, type Card, type Decision, type Fact, type Kind} from './model';
  import BreakEvenChart from './ui/BreakEvenChart.svelte';
  import Figure from './ui/Figure.svelte';

  let {card, gut, pending, date, facts, decisions, suppressed, onGut, onDecide}:
    {card: Card; gut: Kind | undefined; pending: boolean; date: string; facts: Fact[]; decisions: Decision[]; suppressed: boolean;
     onGut: (kind: Kind) => void; onDecide: (input: Pick<Decision, 'action' | 'option' | 'reason' | 'until'>) => void} = $props();

  let volumeOverride = $state<number>();
  let hourlyOverride = $state<number>();
  let qualityOverride = $state<number>();
  let action = $state<Decision['action']>('Adopt');
  let chosen = $state<Kind | ''>('');
  let reason = $state('');
  let until = $state('');
  let explanation = $state<{sentences: string[]; method: string; review_note: string | null}>();
  let explaining = $state(false);

  let volume = $derived(volumeOverride ?? card.step.volume);
  let hourly = $derived(hourlyOverride ?? Number(card.step.hourly));
  let quality = $derived(qualityOverride ?? card.step.quality);
  let changed = $derived(volumeOverride !== undefined || hourlyOverride !== undefined || qualityOverride !== undefined);
  let result = $derived(compare(card, hourly, volume, quality));
  let winner = $derived(result.winner);
  /** The loser worth arguing for: the flip option if eligible, otherwise the best option that differs from the winner. */
  let runnerUp = $derived.by(() => {
    const losers = result.options.filter((o) => !o.blocked && o.value !== null && o.kind !== winner.kind &&
      (o.minutes !== winner.minutes || o.cost !== winner.cost || o.switching !== winner.switching));
    return losers.find((o) => o.kind === card.flip?.option) ?? losers.sort((a, b) => Number(b.value) - Number(a.value))[0];
  });
  let maxVolume = $derived(Math.max(card.step.volume * 2, (card.flip?.volume ?? 4) + 4, 8));
  let history = $derived(decisions.filter((d) => d.workflow === card.step.id));
  let sources = $derived(facts.filter((fact) => card.options.some((o) => o.label.toLowerCase().includes(fact.tool.toLowerCase()))));
  let option = $derived(chosen || winner.kind);
  const qualityNames = ['', 'Draft', 'Production', 'High stakes'];
  /** What each option's figures rest on: a dated public source, the founder's own estimate, or nothing yet. */
  function basis(label: string) {
    const mine = facts.filter((f) => label.toLowerCase().includes(f.tool.toLowerCase()));
    const price = mine.find((f) => f.field.includes('usd') || f.field.includes('price'));
    const policy = mine.find((f) => f.field.startsWith('data_policy'));
    return {
      price: price ? `Cited, ${shortDate(price.retrieved)}${price.stale ? ', needs refresh' : ''}` : /scenario|quote/i.test(label) ? 'Scenario quote' : 'Your figure',
      policy: policy ? policy.value : 'Unverified'
    };
  }

  /** The strongest honest case for the best option that did not win, from the same computed inputs. */
  let bestCase = $derived.by(() => {
    if (!runnerUp) return null;
    const parts: string[] = [];
    const saves = Number(card.step.current.minutes) - Number(runnerUp.minutes);
    if (saves > 0) parts.push(`it saves ${saves.toFixed(0)} minutes on every task`);
    if (Number(runnerUp.cost) < Number(card.step.current.cost)) parts.push(`it costs ${money(Number(card.step.current.cost) - Number(runnerUp.cost))} less a month`);
    if ((runnerUp.quality ?? 0) > (winner.quality ?? 0)) parts.push(`it scores higher on quality (${runnerUp.quality} of 3)`);
    if (Number(runnerUp.switching) === 0) parts.push('there is no switching cost');
    const gap = Number(winner.value) - Number(runnerUp.value);
    return {parts, gap};
  });

  async function requestExplanation() {
    explaining = true;
    try { explanation = await api('workspace/explain/' + card.step.id, 'POST'); }
    catch { explanation = {sentences: card.explanation, method: 'deterministic', review_note: 'The model explanation was unavailable, so the template is shown.'}; }
    finally { explaining = false; }
  }
  function reset() { volumeOverride = undefined; hourlyOverride = undefined; qualityOverride = undefined; }
  function status(kind: Kind, blocked: string | null) {
    if (blocked) return blocked;
    return kind === winner.kind ? 'Recommended' : 'Eligible';
  }
</script>

<article class="card" aria-labelledby="card-title">
  <header class="card-head">
    <p class="small muted">{card.step.job} for {card.step.audience.toLowerCase()} use, done by {card.step.owner.toLowerCase()}</p>
    <h2 id="card-title">{card.step.title}</h2>
    <p class="muted note">{card.step.note}</p>
    {#if suppressed}<p class="pill quiet">Muted by your decision</p>{/if}
  </header>

  {#if !gut}
    <section class="gut" aria-labelledby="gut-title">
      <h3 id="gut-title">Your gut call first</h3>
      <p class="muted">Before you see the numbers, what would you do? Volt tracks how often your instinct matches the arithmetic.</p>
      <div class="gut-options">
        {#each kinds as kind (kind)}
          <button class="btn gut-btn" disabled={pending} onclick={() => onGut(kind)}><span>{kind}</span><span class="hint">{kindHint[kind]}</span></button>
        {/each}
      </div>
    </section>
  {:else}
    <nav class="jump" aria-label="Sections of this decision">
      <a href="#verdict">Verdict</a><a href="#whatif-title">Chart</a><a href="#options-title">Options</a><a href="#doubts">Doubts</a><a href="#decide-title">Decide</a>
    </nav>
    <section class="verdict" id="verdict" aria-live="polite">
      <div>
        {#if winner.blocked}
          <span class="pill">Needs your review</span>
          <p class="verdict-line">No option clears a quality bar of {quality} at these settings.</p>
        {:else}
          <span class="pill volt">Recommended: {winner.kind}</span>
          <p class="verdict-line">{winner.label}</p>
        {/if}
        <p class="small muted">Your gut call was {gut}. {gut === winner.kind ? 'It matches.' : 'The arithmetic disagrees, which is worth a second look.'}</p>
      </div>
      {#if !winner.blocked && winner.value !== null}
        <div class="value">
          <Figure why={formula(card, winner, hourly)}><span class="num">{money(winner.value)}</span></Figure>
          <p class="small muted">net value a month versus today</p>
        </div>
      {/if}
    </section>

    {#if card.flip && !changed}
      <p class="rule"><strong>{card.flip.option} becomes worth it from {card.flip.volume} tasks a month.</strong> Below that, {card.flip.against.toLowerCase()} wins. Volt will tell you when you get there.</p>
    {/if}

    <section class="what-if" aria-labelledby="whatif-title">
      <div class="between"><h3 id="whatif-title">Watch it change</h3>{#if changed}<button class="btn ghost" onclick={reset}>Reset to your numbers</button>{/if}</div>
      <BreakEvenChart {card} {hourly} {volume} {quality} max={maxVolume} />
      <div class="sliders">
        <label class="field">Tasks a month <span class="num">{volume}</span>
          <input type="range" min="0" max={maxVolume} value={volume} oninput={(e) => volumeOverride = e.currentTarget.valueAsNumber} />
        </label>
        <label class="field">Hourly value <span class="num">{money(hourly)}</span>
          <input type="range" min="0" max={Math.max(200, Number(card.step.hourly) * 2)} step="5" value={hourly} oninput={(e) => hourlyOverride = e.currentTarget.valueAsNumber} />
        </label>
        <label class="field">Quality bar <span>{qualityNames[quality]}</span>
          <input type="range" min="1" max="3" value={quality} oninput={(e) => qualityOverride = e.currentTarget.valueAsNumber} />
        </label>
      </div>
    </section>

    <section aria-labelledby="options-title">
      <h3 id="options-title">All five options</h3>
      <div class="scroll-x">
        <table class="ledger options">
          <thead><tr><th scope="col">Option</th><th scope="col" class="right">Minutes per task</th><th scope="col" class="right">Monthly cost</th><th scope="col" class="right">Net value a month</th><th scope="col">Status</th></tr></thead>
          <tbody>
            {#each result.options as item (item.kind)}
              <tr class:lead={item.kind === winner.kind && !item.blocked} class:out={!!item.blocked}>
                <td><strong>{item.kind}</strong> <span class="small muted">· {kindHint[item.kind]}</span><span class="small muted block">{item.label}</span></td>
                <td class="num right" data-label="Minutes per task">{item.minutes === null ? '—' : Number(item.minutes).toFixed(0)}</td>
                <td class="num right" data-label="Monthly cost">{item.cost === null ? '—' : money(item.cost)}</td>
                <td class="num right" data-label="Net value a month">{#if item.value === null}—{:else}<Figure why={formula(card, item, hourly)}>{money(item.value)}</Figure>{/if}</td>
                <td class="state">{#if item.kind === winner.kind && !item.blocked}<span class="pill volt">Recommended</span>{:else}<span class="small" class:muted={!item.blocked}>{status(item.kind, item.blocked)}</span>{/if}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </section>

    {#if runnerUp && bestCase}
      <section class="sheet loser" aria-labelledby="loser-title">
        <h3 id="loser-title">The best case for {runnerUp.kind.toLowerCase()}</h3>
        <p>{runnerUp.label}{bestCase.parts.length ? ' deserves a look because ' + bestCase.parts.join(', ') + '.' : ' is the closest alternative.'} It trails by <span class="num">{money(bestCase.gap)}</span> a month at these settings{card.flip && card.flip.option === runnerUp.kind ? `, and overtakes from ${card.flip.volume} tasks a month` : ''}.</p>
      </section>
    {/if}

    <section class="doubt" id="doubts" aria-label="Confidence">
      <div><h4>Confidence</h4><p class="muted">{card.confidence}. Current time is {card.step.measured ? 'measured from your task log' : 'estimated'}; alternatives are estimates until you pilot them.</p></div>
      <div><h4>How this could be wrong</h4><p class="muted">{card.caveat}</p></div>
      <div><h4>What Volt could not check</h4><p class="muted">{sources.length ? 'Plan prices without a dated source below are scenario quotes.' : 'No plan price in this card has a dated source yet, so prices are scenario quotes.'} Quality scores are your estimates.</p></div>
    </section>

    <details class="disclose">
      <summary>How we decided</summary>
      <div class="stack how">
        <p>{(explanation?.sentences ?? card.explanation).join(' ')}</p>
        {#if explanation}<p class="small muted">{explanation.method === 'verified model selection' ? 'A model chose these sentences from claims Volt computed. The checker accepted them.' : 'Template explanation.'} {explanation.review_note ?? ''}</p>{/if}
        <div><button class="btn" disabled={explaining} onclick={requestExplanation}>{explaining ? 'Checking the explanation' : 'Ask the model to explain'}</button></div>
        <div class="scroll-x">
          <table class="ledger basis">
            <caption class="small muted">What each figure rests on. Cited facts beat estimates; a model judgment is never allowed to override a cited fact.</caption>
            <thead><tr><th scope="col">Option</th><th scope="col">Monthly cost</th><th scope="col">Time and quality</th><th scope="col">Trains on your data</th></tr></thead>
            <tbody>
              {#each card.options.filter((o) => o.minutes !== null) as item (item.kind)}
                {@const b = basis(item.label)}
                <tr><td>{item.kind}<span class="small muted block">{item.label}</span></td><td>{b.price}</td><td>{item.kind === 'Keep' && card.step.measured ? 'Measured from your task log' : 'Your estimate'}</td><td>{b.policy}</td></tr>
              {/each}
            </tbody>
          </table>
        </div>
        <p class="small muted">Formula: hours saved × hourly value − change in monthly cost − switching cost ÷ {card.step.payback}-month payback. Every figure above shows its working when you hover or focus it.</p>
        {#if sources.length}
          <ul class="sources">
            {#each sources as fact (fact.tool + fact.field)}
              <li><Figure why={`Retrieved ${shortDate(fact.retrieved)}${fact.stale ? ', past its refresh window' : ''}`} href={fact.url}>“{fact.quote}”</Figure> <span class="small muted">{fact.stale ? 'Needs a refresh' : 'Checked ' + shortDate(fact.retrieved)}</span></li>
            {/each}
          </ul>
        {/if}
      </div>
    </details>

    <form class="decide" onsubmit={(e) => { e.preventDefault(); onDecide({action, option, reason: action === 'Reject' ? reason : null, until: action === 'Defer' ? until : null}); }}>
      <h3 id="decide-title">Your decision</h3>
      <div class="segments" role="radiogroup" aria-label="Founder action">
        {#each ['Adopt', 'Pilot', 'Defer', 'Reject'] as item (item)}
          <label class="segment"><input type="radio" name="action" value={item} bind:group={action} /> {item}</label>
        {/each}
      </div>
      <div class="grid-form">
        <label class="field">Option
          <select bind:value={chosen}><option value="">{winner.kind}: {kindHint[winner.kind].toLowerCase()} (recommended)</option>{#each kinds.filter((k) => k !== winner.kind) as kind (kind)}<option value={kind}>{kind}: {kindHint[kind].toLowerCase()}</option>{/each}</select>
        </label>
        {#if action === 'Reject'}
          <label class="field">Reason
            <select bind:value={reason} required><option value="">Choose a reason</option>{#each ['Quality', 'Switching effort', 'Data policy', 'Cost', 'Timing', 'Already tried'] as item (item)}<option>{item}</option>{/each}</select>
          </label>
        {:else if action === 'Defer'}
          <label class="field">Review again on<input type="date" bind:value={until} min={date} required /></label>
        {/if}
      </div>
      <p class="small muted">{action === 'Reject' ? 'Your reason becomes a preference you can delete. Similar cards stay quiet until a flip condition is met.' : action === 'Pilot' ? 'Run it yourself on a real task. Volt gives you a blind scorecard in the decision log.' : action === 'Defer' ? 'The card returns on the date you choose.' : 'Volt checks the outcome at 30 and 90 days. You make the change yourself.'}</p>
      <div><button class="btn primary lg" type="submit" disabled={pending}>Record decision</button></div>
    </form>

    {#if history.length}
      <details class="disclose">
        <summary>Decision history <span class="num muted">{history.length}</span></summary>
        <ul class="history">
          {#each history.toReversed() as item (item.id)}
            <li class="between"><span>{item.action} {item.option}{item.reason ? ', ' + item.reason.toLowerCase() : ''}</span><time class="num small muted">{item.at}</time></li>
          {/each}
        </ul>
      </details>
    {/if}
  {/if}
</article>

<style>
  .card { border: 1px solid var(--rule); border-radius: var(--radius-l); padding: clamp(18px, 3vw, 36px); display: grid; gap: 28px; background: var(--paper); }
  .card-head { display: grid; gap: 8px; justify-items: start; }
  .card-head h2 { font-size: var(--step-4); }
  .note { max-width: 70ch; }
  h3 { font-size: var(--step-2); margin-bottom: 10px; }
  .gut { display: grid; gap: 10px; border-top: 1px solid var(--rule); padding-top: 24px; }
  .gut h3 { margin: 0; }
  .gut-options { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 8px; margin-top: 6px; }
  .gut-options .btn { min-height: 64px; font-size: var(--step-0); padding: 8px; flex-direction: column; gap: 2px; }
  .gut-btn .hint { font-size: 11.5px; font-weight: 400; color: var(--slate); line-height: 1.3; text-align: center; }
  .jump { position: sticky; top: 112px; z-index: 5; display: flex; gap: 4px; overflow-x: auto; scrollbar-width: none;
    background: var(--paper); border: 1px solid var(--rule); border-radius: 999px; padding: 4px; width: fit-content; max-width: 100%; }
  .jump a { padding: 6px 12px; border-radius: 999px; font-size: var(--step--1); color: var(--slate); text-decoration: none; white-space: nowrap; }
  .jump a:hover { background: var(--sheet); color: var(--ink); }
  :global(html) { scroll-padding-top: 170px; }
  .verdict { display: flex; justify-content: space-between; align-items: flex-end; gap: 20px; flex-wrap: wrap; border-block: 1px solid var(--rule); padding-block: 20px; }
  .verdict-line { font: 400 var(--step-3)/1.15 var(--serif); margin: 10px 0 6px; }
  .value { text-align: right; }
  .value .num { font-size: var(--step-4); line-height: 1; }
  .rule { padding: 14px 16px; border-left: 3px solid var(--ink); background: var(--sheet); border-radius: 0 var(--radius-s) var(--radius-s) 0; }
  .sliders { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; margin-top: 12px; }
  .sliders .field { font-weight: 400; color: var(--slate); }
  .sliders .field span { color: var(--ink); font-weight: 500; }
  .options tr.lead td { background: color-mix(in srgb, var(--volt) 14%, transparent); }
  .options tr.out td:first-child strong { text-decoration: line-through; text-decoration-color: var(--mist); }
  .options tr.out td { color: var(--slate); }
  .block { display: block; }
  .loser h3 { font-size: var(--step-1); font-family: var(--sans); font-weight: 600; margin-bottom: 6px; }
  .doubt { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 24px; }
  .doubt h4 { margin-bottom: 4px; }
  .how { padding-bottom: 20px; }
  .basis caption { text-align: left; padding-bottom: 8px; }
  .sources { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
  .decide { display: grid; gap: 14px; border-top: 1px solid var(--rule); padding-top: 24px; }
  .decide h3 { margin: 0; }
  .segments { display: inline-flex; border: 1px solid var(--rule-strong); border-radius: var(--radius-s); overflow: hidden; width: fit-content; max-width: 100%; }
  .segment { position: relative; display: inline-flex; align-items: center; gap: 6px; padding: 9px 16px; font-size: var(--step--1); cursor: pointer; }
  .segment + .segment { border-left: 1px solid var(--rule-strong); }
  .segment input { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer; }
  .segment:has(input:checked) { background: var(--ink); color: var(--paper); }
  .segment:has(input:focus-visible) { outline: 2px solid var(--focus); outline-offset: -2px; }
  .history { list-style: none; margin: 0; padding: 0 0 16px; display: grid; gap: 8px; }
  @media (max-width: 640px) {
    .options thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
    .options tr { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 4px 12px; padding: 12px 8px; border-bottom: 1px solid var(--rule); }
    .options td { border: 0; padding: 0; text-align: left; }
    .options td:first-child, .options td.state { grid-column: 1 / -1; }
    .options td[data-label]::before { content: attr(data-label); display: block; font: 400 11px/1.4 var(--sans); color: var(--slate); }
    .options tr.lead td { background: none; }
    .options tr.lead { background: color-mix(in srgb, var(--volt) 14%, transparent); }
  }
  @media (max-width: 760px) {
    .sliders, .doubt { grid-template-columns: 1fr; }
    .value { text-align: left; }
    .gut-options { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
</style>
