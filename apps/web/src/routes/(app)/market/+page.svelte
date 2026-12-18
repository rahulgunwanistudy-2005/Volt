<script lang="ts">
  import {api, shortDate, type Catalogue} from '../../../lib/model';
  import {ledger} from '../../../lib/state.svelte';
  import Figure from '../../../lib/ui/Figure.svelte';
  import PageHead from '../../../lib/ui/PageHead.svelte';

  let view = $derived(ledger.view);
  let query = $state('');
  let searching = $state(false);
  let found = $state<{method: string; tools: Catalogue['tools']}>();
  let job = $state('');
  let jobs = $derived([...new Set(ledger.catalogue?.tools.map((t) => t.job) ?? [])].sort());
  let verified = $derived(new Set(ledger.catalogue?.facts.filter((f) => f.field.includes('price') && !f.stale).map((f) => f.tool)));

  async function search(event: SubmitEvent) {
    event.preventDefault();
    searching = true;
    try { found = await api('catalogue/search?q=' + encodeURIComponent(query.trim())); }
    catch (failure) { ledger.error = failure instanceof Error ? failure.message : 'Search is unavailable right now.'; }
    finally { searching = false; }
  }
</script>

<svelte:head><title>Market · Volt</title></svelte:head>

<PageHead title="Market">
  Only the changes that touch one of your workflow steps. Every fact links to the publisher page it was quoted from, with the date it was checked.
</PageHead>

{#if view}
  <div class="stack-lg">
    <section class="stack" aria-labelledby="changes">
      <h2 id="changes" class="h3">Changes that matter to you</h2>
      {#each view.market as signal (signal.title)}
        <div class="change">
          <div><p class="c-title">{signal.title}</p><p class="small muted">{signal.detail}</p></div>
          {#if signal.workflow}<a class="btn" href="/today/?card={signal.workflow}">Review the decision</a>{/if}
        </div>
      {:else}
        <p class="muted">No relevant launches, price changes or policy changes this week.{#if view.sample} Advance the sample clock to see one arrive.{/if}</p>
      {/each}
    </section>

    <form class="panel stack" onsubmit={search}>
      <h2 class="h3">Find tools for a task</h2>
      <div class="search">
        <label class="field">Describe the work<input bind:value={query} placeholder="Turn customer calls into notes" required minlength="2" maxlength="160" /></label>
        <button class="btn primary" type="submit" disabled={searching}>{searching ? 'Searching' : 'Search the catalogue'}</button>
      </div>
      {#if found}
        <p class="small muted" role="status">Matched by {found.method === 'BM25 and BGE' ? 'keywords and a local embedding model' : 'keywords'}.</p>
        <ul class="tools">
          {#each found.tools as tool (tool.id)}
            <li><a href={tool.url} target="_blank" rel="noreferrer">{tool.name}</a><span class="small muted">{tool.job}{verified.has(tool.id) ? '' : ', price unverified'}</span></li>
          {:else}<li class="muted">No match. Try a tool name or the type of work.</li>{/each}
        </ul>
      {/if}
    </form>

    <section class="stack" aria-labelledby="catalogue">
      <div class="between">
        <h2 id="catalogue" class="h3">Open catalogue</h2>
        <label class="field inline">Job<select bind:value={job}><option value="">All jobs</option>{#each jobs as item (item)}<option>{item}</option>{/each}</select></label>
      </div>
      <p class="small muted">{ledger.catalogue?.tools.length ?? 0} tools and {ledger.catalogue?.facts.length ?? 0} quoted facts, CC BY 4.0. <a href="/api/catalogue">JSON</a>, <a href="/api/catalogue.csv">CSV</a>.</p>
      <ul class="tools grid">
        {#each (ledger.catalogue?.tools ?? []).filter((t) => !job || t.job === job) as tool (tool.id)}
          {@const facts = ledger.catalogue?.facts.filter((f) => f.tool === tool.id) ?? []}
          <li>
            <a href={tool.url} target="_blank" rel="noreferrer">{tool.name}</a>
            <span class="small muted">{tool.job}</span>
            {#each facts as fact (fact.field)}
              <span class="small"><Figure why={`“${fact.quote}” Checked ${shortDate(fact.retrieved)}${fact.stale ? ', due for a refresh' : ''}.`} href={fact.url}>{fact.value}</Figure></span>
            {:else}<span class="small muted">Price unverified</span>{/each}
          </li>
        {/each}
      </ul>
    </section>
  </div>
{/if}

<style>
  .h3 { font-size: var(--step-2); }
  .change { display: flex; justify-content: space-between; gap: 16px; align-items: center; border-top: 1px solid var(--rule); padding: 14px 0; flex-wrap: wrap; }
  .c-title { font-weight: 500; }
  .search { display: grid; grid-template-columns: 1fr auto; gap: 12px; align-items: end; }
  .tools { list-style: none; margin: 0; padding: 0; }
  .tools li { display: grid; gap: 2px; border-top: 1px solid var(--rule); padding: 10px 0; }
  .tools.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 0 24px; }
  .inline { grid-template-columns: auto 200px; align-items: center; }
  @media (max-width: 640px) { .search { grid-template-columns: 1fr; } }
</style>
