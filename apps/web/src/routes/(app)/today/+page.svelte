<script lang="ts">
  import {onMount} from 'svelte';
  import {replaceState} from '$app/navigation';
  import DecisionCard from '../../../lib/DecisionCard.svelte';
  import {money} from '../../../lib/model';
  import {ledger} from '../../../lib/state.svelte';
  import PageHead from '../../../lib/ui/PageHead.svelte';

  let chosen = $state('');
  let view = $derived(ledger.view);
  let selected = $derived(view?.cards.find((c) => c.step.id === chosen) ?? view?.cards[0]);
  let signals = $derived(view ? [...view.interrupts, ...view.brief] : []);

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

{#if !view}
  <div class="layout"><div class="skeleton" style="height: 320px"></div><div class="skeleton" style="height: 640px"></div></div>
{:else if !selected}
  <section class="sheet empty stack">
    <h2 class="h3">No workflow steps yet</h2>
    <p class="muted">Add one recurring task, such as preparing a deck or answering support, and Volt compares five ways to do it.</p>
    <div class="row"><a class="btn primary" href="/workflow/">Add a workflow step</a><button class="btn" onclick={() => ledger.sample()}>Explore the fictional sample</button></div>
  </section>
{:else}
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
        {#each signals as signal (signal.title + signal.detail)}
          <div class="signal">
            {#if signal.workflow}
              <button class="link" onclick={() => pick(signal.workflow ?? '')}>{signal.title}</button>
            {:else}<p class="s-title">{signal.title}</p>{/if}
            <p class="small muted">{signal.workflow && !view.gut[signal.workflow] ? 'Worth a decision this week. Open it to make your gut call first.' : signal.detail}</p>
            {#if view.interrupts.includes(signal)}<p class="small"><span class="pill">Interrupts this week</span></p>{/if}
          </div>
        {:else}
          <p class="small muted">Nothing needs your attention this week.</p>
        {/each}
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
  .brief { display: grid; gap: 0; }
  .signal { border-top: 1px solid var(--rule); padding: 12px 0; display: grid; gap: 4px; }
  .s-title { font-weight: 500; }
  .link { background: none; border: 0; padding: 0; font: 500 var(--step-0) var(--sans); color: var(--ink); text-align: left; text-decoration: underline; text-underline-offset: 3px; cursor: pointer; }
  .empty { max-width: 640px; }
  @media (max-width: 980px) {
    .layout { grid-template-columns: 1fr; }
    .side { display: contents; }
    .side > nav { order: 1; }
    .layout > :global(article) { order: 2; }
    .brief { order: 3; }
  }
</style>
