<script lang="ts">
  import {goto} from '$app/navigation';
  import {api, money, shortDate, type Step, type View} from '../../../lib/model';
  import {ledger} from '../../../lib/state.svelte';
  import PageHead from '../../../lib/ui/PageHead.svelte';
  import SetupSteps from '../../../lib/ui/SetupSteps.svelte';
  import WorkflowForm from '../../../lib/WorkflowForm.svelte';

  let view = $derived(ledger.view);
  let editId = $state('');
  let editing = $derived(view?.cards.find((c) => c.step.id === editId)?.step);

  async function save(step: Step) {
    if (await ledger.run(() => api<View>('workspace/workflow', 'PUT', step), 'Workflow step confirmed.')) await goto(`/today/?card=${encodeURIComponent(step.id)}`);
  }
  function logTask(event: SubmitEvent & {currentTarget: HTMLFormElement}) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    void ledger.run(() => api<View>('workspace/task', 'POST', {workflow: data.get('workflow'), minutes: Number(data.get('minutes')), at: data.get('at')}), 'Task logged. Time for this step is now measured.');
  }
</script>

<svelte:head><title>Workflow map · Volt</title></svelte:head>

<PageHead title="Workflow map">
  Each recurring step with who does it, how long it takes and what it costs. Measured times come from your task log; everything else is labelled as an estimate.
</PageHead>

{#if ledger.view}<SetupSteps view={ledger.view} current="/workflow/" />{/if}

{#if view}
  <div class="stack-lg">
    {#if view.cards.length}
      <div class="scroll-x">
        <table class="ledger steps">
          <thead><tr><th scope="col">Step</th><th scope="col">Done by</th><th scope="col">Current method</th><th scope="col" class="right">Minutes</th><th scope="col" class="right">A month</th><th scope="col" class="right">Cost</th><th scope="col">Quality bar</th><th scope="col"><span class="visually-hidden">Actions</span></th></tr></thead>
          <tbody>
            {#each view.cards as card (card.step.id)}
              {@const step = card.step}
              <tr>
                <td><a href="/today/?card={step.id}">{step.title}</a><span class="small muted block">{step.job}, {step.audience.toLowerCase()}</span></td>
                <td>{step.owner}</td>
                <td>{step.current.label}</td>
                <td class="num right">{Number(step.current.minutes).toFixed(0)}<span class="small muted block">{step.measured ? 'measured' : 'estimated'}</span></td>
                <td class="num right">{step.volume}</td>
                <td class="num right">{money(step.current.cost)}</td>
                <td>{['', 'Draft', 'Production', 'High stakes'][step.quality]}</td>
                <td><button class="btn ghost" onclick={() => editId = step.id}>Edit</button></td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    {/if}

    {#if Object.keys(view.calendar).length}
      <section class="stack">
        <h2 class="h3">Calendar evidence</h2>
        <ul class="cal">
          {#each Object.entries(view.calendar) as [label, minutes] (label)}<li><span>{label}</span><span class="num">{(minutes / 60).toFixed(1)} h</span></li>{/each}
        </ul>
      </section>
    {/if}

    {#if view.cards.length}
      <form class="panel stack" onsubmit={logTask}>
        <h2 class="h3">Log a finished task</h2>
        <p class="small muted">“Spent three hours on the deck.” Logged tasks replace estimates with measured time for the last 30 days.</p>
        <div class="grid-form">
          <label class="field">Step<select name="workflow">{#each view.cards as item (item.step.id)}<option value={item.step.id}>{item.step.title}</option>{/each}</select></label>
          <label class="field">Minutes<input name="minutes" type="number" min="1" max="60000" required /></label>
          <label class="field">Date<input name="at" type="date" value={view.audit.as_of} max={view.audit.as_of} required /></label>
        </div>
        <div><button class="btn" type="submit" disabled={ledger.pending}>Log time</button></div>
      </form>
    {/if}

    <section class="panel stack">
      <div class="between"><h2 class="h3">{editing ? 'Edit ' + editing.title.toLowerCase() : 'Add a workflow step'}</h2>{#if editing}<button class="btn ghost" onclick={() => editId = ''}>Add a new step instead</button>{/if}</div>
      <p class="small muted">Keep and By hand are required. Add up to three alternatives with your own estimates; Volt rules out any below your quality bar. As of {shortDate(view.audit.as_of)}.</p>
      <WorkflowForm initial={editing} pending={ledger.pending} save={save} />
    </section>
  </div>
{/if}

<style>
  .h3 { font-size: var(--step-2); }
  .block { display: block; }
  .cal { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 0 24px; }
  .cal li { display: flex; justify-content: space-between; border-top: 1px solid var(--rule); padding: 10px 0; }
</style>
