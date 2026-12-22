const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const state = { page: "home", data: null, authMode: "login", journal: null, problems: [], justCompletedQuests: new Set() };
const api = async (url, options = {}) => {
  const response = await fetch(url, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Something went wrong. Please try again.");
  return data;
};
let toastTimer;
function toast(message, error = false) {
  const el = $("#toast");
  clearTimeout(toastTimer);
  el.replaceChildren(document.createTextNode(message));
  el.className = `toast${error ? " error" : ""}`;
  el.setAttribute("role", error ? "alert" : "status");
  el.classList.add("visible");
  toastTimer = setTimeout(() => el.classList.remove("visible"), 3200);
}
const celebrationQueue = [];
let pendingRewardToast = null;
const badgeMessages = {
  "first-bloom": "Every great coder starts somewhere. This is your beginning! 💚",
  "five-strong": "Five thoughtful wins—look how far your practice has carried you! 🌼",
  tenacity: "Your steady effort is becoming something remarkable. Keep going! 🌿",
  "week-of-growth": "A whole week of showing up. Your consistency is blooming! 🔥",
  "well-rounded": "Curiosity looks good on you. Keep exploring new branches! 🪴",
};
function showXpReward(result, difficulty, title) {
  const el = $("#toast");
  clearTimeout(toastTimer);
  el.replaceChildren();
  el.className = "toast reward-toast visible";
  el.setAttribute("role", "status");
  const copy = document.createElement("div");
  copy.className = "reward-copy";
  const heading = document.createElement("strong");
  heading.textContent = "✨ You're growing!";
  const saved = document.createElement("span");
  saved.textContent = `Problem saved · You just solved ${difficulty}: ${title}`;
  const points = document.createElement("b");
  points.className = "reward-points";
  points.textContent = `+${result.xp_earned} XP`;
  const encouragement = document.createElement("span");
  encouragement.textContent = "Every problem makes you stronger. Keep blooming! 🌱";
  copy.append(heading, saved, points, encouragement);
  if (result.bonus_xp > 0) {
    const bonus = document.createElement("span");
    bonus.className = "reward-bonus";
    const completed = (result.quests_completed || []).map(key => ({
      solve: "Solve a problem",
      revise: "Revisit an old friend",
      document: "Capture a lesson",
    })[key]).filter(Boolean);
    bonus.textContent = `+${result.bonus_xp} bonus quest XP${completed.length ? ` · ${completed.join(", ")} complete` : ""}`;
    copy.append(bonus);
  }
  const total = document.createElement("span");
  total.className = "reward-total";
  total.textContent = `${result.dashboard.user.xp} XP total`;
  copy.append(total);
  const dismiss = document.createElement("button");
  dismiss.className = "reward-dismiss";
  dismiss.type = "button";
  dismiss.setAttribute("aria-label", "Dismiss XP reward");
  dismiss.textContent = "×";
  dismiss.addEventListener("click", hideToast);
  el.append(copy, dismiss);
  toastTimer = setTimeout(hideToast, 6500);
}
function hideToast() {
  clearTimeout(toastTimer);
  $("#toast").classList.remove("visible");
}
function queueActionCelebrations(result, rewardToast) {
  const events = (result.newly_unlocked_badges || []).map(badge => ({
    type: "badge",
    priority: 100,
    badge,
  }));
  if (result.level_up) {
    events.push({ type: "level", priority: 90, level: result.level_up });
  }
  events.sort((left, right) => right.priority - left.priority);
  celebrationQueue.push(...events);
  pendingRewardToast = rewardToast;
  showNextCelebration();
}
function showNextCelebration() {
  const dialog = $("#celebration-dialog");
  if (dialog.open) return;
  const next = celebrationQueue.shift();
  if (!next) {
    if (pendingRewardToast) {
      const showReward = pendingRewardToast;
      pendingRewardToast = null;
      showReward();
    }
    return;
  }
  if (next.type === "badge") {
    const badge = next.badge;
    $("#celebration-body").innerHTML = `<div class="celebration-panel badge-celebration"><p class="eyebrow">A NEW LEAF TO CELEBRATE</p><h2 id="celebration-title">🏆 New achievement unlocked!</h2><img class="celebration-badge" src="${escapeHtml(badge.image_url)}" alt="${escapeHtml(badge.title)} badge illustration"><h3>${escapeHtml(badge.title)}</h3><p>${escapeHtml(badge.description)}</p><p class="unlock-reason"><strong>Why it bloomed:</strong> ${escapeHtml(badge.unlock_reason)}</p><p class="celebration-message">${escapeHtml(badgeMessages[badge.key] || "A lovely milestone in your coding garden! 💚")}</p></div>`;
  } else {
    $("#celebration-body").innerHTML = `<div class="celebration-panel level-celebration"><p class="eyebrow">YOUR GARDEN JUST GREW</p><h2 id="celebration-title">🎉 Level up!</h2><div class="level-plant" aria-hidden="true">🌷</div><p>You grew from <strong>Level ${next.level.previous_level}</strong> to <strong>Level ${next.level.new_level}</strong>!</p><div class="celebration-progress" aria-label="Level-up celebration"><span></span></div><p class="celebration-message">Your coding journey is blooming. Keep showing up! 🌱</p></div>`;
  }
  dialog.showModal();
}
function plantForLevel(level) {
  if (level <= 1) return ["🌰", "A tiny seed, full of possibility", "Seedling"];
  if (level <= 2) return ["🌱", "Your first little sprout", "Sprout"];
  if (level <= 3) return ["🌿", "A brave little baby plant", "Baby plant"];
  if (level <= 5) return ["🪴", "Growing stronger every day", "Growing plant"];
  if (level <= 8) return ["🌷", "Look at you, in full bloom", "Flowering plant"];
  return ["🌳", "A whole garden of progress", "Blooming tree"];
}
function newlyCompletedQuests(previous, next) {
  const alreadyDone = new Set((previous?.quests || []).filter(quest => quest.done).map(quest => quest.key));
  return (next?.quests || []).filter(quest => quest.done && !alreadyDone.has(quest.key)).map(quest => quest.key);
}
function showAuth() {
  $("#app-shell").hidden = true;
  $("#auth-view").hidden = false;
  setAuthMode("login");
}
function setAuthMode(mode) {
  state.authMode = mode;
  const signup = mode === "register";
  $("#name-wrap").hidden = !signup;
  $("#name-wrap input").required = signup;
  $("#auth-title").innerHTML = signup ? "Let's grow<br><em>something good.</em>" : "Small steps.<br><em>Big blooms.</em>";
  $("#auth-submit").innerHTML = signup ? "Start my garden <span>→</span>" : "Come on in <span>→</span>";
  $("#auth-switch-text").textContent = signup ? "Already growing here?" : "New to CodeBloom?";
  $("#auth-switch").textContent = signup ? "Sign in" : "Create an account";
  $('input[name="password"]', $("#auth-form")).autocomplete = signup ? "new-password" : "current-password";
}
function updateProfile(data) {
  $("#profile-name").textContent = data.user.name;
  $("#avatar").textContent = data.user.name.slice(0, 1).toUpperCase();
  $("#level-label").textContent = `Level ${data.user.level} · ${plantForLevel(data.user.level)[2]}`;
  $("#xp-total").textContent = `${data.user.xp} XP total`;
  const hour = new Date().getHours();
  const hello = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
  $("#greeting").innerHTML = `${hello}, ${escapeHtml(data.user.name)} <span>${hour < 18 ? "☀️" : "🌙"}</span>`;
  $("#date-label").textContent = new Date(`${data.today}T12:00:00`).toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" }).toUpperCase();
}
function renderDashboard(data, completedQuests = []) {
  state.data = data;
  state.justCompletedQuests = new Set(completedQuests);
  $("#auth-view").hidden = true;
  $("#app-shell").hidden = false;
  updateProfile(data);
  if (state.page === "home") renderHome(data);
  else renderPage().catch(error => toast(error.message, true));
}
function escapeHtml(value = "") {
  return String(value).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
}
function renderHome(data) {
  const [plant, caption] = plantForLevel(data.user.level);
  const percentage = Math.round((data.user.in_level / data.user.next_level_xp) * 100);
  const banner = data.comeback
    ? `<div class="welcome-banner comeback"><div><strong>Welcome back to your garden 🌿</strong><p>Every return is a fresh start. Your plant has been patiently here for you.</p></div><span class="banner-emoji">💛</span></div>`
    : "";
  const quests = data.quests.map(q => {
    const revisable = q.key === "revise" && data.revisable.length ? data.revisable[0] : null;
    const animated = state.justCompletedQuests.has(q.key) ? " just-completed" : "";
    const action = revisable && !q.done
      ? `<button class="quest-action" data-action="revise" data-problem="${revisable.id}" title="Mark ${escapeHtml(revisable.title)} from ${escapeHtml(revisable.solved_on)} as revised">Mark revised</button>`
      : `<span class="quest-xp">${q.done ? "Done" : q.reward_claimed ? "Reward earned" : `+${q.xp} XP`}</span>`;
    return `<div class="quest ${q.done ? "done" : ""}${animated}"><span class="quest-check">${q.done ? "✓" : "·"}</span><div><strong>${escapeHtml(q.title)}</strong><small>${escapeHtml(q.detail)}</small></div>${action}</div>`;
  }).join("");
  const heat = renderActivityCalendar(data.heatmap);
  const recent = data.recent.length ? `<div class="problem-list">${data.recent.map(problemRow).join("")}</div>` : `<div class="empty-state"><div class="empty-icon">🪴</div><h3>Your garden is ready</h3><p>Log a problem to plant the first seed of your coding habit.</p><button class="button primary small" data-action="add-problem">Log your first problem</button></div>`;
  $("#page-content").innerHTML = `${banner}
    <section class="dashboard-grid">
      <article class="card plant-card"><div class="card-heading"><div><p class="eyebrow">YOUR LITTLE GARDEN</p><h2>Keep growing, ${escapeHtml(data.user.name.split(" ")[0])}.</h2><p>Every problem is a little sunshine.</p></div><span class="streak-pill">🔥 ${data.streak} day${data.streak === 1 ? "" : "s"}</span></div>
        <div class="plant-stage"><div class="plant-glow"></div><span class="plant-art" aria-label="${caption}">${plant}</span><div class="plant-ground"></div></div><div class="plant-caption">${caption}</div>
        <div class="xp-line"><span>Level ${data.user.level} progress</span><span>${data.user.in_level} / ${data.user.next_level_xp} XP</span></div><div class="progress-track" aria-label="${percentage}% to next level"><div class="progress-fill" style="width:${percentage}%"></div></div></article>
      <div class="stats-stack"><article class="card stat-card"><div class="stat-icon">🌼</div><div><strong>${data.stats.problems}</strong><small>problems solved</small></div></article><article class="card stat-card"><div class="stat-icon">⏳</div><div><strong>${data.stats.minutes}</strong><small>minutes invested</small></div></article><article class="card stat-card"><div class="stat-icon">🧩</div><div><strong>${data.stats.topics}</strong><small>topics explored</small></div></article></div>
    </section>
    <section><div class="section-row"><div><p class="eyebrow">TINY STEPS, EXTRA SPARKLE</p><h2>Today's little quests</h2></div></div><div class="card quest-card">${quests}</div></section>
    <section class="card heatmap-card"><div class="card-heading"><div><p class="eyebrow">YOUR CONSISTENCY, AT A GLANCE</p><h2>A garden of days</h2></div></div>${heat}</section>
    <section><div class="section-row"><div><p class="eyebrow">LITTLE WINS ADD UP</p><h2>Recently planted</h2></div><button class="text-button" data-nav="problems">View all →</button></div>${recent}</section>`;
  state.justCompletedQuests.clear();
}
function renderActivityCalendar(activity) {
  const weeks = activity.weeks.map(week => `<div class="heatmap-week">${week.map(day => {
    if (!day.date) return `<span class="activity-cell outside-period" aria-hidden="true"></span>`;
    const level = day.count === 0 ? 0 : day.count === 1 ? 1 : day.count <= 3 ? 2 : day.count <= 5 ? 3 : 4;
    const description = `${day.date}: ${day.count} ${day.count === 1 ? "problem" : "problems"} solved`;
    return `<span class="activity-cell" data-level="${level}" title="${description}" aria-label="${description}"></span>`;
  }).join("")}</div>`).join("");
  const months = activity.months.map(month => `<span class="heatmap-month" style="grid-column:${month.week_index + 1}">${escapeHtml(month.label)}</span>`).join("");
  const weekdayLabels = ["", "Mon", "", "Wed", "", "Fri", ""].map(label => `<span>${label}</span>`).join("");
  return `<div class="heatmap-summary"><strong>${activity.total_problems}</strong> problems in the last 12 months</div>
    <div class="heatmap-scroll" tabindex="0" role="region" aria-label="Coding activity for the last 12 months. Scroll horizontally to view all weeks.">
      <div class="activity-calendar"><div class="heatmap-months" aria-hidden="true">${months}</div><div class="heatmap-weekdays" aria-hidden="true">${weekdayLabels}</div><div class="heatmap-grid">${weeks}</div></div>
    </div>
    <div class="heatmap-footer"><span class="heatmap-legend-label">Less</span><div class="heat-legend" aria-label="Activity intensity from no problems to six or more problems"><span class="activity-cell" data-level="0"></span><span class="activity-cell" data-level="1"></span><span class="activity-cell" data-level="2"></span><span class="activity-cell" data-level="3"></span><span class="activity-cell" data-level="4"></span></div><span class="heatmap-legend-label">More</span></div>`;
}
function problemRow(p, editable = false) {
  const url = /^https?:\/\/\S+$/i.test(p.url || "") ? p.url : "";
  const title = url
    ? `<a class="problem-title" href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(p.title)}</a>`
    : escapeHtml(p.title);
  const actions = editable
    ? `<div class="problem-actions"><button class="problem-action edit-action" type="button" data-action="edit-problem" data-problem="${p.id}" aria-label="Edit ${escapeHtml(p.title)}"><span aria-hidden="true">✎</span> Edit</button><button class="problem-action delete-action" type="button" data-action="delete-problem" data-problem="${p.id}" aria-label="Delete ${escapeHtml(p.title)}"><span aria-hidden="true">×</span> Delete</button></div>`
    : "";
  return `<article class="problem-row"><div class="problem-main"><strong>${title} <span class="difficulty ${escapeHtml(p.difficulty)}">${escapeHtml(p.difficulty)}</span></strong><div class="problem-meta">${escapeHtml(p.platform)} · ${escapeHtml(p.topic)} · ${escapeHtml(p.solved_on)}</div></div><span class="problem-xp">+${p.xp} XP</span>${actions}</article>`;
}
async function renderPage() {
  if (!state.data) return;
  const root = $("#page-content");
  if (state.page === "home") return renderHome(state.data);
  if (state.page === "problems") {
    root.innerHTML = `<div class="section-row"><div><p class="eyebrow">YOUR SOLUTION LIBRARY</p><h2>Problem garden</h2></div><button class="button primary small" data-action="add-problem">+ Log a problem</button></div><div class="toolbar"><input class="search-input" id="problem-search" placeholder="Search title, topic or platform…" aria-label="Search problems"><select id="difficulty-filter" aria-label="Filter by difficulty"><option value="">All difficulties</option><option>Easy</option><option>Medium</option><option>Hard</option></select></div><div id="problem-results" class="problem-list"><div class="loading">Finding your little wins…</div></div>`;
    $("#problem-search").addEventListener("input", () => loadProblems().catch(error => toast(error.message, true)));
    $("#difficulty-filter").addEventListener("change", () => loadProblems().catch(error => toast(error.message, true)));
    await loadProblems();
  } else if (state.page === "journal") {
    const data = await api("/api/journal");
    state.journal = data;
    renderJournal(data);
  } else if (state.page === "insights") {
    const info = await api("/api/insights");
    const max = Math.max(1, ...info.difficulty.map(row => row.count));
    const weekCounts = new Map(info.weekly.map(day => [day.solved_on, day.count]));
    const week = Array.from({ length: 7 }, (_, index) => {
      const day = new Date(`${state.data.today}T12:00:00`);
      day.setDate(day.getDate() - 6 + index);
      const key = `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, "0")}-${String(day.getDate()).padStart(2, "0")}`;
      return { label: day.toLocaleDateString(undefined, { weekday: "short" }), count: weekCounts.get(key) || 0 };
    });
    const weekMax = Math.max(1, ...week.map(day => day.count));
    const weekBars = week.map(day => `<div class="week-day"><strong>${day.count}</strong><div class="progress-track"><div class="progress-fill" style="width:${Math.round(day.count / weekMax * 100)}%"></div></div><small>${escapeHtml(day.label)}</small></div>`).join("");
    root.innerHTML = `<div class="section-row"><div><p class="eyebrow">NOTICE HOW FAR YOU'VE COME</p><h2>Your growth</h2></div></div><div class="insights-grid"><article class="card"><p class="eyebrow">PROBLEMS SOLVED</p><div class="insight-number">${info.totals.problems}</div><small>A collection of small wins</small></article><article class="card"><p class="eyebrow">TIME INVESTED</p><div class="insight-number">${info.totals.minutes}<small> min</small></div><small>Every minute moved you forward</small></article><article class="card"><p class="eyebrow">TOPICS EXPLORED</p><div class="insight-number">${info.totals.topics}</div><small>Branches in your garden</small></article></div>
      <div class="section-row"><div><p class="eyebrow">SMALL STEPS, ALL WEEK</p><h2>Your last 7 days</h2></div></div><article class="card week-grid">${weekBars}</article>
      <div class="section-row"><div><p class="eyebrow">A LITTLE BIT OF EVERYTHING</p><h2>Difficulty mix</h2></div></div><article class="card"><div class="bar-list">${["Easy","Medium","Hard"].map(level => { const count = info.difficulty.find(row => row.difficulty === level)?.count || 0; return `<div class="bar-row"><span>${level}</span><div class="progress-track"><div class="progress-fill" style="width:${Math.round(count / max * 100)}%"></div></div><strong>${count}</strong></div>`; }).join("")}</div></article>
      <div class="section-row"><div><p class="eyebrow">MILESTONES TO CELEBRATE</p><h2>Little badges, big pride</h2></div></div><article class="card badge-grid">${state.data.achievements.map(b => `<div class="badge ${b.unlocked ? "unlocked" : ""}" title="${escapeHtml(b.description)}"><span>${b.icon}</span><strong>${escapeHtml(b.title)}</strong><small>${escapeHtml(b.description)}</small></div>`).join("")}</article>`;
  }
}
function renderJournal(data) {
  const history = data.entries.length
    ? `<div class="journal-history">${data.entries.map(entry => {
        const label = new Date(`${entry.entry_date}T12:00:00`).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
        return `<article class="journal-entry"><time datetime="${escapeHtml(entry.entry_date)}">${escapeHtml(label)}</time><p>${escapeHtml(entry.reflection)}</p><p class="journal-goal"><strong>Tomorrow's goal</strong><br>${escapeHtml(entry.goal)}</p></article>`;
      }).join("")}</div>`
    : `<div class="empty-state journal-empty"><div class="empty-icon">📔</div><h3>A page ready for you</h3><p>Your reflections and tomorrow's goals will be kept here.</p></div>`;
  $("#page-content").innerHTML = `<div class="section-row"><div><p class="eyebrow">A MOMENT TO NOTICE YOUR GROWTH</p><h2>Daily journal</h2></div></div><div class="journal-layout"><article class="card"><form id="journal-form" novalidate><label>What went well or what did you learn in coding today?<textarea name="reflection" rows="6" maxlength="3000" placeholder="Even showing up counts. What new insight would you like to remember?" required></textarea></label><label>One thing you'd like to work on tomorrow<textarea name="goal" rows="3" maxlength="500" placeholder="A gentle intention for tomorrow…" required></textarea></label><button class="button primary" type="submit">Save today's reflection <span>→</span></button></form></article><aside class="card"><p class="eyebrow">YOUR RECENT NOTES</p><h3>Looking back</h3>${history}</aside></div>`;
  $("#journal-form").addEventListener("submit", saveJournal);
  $$("#journal-form textarea").forEach(field => field.addEventListener("input", () => field.removeAttribute("aria-invalid")));
}
async function loadProblems() {
  const params = new URLSearchParams({ q: $("#problem-search").value, difficulty: $("#difficulty-filter").value });
  const result = await api(`/api/problems?${params}`);
  state.problems = result.problems;
  renderProblemResults();
}
function renderProblemResults() {
  const search = $("#problem-search").value.trim().toLocaleLowerCase();
  const difficulty = $("#difficulty-filter").value;
  const matches = state.problems.filter(problem => {
    const text = `${problem.title} ${problem.topic} ${problem.platform}`.toLocaleLowerCase();
    return (!search || text.includes(search)) && (!difficulty || problem.difficulty === difficulty);
  });
  $("#problem-results").innerHTML = matches.length
    ? matches.map(problem => problemRow(problem, true)).join("")
    : `<div class="empty-state"><div class="empty-icon">🔎</div><h3>Nothing in this patch yet</h3><p>Try a different search, or log your next problem.</p></div>`;
}
function problemPayloadFromForm(formElement) {
  const titleField = formElement.elements.title;
  const difficultyField = formElement.elements.difficulty;
  const topicField = formElement.elements.topic;
  const minutesField = formElement.elements.time_minutes;
  const urlField = formElement.elements.url;
  const missingField = [titleField, difficultyField, topicField].find(field => !field.value.trim());
  if (missingField) {
    toast("Add a title, difficulty, and topic before saving.", true);
    missingField.focus();
    return null;
  }
  const minutes = Number(minutesField.value || 0);
  if (!Number.isInteger(minutes) || minutes < 0 || minutes > 1440) {
    toast("Time taken must be a whole number between 0 and 1440 minutes.", true);
    minutesField.focus();
    return null;
  }
  if (urlField.value && !urlField.validity.valid) {
    toast("Enter a valid http:// or https:// problem link.", true);
    urlField.focus();
    return null;
  }
  const payload = Object.fromEntries(new FormData(formElement).entries());
  payload.time_minutes = minutes;
  return payload;
}
let editingProblemId = null;
let problemEditing = false;
let deletingProblemId = null;
let problemDeleting = false;
function openEditProblem(problemId) {
  const problem = state.problems.find(item => String(item.id) === String(problemId));
  if (!problem) {
    toast("That problem is no longer in your garden. Refresh the list and try again.", true);
    return;
  }
  const form = $("#edit-problem-form");
  const platformField = form.elements.platform;
  if (![...platformField.options].some(option => option.value === problem.platform)) {
    const option = document.createElement("option");
    option.value = problem.platform;
    option.textContent = problem.platform;
    platformField.add(option);
  }
  for (const field of ["title", "url", "platform", "difficulty", "topic", "time_minutes", "approach", "summary"]) {
    form.elements[field].value = problem[field] ?? "";
  }
  editingProblemId = problem.id;
  $("#edit-problem-dialog").showModal();
}
function openDeleteProblem(problemId) {
  const problem = state.problems.find(item => String(item.id) === String(problemId));
  if (!problem) {
    toast("That problem is no longer in your garden. Refresh the list and try again.", true);
    return;
  }
  deletingProblemId = problem.id;
  $("#delete-problem-name").textContent = problem.title;
  $("#delete-problem-dialog").showModal();
}
let journalSaving = false;
async function saveJournal(event) {
  event.preventDefault();
  if (journalSaving) return;
  const formElement = event.currentTarget;
  const reflection = formElement.elements.reflection.value.trim();
  const goal = formElement.elements.goal.value.trim();
  if (!reflection) formElement.elements.reflection.setAttribute("aria-invalid", "true");
  else formElement.elements.reflection.removeAttribute("aria-invalid");
  if (!goal) formElement.elements.goal.setAttribute("aria-invalid", "true");
  else formElement.elements.goal.removeAttribute("aria-invalid");
  if (!reflection || !goal) {
    toast("Add both a reflection and a goal before saving.", true);
    (reflection ? formElement.elements.goal : formElement.elements.reflection).focus();
    return;
  }
  const submitButton = formElement.querySelector('button[type="submit"]');
  journalSaving = true;
  submitButton.disabled = true;
  try {
    const result = await api("/api/journal", {
      method: "POST",
      body: JSON.stringify({ reflection, goal }),
    });
    const justCompleted = newlyCompletedQuests(state.data, result.dashboard);
    const entries = (state.journal?.entries || []).filter(
      entry => entry.entry_date !== result.entry.entry_date
    );
    state.journal = {
      today: result.entry.entry_date,
      entries: [result.entry, ...entries].slice(0, 30),
    };
    state.data = result.dashboard;
    state.justCompletedQuests = new Set(justCompleted);
    updateProfile(result.dashboard);
    renderJournal(state.journal);
    $("#journal-form").elements.reflection.value = "";
    $("#journal-form").elements.goal.value = "";
    $("#journal-form").elements.reflection.removeAttribute("aria-invalid");
    $("#journal-form").elements.goal.removeAttribute("aria-invalid");
    if (result.xp_earned > 0) queueActionCelebrations(result, () => toast("Your thoughts have found a home! 🌱"));
    else toast("Your thoughts have found a home! 🌱");
  } catch (error) {
    toast(error.message, true);
  } finally {
    journalSaving = false;
    submitButton.disabled = false;
  }
}
function go(page) {
  state.page = page;
  $$("[data-nav]").forEach(button => button.classList.toggle("active", button.dataset.nav === page));
  renderPage().catch(error => toast(error.message, true));
}
$("#auth-switch").addEventListener("click", () => setAuthMode(state.authMode === "login" ? "register" : "login"));
$("#auth-form").addEventListener("submit", async event => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const payload = Object.fromEntries(form.entries());
  payload.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  try {
    const data = await api(state.authMode === "register" ? "/api/register" : "/api/login", { method: "POST", body: JSON.stringify(payload) });
    state.page = "home";
    renderDashboard(data);
    toast(state.authMode === "register" ? "Your garden is ready to grow 🌱" : "Welcome back to your garden 🌿");
  } catch (error) { toast(error.message, true); }
});
$("#demo-login").addEventListener("click", async () => {
  try {
    const data = await api("/api/login", { method: "POST", body: JSON.stringify({ email: "demo@codebloom.local", password: "bloom123" }) });
    renderDashboard(data);
    toast("Welcome to the demo garden 🌼");
  } catch (error) { toast(`${error.message} Run the demo seed command first.`, true); }
});
$("#logout").addEventListener("click", async () => {
  try { await api("/api/logout", { method: "POST" }); state.data = null; showAuth(); }
  catch (error) { toast(error.message, true); }
});
document.addEventListener("click", async event => {
  const nav = event.target.closest("[data-nav]");
  if (nav) { event.preventDefault(); go(nav.dataset.nav); }
  const add = event.target.closest('[data-action="add-problem"]');
  if (add && !$("#celebration-dialog").open) $("#problem-dialog").showModal();
  const edit = event.target.closest('[data-action="edit-problem"]');
  if (edit) openEditProblem(edit.dataset.problem);
  const remove = event.target.closest('[data-action="delete-problem"]');
  if (remove) openDeleteProblem(remove.dataset.problem);
  const revise = event.target.closest('[data-action="revise"]');
  if (revise) {
    revise.disabled = true;
    try {
      const result = await api("/api/quests/revise", { method: "POST", body: JSON.stringify({ problem_id: revise.dataset.problem }) });
      const justCompleted = newlyCompletedQuests(state.data, result.dashboard);
      renderDashboard(result.dashboard, justCompleted);
      const message = result.xp_earned
        ? `A lovely revisit! +${result.xp_earned} XP 🌿`
        : "Your old friend is revisited! Today's quest reward was already earned. 🌿";
      queueActionCelebrations(result, () => toast(message));
    } catch (error) { toast(error.message, true); }
    finally { revise.disabled = false; }
  }
  const close = event.target.closest("[data-close]");
  if (close) $(`#${close.dataset.close}`).close();
});
$("#celebration-close").addEventListener("click", () => $("#celebration-dialog").close());
$("#celebration-dialog").addEventListener("close", showNextCelebration);
$("#celebration-dialog").addEventListener("click", event => {
  if (event.target === $("#celebration-dialog")) $("#celebration-dialog").close();
});
$("#edit-problem-form").setAttribute("novalidate", "");
$("#edit-problem-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (problemEditing || editingProblemId === null) return;
  const formElement = event.currentTarget;
  const payload = problemPayloadFromForm(formElement);
  if (!payload) return;
  const submitButton = formElement.querySelector('button[type="submit"]');
  const originalLabel = submitButton.textContent;
  problemEditing = true;
  submitButton.disabled = true;
  submitButton.textContent = "Saving…";
  try {
    const result = await api(`/api/problems/${editingProblemId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    state.data = result.dashboard;
    updateProfile(result.dashboard);
    state.problems = state.problems.map(problem => problem.id === result.problem.id ? result.problem : problem);
    renderProblemResults();
    $("#edit-problem-dialog").close();
    editingProblemId = null;
    toast("Problem updated. No extra XP was awarded. 🌿");
  } catch (error) {
    toast(error.message, true);
  } finally {
    problemEditing = false;
    submitButton.disabled = false;
    submitButton.textContent = originalLabel;
  }
});
$("#confirm-delete-problem").addEventListener("click", async event => {
  if (problemDeleting || deletingProblemId === null) return;
  const button = event.currentTarget;
  const originalLabel = button.textContent;
  problemDeleting = true;
  button.disabled = true;
  button.textContent = "Removing…";
  try {
    const result = await api(`/api/problems/${deletingProblemId}`, { method: "DELETE" });
    state.data = result.dashboard;
    updateProfile(result.dashboard);
    state.problems = state.problems.filter(problem => problem.id !== result.problem_id);
    renderProblemResults();
    $("#delete-problem-dialog").close();
    deletingProblemId = null;
    toast("Problem removed. Your XP and garden stats are updated. 🌱");
  } catch (error) {
    toast(error.message, true);
  } finally {
    problemDeleting = false;
    button.disabled = false;
    button.textContent = originalLabel;
  }
});
$("#problem-form select[name=difficulty]").addEventListener("change", event => {
  $("#xp-preview").textContent = `${({ Easy: 10, Medium: 25, Hard: 40 })[event.target.value] || 10} XP`;
});
let problemSubmitting = false;
$("#problem-form").setAttribute("novalidate", "");
$("#problem-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (problemSubmitting) return;
  const formElement = event.currentTarget;
  const payload = problemPayloadFromForm(formElement);
  if (!payload) return;
  const submitButton = formElement.querySelector('button[type="submit"]');
  problemSubmitting = true;
  submitButton.disabled = true;
  try {
    const result = await api("/api/problems", { method: "POST", body: JSON.stringify(payload) });
    const justCompleted = newlyCompletedQuests(state.data, result.dashboard);
    $("#problem-dialog").close();
    formElement.reset();
    $("#xp-preview").textContent = "10 XP";
    renderDashboard(result.dashboard, justCompleted);
    queueActionCelebrations(result, () => showXpReward(result, result.difficulty, result.title));
  } catch (error) {
    toast(error.message, true);
  } finally {
    problemSubmitting = false;
    submitButton.disabled = false;
  }
});
$("#problem-dialog").addEventListener("click", event => { if (event.target === $("#problem-dialog")) $("#problem-dialog").close(); });
async function init() {
  try {
    const data = await api("/api/me");
    if (data.authenticated) renderDashboard(data);
    else showAuth();
  } catch (error) {
    showAuth();
    toast(error.message, true);
  }
}
init();
