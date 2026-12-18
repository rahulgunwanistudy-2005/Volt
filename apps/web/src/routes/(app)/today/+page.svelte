<script lang="ts">
  import {onMount} from 'svelte';
  import {replaceState} from '$app/navigation';
  import DecisionCard from '../../../lib/DecisionCard.svelte';
  import {money} from '../../../lib/model';
  import {ledger} from '../../../lib/state.svelte';
  import PageHead from '../../../lib/ui/PageHead.svelte';
  import SetupSteps from '../../../lib/ui/SetupSteps.svelte';
  import SignalItem from '../../../lib/ui/SignalItem.svelte';

  let chosen = $state('');
  let view = $derived(ledger.view);
  let selected = $derived(view?.cards.find((c) => c.step.id === chosen) ?? view?.cards[0]);
  let showAll = $state(false);
  let brief = $derived(view?.brief ?? []);
  let shown = $derived(showAll ? brief : brief.slice(0, 5));
  const masked = (signal: {kind: string; workflow: string | null}) => ['Decision', 'Flip reached'].includes(signal.kind) &&
    !!signal.workflow && !!view && !view.gut[signal.workflow];

  onMount(() => { chosen = new URLSearchParams(window.location.search).get('card') ?? ''; });
  function pick(id: string) {
    chosen = id;
    replaceState(`?card=${encodeURIComponent(id)}`, {});
  }
</script>

<svelte:head><title>Today · Volt</title></svelte:head>

<PageHead title="Today">
  
    Decisions ranked by what they are worth to you this month. {#if view}At most {view.profile.interruptions} interrupt you each week; the rest wait in the Monday brief.{/if}
  
</PageHead>

{#if ledger.view}<SetupSteps view={ledger.view} current="/today/" />{/if}

{#if !view}
  <div class="layout"><div class="skeleton" style="height: 320px"></div><div class="skeleton" style="height: 640px"></div></div>
{:else if !selected}
  <section class="sheet empty stack">
    <h2 class="h3">No workflow steps yet</h2>
    <p class="muted">Add one recurring task, such as preparing a deck or answering support, and Volt compares five ways to do it.</p>
    <div class="row"><a class="btn primary" href="/workflow/">Add a workflow step</a><button class="btn" onclick={() => ledger.sample()}>Explore the fictional sample</button></div>
  </section>
{:else}
  {#if view.interrupts.length}
    <section class="needs" aria-labelledby="needs-title">
      <div class="between"><h2 id="needs-title" class="h4">Needs you this week</h2><p class="small muted">{view.interrupts.length} of your {view.profile.interruptions} weekly interruptions</p></div>
      <div class="needs-grid">
        {#each view.interrupts as signal (signal.kind + signal.title)}
          <div class="need"><SignalItem {signal} hideAnswer={masked(signal)} open={pick} /></div>
        {/each}
      </div>
    </section>
  {/if}
  <div class="layout">
    <div class="side">
      <nav aria-label="Decisions">
        <ul class="index">
          {#each view.cards as card (card.step.id)}
            <li>
              <button aria-pressed={selected.step.id === card.step.id} onclick={() => pick(card.step.id)}>
                <span class="i-title">{card.step.title}</span>
                <span class="i-meta small">
                  {#if view.suppressed.includes(card.step.id)}<span class="muted">Muted by your decision</span>
                  {:else if !view.gut[card.step.id]}<span class="muted">Make your gut call</span>
                  {:else if card.winner.blocked}<span class="muted">Needs your review</span>
                  {:else}<span>{card.winner.kind}</span> <span class="num muted">{money(card.winner.value ?? 0)} / mo</span>{/if}
                </span>
              </button>
            </li>
          {/each}
        </ul>
      </nav>

      <aside class="brief" aria-label="Monday brief">
        <h2 class="h4">Monday brief</h2>
        <p class="small muted">Lower-priority items, ranked by score. They never interrupt you.</p>
        {#each shown as signal (signal.kind + signal.title)}
          <div class="row-signal"><SignalItem {signal} compact hideAnswer={masked(signal)} open={pick} /></div>
        {:else}
          <p class="small muted">Nothing else this week.</p>
        {/each}
        {#if brief.length > 5}
          <button class="btn ghost more" onclick={() => showAll = !showAll}>{showAll ? 'Show fewer' : `Show all ${brief.length}`}</button>
        {/if}
      </aside>
    </div>

    {#key selected.step.id}
      <DecisionCard card={selected} gut={view.gut[selected.step.id]} pending={ledger.pending} date={view.audit.as_of}
        facts={ledger.catalogue?.facts ?? []} decisions={view.decisions} suppressed={view.suppressed.includes(selected.step.id)}
        onGut={(kind) => ledger.gut(selected.step.id, kind)} onDecide={(d) => ledger.decide(selected.step.id, d)} />
    {/key}
  </div>
{/if}

<style>
  .h3 { font-size: var(--step-2); }
  .h4 { font: 600 var(--step-0)/1.4 var(--sans); margin-bottom: 4px; }
  .layout { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: clamp(20px, 3vw, 40px); align-items: start; }
  .side { display: grid; gap: 32px; position: sticky; top: 132px; }
  .index { list-style: none; margin: 0; padding: 0; border-top: 1px solid var(--rule); }
  .index li { border-bottom: 1px solid var(--rule); }
  .index button { width: 100%; text-align: left; background: none; border: 0; padding: 14px 12px; display: grid; gap: 3px; cursor: pointer; color: var(--ink); font: inherit; border-radius: var(--radius-s); }
  .index button:hover { background: var(--sheet); }
  .index button[aria-pressed=true] { background: var(--sheet); box-shadow: inset 3px 0 0 var(--ink); }
  .i-title { font-weight: 500; }
  .brief { display: grid; gap: 4px; }
  .row-signal { border-top: 1px solid var(--rule); padding: 12px 0; }
  .more { justify-self: start; margin-top: 4px; }
  .needs { margin-bottom: 32px; display: grid; gap: 12px; }
  .needs-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; }
  .need { border: 1px solid var(--rule); border-left: 3px solid var(--ink); border-radius: var(--radius-s); padding: 14px 16px; background: var(--paper); }
  .empty { max-width: 640px; }
  @media (max-width: 980px) {
    .layout { grid-template-columns: 1fr; }
    .side { display: contents; }
    .side > nav { order: 1; }
    .layout > :global(article) { order: 2; }
    .brief { order: 3; }
  }
</style>
