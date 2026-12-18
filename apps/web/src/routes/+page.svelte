<script lang="ts">
  import {onMount, tick} from 'svelte';
  import DecisionCard from '../lib/DecisionCard.svelte';
  import FollowUp from '../lib/FollowUp.svelte';
  import WorkflowForm from '../lib/WorkflowForm.svelte';
  import {api, money, type Catalogue, type Decision, type Kind, type Profile, type Step, type View} from '../lib/model';
  import './app.css';

  const screens = ['Today', 'Stack audit', 'Onboarding', 'Workflow map', 'Stack', 'Market', 'Decisions', 'Replay', 'Trust'] as const;
  type Screen = typeof screens[number] | 'Home';
  let page = $state<Screen>('Home');
  let workspace = $state<View>();
  let specimen = $state<View>();
  let marketQuery = $state('');
  let searchResult = $state<{method:string; tools:Catalogue['tools']}>();
  let searching = $state(false);
  async function searchMarket() {
    searching = true;
    error = '';
    try {
      searchResult = await api('catalogue/search?q=' + encodeURIComponent(marketQuery.trim()));
    } catch (failure) {
      error = failure instanceof Error ? failure.message : 'Catalogue search is unavailable.';
    } finally {
      searching = false;
    }
  }
  let catalogue = $state<Catalogue>();
  let pending = $state(false);
  let error = $state('');
  let notice = $state('');
  let dark = $state(false);
  let cardId = $state('decks');
  let editId = $state('');
  let showMap = $state(false);
  let uploadFile = $state<File>();
  let uploadKind = $state<'statement'|'usage'|'calendar'>('statement');
  let mapping = $state({date:'Date',merchant:'Description',amount:'Amount',currency:'',date_order:'',charge_sign:''});
  let profile = $state<Profile>({name:'My business',stage:'Exploring',team:1,revenue:'',budget:null,goal:'',interruptions:3});
  let confirmDelete = $state(false);
  let selected = $derived(workspace?.cards.find((card) => card.step.id === cardId) ?? workspace?.cards[0]);
  let specimenCard = $derived(specimen?.cards.find((card) => card.step.id === 'meetings'));

  let connected = $derived(page !== 'Home' && Boolean(workspace));
  $effect(() => {
    if (!connected) return;
    let last: string | undefined;
    const source = new EventSource('/api/events');
    source.addEventListener('revision', (event: MessageEvent<string>) => {
      if (last && last !== event.data && !pending) {
        void api<View>('workspace').then((value) => {
          if (!pending && page !== 'Home') workspace = value;
        }).catch(() => {});
      }
      last = event.data;
    });
    return () => source.close();
  });

  function theme(value: boolean) {
    dark = value;
    document.documentElement.dataset.theme = value ? 'dark' : 'light';
    localStorage.setItem('qm-theme', value ? 'dark' : 'light');
  }

  onMount(() => {
    theme(localStorage.getItem('qm-theme') === 'dark');
    void api<View>('sample').then((value) => specimen = value).catch(() => {});
    void api<Catalogue>('catalogue').then((value) => catalogue = value).catch(() => {});
    function restore() {
      const hash = decodeURIComponent(window.location.hash.slice(1));
      if ((screens as readonly string[]).includes(hash)) {
        page = hash as Screen;
        if (!workspace && !pending) void execute(() => api<View>('workspace'));
      } else page = 'Home';
    }
    restore();
    window.addEventListener('popstate', restore);
    return () => window.removeEventListener('popstate', restore);
  });

  async function go(screen: Screen) {
    page = screen;
    window.history.pushState(null, '', screen === 'Home' ? window.location.pathname : '#' + encodeURIComponent(screen));
    window.scrollTo(0, 0);
    await tick();
    document.querySelector<HTMLElement>('#page-heading')?.focus({preventScroll:true});
  }

  async function execute(work: () => Promise<View>, next?: Screen, message = '') {
    if (pending) return;
    pending = true;
    error = '';
    notice = '';
    try {
      workspace = await work();
      profile = {...workspace.profile};
      notice = message;
      if (next) await go(next);
    } catch (failure) {
      error = failure instanceof Error ? failure.message : 'The workspace is unavailable. Try again.';
    } finally {
      pending = false;
    }
  }

  async function sample() {
    await execute(() => api<View>('workspace/sample','POST'), 'Stack audit');
  }
  async function openAudit() {
    await execute(() => api<View>('workspace'), 'Stack audit');
  }

  async function submitUpload() {
    if (!uploadFile) {
      error = 'Choose a file to upload.';
      return;
    }
    const file = uploadFile;
    const headers: Record<string,string> = {};
    if (uploadKind === 'statement' && showMap) {
      headers['X-Column-Mapping'] = encodeURIComponent(JSON.stringify(Object.fromEntries(Object.entries(mapping).filter(([,v]) => v))));
    }
    await execute(() => api<View>('workspace/upload/' + uploadKind, 'POST', file, headers), undefined, 'Import processed.');
  }

  function markGut(kind: Kind) {
    if (selected) void execute(() => api<View>('workspace/gut','PUT',{workflow:selected?.step.id,option:kind}));
  }

  function record(decision: Pick<Decision,'action'|'option'|'reason'|'until'>) {
    if (selected) void execute(() => api<View>('workspace/decision','POST',{workflow:selected?.step.id,...decision}), undefined, 'Decision recorded.');
  }

  async function clear() {
    await execute(async () => {
      await api<null>('workspace','DELETE');
      confirmDelete = false;
      uploadFile = undefined;
      editId = '';
      return api<View>('workspace');
    }, 'Home');
  }

  function submitStep(step: Step) {
    void execute(() => api<View>('workspace/workflow','PUT',step), 'Today', 'Workflow confirmed.');
    cardId = step.id;
  }
</script>

<svelte:head>
  <title>Quartermaster | The founder’s tool ledger</title>
  <meta name="description" content="Find overlapping AI subscriptions and compare the cost of changing how your team works." />
</svelte:head>

<header class="site">
  <div class="bar">
    <button class="brand" onclick={() => go('Home')}><span class="mark" aria-hidden="true">Q</span>Quartermaster</button>
    <div class="header-actions"><button class="quiet" onclick={() => {if (!workspace) void execute(() => api<View>('workspace'),'Trust'); else void go('Trust');}}>Trust</button><button class="quiet" aria-label={dark ? 'Use light theme' : 'Use dark theme'} onclick={() => theme(!dark)}>{dark ? 'Light' : 'Dark'}</button></div>
  </div>
</header>

<main class="wrap">
  {#if error}<p class="warning" role="alert">{error}</p>{/if}
  {#if notice}<p class="muted mt-2" role="status">{notice}</p>{/if}

  {#if page === 'Home'}
    <section class="hero">
      <div>
        <h1 id="page-heading" tabindex="-1">Which AI tools are worth keeping?</h1>
        <p class="lead">Audit your subscriptions, then compare the time, cost and quality of changing how your team works.</p>
        <div class="actions">
          <button class="primary" disabled={pending} onclick={openAudit}>Audit my stack in 5 minutes</button>
          <button disabled={pending} onclick={sample}>Explore a sample business</button>
        </div>
        <p class="footnote">No signup or affiliate fees. You decide what to change.</p>
      </div>
      <aside class="paper" aria-label="Fictional decision example">
        <div class="preface"><span>Decision ledger</span><span class="footnote">Lumen · fictional</span></div>
        {#if specimenCard}
          <h2>{specimenCard.step.title}</h2>
          <div class="standout"><span>{specimenCard.winner.kind}</span><span class="numbers">{money(specimenCard.winner.value ?? 0)} / mo</span></div>
          <div class="rule-row"><span>Proposed workflow</span><strong>{specimenCard.winner.label}</strong></div>
          <div class="rule-row"><span>Estimated time saved</span><span class="numbers">{specimenCard.winner.hours_saved} h / mo</span></div>
          <div class="rule-row"><span>Founder review</span><span>Pending</span></div>
        {:else}
          <h2>Compare how work gets done</h2>
          <div class="rule-row"><span>Time</span><span>Hours saved</span></div>
          <div class="rule-row"><span>Cost</span><span>Monthly value</span></div>
          <div class="rule-row"><span>Quality</span><span>Founder review</span></div>
        {/if}
      </aside>
    </section>

  {:else if workspace}
    <div class="workheader">
      <p class="footnote">{workspace.sample ? 'Lumen · fictional business' : workspace.profile.name} <span class="numbers">/ {workspace.audit.as_of}</span></p>
      <h1 id="page-heading" tabindex="-1">{page}</h1>
      {#if workspace.sample}
        <div class="actions">
          <button disabled={pending} onclick={() => execute(() => api<View>('workspace/advance?days=7','POST'),undefined,'Sample date advanced.')}>Advance a week</button>
          <button disabled={pending} onclick={() => execute(() => api<View>('workspace/advance?days=30','POST'),undefined,'Sample date advanced.')}>Advance a month</button>
        </div>
      {/if}
    </div>
    <nav class="ledger-nav" aria-label="Workspace">
      {#each screens as screen (screen)}
        <button aria-current={page === screen ? 'page' : undefined} onclick={() => go(screen)}>{screen}</button>
      {/each}
    </nav>
    {#if page === 'Today'}
      {#if selected}
        <div class="grid-ledger">
          <div class="stack">
            <div class="ledger-list" aria-label="Workflow decisions">
              {#each workspace.cards as card (card.step.id)}
                <button aria-pressed={selected.step.id === card.step.id} onclick={() => cardId = card.step.id}>
                  <strong>{card.step.title}</strong><br />
                  <span class="footnote">{workspace.suppressed.includes(card.step.id) ? 'Muted by your decision' : card.step.job}</span>
                </button>
              {/each}
            </div>
            <aside class="stack" aria-label="Monday brief">
              <h3>Monday brief</h3>
              {#each [...workspace.interrupts, ...workspace.brief] as signal (signal.title + signal.detail)}
                <div class="finding"><strong>{signal.title}</strong><p class="muted">{signal.detail}</p></div>
              {:else}<p class="muted">There are no signals in this workspace yet.</p>{/each}
            </aside>
          </div>
          {#key selected.step.id}<DecisionCard card={selected} gut={workspace.gut[selected.step.id]} {pending} date={workspace.audit.as_of} facts={catalogue?.facts ?? []} decisions={workspace.decisions} saveGut={markGut} saveDecision={record} />{/key}
        </div>
      {:else}
        <p class="lead mb-4">Confirm a workflow step to compare your current method with an alternative.</p>
        <button class="primary" onclick={() => go('Onboarding')}>Set up my workflow</button>
      {/if}
    {:else if page === 'Stack audit' || page === 'Stack'}
      <div class="stack">
        {#if !workspace.sample && page === 'Stack audit'}
          <form class="stack paper" onsubmit={(e) => {e.preventDefault(); uploadKind = 'statement'; void submitUpload();}}>
            <h2>Upload a card statement</h2>
            <p class="muted">Use a CSV with dates, merchant descriptions and amounts. Currency defaults to USD when the file has no currency column.</p>
            <label>Statement CSV<input type="file" accept=".csv,text/csv" onchange={(e) => uploadFile = e.currentTarget.files?.[0]} required /></label>
            <label class="flex items-center gap-2"><input type="checkbox" bind:checked={showMap} /> Map columns or select the charge sign</label>
            {#if showMap}
              <div class="form-grid">
                <label>Date column<input bind:value={mapping.date} required /></label>
                <label>Merchant column<input bind:value={mapping.merchant} required /></label>
                <label>Amount column<input bind:value={mapping.amount} required /></label>
                <label>Currency column<input bind:value={mapping.currency} /></label>
                <label>Slash date order<select bind:value={mapping.date_order}><option value="">Auto</option><option value="MDY">Month first</option><option value="DMY">Day first</option></select></label>
                <label>Charge sign<select bind:value={mapping.charge_sign}><option value="">Auto</option><option value="positive">Positive</option><option value="negative">Negative</option></select></label>
              </div>
            {/if}
            <div class="actions"><button type="submit" class="primary" disabled={pending}>Run stack audit</button><button type="button" disabled={pending} onclick={sample}>Use fictional Lumen</button></div>
          </form>
        {/if}
        {#if workspace.audit.line_count}
          <div class="metrics">
            {#each Object.entries(workspace.audit.totals) as [currency, total] (currency)}
              <div class="metric"><span>Monthly spend · {currency}</span><strong>{money(total,currency)}</strong></div>
            {/each}
            <div class="metric"><span>Statement transactions</span><strong>{workspace.audit.line_count}</strong></div>
            <div class="metric"><span>Findings to review</span><strong>{workspace.audit.findings.length}</strong></div>
          </div>
          <p class="footnote">Spend uses recent charges and monthly equivalents for identified annual plans. Overlap flags shared jobs. Idle and limit flags require usage evidence.</p>
          {#if page === 'Stack audit'}
            <div class="section-head"><h2>Findings</h2><button class="primary" onclick={() => go(workspace?.sample ? 'Today' : 'Onboarding')}>{workspace.sample ? 'Open decision ledger' : 'Confirm merchant mappings'}</button></div>
            {#each workspace.audit.findings as finding (finding.kind + finding.title)}
              <details>
                <summary>{finding.kind} / {finding.title}</summary>
                <p>{finding.detail}</p>
                {#each workspace.audit.charges.filter((charge) => finding.keys.includes(charge.key)) as charge (charge.key)}
                  <p class="rule-row"><span>{charge.name} · row {charge.lines.at(-1)?.row} · {charge.lines.at(-1)?.date}</span><span class="numbers">{money(charge.lines.at(-1)?.amount ?? 0, charge.currency)}</span></p>
                {/each}
              </details>
            {:else}<p class="muted">No overlap, idle usage, upcoming annual renewal or plan-limit evidence was found.</p>{/each}
          {/if}
          <h2>Statement ledger</h2>
          {#each workspace.audit.charges as charge (charge.key)}
            <details>
              <summary>{charge.name} <span class="numbers">· {money(charge.monthly, charge.currency)} / mo</span> <span class="footnote">· {charge.cadence}</span></summary>
              <p class="muted">Mapping: {charge.match}. {charge.renewal ? 'Estimated renewal ' + charge.renewal + '.' : 'Renewal date unverified.'}</p>
              <!-- svelte-ignore a11y_no_noninteractive_tabindex (Keyboard scrolling for wide evidence tables) -->
              <div class="table-scroll" role="region" aria-label={charge.name + ' statement lines'} tabindex="0">
                <table><thead><tr><th scope="col">Row</th><th scope="col">Date</th><th scope="col">Descriptor</th><th scope="col" class="amount">Charge</th></tr></thead>
                  <tbody>{#each charge.lines.toReversed() as entry (entry.row)}<tr><td>{entry.row}</td><td class="numbers">{entry.date}</td><td>{entry.descriptor}</td><td class="amount numbers">{money(entry.amount,entry.currency)}</td></tr>{/each}</tbody>
                </table>
              </div>
            </details>
          {/each}
        {:else if page === 'Stack'}
          <p class="lead">Import a statement to see your charges and recurring tools.</p><div><button onclick={() => go('Stack audit')}>Open stack audit</button></div>
        {/if}
      </div>
    {:else if page === 'Onboarding'}
      <div class="stack">
        {#if workspace.audit.charges.length}
          <section class="stack"><h2>Confirm your merchants</h2>
            {#each workspace.audit.charges as charge (charge.key)}
              <form class="rule-row" onsubmit={(e) => {e.preventDefault(); const data = new FormData(e.currentTarget); void execute(() => api<View>('workspace/mapping','PUT',{key:charge.key,tool:data.get('tool') || null}));}}>
                <label>{charge.lines.at(-1)?.descriptor} <span class="footnote">{charge.match}</span>
                  <select name="tool" value={charge.tool ?? ''}><option value="">Unmapped merchant</option>{#each catalogue?.tools ?? [] as tool (tool.id)}<option value={tool.id}>{tool.name}</option>{/each}</select>
                </label><button class="self-end" type="submit" disabled={pending}>Confirm</button>
              </form>
            {/each}
          </section>
        {/if}
        <form class="paper stack" onsubmit={(e) => {e.preventDefault(); void execute(() => api<View>('workspace/profile','PUT',profile),undefined,'Profile saved.');}}>
          <h2>Business profile</h2>
          <div class="form-grid">
            <label>Business name<input bind:value={profile.name} disabled={workspace.sample} maxlength="80" required /></label>
            <label>Stage<input bind:value={profile.stage} maxlength="80" /></label>
            <label>Team size<input type="number" min="1" bind:value={profile.team} required /></label>
            <label>Revenue band<input bind:value={profile.revenue} maxlength="80" /></label>
            <label>Monthly budget (USD)<input type="number" min="0" value={profile.budget ?? ''} oninput={(e) => profile.budget = e.currentTarget.value === '' ? null : e.currentTarget.valueAsNumber} /></label>
            <label>Weekly interruption budget<input type="number" min="0" max="20" bind:value={profile.interruptions} required /></label>
          </div>
          <label>90-day goal<textarea bind:value={profile.goal} maxlength="300"></textarea></label>
          <div><button type="submit" disabled={pending}>Save profile</button></div>
        </form>
        {#if !workspace.sample}
          <form class="paper stack" onsubmit={(e) => {e.preventDefault(); void submitUpload();}}>
            <h2>Optional evidence</h2>
            <label>Data type<select bind:value={uploadKind}><option value="usage">Usage export</option><option value="calendar">Calendar export</option><option value="statement">Card statement</option></select></label>
            <label>Upload data file<input type="file" accept=".csv,.json,.ics" onchange={(e) => uploadFile = e.currentTarget.files?.[0]} required /></label>
            <p class="footnote">Usage files use tool, date, quantity and optional limit columns. Calendar imports retain weekly category totals.</p>
            <div><button type="submit" disabled={pending}>Process export</button></div>
          </form>
        {/if}
        <div><button class="primary" onclick={() => go('Workflow map')}>Build my workflow map</button></div>
      </div>
    {:else if page === 'Workflow map'}
      <div class="stack">
        {#each workspace.cards as card (card.step.id)}
          <div class="rule-row"><div><strong>{card.step.title}</strong><p class="muted">{card.step.owner} / {card.step.current.label} / {card.step.current.minutes} min per task ({card.step.measured ? 'measured' : 'estimated'}) / {card.step.volume} per month</p></div><button onclick={() => editId = card.step.id}>Edit</button></div>
        {/each}
        {#if Object.keys(workspace.calendar).length}
          <details><summary>Calendar evidence</summary>{#each Object.entries(workspace.calendar) as [label, minutes] (label)}<p class="rule-row"><span>{label}</span><span class="numbers">{minutes} min</span></p>{/each}</details>
        {/if}
        {#if workspace.cards.length}
          <form class="paper stack" onsubmit={(e) => {e.preventDefault(); const data = new FormData(e.currentTarget); void execute(() => api<View>('workspace/task','POST',{workflow:data.get('workflow'),minutes:Number(data.get('minutes')),at:data.get('at')}),undefined,'Task logged.');}}>
            <h3>Log a completed task</h3>
            <div class="form-grid">
              <label>Workflow<select name="workflow">{#each workspace.cards as item (item.step.id)}<option value={item.step.id}>{item.step.title}</option>{/each}</select></label>
              <label>Minutes<input name="minutes" type="number" min="1" max="60000" required /></label>
              <label>Date<input name="at" type="date" value={workspace.audit.as_of} max={workspace.audit.as_of} required /></label>
            </div><div><button type="submit" disabled={pending}>Log time</button></div>
          </form>
        {/if}
        <section class="paper stack">
          <div class="section-head"><h2>{editId ? 'Edit workflow step' : 'Add workflow step'}</h2>{#if editId}<button onclick={() => editId = ''}>New workflow step</button>{/if}</div>
          <WorkflowForm initial={workspace.cards.find((card) => card.step.id === editId)?.step} {pending} save={submitStep} />
        </section>
      </div>
    {:else if page === 'Market'}
      <div class="stack">
        <h2>Changes for your workflow</h2>
        {#each workspace.market as signal (signal.title + signal.detail)}
          <div class="rule-row"><div><strong>{signal.title}</strong><p>{signal.detail}</p></div><button onclick={() => {cardId = signal.workflow ?? cardId; void go('Today');}}>Review decision</button></div>
        {:else}<p class="lead">There are no relevant market changes in this briefing.</p>{/each}
        <form class="paper stack" onsubmit={(e) => {e.preventDefault(); void searchMarket();}}>
          <h3>Find tools for a workflow</h3>
          <label>Describe the work<input placeholder="Turn customer calls into notes" bind:value={marketQuery} required minlength="2" maxlength="160" /></label>
          <div><button type="submit" disabled={searching}>{searching ? 'Searching' : 'Find matching tools'}</button></div>
          {#if searchResult}
            <p class="footnote" role="status">Search: {searchResult.method === 'BM25 and BGE' ? 'keywords and local BGE embeddings' : 'keywords'}.</p>
            {#each searchResult.tools as tool (tool.id)}
              <p class="rule-row"><a href={tool.url} target="_blank" rel="noreferrer">{tool.name}</a><span>{tool.job}
                {#if !catalogue?.facts.some((fact) => fact.tool === tool.id && fact.field.includes('price') && !fact.stale)}<small class="muted block">Price unverified</small>{/if}</span></p>
            {:else}<p class="muted">No tools matched. Try a tool name or the type of work.</p>{/each}
          {/if}
        </form>
        <h3>Verified catalogue evidence</h3>
        {#each (catalogue?.facts ?? []).filter((fact) => workspace?.cards.some((card) => card.options.some((option) => option.label.toLowerCase().includes(fact.tool)))) as fact (fact.tool + fact.field)}
          <div class="rule-row"><a href={fact.url} rel="noreferrer" target="_blank">{fact.quote}</a><span class="footnote" title={fact.retrieved}>{fact.stale ? 'Refresh needed' : 'Retrieved ' + fact.retrieved}</span></div>
        {/each}
      </div>
    {:else if page === 'Decisions'}
      <div class="stack">
        <p class="lead">Gut calls match {workspace.gut_matches} of {Object.keys(workspace.gut).length} current recommendations.</p>
        {#each workspace.decisions.toReversed() as decision (decision.id)}
          <div class="rule-row"><div><strong>{decision.action} / {decision.option}</strong><p>{workspace.cards.find((item) => item.step.id === decision.workflow)?.step.title ?? decision.workflow}{decision.reason ? ' · ' + decision.reason : ''}{decision.until ? ' · Review on ' + decision.until : ''}</p></div><time class="numbers">{decision.at}</time></div>
          <FollowUp {decision} {workspace} {pending} save={(path, payload) => execute(() => api<View>(path, 'PUT', payload),undefined,'Follow-up saved.')} />
        {:else}<p class="muted">Open a decision card to record a founder action.</p>{/each}
        <h3>Preferences</h3>
        {#each workspace.preferences as preference (preference.workflow)}
          <div class="rule-row"><span>{preference.workflow} / {preference.reason}</span><button disabled={pending} onclick={() => execute(() => api<View>('workspace/preference/' + preference.workflow,'DELETE'),undefined,'Preference removed.')}>Remove preference</button></div>
        {:else}<p class="muted">Rejection reasons appear here.</p>{/each}
      </div>
    {:else if page === 'Replay'}
      <h2>Founder replay study</h2>
      <p class="lead mt-3">No consented founder runs have been published. The replay harness compares cards from a historical cutoff with later documented actions.</p>
    {:else if page === 'Trust'}
      <div class="stack">
        <h2>Data and evidence</h2>
        <p class="lead">Quartermaster takes no affiliate money. It records your choices and leaves purchases, cancellations and account changes in your hands.</p>
        <p>Uploaded files are processed during the request. Parsed statement evidence and workspace decisions are retained for up to 24 hours of inactivity. Calendar titles are used to categorise events, then discarded. Business uploads stay out of model requests.</p>
        <div class="actions"><a class="button" href="/api/catalogue">Open catalogue JSON</a><a class="button" href="/api/catalogue.csv">Download catalogue CSV</a></div>
        <section class="paper stack"><h3>Model confidence</h3><p>The fictional workflow comparisons use founder estimates and deterministic arithmetic. A reliability chart requires a labelled set of model judgments.</p></section>
        {#if confirmDelete}
          <p role="alert">Delete the uploaded evidence, workflow and decisions in this workspace?</p><div class="actions"><button class="primary" disabled={pending} onclick={clear}>Delete workspace data</button><button onclick={() => confirmDelete = false}>Keep workspace data</button></div>
        {:else}<div><button onclick={() => confirmDelete = true}>Delete everything</button></div>{/if}
      </div>
    {/if}
  {:else}
    <div class="workheader" aria-live="polite"><h1 id="page-heading" tabindex="-1">{page}</h1><div class="skeleton"></div><p class="muted">{error ? 'The workspace could not be loaded.' : 'Loading workspace'}</p></div>
  {/if}
</main>
