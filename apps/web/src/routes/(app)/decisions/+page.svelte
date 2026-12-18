<script lang="ts">
  import FollowUp from '../../../lib/FollowUp.svelte';
  import {api, type View} from '../../../lib/model';
  import {ledger} from '../../../lib/state.svelte';
  import PageHead from '../../../lib/ui/PageHead.svelte';

  let view = $derived(ledger.view);
  let calls = $derived(view ? Object.keys(view.gut).length : 0);
  function title(id: string) { return view?.cards.find((c) => c.step.id === id)?.step.title ?? id; }
</script>

<svelte:head><title>Decisions · Volt</title></svelte:head>

<PageHead title="Decisions">
  What you decided, why, and what happened next. Reasons become preferences you can see and delete; they change which options appear, never the facts.
</PageHead>

{#if view}
  <div class="stack-lg">
    <section class="gut sheet">
      <p class="num big">{view.gut_matches} of {calls}</p>
      <p class="muted">gut calls matched the arithmetic. {calls ? 'Disagreement is useful: it is where an assumption deserves a second look.' : 'Make a gut call on any decision card to start tracking this.'}</p>
    </section>

    <section class="stack" aria-labelledby="log">
      <h2 id="log" class="h3">Decision log</h2>
      {#each view.decisions.toReversed() as decision (decision.id)}
        <article class="entry">
          <div class="between">
            <p><strong>{decision.action} {decision.option}</strong> for {title(decision.workflow).toLowerCase()}{decision.reason ? `, because of ${decision.reason.toLowerCase()}` : ''}{decision.until ? `, review on ${decision.until}` : ''}</p>
            <time class="num small muted">{decision.at}</time>
          </div>
          <FollowUp {decision} workspace={view} pending={ledger.pending} save={(path, payload) => ledger.run(() => api<View>(path, 'PUT', payload), 'Follow-up saved.')} />
        </article>
      {:else}
        <p class="muted">No decisions yet. Open a card on <a href="/today/">Today</a> to record one.</p>
      {/each}
    </section>

    <section class="stack" aria-labelledby="prefs">
      <h2 id="prefs" class="h3">Preferences</h2>
      {#each view.preferences as preference (preference.workflow)}
        <div class="between pref">
          <span>Don’t suggest {preference.option.toLowerCase()} for {title(preference.workflow).toLowerCase()} ({preference.reason?.toLowerCase()})</span>
          <button class="btn" disabled={ledger.pending} onclick={() => ledger.run(() => api<View>('workspace/preference/' + preference.workflow, 'DELETE'), 'Preference removed.')}>Remove preference</button>
        </div>
      {:else}<p class="muted">Rejecting a card with a reason adds a preference here.</p>{/each}
    </section>
  </div>
{/if}

<style>
  .h3 { font-size: var(--step-2); }
  .gut { display: flex; align-items: baseline; gap: 20px; flex-wrap: wrap; }
  .big { font-size: var(--step-4); line-height: 1; }
  .entry { border-top: 1px solid var(--rule); padding-top: 14px; display: grid; gap: 4px; }
  .pref { border-top: 1px solid var(--rule); padding-top: 12px; align-items: center; }
</style>
