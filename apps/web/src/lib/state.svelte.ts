import {api, type Catalogue, type Decision, type Evidence, type Kind, type View} from './model';

/** One workspace shared by every screen. The server owns the truth; this mirrors its latest view. */
class Ledger {
  view = $state<View>();
  catalogue = $state<Catalogue>();
  evidence = $state<Evidence>();
  pending = $state(false);
  loading = $state(false);
  error = $state('');
  notice = $state('');
  private source: EventSource | undefined;
  private revision = '';

  async load(force = false) {
    if ((this.view && !force) || this.loading) return;
    this.loading = true;
    try {
      this.view = await api<View>('workspace');
      this.listen();
    } catch (failure) {
      this.error = message(failure, 'The workspace could not be loaded. Refresh to try again.');
    } finally {
      this.loading = false;
    }
  }

  async loadCatalogue() {
    if (this.catalogue) return;
    try { this.catalogue = await api<Catalogue>('catalogue'); } catch { /* The catalogue links show as unavailable. */ }
  }

  async loadEvidence() {
    if (this.evidence) return;
    try { this.evidence = await api<Evidence>('evidence'); } catch { /* The trust screen shows its empty state. */ }
  }

  /** Run one server action. Returns true when it succeeded. */
  async run(work: () => Promise<View | null>, notice = ''): Promise<boolean> {
    if (this.pending) return false;
    this.pending = true;
    this.error = '';
    this.notice = '';
    try {
      const next = await work();
      if (next) this.view = next;
      this.notice = notice;
      this.listen();
      return true;
    } catch (failure) {
      this.error = message(failure, 'That did not save. Check your connection and try again.');
      return false;
    } finally {
      this.pending = false;
    }
  }

  sample(kind: 'lumen' | 'shop' = 'lumen') {
    return this.run(async () => {
      if (this.view?.sample) await api<null>('workspace', 'DELETE');
      return api<View>(`workspace/sample?kind=${kind}`, 'POST');
    });
  }
  advance(days: 7 | 30) {
    return this.run(() => api<View>(`workspace/advance?days=${days}`, 'POST'),
      days === 7 ? 'Sample clock moved forward one week.' : 'Sample clock moved forward one month.');
  }
  gut(workflow: string, option: Kind) { return this.run(() => api<View>('workspace/gut', 'PUT', {workflow, option})); }
  decide(workflow: string, decision: Pick<Decision, 'action' | 'option' | 'reason' | 'until'>) {
    return this.run(() => api<View>('workspace/decision', 'POST', {workflow, ...decision}), `${decision.action} recorded in your decision log.`);
  }
  async forget() {
    const done = await this.run(async () => {
      await api<null>('workspace', 'DELETE');
      return api<View>('workspace');
    }, 'Everything in this workspace was deleted.');
    return done;
  }

  private listen() {
    if (this.source || typeof EventSource === 'undefined') return;
    this.source = new EventSource('/api/events');
    this.source.addEventListener('revision', (event: MessageEvent<string>) => {
      const changed = this.revision && this.revision !== event.data;
      this.revision = event.data;
      if (changed && !this.pending) void api<View>('workspace').then((value) => { if (!this.pending) this.view = value; }).catch(() => {});
    });
    // The server closes the stream after a short window; reconnect lazily on the next action.
    this.source.addEventListener('error', () => { this.source?.close(); this.source = undefined; });
  }
}

function message(failure: unknown, fallback: string) {
  return failure instanceof Error && failure.message ? failure.message : fallback;
}

export const ledger = new Ledger();
