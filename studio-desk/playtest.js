// Playtesting on Studio Desk's own pages: every report in one list, and from the live playtest
// backend a summary, sessions and performance. Data comes through the local server only.
let reports = [],
    reportFilter = '',
    inboxEpoch = 0,
    live = null,
    liveFor = '',
    liveStale = false,
    ptBuild = '',
    ptView = 'sessions',
    ptShown = 40,
    ptSort = 'newest',
    reportShown = 40,
    ptRange = 30
try {
    const saved = localStorage.getItem('playtest-range')
    if (saved !== null && [0, 7, 30].includes(Number(saved))) ptRange = Number(saved)
} catch {}

const triageStates = ['New', 'Investigating', 'Retest', 'Resolved', 'Duplicate', 'Archived']
const reportStatus = r => p.triage?.[r.id]?.status || (r.source === 'Archive' ? 'Archived' : 'New')
const reportUrl = (key, large = false) => url('/feedback/' + encodeURIComponent(key) + (large ? '?full=1' : ''))
// A screenshot saved on this PC wins over the uploaded copy.
const shotUrl = (r, large = false) => r.shot ? reportUrl(r.id, large) : r.liveShot ? url('/playtest/shot/' + encodeURIComponent(r.id) + (large ? '?full=1' : '')) : ''
const placeNames = {
    Local: 'This PC',
    Archive: 'Archive',
    Uploaded: 'Uploaded'
}
// Lookups by text from uploads use own properties only, so names like 'constructor' stay text.
const own = (map, key) => Object.hasOwn(map, key) ? map[key] : undefined
const where = r => (own(placeNames, r.source) || r.source) + (r.live && r.source !== 'Uploaded' ? ' · uploaded' : '')
const placeTips = {
    Local: 'Saved by the game on this PC.',
    Archive: 'Kept in the project’s report archive.',
    Uploaded: 'Sent over the internet by a game in playtest mode.'
}

// --- live data ---------------------------------------------------------------------------------

async function loadLive(refresh = false) {
    if (!p.playtest) return null
    if (liveFor !== p.id) {
        live = null
        liveFor = p.id
        ptBuild = ''
    }
    // The server keeps rows for 5 minutes; after that, ask again so new uploads appear.
    if (live && !refresh && !liveStale && Date.now() - Date.parse(live.loadedAt || 0) < 300e3) return live
    const project = p,
        again = refresh || liveStale
    liveStale = false
    const d = await api(url('/playtest' + (again ? '?refresh=1' : '')))
    if (project !== p) return null
    if (d.signedIn && Array.isArray(d.sessions)) d.ix = indexLive(d)
    live = d
    return d
}

function group(rows, key) {
    const m = new Map()
    for (const r of rows) {
        const k = key(r)
        if (!m.has(k)) m.set(k, [])
        m.get(k).push(r)
    }
    return m
}

function indexLive(d) {
    // Newest first everywhere, whatever order the rows arrived in.
    const newest = key => (a, b) => String(b[key] || '').localeCompare(String(a[key] || ''))
    d.sessions.sort(newest('started_at'))
    d.matches.sort(newest('started_at'))
    d.feedback.sort(newest('created_at'))
    d.uploads.sort(newest('created_at'))
    const builds = new Map()
    const seen = (sha, at, s) => {
        if (!sha) return
        const b = builds.get(sha) || builds.set(sha, {
            sha,
            first: at,
            last: at
        }).get(sha)
        if (at && (!b.first || at < b.first)) b.first = at
        if (at && (!b.last || at > b.last)) b.last = at
        if (s) {
            b.version = b.version || s.build_version
            b.config = b.config || s.build_config
            b.date = b.date || s.build_date
        }
    }
    for (const s of d.sessions) seen(s.build_sha, s.started_at, s)
    for (const m of d.matches) seen(m.build_sha, m.started_at)
    for (const f of d.feedback) seen(f.build_sha, f.created_at)
    return {
        sessions: new Map(d.sessions.map(s => [s.id, s])),
        ends: new Map(d.ends.map(e => [e.session_id, e])),
        matches: group(d.matches, m => m.session_id),
        files: group(d.uploads, u => u.session_id),
        builds
    }
}

const num = (v, digits = 0) => v === null || v === undefined || v === '' || isNaN(v) ? '–' : Number(v).toLocaleString(undefined, {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits
})

function dur(s) {
    if (s === null || s === undefined || isNaN(s)) return '–'
    s = Math.round(s)
    if (s < 60) return s + ' s'
    const m = Math.round(s / 60)
    return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h ' + (m % 60) + ' min'
}
const bytes = b => b === null || b === undefined ? '–' : b < 1024 ? b + ' B' : b < 1048576 ? num(b / 1024) + ' KB' : num(b / 1048576, 1) + ' MB'
const day = iso => {
    const d = new Date(iso)
    return isNaN(d) ? '–' : d.toLocaleString([], {
        day: 'numeric',
        month: 'short',
        hour: '2-digit',
        minute: '2-digit'
    })
}

function quantile(values, q) {
    const a = values.filter(v => v !== null && v !== undefined && !isNaN(v)).sort((x, y) => x - y)
    if (!a.length) return null
    const i = (a.length - 1) * q,
        lo = Math.floor(i),
        hi = Math.ceil(i)
    return a[lo] + (a[hi] - a[lo]) * (i - lo)
}
const median = values => quantile(values, .5)
const buildName = sha => live?.ix?.builds.get(sha)?.version || (sha ? String(sha).slice(0, 7) : 'Unknown build')
const buildTip = sha => {
    const b = live?.ix?.builds.get(sha)
    return [b?.version && 'Version ' + b.version, sha && 'commit ' + String(sha).slice(0, 10), b?.config, b?.date && 'built ' + b.date].filter(Boolean).join(' · ')
}
const gpuName = g => String(g || '').replace(/\((TM|R)\)/gi, '').replace(/^(NVIDIA GeForce|NVIDIA|AMD Radeon|AMD|Intel)\s+/i, '').trim() || 'Unknown graphics card'
const inRange = (iso, days = ptRange) => !days || (!!iso && Date.parse(iso) >= Date.now() - days * 864e5)
const okBuild = sha => !ptBuild || sha === ptBuild
const ptSessionsIn = (days = ptRange) => live.sessions.filter(s => inRange(s.started_at, days) && okBuild(s.build_sha))
const ptMatchesIn = (days = ptRange) => live.matches.filter(m => inRange(m.started_at, days) && okBuild(m.build_sha))
const ptReportsIn = (days = ptRange) => live.feedback.filter(f => inRange(f.created_at, days) && okBuild(f.build_sha))
const ptFiles = kind => live.uploads.filter(u => u.kind === kind && inRange(u.created_at) && okBuild(live.ix.sessions.get(u.session_id)?.build_sha))
const rangeName = () => ptRange ? 'the last ' + ptRange + ' days' : 'everything kept (90 days)'

// [label, tone, tooltip]: how a session ended.
function ending(s) {
    const e = live.ix.ends.get(s.id)
    if (e) return e.clean ? ['Closed normally', 'good', 'The game was quit the normal way.'] : ['Crashed', 'bad', 'The game crashed or was closed by force.']
    return Date.parse(s.started_at) < Date.now() - 2 * 3600e3 ? ['No end recorded', 'bad', 'No end arrived within 2 hours. Usually a crash or a game closed by force.'] : ['Still playing?', '', 'Started less than 2 hours ago. Its end hasn’t arrived yet.']
}

function crashFree(sessions) {
    let clean = 0,
        bad = 0
    for (const s of sessions) {
        const e = live.ix.ends.get(s.id)
        if (e) e.clean ? clean++ : bad++
        else if (Date.parse(s.started_at) < Date.now() - 2 * 3600e3) bad++
    }
    return {
        clean,
        bad,
        pct: clean + bad ? 100 * clean / (clean + bad) : null
    }
}
const outcomes = {
    victory: ['Won', 'good'],
    defeat: ['Lost', 'bad'],
    quit: ['Left early', 'warn']
}
const outcome = o => [...(own(outcomes, o) || [typeof o === 'string' && o ? o[0].toUpperCase() + o.slice(1) : 'No result', '']), 'How the match ended for the player.']
const fps = m => '<span class="badge" data-tip="' + esc('Frames per second. Usually ' + num(m.fps_p50) + ', in the slowest moments ' + num(m.fps_p1) + '.') + '">' + num(m.fps_p50) + ' fps</span>'

// --- page frame --------------------------------------------------------------------------------

function liveSignIn(message = '') {
    return '<section class="box liveSignIn"><h2>Connect live playtest data</h2><p>Sign in with the account you use for the studio dashboard. Then Studio Desk shows reports, sessions and performance from every playtester. You stay signed in on this PC.</p>' +
        (p.mobile ? '<p class="sub">Sign in on your PC. Your phone then sees the same data.</p>' :
            '<form id="liveForm"><label>Email<input type="email" id="liveEmail" autocomplete="username" required></label><label>Password<input type="password" id="livePassword" autocomplete="current-password" required></label><p class="danger" id="liveError">' + esc(message) + '</p><button class="primary" id="liveGo">Sign in</button></form>') + '</section>'
}

function bindSignIn(after) {
    const form = $('#liveForm')
    if (!form) return
    form.onsubmit = async e => {
        e.preventDefault()
        const button = $('#liveGo'),
            project = p
        button.disabled = true
        button.textContent = 'Signing in…'
        try {
            await api(url('/playtest/signin'), {
                email: $('#liveEmail').value.trim(),
                password: $('#livePassword').value
            })
            if (project !== p) return
            live = null
            toast('Signed in. Loading playtest data…')
            after()
        } catch (err) {
            if (!form.isConnected) return
            $('#liveError').textContent = err.message
            button.disabled = false
            button.textContent = 'Sign in'
        }
    }
}

// Shared by Summary, Sessions and Performance: load once, ask to sign in, then draw.
async function livePage(title, draw) {
    const token = run,
        project = p,
        mine = tab
    if (!live || liveFor !== p.id || liveStale) page.innerHTML = head(title, 'Reading live playtest data…')
    let d
    try {
        d = await loadLive()
    } catch (e) {
        if (token === run && project === p) page.innerHTML = head(title, e.message, btn('go', 'Try again', '', mine))
        return
    }
    if (token !== run || project !== p || tab !== mine) return
    if (!d) return go(7)
    if (!d.signedIn) {
        page.innerHTML = head(title, 'Live playtest data') + liveSignIn(d.problem)
        return bindSignIn(() => go(mine))
    }
    if (!d.ix) {
        page.innerHTML = head(title, d.problem || 'The playtest backend didn’t answer.', btn('ptRefresh', 'Try again'))
        return
    }
    draw(d)
    const build = $('#ptBuild')
    if (build) build.onchange = () => {
        ptBuild = build.value
        ptShown = 40
        redrawLive()
    }
}
const redrawLive = () => ({
    14: ptSummary,
    16: ptSessions,
    18: ptPerformance
})[tab]?.()

function liveBar(extra = '') {
    const builds = [...live.ix.builds.values()].sort((a, b) => String(b.last).localeCompare(String(a.last)))
    return '<div class="tools liveBar"><div class="seg" role="group" aria-label="Time range">' + [
            [7, '7 days'],
            [30, '30 days'],
            [0, 'All']
        ].map(([v, label]) => '<button data-a="ptRange" data-id="' + v + '" class="' + (v === ptRange ? 'chosen' : '') + '" aria-pressed="' + (v === ptRange) + '"' + (v ? '' : ' data-tip="Everything the backend keeps: the last 90 days."') + '>' + label + '</button>').join('') + '</div>' +
        '<select id="ptBuild" aria-label="Build"><option value="">All builds</option>' + builds.map(b => '<option value="' + esc(b.sha) + '" ' + (b.sha === ptBuild ? 'selected' : '') + '>' + esc(buildName(b.sha)) + '</option>').join('') + '</select>' + extra +
        '<div class="spacer"></div>' + (live.problem ? '<span class="note" data-tip="' + esc(live.problem) + '">Showing older data</span>' : '') + '<span class="sub" data-tip="Live data is read again after 5 minutes, or when you choose Refresh.">Updated ' + esc(ago(live.loadedAt)) + '</span><button class="plain" data-a="ptRefresh" data-tip="Read the latest data from the playtest backend.">↻ Refresh</button></div>'
}
const seg = (action, options, current) => '<div class="seg" role="group">' + options.map(([v, label]) => '<button data-a="' + action + '" data-id="' + v + '" class="' + (v === current ? 'chosen' : '') + '" aria-pressed="' + (v === current) + '">' + label + '</button>').join('') + '</div>'
const emptyLive = text => '<section class="reviewBlock"><p>' + esc(text) + '</p></section>'

// --- summary -----------------------------------------------------------------------------------

function ptSummary() {
    livePage('Playtest summary', d => {
        const sessions = ptSessionsIn(),
            matches = ptMatchesIn(),
            notes = ptReportsIn(),
            cf = crashFree(sessions),
            hours = matches.reduce((s, m) => s + (Number(m.duration_s) || 0), 0) / 3600
        const span = f => '7 days: ' + num(f(7)) + ' · 30 days: ' + num(f(30))
        const tile = (label, value, sub, tip) => '<div class="kpi" data-tip="' + esc(tip) + '"><strong>' + value + '</strong><span>' + esc(label) + '</span><small>' + esc(sub) + '</small></div>'
        const nothing = !d.sessions.length && !d.matches.length && !d.feedback.length
        page.innerHTML = head('Playtest summary', 'What playtesters did with playtest mode on, ' + rangeName() + '.') + liveBar() +
            (nothing ? emptyLive('No playtest data yet. It appears here once someone plays with playtest mode on and the game uploads.') :
                '<div class="kpis">' +
                tile('Sessions', num(sessions.length), span(n => ptSessionsIn(n).length), 'Each game start with playtest mode on.') +
                tile('Matches', num(matches.length), span(n => ptMatchesIn(n).length), 'Matches played to the end or left.') +
                tile('Reports', num(notes.length), span(n => ptReportsIn(n).length), 'Reports sent with the report key during play.') +
                tile('Without a crash', cf.pct === null ? '–' : num(cf.pct, 1) + ' %', num(cf.bad) + ' of ' + num(cf.clean + cf.bad) + ' sessions crashed', 'Sessions that ended the normal way. No end within 2 hours counts as a crash.') +
                tile('Testers', num(new Set(sessions.map(s => s.install_id)).size), span(n => new Set(ptSessionsIn(n).map(s => s.install_id)).size), 'Different game installs that played.') +
                tile('Hours played', num(hours, 1), 'Match time in ' + rangeName(), 'Real time spent in matches.') + '</div>' +
                '<section class="reviewBlock"><h3>Activity per day ' + infoTip('Sessions started and matches played per day.') + '</h3>' + activity(sessions, matches) + '</section>' +
                '<section class="reviewBlock"><h3>Builds ' + infoTip('Each version testers played, newest first.') + '</h3><div class="list">' + buildRows(sessions, matches, notes) + '</div></section>') +
            (d.crashes ? '<section class="reviewBlock"><h3>Crashes</h3><p>Crash details, such as the error and where in the code it happened, go to Sentry.</p><div class="tools"><a class="btn" target="_blank" rel="noopener" href="' + esc(d.crashes) + '">Open crash reports ↗</a></div></section>' : '') +
            '<p class="sub liveAccount">Signed in as ' + esc(d.email || 'your account') + ' ' + (p.mobile ? '' : '<button class="plain" data-a="ptSignOut" data-tip="Studio Desk forgets this sign-in on this PC.">Sign out</button>') + '</p>'
    })
}

function activity(sessions, matches) {
    if (!sessions.length && !matches.length) return '<p>Nothing in this range.</p>'
    const starts = sessions.concat(matches).map(r => Date.parse(r.started_at)).filter(x => !isNaN(x))
    const days = ptRange || Math.min(90, Math.max(1, Math.ceil((Date.now() - Math.min(...starts)) / 864e5)))
    const key = t => new Date(t).toDateString()
    const s = group(sessions, x => key(x.started_at)),
        m = group(matches, x => key(x.started_at))
    const cols = []
    for (let i = days - 1; i >= 0; i--) {
        const t = Date.now() - i * 864e5
        cols.push([new Date(t).toLocaleDateString([], {
            day: 'numeric',
            month: 'short'
        }), (s.get(key(t)) || []).length, (m.get(key(t)) || []).length])
    }
    const top = Math.max(1, ...cols.map(c => Math.max(c[1], c[2]))),
        every = Math.ceil(days / 10)
    return '<div class="bars" role="img" aria-label="Sessions and matches per day">' + cols.map(([label, a, b], i) => '<div class="bar" data-tip="' + esc(label + ': ' + a + ' sessions, ' + b + ' matches') + '"><div><i style="height:' + (100 * a / top) + '%"></i><b style="height:' + (100 * b / top) + '%"></b></div><span>' + ((days - 1 - i) % every ? '' : esc(label)) + '</span></div>').join('') + '</div><p class="legend"><i></i>Sessions <b></b>Matches</p>'
}

function buildRows(sessions, matches, notes) {
    const s = group(sessions, x => x.build_sha),
        m = group(matches, x => x.build_sha),
        f = group(notes, x => x.build_sha)
    const shas = [...new Set([...s.keys(), ...m.keys(), ...f.keys()])].filter(Boolean).sort((a, b) => String(live.ix.builds.get(b)?.last).localeCompare(String(live.ix.builds.get(a)?.last)))
    return shas.map(sha => {
        const b = live.ix.builds.get(sha) || {},
            ss = s.get(sha) || [],
            mm = m.get(sha) || [],
            cf = crashFree(ss),
            rate = median(mm.filter(x => x.duration_s >= 60).map(x => x.fps_p50))
        return '<div class="item ptRow"><div><h3 data-tip="' + esc(buildTip(sha)) + '">' + esc(buildName(sha)) + '</h3><p>' + esc('Played ' + day(b.first) + ' to ' + day(b.last)) + '</p></div><span class="sub">' + esc([ss.length + ' sessions', mm.length + ' matches', (f.get(sha) || []).length + ' reports'].join(' · ')) + '</span>' +
            (cf.pct === null ? '' : badge([num(cf.pct) + ' % no crash', cf.pct >= 95 ? 'good' : cf.pct >= 80 ? 'warn' : 'bad', num(cf.bad) + ' of ' + num(cf.clean + cf.bad) + ' sessions crashed.'])) + (rate === null ? '' : badge([num(rate) + ' fps', '', 'Usual frame rate in matches of 1 minute or longer.'])) + '</div>'
    }).join('') || '<p>No builds in this range.</p>'
}

// --- sessions, matches and replays -------------------------------------------------------------

function sessionRow(s) {
    const e = live.ix.ends.get(s.id),
        n = (live.ix.matches.get(s.id) || []).length
    return btn('ptSession', '<div><h3>' + esc(day(s.started_at)) + '</h3><p>' + esc([e ? dur(e.length_s) : '', n + (n === 1 ? ' match' : ' matches'), gpuName(s.gpu), s.resolution].filter(Boolean).join(' · ')) + '</p></div><span class="tag" style="--c:#8fbaff" data-tip="' + esc(buildTip(s.build_sha)) + '">' + esc(buildName(s.build_sha)) + '</span>' + badge(ending(s)), 'item ptRow', s.id)
}

function matchRow(m) {
    return btn('ptMatch', '<div><h3>' + esc([m.map || 'Match', m.mode].filter(Boolean).join(' · ')) + '</h3><p>' + esc([day(m.started_at), dur(m.duration_s), m.faction, m.difficulty].filter(Boolean).join(' · ')) + '</p></div>' + fps(m) + badge(outcome(m.outcome)), 'item ptRow', m.id)
}

function fileRow(u, label = '') {
    return '<div class="item ptRow"><div><h3>' + esc(label || own(fileKinds, u.kind) || u.kind || 'File') + '</h3><p>' + esc([day(u.created_at), bytes(u.size_bytes), u.name].filter(Boolean).join(' · ')) + '</p></div><a class="btn" href="' + url('/playtest/file/' + u.key) + '" download data-tip="Downloads the file to this device.">Download</a></div>'
}
const fileKinds = {
    replay: 'Replay',
    feedback: 'Report files',
    screenshot: 'Screenshot',
    log: 'Game log'
}

// The match a replay belongs to: the session's match that ended closest to the upload.
function replayMatch(u) {
    let best = null,
        gap = Infinity
    for (const m of live.ix.matches.get(u.session_id) || []) {
        const d = Math.abs(Date.parse(m.ended_at || m.started_at) - Date.parse(u.created_at))
        if (d < gap) {
            best = m
            gap = d
        }
    }
    return best
}

function ptSessions() {
    livePage('Sessions', d => {
        const sessions = ptSessionsIn(),
            matches = ptMatchesIn(),
            replays = ptFiles('replay')
        const rows = ptView === 'matches' ? matches.map(matchRow) : ptView === 'replays' ? replays.map(u => {
            const m = replayMatch(u)
            return fileRow(u, m ? [m.map, outcome(m.outcome)[0], dur(m.duration_s)].filter(Boolean).join(' · ') : 'Replay')
        }) : sessions.map(sessionRow)
        page.innerHTML = head('Sessions', 'Every game start with playtest mode on. Open one to see its computer, matches, reports and files.') +
            liveBar(seg('ptView', [
                ['sessions', 'Sessions <b>' + sessions.length + '</b>'],
                ['matches', 'Matches <b>' + matches.length + '</b>'],
                ['replays', 'Replays <b>' + replays.length + '</b>']
            ], ptView)) +
            (ptView === 'replays' && d.replayHint ? '<p class="note">' + esc(d.replayHint) + '</p>' : '') +
            (rows.length ? '<div class="list">' + rows.slice(0, ptShown).join('') + '</div>' + (rows.length > ptShown ? '<div class="moreRow">' + btn('ptMore', 'Show ' + Math.min(40, rows.length - ptShown) + ' more · ' + (rows.length - ptShown) + ' left') + '</div>' : '') :
                emptyLive(ptView === 'replays' ? 'No replays in this range. A replay uploads after a match in playtest mode.' : ptView === 'matches' ? 'No matches in this range. A match is sent when it ends or the player leaves.' : 'No sessions in this range. A session is one game start with playtest mode on.'))
    })
}

const facts = rows => '<dl class="facts">' + rows.filter(([, v]) => v !== undefined && v !== null && v !== '').map(([k, v]) => '<div><dt>' + esc(k) + '</dt><dd>' + esc(v) + '</dd></div>').join('') + '</dl>'

function openSession(id) {
    const s = live?.ix?.sessions.get(id)
    if (!s) return warn('This session isn’t loaded. Refresh the page.')
    const e = live.ix.ends.get(id),
        matches = (live.ix.matches.get(id) || []).slice().sort((a, b) => String(a.started_at).localeCompare(String(b.started_at))),
        notes = live.feedback.filter(f => f.session_id === id),
        files = live.ix.files.get(id) || [],
        end = ending(s)
    pop('Session · ' + day(s.started_at), '<div class="row">' + badge(end) + '<span class="sub" data-tip="' + esc(buildTip(s.build_sha)) + '">' + esc(buildName(s.build_sha)) + '</span></div>' +
        facts([
            ['Length', e ? dur(e.length_s) : '–'],
            ['Graphics card', s.gpu],
            ['Video memory', s.vram_mb ? num(s.vram_mb) + ' MB' : ''],
            ['Processor', s.cpu ? s.cpu + (s.cpu_cores ? ' · ' + s.cpu_cores + ' cores' : '') : ''],
            ['Memory', s.ram_gb ? num(s.ram_gb) + ' GB' : ''],
            ['Windows', s.os],
            ['Screen', [s.resolution, s.window_mode].filter(Boolean).join(' · ')],
            ['Graphics quality', [s.quality !== null && s.quality !== undefined ? 'Level ' + s.quality : '', s.upscaler].filter(Boolean).join(' · ')]
        ]) +
        '<h3>Matches · ' + matches.length + '</h3>' + (matches.length ? '<div class="list">' + matches.map(matchRow).join('') + '</div>' : '<p>No matches in this session.</p>') +
        '<h3>Reports · ' + notes.length + '</h3>' + (notes.length ? '<div class="list">' + notes.map(f => btn('ptReport', '<div><h3>' + esc((f.message || 'No message').slice(0, 140)) + '</h3><p>' + esc([day(f.created_at), f.category, f.map].filter(Boolean).join(' · ')) + '</p></div>', 'item ptRow', f.id)).join('') + '</div>' : '<p>No reports from this session.</p>') +
        '<h3>Files · ' + files.length + '</h3>' + (files.length ? '<div class="list">' + files.map(u => fileRow(u)).join('') + '</div>' : '<p>Nothing uploaded.</p>') +
        '<details class="devDetails"><summary>For developers</summary>' + facts([
            ['Driver', [s.gpu_driver, s.rhi].filter(Boolean).join(' · ')],
            ['Branch', s.build_branch],
            ['Built', s.build_date],
            ['Build type', s.build_config],
            ['Session ID', s.id],
            ['Install ID', s.install_id]
        ]) + '</details>', true)
}

async function openMatch(id) {
    const m = live?.matches.find(x => x.id === id)
    if (!m) return warn('This match isn’t loaded. Refresh the page.')
    const s = live.ix.sessions.get(m.session_id),
        replays = (live.ix.files.get(m.session_id) || []).filter(u => u.kind === 'replay' && replayMatch(u) === m)
    pop([m.map || 'Match', m.mode].filter(Boolean).join(' · '), '<div class="row">' + badge(outcome(m.outcome)) + '<span class="sub">' + esc(day(m.started_at)) + ' · </span><span class="sub" data-tip="' + esc(buildTip(m.build_sha)) + '">' + esc(buildName(m.build_sha)) + '</span></div>' +
        facts([
            ['Faction', m.faction],
            ['Difficulty', m.difficulty],
            ['Teams', m.teams],
            ['Real time', dur(m.duration_s)],
            ['Game time', dur(m.sim_time_s)],
            ['Frame rate', 'usually ' + num(m.fps_p50) + ' fps, slowest ' + num(m.fps_p1)],
            ['Stutters', num(m.hitches_50) + ' over 50 ms · ' + num(m.hitches_100) + ' over 100 ms'],
            ['Slowest frame', num(m.worst_frame_ms) + ' ms'],
            ['Memory peak', num(m.ram_peak_mb) + ' MB · video ' + num(m.vram_peak_mb) + ' MB'],
            ['Most soldiers', num(m.max_soldiers)],
            ['Most buildings', num(m.max_buildings)],
            ['Graphics card', s?.gpu]
        ]) +
        '<div class="tools">' + (s ? btn('ptSession', 'Session details', '', s.id) : '') + replays.map(u => '<a class="btn" href="' + url('/playtest/file/' + u.key) + '" download>Download replay · ' + esc(bytes(u.size_bytes)) + '</a>').join('') + '</div>' +
        '<div id="timeline" data-match="' + esc(m.id) + '"><p class="sub">Loading the timeline…</p></div>' +
        '<details class="devDetails"><summary>For developers</summary>' + facts([
            ['Game thread', num(m.gt_ms_p50, 1) + ' ms'],
            ['Render thread', num(m.rt_ms_p50, 1) + ' ms'],
            ['GPU', num(m.gpu_ms_p50, 1) + ' ms · 95 %: ' + num(m.gpu_ms_p95, 1) + ' ms'],
            ['CPU use', num(m.cpu_pct_avg) + ' %'],
            ['Map seed', m.map_seed],
            ['Telemetry cost', num(m.overhead_ms, 4) + ' ms per frame'],
            ['Match ID', m.id]
        ]) + '</details>', true)
    let tl = null,
        problem = ''
    try {
        tl = (await api(url('/playtest/match/' + encodeURIComponent(m.id)))).timeline
    } catch (e) {
        problem = e.message
    }
    const box = $('#timeline')
    if (!box || box.dataset.match !== m.id) return
    if (problem) return box.innerHTML = '<p class="note">' + esc(problem) + '</p>'
    if (!tl || !Array.isArray(tl.t) || !tl.t.length) return box.innerHTML = '<p class="sub">No timeline for this match. It was too short or sent without one.</p>'
    box.innerHTML = '<h3>During the match</h3><div class="charts">' + [
        lineChart('Frame rate (fps)', tl, [
            ['Frame rate', 'fps', '#8fbaff']
        ]),
        lineChart('Frame time (ms)', tl, [
            ['Whole frame', 'frame_ms', '#8fbaff'],
            ['Game', 'gt_ms', '#e9bf78'],
            ['Render', 'rt_ms', '#8bd7a7'],
            ['GPU', 'gpu_ms', '#e89ab7']
        ]),
        lineChart('Memory (MB)', tl, [
            ['Memory', 'ram_mb', '#8fbaff'],
            ['Video memory', 'vram_mb', '#e9bf78']
        ]),
        lineChart('Soldiers', tl, [
            ['Soldiers', 'soldiers', '#8fbaff']
        ]),
        lineChart('Squads and buildings', tl, [
            ['Squads', 'squads', '#8fbaff'],
            ['Buildings', 'buildings', '#e9bf78']
        ]),
        lineChart('Processor use (%)', tl, [
            ['Processor', 'cpu_pct', '#8fbaff']
        ])
    ].join('') + '</div><p class="sub">Minutes since the match started.</p>'
}

// A small line chart as plain SVG: no chart library, same colours as the rest of Studio Desk.
function lineChart(title, tl, series) {
    const sets = series.filter(([, key]) => Array.isArray(tl[key]) && tl[key].some(v => v !== null && !isNaN(v)))
    if (!sets.length) return ''
    const W = 360,
        H = 132,
        L = 34,
        R = 8,
        T = 8,
        B = 20,
        xs = tl.t.map(Number),
        xmax = Math.max(1, ...xs.filter(x => !isNaN(x)))
    const peak = Math.max(1, ...sets.flatMap(([, key]) => tl[key].filter(v => v !== null && !isNaN(v)).map(Number)))
    const step = 10 ** Math.floor(Math.log10(peak)),
        ymax = Math.ceil(peak / step) * step
    const X = x => (L + (W - L - R) * x / xmax).toFixed(1),
        Y = y => (T + (H - T - B) * (1 - y / ymax)).toFixed(1)
    const grid = [0, .5, 1].map(f => '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(ymax * f) + '" y2="' + Y(ymax * f) + '"/><text x="' + (L - 5) + '" y="' + (Number(Y(ymax * f)) + 4) + '" text-anchor="end">' + num(ymax * f) + '</text>').join('')
    const lines = sets.map(([, key, colour]) => '<polyline stroke="' + colour + '" points="' + xs.map((x, i) => tl[key][i] === null || isNaN(tl[key][i]) || isNaN(x) ? '' : X(x) + ',' + Y(Number(tl[key][i]))).filter(Boolean).join(' ') + '"/>').join('')
    const axis = '<text x="' + L + '" y="' + (H - 4) + '">0</text><text x="' + (W - R) + '" y="' + (H - 4) + '" text-anchor="end">' + num(xmax / 60) + ' min</text>'
    return '<figure class="chart"><figcaption>' + esc(title) + (sets.length > 1 ? '<span>' + sets.map(([label, , colour]) => '<i style="background:' + colour + '"></i>' + esc(label)).join('') + '</span>' : '') + '</figcaption><svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(title) + '">' + grid + lines + axis + '</svg></figure>'
}

// --- performance -------------------------------------------------------------------------------

function ptPerformance() {
    livePage('Performance', () => {
        const all = ptMatchesIn(),
            long = all.filter(m => (m.duration_s || 0) >= 60)
        const groups = key => [...group(long, key)].map(([k, rows]) => ({
            key: k,
            n: rows.length,
            p1: median(rows.map(r => r.fps_p1)),
            p50: median(rows.map(r => r.fps_p50)),
            p95: median(rows.map(r => r.fps_p95))
        }))
        const first = sha => String(live.ix.builds.get(sha)?.first)
        const builds = groups(m => m.build_sha).sort((a, b) => first(b.key).localeCompare(first(a.key)))
        const cards = groups(m => live.ix.sessions.get(m.session_id)?.gpu || '').sort((a, b) => (b.p50 || 0) - (a.p50 || 0)).slice(0, 14)
        const maps = [...group(all, m => m.map || 'Unknown map')].map(([map, rows]) => {
            const minutes = rows.reduce((s, r) => s + (Number(r.duration_s) || 0), 0) / 60
            return {
                map,
                n: rows.length,
                minutes,
                h50: minutes ? rows.reduce((s, r) => s + (Number(r.hitches_50) || 0), 0) / minutes : null,
                h100: minutes ? rows.reduce((s, r) => s + (Number(r.hitches_100) || 0), 0) / minutes : null,
                worst: Math.max(0, ...rows.map(r => Number(r.worst_frame_ms) || 0)),
                soldiers: Math.max(0, ...rows.map(r => Number(r.max_soldiers) || 0))
            }
        }).sort((a, b) => (b.h100 || 0) - (a.h100 || 0))
        const order = {
            newest: (a, b) => String(b.started_at).localeCompare(String(a.started_at)),
            slowest: (a, b) => (a.fps_p1 ?? 1e9) - (b.fps_p1 ?? 1e9),
            stutters: (a, b) => (b.hitches_100 || 0) / (b.duration_s || 1) - (a.hitches_100 || 0) / (a.duration_s || 1)
        }
        const list = all.slice().sort(order[ptSort] || order.newest)
        page.innerHTML = head('Performance', 'How smoothly the game ran for playtesters, ' + rangeName() + '.') + liveBar() +
            (!all.length ? emptyLive('No matches in this range. Performance numbers come from matches played with playtest mode on.') :
                '<div class="perfGrid"><section class="reviewBlock"><h3>Frame rate per build ' + infoTip('Frames per second in matches of 1 minute or longer. The bar runs from the slowest moments to the best ones. The mark is the usual frame rate.') + '</h3>' + ranges(builds, g => buildName(g.key)) + '</section>' +
                '<section class="reviewBlock"><h3>Frame rate per graphics card ' + infoTip('Same as per build, split by the tester’s graphics card.') + '</h3>' + ranges(cards, g => g.key ? gpuName(g.key) : 'Unknown graphics card') + '</section></div>' +
                '<section class="reviewBlock"><h3>Stutters per map ' + infoTip('Frames that took longer than 50 or 100 milliseconds, per minute of play. Lower is better.') + '</h3><div class="list">' + maps.map(x => '<div class="item ptRow"><div><h3>' + esc(x.map) + '</h3><p>' + esc(x.n + (x.n === 1 ? ' match · ' : ' matches · ') + num(x.minutes) + ' min played · most soldiers ' + num(x.soldiers)) + '</p></div>' + badge([num(x.h100, 2) + ' long stutters / min', x.h100 > 1 ? 'bad' : x.h100 > .2 ? 'warn' : 'good', num(x.h50, 2) + ' frames over 50 ms and ' + num(x.h100, 2) + ' over 100 ms per minute.']) + '<span class="sub" data-tip="The single slowest frame on this map.">slowest ' + num(x.worst) + ' ms</span></div>').join('') + '</div></section>' +
                '<section class="reviewBlock"><div class="row"><h3>Matches</h3><div class="spacer"></div>' + seg('ptSort', [
                    ['newest', 'Newest'],
                    ['slowest', 'Lowest frame rate'],
                    ['stutters', 'Most stutters']
                ], ptSort) + '</div><div class="list">' + list.slice(0, ptShown).map(matchRow).join('') + '</div>' + (list.length > ptShown ? '<div class="moreRow">' + btn('ptMore', 'Show ' + Math.min(40, list.length - ptShown) + ' more · ' + (list.length - ptShown) + ' left') + '</div>' : '') + '</section>')
    })
}

function ranges(groups, label) {
    if (!groups.length) return '<p>No matches of 1 minute or longer.</p>'
    const top = Math.max(30, ...groups.map(g => g.p95 || g.p50 || 0)) * 1.08,
        at = v => Math.max(0, Math.min(100, 100 * (v || 0) / top))
    return '<div class="ranges">' + groups.map(g => '<div class="rangeRow" data-tip="' + esc(g.n + (g.n === 1 ? ' match' : ' matches') + ' · slowest moments ' + num(g.p1) + ' · usually ' + num(g.p50) + ' · best moments ' + num(g.p95) + ' fps') + '"><span class="truncate">' + esc(label(g)) + '</span><div class="range"><i style="left:' + at(g.p1) + '%;width:' + Math.max(1, at(g.p95) - at(g.p1)) + '%"></i><b style="left:' + at(g.p50) + '%"></b></div><strong>' + num(g.p50) + ' fps</strong></div>').join('') + '</div><p class="legend"><i></i>Slowest to best moments <b></b>Usual frame rate</p>'
}

// --- reports: this PC, preview builds, the archive and uploads in one list ----------------------

function mergeReports(rows, d) {
    const out = new Map(rows.map(r => [r.id, {
        ...r
    }]))
    for (const f of d?.feedback || []) {
        const s = d.ix.sessions.get(f.session_id),
            t = f.match_time_s
        const extra = {
            live: true,
            session: s ? f.session_id : '',
            gpu: s?.gpu || '',
            zip: f.zip || '',
            liveShot: !!f.shot
        }
        const have = out.get(f.id)
        if (have) Object.assign(have, extra)
        else out.set(f.id, {
            id: f.id,
            date: String(f.created_at || '').slice(0, 19),
            category: f.category || 'other',
            message: f.message || '',
            build: f.build_sha ? String(f.build_sha).slice(0, 12) : '',
            seed: '',
            map: f.map || '',
            clock: typeof t === 'number' && t >= 0 ? Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0') : '',
            shot: false,
            source: 'Uploaded',
            lead: '',
            ...extra
        })
    }
    return [...out.values()].sort((a, b) => String(b.date).localeCompare(String(a.date)))
}

// The version for a report's commit when the live data knows it, else the commit.
function buildText(build) {
    if (!build || !live?.ix) return build
    for (const b of live.ix.builds.values())
        if (b.version && (String(b.sha).startsWith(build) || build.startsWith(String(b.sha)))) return b.version
    return build
}

// Reports from every place. Live ones only when signed in; the rest still works without.
async function loadReports(refresh = false) {
    const project = p
    const [local, remote] = await Promise.all([
        api(url('/feedback' + (refresh ? '?refresh=1' : ''))),
        loadLive().catch(e => ({
            problem: e.message
        }))
    ])
    if (project !== p) throw Error('The project changed.')
    reports = mergeReports(local.rows, remote?.ix ? remote : null)
    return {
        skipped: local.skipped,
        live: remote
    }
}

let inboxState = '',
    inboxProject = '',
    inboxCategory = '',
    inboxBuild = '',
    inboxPlace = '',
    inboxTracked = 0
async function inbox() {
    if (inboxProject !== p.id) {
        inboxProject = p.id
        inboxState = inboxCategory = inboxBuild = inboxPlace = ''
        inboxTracked = 0
        reportShown = 40
    }
    const token = ++inboxEpoch,
        current = p
    if (!$('#inbox')) page.innerHTML = head('Playtest notes', 'Reading reports…')
    let res
    try {
        res = await loadReports(true)
    } catch (e) {
        if (current === p && tab === 7 && token === inboxEpoch) page.innerHTML = head('Playtest notes', e.message, btn('go', 'Try again', '', 7))
        return
    }
    if (current !== p || tab !== 7 || token !== inboxEpoch || search.value) return
    const d = res.live,
        uploaded = reports.filter(r => r.live).length,
        places = [...new Set(reports.map(r => r.source))]
    const banner = p.playtestMoved ? '<p class="note">Live playtest data now shows inside Studio Desk. Add the playtest backend settings to sources.json to see uploaded reports here (see the README).</p>' : !p.playtest ? '' :
        d && d.signedIn === false ? '<div class="liveHint"><p>' + esc(d.problem || 'Only reports from this PC are shown. Sign in to add the ones playtesters uploaded.') + '</p>' + (p.mobile ? '<span class="sub">Sign in on your PC.</span>' : btn('ptSignIn', 'Sign in…', 'primary')) + '</div>' :
        d?.problem ? '<p class="note">' + esc(d.problem) + '</p>' : ''
    if (!reports.length && !res.skipped) {
        const key = todayData?.noteKey ?? (await api(url('/today')).catch(() => ({}))).noteKey
        if (current !== p || tab !== 7) return
        page.innerHTML = head('Playtest notes', 'What bothers you while you play, with a screenshot.') + banner + '<section class="todayBox emptyNotes"><h2>No notes yet</h2><p>' + (key ? 'While playing, press <kbd>' + esc(key) + '</kbd> to save a note with a screenshot.' : 'This game has no note key yet. Your coordinator can build it in.') + '</p>' + (p.mobile ? '' : '<div class="tools"><button class="primary" data-ask="Playtest note. I was doing: \nWhat happened: \nWhat I expected: ">Write a note here</button>' + (key ? '' : '<button data-ask="Please add the PlaytestFeedback plugin from our starter to the game, so I can press a key while playing and save a note with a screenshot. Tell me the key.">Ask for the key</button>') + '</div>') + '</section>'
        return
    }
    page.innerHTML = head('Playtest notes', reports.length + (reports.length === 1 ? ' report' : ' reports') + (uploaded ? ' · ' + uploaded + ' uploaded by playtesters' : '') + (res.skipped ? ' · ' + res.skipped + ' files couldn’t be read' : '')) + banner +
        '<div class="triageBar">' + ['', ...triageStates].map(x => btn('stateFilter', (x || 'All') + ' <b>' + reports.filter(r => !x || reportStatus(r) === x).length + '</b>', x === inboxState ? 'chosen' : '', x)).join('') + '</div>' +
        '<div class="tools inboxFilters"><input type="search" id="reportQuery" placeholder="Search messages, maps, builds" aria-label="Search reports" value="' + esc(reportFilter) + '"><select id="category" aria-label="Category"><option value="">All categories</option>' + opts([...new Set(reports.map(x => x.category))], inboxCategory) + '</select>' +
        (places.length > 1 ? '<select id="reportPlace" aria-label="Where it came from"><option value="">From anywhere</option>' + places.map(x => '<option value="' + esc(x) + '" ' + (x === inboxPlace ? 'selected' : '') + '>' + esc(own(placeNames, x) || x) + '</option>').join('') + '</select>' : '') +
        '<select id="reportBuild" aria-label="Build"><option value="">All builds</option>' + [...new Set(reports.map(r => r.build).filter(Boolean))].map(x => '<option value="' + esc(x) + '" ' + (x === inboxBuild ? 'selected' : '') + '>' + esc(buildText(x)) + '</option>').join('') + '</select><select id="tracked" aria-label="Task"><option>With or without a task</option><option>With a task</option><option>Without a task</option></select></div><div class="list" id="inbox"></div><div class="moreRow" id="inboxMore"></div>'
    $('#tracked').selectedIndex = inboxTracked
    for (const button of document.querySelectorAll('.triageBar button')) button.onclick = () => {
        inboxState = button.dataset.id
        reportShown = 40
        for (const el of document.querySelectorAll('.triageBar button')) el.classList.toggle('chosen', el === button)
        draw()
    }

    function draw() {
        inboxCategory = $('#category').value
        inboxTracked = $('#tracked').selectedIndex
        inboxBuild = $('#reportBuild').value
        inboxPlace = $('#reportPlace')?.value || ''
        reportFilter = $('#reportQuery').value
        const term = reportFilter.toLowerCase()
        const rows = reports.filter(r => {
            const t = p.tasks.find(x => x.report === r.id)
            return (!inboxState || reportStatus(r) === inboxState) && (!inboxBuild || inboxBuild === r.build) && (!inboxPlace || inboxPlace === r.source) && (!inboxCategory || inboxCategory === r.category) &&
                !(inboxTracked === 1 && !t) && !(inboxTracked === 2 && t) && [r.message, r.map, r.build, r.category, r.seed, r.lead, r.gpu, where(r), p.triage?.[r.id]?.note].join(' ').toLowerCase().includes(term)
        })
        $('#inbox').innerHTML = rows.slice(0, reportShown).map(reportItem).join('') || '<p>No matching reports. The game saves them in Saved/Playtest/Feedback; archived ones live in docs/playtest/reports.</p>'
        $('#inboxMore').innerHTML = rows.length > reportShown ? btn('reportMore', 'Show ' + Math.min(40, rows.length - reportShown) + ' more · ' + (rows.length - reportShown) + ' left') : ''
    }
    window.drawInbox = draw
    $('#reportQuery').oninput = () => {
        reportShown = 40
        draw()
    }
    for (const id of ['#reportBuild', '#category', '#tracked', '#reportPlace']) {
        const el = $(id)
        if (el) el.onchange = () => {
            reportShown = 40
            draw()
        }
    }
    draw()
}

function reportItem(r) {
    const t = p.tasks.find(x => x.report === r.id),
        status = reportStatus(r),
        shot = shotUrl(r)
    return btn('report', (shot ? '<img loading="lazy" src="' + shot + '" alt="">' : '<span class="noimg">No image</span>') +
        '<div><p>' + esc([r.date.slice(0, 10), r.category, r.map, r.clock && 'at ' + r.clock, buildText(r.build)].filter(Boolean).join(' · ')) + '</p><h3>' + esc(r.message.slice(0, 155) || 'No message') + '</h3><p>' + esc(p.triage?.[r.id]?.note || r.lead || where(r)) + '</p></div><span class="badge" data-tip="' + esc(own(placeTips, r.source) || 'Saved by a preview build on this PC.') + '">' + esc(t ? status + ' · ' + laneNames[stage(t)] : status) + '</span>', 'item feedback', r.id)
}

function openReport(r) {
    if (!r) return warn('This report isn’t available anymore.')
    const t = p.tasks.find(x => x.report === r.id),
        shot = shotUrl(r, true),
        replays = r.session && live?.ix ? (live.ix.files.get(r.session) || []).filter(u => u.kind === 'replay') : []
    pop('Playtest report', '<p class="sub">' + esc([where(r), r.category, r.date && when(r.date + 'Z'), r.map, r.clock && 'at ' + r.clock, r.build && 'build ' + r.build, r.seed && 'seed ' + r.seed, r.gpu].filter(Boolean).join(' · ')) + '</p><pre>' + esc(r.message || 'No message.') + '</pre>' +
        (shot ? '<a href="' + shot + '" target="_blank" rel="noopener"><img src="' + shot + '" alt="Playtest screenshot"></a>' : '<p class="sub">No screenshot.</p>') +
        (r.lead ? '<h3>Recorded follow-up</h3><pre>' + esc(r.lead) + '</pre>' : '') +
        '<div class="tools">' + (t ? btn('edit', 'Open task · ' + esc(laneNames[stage(t)]), 'primary', t.id) + btn('guided', 'Review the fix', '', t.id) : btn('triage', 'Make a task', 'primary', r.id)) +
        (r.session ? btn('ptSession', 'Session', '', r.session) : '') +
        (r.zip ? '<a class="btn" href="' + url('/playtest/file/' + r.zip) + '" download data-tip="The report with its log and saved game state.">Report files</a>' : '') +
        replays.map((u, i) => '<a class="btn" href="' + url('/playtest/file/' + u.key) + '" download>Replay' + (replays.length > 1 ? ' ' + (i + 1) : '') + ' · ' + esc(bytes(u.size_bytes)) + '</a>').join('') + '</div>' +
        '<section class="reviewBlock"><h3>What happens next ' + infoTip('Track what you found. A report with a task shows the task’s column.') + '</h3><label>Linked task<select id="reportTask"><option value="">No linked task</option>' + p.tasks.filter(x => !x.report || x === t).map(x => '<option value="' + esc(x.id) + '" ' + (x === t ? 'selected' : '') + '>' + esc(x.title) + '</option>').join('') + '</select></label><label>State<select id="reportState">' + opts(triageStates, reportStatus(r)) + '</select></label><textarea id="triageNote" rows="3" maxlength="1600" aria-label="Note" placeholder="What you found or tried">' + esc(p.triage?.[r.id]?.note || '') + '</textarea><button id="saveTriage">Save</button></section>' +
        (r.live ? '<details class="devDetails" id="gameState"><summary>For developers: saved game state</summary><pre>Loading…</pre></details>' : ''))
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
        warn('Saved.')
    }
    const state = $('#gameState')
    if (state) state.ontoggle = async () => {
        if (!state.open || state.dataset.done) return
        state.dataset.done = '1'
        try {
            const d = await api(url('/playtest/state/' + encodeURIComponent(r.id)))
            if (state.isConnected) state.querySelector('pre').textContent = d.state ? JSON.stringify(d.state, null, 2) : 'This report was sent without the game state.'
        } catch (e) {
            delete state.dataset.done
            if (state.isConnected) state.querySelector('pre').textContent = e.message
        }
    }
}

function triage(r) {
    if (!r) return warn('This report isn’t available anymore.')
    const existing = p.tasks.find(x => x.report === r.id)
    if (existing) return edit(existing.id)
    const details = [where(r), r.date, r.build && 'build ' + r.build, r.map, r.clock && 'at ' + r.clock, r.seed && 'seed ' + r.seed, r.gpu].filter(Boolean).join(' · ')
    edit('', 0, {
        ms: '',
        report: r.id,
        title: (r.message || 'Playtest feedback').slice(0, 104),
        notes: [r.message, details, r.lead, p.triage?.[r.id]?.note, 'Verify on a current build and record the result.'].filter(Boolean).join('\n\n')
    })
}

// Playtesting buttons. Everything else goes through the main handler in app.js.
document.addEventListener('click', async e => {
    const b = e.target.closest('[data-a]')
    if (!b || !p) return
    const id = b.dataset.id
    switch (b.dataset.a) {
        case 'ptRange':
            ptRange = Number(id)
            ptShown = 40
            try {
                localStorage.setItem('playtest-range', id)
            } catch {}
            return redrawLive()
        case 'ptView':
            ptView = id
            ptShown = 40
            return redrawLive()
        case 'ptSort':
            ptSort = id
            ptShown = 40
            return redrawLive()
        case 'ptMore':
            ptShown += 40
            return redrawLive()
        case 'reportMore':
            reportShown += 40
            return window.drawInbox?.()
        case 'ptRefresh':
            liveStale = true
            return tab === 7 ? inbox() : go(tab)
        case 'ptSession':
            return openSession(id)
        case 'ptMatch':
            return openMatch(id)
        case 'ptReport': {
            if (!reports.some(r => r.id === id)) await loadReports()
            return openReport(reports.find(r => r.id === id))
        }
        case 'ptSignIn': {
            pop('Connect live playtest data', liveSignIn())
            return bindSignIn(() => {
                modal.close()
                inbox()
            })
        }
        case 'ptSignOut': {
            await api(url('/playtest/signout'), {})
            live = null
            reports = reports.filter(r => r.source !== 'Uploaded')
            toast('Signed out of live playtest data on this PC.')
            return go(tab)
        }
    }
})
