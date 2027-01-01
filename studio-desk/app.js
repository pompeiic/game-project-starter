const $ = s => document.querySelector(s),
    page = $('#page'),
    modal = $('#modal'),
    search = $('#search')
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
} [c]))
const paths = ['M3 4h18v16H3z M9 4v16 M15 4v16', 'M5 21V3l14 3-14 6', 'M4 20V4h7v16zm7 0V4h9v16z', 'M5 3h10l4 4v14H5z M9 11h6m-6 4h6', 'M3 4h18v16H3z M3 17l6-6 4 4 3-3 5 5 M15 8h1', 'M3 20v-3a5 5 0 0110 0v3 M8 4a3 3 0 100 6 3 3 0 100-6 M16 6a3 3 0 010 6m0 2q5 0 5 6', 'M4 4h16v13H9l-5 4z M8 9h8m-8 4h5', 'M17 10a7 7 0 11-14 0 7 7 0 1114 0M15 15l6 6']
paths.push('M5 5h14v14H5z M8 9h8 M8 13h5', 'M8 3v18 M8 12q9 0 9-7 M15 5h4')
paths.push('M4 13l5 5L20 5 M4 5h4', 'M3 5h18v14H3z M12 5v14', 'M4 14v6h16v-6 M12 16V3L7 8 M12 3l5 5')
const icon = i => '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="' + paths[i] + '"/></svg>'
paths.push('M5 4h14v17H5z M9 3h6v4H9z M8 13l3 3 5-6')
// 14: bars for the playtest summary, 15: a gauge for performance.
paths.push('M5 20V11 M12 20V4 M19 20v-6', 'M4 17a8 8 0 0116 0 M12 17l4-5')
const tabs = ['Task board', 'Milestones', 'Game design', 'Documents', 'Screenshots', 'Agents', 'Specialists', 'Playtest notes', 'Change history', 'Automatic tests', 'Visual history', 'Releases', 'Reviews', 'Today', 'Playtest summary', 'Playtest notes', 'Sessions', 'Replays', 'Performance', 'Crashes', 'Library'],
    colors = ['#a3afbf', '#8fbaff', '#e9bf78', '#8bd7a7']
// Stored lanes stay Backlog / In progress / Review / Done (docs/production.md uses them). People see these names.
const laneNames = {
        'Backlog': 'To do',
        'In progress': 'Agent working',
        'Review': 'Your review',
        'Done': 'Done'
    },
    laneTips = {
        'Backlog': 'No agent is working on these. Open a task to start one.',
        'In progress': 'Agents are working on these, or waiting for your answer.',
        'Review': 'Waiting for your yes or no. Open a card to see the result.',
        'Done': 'You approved these.'
    }
let cfg, p, tab = 0,
    agents = [],
    agentStates = {},
    doneOpen = false,
    online = false,
    filter = '',
    owner = '',
    run = 0,
    visible = 36,
    timer, toastTimer, selectedDoc = '',
    agentEpoch = 0
const opts = (a, v) => a.map(x => '<option ' + (x === v ? 'selected' : '') + '>' + esc(x) + '</option>').join('')
const btn = (a, t, c = '', id = '') => '<button class="' + c + '" data-a="' + a + '" data-id="' + esc(id) + '">' + t + '</button>'
const head = (t, s = '', b = '') => '<div class="heading"><div><h1>' + esc(t) + '</h1><p>' + esc(s) + '</p></div>' + b + '</div>'
const api = (route, data) => fetch(route, data instanceof FormData ? {
    method: 'POST',
    body: data
} : data ? {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json'
    },
    body: JSON.stringify(data)
} : {}).then(async r => {
    let v = await r.json().catch(() => ({
        error: 'Request failed. Check the local app.'
    }));
    if (!r.ok || v.error) throw Error(v.error || 'Request failed');
    return v
})
const url = (end = '') => '/api/' + p.id + end
// Links inside agent messages: web links open outside, T3 links open the conversation, the rest is text.
function safeLinks(scope) {
    for (const link of scope.querySelectorAll('.reportBody a:not(.reportShot)')) {
        const href = link.getAttribute('href') || ''
        if (/^https:\/\//i.test(href)) {
            link.target = '_blank'
            link.rel = 'noopener noreferrer'
        } else if (href.startsWith('t3-thread://v2/')) {
            link.href = 'https://app.t3.codes/threads/' + href.slice(15)
            link.target = '_blank'
            link.rel = 'noopener noreferrer'
        } else link.replaceWith(document.createTextNode(link.textContent))
    }
}

function warn(message) {
    if (modal.open) {
        $('#err').textContent = message;
        return
    }
    $('#toast').textContent = message;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => $('#toast').textContent = '', 5000)
}
// A short message at the bottom of the window, optionally with one action such as Undo.
function toast(message, label = '', action = null) {
    const box = $('#toast')
    box.replaceChildren(message)
    if (label) {
        const b = document.createElement('button')
        b.textContent = label
        b.onclick = async () => {
            box.textContent = ''
            await action()
        }
        box.append(' ', b)
    }
    clearTimeout(toastTimer)
    toastTimer = setTimeout(() => box.textContent = '', label ? 10000 : 5000)
}
window.onunhandledrejection = e => warn(e.reason.message)
$('#glass').innerHTML = icon(7)

function pop(t, body, wide = false) {
    hideTip()
    modal.className = wide ? 'wide' : '';
    modal.innerHTML = '<div class="heading"><h2>' + esc(t) + '</h2>' + btn('close', '✕', 'plain') + '</div><p class="danger" id="err"></p>' + body;
    if (!modal.open) modal.showModal();
    modal.scrollTop = 0
}

// Tooltips: any element with data-tip. One floating label, kept inside the window and above dialogs.
const tip = document.createElement('div')
tip.id = 'tip'
tip.setAttribute('role', 'tooltip')
let tipFor = null,
    tipTimer = 0

function showTip(el) {
    if (!el.isConnected || !el.dataset.tip) return
    const host = el.closest('dialog[open]') || document.body
    if (tip.parentNode !== host) host.append(tip)
    tipFor = el
    tip.textContent = el.dataset.tip
    tip.className = 'show'
    const r = el.getBoundingClientRect(),
        w = tip.offsetWidth,
        h = tip.offsetHeight
    tip.style.left = Math.round(Math.min(Math.max(8, r.left + r.width / 2 - w / 2), innerWidth - w - 8)) + 'px'
    tip.style.top = Math.round(r.top - h - 8 < 8 ? r.bottom + 8 : r.top - h - 8) + 'px'
}

function hideTip() {
    clearTimeout(tipTimer)
    tipFor = null
    tip.className = ''
}
document.addEventListener('pointerover', e => {
    const el = e.target.closest?.('[data-tip]')
    if (el === tipFor) return
    hideTip()
    if (el && e.pointerType !== 'touch') tipTimer = setTimeout(() => showTip(el), 300)
})
document.addEventListener('focusin', e => {
    const el = e.target.closest?.('[data-tip]')
    hideTip()
    if (el && e.target.matches(':focus-visible')) showTip(el)
})
for (const kind of ['pointerdown', 'scroll', 'focusout', 'dragstart']) document.addEventListener(kind, hideTip, true)
document.addEventListener('keydown', e => e.key === 'Escape' && hideTip())
// Touch screens have no hover: tapping a small "i" shows its text.
document.addEventListener('click', e => {
    const i = e.target.closest?.('.info')
    if (!i) return
    e.preventDefault()
    showTip(i)
})
async function init(id) {
    cfg = await api('/api/projects')
    id = id || new URLSearchParams(location.search).get('project') || localStorage.project
    $('#projects').innerHTML = cfg.projects.map(x => '<option value="' + x.id + '" ' + (x.id === id ? 'selected' : '') + '>' + esc(x.name) + '</option>').join('') || '<option>Choose a project</option>'
    if (cfg.projects.length) await load($('#projects').value);
    else {
        page.innerHTML = head('Start a project', 'Connect an existing folder or outline a new game.', btn('new', 'Add project', 'primary'));
        newProject()
    }
}
async function load(id, refresh = false) {
    const firstLoad = !p
        ++agentEpoch;
    clearTimeout(timer)
    const token = ++run
    page.innerHTML = '<p>Reading project files…</p>'
    let data
    try {
        data = await api('/api/' + id + (refresh ? '?refresh=1' : ''))
    } catch (e) {
        if (token !== run) return
        p = null
        $('#activity').innerHTML = ''
        page.innerHTML = head('Folder unavailable', e.message, btn('new', 'Add project'))
        return
    }
    if (token !== run) return
    reports = [];
    reportFilter = '';
    if (refresh) liveStale = true;
    p = data;
    resetLibrary();
    localStorage.project = p.id;
    agents = [];
    agentStates = {};
    doneOpen = laterOpen = false;
    owner = filter = selectedDoc = '';
    online = null;
    $('#projects').title = p.path
    document.body.classList.toggle('phone', p.mobile)
    $('#settings').hidden = !!p.mobile
    if (!refresh) stopTour()
    const query = new URLSearchParams(firstLoad ? location.search : ''),
        requested = query.get('review')
    showFor = showId = ''
    showStage = null
    shows = {
        open: [],
        answered: [],
        progress: []
    }
    auto = null
    // A notification links straight to what an agent asked.
    // Chats sometimes write the & in a link as &amp;.
    const wanted = query.get('show') || query.get('amp;show')
    if (wanted) {
        await loadShows().catch(() => {})
        if (token !== run) return
    }
    const pick = requested && p.tasks.find(t => t.code === requested)
    if (wanted && findShow(wanted)) openShow(wanted)
    else if (pick) openReview(pick.id)
    else go(refresh ? tab : firstLoad && location.hash && tabs[Number(location.hash.slice(1))] ? Number(location.hash.slice(1)) : 13)
    if (wanted && !findShow(wanted)) toast('That result isn’t here anymore. A newer one may have replaced it.')
    poll()
    // The coordinator panel follows the chosen project.
    coordFor = ''
    if (coordOpen) drawCoord()
}
// Apply an /agents answer: live agent states, and the board when the server moved cards.
// Only changes that move cards or badges redraw a page. New agent messages update in place.
const shape = () => JSON.stringify([online, p.coordinator, agents.find(x => x.link === p.coordinator)?.state, Object.entries(agentStates).map(([id, x]) => [id, x.state, x.machine, x.status, x.title])])

// How busy this PC is, in the top bar. Over the limits, queued agents wait.
const pcLoad = document.createElement('span')
pcLoad.id = 'pcLoad'
pcLoad.hidden = true
document.querySelector('header #refresh')?.before(pcLoad)

function showLoad(l) {
    const parts = [['CPU', l.cpu, '%'], ['RAM', l.ram, '%'], ['GPU', l.gpu, '%'], ['', l.gpuTemp, '°C']].filter(x => typeof x[1] === 'number')
    // Only worth your attention when it slows the work down.
    pcLoad.hidden = !parts.length || !l.busy
    pcLoad.classList.toggle('busy', !!l.busy)
    pcLoad.textContent = (l.busy ? 'PC busy · ' : 'PC · ') + parts.map(([n, v, u]) => (n ? n + ' ' : '') + v + u).join(' · ')
    pcLoad.dataset.tip = l.busy ? 'Over its limits: ' + (l.reasons || []).join(', ') + '. Queued agents wait until it calms down, and coordinators hold builds and long test runs.' : 'How busy this PC is. Over the limits, queued agents wait and coordinators hold heavy work. Limits: loadLimits in sources.json.'
}

function applyAgents(r) {
    const before = shape()
    if (r.load) showLoad(r.load)
    agents = r.rows || []
    online = r.online
    online ? t3Back() : t3Closed()
    agentStates = r.states || {}
    auto = r.auto || null
    if (r.waiting) showsChanged(r.waiting).catch(() => {})
    // The coordinator is a project role; the server finds it from the board when nobody picked one.
    if (typeof r.coordinator === 'string') p.coordinator = r.coordinator
    // The server moves linked tasks when their agent starts or finishes. Never go back to an older board.
    const moved = !!r.tasks && r.rev > p.rev
    if (moved) {
        p.tasks = r.tasks
        p.rev = r.rev
    }
    const live = agents.filter(x => ['working', 'waiting'].includes(x.state))
    $('#activity').innerHTML = '<small data-tip="Agents working in this project right now, with or without a task.">Agents · ' + (online ? live.length + ' working' : 'T3 offline') + '</small>' + live.slice(0, 4).map(x => '<button data-a="agents" data-tip="' + esc(x.activity || 'Working.') + '"><i class="dot live"></i><span class="truncate">' + esc(x.title) + '</span></button>').join('')
    markNav()
    if (search.value) return
    if (tab === 5) agentView()
    if (tab === 13) updateCounts()
    if (moved || before !== shape()) {
        if (tab === 0 && !dragging) board()
        if (tab === 12) reviewsChanged()
    }
    liveLines()
    markCoord()
}

// Refresh what busy agents say without redrawing the page.
function liveLines() {
    const boss = $('[data-live-coord]'),
        coord = agents.find(x => x.link === p.coordinator)
    if (boss && coord?.activity) boss.textContent = coord.activity
    for (const el of document.querySelectorAll('[data-live]')) {
        const s = agentStates[el.dataset.live]
        if (!s) continue
        el.textContent = s.activity || (s.state === 'waiting' ? 'Waiting for your answer.' : 'Working…')
        const meta = el.parentElement?.querySelector('.liveMeta')
        if (meta) meta.textContent = liveMeta(s)
    }
}
const liveMeta = s => [s.updatedAt && 'Updated ' + ago(s.updatedAt), s.helpers ? s.helpers + (s.helpers > 1 ? ' helpers working' : ' helper working') : ''].filter(Boolean).join(' · ')
let pollTimer = 0
async function poll() {
    if (!p) return
    clearTimeout(pollTimer)
    const epoch = ++agentEpoch,
        project = p
    try {
        const r = await api(url('/agents?rev=' + p.rev))
        if (epoch !== agentEpoch || project !== p) return
        applyAgents(r)
    } catch {
        // No answer is not the same as nobody working.
        if (epoch === agentEpoch && project === p) {
            online = false
            if (tab === 13) updateCounts()
        }
    } finally {
        if (epoch === agentEpoch) {
            // Every few seconds while an agent works, so its latest message stays current.
            const busy = agents.some(x => ['working', 'waiting'].includes(x.state))
            pollTimer = setTimeout(() => document.hidden ? null : poll(), busy ? 8000 : 30000)
        }
    }
}
document.addEventListener('visibilitychange', () => !document.hidden && p && poll())

// An agent on another computer that went silent for a day isn't working on anything.
const noNews = t => agentStates[t.id]?.state === 'unknown' && Date.now() - (Date.parse(agentStates[t.id].updatedAt) || Date.now()) > 864e5

// Where a task shows on the board. Only a live agent puts a task in Agent working.
function stage(t) {
    if (t.lane === 'Done') return 'Done'
    const a = agentStates[t.id]?.state
    if (!t.link && t.lane !== 'Review' && steps_of(t).some(x => stage(x) === 'In progress')) return 'In progress'
    // The coordinator's own task keeps its place: its turns are mostly about other work.
    if (agentStates[t.id]?.coordinator) return t.lane === 'Review' ? 'Review' : t.lane === 'In progress' && ['working', 'waiting'].includes(a) ? 'In progress' : 'Backlog'
    if (['working', 'waiting', 'starting'].includes(a)) return 'In progress'
    if (t.lane === 'Review') return 'Review'
    if (t.lane === 'In progress') {
        if (['finished', 'stopped'].includes(a)) return isStep(t) ? 'In progress' : 'Review'
        if (noNews(t)) return 'Backlog'
        // An agent on another computer, or one we can't check yet, keeps its place.
        if (a === 'remote' || (t.link && (!online || a === undefined || a === 'unknown'))) return 'In progress'
        // No agent linked, but a playable build is ready: that is something to review.
        if (!t.link && p.previewInfo?.[t.id]?.ready) return 'Review'
    }
    // Without an agent, nothing is in progress.
    return 'Backlog'
}

const lastDecision = t => [...(t.events || [])].reverse().find(e => ['approved', 'changes', 'playtest accept', 'approve'].includes(e.kind))

// One short badge per card: [label, tone, tooltip]. An empty label shows only the live dot.
function status(t) {
    const a = agentStates[t.id]?.state,
        s = stage(t)
    if (t.launch) return ['Start not confirmed', 'warn', 'Couldn’t confirm that the agent started. Open the task to check.']
    if (t.queued) return ['Queued', '', t.queued.problem || 'Starts by itself once “' + (p.tasks.find(x => x.id === t.queued.after)?.title || 'the other task') + '” is approved and in the game.']
    if (agentStates[t.id]?.coordinator && t.lane !== 'Done' && t.lane !== 'Review') {
        if (s === 'In progress') return ['Coordinator', 'live', 'Your coordinator works on this task. Its turns are about the whole project, so this card only moves when you move it.']
        if (t.lane === 'In progress') return ['With the coordinator', '', 'Your coordinator owns this task. It isn’t working right now.']
    }
    if (s === 'In progress') {
        if (!t.link && steps_of(t).length) return [stepText(t), 'live', 'Agents work on the steps of this task. It comes to your review when you can try it.']
        if (online === null || (online && t.link && a === undefined)) return ['Checking…', '', 'Asking T3 what this agent is doing.']
        if (a === 'remote') return ['On ' + (agentStates[t.id].machine || 'another computer'), '', 'Runs on another computer. When it’s done, drag the card to Your review.']
        if (!online || a === 'unknown') return ['Status unknown', '', online ? 'T3 reported a status Studio Desk doesn’t know.' : 'T3 isn’t reachable, so this agent’s status is unknown.']
        if (a === 'waiting') return ['Needs your answer', 'warn', 'The agent asked you something. Reply in T3.']
        if (agentStates[t.id]?.machine && a === 'working') return ['On ' + agentStates[t.id].machine, 'live', 'Runs on ' + agentStates[t.id].machine + '. Your coordinator reports what it is doing.']
        if (t.merge?.state === 'integrating') return ['Adding to the game', 'live', 'You approved it. The agent is merging its work into the main version and checking it.']
        if (a === 'starting') return ['Starting', 'live', 'The agent got the task and is about to start.']
        return ['', 'live', 'An agent is working on this right now.']
    }
    if (s === 'Review' && t.merge?.state === 'failed') return ['Couldn’t add it', 'bad', 'You approved it, but the agent couldn’t add its work to the game. Open it to see why.']
    if (s === 'Done' && t.merge?.state === 'waiting') return ['Not in the game yet', 'warn', 'Approved, but its work isn’t in the main version yet. Open it to add it.']
    if (s === 'Done' && t.merge?.state === 'pr') return ['Waiting for merge', 'warn', 'The agent opened a pull request. It’s in the game once that is merged.']
    if (s === 'Done' && t.merge?.state === 'coordinator') return ['Coordinator merging', coordinatorBusy() ? 'live' : '', 'You approved it. Your coordinator is adding it to the game. The badge goes away once Git finds the work in the main version.']
    if (s === 'Review') return [reviewStatus(t), a === 'stopped' ? 'bad' : 'good', a === 'stopped' ? 'The agent stopped before finishing. Open it to see what it did.' : 'Open it to see what was done, then say yes or no.']
    if (s === 'Backlog') {
        if (steps_of(t).length) return [stepText(t), '', 'Your coordinator checks each step. The whole task comes to your review when you can try it.']
        if (lastDecision(t)?.kind === 'changes') return ['Changes requested', 'warn', 'You asked for changes. Start an agent to make them.']
        if (t.lane === 'In progress' && noNews(t)) return ['No news', '', 'Last heard from its agent ' + ago(agentStates[t.id].updatedAt) + '. Ask your coordinator whether it’s done.']
        if (t.lane === 'In progress') return t.link ? ['Agent not found', '', 'Its conversation isn’t in T3 anymore. Link another or start one.'] : ['Marked as started', '', 'No agent is linked. Link the one working on it, or start one.']
    }
    return null
}
const stepText = t => steps_of(t).filter(x => x.lane === 'Done').length + ' of ' + steps_of(t).length + ' steps done'
const coordinatorBusy = () => agents.some(x => x.link === p.coordinator && ['working', 'waiting'].includes(x.state))
const coordinatorName = () => agents.find(x => x.link === p.coordinator)?.title || 'your coordinator'
const badge = x => x ? '<span class="badge ' + x[1] + '" data-tip="' + esc(x[2]) + '"' + (x[0] ? '' : ' aria-label="' + esc(x[2]) + '"') + '>' + (x[1] === 'live' ? '<i class="dot live"></i>' : '') + esc(x[0]) + '</span>' : ''

const navIcons = {
    13: 0,
    14: 14,
    16: 5,
    18: 15
}

let moreOpen = false
function nav() {
    const main = [13, 12, 0, 7, 20]
    const sections = {
        'Every day': main,
        'Design': [2, 1, 3, 4],
        'Agents': p.mobile ? [5] : [5, 6],
        ...(p.playtest ? {
            'Playtest data': [14, 16, 18]
        } : {}),
        'For developers': [8, 9, 10, 11]
    }
    const item = i => btn('go', icon(navIcons[i] ?? i) + tabs[i] + (i === 12 ? '<b class="navCount" hidden></b>' : ''), i === tab ? 'active' : '', i)
    $('#jumpSection').innerHTML = Object.entries(sections).map(([group, ids]) => '<optgroup label="' + group + '">' + ids.map(i => '<option value="' + i + '" ' + (tab === i ? 'selected' : '') + '>' + tabs[i] + '</option>').join('') + '</optgroup>').join('')
    $('#jumpSection').onchange = e => go(+e.target.value)
    $('#nav').innerHTML = '<div class="navMain">' + main.map(item).join('') + '</div><details id="navMore"' + (moreOpen || !main.includes(tab) ? ' open' : '') + '><summary>More</summary>' + Object.entries(sections).slice(1).map(([name, ids]) => '<small>' + name + '</small>' + ids.map(item).join('')).join('') + '</details>'
    $('#navMore').ontoggle = e => moreOpen = e.target.open
    markNav()
}

// How many results really wait for you, next to Reviews.
function markNav() {
    const n = needCount(),
        el = $('#nav .navCount')
    document.title = (n ? '(' + n + ') ' : '') + 'Studio Desk'
    if (navigator.setAppBadge)(n ? navigator.setAppBadge(n) : navigator.clearAppBadge()).catch(() => {})
    if (!el) return
    el.hidden = !n
    el.textContent = n
}

function go(i) {
    if (!p) return newProject()
    // Older addresses: live feedback is part of Reports, replays of Sessions, crashes of the summary.
    if (i === 15) i = 7
    if (i === 17) {
        ptView = 'replays'
        i = 16
    }
    if (i === 19) i = 14
    if ((i >= 14 && i <= 19 && !p.playtest) || (p.mobile && i === 6)) i = 13
    if ($('#guide').children.length && i !== tourTab) stopTour()
    clearTimeout(timer);
    ++run;
    tab = i;
    if (p.id !== deliveryProject) resetDelivery()
    history.replaceState(null, '', location.pathname + '#' + i)
    search.value = '';
    visible = 36;
    nav();
    window.scrollTo(0, 0)
    const gdd = p.docs.find(x => /(^|\/)gdd\.md$/i.test(x)) || p.docs.find(x => /game.design/i.test(x));
    [board, milestones, () => gdd ? read(gdd) : page.innerHTML = head('Game design', 'Add docs/gdd.md in your project and refresh.'), docs, gallery, agentView, specialists, inbox, changes, verification, visualHistory, releases, reviews, home, ptSummary, inbox, ptSessions, ptSessions, ptPerformance, ptSummary, libraryHome][i]()
}
const pic = (name, full = false) => url('/image?file=' + encodeURIComponent(name) + (full ? '&full=1' : ''))
const covers = {
    M6b: 'bandit-camp-shots/Camp_RTS',
    M11: 'biome-shots/',
    M12: 'battle-shots/openfield',
    M18: 'map-polish-shots/',
    M20: 'weather-shadow-shots/',
    M21: 'map-editor-shots/',
    M1: 'map-shots/',
    M19: 'village-ground-3-shots/'
}

function card(t) {
    const code = t.code || (t.source ? t.ms.split(' ')[0] : ''),
        cover = t.attachments?.find(f => isImage(f) && p.images.includes(f)) || covers[code] && p.images.find(x => x.includes(covers[code])),
        flag = status(t),
        files = t.attachments?.length || 0,
        s = agentStates[t.id],
        // What a busy agent last said, so you don't have to open T3.
        live = stage(t) === 'In progress' && s && ['working', 'waiting'].includes(s.state) ? '<p class="liveLine" data-live="' + esc(t.id) + '">' + esc(s.activity || (s.state === 'waiting' ? 'Waiting for your answer.' : 'Working…')) + '</p>' : ''
    return '<button class="card" draggable="true" data-a="edit" data-id="' + t.id + '">' + (cover && !live ? '<img loading="lazy" draggable="false" alt="" src="' + pic(cover) + '">' : '') + '<span class="tag" style="--c:' + colors[cfg.lanes.indexOf(stage(t))] + '">' + esc(code || t.ms || 'Task') + '</span><h3>' + esc(t.title) + '</h3>' + live + '<div class="meta"><span class="truncate">' + icon(5) + esc(live ? s.title || 'Agent' : t.owner || t.area || (t.report ? 'Playtest' : 'Nobody yet')) + '</span>' + (flag ? badge(flag) : files ? '<span data-tip="' + files + (files > 1 ? ' attached files' : ' attached file') + '">' + icon(3) + files + '</span>' : t.source ? '<span data-tip="From ' + esc(t.source) + '">' + icon(3) + '</span>' : '') + '</div></button>'
}

// Extra action under a card, only when the agent waits for you in T3.
function cardAction(t, lane) {
    if (lane === 'In progress' && agentStates[t.id]?.state === 'waiting' && t.link) return '<a class="btn reviewCard" target="_blank" rel="noopener" href="' + esc(t.link) + '" data-tip="Opens the agent’s conversation in T3.">Answer the agent ↗</a>'
    return ''
}
const emptyLane = {
    'Backlog': 'Nothing planned.',
    'In progress': 'No task has a working agent.',
    'Review': 'Nothing to check.',
    'Done': 'Nothing approved yet.'
}

// The coordinator works on the whole project, so it gets its own card in Agent working instead of a task.
function coordCard() {
    const x = agents.find(a => a.link === p.coordinator && ['working', 'waiting'].includes(a.state))
    if (!x) return ''
    const merging = p.tasks.filter(t => t.merge?.state === 'coordinator')
    return '<button class="card coordCard" data-a="openCoord" data-tip="Your coordinator plans the work, starts agents and merges approved work. Click to open its chat."><span class="tag" style="--c:#ade3bd">Coordinator</span><h3>' + esc(x.title) + '</h3><p class="liveLine" data-live-coord>' + esc(x.activity || (x.state === 'waiting' ? 'Waiting for your answer.' : 'Working…')) + '</p>' + (merging.length ? '<p class="sub">Merging ' + esc(merging.map(t => t.title).join(', ')) + '</p>' : '') + '<div class="meta"><span>' + (x.helpers ? x.helpers + (x.helpers > 1 ? ' helpers working' : ' helper working') : '') + '</span>' + badge(x.state === 'waiting' ? ['Needs your answer', 'warn', 'Your coordinator asked you something. Open the chat to answer.'] : ['', 'live', 'Your coordinator is working right now.']) + '</div></button>'
}

let laterOpen = false

function board() {
    const tasks = p.tasks.filter(t => !isStep(t) && (!filter || t.ms === filter) && (!owner || t.owner === owner)),
        old = new Set(reviewSplit().older)
    const done = tasks.filter(x => x.lane === 'Done').length
    const plan = p.docs.includes('docs/production.md') ? '<button data-a="evidence" data-id="docs/production.md" data-tip="This board comes from docs/production.md. Changes made here stay in Studio Desk.">Plan file</button>' : ''
    page.innerHTML = head('Task board', p.name + ' · ' + tasks.length + ' tasks', '<div class="row">' + plan + btn('add', '＋ New task', 'primary') + '</div>') +
        (p.warning ? '<p class="note">' + esc(p.warning) + '</p>' : '') +
        '<div class="tools"><select id="ms" aria-label="Milestone filter"><option value="">All milestones</option>' + opts(p.milestones, filter) + '</select><select id="who" aria-label="Owner filter"><option value="">All owners</option>' + opts([...new Set(p.tasks.map(t => t.owner).filter(Boolean))], owner) + '</select><div class="spacer"></div><span class="sub">' + (filter ? '' : 'All milestones · ') + done + ' of ' + tasks.length + ' tasks done</span><div class="progress"><i style="width:' + 100 * done / (tasks.length || 1) + '%"></i></div></div>' +
        (coordCard() ? '<div class="boss">' + coordCard() + '</div>' : '') +
        '<div class="board">' + cfg.lanes.map((lane, i) => {
            // Cards that need attention (a question, a stop, missing agent) go first.
            const flagged = t => ['warn', 'bad', ''].includes(status(t)?.[1]) ? 1 : 0
            const later = t => lane === 'Backlog' && !laterOpen && t.stage && tasks.some(x => x.ms === t.ms && x.stage && x.stage < t.stage && x.lane !== 'Done')
            const everything = tasks.filter(t => stage(t) === lane),
                waiting = everything.filter(later).length,
                inLane = everything.filter(t => !later(t)),
                folded = inLane.filter(t => old.has(t)).length,
                all = inLane.filter(t => !old.has(t)).sort((a, b) => flagged(b) - flagged(a)),
                hidden = lane === 'Done' && !doneOpen && all.length > 6 ? all.length - 6 : 0,
                shown = hidden ? all.slice(0, 6) : all
            // Running agents without a task explain why the sidebar shows activity.
            const boss = lane === 'In progress' ? coordCard() : ''
            const loose = lane === 'In progress' && !all.length && !boss ? agents.filter(x => ['working', 'waiting'].includes(x.state) && x.link !== p.coordinator && !p.tasks.some(t => t.link === x.link)).length : 0
            return '<section class="lane" data-lane="' + i + '"><div class="lanehead"><span class="lanename" data-tip="' + esc(laneTips[lane]) + '"><i class="dot" style="--c:' + colors[i] + '"></i>' + laneNames[lane] + '</span><span class="badge">' + (all.length + waiting) + '</span><div class="spacer"></div>' + (lane === 'Backlog' ? '<button class="plain" data-a="add" data-id="' + i + '" aria-label="New task" data-tip="New task">＋</button>' : '') + '</div>' + shown.map(t => card(t) + cardAction(t, lane)).join('') + (waiting ? '<button class="moreDone" data-a="laterStages" data-tip="They start by themselves, one after the other.">' + waiting + (waiting > 1 ? ' later stages' : ' later stage') + '</button>' : '') + (folded ? '<button class="moreDone" data-a="go" data-id="12" data-tip="Nobody decided on these for a while. Close them together under Reviews.">' + folded + ' older results</button>' : '') + (all.length || boss || folded || waiting ? '' : '<p class="laneEmpty">' + emptyLane[lane] + (loose ? ' <button class="plain" data-a="agents" data-tip="See every agent conversation in this project.">' + loose + (loose > 1 ? ' agents are' : ' agent is') + ' working without a task</button>' : '') + '</p>') + (hidden ? '<button class="moreDone" data-a="moreDone">Show ' + hidden + ' more</button>' : '') + '</section>'
        }).join('') + '</div>'
    $('#ms').onchange = e => {
        filter = e.target.value;
        board()
    };
    $('#who').onchange = e => {
        owner = e.target.value;
        board()
    }
    document.querySelectorAll('.lane').forEach(l => {
        l.ondragover = e => {
            e.preventDefault();
            l.classList.add('overdrop')
        };
        l.ondragleave = () => l.classList.remove('overdrop')
        l.ondrop = e => {
            e.preventDefault();
            l.classList.remove('overdrop');
            dragging = false
            const t = p.tasks.find(t => t.id === e.dataTransfer.getData('text/plain')),
                lane = cfg.lanes[+l.dataset.lane]
            if (!t || (stage(t) === lane && t.lane === lane)) return
            const a = agentStates[t.id]?.state
            // Only a real agent puts a task in Agent working.
            if (lane === 'In progress') {
                if (!t.link || a === 'missing') return previewLaunch(t, 'implementation', '', !!t.link)
                if (['finished', 'stopped'].includes(a)) return openReview(t.id, true)
                return
            }
            // While an agent works on it, the card stays with the agent. Done is always allowed.
            if (['working', 'waiting', 'starting'].includes(a) && lane !== 'Done') return warn('An agent is working on this. Stop it in T3 or unlink it first.')
            save({
                ...t,
                lane
            })
        }
    })
}
let dragging = false
document.ondragstart = e => {
    const b = e.target.closest('[draggable=true]');
    if (!b) return
    dragging = true
    hideTip()
    e.dataTransfer.setData('text/plain', b.dataset.id)
}
document.ondragend = () => dragging = false
async function save(d, launchAfter = false) {
    let current = p,
        resp = await api(url('/edit'), {
            ...d,
            rev: p.rev
        })
    if (p !== current) return
    Object.assign(p, resp);
    const saved = d.id ? p.tasks.find(t => t.id === d.id) : p.tasks[0]
    modal.close();
    if (filter && d.ms !== undefined && d.ms !== filter) filter = ''
    if (owner && d.owner !== undefined && d.owner !== owner) owner = ''
    if (owner && !p.tasks.some(t => t.owner === owner)) owner = '';
    go([1, 7, 14, 16, 18].includes(tab) ? tab : 0)
    // A task that had an agent before gets a fresh conversation.
    if (launchAfter) await previewLaunch(saved, 'implementation', '', !!saved.link)
}

// Small "i" next to a label. Hover or focus shows the text.
const infoTip = text => '<span class="info" tabindex="0" role="note" aria-label="' + esc(text) + '" data-tip="' + esc(text) + '">i</span>'
const agentWords = {
    working: 'working',
    waiting: 'needs your answer',
    starting: 'starting',
    finished: 'finished',
    stopped: 'stopped',
    unknown: ''
}

// Which agent conversation belongs to this task, and how to reach it.
function agentPanel(t, open = false) {
    if (t.link) {
        const s = status(t),
            flag = s?.[0] ? s : ['Agent ' + (agentWords[agentStates[t.id]?.state] || 'linked'), s?.[1] || '', s?.[2] || 'The agent conversation linked to this task.']
        return '<div class="agentRow">' + badge(flag) + '<a target="_blank" rel="noopener" href="' + esc(t.link) + '" data-tip="Opens the agent’s conversation in T3.">Open conversation ↗</a><div class="spacer"></div><button type="button" class="plain" data-a="unlinkAgent" data-id="' + esc(t.id) + '" data-tip="Disconnect this conversation from the task.">Unlink</button></div>'
    }
    // Conversations that mention the task code (for example M12) come first, then busy ones.
    const code = t.code && new RegExp('(^|[^a-z0-9])' + t.code.replace(/[^A-Za-z0-9]/g, '') + '([^a-z0-9]|$)', 'i')
    const match = x => !!code && code.test(x.title + ' ' + (x.branch || ''))
    const order = x => (match(x) ? 0 : 2) + ((open ? ['finished', 'stopped'] : ['waiting', 'working', 'starting']).includes(x.state) ? 0 : 1)
    const free = agents.filter(x => !x.settled && !p.tasks.some(o => o.link === x.link)).sort((a, b) => order(a) - order(b))
    if (!online || !free.length) return ''
    return '<details class="linkAgent"' + (open || free.some(match) ? ' open' : '') + '><summary data-tip="Connect the T3 conversation that works or worked on this.">Link an agent</summary><div class="linkPick"><select class="agentPick" aria-label="Agent conversation">' + (free.some(match) ? '' : '<option value="">Choose a conversation…</option>') + free.map(x => '<option value="' + esc(x.link) + '">' + esc(x.title) + (agentWords[x.state] ? ' · ' + agentWords[x.state] : '') + (match(x) ? ' · suggested' : '') + '</option>').join('') + '</select><button type="button" data-a="linkAgent" data-id="' + esc(t.id) + '" data-tip="If this agent is still working, the task moves to Agent working.">Link</button></div></details>'
}
const input = (title, key, value = '', multi = false) => '<label>' + title + (multi ? '<textarea rows="' + multi + '" name="' + key + '">' + esc(value) + '</textarea>' : '<input name="' + key + '" value="' + esc(value) + '">') + '</label>'

function form(title, fields, submit, handler) {
    pop(title, '<form>' + fields + '<div class="row"><button class="primary">' + submit + '</button></div></form>')
    modal.querySelector('form').onsubmit = async e => {
        e.preventDefault();
        let b = e.submitter || e.target.querySelector("button.primary");
        b.disabled = true;
        try {
            await handler(Object.fromEntries(new FormData(e.target)), b)
        } finally {
            b.disabled = false
        }
    }
}

let backdropStart = false

function outside(e) {
    const r = modal.getBoundingClientRect()
    return e.target === modal && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
}
modal.addEventListener('pointerdown', e => {
    backdropStart = outside(e)
})
modal.addEventListener('click', e => {
    if (backdropStart && outside(e)) modal.close()
    backdropStart = false
})

function edit(id, lane, seed = {}) {
    const stored = p.tasks.find(x => x.id === id)
    const t = stored || {
        ms: filter,
        lane: cfg.lanes[lane || 0],
        ...seed
    }
    if (t.launch) return pendingLaunch(t)
    const draftKey = 'draft-' + p.id + '-' + (id || t.report || seed.title || 'new')
    const draft = JSON.parse(sessionStorage.getItem(draftKey) || 'null')
    // A draft survives other tasks moving. It is dropped only when this task itself changed.
    const base = JSON.stringify([t.title, t.notes, t.ms, t.owner, t.attachments, t.done])
    const v = draft && draft.base === base ? {
        ...t,
        ...draft.fields
    } : t
    const shown = stored ? stage(stored) : t.lane
    const files = [...(v.attachments || [])]
    const evidence = t.evidence || t.source
    const code = t.code || 'Task'
    let info = ''
    if (t.baseline && ['lane', 'title', 'notes'].some(k => t.baseline[k] !== t[k])) {
        info = '<details><summary>Edited here · the plan file says “' + esc(t.baseline.lane) + '”</summary><p>' + esc(t.baseline.title) + '</p><p>' + esc(t.baseline.notes) + '</p><button type="button" id="restore">Use the plan file’s version</button></details>'
    }
    const source = evidence ? '<div class="evidence">' + icon(3) + ' <span>' + esc(evidence) + '</span>' + (p.docs.includes(evidence) ? '<button type="button" data-a="evidence" data-id="' + esc(evidence) + '">Read</button>' : '') + '</div>' : ''
    // Status choices: a live agent keeps its card; an unlinked card can stay "Marked as started".
    const live = stored && ['working', 'waiting', 'starting'].includes(agentStates[t.id]?.state),
        started = stored && t.lane === 'In progress' && shown === 'Backlog',
        initial = started ? 'In progress' : shown,
        off = l => l === 'In progress' ? !(shown === 'In progress' || started) : live && l !== 'Done',
        pick = v.lane !== t.lane && cfg.lanes.includes(v.lane) && !off(v.lane) ? v.lane : initial
    const laneOptions = cfg.lanes.map(l => '<option value="' + l + '" ' + (l === pick ? 'selected' : '') + (off(l) ? ' disabled' : '') + '>' + (l === 'In progress' && started ? 'Marked as started' : laneNames[l]) + '</option>').join('')
    form(id ? 'Task details' : 'New task',
        '<div class="row"><span class="tag" style="--c:' + colors[cfg.lanes.indexOf(shown)] + '">' + esc(code) + '</span><span class="sub">' + esc(t.area || (t.report ? 'Playtest feedback' : '')) + '</span></div>' +
        (stored && steps_of(stored).length ? '<div class="stepList"><strong>' + stepText(stored) + '</strong>' + steps_of(stored).map(x => '<button type="button" class="plain" data-a="edit" data-id="' + esc(x.id) + '">' + (x.lane === 'Done' ? '✓ ' : stage(x) === 'In progress' ? '● ' : '○ ') + esc(x.title) + '</button>').join('') + '</div>' : '') +
        (stored && isStep(stored) ? '<p class="sub">Step of <button type="button" class="plain" data-a="edit" data-id="' + esc(stored.part) + '">' + esc(p.tasks.find(x => x.id === stored.part).title) + '</button></p>' : '') +
        input('Title', 'title', v.title) +
        '<div class="fields"><label>Status ' + infoTip('Agent working is set by itself while an agent runs.') + '<select name="lane">' + laneOptions + '</select></label><label>Owner ' + infoTip('Who is responsible: a person or an agent role.') + '<input list="owners" name="owner" placeholder="Unassigned" value="' + esc(v.owner) + '"></label></div>' +
        '<datalist id="owners">' + opts([...Object.keys(cfg.roles), ...agents.map(x => x.title)]) + '</datalist>' +
        '<label>Milestone<select name="ms"><option value="">None</option>' + opts(p.milestones, v.ms) + '</select></label>' +
        input('Goal and how to check it ' + infoTip('The agent gets this as its instructions.'), 'notes', v.notes, 5) +
        input('Done when · one check per line ' + infoTip('Concrete results the agent must prove, for example “a squad ordered across the river takes the bridge”. Its report ticks off each line, and the review page lists them.'), 'done', v.done, 3) +
        '<div class="context">' + (stored ? agentPanel(stored) : '') + source + info +
        (t.report ? '<button type="button" data-a="origin" data-id="' + esc(t.report) + '">View report</button>' : '') +
        '<p id="draft"></p></div>',
        'Save task', async (d, b) => {
            // Keep the stored lane unless the person picked another status.
            const lane = d.lane === undefined || d.lane === initial ? (p.tasks.find(x => x.id === id)?.lane || t.lane) : d.lane
            await save({
                ...d,
                lane,
                id,
                report: t.report,
                attachments: files,
                // What this window showed, so changes made elsewhere are not overwritten.
                ...(stored ? {
                    seen: {
                        title: t.title || '',
                        notes: t.notes || '',
                        ms: t.ms || '',
                        owner: t.owner || '',
                        attachments: t.attachments || [],
                        done: t.done || ''
                    }
                } : {})
            }, b.id === "prepare");
            sessionStorage.removeItem(draftKey)
        })
    if (stored) {
        const next = document.createElement('button')
        next.type = 'button'
        if (shown === 'Review') {
            next.textContent = 'Review →'
            next.className = 'primary'
            next.dataset.tip = 'See what the agent did, then say yes or no.'
        } else if (t.lane === 'Done' && ['waiting', 'pr'].includes(t.merge?.state)) {
            next.textContent = 'Add it to the game →'
            next.className = 'primary'
            next.dataset.tip = 'Approved, but its work isn’t in the main version yet.'
        } else if (t.link && ['finished', 'stopped'].includes(agentStates[t.id]?.state)) {
            next.textContent = 'Send notes to the agent →'
            next.dataset.tip = 'Opens the review, where your notes go back to the same agent.'
            next.dataset.no = '1'
        } else if (p.previewInfo?.[t.id]?.ready) {
            next.textContent = 'Try the build →'
            next.dataset.tip = 'Opens the review page with the playable build.'
        }
        next.onclick = () => $('#draft').textContent ? warn('Save or cancel your changes first.') : openReview(t.id, !!next.dataset.no)
        if (next.textContent) $('.context').append(next)
        if (t.queued) {
            // A queued start can be called off; nothing has started yet.
            const stop = document.createElement('button')
            stop.type = 'button'
            stop.textContent = 'Cancel the queued start'
            stop.dataset.tip = 'The agent won’t start by itself. Nothing was sent yet.'
            stop.onclick = async () => {
                Object.assign(p, await api(url('/launch'), {
                    id: t.id,
                    rev: p.rev,
                    action: 'unqueue'
                }))
                modal.close()
                if (tab === 0) board()
                warn('The queued start is cancelled.')
            }
            $('.context').append(stop)
        }
    }
    modal.classList.add('editor')
    const f = modal.querySelector('form')
    f.onkeydown = e => {
        if (e.key === 'Enter' && e.target.tagName === 'INPUT' && !e.defaultPrevented) {
            e.preventDefault();
            f.requestSubmit(f.querySelector('.primary'))
        }
    }
    f.elements.title.required = true
    f.elements.title.maxLength = 200
    f.elements.owner.maxLength = 200
    f.elements.notes.maxLength = 80000
    f.elements.done.maxLength = 4000
    f.elements.done.placeholder = 'A squad ordered across the river takes the bridge\nThe AI never builds on ice'
    const footer = $('form > .row:last-child')
    footer.classList.add('footer')
    footer.insertAdjacentHTML('afterbegin', (id ? '<button type="button" class="danger plain" data-a="delete" data-id="' + id + '">Delete</button>' : '') + '<div class="spacer"></div><button type="button" id="discard">Cancel</button>')
    $('#discard').onclick = () => {
        sessionStorage.removeItem(draftKey);
        modal.close()
    }
    if (v !== t) $('#draft').textContent = 'Draft restored. Cancel discards it.'
    if (shown === 'Backlog') footer.querySelector('.primary').insertAdjacentHTML('beforebegin', '<button id="prepare" type="submit" data-tip="Shows the agent’s instructions first. Nothing starts until you confirm.">Save &amp; start agent…</button>')
    attachmentControls(f, files, () => f.oninput())
    f.oninput = () => {
        sessionStorage.setItem(draftKey, JSON.stringify({
            base,
            fields: {
                ...Object.fromEntries(new FormData(f)),
                attachments: files
            }
        }));
        $('#draft').textContent = 'Draft kept in this tab. Cancel discards it.'
    }
    if ($('#restore')) $('#restore').onclick = () => {
        for (const k of ['title', 'notes', 'ms']) f.elements[k].value = t.baseline[k];
        // The plan's status only applies when that choice is open right now.
        if (!f.elements.lane.querySelector('option[value="' + t.baseline.lane + '"]')?.disabled) f.elements.lane.value = t.baseline.lane;
        f.oninput()
    }
    modal.scrollTop = 0
}
function milestones() {
    page.innerHTML = head('Milestones', 'Open one to see its tasks.', btn('milestone', '＋ Milestone', 'primary')) + '<div class="list">' + p.milestones.map(m => {
        let a = p.tasks.filter(t => t.ms === m),
            done = a.filter(t => t.lane === 'Done').length
        return btn('filter', icon(1) + '<div><h3>' + esc(m) + '</h3><p>' + done + ' / ' + a.length + ' tasks complete</p></div><div class="progress"><i style="width:' + 100 * done / (a.length || 1) + '%"></i></div>', 'item', m)
    }).join('') + '</div>'
}

function newProject(existing = false) {
    form(existing ? 'Connect a project' : 'Start a game', input('Project name', 'name') + (existing ? input('Absolute path to local project folder', 'path') + '<p>Reads Markdown and screenshots. Board edits stay local to Studio Desk.</p>' : input('What is the game, and what should it feel like?', 'idea', '', 2) + input('What does the player do most of the time?', 'loop', '', 2) + input('Which games do you like, and what should we learn from them?', 'refs', '', 2) + input('What must the first version have? What can wait?', 'scope', '', 2) + '<p>Rough answers are fine. Your coordinator asks about the rest.</p><details class="advanced"><summary>Unreal, GitHub and milestones</summary>' + input('Milestones · one per line', 'milestones', 'Grey box\nFirst playable\nVertical slice\nExternal playtest\nAlpha\nBeta and release', 6) + (p?.mobile ? '' : input('Unreal 5.8 C++ module (optional, e.g. SkyGame)', 'unreal') + '<label><input type="checkbox" name="privateGithub" value="yes" style="width:auto"> Create a private GitHub repository and push main</label><p>Uses your signed-in GitHub CLI account and the module or project name. Includes the brief and references. Keep private notes and credentials out of these fields.</p>') + '</details><p>This creates a project folder on your PC with a first plan, a design document and the skills your agents use. No agent starts yet.</p>'), existing ? 'Connect folder' : 'Create project', async d => {
        let v = await api('/api/projects', d);
        modal.close();
        await init(v.id)
        if (d.unreal) await openUnrealSetup()
        if (v.githubResult) warn(v.githubResult)
    })
    modal.querySelector('form > .row:last-child').insertAdjacentHTML('beforeend', '<button type="button" data-a="' + (existing ? 'new' : 'connect') + '">' + (existing ? 'New game' : 'Connect existing folder') + '</button>')
}

function links(rows) {
    return rows.map(x => btn('doc', icon(3) + '<div><h3>' + esc(x.file) + (x.line ? ' · ' + x.line : '') + '</h3><p>' + esc(x.text || '') + '</p></div>', 'item', JSON.stringify([x.file, x.term || '', x.line || 0]))).join('')
}

async function changes() {
    const token = ++run
    page.innerHTML = head('Changes', 'Reading local history…')
    const r = await api(url('/changes'))
    if (token !== run) return
    const text = r.branch ? r.branch + ' · ' + (r.pending === null ? 'Recent commits' : r.pending + ' commits since review at ' + p.baseline) : 'No Git history in this folder.'
    const repo = r.repository ? '<a target="_blank" rel="noopener noreferrer" href="https://github.com/' + esc(r.repository) + '">GitHub · ' + esc(r.repository) + '</a>' : ''
    page.innerHTML = head('Changes', text, repo + btn('go', 'Playtest inbox', '', 7)) + '<div class="list">' + r.commits.map(x => '<div class="item"><span class="badge">' + esc(x.sha) + '</span><div><h3>' + esc(x.title) + '</h3><p>' + esc(x.date) + '</p></div>' + btn('verify', 'Plan check', '', JSON.stringify(x)) + '</div>').join('') + '</div>'
}

function docs() {
    library(false)
}
async function read(name, term = '', line = 0) {
    const token = ++run;
    selectedDoc = name
    page.innerHTML = head(name, 'Reading document…')
    const r = await api(url('/doc?file=' + encodeURIComponent(name)))
    if (token !== run) return
    page.innerHTML = head(name === 'docs/requests.md' ? 'All requests' : name.split('/').pop(), name === 'docs/requests.md' ? 'Everything you asked for, kept by your coordinator.' : name + (p.review && ['docs/gdd.md', 'docs/design.md', 'docs/production.md'].includes(name) ? ' · Review copy · unmerged' : ''), btn('consult', 'Ask about this')) + '<div class="reader"><div class="toc"></div><article>' + r.html + '</article></div>'
    enhanceDoc(name)
    for (const a of document.querySelectorAll('article a')) {
        const href = a.getAttribute('href') || ''
        a.removeAttribute('href')
        try {
            const dest = new URL(href, 'http://docs.local/' + name)
            const file = decodeURIComponent(dest.pathname.slice(1))
            if (dest.origin === 'http://docs.local' && p.docs.includes(file)) {
                a.setAttribute('href', '#')
                a.onclick = e => {
                    e.preventDefault();
                    tab = 3;
                    nav();
                    read(file)
                }
            } else if (dest.origin === 'http://docs.local' && p.images.includes(file)) {
                a.href = '#';
                a.onclick = e => {
                    e.preventDefault();
                    viewShot(file)
                }
            } else if (dest.protocol === 'https:' && dest.hostname !== 'docs.local') {
                a.href = dest.href;
                a.target = '_blank';
                a.rel = 'noopener noreferrer'
            } else a.replaceWith(document.createTextNode(a.textContent))
        } catch {
            a.replaceWith(document.createTextNode(a.textContent))
        }
    }
    for (const row of document.querySelectorAll('article p')) {
        if (row.querySelector('strong')?.textContent !== 'Related work') continue
        const ids = row.textContent.match(/\bM\d+[a-z]?\b/g) || []
        const linked = ids.map(id => p.tasks.find(t => t.code === id)).filter(Boolean)
        if (!linked.length) continue
        row.className = 'connections'
        row.innerHTML = linked.map(t => btn('edit', '<i class="dot" style="--c:' + colors[cfg.lanes.indexOf(stage(t))] + '"></i>' + esc(t.code + ' · ' + t.title) + ' <span>' + esc(laneNames[stage(t)]) + '</span>', 'relation', t.id)).join('')
    }
    const sections = [...document.querySelectorAll('article h2,article h3')]
    $('.toc').innerHTML = sections.map((h, i) => btn('jump', esc(h.textContent), '', i)).join('')
    window.scrollTo(0, 0)
    if (term) {
        const w = document.createTreeWalker($('article'), NodeFilter.SHOW_TEXT)
        while (w.nextNode()) {
            const n = w.currentNode,
                k = n.data.toLowerCase().indexOf(term);
            if (k < 0) continue
            const m = document.createElement('mark');
            m.textContent = n.data.slice(k, k + term.length);
            n.splitText(k).splitText(term.length);
            n.nextSibling.replaceWith(m);
            m.scrollIntoView({
                block: 'center'
            });
            break
        }
    }
}

function thumbs(rows) {
    return '<div class="grid">' + rows.slice(0, visible).map(x => btn('image', '<img loading="lazy" src="' + pic(x) + '" alt=""><h3>' + esc(x.split('/').pop()) + '</h3>' + fileTag(x) + '<p class="truncate">' + esc(x) + '</p>', 'card', x)).join('') + '</div>' + (rows.length > visible ? '<br>' + btn('more', 'Show more') : '')
}

function gallery() {
    library(true)
}
let resultImages = []
async function find() {
    const q = search.value.trim()
    if (!q) return go(tab)
    const token = ++run,
        terms = q.toLowerCase().split(/\s+/),
        match = x => terms.every(t => x.toLowerCase().includes(t))
    const [files] = await Promise.all([api(url('/find?q=' + encodeURIComponent(q))), loadReports().catch(() => null)])
    if (token !== run) return
    const related = reports.filter(r => Object.values(r).join(' ').toLowerCase().includes(q.toLowerCase()))
    const tasks = p.tasks.filter(t => match([t.title, t.notes, t.owner, t.area, t.ms, t.evidence, ...(t.attachments || [])].join(' ')))
    resultImages = p.images.filter(match);
    imageSet = resultImages
    page.innerHTML = head('Search results', tasks.length + ' tasks · ' + related.length + ' reports · ' + files.length + ' top documents · ' + resultImages.length + ' images', btn('query', 'Ask a specialist')) +
        '<div class="list">' + (tasks.length ? '<h2>Tasks</h2>' + tasks.slice(0, 10).map(t => btn('edit', esc(t.title) + ' · ' + esc(laneNames[stage(t)]), 'item', t.id)).join('') : '') +
        (related.length ? '<h2>Playtests</h2>' + related.slice(0, 5).map(r => btn('report', esc(r.date.slice(0, 10) + ' · ' + r.message.slice(0, 125)), 'item', r.id)).join('') : '') +
        (files.length ? '<h2>Documents</h2>' + links(files.slice(0, 6)) : '') + (resultImages.length ? '<h2>Screenshots</h2><div id="results">' + thumbs(resultImages) + '</div>' : '') + links(files.slice(6)) + '</div>'
}

const agentBadges = {
    working: ['Working', 'live', 'Working right now.'],
    waiting: ['Needs your answer', 'warn', 'Asked you something. Open it to reply.'],
    finished: ['Finished', '', 'Done for now. It continues when you send a message.'],
    stopped: ['Stopped early', 'bad', 'Stopped before finishing.'],
    unknown: ['Status unknown', '', 'T3 reported a status Studio Desk doesn’t know.']
}

function agentView() {
    const order = x => ['waiting', 'working'].includes(x.state) ? 0 : 1
    const rows = agents.filter(x => !x.settled).sort((a, b) => order(a) - order(b))
    const busy = x => ['working', 'waiting'].includes(x.state)
    const tidy = p.lastCleanup ? 'Last cleanup ' + ago(p.lastCleanup.date) + ': ' + p.lastCleanup.removed + (p.lastCleanup.removed === 1 ? ' workspace' : ' workspaces') + ' removed, ' + (p.lastCleanup.freed / 1e9).toFixed(1) + ' GB freed.' : 'Workspaces of finished agents are removed a few days after their work is in the game.'
    const d = p.disk
    const disk = d ? '<p class="sub agentsTidy">Disk cleanup on this PC ' + esc(ago(d.date)) + ': ' + (d.freed / 1e9).toFixed(1) + ' GB freed.' + (d.needsLook.length ? '</p><details class="needsLook"><summary>' + d.needsLook.length + ' left for a decision</summary><ul>' + d.needsLook.map(x => '<li><b>' + esc(x.path) + '</b> · ' + esc(x.why) + '</li>').join('') + '</ul></details>' : '</p>') : ''
    page.innerHTML = head('Agents', online ? 'Agent conversations in T3 for this project. Busy agents show their latest message and update every few seconds.' : 'T3 isn’t reachable for this folder. The board still works.', p.mobile ? '' : '<button data-a="cleanUp" data-tip="Removes agent workspaces whose work is merged into the main version, have no uncommitted files and weren’t used for a few days. Linked art folders are left alone.">Clean up workspaces</button>') + '<p class="sub agentsTidy">' + esc(tidy) + '</p>' + disk + '<div class="list">' + rows.map(x => '<div class="row"><a class="item" target="_blank" rel="noopener" href="' + esc(x.link) + '">' + (x.picture ? '<span class="rowShot">' + mediaTag(x.picture, x.picture.src, false) + '</span>' : '') + '<i class="dot' + (x.state === 'working' ? ' live' : '') + '" style="--c:' + (busy(x) ? colors[3] : colors[0]) + '"></i><div><h3>' + esc(x.title) + (x.link === p.coordinator ? ' <span class="tag" style="--c:#ade3bd" data-tip="Plans the work, starts the agents and merges approved work.">Coordinator</span>' : '') + '</h3>' + (busy(x) ? '<p class="liveLine">' + esc(x.activity || (x.state === 'waiting' ? 'Waiting for your answer.' : 'Working…')) + '</p><p class="liveMeta">' + esc(liveMeta(x)) + '</p>' : '<p>' + esc([x.remoteMachine ? 'On ' + x.remoteMachine : x.model, x.updatedAt && 'Last active ' + ago(x.updatedAt)].filter(Boolean).join(' · ')) + '</p>') + '</div>' + badge(agentBadges[x.state] || agentBadges.unknown) + ' ↗</a>' + (p.tasks.some(t => t.link === x.link) ? '<button data-a="linked" data-id="' + agents.indexOf(x) + '" data-tip="Open the task this agent works on.">View task</button>' : '<button data-a="track" data-id="' + agents.indexOf(x) + '" data-tip="Makes a new task linked to this conversation.">＋ Add to board</button>') + '</div>').join('') + '</div>'
}

function specialists(question = '', doc = '') {
    const epoch = ++run
    page.innerHTML = head('Specialists', 'Choose a role and review the project excerpts before sending.') + '<div class="box"><label>Specialty<select id="role">' + opts(Object.keys(cfg.roles)) + '</select></label><p id="desc"></p><label>Feature question<textarea id="question" rows="4" placeholder="How should ally defence work in a timed scenario?">' + esc(question) + '</textarea></label>' + btn('brief', 'Find project context', 'primary') + '<div id="brief"></div></div>'
    const role = $('#role')

    function reset() {
        $('#desc').textContent = cfg.roles[role.value];
        $('#brief').innerHTML = ''
    }
    role.onchange = reset;
    $('#question').oninput = reset;
    reset()
    $('[data-a=brief]').onclick = async () => {
        const q = $('#question').value,
            selected = role.value
        const d = await api(url('/brief'), {
            role: selected,
            question: q,
            doc
        })
        if (epoch !== run || role.value !== selected || q !== $('#question').value) return
        $('#brief').innerHTML = '<label>Editable brief · ' + d.sources.length + ' sources<textarea rows="12" id="prompt">' + esc(d.prompt) + '</textarea></label><div class="row">' + btn('copy', 'Copy for T3') + (d.claude ? btn('send', 'Send to Claude', 'primary') : '') + '</div><p>Only Send to Claude uses your Claude Code account. It sends the edited brief and can incur usage charges. Tools are disabled.</p><pre id="answer"></pre>'
    }
}
document.addEventListener('click', async e => {
    const b = e.target.closest('[data-a]');
    if (!b) return
    const {
        a,
        id
    } = b.dataset
    switch (a) {
        case 'go':
            go(+id);
            break
        case 'verify': {
            const commit = JSON.parse(id)
            edit('', 2, {
                ms: '',
                title: ('Verify ' + commit.title).slice(0, 160),
                notes: 'Revision ' + commit.sha + ' · ' + commit.date + '\n\nAcceptance check\n\nBuild, seed and evidence\n\nResult'
            })
            break
        }
        case 'report':
            openReport(reports.find(r => r.id === id));
            break
        case 'origin': {
            const current = p
            if (!reports.some(x => x.id === id)) await loadReports()
            if (p !== current) return
            openReport(reports.find(x => x.id === id))
            break
        }
        case 'triage':
            triage(reports.find(r => r.id === id));
            break
        case 'evidence':
            modal.close();
            tab = 3;
            nav();
            search.value = '';
            read(id);
            break
        case 'cleanUp': {
            b.disabled = true
            b.textContent = 'Cleaning up…'
            try {
                const r = await api(url('/cleanup'), {})
                if (r.off) warn('Cleanup is turned off for this project (cleanupDays in sources.json).')
                else warn(r.problem || (r.removed.length ? 'Removed ' + r.removed.length + (r.removed.length === 1 ? ' workspace' : ' workspaces') + ', freed ' + (r.freed / 1e9).toFixed(1) + ' GB.' : 'Nothing to remove yet.') + (r.archive ? ' Asked your coordinator to archive ' + r.archive + ' finished chats.' : ''))
                if (!r.off && !r.problem) p.lastCleanup = {
                    date: new Date().toISOString(),
                    removed: r.removed.length,
                    freed: r.freed,
                    archive: r.archive
                }
                agentView()
            } finally {
                b.disabled = false
                b.textContent = 'Clean up workspaces'
            }
            break
        }
        case 'track': {
            const x = agents[+id];
            await save({
                title: x.title.slice(0, 200),
                owner: x.title.slice(0, 200),
                notes: 'Added from an agent conversation in T3.',
                lane: ['working', 'waiting'].includes(x.state) ? 'In progress' : x.state === 'finished' || x.state === 'stopped' ? 'Review' : 'Backlog',
                link: x.link,
                ms: ''
            });
            poll()
            break
        }
        case 'linkAgent': {
            const link = b.closest('.linkPick').querySelector('select').value
            if (!link) {
                warn('Choose a conversation first.')
                break
            }
            const res = await api(url('/link/' + id), {
                link
            })
            Object.assign(p, res)
            const inDialog = modal.open
            go(tab)
            await poll()
            if (inDialog && tab !== 12) edit(id)
            break
        }
        case 'unlinkAgent':
            if (!confirm('Disconnect this agent conversation from the task? The conversation stays in T3.')) break
            Object.assign(p, await api(url('/link/' + id), {
                link: ''
            }))
            const wasOpen = modal.open
            go(tab)
            await poll()
            if (wasOpen && tab !== 12) edit(id)
            break
        case 'startFor': {
            const t = p.tasks.find(x => x.id === id)
            if (t) previewLaunch(t, 'implementation', '', !!t.link)
            break
        }
        case 'sendNotes':
            openReview(id, true)
            break
        case 'linkFor':
            edit(id)
            modal.querySelector('details.linkAgent')?.setAttribute('open', '')
            break
        case 'laterStages':
            laterOpen = true
            board()
            break
        case 'moreDone':
            doneOpen = true
            board()
            break
        case 'linked':
            edit(p.tasks.find(t => t.link === agents[+id].link).id);
            break
        case 'agents':
            go(5);
            break
        case 'close':
            modal.close();
            break
        case 'new':
            newProject();
            break
        case 'connect':
            newProject(true);
            break
        case 'add':
            edit('', id);
            break
        case 'edit': {
            // On the board, a card waiting for your decision opens its review.
            const t = p.tasks.find(x => x.id === id)
            if (b.classList.contains('card') && t && stage(t) === 'Review') openReview(id)
            else edit(id);
            break
        }
        case 'delete':
            if (confirm('Delete this local task?')) save({
                action: 'delete',
                id
            });
            break
        case 'milestone':
            form('New milestone', input('Name', 'ms'), 'Create', d => save({
                ...d,
                action: 'milestone'
            }));
            break
        case 'filter':
            filter = id;
            owner = '';
            go(0);
            break
        case 'doc':
            tab = 3;
            nav();
            search.value = '';
            read(...JSON.parse(id));
            break
        case 'jump':
            document.querySelectorAll('article h2,article h3')[+id].scrollIntoView();
            break
        case 'image':
            viewShot(id);
            break
        case 'step':
            stepShot(+id);
            break
        case 'star':
            star(id, b);
            break
        case 'pin':
            compareLeft = viewerFile;
            modal.close();
            showPinned();
            if (!$('#comparison')) go(4);
            break
        case 'unpin':
            compareLeft = '';
            if (modal.open) viewShot(viewerFile);
            showPinned();
            break
        case 'fromFile':
            fromFile(id);
            break
        case 'collection':
            openCollection(id);
            break
        case 'startJournal':
            edit('', 0, {
                title: 'Start the development journal',
                notes: 'Use the dev-journal skill: backfill docs/journal from the devlog, decisions, merged PRs and the best screenshots (chapter 0 and one entry per milestone and turning point), then keep it current after merges, playtests and releases.\n\nHow to verify it\nThe Library shows the story with cover images.'
            });
            break
        case 'folderShots':
            libraryState.shots = {
                group: '',
                q: id + '/'
            };
            go(4);
            break
        case 'copyFile':
            await navigator.clipboard.writeText((reviewFile(id) ? p.reviewPath : p.path) + '/' + id);
            warn('Path copied');
            break
        case 'copyBrief':
            await navigator.clipboard.writeText($('#launchPrompt').value);
            b.textContent = 'Copied ✓'
            setTimeout(() => b.isConnected && (b.textContent = 'Copy instructions'), 2000)
            break
        case 'launch':
            dispatchTask(b, 'start');
            break
        case 'resolve':
            dispatchTask(b, 'resolve');
            break
        case 'clearLaunch':
            dispatchTask(b, 'clear');
            break
        case 'more':
            visible += 36
            if (search.value) $('#results').innerHTML = thumbs(resultImages)
            else $('#files').innerHTML = thumbs(imageSet)
            break
        case 'query':
        case 'consult': {
            let q = search.value;
            tab = 6;
            nav();
            search.value = '';
            specialists(q, a === 'consult' ? selectedDoc : '');
            break
        }
        case 'copy':
            await navigator.clipboard.writeText($('#prompt').value);
            warn('Brief copied');
            break
        case 'send': {
            const out = $('#answer');
            b.disabled = true;
            out.textContent = 'Waiting for Claude…';
            try {
                out.textContent = (await api(url('/ask'), {
                    prompt: $('#prompt').value
                })).answer
            } catch (err) {
                out.textContent = err.message
            } finally {
                b.disabled = false
            }
            break
        }
    }
})
$('#new').onclick = () => newProject();
$('#projects').onchange = e => load(e.target.value)
$('#ask').onclick = () => go(6);
$('#refresh').onclick = () => p ? load(p.id, true) : init()
search.oninput = () => {
    clearTimeout(timer);
    visible = 36;
    ++run;
    if (p) timer = setTimeout(find, 260)
}
document.onkeydown = e => {
    if (e.ctrlKey && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        search.focus();
        search.select()
    }
    if (e.key === 'Escape' && !modal.open && search.value) go(tab)
}
window.addEventListener("DOMContentLoaded", () => start())
async function openUnrealSetup() {
    const endpoint = url('/unreal'), project = p
    const state = await api(endpoint)
    if (p !== project) return
    const module = state.config.module || project.name.replace(/[^A-Za-z0-9_]/g,'')
    const driveKey = 'unreal-drive-'+project.id, titlesKey = 'fab-titles-'+project.id
    const titles = localStorage.getItem(titlesKey) ?? state.titles.join('\n')
    const action = (id,label) => '<button type="button" data-ue="'+id+'">'+label+'</button>'
    pop('Unreal setup', '<p>'+esc(project.path)+'</p><div id="uePanel">'+
        (state.config.module ?
            '<p>UE '+esc(state.config.engine)+' · '+esc(module)+'. Close this project in Unreal before importing. Other projects can stay open.</p>'+
            action('build','Build editor target')+'<p>Build only trusted projects. Unreal runs the project’s local build rules.</p>'+
            '<h3>Project assets</h3>'+input('Exact Fab titles, one per line','titles',titles,5)+
            '<p>Optional <a target="_blank" rel="noopener" href="https://github.com/Fobal/fab-downloader">Fab Downloader</a> uses an independent Epic sign-in. Download uses uv and your existing session. No purchases or plugin installs. Local import reads private/Fab/&lt;pack&gt;/Content and keeps originals.</p>'+
            '<div class="tools">'+action('signin','Open Fab Downloader to sign in')+action('download','Download and import')+action('import','Import staged packs')+'</div>'+
            '<h3>Private pack storage</h3>'+input('Mounted Drive parent folder','drive',localStorage.getItem(driveKey)||state.drive||'')+
            '<p>Uses '+esc(module)+'-ThirdParty. Archive only content you may store there. Restore verifies SHA-256. Existing conflicting packs are preserved.</p>'+
            '<div class="tools">'+action('prepare','Create folder')+action('archive','Archive packs')+action('restore','Restore packs')+action('sync','Download, import and archive')+'</div>'
            : '<p>Create a fresh UE 5.8 C++ project with Git LFS and separate studio and vendor content. Existing Unreal projects are left alone.</p>'+input('C++ module name','module',module)+action('setup','Create Unreal project'))+
        '<button type="button" hidden data-ue="cancel">Cancel sign-in wait</button><pre id="ueProgress" role="status" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre></div>',true)
    const panel = $('#uePanel'), status = $('#ueProgress')
    const show = job => {
        status.textContent = job.message ? (job.running?'Working… ':job.ok?'Completed · ':'Needs attention · ')+job.message : ''
        status.className = job.ok===false ? 'danger' : ''
        panel.querySelectorAll('button').forEach(button=>{
            if (button.dataset.ue==='cancel') button.hidden=!job.waiting
            button.disabled=!!job.running && !(job.waiting && ['cancel','signin'].includes(button.dataset.ue))
        })
        if (job.running) setTimeout(async()=>{
            if (!panel.isConnected || !modal.open) return
            const next = await api(endpoint)
            if (!panel.isConnected || !modal.open) return
            if (next.config.module && !state.config.module && !next.job.running) return openUnrealSetup()
            show(next.job)
        },1500)
    }
    panel.onclick=async e=>{
        const op=e.target.dataset.ue
        if (!op) return
        const value=name=>panel.querySelector('[name="'+name+'"]')?.value.trim()||''
        const data={action:op,module:value('module'),drive:value('drive'),titles:value('titles')}
        if (state.config.module) {
            localStorage.setItem(driveKey,data.drive)
            localStorage.setItem(titlesKey,data.titles)
        }
        panel.querySelectorAll('button').forEach(button=>button.disabled=true)
        try {
            await api(endpoint,data)
            const fresh=await api(endpoint)
            if (fresh.config.module && !state.config.module && !fresh.job.running) return openUnrealSetup()
            show(op==='signin' && !fresh.job.running ? {ok:true,message:'Sign in using Fab Downloader, then close it and choose Download and import.'} : fresh.job)
        } catch (error) {show({ok:false,message:error.message})}
    }
    show(state.job)
}
