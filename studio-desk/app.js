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
const tabs = ['Task board', 'Milestones', 'Game design', 'Documents', 'Screenshots', 'T3 agents', 'Specialists', 'Playtests', 'Changes', 'Verification', 'Visual history', 'Releases', 'Reviews', 'Overview', 'Live overview', 'Feedback', 'Sessions', 'Replays', 'Performance', 'Crashes'],
    colors = ['#a3afbf', '#8fbaff', '#e9bf78', '#8bd7a7']
let cfg, p, tab = 0,
    agents = [],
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
const api = (route, data) => fetch(route, data ? {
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

function warn(message) {
    if (modal.open) {
        $('#err').textContent = message;
        return
    }
    $('#toast').textContent = message;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => $('#toast').textContent = '', 5000)
}
window.onunhandledrejection = e => warn(e.reason.message)
$('#glass').innerHTML = icon(7)

function pop(t, body, wide = false) {
    modal.className = wide ? 'wide' : '';
    modal.innerHTML = '<div class="heading"><h2>' + esc(t) + '</h2>' + btn('close', '✕', 'plain') + '</div><p class="danger" id="err"></p>' + body;
    if (!modal.open) modal.showModal();
    modal.scrollTop = 0
}
async function init(id) {
    cfg = await api('/api/projects')
    id = id || localStorage.project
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
    p = data;
    resetLibrary();
    localStorage.project = p.id;
    agents = [];
    owner = filter = selectedDoc = '';
    online = null;
    $('#projects').title = p.path
    document.body.classList.toggle('phone', p.mobile)
    $('#local').textContent = p.mobile ? 'PRIVATE COMPANION' : 'LOCAL WORKSPACE'
    if (!refresh) stopTour()
    const requested = firstLoad && new URLSearchParams(location.search).get('review')
    const pick = requested && p.tasks.find(t => t.code === requested)
    if (pick) openReview(pick.id)
    else go(refresh ? tab : firstLoad && location.hash && tabs[Number(location.hash.slice(1))] ? Number(location.hash.slice(1)) : 13)
    poll()
}
async function poll() {
    if (!p) return
    let epoch = ++agentEpoch,
        r = await api(url('/agents'))
    if (epoch !== agentEpoch) return
    agents = r.rows;
    online = r.online
    let live = agents.filter(x => x.status === 'running')
    $('#activity').innerHTML = '<small>T3 · ' + (online ? live.length + ' running' : 'offline') + '</small>' + live.slice(0, 4).map(x => btn('agents', '<i class="dot"></i><span class="truncate">' + esc(x.title) + '</span>')).join('')
    if (tab === 5 && !search.value) agentView()
    if (tab === 13) updateCounts()
    showStatuses()
}

function nav() {
    const sections = {
        'Studio': [13],
        'Production': [0, 1, 12],
        'Library': [2, 3, 4],
        'Playtesting': p.dashboard ? [7, 14, 15, 16, 17, 18, 19] : [7],
        'Team': p.mobile ? [5] : [5, 6],
        'Delivery': [8, 9, 10, 11]
    }
    $('#jumpSection').innerHTML = Object.entries(sections).map(([group, ids]) => '<optgroup label="' + group + '">' + ids.map(i => '<option value="' + i + '" ' + (tab === i ? 'selected' : '') + '>' + (i === 7 ? 'Local reports' : tabs[i]) + '</option>').join('') + '</optgroup>').join('')
    $('#jumpSection').onchange = e => go(+e.target.value)
    $('#nav').innerHTML = Object.entries(sections).map(([name, ids]) => '<small>' + name + '</small>' + ids.map(i => btn('go', icon([0, 8, 7, 5, 11, 1, 9][i - 13] ?? i) + (i === 7 ? 'Local reports' : tabs[i]), i === tab ? 'active' : '', i)).join('')).join('')
}

function go(i) {
    if (!p) return newProject()
    if ((i >= 14 && !p.dashboard) || (p.mobile && i === 6)) i = 13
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
    [board, milestones, () => gdd ? read(gdd) : page.innerHTML = head('Game design', 'Add docs/gdd.md in your project and refresh.'), docs, gallery, agentView, specialists, inbox, changes, verification, visualHistory, releases, reviews, home, ...channels.map((x, j) => () => live(j))][i]()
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
        cover = t.attachments?.find(f => isImage(f) && p.images.includes(f)) || covers[code] && p.images.find(x => x.includes(covers[code]))
    return '<button class="card" draggable="true" data-a="edit" data-id="' + t.id + '">' + (cover ? '<img loading="lazy" draggable="false" alt="" src="' + pic(cover) + '">' : '') + '<span class="tag" style="--c:' + colors[cfg.lanes.indexOf(t.lane)] + '">' + esc(code || t.ms || 'Task') + '</span><h3>' + esc(t.title) + '</h3><div class="meta"><span class="truncate">' + icon(5) + esc(t.owner || t.area || (t.report ? 'Playtest' : 'Unassigned')) + '</span>' + (t.link ? '<span class="badge" data-thread="' + esc(t.link) + '">' + esc(agents.find(x => x.link === t.link)?.status || 'Linked') + '</span>' : t.launch ? 'Check T3' : t.attachments?.length ? 'Files · ' + t.attachments.length : t.source ? icon(3) : '') + '</div></button>'
}

function showStatuses() {
    for (const node of document.querySelectorAll('[data-thread]')) {
        const t = agents.find(x => x.link === node.dataset.thread)
        node.textContent = t?.status || 'Linked'
    }
}

function board() {
    const tasks = p.tasks.filter(t => (!filter || t.ms === filter) && (!owner || t.owner === owner))
    const done = tasks.filter(x => x.lane === 'Done').length
    page.innerHTML = head('Task board', p.name + '  /  ' + tasks.length + ' tasks' + (p.baseline ? '  ·  Reviewed at ' + p.baseline : ''), '<div class="row">' + (p.docs.includes('docs/production.md') ? btn('evidence', 'Source', '', 'docs/production.md') : '') + btn('add', '＋ New task', 'primary') + '</div>') +
        (p.warning ? '<p class="note">' + esc(p.warning) + '</p>' : '') +
        '<div class="tools"><select id="ms" aria-label="Milestone filter"><option value="">All milestones</option>' + opts(p.milestones, filter) + '</select><select id="who" aria-label="Owner filter"><option value="">All owners</option>' + opts([...new Set(p.tasks.map(t => t.owner).filter(Boolean))], owner) + '</select><div class="spacer"></div><span class="sub">' + done + ' of ' + tasks.length + ' complete</span><div class="progress"><i style="width:' + 100 * done / (tasks.length || 1) + '%"></i></div></div>' +
        '<div class="board">' + cfg.lanes.map((lane, i) => {
            const a = tasks.filter(t => t.lane === lane);
            return '<section class="lane" data-lane="' + i + '"><div class="lanehead"><i class="dot" style="--c:' + colors[i] + '"></i>' + lane + '<span class="badge">' + a.length + '</span><div class="spacer"></div>' + btn('add', '＋', 'plain', i) + '</div>' + a.map(t => card(t) + (i === 2 ? btn('guided', esc(reviewStatus(t)) + ' →', 'reviewCard', t.id) : '')).join('') + '</section>'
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
            let t = p.tasks.find(t => t.id === e.dataTransfer.getData('text/plain'));
            if (t) save({
                ...t,
                lane: cfg.lanes[+l.dataset.lane]
            })
        }
    })
}
document.ondragstart = e => {
    const b = e.target.closest('[draggable=true]');
    if (b) e.dataTransfer.setData('text/plain', b.dataset.id)
}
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
    go(tab === 1 ? 1 : tab === 7 && !$('#channel') ? 7 : 0)
    if (launchAfter) await previewLaunch(saved)
}
const input = (title, key, value = '', multi = false) => '<label>' + title + (multi ? '<textarea rows="' + multi + '" name="' + key + '">' + esc(value) + '</textarea>' : '<input name="' + key + '" value="' + esc(value) + '">') + '</label>'

function form(title, fields, submit, handler) {
    pop(title, '<form>' + fields + '<div class="row"><button class="primary">' + submit + '</button></div></form>')
    $('form').onsubmit = async e => {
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
    const v = draft && draft.rev === p.rev ? {
        ...t,
        ...draft.fields
    } : t
    const files = [...(v.attachments || [])]
    const evidence = t.evidence || t.source
    const code = t.code || 'Task'
    const linked = t.link ? '<a target="_blank" rel="noopener" href="' + esc(t.link) + '">Open linked T3 thread ↗</a>' : ''
    let info = ''
    if (t.baseline && ['lane', 'title', 'notes'].some(k => t.baseline[k] !== t[k])) {
        info = '<details><summary>Local changes · source status ' + esc(t.baseline.lane) + '</summary><p>' + esc(t.baseline.title) + '</p><p>' + esc(t.baseline.notes) + '</p><button type="button" id="restore">Use source values</button></details>'
    }
    const source = evidence ? '<div class="evidence">' + icon(3) + ' <span>' + esc(evidence) + '</span>' + (p.docs.includes(evidence) ? '<button type="button" data-a="evidence" data-id="' + esc(evidence) + '">Read</button>' : '') + '</div>' : ''
    form(id ? 'Task details' : 'New task',
        '<div class="row"><span class="tag" style="--c:' + colors[cfg.lanes.indexOf(t.lane)] + '">' + esc(code) + '</span><span class="sub">' + esc(t.area || (t.report ? 'Playtest feedback' : 'Local task')) + '</span></div>' +
        input('Title', 'title', v.title) +
        '<div class="fields"><label>Status<select name="lane">' + opts(cfg.lanes, v.lane) + '</select></label><label>Owner<input list="owners" name="owner" placeholder="Unassigned" value="' + esc(v.owner) + '"></label></div>' +
        '<datalist id="owners">' + opts([...Object.keys(cfg.roles), ...agents.map(x => x.title)]) + '</datalist>' +
        '<label>Milestone<select name="ms"><option value="">None</option>' + opts(p.milestones, v.ms) + '</select></label>' +
        input('Notes and acceptance criteria', 'notes', v.notes, 5) +
        '<div class="context">' + source + linked + info +
        (t.report ? '<button type="button" data-a="origin" data-id="' + esc(t.report) + '">View report</button>' : '') +
        '<p id="draft"></p></div>',
        'Save task', async (d, b) => {
            await save({
                ...d,
                id,
                report: t.report,
                attachments: files
            }, b.id === "prepare");
            sessionStorage.removeItem(draftKey)
        })
    if (id) {
        const access = document.createElement('button')
        access.type = 'button'
        access.textContent = 'Delivery · review, test and approve'
        access.onclick = () => $('#draft').textContent ? warn('Save your task before opening delivery.') : taskDelivery(t)
        const guided = document.createElement('button')
        guided.type = 'button'
        guided.textContent = 'Guided review'
        guided.className = 'primary'
        guided.onclick = () => $('#draft').textContent ? warn('Save your task before reviewing.') : openReview(t.id)
        $('.context').append(guided, access)
    }
    modal.classList.add('editor')
    const f = $('form')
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
    const footer = $('form .row:last-child')
    footer.classList.add('footer')
    footer.insertAdjacentHTML('afterbegin', (id ? '<button type="button" class="danger plain" data-a="delete" data-id="' + id + '">Delete</button>' : '') + '<div class="spacer"></div><button type="button" id="discard">Cancel</button>')
    $('#discard').onclick = () => {
        sessionStorage.removeItem(draftKey);
        modal.close()
    }
    if (v !== t) $('#draft').textContent = 'Draft restored. Cancel discards it.'
    if (!t.link) footer.querySelector('.primary').insertAdjacentHTML('beforebegin', '<button id="prepare" type="submit" title="Save and review the brief before starting a T3 agent">Save &amp; launch…</button>')
    attachmentControls(f, files, () => f.oninput())
    f.oninput = () => {
        sessionStorage.setItem(draftKey, JSON.stringify({
            rev: p.rev,
            fields: {
                ...Object.fromEntries(new FormData(f)),
                attachments: files
            }
        }));
        $('#draft').textContent = 'Draft kept in this tab. Cancel discards it.'
    }
    if ($('#restore')) $('#restore').onclick = () => {
        for (const k of ['title', 'lane', 'notes', 'ms']) f.elements[k].value = t.baseline[k];
        f.oninput()
    }
    modal.scrollTop = 0
}
let reports = [],
    reportFilter = '',
    inboxEpoch = 0
const reportUrl = (key, large = false) => url('/feedback/' + encodeURIComponent(key) + (large ? '?full=1' : ''))

function openReport(r) {
    const t = p.tasks.find(x => x.report === r.id)
    pop('Playtest report', '<p>' + esc([r.source, r.category, r.date, r.build, r.map, r.clock, r.seed && 'Seed ' + r.seed].filter(Boolean).join(' · ')) + '</p><pre>' + esc(r.message) + '</pre>' +
        (r.shot ? '<a href="' + reportUrl(r.id, true) + '" target="_blank" rel="noopener"><img src="' + reportUrl(r.id, true) + '" alt="Playtest screenshot"></a>' : '<p>Screenshot unavailable</p>') +
        (r.lead ? '<h3>Recorded follow-up</h3><pre>' + esc(r.lead) + '</pre>' : '') +
        (t ? btn('edit', 'Open task · ' + esc(t.lane), 'primary', t.id) : btn('triage', 'Create task', 'primary', r.id)) +
        (t ? btn('guided', 'Review fix', '', t.id) : '') +
        '<section class="reviewBlock"><h3>Local triage</h3><label>Linked task<select id="reportTask"><option value="">No linked task</option>' + p.tasks.filter(x => !x.report || x === t).map(x => '<option value="' + esc(x.id) + '" ' + (x === t ? 'selected' : '') + '>' + esc(x.title) + '</option>').join('') + '</select></label><select aria-label="Report state" id="reportState">' + opts(triageStates, reportStatus(r)) + '</select><textarea id="triageNote" rows="3" maxlength="1600" placeholder="Reproduction, fix or retest evidence">' + esc(p.triage?.[r.id]?.note || '') + '</textarea><button id="saveTriage">Save triage</button></section>')
    const project = p
    $('#saveTriage').onclick = async () => {
        const res = await api(url('/triage'), {
            id: r.id,
            rev: p.rev,
            status: $('#reportState').value,
            task: $('#reportTask').value,
            note: $('#triageNote').value
        })
        if (project !== p) return
        Object.assign(p, res)
        modal.close()
        if (tab === 7 && $('#inbox')) inbox()
        warn('Triage saved locally.')
    }
}

function triage(r) {
    const existing = p.tasks.find(x => x.report === r.id)
    if (existing) return edit(existing.id)
    const details = r.details || [r.date, r.build, r.map, r.clock, r.seed && 'Seed ' + r.seed].filter(Boolean).join(' · ')
    edit('', 0, {
        ms: '',
        report: r.id,
        title: (r.message || 'Playtest feedback').slice(0, 104),
        notes: [r.message, details, r.lead, p.triage?.[r.id]?.note, 'Verify on a current build and record the result.'].filter(Boolean).join('\n\n')
    })
}

const channels = ['playtest.overview', 'playtest.feedback', 'playtest.sessions', 'playtest.replays', 'playtest.performance', 'sentry.crashes']

function live(j = 1) {
    if (!p.dashboard) return
    page.innerHTML = head(tabs[14 + j], 'Live playtesting', btn('go', 'Local reports', '', 7)) +
        '<iframe id="channel" title="' + tabs[14 + j] + '" sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-downloads" src="' + p.dashboard + '/index.html#/' + encodeURIComponent(p.dashboardSlug || 'default') + '/' + channels[j] + '"></iframe>'
}
window.addEventListener('message', e => {
    if (!p?.dashboard || e.origin !== p.dashboard || e.source !== $('#channel')?.contentWindow || modal.open) return
    const r = e.data
    if (r?.kind === 'zoom' && typeof r.open === 'boolean') {
        $('#channel').classList.toggle('viewingImage', r.open)
        return
    }
    if (r?.kind === 'size' && Number.isFinite(r.height)) {
        $('#channel').style.height = Math.min(60000, Math.max(520, r.height + 12)) + 'px'
        return
    }
    if (r?.kind === 'route' && channels.includes(r.module)) {
        tab = 14 + channels.indexOf(r.module)
        history.replaceState(null, '', '#' + tab)
        nav()
        $('#page h1').textContent = tabs[tab]
        return
    }
    if (r?.kind === 'feedback' && typeof r.id === 'string' && r.id.length <= 120 && typeof r.message === 'string' && typeof r.details === 'string')
        triage({
            ...r,
            message: r.message.slice(0, 4000),
            details: r.details.slice(0, 500)
        })
})
const triageStates = ['New', 'Investigating', 'Retest', 'Resolved', 'Duplicate', 'Archived']
const reportStatus = r => p.triage?.[r.id]?.status || (r.source === 'Archive' ? 'Archived' : 'New')
let inboxState = '',
    inboxProject = '',
    inboxCategory = '',
    inboxBuild = '',
    inboxTracked = 0
async function inbox() {
    if (inboxProject !== p.id) {
        inboxProject = p.id;
        inboxState = inboxCategory = inboxBuild = '';
        inboxTracked = 0
    }
    const token = ++inboxEpoch,
        current = p
    page.innerHTML = head('Playtests', 'Reading local and archived feedback…')
    const res = await api(url('/feedback?refresh=1'))
    if (current !== p || tab !== 7 || token !== inboxEpoch || search.value) return
    reports = res.rows
    page.innerHTML = head('Local reports', reports.length + ' reports · game, preview builds and archive' + (res.skipped ? ' · ' + res.skipped + ' unreadable' : ''), p.dashboard ? btn('live', 'Live channels', 'primary') : '') +
        '<div class="triageBar">' + ['', ...triageStates].map(x => btn('stateFilter', (x || 'All') + ' <b>' + reports.filter(r => !x || (reportStatus(r)) === x).length + '</b>', x === inboxState ? 'chosen' : '', x)).join('') + '</div><div class="tools inboxFilters"><select id="reportBuild" aria-label="Build"><option value="">All builds</option>' + opts([...new Set(reports.map(r => r.build).filter(Boolean))], inboxBuild) + '</select><input type="search" id="reportQuery" placeholder="Search reports, seed, build" value="' + esc(reportFilter) + '"><select id="category"><option value="">All categories</option>' + opts([...new Set(reports.map(x => x.category))], inboxCategory) + '</select><select id="tracked"><option>All reports</option><option>With task</option><option>Without task</option></select></div><div class="list" id="inbox"></div>'

    $('#tracked').selectedIndex = inboxTracked
    for (const button of document.querySelectorAll('.triageBar button')) button.onclick = () => {
        inboxState = button.dataset.id
        for (const el of document.querySelectorAll('.triageBar button')) el.classList.toggle('chosen', el === button)
        draw()
    }

    function draw() {
        inboxCategory = $('#category').value
        inboxTracked = $('#tracked').selectedIndex
        inboxBuild = $('#reportBuild').value
        reportFilter = $('#reportQuery').value
        const category = $('#category').value,
            tracked = $('#tracked').selectedIndex
        $('#inbox').innerHTML = reports.map(r => {
            const t = p.tasks.find(x => x.report === r.id)
            const status = reportStatus(r)
            if ((inboxState && status !== inboxState) || (inboxBuild && inboxBuild !== r.build)) return ''
            if ((category && category !== r.category) || (tracked === 1 && !t) || (tracked === 2 && t) || ![...Object.values(r), p.triage?.[r.id]?.note].join(' ').toLowerCase().includes(reportFilter.toLowerCase())) return ''
            return btn('report', (r.shot ? '<img loading="lazy" src="' + reportUrl(r.id) + '" alt="">' : '<span class="noimg">No image</span>') +
                '<div><p>' + esc([r.date.slice(0, 10), r.category, r.build, r.map, r.clock].filter(Boolean).join(' · ')) + '</p><h3>' + esc(r.message.slice(0, 155)) + '</h3><p>' + esc(p.triage?.[r.id]?.note || r.lead || r.source) + '</p></div><span class="badge">' + esc(t ? status + ' · ' + t.lane : status) + '</span>', 'item feedback', r.id)
        }).join('') || '<p>No matching reports. Captures appear in Saved/Playtest/Feedback or docs/playtest/reports.</p>'
    }
    $('#reportQuery').oninput = draw;
    $('#reportBuild').onchange = $('#category').onchange = draw;
    $('#tracked').onchange = draw;
    draw()
}

function milestones() {
    page.innerHTML = head('Milestones', 'Select a milestone to open its board. Refresh reconciles reviewed rows and keeps local edits.', btn('milestone', '＋ Milestone', 'primary')) + '<div class="list">' + p.milestones.map(m => {
        let a = p.tasks.filter(t => t.ms === m),
            done = a.filter(t => t.lane === 'Done').length
        return btn('filter', icon(1) + '<div><h3>' + esc(m) + '</h3><p>' + done + ' / ' + a.length + ' tasks complete</p></div><div class="progress"><i style="width:' + 100 * done / (a.length || 1) + '%"></i></div>', 'item', m)
    }).join('') + '</div>'
}

function newProject(existing = false) {
    form(existing ? 'Connect a project' : 'Start a game', input('Project name', 'name') + (existing ? input('Absolute path to local project folder', 'path') + '<p>Reads Markdown and screenshots. Board edits stay local to Studio Desk.</p>' : input('What is the player fantasy?', 'idea', '', 2) + input('What does the player do repeatedly?', 'loop', '', 2) + input('References and what to learn from them', 'refs', '', 2) + input('First playable scope and exclusions', 'scope', '', 2) + input('Milestones · one per line', 'milestones', 'Prove the core loop\nFirst playable\nVertical slice\nExternal playtest', 4) + (p?.mobile ? '' : input('Unreal 5.8 C++ module (optional, e.g. SkyGame)', 'unreal') + '<label><input type="checkbox" name="privateGithub" value="yes" style="width:auto"> Create a private GitHub repository and push main</label><p>Uses your signed-in GitHub CLI account and the module or project name. Includes the brief and references. Keep private notes and credentials out of these fields.</p>') + '<p>Adds M0 pre-production before your milestones, a draft GDD and coordinator instructions under %LOCALAPPDATA%\\StudioDesk\\Projects. Initializes local Git and LFS when available. No agent starts automatically.</p>'), existing ? 'Connect folder' : 'Create project', async d => {
        let v = await api('/api/projects', d);
        modal.close();
        await init(v.id)
        if (d.unreal) await openUnrealSetup()
        if (v.githubResult) warn(v.githubResult)
    })
    $('form .row:last-child').insertAdjacentHTML('beforeend', '<button type="button" data-a="' + (existing ? 'new' : 'connect') + '">' + (existing ? 'New game' : 'Connect existing folder') + '</button>')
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
    page.innerHTML = head(name.split('/').pop(), name + (p.review && ['docs/gdd.md', 'docs/design.md', 'docs/production.md'].includes(name) ? ' · Review copy · unmerged' : ''), btn('consult', 'Ask about this')) + '<div class="reader"><div class="toc"></div><article>' + r.html + '</article></div>'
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
        row.innerHTML = linked.map(t => btn('edit', '<i class="dot" style="--c:' + colors[cfg.lanes.indexOf(t.lane)] + '"></i>' + esc(t.code + ' · ' + t.title) + ' <span>' + esc(t.lane) + '</span>', 'relation', t.id)).join('')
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
    const [files, feedback] = await Promise.all([api(url('/find?q=' + encodeURIComponent(q))), api(url('/feedback'))])
    if (token !== run) return
    reports = feedback.rows
    const related = reports.filter(r => Object.values(r).join(' ').toLowerCase().includes(q.toLowerCase()))
    const tasks = p.tasks.filter(t => match([t.title, t.notes, t.owner, t.area, t.ms, t.evidence, ...(t.attachments || [])].join(' ')))
    resultImages = p.images.filter(match);
    imageSet = resultImages
    page.innerHTML = head('Search results', tasks.length + ' tasks · ' + related.length + ' reports · ' + files.length + ' top documents · ' + resultImages.length + ' images', btn('query', 'Ask a specialist')) +
        '<div class="list">' + (tasks.length ? '<h2>Tasks</h2>' + tasks.slice(0, 10).map(t => btn('edit', esc(t.title) + ' · ' + esc(t.lane), 'item', t.id)).join('') : '') +
        (related.length ? '<h2>Playtests</h2>' + related.slice(0, 5).map(r => btn('report', esc(r.date.slice(0, 10) + ' · ' + r.message.slice(0, 125)), 'item', r.id)).join('') : '') +
        (files.length ? '<h2>Documents</h2>' + links(files.slice(0, 6)) : '') + (resultImages.length ? '<h2>Screenshots</h2><div id="results">' + thumbs(resultImages) + '</div>' : '') + links(files.slice(6)) + '</div>'
}

function agentView() {
    let rows = agents.slice().sort((a, b) => Number(b.status === 'running') - Number(a.status === 'running'))
    page.innerHTML = head('T3 agents', online ? 'Local T3 threads · unsettled only · refreshes every 30 seconds' : 'T3 unavailable for this folder. The local board is still available.') + '<div class="list">' + rows.map(x => '<div class="row"><a class="item" target="_blank" rel="noopener" href="' + esc(x.link) + '"><i class="dot" style="--c:' + (x.status === 'running' ? colors[3] : colors[0]) + '"></i><div><h3>' + esc(x.title) + '</h3><p>' + esc([x.providerInstanceId, x.model, x.updatedAt && new Date(x.updatedAt).toLocaleString()].filter(Boolean).join(' · ')) + '</p></div><span class="badge">' + esc(x.status || 'No status') + '</span> ↗</a>' + (p.tasks.some(t => t.link === x.link) ? btn('linked', 'View task', '', agents.indexOf(x)) : btn('track', '＋ Track', '', agents.indexOf(x))) + '</div>').join('') + '</div>'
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
            const res = await api(url('/feedback'))
            if (p !== current || !modal.open) return
            reports = res.rows
            const r = reports.find(x => x.id === id)
            if (r) openReport(r)
            else if (p.dashboard) {
                modal.close();
                tab = 7;
                nav();
                go(15)
            } else warn('Report unavailable')
            break
        }
        case 'triage':
            triage(reports.find(r => r.id === id));
            break
        case 'live':
            go(15);
            break
        case 'channel':
            $('#channel').src = p.dashboard + '/index.html#/' + encodeURIComponent(p.dashboardSlug || 'default') + '/' + id;
            break
        case 'evidence':
            modal.close();
            tab = 3;
            nav();
            search.value = '';
            read(id);
            break
        case 'track': {
            const x = agents[+id];
            await save({
                title: x.title.slice(0, 200),
                owner: x.title.slice(0, 200),
                notes: 'Tracked from T3. Board status is managed locally.',
                lane: x.status === 'running' ? 'In progress' : 'Backlog',
                link: x.link,
                ms: ''
            });
            break
        }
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
        case 'edit':
            edit(id);
            break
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
            warn('Brief copied');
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
setInterval(() => {
    if (!document.hidden) poll()
}, 30000)
window.addEventListener("DOMContentLoaded", () => init())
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
