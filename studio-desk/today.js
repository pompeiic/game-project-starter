// Today: play the newest version, see what needs you, tell the coordinator what comes next.

// --- What really waits for you -------------------------------------------------------------
// A short queue shows everything. A long one folds results nobody decided on for a while:
// most were settled in the coordinator's chat long ago.
const QUEUE_MAX = 5,
    QUEUE_DAYS = 3

const steps_of = t => p.tasks.filter(x => x.part === t.id)
const isStep = t => !!t.part && p.tasks.some(x => x.id === t.part)

function readyAt(t) {
    const dates = [t.movedAt, agentStates[t.id]?.updatedAt, ...(t.events || []).filter(e => /^agent |^merge failed/.test(e.kind)).map(e => e.date)]
    return Math.max(0, ...dates.map(x => Date.parse(x) || 0))
}

function reviewSplit() {
    const all = p.tasks.filter(t => stage(t) === 'Review' && !isStep(t)).sort((a, b) => readyAt(b) - readyAt(a))
    if (all.length <= QUEUE_MAX) return {
        fresh: all,
        older: []
    }
    const since = Date.now() - QUEUE_DAYS * 864e5
    const isFresh = t => t.merge?.state === 'failed' || readyAt(t) > since
    return {
        fresh: all.filter(isFresh),
        older: all.filter(t => !isFresh(t))
    }
}

// V11.A, V11.D and V11.K are parts of the same round of work: one line instead of fifteen.
function rounds(tasks) {
    const groups = new Map()
    for (const t of tasks) {
        const key = /^\s*([A-Za-z]{1,4}\d+)(?=[.\s:])/.exec(t.title)?.[1].toUpperCase() || t.id
        groups.set(key, [...(groups.get(key) || []), t])
    }
    return [...groups].map(([key, rows]) => ({
        key,
        rows
    }))
}

function olderList(older, current) {
    if (!older.length) return ''
    const row = t => '<button data-a="guided" data-id="' + esc(t.id) + '" class="' + (t === current ? 'chosen' : '') + '"><span>' + esc(t.title) + '</span></button>'
    return '<details class="older"' + (older.includes(current) ? ' open' : '') + '><summary>Older results · ' + older.length + '</summary>' +
        '<p>Nobody said yes or no to these for ' + QUEUE_DAYS + ' days or more. If you settled them in the chat, close them. Nothing gets deleted or merged.</p>' +
        '<button data-a="closeOlder">Close all ' + older.length + '</button>' +
        rounds(older).map(({
            key,
            rows
        }) => rows.length === 1 ? row(rows[0]) : '<details class="round"' + (rows.includes(current) ? ' open' : '') + '><summary>' + esc(key) + ' · ' + rows.length + ' results</summary><button data-a="closeRound" data-id="' + esc(rows.map(t => t.id).join(' ')) + '">Close these ' + rows.length + '</button>' + rows.map(row).join('') + '</details>').join('') + '</details>'
}

async function closeCards(ids) {
    const project = p
    const send = action => api(url('/tidy'), {
        ids,
        action
    }).then(r => {
        if (project !== p) return
        p.tasks = r.tasks
        p.rev = r.rev
        ids = r.changed
        refreshReviews()
    })
    await send('close')
    toast(ids.length > 1 ? ids.length + ' results closed.' : 'Closed.', 'Undo', () => send('restore'))
}

function refreshReviews() {
    markNav()
    if (search.value) return
    if (tab === 12) reviews()
    if (tab === 0) board()
    if (tab === 13) updateCounts()
}

// --- The page ------------------------------------------------------------------------------
let todayData = null,
    todayNote = ''

// The messages directors send most. One click writes it, nothing is sent until you press Send.
const ASKS = [
    ['What can I test?', 'What is ready for me to test right now? Tell me how to start it, what to look at and what isn’t in yet.'],
    ['When is it done?', 'How far are you, and when will I be able to try it? One or two sentences.'],
    ['Read my playtest notes', 'Please go through my new playtest notes with their screenshots. Group them, tell me in short what you will change, then fix them.'],
    ['Show me before and after', 'Show me a before and after of what you changed, from the camera I play with.']
]

const needRow = (title, why, action) => '<div class="workRow"><div>' + esc(title) + '<p>' + esc(why) + '</p></div>' + action + '</div>'

function needsYou() {
    const {
        fresh,
        older
    } = reviewSplit()
    const rows = shows.open.slice(0, 4).map(x => '<button class="needCard' + (x.blocking ? ' urgent' : '') + '" data-a="openShow" data-id="' + esc(x.id) + '">' + thumbOf(x) + '<span><em>' + esc(showKind(x)) + ' · ' + esc(ago(x.at)) + '</em><b>' + esc(x.question || x.title) + '</b>' + (x.options.length ? '<small>' + x.options.length + ' choices</small>' : '') + '</span></button>')
    const shown = shownCards()
    if (shows.open.length > 4) rows.push(btn('go', 'All ' + shows.open.length + ' from your agents →', 'plain', 12))
    if (coordPending.link === p.coordinator && coordPending.count > 0) rows.push(needRow('Your coordinator has a question', 'Work may wait for your answer.', '<button class="primary" data-a="openCoord">Answer</button>'))
    for (const t of p.tasks) {
        if (agentStates[t.id]?.state === 'waiting' && t.link && t.link !== p.coordinator) rows.push(needRow(t.title, 'This agent has a question', '<a class="btn" target="_blank" rel="noopener" href="' + esc(t.link) + '">Answer in T3 ↗</a>'))
    }
    for (const x of shows.answered.filter(x => !x.sent)) rows.push('<div class="workRow"><div>Your answer hasn’t been sent<p>' + esc(x.title) + '. It is saved.</p></div><button class="primary" data-a="sendAgain" data-id="' + esc(x.id) + '">Try again</button></div>')
    for (const t of fresh.filter(t => !shown.has(t.id)).slice(0, QUEUE_MAX)) rows.push(needRow(t.title, reviewStatus(t), btn('guided', 'Look at it', '', t.id)))
    for (const t of p.tasks) {
        if (t.lane === 'Done' && t.merge?.state === 'waiting') rows.push(needRow(t.title, 'You said yes, but it isn’t in the game yet', btn('guided', 'Add it…', '', t.id)))
        // Notes saved for later: send them to the same agent from the review, or start one.
        // Without news from T3 nobody can say that no one is on it.
        if (online && stage(t) === 'Backlog' && lastDecision(t)?.kind === 'changes' && !lastDecision(t).sent) rows.push(needRow(t.title, 'Your feedback is saved, but no agent has it yet', t.link && ['finished', 'stopped'].includes(agentStates[t.id]?.state) ? '<button data-a="sendNotes" data-id="' + esc(t.id) + '">Send saved feedback</button>' : '<button data-a="startFor" data-id="' + esc(t.id) + '" data-tip="Shows the agent’s instructions first. Nothing starts until you confirm.">Start agent…</button>'))
    }
    const more = fresh.length - QUEUE_MAX
    return (rows.join('') || '<p class="calm">Nothing needs you right now.</p>') +
        (more > 0 ? btn('go', more + ' more to look at →', 'plain', 12) : '') +
        (older.length ? '<div class="workRow quiet"><div>' + older.length + ' older results<p>Probably settled in the chat already.</p></div>' + btn('go', 'Tidy up', '', 12) + '</div>' : '')
}

// Busy agents and their latest message, with or without a task.
function workingItems() {
    if (online === null) return '<p class="calm">Asking T3…</p>'
    if (!online) return '<div class="workRow"><div>Can’t check your agents<p>Your work may still be running.</p></div><button data-a="checkAgain">Check again</button></div>'
    const busy = agents.filter(x => ['working', 'waiting'].includes(x.state)).sort((a, b) => (b.link === p.coordinator) - (a.link === p.coordinator))
    return busy.slice(0, 4).map(x => {
        const t = p.tasks.find(o => o.link === x.link),
            coord = x.link === p.coordinator
        return '<div class="workRow' + (x.picture ? ' withShot' : '') + '">' + (x.picture ? stageTile({
            type: x.picture.type,
            label: ''
        }, x.picture.src).replace('<video ', '<video autoplay ') : '') + '<div>' + (coord ? 'Your coordinator' : esc(t ? t.title : x.title)) + '<p class="liveLine">' + esc(x.activity || (x.state === 'waiting' ? 'Waiting for your answer.' : 'Working…')) + '</p>' + (x.picture?.say ? '<p class="shotSay">' + esc(x.picture.say) + '</p>' : '') + '</div>' + (coord ? '<button data-a="openCoord">Chat</button>' : t ? btn('guided', 'Follow', '', t.id) : '<a class="btn" target="_blank" rel="noopener" href="' + esc(x.link) + '">Open ↗</a>') + '</div>'
    }).join('') + (busy.length > 4 ? btn('go', 'All ' + busy.length + ' agents →', 'plain', 5) : '') || '<p class="calm">' + (p.coordinator ? 'Nobody is working right now.' : 'No agent has started on ' + esc(p.name) + ' yet.') + '</p>'
}

// Notes in the list are written for agents too. Links and code marks don't help here.
const plainNote = t => t.replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/`/g, '')

function playCard(d) {
    if (p.mobile) return '<h2>Play it on your PC</h2><p>The game starts from Studio Desk on your PC.</p>'
    if (!d) return '<h2>Play the game</h2><p>Looking for the newest version…</p>'
    const v = d.version || {},
        list = v.changes || [],
        news = v.new === null || v.new === undefined ? 'Latest changes' : v.new ? v.new + (v.new > 1 ? ' changes' : ' change') + ' since you last played' : 'Nothing new since you last played'
    const tries = (d.wishes?.rows || []).filter(x => x.state.toLowerCase() === 'try it').slice(0, 3)
    const pick = d.last && d.launchers.some(x => x.id === d.last) ? d.last : d.launchers[0]?.id
    return (d.launchers.length ?
            '<div class="playRow"><div><h2>Play the newest version</h2><p>' + esc([v.date && 'Updated ' + ago(v.date), d.played && 'you played ' + ago(d.played)].filter(Boolean).join(' · ')) + '</p></div>' +
            (d.launchers.length > 1 ? '<select id="launcher" aria-label="What to play">' + d.launchers.map(x => '<option value="' + esc(x.id) + '" ' + (x.id === pick ? 'selected' : '') + '>' + esc(x.label) + '</option>').join('') + '</select>' : '') +
            '<button class="primary big" id="playNow" data-tip="Starts the game in its own window, like a double click on ' + esc(pick) + '.">▶ Play</button></div>' :
            '<h2>Nothing to play yet</h2><p>As soon as your agents have a playable version, you start it here with one click.</p><button data-ask="Please put a Play.cmd in the project folder that starts the newest version of the game with a double click, and keep it working.">Ask for it</button>') +
        (d.launchers.length && tries.length ? '<div class="tries"><b>Try this</b><ol>' + tries.map(x => '<li>' + esc(x.wish) + (x.note ? '<small>' + esc(plainNote(x.note)) + '</small>' : '') + '</li>').join('') + '</ol></div>' : '') +
        (list.length ? '<details class="news"' + (v.new ? ' open' : '') + '><summary>' + esc(news) + '</summary><ul>' + list.map(x => '<li>' + esc(x.title) + '</li>').join('') + (v.new > list.length ? '<li class="sub">and ' + (v.new - list.length) + ' more</li>' : '') + '</ul></details>' : '')
}

const healthList = rows => rows.map(x => '<div class="health"><p>' + esc(x.text) + '</p>' + (p.mobile ? '' : '<button data-ask="' + esc(x.ask) + '">Ask to fix it</button>') + '</div>').join('')

// Everything you asked for that isn't finished, from docs/requests.md.
function wishList(w, sent = []) {
    sent = sent.filter(x => !ASKS.some(a => a[1] === x.text))
    if (!w && !sent.length) return ''
    const row = x => '<div class="workRow"><div>' + esc(x.wish) + '<p>' + esc([x.state, x.again && 'asked again', x.days > 1 && x.days + ' days ago', x.note].filter(Boolean).join(' · ')) + '</p></div></div>'
    return '<h2>Your requests</h2>' + (sent.length ? '<div class="queue">' + sent.slice(0, 4).map(x => '<div class="workRow"><div>' + esc(x.text) + '<p>Sent ' + esc(ago(x.at)) + ' · waiting for your coordinator to put it on the list</p></div></div>').join('') + (sent.length > 4 ? '<p class="calm">and ' + (sent.length - 4) + ' more</p>' : '') + '</div>' : '') +
        (w ? '<details class="listFold"><summary>On the list · ' + w.open + ' open</summary><div class="queue">' + (w.rows.map(row).join('') || '<p class="calm">Everything you asked for is done.</p>') + (w.rows.length ? '<button class="plain" data-a="evidence" data-id="' + esc(w.file) + '">' + (w.open > w.rows.length ? 'All ' + w.open + ' requests →' : 'All requests →') + '</button>' : '') + '</div></details>' : '')
}

// Messages you sent that nobody has put on the list yet.
function missedList(d) {
    if (!d.count) return ''
    const ask = 'Some of my messages are not in docs/requests.md yet, the oldest from ' + when(d.rows[0].at) + ' in "' + d.rows[0].chat + '". Use the director-requests skill: read my own messages in all chats since then, add every wish, update "Chats read up to" and tell me what you added.'
    return '<div class="health"><p>' + (d.count > 1 ? d.count + ' of your messages aren’t' : 'One of your messages isn’t') + ' on the list yet:</p><ul>' + d.rows.map(x => '<li>' + esc(x.text) + '</li>').join('') + '</ul>' + (p.mobile ? '' : '<button data-ask="' + esc(ask) + '">Ask to add them</button>') + '</div>'
}

// The newest pictures from work in progress, also when nobody works right now.
function lastShown() {
    const rows = shows.progress.filter(x => x.media.length && Date.now() - Date.parse(x.at) < 2 * 864e5 && !agents.some(a => a.link === x.link && ['working', 'waiting'].includes(a.state))).slice(0, 6)
    if (!rows.length) return ''
    return '<h2>Latest pictures</h2><div class="shownStrip">' + rows.map(x => '<div>' + stageTile({
        ...x.media[0],
        label: ''
    }, showSrc(x, 0)) + '<p>' + esc(x.say || x.title) + '<small>' + esc(ago(x.at)) + '</small></p></div>').join('') + '</div>'
}

function updateCounts() {
    // Only what changed is drawn again, so videos keep playing.
    for (const [id, html] of [['needsYou', needsYou()], ['workingNow', workingItems()], ['autoBox', milestoneLine() + autoCard()], ['pushBox', pushRow()], ['lastShown', lastShown()], ['goalNow', goalNow()]]) {
        const box = $('#' + id)
        if (!box || box.dataset.html === html) continue
        box.dataset.html = html
        box.innerHTML = html
    }
}

// How far the milestone is, readable before any scrolling.
function goalNow() {
    const ms = auto?.on ? auto.milestone : firstOpenMilestone(),
        stages = p.tasks.filter(t => t.ms === ms && t.stage && !isStep(t)).sort((a, b) => a.stage - b.stage),
        now = stages.find(t => t.lane !== 'Done')
    return ms && now ? esc(ms) + ' · Stage ' + (stages.indexOf(now) + 1) + ' of ' + stages.length + ': <b>' + esc(now.title) + '</b>' : ''
}

async function home() {
    const token = run,
        project = p
    todayData = null
    const t3 = p.coordinator ? '<a class="btn" target="_blank" rel="noopener" href="' + esc(p.coordinator) + '" data-tip="Opens your coordinator’s conversation in T3. Both places show the same chat.">Continue in T3 ↗</a>' : ''
    const compose = p.mobile ? '' : '<section class="todayBox ask"><h2>What should happen next?</h2><p>' + (p.coordinator ? 'Your coordinator plans it, starts the agents and tells you when you can try it.' : 'Describe it in your own words. Your first message starts a coordinator: the one agent you talk to, who leads all the others.') + '</p>' +
        '<textarea id="askText" rows="4" maxlength="20000" aria-label="Message to your coordinator" placeholder="For example: the archers feel too weak, and I’d like snow on the second map."></textarea>' +
        '<div class="asks" id="asks">' + (p.coordinator ? ASKS.map(([name, text]) => '<button data-ask="' + esc(text) + '">' + esc(name) + '</button>').join('') : '') + '</div>' +
        '<div class="row"><small id="modelLine">Uses your AI account</small><div class="spacer"></div><button class="primary" id="askSend">' + (p.coordinator ? 'Send' : 'Start') + '</button></div></section>'
    page.innerHTML = '<div class="overview today">' + head(p.name, '', t3) +
        '<div class="todayGrid"><div>' +
        (p.mobile ? '' : '<section class="todayBox play" id="playCard">' + playCard(null) + '</section>') +
        '<section><h2>Needs you</h2><div id="pushBox"></div><div class="queue" id="needsYou"></div></section>' +
        '<section><h2>Happening now</h2><div id="autoBox"></div><div class="queue" id="workingNow"></div></section>' +
        '<section id="lastShown"></section><div id="away"></div><div id="missed"></div><section id="wishes"></section></div>' +
        '<div>' + (p.mobile ? '<section class="todayBox play" id="playCard">' + playCard(null) + '</section>' : '') + compose + '<section class="todayBox" id="latest" aria-live="polite"><h2>Playtest notes</h2><p>Checking…</p></section><div id="health"></div></div></div>' +
        '<div class="todayFoot"><button class="plain" id="startGuide">Show me around</button>' + (p.mobile ? '' : '<button class="plain" id="aiAccounts">AI accounts</button><button class="plain" id="unrealSetup">Unreal setup</button>') +
        '<details><summary>Use it on your phone</summary><p>' + (p.deviceUrl ? 'Connect Tailscale with the PC owner’s account, open <a href="' + esc(p.deviceUrl) + '">' + esc(p.deviceUrl) + '</a> and add it to your home screen.' : 'See “Optional private phone companion” in the Studio Desk guide.') + '</p></details></div></div>'
    $('.today .heading p').id = 'goalNow'
    updateCounts()
    if (showFor !== p.id) loadShows().then(() => tab === 13 && updateCounts()).catch(() => {})
    if ($('#unrealSetup')) $('#unrealSetup').onclick = openUnrealSetup
    if ($('#aiAccounts')) $('#aiAccounts').onclick = showAccounts
    if (!p.mobile) modelLine()
    $('#startGuide').onclick = $('#tour').onclick
    if (!p.mobile) wireCompose()
    const here = () => token === run && project === p && $('#playCard')
    const readToday = wireCompose.read = () => api(url('/today')).then(d => {
        if (!here()) return
        todayData = d
        $('#playCard').innerHTML = playCard(d)
        $('#health').innerHTML = healthList(d.health)
        $('#wishes').innerHTML = wishList(d.wishes, d.outbox)
        if (document.activeElement?.id === 'askText') wireCompose.jump?.()
        wireCompose.jump = null
        if ($('#playNow')) $('#playNow').onclick = async e => {
            const b = e.currentTarget
            b.disabled = true
            try {
                await api(url('/play'), {
                    file: $('#launcher')?.value || d.launchers[0].id
                })
                toast('Starting the game on your PC, in its own window. The first start can take a few minutes.')
                await readToday()
            } finally {
                b.disabled = false
            }
        }
    })
    const askAway = again => api(url('/away')).then(d => {
        if (!here()) return
        if (!d.rows) return again && setTimeout(() => here() && askAway(false), 30000)
        $('#away').innerHTML = d.rows.map(x => '<div class="health"><p><b>' + esc(x) + ' is offline.</b> Agents and files on it wait until it’s switched on and connected again.</p></div>').join('')
    }).catch(() => {})
    askAway(true)
    api(url('/unread')).then(d => here() && ($('#missed').innerHTML = missedList(d))).catch(() => {})
    readToday().catch(e => here() && ($('#playCard').innerHTML = '<h2>Play the game</h2><p>' + esc(e.message) + '</p>'))
    try {
        await loadReports(true)
        if (!here()) return
        const fresh = reports.filter(r => reportStatus(r) === 'New' && !p.tasks.some(t => t.report === r.id)),
            r = fresh[0] || reports[0]
        $('#latest').innerHTML = '<h2>Playtest notes</h2>' + (r ? '<div class="note1">' + (shotUrl(r) ? '<img alt="" src="' + shotUrl(r) + '">' : '') + '<div><p>' + esc(fresh.length ? fresh.length + ' new · ' + when(r.date + 'Z') : 'Nothing new · last ' + when(r.date + 'Z')) + '</p><strong>' + esc(r.message.slice(0, 110) || r.category) + '</strong></div></div><div class="tools">' + btn('go', 'Read them', '', 7) + (fresh.length && !p.mobile ? '<button data-ask="' + esc(ASKS[2][1]) + '">Have them fixed</button>' : '') + '</div>' :
            '<p>Notes you write while playing show up here with their screenshot. New Unreal projects come with the feedback key built in.</p>')
    } catch {
        if (here()) $('#latest').innerHTML = '<h2>Playtest notes</h2><p>They can’t be read right now.</p>' + btn('go', 'Try again', '', 13)
    }
}

function wireCompose() {
    const text = $('#askText'),
        key = 'ask-' + p.id
    const kept = sessionStorage.getItem(key) || ''
    text.value = todayNote && kept && !ASKS.some(x => x[1] === kept) ? kept + '\n\n' + todayNote : todayNote || kept
    if (todayNote) {
        // The cards above still grow while they load, so this repeats once they are there.
        wireCompose.jump = () => {
            text.focus()
            text.scrollIntoView({
                block: 'center'
            })
        }
        setTimeout(wireCompose.jump)
    } else wireCompose.jump = null
    todayNote = ''
    // Your own words are never replaced: the suggestions leave while you write.
    const tidy = () => $('#asks').hidden = !!text.value.trim() && !ASKS.some(x => x[1] === text.value)
    text.oninput = () => {
        sessionStorage.setItem(key, text.value)
        tidy()
    }
    tidy()
    text.onkeydown = e => {
        if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) $('#askSend').click()
    }
    $('#askSend').onclick = async e => {
        const b = e.currentTarget,
            message = text.value.trim(),
            project = p
        if (!message) return text.focus()
        b.disabled = true
        try {
            if (p.coordinator) await api(url('/coordinator/send'), {
                message,
                link: p.coordinator
            })
            else project.coordinator = (await api(url('/coordinator/start'), {
                message,
                model: null
            })).coordinator
            sessionStorage.removeItem(key)
            if (project !== p) return
            text.value = ''
            text.oninput()
            toast('Sent to your coordinator. You find it under Your requests.')
            await (wireCompose.read?.() || 0)
            poll()
        } finally {
            b.disabled = false
        }
    }
}

document.addEventListener('click', e => {
    const b = e.target.closest('[data-a=checkAgain]')
    if (!b) return
    b.disabled = true
    b.textContent = 'Checking…'
    delete ($('#workingNow') || {dataset: {}}).dataset.html
    poll()
})

document.addEventListener('click', async e => {
    const b = e.target.closest('[data-ask],[data-a=closeOlder],[data-a=closeRound],[data-a=closeCard]')
    if (!b || !p) return
    if (b.dataset.ask) {
        // Written, not sent: you can change it first.
        todayNote = b.dataset.ask
        if (tab !== 13 || !$('#askText')) return go(13)
        const text = $('#askText')
        const own = text.value.trim()
        text.value = own && !ASKS.some(x => x[1] === own) && own !== todayNote ? own + '\n\n' + todayNote : todayNote
        todayNote = ''
        text.oninput()
        text.focus()
        text.scrollIntoView({
            block: 'center'
        })
        return
    }
    const ids = b.dataset.a === 'closeOlder' ? reviewSplit().older.map(t => t.id) : b.dataset.id.split(' ')
    b.disabled = true
    try {
        await closeCards(ids)
    } finally {
        b.disabled = false
    }
})
