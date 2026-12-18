export const kinds = ['Keep', 'By hand', 'Cheaper', 'Better', 'Consolidate'] as const;
/** Plain-language meaning of each option, shown wherever a founder chooses one. */
export const kindHint: Record<typeof kinds[number], string> = {
  'Keep': 'Carry on as today', 'By hand': 'Do it yourself, no tool', 'Cheaper': 'A lower-cost tool or plan',
  'Better': 'Pay more to save time', 'Consolidate': 'Use a tool you already pay for'
};
export type Kind = typeof kinds[number];
export type Candidate = {kind: Kind; label: string; minutes: string; cost: string; switching: string; quality: number | null; blocked?: string | null};
export type Step = {id: string; title: string; job: string; owner: string; audience: string; volume: number; hourly: string; quality: number; payback: number; measured: boolean; note: string; current: Candidate; hand: Candidate; alternatives: Candidate[]};
export type Option = {kind: Kind; label: string; minutes: string | null; cost: string | null; quality: number | null; switching: string | null; hours_saved: string | null; value: string | null; blocked: string | null};
export type Card = {step: Step; winner: Option; options: Option[]; alternative: Option | null; flip: {option: Kind; volume: number; against: Kind} | null; confidence: string; caveat: string; explanation: string[]};
export type Line = {row: number; date: string; descriptor: string; amount: string; currency: string};
export type Charge = {key: string; name: string; tool: string | null; match: string; currency: string; monthly: string; cadence: string; renewal: string | null; lines: Line[]};
export type Signal = {kind: string; title: string; detail: string; score: number | null; workflow: string | null; keys: string[];
  value: string | null; confidence: number; urgency: number; why: string};
export type Profile = {name: string; stage: string; team: number; revenue: string; budget: number | null; goal: string; interruptions: number};
export type Decision = {id: string; workflow: string; action: 'Adopt' | 'Pilot' | 'Defer' | 'Reject'; option: Kind; reason: string | null; until: string | null; at: string};
export type Pilot = {baseline_minutes:number; trial_minutes:number; baseline_quality:number; trial_quality:number; note:string};
export type Outcome = {decision_id:string; checkpoint:number; monthly_minutes:number; monthly_cost:string; note:string};
export type View = {sample: boolean; profile: Profile; audit: {as_of: string; line_count: number; totals: Record<string, string>; charges: Charge[]; findings: {kind: string; title: string; detail: string; keys: string[]}[]}; cards: Card[]; market: Signal[]; brief: Signal[]; interrupts: Signal[]; gut: Record<string, Kind>; gut_matches: number; decisions: Decision[]; preferences: Decision[]; pilots: Record<string,Pilot>; outcomes: Outcome[]; suppressed: string[]; calendar: Record<string, number>};
export type Fact = {tool: string; field: string; value: string; url: string; quote: string; retrieved: string; stale: boolean};
export type Catalogue = {tools: {id: string; name: string; job: string; url: string}[]; facts: Fact[]};
export type Bin = {count: number; confidence: number; accuracy: number};
export type Calibration = {model: string; provider: string; calls: number; questions: number; dev: number; holdout: number;
  accuracy: number; abstention_rate: number; ece_before: number; ece_after: number; before: Bin[]; after: Bin[]};
export type Evidence = {generated: string; tests: string; evals: {id: string; result: string; scope: string}[]; calibration: Calibration | null};

export async function api<T>(path: string, method = 'GET', body?: unknown, headers: Record<string,string> = {}): Promise<T> {
  const isFile = body instanceof Blob;
  const response = await fetch('/api/' + path, {
    method,
    headers: body && !isFile ? {'Content-Type': 'application/json', ...headers} : headers,
    body: isFile ? body : body === undefined ? undefined : JSON.stringify(body)
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null) as {detail?: unknown} | null;
    throw new Error(typeof error?.detail === 'string' ? error.detail : `Request failed (${response.status}).`);
  }
  return (response.status === 204 ? null : await response.json()) as T;
}

export function money(value: string | number, currency = 'USD') {
  return new Intl.NumberFormat('en-US', {style: 'currency', currency, maximumFractionDigits: 2}).format(Number(value));
}

export function compare(card: Card, hourly: number, volume: number, quality: number) {
  const base = card.step.current;
  const options = card.options.map((option) => {
    if (option.minutes === null) return option;
    const candidate = option.kind === 'Keep' ? base : option.kind === 'By hand' ? card.step.hand :
      card.step.alternatives.find((item) => item.kind === option.kind);
    const hours = (Number(base.minutes) - Number(option.minutes)) * volume / 60;
    const value = hours * hourly - (Number(option.cost) - Number(base.cost)) - Number(option.switching) / card.step.payback;
    const blocked = candidate?.blocked || (option.quality === null ? 'Quality needs your review.' :
      option.quality < quality ? 'Below the selected quality bar.' : null);
    return {...option, blocked, value: String(value), hours_saved: String(hours)};
  });
  const eligible = options.filter((o) => !o.blocked && o.value !== null).sort((a, b) => Number(b.value) - Number(a.value));
  return {options, winner: eligible[0] ?? options[0], alternative: eligible[1]};
}

export function shortDate(iso: string) {
  return new Intl.DateTimeFormat('en-GB', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'}).format(new Date(iso + 'T00:00:00Z'));
}

export function formula(card: Card, option: Option, hourly: number) {
  if (option.value === null) return 'No estimate to compare.';
  return `${Number(option.hours_saved).toFixed(2)} h saved × ${money(hourly)}/h − (${money(option.cost ?? 0)} − ${money(card.step.current.cost)}) new spend − ${money(option.switching ?? 0)} switching ÷ ${card.step.payback} months`;
}

/** Net monthly value of each eligible option at every volume, for the break-even chart. */
export function curves(card: Card, hourly: number, quality: number, maxVolume: number) {
  const series = new Map<Kind, {volume: number; value: number}[]>();
  for (let volume = 0; volume <= maxVolume; volume++) {
    for (const option of compare(card, hourly, volume, quality).options) {
      if (option.blocked || option.value === null) continue;
      const points = series.get(option.kind) ?? [];
      points.push({volume, value: Number(option.value)});
      series.set(option.kind, points);
    }
  }
  return series;
}

export type ReplayOutcome = 'stopped' | 'changed price' | 'kept' | 'unrelated';
export type ReplayResult = {participant: string; cutoff: string; through: string; statement_rows: number; hits: number;
  false_alarms: number; misses: number; hit_rate: number | null; unconfirmed: number; missed: string[];
  flags: {kind: string; title: string; detail: string; keys: string[]; result: 'hit' | 'false alarm'}[];
  observed: {key: string; name: string; outcome: ReplayOutcome; inferred: ReplayOutcome; confirmed: boolean; last_charge: string;
    before: string; after: string | null; note: string}[]};
