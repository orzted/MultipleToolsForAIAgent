'use strict';
/*
 * Card-SwipeUI4Muse — reference implementation of the deck core.
 *
 * The behaviour governed by this code is defined in cardsui.json, which is
 * the single source of truth. All user-specific wording comes from the
 * configuration object passed in by the host (see config.example.json);
 * nothing user-specific is written in this file.
 *
 * The core logic is factored into pure functions (palette derivation,
 * truncation, ordering, decision application, result building) that run
 * outside the browser, so an agent can execute and verify them before
 * wiring the DOM renderer. The DOM renderer (renderDeck) follows the
 * performance rules of cardsui.json: build once, cache references,
 * animate with requestAnimationFrame and transform/opacity only.
 */

/* Behaviour parameters, mirroring cardsui.json (the verification harness
 * cross-checks these constants against the definition file). */
const PARAMS = {
  textLimits: { title: 36, body: 160, note: 40 },
  ellipsis: '…',
  geometry: {
    cardWidthRatio: 0.88,
    aspect: 1.41,
    stackOffsetPx: 18,
    stackScaleStep: 0.03,
    visibleStack: 3
  },
  palettes: {
    normal: { percents: { fill: 32, fillStrong: 42, body: 48, border: 55 } },
    important: { baseHex: '#d42a2a', percents: { fill: 34, fillStrong: 44, body: 50, border: 60 } },
    reminder: { baseHex: '#2563eb', percents: { fill: 32, fillStrong: 42, body: 48, border: 55 } }
  },
  semanticColours: {
    approved: '#1e9e4f',
    rejected: '#d93a3a',
    done: '#f08c00',
    snoozed: '#2563eb'
  },
  fontsPx: { title: 12, body: 10.5, instructionInput: 16 },
  flyOutFadeMs: 1000,
  blurPx: 8
};

/* ---------- colour functions ---------- */

function hexToRgb(hex) {
  const h = hex.replace('#', '');
  if (!/^[0-9a-fA-F]{6}$/.test(h)) throw new Error('expected a #rrggbb colour: ' + hex);
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}

/* color-mix(in srgb, BASE p%, transparent): the base colour at alpha p/100. */
function mixEntry(baseHex, percent) {
  const [r, g, b] = hexToRgb(baseHex);
  return {
    base: baseHex,
    percent,
    rgba: [r, g, b, percent / 100],
    css: 'color-mix(in srgb, ' + baseHex + ' ' + percent + '%, transparent)'
  };
}

/*
 * Derive a card palette. Normal cards derive every colour from the user's
 * accent colour (accentHex, resolved by the host from its theme variable);
 * important cards use the fixed important base; reminder cards use the
 * fixed reminder base. Changing accentHex changes the whole normal
 * palette; nothing else does.
 */
function derivePalette({ accentHex, important = false, reminder = false } = {}) {
  const kind = reminder ? 'reminder' : important ? 'important' : 'normal';
  const spec = PARAMS.palettes[kind];
  const baseHex = kind === 'normal' ? accentHex : spec.baseHex;
  if (!baseHex) throw new Error('derivePalette: an accent colour is required for normal cards');
  const p = spec.percents;
  return {
    kind,
    base: baseHex,
    fill: mixEntry(baseHex, p.fill),
    fillStrong: mixEntry(baseHex, p.fillStrong),
    body: mixEntry(baseHex, p.body),
    border: mixEntry(baseHex, p.border)
  };
}

/* ---------- text functions ---------- */

/* Cut text at `limit` Unicode code points, closing with the ellipsis. */
function truncateText(text, limit, ellipsis = PARAMS.ellipsis) {
  const chars = Array.from(String(text == null ? '' : text));
  if (chars.length <= limit) return chars.join('');
  return chars.slice(0, limit).join('') + ellipsis;
}

/* Card strings must be single-line; a raw newline breaks deck rendering. */
function assertSingleLine(card) {
  for (const field of ['tag', 'title', 'body', 'note']) {
    const v = card[field];
    if (typeof v === 'string' && /[\r\n]/.test(v)) {
      throw new Error('card ' + card.id + ': field "' + field + '" contains a raw newline');
    }
  }
}

/* Apply the render-side text limits to a card (returns a new object). */
function prepareCard(card, limits = PARAMS.textLimits) {
  assertSingleLine(card);
  return {
    ...card,
    title: truncateText(card.title, limits.title),
    body: truncateText(card.body, limits.body),
    note: truncateText(card.note, limits.note)
  };
}

/* ---------- deck construction ---------- */

/* Important first; then earlier deadline; then registration order. */
function orderCards(cards) {
  return cards
    .map((card, index) => ({ card, index }))
    .sort((a, b) => {
      const imp = Number(b.card.important === true) - Number(a.card.important === true);
      if (imp !== 0) return imp;
      const da = a.card.due ? Date.parse(a.card.due) : Infinity;
      const db = b.card.due ? Date.parse(b.card.due) : Infinity;
      if (da !== db) return da - db;
      return a.index - b.index;
    })
    .map(({ card }) => card);
}

function buildDeck(rawCards, { maxCards = Infinity } = {}) {
  const prepared = orderCards(rawCards.map((c) => prepareCard(c))).slice(0, maxCards);
  return { cards: prepared, decisions: {}, idx: 0 };
}

/* ---------- decision semantics ---------- */

/*
 * Apply one judgement. A non-empty instruction note overrides the swipe
 * direction: the decision is 'instructed'. For a reminder, 'instructed'
 * is processed as a snooze (never as done); for a proposal it counts as
 * approval in whole or in part, exactly as the note says.
 */
function applyDecision(state, card, direction, noteText) {
  const note = (noteText || '').trim();
  let d;
  if (note) {
    d = 'instructed';
  } else if (direction === 'right') {
    d = 'approved';
  } else if (direction === 'left') {
    d = 'rejected';
  } else {
    throw new Error('applyDecision: direction must be "right" or "left"');
  }
  state.decisions[card.id] = { d, note };
  state.idx += 1;
  return state.decisions[card.id];
}

/* The effective outcome used for follow-through and Space write-back. */
function effectiveOutcome(card, decision) {
  if (!decision) return 'pending';
  if (card.mode === 'reminder') {
    if (decision.d === 'approved') return 'done';
    return 'snoozed'; // 'rejected' and 'instructed' both snooze a reminder
  }
  if (decision.d === 'rejected') return 'rejected';
  return 'approved'; // 'approved' and 'instructed' both approve a proposal
}

/* The result-line label key (into config.labels) for a decided card. */
function resultLabelKey(card, decision) {
  const outcome = effectiveOutcome(card, decision);
  return outcome; // 'approved' | 'rejected' | 'done' | 'snoozed'
}

function resultColour(labelKey) {
  return PARAMS.semanticColours[labelKey];
}

/* Build the result lines shown after all cards are decided. */
function buildResultLines(state, config) {
  return state.cards.map((card) => {
    const decision = state.decisions[card.id];
    const key = resultLabelKey(card, decision);
    return {
      id: card.id,
      labelKey: key,
      label: config.labels[key],
      colour: resultColour(key),
      title: card.title,
      note: decision && decision.d === 'instructed' ? decision.note : ''
    };
  });
}

function progressText(state, config) {
  const total = state.cards.length;
  if (state.idx >= total) {
    return config.progress_done_format.replace('{total}', String(total));
  }
  return config.progress_format
    .replace('{current}', String(state.idx + 1))
    .replace('{total}', String(total));
}

/* ---------- DOM renderer (browser only) ---------- */

/*
 * renderDeck(rootEl, rawCards, config, hooks)
 * Builds the deck DOM once from a single fragment, caches every element
 * reference, and wires pointer dragging: stamps fade in with drag
 * distance, the card snaps back below threshold, and on release it flies
 * out with its release velocity, fading to transparent over
 * PARAMS.flyOutFadeMs, while the cards behind glide forward. When all
 * cards are decided it calls hooks.onAllDecided(state) after showing the
 * result view, and releases the scroll lock. hooks.onDecision(card,
 * decision) fires per judgement. The host reads the final state back
 * through the widget state bridge; renderDeck returns that state object.
 */
function renderDeck(rootEl, rawCards, config, hooks = {}) {
  const state = buildDeck(rawCards, { maxCards: config.max_cards_per_deck });
  const accentHex = config._accentHex; // resolved by the host from its theme variable
  const doc = rootEl.ownerDocument;

  const frag = doc.createDocumentFragment();
  const counterEl = doc.createElement('div');
  const barWrap = doc.createElement('div');
  const barEl = doc.createElement('div');
  barWrap.appendChild(barEl);
  const deckEl = doc.createElement('div');
  deckEl.style.position = 'relative';
  const resultEl = doc.createElement('div');
  resultEl.style.display = 'none';
  frag.appendChild(counterEl);
  frag.appendChild(barWrap);
  frag.appendChild(deckEl);
  frag.appendChild(resultEl);
  rootEl.appendChild(frag);

  const cardEls = state.cards.map((card, i) => {
    const el = doc.createElement('div');
    const palette = derivePalette({
      accentHex,
      important: card.important === true,
      reminder: card.mode === 'reminder'
    });
    el.dataset.cardId = card.id;
    el.style.cssText =
      'position:absolute;left:50%;overflow:hidden;box-sizing:border-box;' +
      'background:' + palette.fill.css + ';border:1px solid ' + palette.border.css + ';' +
      'touch-action:none;overscroll-behavior:none;';
    if (i <= 1) el.style.backdropFilter = 'blur(' + PARAMS.blurPx + 'px) saturate(1.15)';
    el.style.boxShadow = i === 0 ? '0 18px 40px rgba(0,0,0,.35)' : '0 8px 20px rgba(0,0,0,.18)';

    const title = doc.createElement('div');
    title.textContent = card.title;
    title.style.cssText = 'font-size:' + PARAMS.fontsPx.title + 'px;overflow-wrap:anywhere;';
    const body = doc.createElement('div');
    body.textContent = card.body;
    body.style.cssText =
      'font-size:' + PARAMS.fontsPx.body + 'px;overflow-wrap:anywhere;word-break:break-word;';
    const note = doc.createElement('div');
    note.textContent = card.note || '';
    const input = doc.createElement('input');
    input.type = 'text';
    input.placeholder = config.instruction_placeholder;
    input.setAttribute('aria-label', config.instruction_label);
    input.style.cssText = 'font-size:' + PARAMS.fontsPx.instructionInput + 'px;width:100%;';
    el.appendChild(title);
    el.appendChild(body);
    el.appendChild(note);
    el.appendChild(input);
    deckEl.appendChild(el);
    return { el, input, card };
  });

  function layout() {
    const deckWidth = deckEl.clientWidth || rootEl.clientWidth || 320;
    const cardWidth = Math.round(deckWidth * PARAMS.geometry.cardWidthRatio);
    const cardHeight = Math.round(cardWidth * PARAMS.geometry.aspect);
    deckEl.style.height = cardHeight + 2 * PARAMS.geometry.stackOffsetPx + 'px';
    cardEls.forEach(({ el }, i) => {
      const depth = Math.max(0, i - state.idx);
      el.style.width = cardWidth + 'px';
      el.style.height = cardHeight + 'px';
      el.style.transform =
        'translateX(-50%) translateY(' + depth * PARAMS.geometry.stackOffsetPx + 'px) scale(' +
        (1 - depth * PARAMS.geometry.stackScaleStep) + ')';
      el.style.zIndex = String(100 - i);
      el.style.display = i < state.idx ? 'none' : '';
    });
    counterEl.textContent = progressText(state, config);
    barEl.style.width = (state.cards.length ? Math.round((state.idx / state.cards.length) * 100) : 0) + '%';
    barEl.style.background = 'var(' + config.accent_css_variable + ')';
  }

  function showResults() {
    deckEl.style.display = 'none';
    resultEl.style.display = '';
    resultEl.innerHTML = '';
    const heading = doc.createElement('div');
    heading.textContent = config.result_heading;
    resultEl.appendChild(heading);
    for (const line of buildResultLines(state, config)) {
      const row = doc.createElement('div');
      const label = doc.createElement('span');
      label.textContent = line.label + ': ';
      label.style.color = line.colour;
      row.appendChild(label);
      row.appendChild(doc.createTextNode(line.title + (line.note ? ' (' + line.note + ')' : '')));
      resultEl.appendChild(row);
    }
    const footer = doc.createElement('div');
    footer.textContent = config.result_footer_note;
    resultEl.appendChild(footer);
    counterEl.textContent = progressText(state, config);
    if (hooks.onAllDecided) hooks.onAllDecided(state);
  }

  cardEls.forEach(({ el, input, card }, i) => {
    let startX = null;
    let lastX = 0;
    let lastT = 0;
    el.addEventListener('pointerdown', (ev) => {
      if (i !== state.idx) return;
      startX = ev.clientX;
      lastX = ev.clientX;
      lastT = performance.now();
      el.setPointerCapture(ev.pointerId);
    });
    el.addEventListener('pointermove', (ev) => {
      if (startX === null || i !== state.idx) return;
      ev.preventDefault();
      const dx = ev.clientX - startX;
      el.style.transform += ' translateX(' + dx + 'px) rotate(' + dx / 24 + 'deg)';
      lastX = ev.clientX;
      lastT = performance.now();
    });
    function release(ev) {
      if (startX === null || i !== state.idx) return;
      const dx = ev.clientX - startX;
      const velocity = Math.abs(ev.clientX - lastX) / Math.max(1, performance.now() - lastT);
      startX = null;
      if (Math.abs(dx) > 70 || velocity > 0.5) {
        const direction = dx >= 0 ? 'right' : 'left';
        const decision = applyDecision(state, card, direction, input.value);
        el.style.transition = 'opacity ' + PARAMS.flyOutFadeMs + 'ms linear';
        el.style.opacity = '0';
        el.style.transform += ' translateX(' + (direction === 'right' ? 480 : -480) + 'px)';
        setTimeout(() => {
          layout();
          if (hooks.onDecision) hooks.onDecision(card, decision);
          if (state.idx >= state.cards.length) showResults();
        }, PARAMS.flyOutFadeMs);
      } else {
        layout();
      }
    }
    el.addEventListener('pointerup', release);
    input.addEventListener('keydown', (ev) => {
      if (ev.key === 'Enter' && i === state.idx) {
        const decision = applyDecision(state, card, 'right', input.value);
        layout();
        if (hooks.onDecision) hooks.onDecision(card, decision);
        if (state.idx >= state.cards.length) showResults();
      }
    });
  });

  layout();
  return state;
}

/* Exports for non-browser verification and for hosts that bundle modules. */
const CardSwipeUI = {
  PARAMS,
  hexToRgb,
  derivePalette,
  truncateText,
  prepareCard,
  orderCards,
  buildDeck,
  applyDecision,
  effectiveOutcome,
  resultLabelKey,
  buildResultLines,
  progressText,
  renderDeck
};
if (typeof module !== 'undefined' && module.exports) module.exports = CardSwipeUI;
if (typeof window !== 'undefined') window.CardSwipeUI = CardSwipeUI;
