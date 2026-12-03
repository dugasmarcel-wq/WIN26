'use strict';

const gymArea = 'four-physical';
const gymTargetPrefix = 'module-data-gym-target-';
const weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

function saveGymDays(mask) {
  api('save', {
    id: gymTargetPrefix + state.today,
    folder: 'daily',
    title: 'Scheduled gym days',
    body: String(mask)
  });
}

function workoutScheduled(session) {
  return Boolean(session?.title || session?.start || session?.items?.length);
}

function initializeGymTarget() {
  if (api('targetConfig', {day: state.today}).gymMask >= 0) return;
  const week = getPlan(gymArea).week;
  saveGymDays(week.reduce((mask, session, day) => workoutScheduled(session) ? mask | (1 << day) : mask, 0));
  const {goals} = api('state');
  state.goals = goals;
}

function syncWorkoutDay(day, session) {
  const {gymMask} = api('targetConfig', {day: state.today});
  const bit = 1 << day;
  saveGymDays(workoutScheduled(session) ? gymMask | bit : gymMask & ~bit);
}

function editMethodTarget(goal) {
  const config = api('targetConfig', {day: state.today});
  const isGym = goal.id === gymArea;
  const target = config[goal.id];
  const fields = isGym
    ? '<fieldset class="gym-days"><legend>Workout days · 60 minutes each</legend>' +
      weekdays.map((day, i) => '<label><input type="checkbox" value="' + i + '" data-gym-day ' +
        ((config.gymMask & (1 << i)) ? 'checked' : '') + '> ' + day + '</label>').join('') + '</fieldset>'
    : '<label for="weekdayTarget">Weekday minutes</label><input id="weekdayTarget" type="number" min="0" max="1440" required value="' +
      target.weekday + '"><label for="weekendTarget">Weekend minutes</label><input id="weekendTarget" type="number" min="0" max="1440" required value="' +
      target.weekend + '">';
  modal('Edit ' + focusNames[goal.id], '<label for="aim">Activity</label><input id="aim" required maxlength="200" value="' +
    esc(goal.name) + '">' + fields, 'Save changes', () => {
    api('goalEdit', {id: goal.id, name: $('#aim').value});
    if (isGym) {
      let mask = 0;
      dialog.querySelectorAll('[data-gym-day]:checked').forEach(input => { mask |= 1 << Number(input.value); });
      if (mask !== config.gymMask) saveGymDays(mask);
    } else {
      const weekday = Number($('#weekdayTarget').value);
      const weekend = Number($('#weekendTarget').value);
      if (weekday !== target.weekday || weekend !== target.weekend) {
        api('targetEdit', {kind: 'schedule', day: state.today, values: {[goal.id]: {weekday, weekend}}});
      }
    }
    render();
  });
}

function completionPoints(record) {
  let earned = 0;
  let possible = 0;
  for (const habit of record.habits) {
    possible++;
    if (habit.done) earned++;
  }
  for (const entry of Object.values(record.areas)) {
    if (!entry.timed || entry.target <= 0) continue;
    possible++;
    earned += Math.min(1, (entry.seconds || 0) / entry.target);
  }
  return {earned, possible};
}

function completionPercent(records) {
  let earned = 0;
  let possible = 0;
  for (const record of records) {
    const points = completionPoints(record);
    earned += points.earned;
    possible += points.possible;
  }
  return possible ? Math.round(100 * earned / possible) + '%' : '—';
}

let dashboardTimer;
function renderCompletionSummary() {
  clearInterval(dashboardTimer);
  const month = state.today.slice(0, 7) + '-01';
  const week = mondayOf(state.today);
  const history = Object.entries(historicalMonth(month < week ? month : week, moduleOffset(state.today, 1)));
  const since = start => history.filter(([day]) => day >= start).map(([, record]) => record);
  $('.daily-pad').insertAdjacentHTML('afterend', '<p class="meta completion-summary"><b>Weekly ' +
    completionPercent(since(week)) + '</b><b>Monthly ' + completionPercent(since(month)) +
    '</b><span>Habits and Method of 4</span></p>');

  const stopwatch = state.timer;
  if (!stopwatch?.goal) return;
  $('.four-grid').insertAdjacentHTML('afterend', '<div class="active-stopwatch"><span id="activeElapsed"></span>' +
    '<button id="activeTimerAction">' + (stopwatch.paused ? 'Resume' : 'Pause') + '</button>' +
    '<button id="activeTimerFinish">Finish</button></div>');
  const observed = Date.now();
  function updateElapsed() {
    const label = $('#activeElapsed');
    if (!label) {
      clearInterval(dashboardTimer);
      return;
    }
    const elapsed = Math.floor((stopwatch.elapsedMillis + (stopwatch.paused ? 0 : Date.now() - observed)) / 1000);
    const minutes = String(Math.floor(elapsed / 60) % 60).padStart(2, '0');
    const seconds = String(elapsed % 60).padStart(2, '0');
    label.textContent = focusNames[stopwatch.goal] + ' · ' + Math.floor(elapsed / 3600) + ':' + minutes + ':' + seconds;
  }
  updateElapsed();
  if (!stopwatch.paused) dashboardTimer = setInterval(updateElapsed, 1000);
  $('#activeTimerAction').onclick = () => {
    api(stopwatch.paused ? 'methodResume' : 'methodPause', {id: stopwatch.goal});
    render();
  };
  $('#activeTimerFinish').onclick = () => {
    api('methodStop', {id: stopwatch.goal});
    render();
  };
}

let calendarMode = 'completion';
function renderCalendarMode(day, history) {
  $('.calendar-heading').insertAdjacentHTML('afterend',
    '<div class="notebook-tabs calendar-modes"><button data-mode="completion">Completion</button>' +
    '<button data-mode="notes">Notes &amp; reminders</button></div>');
  screen.querySelectorAll('[data-mode]').forEach(button => {
    button.setAttribute('aria-pressed', button.dataset.mode === calendarMode);
    button.onclick = () => { calendarMode = button.dataset.mode; render(); };
  });
  $('.account-calendar').classList.toggle('notes-calendar', calendarMode === 'notes');
  screen.querySelectorAll('[data-date]').forEach(cell => {
    const record = history[cell.dataset.date];
    if (calendarMode === 'notes') {
      cell.classList.remove('full', 'partial', 'missed', 'pending');
      cell.setAttribute('aria-label', pretty(cell.dataset.date, {dateStyle: 'full'}));
      return;
    }
    const score = completionPercent([record]);
    const effort = Object.values(record.areas).reduce((seconds, entry) => seconds + (entry.seconds || 0), 0);
    if (score !== '—') cell.insertAdjacentHTML('beforeend', '<b class="day-score">' + score + '</b>');
    if (effort) cell.insertAdjacentHTML('beforeend', '<small class="day-effort">' + esc(timeLabel(effort)) + '</small>');
  });
}

function applyCalendarMode(day, record, rows) {
  const agenda = $('#dayAgenda');
  const reports = [...agenda.querySelectorAll(':scope > .account-report')];
  const [method, habits, reminders, journal] = reports;
  const notesMode = calendarMode === 'notes';
  for (const report of [method, habits]) report.hidden = notesMode;
  for (const report of [reminders, journal]) report.hidden = !notesMode;
  agenda.querySelectorAll(':scope > details.account-report').forEach(report => { report.hidden = !notesMode; });
  $('#addReminder').hidden = !notesMode;
  const activities = reports.find(report => report.querySelector('h3')?.textContent === 'Activities & achievements');
  if (activities) activities.hidden = notesMode;
  if (notesMode || day > state.today) return;
  const score = completionPercent([record]);
  if (score !== '—') method.insertAdjacentHTML('beforebegin', '<p class="meta"><b>Completion ' + score + '</b></p>');
  method.querySelectorAll('.account-detail').forEach((card, i) => {
    const category = rows.find(row => row.id === areaIds[i]);
    if (category?.timed && category.target > 0 && category.seconds > category.target) {
      card.insertAdjacentHTML('beforeend', '<small>Overtime ' + esc(timeLabel(category.seconds - category.target)) + '</small>');
    }
  });
}
