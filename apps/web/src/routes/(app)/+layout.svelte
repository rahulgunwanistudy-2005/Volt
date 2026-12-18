<script lang="ts">
  import {onMount, type Snippet} from 'svelte';
  import {afterNavigate} from '$app/navigation';
  import {page} from '$app/state';
  import {shortDate} from '../../lib/model';
  import {ledger} from '../../lib/state.svelte';
  import Mark from '../../lib/ui/Mark.svelte';
  import ThemeToggle from '../../lib/ui/ThemeToggle.svelte';

  let {children}: {children: Snippet} = $props();
  const links = [
    ['/today/', 'Today'], ['/audit/', 'Stack audit'], ['/workflow/', 'Workflow map'], ['/stack/', 'Subscriptions'],
    ['/market/', 'Market'], ['/decisions/', 'Decisions'], ['/trust/', 'Trust']
  ] as const;

  onMount(() => { void ledger.load(); void ledger.loadCatalogue(); });
  afterNavigate(({from}) => {
    if (from) document.querySelector<HTMLElement>('#page-heading')?.focus({preventScroll: true});
  });
  let view = $derived(ledger.view);
</script>

<header class="bar">
  <div class="wrap bar-inner">
    <a class="brand" href="/" aria-label="Volt home"><Mark /> <span>Volt</span></a>
    {#if view}
      <p class="who small">{view.sample ? `${view.profile.name}, a fictional business` : view.profile.name}</p>
    {/if}
    <div class="row tools"><ThemeToggle /></div>
  </div>
  <nav class="wrap tabs" aria-label="Workspace">
    {#each links as [href, label] (href)}
      <a {href} aria-current={page.url.pathname === href ? 'page' : undefined}>{label}</a>
    {/each}
  </nav>
</header>

{#if view?.sample}
  <div class="clock">
    <div class="wrap clock-inner">
      <p class="small">Sample clock <strong class="num">{shortDate(view.audit.as_of)}</strong>. Move it forward to watch triggers fire, the Monday brief change and outcome checks come due.</p>
      <div class="row">
        <button class="btn ghost" disabled={ledger.pending} onclick={() => ledger.sample(view?.profile.name === 'Lumen' ? 'shop' : 'lumen')}>{view.profile.name === 'Lumen' ? 'Switch to the clothing shop' : 'Switch to Lumen'}</button>
        <button class="btn" disabled={ledger.pending} onclick={() => ledger.advance(7)}>Advance a week</button>
        <button class="btn" disabled={ledger.pending} onclick={() => ledger.advance(30)}>Advance a month</button>
      </div>
    </div>
  </div>
{/if}

<main id="main" class="wrap">
  <div class="status" aria-live="polite">
    {#if ledger.error}<p class="notice error" role="alert">{ledger.error}</p>{/if}
    {#if ledger.notice}<p class="notice ok" role="status">{ledger.notice}</p>{/if}
  </div>
  {@render children()}
</main>

<footer class="wrap foot small muted">
  <p>Volt records your decisions. It never buys, cancels, switches or messages anyone, and it takes no affiliate money.</p>
  <p><a href="/replay/">Replay study</a> · <a href="/api/catalogue">Open catalogue</a> · <a href="https://github.com/rahulgunwanistudy-2005/Volt">Source</a></p>
</footer>

<style>
  .bar { border-bottom: 1px solid var(--rule); background: var(--paper); position: sticky; top: 0; z-index: 10; }
  .bar-inner { display: flex; align-items: center; gap: 20px; min-height: 64px; }
  .brand { display: inline-flex; align-items: center; gap: 9px; font: 500 22px/1 var(--serif); text-decoration: none; color: var(--ink); }
  .who { color: var(--slate); padding-left: 20px; border-left: 1px solid var(--rule); }
  .tools { margin-left: auto; }
  .tabs { display: flex; gap: 26px; overflow-x: auto; scrollbar-width: none; }
  .tabs::-webkit-scrollbar { display: none; }
  .tabs a { padding: 10px 0 12px; font-size: var(--step--1); color: var(--slate); text-decoration: none; white-space: nowrap; border-bottom: 2px solid transparent; }
  .tabs a:hover { color: var(--ink); }
  .tabs a[aria-current=page] { color: var(--ink); border-bottom-color: var(--ink); }
  .clock { background: var(--sheet); border-bottom: 1px solid var(--rule); }
  .clock-inner { display: flex; align-items: center; justify-content: space-between; gap: 12px 24px; flex-wrap: wrap; padding-block: 10px; }
  .clock p { max-width: 70ch; }
  main { min-height: 60vh; padding-bottom: 72px; }
  .status { display: grid; gap: 8px; padding-top: 16px; }
  .status:empty { padding-top: 0; }
  .foot { border-top: 1px solid var(--rule); padding-block: 24px 40px; display: grid; gap: 6px; }
  @media (max-width: 640px) {
    .who { display: none; }
    .tabs { gap: 20px; }
  }
</style>
