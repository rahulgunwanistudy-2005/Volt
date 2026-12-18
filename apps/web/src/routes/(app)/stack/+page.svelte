<script lang="ts">
  import {money} from '../../../lib/model';
  import {ledger} from '../../../lib/state.svelte';
  import Figure from '../../../lib/ui/Figure.svelte';
  import PageHead from '../../../lib/ui/PageHead.svelte';

  let view = $derived(ledger.view);
  function flags(key: string) {
    return view?.audit.findings.filter((f) => f.keys.includes(key)) ?? [];
  }
  function policy(tool: string | null) {
    return ledger.catalogue?.facts.find((f) => f.tool === tool && f.field.startsWith('data_policy'));
  }
</script>

<svelte:head><title>Subscriptions · Volt</title></svelte:head>

<PageHead title="Subscriptions">
  Every paid tool on the statement with its cadence, renewal, overlaps, usage signals and data policy where a dated source exists.
</PageHead>

{#if view && view.audit.charges.length}
  <div class="scroll-x">
    <table class="ledger">
      <thead><tr><th scope="col">Tool</th><th scope="col" class="right">Monthly</th><th scope="col">Cadence</th><th scope="col">Renewal</th><th scope="col">Signals</th><th scope="col">Trains on your data?</th></tr></thead>
      <tbody>
        {#each view.audit.charges as charge (charge.key)}
          {@const fact = policy(charge.tool)}
          <tr>
            <td><strong>{charge.name}</strong><span class="small muted block">{ledger.catalogue?.tools.find((t) => t.id === charge.tool)?.job ?? 'Not in the catalogue'}</span></td>
            <td class="num right">{money(charge.monthly, charge.currency)}</td>
            <td>{charge.cadence}</td>
            <td class="num">{charge.renewal ?? '—'}</td>
            <td>
              {#each flags(charge.key) as flag (flag.kind + flag.title)}<span class="pill quiet">{flag.kind}</span> {/each}
              {#if !flags(charge.key).length}<span class="small muted">None</span>{/if}
            </td>
            <td>{#if fact}<Figure why={`“${fact.quote}” Retrieved ${fact.retrieved}.`} href={fact.url}>{fact.value}</Figure>{:else}<span class="small muted">Unverified</span>{/if}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
{:else if view}
  <section class="sheet stack"><p class="muted">Import a statement to list your paid tools.</p><div><a class="btn" href="/audit/">Open the stack audit</a></div></section>
{/if}

<style>.block { display: block; }</style>
