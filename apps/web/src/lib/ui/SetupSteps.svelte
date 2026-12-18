<script lang="ts">
  import type {View} from '../model';
  // Five steps from a statement to a decision. Shown only for real workspaces until all are done.
  let {view, current}: {view: View; current: string} = $props();
  let steps = $derived([
    {href: '/audit/', label: 'Upload a statement', done: view.audit.line_count > 0},
    {href: '/onboarding/', label: 'Confirm merchants', done: view.audit.charges.length > 0 && view.audit.charges.every((c) => c.match === 'confirmed' || c.match === 'alias')},
    {href: '/onboarding/', label: 'Describe the business', done: view.profile.name !== 'My business' || view.profile.stage !== 'Exploring'},
    {href: '/workflow/', label: 'Map a workflow step', done: view.cards.length > 0},
    {href: '/today/', label: 'Make a decision', done: view.decisions.length > 0}
  ]);
  let doneCount = $derived(steps.filter((s) => s.done).length);
</script>

{#if !view.sample && doneCount < steps.length}
  <nav class="setup" aria-label="Setup progress">
    <p class="small muted">Setup, {doneCount} of {steps.length} done</p>
    <ol>
      {#each steps as step, i (step.label)}
        <li class:done={step.done}>
          <a href={step.href} aria-current={step.href === current && !step.done ? 'step' : undefined}>
            <span class="mark" aria-hidden="true">{step.done ? '✓' : i + 1}</span>
            <span>{step.label}<span class="visually-hidden">{step.done ? ', done' : ', to do'}</span></span>
          </a>
        </li>
      {/each}
    </ol>
  </nav>
{/if}

<style>
  .setup { display: grid; gap: 8px; margin: 8px 0 4px; }
  ol { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); border: 1px solid var(--rule); border-radius: var(--radius-m); overflow: hidden; }
  li + li { border-left: 1px solid var(--rule); }
  a { display: flex; align-items: center; gap: 10px; padding: 12px 14px; text-decoration: none; color: var(--slate); font-size: var(--step--1); height: 100%; }
  a:hover { background: var(--sheet); color: var(--ink); }
  a[aria-current=step] { color: var(--ink); background: var(--sheet); font-weight: 500; }
  .mark { flex: none; width: 24px; height: 24px; border-radius: 50%; border: 1px solid var(--rule-strong); display: grid; place-items: center; font: 500 12px/1 var(--mono); }
  .done a { color: var(--ink); }
  .done .mark { background: var(--pine); border-color: var(--pine); color: #fff; }
  @media (max-width: 760px) {
    ol { grid-template-columns: 1fr; }
    li + li { border-left: 0; border-top: 1px solid var(--rule); }
  }
</style>
