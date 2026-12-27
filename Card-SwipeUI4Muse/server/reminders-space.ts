/*
 * Card-SwipeUI4Muse — reminders Space: reference implementation.
 *
 * Spec-faithful reference code for the reminders Space defined in
 * cardsui.json (spaces_contract.reminders_space). Written against a
 * generic host store interface; not a copy of any live Space's source.
 * All behaviour is factored into functions. No user-specific values
 * appear in this file.
 *
 * Reminder semantics (cardsui.json): a right swipe completes the
 * reminder ('done'); a left swipe snoozes it ('snoozed') and it returns
 * in the next morning's deck; a reminder submitted WITH an instruction
 * note is treated as snoozed, never as done, and is rescheduled
 * according to the instruction.
 */

export interface ReminderCard {
  id: string;
  mode: 'reminder';
  tag: string;
  title: string;
  body: string;
  note: string;
  important: boolean;
  link?: string;
  due?: string; // ISO 8601 date the reminder is due
}

export type ReminderState = 'pending' | 'done' | 'snoozed';

export interface ReminderRecord extends ReminderCard {
  state: ReminderState;
  registered_at: string; // ISO 8601
  last_note: string; // latest instruction note, if any
}

export interface ReminderStore {
  load(): { reminders: ReminderRecord[] };
  save(state: { reminders: ReminderRecord[] }): void;
}

function nowIso(): string {
  return new Date().toISOString();
}

function assertCard(card: ReminderCard): void {
  if (!card.id) throw new Error('reminder card requires an id');
  for (const field of ['tag', 'title', 'body', 'note'] as const) {
    if (/[\r\n]/.test(card[field] ?? '')) {
      throw new Error(`card ${card.id}: field "${field}" must be single-line`);
    }
  }
}

/** Register a reminder card. */
export function addReminder(store: ReminderStore, card: ReminderCard): ReminderRecord {
  const state = store.load();
  assertCard(card);
  const existing = state.reminders.find((r) => r.id === card.id);
  if (existing) return existing; // never register twice
  const record: ReminderRecord = {
    ...card,
    mode: 'reminder',
    state: 'pending',
    registered_at: nowIso(),
    last_note: ''
  };
  state.reminders.push(record);
  store.save(state);
  return record;
}

/**
 * Write back one reminder's chat decision.
 * - 'done' completes it (only valid with no instruction note).
 * - 'snoozed' keeps it pending for the next morning's deck.
 * - 'instructed' (a note was supplied) is a snooze processed according
 *   to the note; pass `rescheduleDue` when the note moves the due date.
 */
export function decideReminder(
  store: ReminderStore,
  id: string,
  d: 'done' | 'snoozed' | 'instructed',
  note = '',
  rescheduleDue?: string
): ReminderRecord {
  const state = store.load();
  const record = state.reminders.find((r) => r.id === id);
  if (!record) throw new Error('unknown reminder id: ' + id);
  if (d === 'done') {
    if (note.trim()) throw new Error('a reminder with an instruction note is snoozed, never done');
    record.state = 'done';
  } else {
    record.state = 'snoozed';
    if (note) record.last_note = note;
    if (rescheduleDue) record.due = rescheduleDue;
  }
  store.save(state);
  return record;
}

/** Remove a processed reminder. Snoozed reminders are never removed. */
export function deleteReminder(store: ReminderStore, id: string): boolean {
  const state = store.load();
  const record = state.reminders.find((r) => r.id === id);
  if (!record || record.state === 'snoozed') return false;
  state.reminders = state.reminders.filter((r) => r.id !== id);
  store.save(state);
  return true;
}

/** Read the whole board: every reminder with its state and due date. */
export function getBoard(store: ReminderStore): ReminderRecord[] {
  return store.load().reminders;
}

/** Change a reminder's fields (e.g. its due date). */
export function updateReminder(
  store: ReminderStore,
  id: string,
  patch: Partial<ReminderCard>
): ReminderRecord {
  const state = store.load();
  const record = state.reminders.find((r) => r.id === id);
  if (!record) throw new Error('unknown reminder id: ' + id);
  Object.assign(record, patch);
  store.save(state);
  return record;
}

/** Reminders to show in a deck for the given day (pending or snoozed, due on or before it). */
export function dueForDay(store: ReminderStore, dayIso: string): ReminderRecord[] {
  return store
    .load()
    .reminders.filter((r) => r.state !== 'done' && (!r.due || r.due <= dayIso));
}
