<script lang="ts">
  import {goto} from '$app/navigation';
  import {onMount} from 'svelte';
  import {ledger} from '../../../lib/state.svelte';
  import PageHead from '../../../lib/ui/PageHead.svelte';
  import Reliability from '../../../lib/ui/Reliability.svelte';

  let confirming = $state(false);
  let cal = $derived(ledger.evidence?.calibration);
  let e12 = $derived(ledger.evidence?.evals.find((row) => row.id === 'E12'));
  onMount(() => { void ledger.loadEvidence(); });

  async function forget() {
    if (await ledger.forget()) { confirming = false; await goto('/'); }
  }
  const models = [
    ['qwen2.5:3b', 'Ollama, on your own machine', 'Explanation wording and typed judgments', 'Open-weight', 'Business data allowed: it never leaves the machine'],
    ['gpt-oss-120b', 'Groq free tier', 'Reading public pricing pages', 'Open-weight, free tier', 'Public web text only'],
    ['gpt-oss-120b:free', 'OpenRouter free model', 'Fallback for public pricing pages', 'Open-weight, free', 'Public web text only'],
    ['BGE small', 'fastembed, on the server CPU', 'Matching descriptions to catalogue tools', 'Open-weight', 'Local, no network']
  ] as const;
</script>

<svelte:head><title>Trust · Volt</title></svelte:head>

<PageHead title="Trust">
  What Volt reads, what it keeps, which models it uses and how often they are right. Volt takes no affiliate money and never acts on your accounts.
</PageHead>

<div class="stack-lg">
  <section class="split">
    <h2 class="h3">Your data</h2>
    <ul class="facts">
      <li><strong>What it reads.</strong> Statement rows, usage exports, calendar titles and durations, and the profile you enter. Calendar attendees are dropped while the file is read.</li>
      <li><strong>What it keeps.</strong> Parsed rows and your decisions, for up to 24 hours of inactivity in this preview. Raw files are not stored.</li>
      <li><strong>Where it goes.</strong> Business data never goes to a hosted model. Only public pricing pages are sent to free hosted models.</li>
      <li><strong>What it never does.</strong> Buy, cancel, switch, or send a message from your accounts. It has no write access to any of them.</li>
    </ul>
  </section>

  <section class="split">
    <h2 class="h3">Models</h2>
    <div class="stack">
      <div class="scroll-x">
        <table class="ledger">
          <thead><tr><th scope="col">Model</th><th scope="col">Where it runs</th><th scope="col">Job</th><th scope="col">Licence</th><th scope="col">Data it may see</th></tr></thead>
          <tbody>{#each models as row (row[0])}<tr>{#each row as cell, i (i)}<td class:num={i === 0}>{cell}</td>{/each}</tr>{/each}</tbody>
        </table>
      </div>
      {#if e12}<p class="small muted">Measured model use: {e12.result}. {e12.scope}</p>{/if}
    </div>
  </section>

  <section class="split">
    <div class="stack">
      <h2 class="h3">How often the model is right</h2>
      {#if cal}
        <p class="muted">On {cal.questions} labelled questions, {cal.model} sounded certain far more often than it was right: {(cal.accuracy * 100).toFixed(0)}% correct on held-out tools. Calibration cuts the expected calibration error from <span class="num">{cal.ece_before.toFixed(3)}</span> to <span class="num">{cal.ece_after.toFixed(3)}</span> by lowering its stated confidence to match.</p>
        <p class="muted small">That is why Volt answers from a cited fact whenever one exists, and shows a judgment only with its calibrated probability.</p>
      <p class="small"><a href="/replay/">How Volt is checked against real founders’ decisions</a></p>
      {:else}
        <p class="muted">Calibration results are not available on this server.</p>
      {/if}
    </div>
    {#if cal}<Reliability before={cal.before} after={cal.after} />{/if}
  </section>

  <section class="split">
    <h2 class="h3">No affiliate money</h2>
    <div class="stack">
      <p>Volt earns nothing when you pick a tool. A test in continuous integration fails the build if any outbound link carries a referral or affiliate parameter.</p>
      <p class="small"><a href="/api/catalogue">Open catalogue as JSON</a> · <a href="/api/catalogue.csv">CSV, CC BY 4.0</a> · <a href="https://github.com/rahulgunwanistudy-2005/QuarterMaster">Source code</a></p>
    </div>
  </section>

  <section class="split danger-zone">
    <h2 class="h3">Delete everything</h2>
    <div class="stack">
      <p class="muted">Removes uploaded rows, the workflow map, gut calls, decisions and preferences from this workspace. This cannot be undone.</p>
      {#if confirming}
        <p role="alert">Delete all data in this workspace now?</p>
        <div class="row"><button class="btn danger" disabled={ledger.pending} onclick={forget}>Delete workspace data</button><button class="btn" onclick={() => confirming = false}>Keep my data</button></div>
      {:else}
        <div><button class="btn danger" onclick={() => confirming = true}>Delete everything</button></div>
      {/if}
    </div>
  </section>
</div>

<style>
  .h3 { font-size: var(--step-2); }
  .split { display: grid; grid-template-columns: minmax(0, .8fr) minmax(0, 1.2fr); gap: clamp(20px, 4vw, 64px); border-top: 1px solid var(--rule); padding-top: 28px; }
  .facts { list-style: none; margin: 0; padding: 0; display: grid; gap: 14px; }
  @media (max-width: 760px) { .split { grid-template-columns: 1fr; } }
</style>
