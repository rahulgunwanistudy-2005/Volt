<script lang="ts">
  import {onMount} from 'svelte';
  import {goto} from '$app/navigation';
  import {api, compare, money, type View} from '../lib/model';
  import {ledger} from '../lib/state.svelte';
  import BreakEvenChart from '../lib/ui/BreakEvenChart.svelte';
  import FieldLines from '../lib/ui/FieldLines.svelte';
  import Mark from '../lib/ui/Mark.svelte';
  import ThemeToggle from '../lib/ui/ThemeToggle.svelte';

  let specimen = $state<View>();
  let decks = $state(1);
  let deckCard = $derived(specimen?.cards.find((card) => card.step.id === 'decks'));
  let supportCard = $derived(specimen?.cards.find((card) => card.step.id === 'support'));
  let deckNow = $derived(deckCard ? compare(deckCard, Number(deckCard.step.hourly), decks, deckCard.step.quality) : undefined);
  let findings = $derived([
    specimen?.audit.findings.find((item) => item.kind === 'Plan limit'),
    specimen?.audit.findings.find((item) => item.kind === 'Overlap' && item.title === 'Meeting notes')
  ].filter((item) => item !== undefined));
  let ruledOut = $derived(supportCard?.options.find((option) => option.blocked && option.value !== null));
  let supportLine = $derived(supportCard ? `At ${supportCard.step.volume} support threads a month, “${supportCard.winner.label}” ranks first, worth ${money(supportCard.winner.value ?? 0)} a month.` +
    (ruledOut ? ` ${ruledOut.label} is ruled out: ${ruledOut.blocked?.toLowerCase()}` : '') : '');

  onMount(() => {
    void api<View>('sample').then((value) => specimen = value).catch(() => {});
    void ledger.loadEvidence();
  });

  async function explore(kind: 'lumen' | 'shop' = 'lumen') {
    if (await ledger.sample(kind)) await goto('/audit/');
  }

  const options = [
    ['Keep', 'Carry on with the tool or method you use today.'],
    ['By hand', 'Do the task yourself. Sometimes the cheapest tool is no tool.'],
    ['Cheaper', 'A lower plan or a cheaper tool that still clears your quality bar.'],
    ['Better', 'Pay more when the hours saved are worth more than the bill.'],
    ['Consolidate', 'Use a tool you already pay for and drop the duplicate.']
  ] as const;

  const never = [
    ['Never buys, cancels or switches', 'Every change is yours to make. Volt has no write access to any account.'],
    ['Takes no affiliate money', 'A CI test fails the build if any outbound link carries a referral tag.'],
    ['Keeps business data off training models', 'Statements and calendars go only to local or no-training models.'],
    ['Shows its working', 'Every figure opens to its formula. Every market fact carries a source and a date.']
  ] as const;
</script>

<svelte:head>
  <title>Volt · Which AI tools are worth paying for</title>
  <meta name="description" content="Volt audits your AI subscriptions and does the arithmetic for each recurring task, so you can see when a cheaper tool, one you already pay for, or doing it by hand wins." />
</svelte:head>

<div class="columns" aria-hidden="true"></div>

<header class="top wrap">
  <a class="brand" href="/" aria-label="Volt home"><Mark /> <span>Volt</span></a>
  <nav aria-label="Site">
    <a href="#how">How it decides</a>
    <a href="#trace">Traceability</a>
    <a href="#evidence">Evidence</a>
    <a href="/trust/">Trust</a>
  </nav>
  <div class="row end"><ThemeToggle /><a class="btn primary" href="/audit/">Audit my stack</a></div>
</header>

<main id="main">
  <section class="hero wrap">
    <h1 id="page-heading">Pay for the AI tools that pay you back.</h1>
    <div class="hero-side">
      <p class="lede">Volt reads your card statement, does the arithmetic for each recurring task and shows when a cheaper tool, one you already pay for, or your own hands do the job best. You make every call.</p>
      <div class="row">
        <a class="btn primary lg" href="/audit/">Audit my stack in 5 minutes</a>
        <button class="btn lg" disabled={ledger.pending} onclick={() => explore('lumen')}>Explore a sample business</button>
      </div>
      <p class="small">Run a small shop? <button class="linkish" disabled={ledger.pending} onclick={() => explore('shop')}>See a clothing shop going online</button></p>
      <p class="small muted">No signup. Volt never buys, cancels or messages anyone for you.</p>
      {#if ledger.error}<p class="notice error" role="alert">{ledger.error}</p>{/if}
    </div>
  </section>

  <section class="band" aria-label="A worked example from Lumen, a fictional four-person startup">
    <FieldLines />
    <div class="band-inner wrap">
      <div class="notes">
        {#each findings as finding (finding.title)}
          <article class="note">
            <p class="note-kind">{finding.kind}: {finding.title}</p>
            <p>{finding.detail}</p>
          </article>
        {:else}
          <article class="note"><p class="note-kind">Overlap</p><div class="skeleton line"></div></article>
        {/each}
        {#if supportCard}
          <article class="note">
            <p class="note-kind">Keep doing it by hand</p>
            <p>{supportLine}</p>
          </article>
        {/if}
        <p class="fiction">Lumen is a fictional company. Its figures are generated, not real.</p>
      </div>

      <div class="proof">
        {#if deckCard && deckNow}
          <div class="between">
            <div>
              <h2 class="proof-title">Prepare the investor deck</h2>
              <p class="small dim">Net monthly value of each option, by decks a month</p>
            </div>
            <span class="pill volt">Recommended: {deckNow.winner.kind}</span>
          </div>
          <BreakEvenChart card={deckCard} hourly={Number(deckCard.step.hourly)} volume={decks} quality={deckCard.step.quality} max={8} tone="field" />
          <label class="slider">
            <span>Decks a month <strong class="num">{decks}</strong></span>
            <input type="range" min="0" max="8" bind:value={decks} aria-label="Decks a month" />
          </label>
          <div class="proof-foot">
            <p class="foot-value"><span class="num big">{money(deckNow.winner.value ?? 0)}</span><span class="dim small">a month for {deckNow.winner.label}</span></p>
            {#if deckCard.flip}<p class="dim small">{deckCard.flip.option} overtakes {deckCard.flip.against} from {deckCard.flip.volume} decks a month.</p>{/if}
          </div>
        {:else}
          <div class="skeleton chart-skel"></div>
        {/if}
      </div>
    </div>
  </section>

  <section class="wrap steps" aria-labelledby="steps-title">
    <h2 id="steps-title" class="visually-hidden">How it works</h2>
    <ol>
      <li><span class="step-n num">1</span><div><h3>Upload a statement</h3><p class="muted">A card or bank CSV. Volt finds every recurring tool, overlap, idle seat and renewal, each linked to its rows.</p></div></li>
      <li><span class="step-n num">2</span><div><h3>Confirm what it found</h3><p class="muted">Check each merchant match and add the tasks your team repeats. Estimates stay labelled as estimates.</p></div></li>
      <li><span class="step-n num">3</span><div><h3>Decide with the arithmetic</h3><p class="muted">Gut call first, then five options priced for your volume. Adopt, pilot, defer or reject. You make the change.</p></div></li>
    </ol>
  </section>

  <section id="how" class="wrap split">
    <div>
      <h2>Five ways to do any job</h2>
      <p class="lede">For each recurring task, Volt prices every option with your hourly value, your volume and today’s plan prices. Options that miss your quality bar are ruled out, not hidden.</p>
    </div>
    <dl class="five">
      {#each options as [name, text] (name)}
        <div><dt>{name}</dt><dd>{text}</dd></div>
      {/each}
    </dl>
  </section>

  <section class="wrap formula" aria-label="The formula">
    <p class="num">net monthly value = hours saved × hourly value − change in monthly cost − switching cost ÷ payback months</p>
  </section>

  <section id="trace" class="trace-band">
    <div class="wrap trace-grid">
      <div>
        <h2>Every number, traceable</h2>
        <p class="lede light">A card shows what Volt read, what it calculated, what it could not check and what would change its mind. The model writes words only from numbers it was given, and a checker blocks anything else.</p>
      </div>
      <ol class="trace" aria-label="How one decision card is built">
        <li><span class="dot"></span><div><p class="t-label">Read</p><p>Statement rows, a task log and the profile you confirmed.</p></div></li>
        <li><span class="dot"></span><div><p class="t-label">Calculate</p><p>Each option priced in code with the formula above. No model does arithmetic.</p></div></li>
        <li><span class="dot"></span><div><p class="t-label">Rule out</p><p>Options below your quality bar or blocked by a constraint are struck through with the reason.</p></div></li>
        <li><span class="dot"></span><div><p class="t-label">Explain</p><p>Three to six sentences from verified claims. Unsupported numbers fall back to a template.</p></div></li>
        <li><span class="dot volt"></span><div><p class="t-label">You decide</p><p>Gut call first, then adopt, pilot, defer or reject with a reason Volt remembers.</p></div></li>
      </ol>
    </div>
  </section>

  <section class="wrap split">
    <div><h2>It advises. You decide.</h2></div>
    <ul class="never">
      {#each never as [head, body] (head)}
        <li><h3>{head}</h3><p class="muted">{body}</p></li>
      {/each}
    </ul>
  </section>

  <section id="evidence" class="wrap split">
    <div>
      <h2>Measured, not claimed</h2>
      <p class="lede">Every figure here is regenerated by <code class="num">make evals</code>. Gates that need real founders stay marked pending until they exist.</p>
      <p><a href="https://github.com/rahulgunwanistudy-2005/Volt/blob/main/evals/reports/latest.md">Read the full evaluation report</a></p>
    </div>
    <div class="scroll-x">
      {#if ledger.evidence}
        <table class="ledger">
          <thead><tr><th scope="col">Check</th><th scope="col">Result</th><th scope="col">Scope</th></tr></thead>
          <tbody>
            {#each ledger.evidence.evals as row (row.id)}
              <tr><td class="num">{row.id}</td><td>{row.result}</td><td class="muted">{row.scope}</td></tr>
            {/each}
          </tbody>
        </table>
      {:else}
        <div class="skeleton" style="height: 220px"></div>
      {/if}
    </div>
  </section>
</main>

<footer class="foot wrap">
  <a class="brand" href="/"><Mark size={18} /> <span>Volt</span></a>
  <nav aria-label="Footer">
    <a href="https://github.com/rahulgunwanistudy-2005/Volt">Source</a>
    <a href="/api/catalogue">Open catalogue (JSON)</a>
    <a href="/api/catalogue.csv">Catalogue CSV, CC BY 4.0</a>
    <a href="/trust/">Data and trust</a>
  </nav>
  <p class="small muted">Built for the AI Agents for Founders Challenge, HETIC 2026. Runs on free and open-weight models.</p>
</footer>

<style>
  .columns {
    position: absolute; inset: 0 0 auto 0; height: 760px; pointer-events: none; z-index: 0;
    background-image: repeating-linear-gradient(90deg, transparent 0 calc(100% / 8 - 1px), var(--rule) calc(100% / 8 - 1px) calc(100% / 8));
    mask-image: linear-gradient(#000 0 60%, transparent);
    opacity: .7;
  }
  .top { position: relative; z-index: 1; display: flex; align-items: center; justify-content: space-between; gap: 20px; min-height: 76px; }
  .brand { display: inline-flex; align-items: center; gap: 9px; font: 500 22px/1 var(--serif); text-decoration: none; color: var(--ink); }
  .top nav { display: flex; gap: clamp(16px, 3vw, 40px); font-size: var(--step--1); }
  .top nav a { text-decoration: none; }
  .top nav a:hover { text-decoration: underline; }
  .end { justify-content: flex-end; }
  .linkish { background: none; border: 0; padding: 0; font: inherit; color: var(--ink); text-decoration: underline; text-underline-offset: 3px; cursor: pointer; }

  .hero { position: relative; z-index: 1; display: grid; grid-template-columns: 1.1fr 1fr; padding-block: clamp(48px, 9vw, 120px) clamp(40px, 6vw, 72px); background: transparent; }
  .hero h1 { padding-right: clamp(16px, 4vw, 64px); max-width: 13ch; }
  .hero-side { border-left: 1px solid var(--rule); padding-left: clamp(16px, 4vw, 64px); display: grid; gap: 20px; align-content: start; background: var(--paper); }

  .band { position: relative; overflow: hidden; color: #fff; isolation: isolate; }
  .band-inner { position: relative; display: grid; grid-template-columns: minmax(0, .8fr) minmax(0, 1.2fr); gap: clamp(20px, 3vw, 40px); padding-block: clamp(36px, 5vw, 64px); align-items: center; }
  .notes { display: grid; gap: 14px; max-width: 420px; }
  .note, .proof { background: rgba(12, 32, 25, .72); border: 1px solid rgba(255, 255, 255, .16); border-radius: var(--radius-m); }
  .note { padding: 14px 16px; font-size: var(--step--1); line-height: 1.5; }
  .note:nth-child(2) { margin-left: clamp(0px, 4vw, 48px); }
  .note-kind { color: rgba(255, 255, 255, .62); margin-bottom: 4px; }
  .fiction { font-size: 12px; color: rgba(255, 255, 255, .62); }
  .proof { padding: clamp(16px, 2.4vw, 26px); display: grid; gap: 12px; }
  .proof-title { font-size: var(--step-2); }
  .dim { color: rgba(255, 255, 255, .66); }
  .slider { display: grid; grid-template-columns: auto 1fr; gap: 16px; align-items: center; font-size: var(--step--1); }
  .slider input { accent-color: var(--volt); }
  .proof-foot { display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; align-items: baseline; border-top: 1px solid rgba(255, 255, 255, .16); padding-top: 12px; }
  .big { font-size: var(--step-2); }
  .foot-value { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }
  .line { height: 36px; background: rgba(255,255,255,.1); }
  .chart-skel { height: 320px; background: rgba(255,255,255,.08); }

  .steps { padding-block: clamp(40px, 6vw, 72px); border-bottom: 1px solid var(--rule); }
  .steps ol { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: clamp(20px, 3vw, 40px); }
  .steps li { display: grid; grid-template-columns: auto 1fr; gap: 14px; align-items: start; }
  .steps h3 { font-size: var(--step-2); margin-bottom: 6px; }
  .step-n { width: 32px; height: 32px; border-radius: 50%; border: 1px solid var(--ink); display: grid; place-items: center; font-size: var(--step--1); margin-top: 2px; }
  .split { display: grid; grid-template-columns: minmax(0, .9fr) minmax(0, 1.1fr); gap: clamp(24px, 5vw, 80px); padding-block: clamp(56px, 8vw, 104px); border-bottom: 1px solid var(--rule); }
  .split h2 { margin-bottom: 18px; }
  .five { margin: 0; display: grid; }
  .five div { display: grid; grid-template-columns: 9rem 1fr; gap: 16px; padding: 16px 0; border-top: 1px solid var(--rule); }
  .five dt { font: 400 var(--step-2)/1.1 var(--serif); }
  .five dd { margin: 0; color: var(--slate); }

  .formula { padding-block: 28px; border-bottom: 1px solid var(--rule); overflow-x: auto; }
  .formula p { font-size: var(--step--1); color: var(--slate); white-space: nowrap; }

  .trace-band { background: var(--pine-deep); color: #fff; }
  :root:not([data-theme=dark]) .trace-band { background: #1b4037; }
  .trace-grid { display: grid; grid-template-columns: minmax(0, .9fr) minmax(0, 1.1fr); gap: clamp(24px, 5vw, 80px); padding-block: clamp(56px, 8vw, 104px); }
  .trace-grid h2 { margin-bottom: 18px; }
  .light { color: rgba(255, 255, 255, .72); }
  .trace { list-style: none; margin: 0; padding: 0; position: relative; display: grid; gap: 0; border: 1px solid rgba(255,255,255,.14); border-radius: var(--radius-m); background: rgba(255,255,255,.03); }
  .trace li { display: grid; grid-template-columns: 28px 1fr; gap: 14px; padding: 16px 20px; position: relative; }
  .trace li + li { border-top: 1px solid rgba(255,255,255,.08); }
  .trace li::before { content: ""; position: absolute; left: 33px; top: 0; bottom: 0; width: 1px; background: rgba(255,255,255,.22); }
  .trace li:first-child::before { top: 24px; }
  .trace li:last-child::before { bottom: calc(100% - 24px); }
  .dot { width: 11px; height: 11px; border-radius: 50%; background: #fff; margin: 6px 0 0 8px; position: relative; z-index: 1; }
  .dot.volt { background: var(--volt); }
  .t-label { color: rgba(255,255,255,.6); font-size: var(--step--1); }

  .never { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 0 32px; }
  .never h3 { font: 600 var(--step-0)/1.4 var(--sans); letter-spacing: 0; }
  .never li { border-top: 1px solid var(--rule); padding: 18px 0 22px; display: grid; gap: 6px; }

  code { font-size: .92em; background: var(--sheet); padding: 1px 6px; border-radius: 4px; }
  .foot { display: grid; grid-template-columns: auto 1fr; gap: 16px 40px; align-items: center; padding-block: 36px 48px; }
  .foot nav { display: flex; flex-wrap: wrap; gap: 8px 24px; font-size: var(--step--1); justify-content: flex-end; }
  .foot p { grid-column: 1 / -1; }

  @media (max-width: 900px) {
    .top nav { display: none; }
    .band-inner, .split, .trace-grid, .steps ol { grid-template-columns: 1fr; }
    .notes { max-width: none; }
  }
  @media (max-width: 760px) {
    .hero { grid-template-columns: 1fr; gap: 24px; }
    .hero-side { border-left: 0; padding-left: 0; }
    .hero .row { display: grid; justify-items: stretch; }
    .columns { height: 420px; }
    .five div { grid-template-columns: 1fr; gap: 4px; }
    .never { grid-template-columns: 1fr; }
    .note:nth-child(2) { margin-left: 0; }
    .foot { grid-template-columns: 1fr; }
    .foot nav { justify-content: flex-start; }
    .end .btn.primary { display: none; }
  }
</style>
