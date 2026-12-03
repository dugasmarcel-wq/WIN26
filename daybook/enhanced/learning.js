'use strict';

let learningSubject = 'four-spiritual';
const learningPrefix = 'module-data-learning-';
let openLearningId = '';

$('#learning').onclick = () => { openLearningId = ''; go('learning'); };

function learningPage() {
  const modules = api('learningModules', {subject: learningSubject});
  const active = modules.find(module => module.id === openLearningId);
  screen.innerHTML = '<h1>Learning</h1><div class="learning-tabs" aria-label="Subjects">' +
    areaIds.map(id => '<button data-subject="' + id + '" data-color-key="' + id + '" aria-pressed="' +
      (learningSubject === id) + '">' + esc(focusNames[id]) + '</button>').join('') + '</div>' +
    '<div class="section"><h2>' + esc(focusNames[learningSubject]) + '</h2><button id="importModule">Import module</button></div>' +
    (active ? learningModuleContent(active) : modules.map((module, index) =>
      '<button class="item card" data-learning-module="' + index + '">' + esc(module.title) + '</button>').join('') ||
      '<p class="meta">No modules yet.</p>') +
    '<button id="learningPlan">' + (learningSubject === gymArea ? 'Workout plan' :
      learningSubject === 'four-spiritual' ? 'Reading plans' : 'Study plan') + '</button>';
  screen.querySelectorAll('[data-subject]').forEach(button => {
    button.onclick = () => { learningSubject = button.dataset.subject; openLearningId = ''; render(); };
  });
  screen.querySelectorAll('[data-learning-module]').forEach(button => {
    button.onclick = () => { openLearningId = modules[Number(button.dataset.learningModule)].id; render(); };
  });
  $('#learningPlan').onclick = () => showModule(learningSubject);
  $('#importModule').onclick = importLearningModule;
  if (!active) return;
  $('#backToModules').onclick = () => { openLearningId = ''; render(); };
  screen.querySelectorAll('[data-linked-note]').forEach(button => {
    const id = active.notes[Number(button.dataset.linkedNote)];
    button.onclick = () => {
      if (!api('note', {id})) { msg('This note is unavailable.'); return; }
      openNote(id);
    };
  });
  screen.querySelectorAll('[data-deck]').forEach(button => {
    button.onclick = () => practiceDeck(active.decks[Number(button.dataset.deck)], button.dataset.practice);
  });
}

function learningModuleContent(module) {
  return '<button id="backToModules">‹ Modules</button><h2>' + esc(module.title) + '</h2>' +
    module.lessons.map(lesson => '<details class="card learning-lesson"><summary>' +
      esc(lesson.title) + '</summary><p>' + esc(lesson.text) + '</p></details>').join('') +
    module.notes.map((id, index) => {
      const note = state.notes.find(note => note.id === id);
      return note ? '<button class="item card" data-linked-note="' + index + '">' + esc(note.title) + '</button>' : '';
    }).join('') +
    module.decks.map((deck, index) => '<section class="card"><h3>' + esc(deck.title) + '</h3><p class="meta">' +
      deck.cards.length + ' cards</p><div class="toolbar">' + ['Flashcards', 'Matching'].map(mode =>
        '<button data-deck="' + index + '" data-practice="' + mode + '">' + mode + '</button>').join('') + '</div></section>').join('');
}

function parseLearningModule(raw) {
  if (raw.length > 250000) throw new Error('Module exceeds the 250,000-character limit.');
  let input;
  try { input = JSON.parse(raw); } catch (error) { throw new Error('Paste valid JSON.'); }
  if (input?.version !== 1 || !areaIds.includes(input.subject)) {
    throw new Error('Use module version 1 and a valid subject.');
  }
  function value(text, limit) {
    if (typeof text !== 'string' || !text.trim() || text.length > limit) throw new Error('Check the module’s text fields.');
    return text.trim();
  }
  function list(items, limit) {
    if (!Array.isArray(items) || items.length > limit) throw new Error('Check the module’s lists.');
    return items;
  }
  const lessons = list(input.lessons ?? [], 100).map(item => ({title: value(item?.title, 200), text: value(item?.text, 20000)}));
  const notes = list(input.notes ?? [], 100).map(id => value(id, 128));
  const decks = list(input.decks ?? [], 40).map(deck => {
    const cards = list(deck?.cards, 500).map(card => ({front: value(card?.front, 500), back: value(card?.back, 1000)}));
    if (!cards.length) throw new Error('Every deck needs at least one card.');
    return {title: value(deck.title, 200), cards};
  });
  if (!lessons.length && !decks.length && !notes.length) throw new Error('Add a lesson, note link, or deck.');
  return {version: 1, subject: input.subject, title: value(input.title, 200), lessons, notes, decks};
}

function importLearningModule() {
  const example = {version: 1, subject: learningSubject, title: 'Module title',
    lessons: [{title: 'Lesson title', text: 'Lesson or exercise text'}],
    decks: [{title: 'Deck title', cards: [{front: 'Prompt', back: 'Answer'}]}], notes: []};
  modal('Import module', '<label for="moduleJson">Paste module JSON</label><textarea id="moduleJson" required rows="8"></textarea>' +
    '<details><summary>Module format</summary><pre>' + esc(JSON.stringify(example, null, 2)) + '</pre></details>', 'Preview', () => {
    let module;
    try { module = parseLearningModule($('#moduleJson').value); }
    catch (error) { msg(error.message); return false; }
    dialog.close();
    modal('Preview module', '<p>' + esc(focusNames[module.subject]) + '</p>' +
      '<h3>' + esc(module.title) + '</h3>' +
      module.lessons.map(lesson => '<details class="card learning-lesson"><summary>' + esc(lesson.title) +
        '</summary><p>' + esc(lesson.text) + '</p></details>').join('') +
      module.decks.map(deck => '<p>' + esc(deck.title) + ' · ' + deck.cards.length + ' cards</p>').join('') +
      '<p class="meta">' + module.lessons.length + ' lessons · ' + module.decks.length + ' decks · ' +
      module.notes.length + ' linked notes</p>', 'Import', () => {
        const id = learningPrefix + module.subject + '-' + api('uuid');
        api('save', {id, folder: 'daily', title: module.title, body: JSON.stringify(module)});
        learningSubject = module.subject;
        openLearningId = id;
        render();
      });
    return false;
  });
}

function practiceDeck(deck, mode) {
  if (mode === 'Flashcards') {
    let position = 0;
    let revealed = false;
    modal(deck.title, '<div id="practiceBody"></div>', 'Done', () => true);
    function paint() {
      const card = deck.cards[position];
      $('#practiceBody').innerHTML = '<p class="meta">' + (position + 1) + ' / ' + deck.cards.length +
        '</p><p class="practice-card">' + esc(card.front) + '</p>' +
        (revealed ? '<p class="practice-answer">' + esc(card.back) + '</p>' : '') +
        '<div class="toolbar"><button type="button" id="prevCard" ' + (position === 0 ? 'disabled' : '') +
        '>Previous</button><button type="button" id="revealCard">' + (revealed ? 'Hide answer' : 'Reveal answer') +
        '</button><button type="button" id="nextCard" ' + (position + 1 === deck.cards.length ? 'disabled' : '') +
        '>Next</button></div>';
      $('#revealCard').onclick = () => { revealed = !revealed; paint(); };
      $('#prevCard').onclick = () => { position--; revealed = false; paint(); };
      $('#nextCard').onclick = () => { position++; revealed = false; paint(); };
    }
    paint();
    return;
  }
  const cards = shuffled(deck.cards);
  let offset = 0;
  modal(deck.title + ' · Matching', '<div id="practiceBody"></div>', 'Done', () => true);
  function round() {
    const batch = cards.slice(offset, offset + 6);
    let selected = null;
    const matched = new Set();
    const answers = shuffled(batch.map((card, index) => ({text: card.back, index})));
    const cell = (side, index, text) => '<button type="button" class="card" data-' + side + '="' + index + '">' + esc(text) + '</button>';
    $('#practiceBody').innerHTML = '<p id="matchStatus" role="status">Choose a prompt, then its answer.</p>' +
      '<div class="match-grid"><div>' + batch.map((card, index) => cell('prompt', index, card.front)).join('') +
      '</div><div>' + answers.map(answer => cell('answer', answer.index, answer.text)).join('') +
      '</div></div><button id="nextMatch" type="button" hidden>Next round</button>';
    dialog.querySelectorAll('[data-prompt]').forEach(button => {
      button.onclick = () => {
        selected?.removeAttribute('aria-pressed');
        selected = button;
        selected.setAttribute('aria-pressed', 'true');
      };
    });
    dialog.querySelectorAll('[data-answer]').forEach(button => {
      button.onclick = () => {
        if (!selected) return;
        const promptIndex = Number(selected.dataset.prompt);
        const answerIndex = Number(button.dataset.answer);
        if (batch[promptIndex].back !== batch[answerIndex].back) { $('#matchStatus').textContent = 'Try again.'; return; }
        matched.add(promptIndex);
        selected.disabled = button.disabled = true;
        selected.removeAttribute('aria-pressed');
        selected = null;
        $('#matchStatus').textContent = (offset + matched.size) + ' / ' + cards.length + ' matched';
        if (matched.size === batch.length && offset + batch.length < cards.length) $('#nextMatch').hidden = false;
      };
    });
    $('#nextMatch').onclick = () => { offset += batch.length; round(); };
  }
  round();
}

function shuffled(values) {
  const copy = [...values];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}
