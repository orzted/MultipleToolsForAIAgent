/*
 * Card-SwipeUI4Muse — proposals Space: reference implementation.
 *
 * Spec-faithful reference code for the proposals Space defined in
 * cardsui.json (spaces_contract.proposals_space). It is written against a
 * generic host store interface so it can be adapted to any Space runtime;
 * it is not a copy of any live Space's source. All behaviour is factored
 * into functions. No user-specific values appear in this file.
 */

export interface ProposalCard {
  id: string;
  mode: 'proposal';
  tag: string;
  title: string;
  body: string;
  note: string;
  important: boolean;
  link?: string;
  due?: string; // ISO 8601
}

export type ProposalDecisionValue = 'approved' | 'rejected' | 'instructed';

export interface RecordedDecision {
  id: string;
  d: ProposalDecisionValue;
  note: string;
  decided_at: string; // ISO 8601
}

export interface ProposalRecord extends ProposalCard {
  state: 'pending' | 'decided';
  registered_at: string; // ISO 8601
}

/* The host provides these two functions over its own storage. */
export interface ProposalStore {
  load(): { proposals: ProposalRecord[]; decisions: RecordedDecision[] };
  save(state: { proposals: ProposalRecord[]; decisions: RecordedDecision[] }): void;
}

function nowIso(): string {
  return new Date().toISOString();
}

function assertCard(card: ProposalCard): void {
  if (!card.id) throw new Error('proposal card requires an id');
  for (const field of ['tag', 'title', 'body', 'note'] as const) {
    if (/[\r\n]/.test(card[field] ?? '')) {
      throw new Error(`card ${card.id}: field "${field}" must be single-line`);
    }
  }
}

/** Register one or more proposal cards before a deck is presented. */
export function addProposals(store: ProposalStore, cards: ProposalCard[]): ProposalRecord[] {
  const state = store.load();
  const added: ProposalRecord[] = [];
  for (const card of cards) {
    assertCard(card);
    if (state.proposals.some((p) => p.id === card.id)) continue; // never register twice
    const record: ProposalRecord = { ...card, mode: 'proposal', state: 'pending', registered_at: nowIso() };
    state.proposals.push(record);
    added.push(record);
  }
  store.save(state);
  return added;
}

/** Write back one card's chat decision. */
export function recordDecision(
  store: ProposalStore,
  id: string,
  d: ProposalDecisionValue,
  note = ''
): RecordedDecision {
  const state = store.load();
  const record = state.proposals.find((p) => p.id === id);
  if (!record) throw new Error('unknown proposal id: ' + id);
  const decision: RecordedDecision = { id, d, note, decided_at: nowIso() };
  state.decisions = state.decisions.filter((x) => x.id !== id).concat(decision);
  record.state = 'decided';
  store.save(state);
  return decision;
}

/** Read all recorded decisions, including past instruction notes. */
export function getDecisions(store: ProposalStore): RecordedDecision[] {
  return store.load().decisions;
}

/** List the registered proposals with their states. */
export function listProposals(store: ProposalStore): ProposalRecord[] {
  return store.load().proposals;
}

/** Remove a processed proposal (and its decision record, once read back). */
export function deleteProposal(store: ProposalStore, id: string): boolean {
  const state = store.load();
  const before = state.proposals.length;
  state.proposals = state.proposals.filter((p) => p.id !== id);
  state.decisions = state.decisions.filter((x) => x.id !== id);
  store.save(state);
  return state.proposals.length !== before;
}

/** Clear the recorded decisions after a read-back cycle completes. */
export function clearDecisions(store: ProposalStore): void {
  const state = store.load();
  state.decisions = [];
  store.save(state);
}
