<script lang="ts">
  import {kinds, type Candidate, type Kind, type Step} from './model';
  let {initial, pending, save}: {initial: Step | undefined; pending: boolean; save: (step: Step) => void} = $props();
  function candidate(kind: Kind): Candidate {
    return {kind, label: '', minutes: '0', cost: '0', switching: '0', quality: 2};
  }
  function create(): Step {
    return {id: '', title: '', job: 'Decks and presentations', owner: '', audience: 'Internal',
      volume: 1, hourly: '50', quality: 2, payback: 3, measured: false, note: '',
      current: candidate('Keep'), hand: candidate('By hand'), alternatives: []};
  }
  let draft = $state(create());
  let options = $state(kinds.map(candidate));
  $effect(() => {
    const original = initial;
    const step = original ? structuredClone($state.snapshot(original)) : create();
    draft = step;
    options = [step.current, step.hand, ...kinds.slice(2).map((kind) =>
      step.alternatives.find((option) => option.kind === kind) ?? candidate(kind))];
  });
</script>

<form class="stack" onsubmit={(e) => {e.preventDefault(); save({...draft, id: draft.id || crypto.randomUUID(), current: options[0], hand: options[1], alternatives: options.slice(2).filter((o) => o.label.trim())});}}>
  <div class="grid-form">
    <label class="field">Workflow step<input bind:value={draft.title} required maxlength="120" /></label>
    <label class="field">Job<select bind:value={draft.job}>{#each ['Decks and presentations','Meeting notes','Writing and copy','Support and email','Coding assistants','Images and design','Research and search','LLM APIs','Scheduling','Video and screen recording'] as item (item)}<option>{item}</option>{/each}</select></label>
    <label class="field">Owner role<input bind:value={draft.owner} required maxlength="80" /></label>
    <label class="field">Audience<select bind:value={draft.audience}><option>Internal</option><option>Customer</option><option>Investor</option></select></label>
    <label class="field">Tasks / month<input type="number" min="0" max="100000" bind:value={draft.volume} required /></label>
    <label class="field">Hourly value (USD)<input inputmode="decimal" pattern="[0-9]+(\.[0-9]+)?" bind:value={draft.hourly} required /></label>
    <label class="field">Minimum quality<select bind:value={draft.quality}><option value={1}>1 · Draft</option><option value={2}>2 · Production</option><option value={3}>3 · High stakes</option></select></label>
    <label class="field">Switching payback in months<input type="number" min="1" max="36" bind:value={draft.payback} required /></label>
    <label class="field">Time basis<select bind:value={draft.measured}><option value={false}>Estimated</option><option value={true}>Measured</option></select></label>
  </div>
  <label class="field">Evidence and constraints<textarea bind:value={draft.note} rows="2" maxlength="500"></textarea></label>
  {#each options as option, index (option.kind)}
    <details class="disclose" open={index < 2}>
      <summary>{option.kind}{index > 1 ? ' · optional' : ''}</summary>
      <div class="grid-form pad">
        <label class="field">Work method<input bind:value={option.label} required={index < 2} maxlength="120" /></label>
        <label class="field">Minutes per task<input inputmode="decimal" pattern="[0-9]+(\.[0-9]+)?" bind:value={option.minutes} required /></label>
        <label class="field">Monthly cost (USD)<input inputmode="decimal" pattern="[0-9]+(\.[0-9]+)?" bind:value={option.cost} required /></label>
        <label class="field">Switching cost (USD)<input inputmode="decimal" pattern="[0-9]+(\.[0-9]+)?" bind:value={option.switching} required /></label>
        <label class="field">Quality estimate<select bind:value={option.quality}><option value={null}>Unverified</option><option value={1}>1 · Draft</option><option value={2}>2 · Production</option><option value={3}>3 · High stakes</option></select></label>
        <label class="field">Hard constraint blocking this option<input value={option.blocked ?? ''} oninput={(event) => option.blocked = event.currentTarget.value || null} maxlength="200" /></label>
      </div>
    </details>
  {/each}
  <div><button class="btn primary" disabled={pending} type="submit">Confirm workflow step</button></div>
</form>

<style>
  .pad { padding-bottom: 18px; }
</style>
