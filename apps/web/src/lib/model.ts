export const kinds = ['Keep', 'By hand', 'Cheaper', 'Better', 'Consolidate'] as const;
export type Kind = typeof kinds[number];
export type Candidate = {kind: Kind; label: string; minutes: string; cost: string; switching: string; quality: number | null; blocked?: string | null};
export type Step = {id: string; title: string; job: string; owner: string; audience: string; volume: number; hourly: string; quality: number; payback: number; measured: boolean; note: string; current: Candidate; hand: Candidate; alternatives: Candidate[]};
export type Option = {kind: Kind; label: string; minutes: string | null; cost: string | null; quality: number | null; switching: string | null; hours_saved: string | null; value: string | null; blocked: string | null};
export type Card = {step: Step; winner: Option; options: Option[]; alternative: Option | null; flip: {option: Kind; volume: number; against: Kind} | null; confidence: string; caveat: string; explanation: string[]};
export type Line = {row: number; date: string; descriptor: string; amount: string; currency: string};
export type Charge = {key: string; name: string; tool: string | null; match: string; currency: string; monthly: string; cadence: string; renewal: string | null; lines: Line[]};
export type Signal = {title: string; detail: string; score: number | null; workflow: string | null};
export type Profile = {name: string; stage: string; team: number; revenue: string; budget: number | null; goal: string; interruptions: number};
export type Decision = {id: string; workflow: string; action: 'Adopt' | 'Pilot' | 'Defer' | 'Reject'; option: Kind; reason: string | null; until: string | null; at: string};
export type Pilot = {baseline_minutes:number; trial_minutes:number; baseline_quality:number; trial_quality:number; note:string};
export type Outcome = {decision_id:string; checkpoint:number; monthly_minutes:number; monthly_cost:string; note:string};
export type View = {sample: boolean; profile: Profile; audit: {as_of: string; line_count: number; totals: Record<string, string>; charges: Charge[]; findings: {kind: string; title: string; detail: string; keys: string[]}[]}; cards: Card[]; market: Signal[]; brief: Signal[]; interrupts: Signal[]; gut: Record<string, Kind>; gut_matches: number; decisions: Decision[]; preferences: Decision[]; pilots: Record<string,Pilot>; outcomes: Outcome[]; suppressed: string[]; calendar: Record<string, number>};
export type Catalogue = {tools: {id: string; name: string; job: string; url: string}[]; facts: {tool: string; field: string; value: string; url: string; quote: string; retrieved: string; stale: boolean}[]};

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
