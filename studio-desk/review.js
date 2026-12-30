// One review page per task: what you asked, what the agent says, proof, then yes or no.
let reviewId = '',
    reviewProject = '',
    reviewToken = 0,
    reviewShown = '',
    reviewNo = false,
    // You opened this task yourself, so it comes before what agents sent.
    taskAsked = false

const when = iso => {
    const d = new Date(iso)
    return isNaN(d) ? '' : d.toLocaleString([], {
        dateStyle: 'medium',
        timeStyle: 'short'
    })
}

function ago(iso) {
    const s = (Date.now() - new Date(iso)) / 1000
    if (!isFinite(s)) return ''
    if (s < 90) return 'just now'
    if (s < 3600) return Math.round(s / 60) + ' min ago'
    if (s < 86400) return Math.round(s / 3600) + ' h ago'
    return 'on ' + when(iso)
}

// Short status for the review queue and Overview.
const reviewStatus = t => {
    const s = stage(t),
        a = agentStates[t.id]?.state
    const m = t.merge?.state
    if (t.lane === 'Done' && t.events?.at(-1)?.kind === 'closed') return 'Closed'
    if (t.lane === 'Done') return m === 'waiting' ? 'Not in the game yet' : m === 'pr' ? 'Waiting for merge' : m === 'coordinator' ? 'Coordinator merging' : 'Approved'
    if (s === 'In progress') return a === 'waiting' ? 'Needs your answer' : m === 'integrating' ? 'Adding to the game' : 'Agent working'
    if (s === 'Review' && m === 'failed') return 'Couldn’t add it'
    if (s === 'Review') return a === 'stopped' ? 'Stopped early' : agentStates[t.id]?.updatedAt ? 'Finished ' + ago(agentStates[t.id].updatedAt) : !t.link && t.lane === 'In progress' ? 'Build ready' : 'Ready for you'
    return lastDecision(t)?.kind === 'changes' ? 'Changes requested' : laneNames[s]
}

const eventWords = {
    implementation: 'Agent started',
    review: 'A second agent started checking',
    testing: 'A test agent started',
    'agent finished': 'Agent finished',
    'agent stopped': 'Agent stopped early',
    approved: 'You said yes',
    integrate: 'The agent started adding it to the game',
    'merge held': 'Your coordinator was told not to merge it yet',
    merged: 'Added to the game',
    'merge pr': 'Waiting for its pull request to merge',
    'merge failed': 'The agent couldn’t add it to the game',
    linked: 'Agent linked',
    unlinked: 'Agent unlinked',
    previous: 'Earlier agent',
    'playtest accept': 'Playtest accepted',
    'playtest defer': 'Playtest put off',
    closed: 'Closed without a yes or no',
    reviewed: 'Code check recorded',
    tested: 'Tests recorded',
    approve: 'Approved (developer tools)',
    report: 'Test report attached',
    package: 'Build attached'
}

function eventText(e) {
    if (e.kind === 'changes') return e.sent ? 'You said no and sent notes to the agent' : 'You said no'
    if (e.kind === 'issue') return e.blocking ? 'Release blocked' : 'Release blocker cleared'
    if (e.kind === 'integrate' && e.by === 'coordinator') return 'Your coordinator was asked to add it to the game'
    if (e.kind === 'merged' && e.before && e.after) return 'Added to the game · ' + e.before.slice(0, 7) + ' → ' + e.after.slice(0, 7)
    return eventWords[e.kind] || e.kind
}

// The note is stored as "Expected: … / Saw instead: … / Also: …". This takes it apart again.
function splitNote(note = '') {
    const out = {
        expected: '',
        saw: '',
        note: ''
    }
    let key = 'note'
    for (const line of note.split('\n')) {
        const m = /^(Expected|Saw instead|Also): (.*)$/.exec(line)
        if (m) key = m[1] === 'Expected' ? 'expected' : m[1] === 'Also' ? 'note' : 'saw'
        out[key] += (out[key] ? '\n' : '') + (m ? m[2] : line)
    }
    return out
}

// no: open the notes box right away, for sending notes back to the agent.
function openReview(id, no = false) {
    if (modal.open) modal.close()
    reviewProject = p.id
    reviewId = id
    reviewNo = no
    showId = ''
    taskAsked = true
    go(12)
}

// Older results fold (today.js), so the queue only holds what you can still judge.
const reviewQueue = () => {
    const shown = shownCards()
    return reviewSplit().fresh.filter(t => !shown.has(t.id))
}

// What decides the page layout: the task's place, and whether its agent asks you something.
const shownAs = t => stage(t) + t.lane + (t.merge?.state || '') + (agentStates[t.id]?.state === 'waiting' ? ' asks' : '')

const waitText = n => n ? n + (n > 1 ? ' things wait' : ' thing waits') + ' for you.' : 'Nothing new waits for your decision.'

// Groups you opened in the queue stay open when it is drawn again.
function keepOpen(draw) {
    const groups = () => Array.from(document.querySelectorAll('.reviewQueue details')),
        open = groups().map(x => x.open)
    draw()
    groups().forEach((x, i) => x.open = open[i] ?? x.open)
}

// After a poll: redraw only if the task on screen changed place, otherwise refresh the queue.
function reviewsChanged() {
    if (showId) {
        const box = $('.reviewQueue')
        if (box) {
            keepOpen(() => box.innerHTML = queueList(reviewQueue(), null))
            $('.heading p').textContent = waitText(reviewQueue().length + shows.open.length)
        }
        return
    }
    const t = p.tasks.find(x => x.id === reviewId)
    if (!t || shownAs(t) !== reviewShown) {
        // Nothing open: only redraw when the list itself changed, so open groups stay open.
        const list = JSON.stringify(reviewSplit())
        if (!t && $('.reviewQueue.alone') && list === reviewsChanged.last) return
        reviewsChanged.last = list
        return reviews()
    }
    const box = $('.reviewQueue')
    if (!box) return
    keepOpen(() => box.innerHTML = queueList(reviewQueue(), t))
    $('.heading p').textContent = waitText(reviewQueue().length + shows.open.length)
}

// "CITY35 Larger contracts": the code goes small above the name.
function cardName(t) {
    const m = /^([A-Z]{1,6}\d+[A-Za-z]?(?:\.[A-Za-z0-9]+)*)[\s:·.-]+(.{6,})$/.exec(t.title)
    return m ? {
        code: m[1],
        name: m[2]
    } : {
        code: t.code || '',
        name: t.title
    }
}

function queueList(queue, t) {
    const older = reviewSplit().older,
        extra = !t || queue.includes(t) || older.includes(t) ? [] : [t]
    const row = x => {
        const {
            code,
            name
        } = cardName(x), cover = (x.attachments || []).find(f => isImage(f) && p.images.includes(f))
        return queueRow('data-a="guided" data-id="' + esc(x.id) + '"', x === t, cover ? '<img alt="" loading="lazy" src="' + pic(cover) + '">' : sign('game'), name, [code, reviewStatus(x)].filter(Boolean).join(' · '))
    }
    return showQueue() + [...extra, ...queue].map(row).join('') + (queue.length || shows.open.length ? '' : '<p>Nothing new to look at.</p>') + answeredList() + olderList(older, t)
}

async function reviews() {
    const token = ++reviewToken,
        current = p,
        view = run
    if (reviewProject !== p.id) {
        reviewProject = p.id;
        reviewId = sessionStorage.getItem('selected-review-' + p.id) || ''
    }
    showStage = null
    if (showFor !== p.id) {
        await loadShows().catch(() => {})
        if (view !== run || token !== reviewToken || current !== p) return
    }
    const queue = reviewQueue()
    const older = reviewSplit().older
    const x = showOpen() || (taskAsked ? null : shows.open[0])
    showId = x?.id || ''
    let t = p.tasks.find(x => x.id === reviewId) || queue[0]
    const total = queue.length + shows.open.length
    const layout = (body, now) => '<div class="reviewLayout"><div class="reviewSide">' + head('Reviews', waitText(total)) + '<select id="mobileQueue" aria-label="What to review">' + shows.open.map(y => '<option value="show:' + esc(y.id) + '" ' + (y === x ? 'selected' : '') + '>' + esc(y.question || y.title) + '</option>').join('') + [...(!now || queue.includes(now) ? [] : [now]), ...queue].map(y => '<option value="' + esc(y.id) + '" ' + (y === now ? 'selected' : '') + '>' + esc(y.title) + '</option>').join('') + (older.length ? '<optgroup label="Older results">' + older.filter(y => y !== now).map(y => '<option value="' + esc(y.id) + '">' + esc(y.title) + '</option>').join('') + '</optgroup>' : '') + '</select><div class="reviewQueue">' + queueList(queue, now) + '</div></div><div class="reviewMain">' + body + '</div><div class="phoneAnswers">' + answeredList() + '</div></div>'
    const choose = e => e.target.value.startsWith('show:') ? openShow(e.target.value.slice(5)) : openReview(e.target.value)
    if (x) {
        reviewShown = ''
        drawShow(x, body => layout(body, null))
        $('#mobileQueue').onchange = choose
        return
    }
    if (!t) {
        page.innerHTML = head('Reviews', older.length ? 'Nothing new to look at.' : 'Nothing to look at right now. Questions, pictures and videos from your agents show up here.', btn('go', 'Today', '', 13)) + (shows.answered.length ? '<div class="reviewQueue alone">' + answeredList().replace('<details', '<details open') + '</div>' : '') + (older.length ? '<div class="reviewQueue alone">' + olderList(older, null).replace('<details class="older"', '<details class="older" open') + '</div>' : '');
        reviewShown = ''
        return
    }
    reviewId = t.id
    reviewShown = shownAs(t)
    sessionStorage.setItem('selected-review-' + p.id, t.id)
    const shell = body => layout(body, t)
    page.innerHTML = shell('<div class="rvTop"><h2>' + esc(cardName(t).name) + '</h2><p class="rvIntro">Reading the agent’s report…</p></div>')
    $('#mobileQueue').onchange = choose
    const [data, report] = await Promise.all([
        api(url('/review/' + t.id)),
        t.link ? api(url('/report/' + t.id)).catch(e => ({
            available: false,
            linked: true,
            error: e.message
        })) : {
            available: false,
            linked: false
        }
    ])
    if (view !== run || token !== reviewToken || current !== p) return
    if (report.tasks && report.rev > p.rev) {
        p.tasks = report.tasks
        p.rev = report.rev
        t = p.tasks.find(x => x.id === t.id) || t
    }
    const s = stage(t),
        a = agentStates[t.id]?.state || report.state,
        last = [...(t.events || [])].reverse().find(e => e.kind === 'changes'),
        draftKey = 'decision-' + p.id + '-' + t.id,
        // Feedback you saved without sending comes back into its fields.
        saved = last && !last.sent && t.lane === 'Backlog' ? splitNote(last.note) : null,
        draft = JSON.parse(sessionStorage.getItem(draftKey) || 'null') || saved || {},
        steps = data.setup ? data.steps : [],
        tests = data.report,
        code = t.code || (t.source ? t.ms.split(' ')[0] : '')
    // Approved work only counts once it is in the version the project folder runs.
    const merge = t.merge?.state,
        missing = report.merge?.left,
        integrating = merge === 'integrating'
    const line = s === 'Done' ? 'You approved this' + (lastDecision(t)?.date ? ' ' + ago(lastDecision(t).date) : '') + (merge === 'coordinator' ? '. Your coordinator is adding it to the game.' : merge === 'pr' ? '. Its pull request still has to be merged.' : missing ? ', but its work isn’t in the game yet.' : '.') :
        s === 'In progress' && integrating && a !== 'waiting' ? 'You approved this. The agent is adding its work to the game and checking it.' :
        s === 'Review' && merge === 'failed' ? 'You approved this, but the agent couldn’t add its work to the game' + (t.merge.left === 'uncommitted' && t.merge.files?.length ? ': its copy still has files that aren’t in the game (' + t.merge.files.join(', ') + ')' : t.merge.left === 'commits' ? ': its changes aren’t in the main version yet' : '') + '. Read what it says, then try again or send notes.' :
        a === 'remote' && s === 'In progress' ? 'This agent runs on ' + (agentStates[t.id]?.machine || 'another computer') + '. Studio Desk can’t follow it, so check it in T3 before you decide.' :
        s === 'In progress' ? (a === 'waiting' ? 'The agent is waiting for your answer in T3.' : 'The agent is still working. You can decide when it’s done.') :
        s === 'Review' && !t.link && data.ready ? 'A playable build is ready. Play it, then decide.' :
        s === 'Review' ? (a === 'stopped' ? 'The agent stopped before finishing. Check what it did, then decide.' : report.updatedAt ? 'The agent finished ' + ago(report.updatedAt) + '. Check its work, then decide.' : 'Ready for your yes or no.') :
        last ? 'You asked for changes ' + ago(last.date) + '. No agent is working on them yet.' : 'Not started yet. There is nothing to review.'
    const said = report.available ? (report.empty ? '<p>The agent hasn’t written a summary yet.</p>' : '<div class="reportBody">' + report.html + '</div>') :
        report.linked ? '<p class="note">' + esc(report.error || 'Couldn’t read the agent conversation.') + '</p>' : ''
    // While the agent works, its latest message says what it is doing. It updates in place.
    const now = agentStates[t.id] || {},
        following = s === 'In progress' && t.link && !t.launch && ['working', 'waiting', 'starting'].includes(a),
        liveNow = following ? '<section class="reviewBlock liveNow"><h3><i class="dot live"></i>' + (a === 'waiting' ? 'The agent asks you' : integrating ? 'Adding it to the game' : 'What the agent is doing now') + ' ' + infoTip('Its latest message in T3. This updates by itself while the agent works.') + '</h3><p class="liveText" data-live="' + esc(t.id) + '">' + esc(now.activity || (a === 'waiting' ? 'Waiting for your answer.' : a === 'starting' ? 'Starting…' : 'Working…')) + '</p><p class="liveMeta">' + esc(liveMeta(now)) + '</p></section>' : ''
    const captures = (data.captures || []).map(x => '<a target="_blank" rel="noopener" href="' + url('/captures/' + x.id) + '"><img loading="lazy" alt="' + esc(x.label) + '" src="' + url('/captures/' + x.id) + '"><span>' + esc(x.label) + '</span></a>').join('')
    const issues = [data.finding, data.limits].filter(Boolean)
    const files = [...new Set((t.attachments || []).concat(t.evidence || []))].filter(x => p.images.includes(x) || p.docs.includes(x))
    const fileList = files.length ? '<div class="tools fileList">' + files.map(x => isImage(x) ? '<button data-a="image" data-id="' + esc(x) + '" data-tip="' + esc(x) + '"><img class="thumb" alt="" src="' + pic(x) + '"></button>' : '<button data-a="evidence" data-id="' + esc(x) + '" data-tip="Opens the document.">' + icon(3) + esc(x.split('/').pop()) + '</button>').join('') + '</div>' : ''
    const testLine = tests ? '<p>' + (tests.passed ? '✓ ' + tests.success + ' automatic tests passed' : '✕ ' + tests.failed + ' automatic tests failed') + '</p>' : ''
    const brief = t.brief || {},
        playIt = (action, tip, words) => p.mobile ? '<p class="sub">Play it on your PC.</p>' : '<button class="playIt" data-a="' + action + '" data-tip="' + tip + '">' + sign('play') + words + '</button>',
        build = data.ready ? playIt('playReview', data.direct ? 'Opens a new map in the level editor.' : 'Opens this version of the game in its own window.', 'Play this version') :
        brief.play && s === 'Review' ? playIt('playNewest', 'Starts the newest version of the game.', 'Play the game') : ''
    const tries = steps.length ? '<section><h3>What to try <span class="sub" id="tryCount"></span></h3><p>' + esc(data.setup) + '</p>' + steps.map((x, i) => '<label class="tryStep"><input type="checkbox" ' + (draft.checked?.[i] ? 'checked' : '') + '><span>' + esc(x) + '</span></label>').join('') + '</section>' : ''
    const history = [...(t.events || [])].reverse().map(e => '<li><span>' + esc(eventText(e)) + '</span> <span class="sub">' + esc(when(e.date)) + '</span>' + (e.note ? '<p>' + esc(e.note) + '</p>' : '') + '</li>').join('')
    const changes = (report.changes || []).map(x => '<a target="_blank" rel="noopener" href="' + esc(x.url) + '" data-tip="For developers: the exact code changes on GitHub.">Code change #' + Number(x.number || 0) + ' ↗</a>').join(' ') ||
        (data.pr && p.repository ? '<a target="_blank" rel="noopener" href="https://github.com/' + esc(p.repository) + '/pull/' + Number(data.pr) + '" data-tip="For developers: the exact code changes on GitHub.">Code change #' + Number(data.pr) + ' ↗</a>' : '')
    const feature = t.area || ""
    const decided = s === 'Done',
        // A laptop agent can't be followed from here, so the decision stays open for it.
        busy = (s === 'In progress' && a !== 'remote') || t.launch,
        // Agents on another machine (reported by the coordinator) can't get notes from here.
        canSend = !!t.link && !p.mobile && !['remote', 'missing'].includes(a) && !agentStates[t.id]?.machine,
        canStart = !p.mobile && !canSend,
        // Yes also brings the agent's work into the game when it isn't there yet:
        // the project's coordinator merges it, or else the agent itself.
        addIt = canSend && (missing || merge === 'failed'),
        viaCoordinator = !!p.coordinator && p.coordinator !== t.link,
        mergeBox = decided && merge === 'coordinator' ? '<section class="reviewBlock mergeBox"><h3>' + esc(coordinatorName()) + ' is adding it to the game ' + infoTip('Your coordinator merges approved work into the main version. Studio Desk checks Git and marks it as in the game once the approved version arrives.') + '</h3><p>' + (coordinatorBusy() ? 'It is working right now.' : 'It isn’t working right now. If it hasn’t merged it, ask it, or send the request again.') + (p.mobile ? ' Ask it from your PC.' : '') + '</p><div class="tools"><button data-a="openCoord">Open the coordinator</button>' + (!p.mobile && !coordinatorBusy() && canSend ? '<button data-a="askAgain" data-tip="Sends the merge request to your coordinator again. Uses your AI account.">Send the request again</button>' : '') + '</div></section>' :
        decided && (missing || merge === 'pr') ? '<section class="reviewBlock mergeBox"><h3>Not in the game yet ' + infoTip('The normal launcher runs the project folder. This work is still only in the agent’s own copy.') + '</h3>' + (merge === 'pr' && t.merge.pr ? '<p>The agent opened a pull request. It’s in the game once that is merged.</p><div class="tools"><a class="btn" target="_blank" rel="noopener" href="' + esc(t.merge.pr) + '">Open the pull request ↗</a></div>' : canSend ? '<p>' + (viaCoordinator ? 'Your coordinator merges it into the main version, checks it and reports back.' : 'The agent commits its work, merges it into the main version, checks it and reports back.') + '</p><div class="tools"><button class="primary" data-a="addToGame" data-tip="Uses your AI account and can cost credits.">Add it to the game</button></div>' : '<p class="sub">' + (p.mobile ? 'Add it to the game from your PC.' : 'Its agent isn’t available here. Ask it in T3 to merge its work.') + '</p>') + '</section>' : ''
    const {
        code: mark,
        name
    } = cardName(t), done = doneWhen(t),
        media = following ? [] : report.media?.length ? report.media.map((m, i) => ({
            title: m.label || '',
            views: [{
                m,
                src: url('/report/' + t.id + '/image/' + i)
            }]
        })) : (data.captures || []).slice(0, 4).map(x => ({
            title: x.label || '',
            views: [{
                m: {
                    type: 'image',
                    label: x.label
                },
                src: url('/captures/' + x.id)
            }]
        })),
        // Notes full of commit ids and counts were written for agents, not for you.
        inside = !t.link && /^coordinator\b|\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b/i.test(t.notes || ''),
        told = !!(brief.say || brief.play || brief.look?.length),
        plain = s === 'Review' && merge !== 'failed' && a !== 'stopped' && a !== 'remote' && !last,
        section = (title, body, css = '') => '<section' + (css ? ' class="' + css + '"' : '') + '><h3>' + title + '</h3>' + body + '</section>',
        list = rows => '<ul>' + rows.map(x => '<li>' + esc(x) + '</li>').join('') + '</ul>',
        text = x => '<p class="asWritten">' + esc(x) + '</p>'
    const wish = 'The result “' + t.title + '” is on my review page, but its text is written for agents. Please add a short explanation for me with the card command of the director-review skill: what is new, how I get there in the game and what I should look for.'
    const asked = !t.notes ? '' : section(inside ? 'Coordinator notes' : 'What you asked for', text(t.notes) + (inside && !p.mobile && p.coordinator ? '<button class="quiet ask" data-ask="' + esc(wish) + '">Ask for an explanation in plain words</button>' : ''), 'askedFor')
    const story = [
        last?.note && !decided && !saved && section('Last time you said', text(last.note) + (last.shots || []).map(x => '<a target="_blank" rel="noopener" href="' + url('/captures/' + x.id) + '"><img class="thumb" alt="Your screenshot" src="' + url('/captures/' + x.id) + '"></a>').join('')),
        (brief.play || build) && '<section class="how"><div><h3>' + (brief.play ? 'How to play' : 'Try it yourself') + '</h3>' + (brief.play ? text(brief.play) : '') + '</div>' + build + '</section>',
        brief.look?.length && section('What to look for', list(brief.look)),
        tries,
        said && !following && section('What the agent says', said),
        issues.length && section('Not finished or not checked', issues.map(text).join('')),
        tests && !tests.passed && section('Tests', testLine),
        fileList && section('Files', fileList),
        !told && !said && done.length && section('What should work now', list(done), 'doneWhen'),
        !told && asked
    ].filter(Boolean).join('')
    const split = media.length === 1 && media[0].views[0].m.type !== 'video' && story
    const tech = '<dialog id="techBox" aria-label="Technical details"><div class="row"><h2>Technical details</h2><div class="spacer"></div><button class="quiet" data-a="techClose">Close</button></div>' +
        (told && t.notes ? section(inside ? 'Coordinator notes' : 'What you asked for', text(t.notes)) : '') + ((told || said) && done.length ? section('Done when', list(done), 'doneWhen') : '') + testLine +
        '<div class="tools">' + (t.link ? '<a class="btn" target="_blank" rel="noopener" href="' + esc(t.link) + '">Open conversation ↗</a>' : '') + '<button data-a="edit" data-id="' + esc(t.id) + '">Edit task</button><button data-a="engineering" data-tip="Independent code checks, test runs and release blockers.">Developer tools…</button>' + (feature ? btn('featureDocs', 'Related documents') + btn('featureShots', 'Related screenshots') : '') + (t.report ? btn('origin', 'Original report', '', t.report) : '') + '<span id="teamActions"></span></div>' +
        (changes || data.revision ? '<p>' + changes + (data.revision ? ' <span class="sub" data-tip="' + esc(data.revision) + '">Version ' + esc(data.revision.slice(0, 8)) + '</span>' : '') + '</p>' : '') +
        (t.link ? '' : agentPanel(t)) + (history ? '<h3>History</h3><ul class="history">' + history + '</ul>' : '') + '</dialog>'
    const drawn = shell('<div class="rvTop"><p class="rvMeta"><span>' + esc([mark || code, t.area].filter(Boolean).join(' · ') || 'Task') + '</span><button class="quiet" data-a="tech">' + sign('tools') + 'Technical details</button></p><h2>' + esc(name) + '</h2>' +
        (brief.say ? '<p class="rvIntro">' + esc(brief.say) + '</p>' : '') + (plain ? '' : '<p class="reviewState ' + (a === 'stopped' && s === 'Review' ? 'danger' : '') + '">' + esc(line) + '</p>') + '</div>' + liveNow +
        '<div class="rvBody' + (split ? ' split' : '') + (media.length ? ' pictured' : '') + '">' + (media.length ? stageView(media) : '') + (story ? '<div class="story">' + story + '</div>' : '') + '</div>' + mergeBox + tech +
        '<section class="rvDecision taskAnswer" id="decision">' + (busy ? '<p class="sub">' + (t.launch ? 'Waiting for the agent to start.' : a === 'waiting' ? 'Answer the agent in T3 first. You can decide when it’s done.' : integrating ? 'The agent is adding its work to the game. This page updates when it’s done.' : 'The agent is still working. You can decide when it’s done.') + '</p>' + (a === 'waiting' && t.link ? '<a class="btn" target="_blank" rel="noopener" href="' + esc(t.link) + '">Answer the agent ↗</a>' : '') :
            '<div class="noPanel" hidden><p class="sub">Agents fix things faster when they know what you expected and what you saw.</p><label>What should happen?<textarea id="noExpected" rows="2" maxlength="1500" placeholder="For example: the squad walks over the bridge.">' + esc(draft.expected || '') + '</textarea></label><label>What happened instead?<textarea id="noSaw" rows="2" maxlength="1500" placeholder="For example: it stops at the river bank.">' + esc(draft.saw || '') + '</textarea></label><label>Anything else <span class="sub">(optional)</span><textarea id="decisionNote" rows="2" maxlength="900" placeholder="Where you saw it, how often, what you already tried.">' + esc(draft.note || (a === 'stopped' && s === 'Review' ? 'Please continue where you stopped and finish the task.' : '')) + '</textarea></label><div class="row"><label class="btn fileButton" data-tip="Add a picture of the problem. The agent gets the file.">＋ Add a screenshot<input type="file" id="decisionPhoto" accept="image/png,image/jpeg,image/webp"></label><span class="sub" id="photoName"></span></div><div id="cardMarks" class="marks" hidden></div><div class="tools">' +
            (canSend ? '<button class="primary" data-a="decideSend" data-tip="The same agent continues with your notes.">' + (saved ? 'Send saved feedback' : 'Send to the agent') + '</button>' : '') +
            (canStart ? '<button class="primary" data-a="decideStart" data-tip="Opens the start dialog with your notes. Nothing starts until you confirm.">Start an agent to fix it…</button>' : '') +
            '<button data-a="decideLater" data-tip="Saves your notes and moves the task to To do. Nothing is sent.">Save feedback without sending</button><button class="plain" data-a="decideCancel">Cancel</button></div>' + (canSend ? '<p class="sub">Sending uses your AI account and can cost credits.</p>' : p.mobile ? '<p class="sub">Send it to the agent from your PC.</p>' : agentStates[t.id]?.machine ? '<p class="sub">This agent runs on ' + esc(agentStates[t.id].machine) + '. Tell your coordinator in its chat what should change.</p>' : '') + '</div>' +
            '<div class="rvRow">' + (s === 'Review' ? '<button class="quiet" data-a="closeCard" data-id="' + esc(t.id) + '" data-tip="For results you already settled in the chat. Nothing is sent, merged or deleted.">Already settled</button>' : '') + '<div class="rvChoices"><button class="no" data-a="decideNo" data-tip="Write what should change. Nothing is sent yet.">' + (decided ? 'Reopen with notes' : sign('no') + 'No, needs changes') + '</button>' + (decided ? '' : addIt ? '<button class="yes primary" data-a="decideYes" data-tip="' + (viaCoordinator ? esc('Moves the task to Done and asks ' + coordinatorName() + ' to merge it into the main version. Uses your AI account.') : 'Your agent commits its work, merges it into the main version and checks it. Then the task is Done. Uses your AI account.') + '">' + (merge === 'failed' ? sign('replay') + 'Yes, try adding it again' : sign('yes') + 'Yes, add it to the game') + '</button>' : '<button class="yes primary" data-a="decideYes" data-tip="Moves the task to Done. Sends nothing and costs nothing.">' + sign('yes') + 'Yes, approve</button>') + '</div></div>') + '</section>')
    keepOpen(() => page.innerHTML = drawn)
    $('#mobileQueue').onchange = choose
    const openNo = field => {
        $('.noPanel').hidden = false
        $('#decision').classList.add('open')
        if (field) $(field).focus()
        $('#decision').scrollIntoView({
            block: 'nearest'
        })
    }
    const screen = $('.reviewMain .stage')
    const drawn1 = $('#cardMarks') && markList($('#cardMarks'), 1)
    if (screen) showStage = wireStage(screen, async what => {
        if (!drawn1) return warn('You can decide when the agent is done.')
        if (await drawn1.add(what, 240000)) openNo('#noExpected')
    })
    // Old checklist reviews only count for the same build and criteria.
    teamControls(t, data, t.playReview?.key === data.key ? t.playReview : null)
    safeLinks(page)
    const ticks = () => Array.from(document.querySelectorAll('.tryStep input'), x => x.checked)
    const count = () => $('#tryCount') && ($('#tryCount').textContent = '· ' + ticks().filter(Boolean).length + ' of ' + steps.length + ' work')
    count()
    const keep = () => sessionStorage.setItem(draftKey, JSON.stringify({
        note: $('#decisionNote')?.value || '',
        expected: $('#noExpected')?.value || '',
        saw: $('#noSaw')?.value || '',
        checked: ticks()
    }))
    const main = $('.reviewMain')
    main.oninput = () => {
        count();
        keep()
    }
    const photo = $('#decisionPhoto')
    if (photo) photo.onchange = () => $('#photoName').textContent = photo.files[0]?.name || ''
    if ((draft.note || draft.expected || draft.saw || reviewNo) && $('.noPanel')) {
        openNo(reviewNo && '#noExpected')
    }
    reviewNo = false

    async function decide(answer, extra, b) {
        b.disabled = true
        try {
            const payload = {
                answer,
                checked: ticks(),
                ...extra
            }
            if (answer === 'no') {
                const expected = $('#noExpected').value.trim(),
                    saw = $('#noSaw').value.trim(),
                    more = $('#decisionNote').value.trim()
                // The agent gets Expected / Saw lines it can act on, not only a verdict.
                payload.note = [expected && 'Expected: ' + expected, saw && 'Saw instead: ' + saw, more && (expected || saw ? 'Also: ' : '') + more].filter(Boolean).join('\n')
                if (!payload.note) {
                    $('#noExpected').focus()
                    return warn('Say what should happen and what you saw instead.')
                }
                if (drawn1?.marks[0]) {
                    payload.photo = drawn1.marks[0].photo
                    if (drawn1.marks[0].text) payload.note += '\nMarked picture: ' + drawn1.marks[0].text
                } else if (photo?.files[0]) payload.photo = await encodeReviewImage(photo.files[0])
            }
            const {
                preview,
                notice,
                ...res
            } = await api(url('/decide/' + t.id), payload)
            if (current !== p) return
            Object.assign(p, res)
            // For example: the coordinator couldn't be told to hold off a merge.
            if (notice) setTimeout(() => warn(notice), 5200)
            // A sent "No" retires the registered build everywhere on the page.
            if (preview) p.previewInfo[t.id] = preview
            else if (preview === null) delete p.previewInfo[t.id]
            sessionStorage.removeItem(draftKey)
            return true
        } finally {
            b.disabled = false
        }
    }

    const next = () => {
        reviewId = reviewQueue().find(x => x.id !== t.id)?.id || ''
        taskAsked = false
        if (tab === 12) reviews()
    }
    main.onclick = async e => {
        const b = e.target.closest('button')
        if (!b || b.disabled) return
        const action = b.dataset.a
        if (action === 'tech') return $('#techBox').showModal()
        if (b.closest('#techBox')) $('#techBox').close()
        if (action === 'playNewest') {
            b.disabled = true
            try {
                const d = todayData || await api(url('/today'))
                if (!d.launchers.length) return warn('There is no Play file in the project folder yet. Ask your coordinator for one.')
                await api(url('/play'), {
                    file: d.launchers[0].id
                })
                toast('Starting the game on your PC, in its own window. The first start can take a few minutes.')
            } finally {
                b.disabled = false
            }
            return
        }
        if (action === 'featureShots' || action === 'featureDocs') {
            const dest = action === 'featureShots' ? libraryState.shots : libraryState.docs
            dest.purpose = dest.q = dest.group = ''
            libraryState.topic = feature
            return go(action === 'featureShots' ? 4 : 3)
        }
        if (action === 'engineering') return taskDelivery(t)
        if (action === 'decideNo') {
            return openNo('#noExpected')
        }
        if (action === 'decideCancel') {
            $('.noPanel').hidden = true
            $('#decision').classList.remove('open')
            return
        }
        if (action === 'playReview') {
            b.disabled = true
            try {
                await api(url('/review/' + t.id), {
                    action: 'launch',
                    key: data.key,
                    rev: p.rev
                })
                warn(data.direct ? 'Opening a new map. Choose Scenario in the Map panel.' : 'Starting the game in a separate window.')
            } finally {
                b.disabled = false
            }
            return
        }
        if (action === 'addToGame' || action === 'askAgain' || (action === 'decideYes' && addIt && merge === 'failed')) {
            b.disabled = true
            try {
                Object.assign(p, await api(url('/integrate/' + t.id), {
                    again: action === 'askAgain'
                }))
            } finally {
                b.disabled = false
            }
            const state = p.tasks.find(x => x.id === t.id)?.merge?.state
            if (state === 'integrating') {
                agentStates[t.id] = {
                    ...agentStates[t.id],
                    state: 'starting'
                }
                toast('The agent is adding its work to the game.')
                poll()
            } else toast(state === 'coordinator' ? 'Your coordinator is adding it to the game.' : 'Its work is already in the game.')
            return next()
        }
        if (action === 'decideYes') {
            if (tests && !tests.passed && !confirm('Some automatic tests failed. Approve anyway?')) return
            if (addIt) {
                if (await decide('yes', {
                        integrate: true
                    }, b)) {
                    const state = p.tasks.find(x => x.id === t.id)?.merge?.state
                    if (state === 'integrating') {
                        agentStates[t.id] = {
                            ...agentStates[t.id],
                            state: 'starting'
                        }
                        toast('Approved. The agent is adding its work to the game.')
                        poll()
                    } else toast(state === 'coordinator' ? 'Approved. Your coordinator is adding it to the game.' : 'Approved. Its work is already in the game.')
                    next()
                }
                return
            }
            if (await decide('yes', {}, b)) {
                toast('Approved. Moved to Done.', 'Undo', async () => {
                    Object.assign(p, await api(url('/decide/' + t.id), {
                        answer: 'undo'
                    }))
                    openReview(t.id)
                })
                next()
            }
            return
        }
        if (action === 'decideSend' && await decide('no', {
                send: true
            }, b)) {
            // The agent picks the message up on its next poll; show it as starting until then.
            agentStates[t.id] = {
                ...agentStates[t.id],
                state: 'starting'
            }
            toast('Sent. The agent is working on your changes.')
            poll()
            return next()
        }
        if (action === 'decideLater' && await decide('no', {}, b)) {
            toast('Saved. The task is back in To do.')
            return next()
        }
        if (action === 'decideStart' && await decide('no', {}, b)) {
            next()
            const fresh = p.tasks.find(x => x.id === t.id)
            return previewLaunch(fresh, 'implementation', '', !!fresh.link)
        }
    }
}
async function encodeReviewImage(file) {
    if (file.size > 30000000 || !['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) throw Error('Choose a PNG, JPEG or WebP under 30 MB.')
    const img = await createImageBitmap(file)
    try {
        const canvas = document.createElement('canvas')
        for (const w of [1600, 1200, 900, 640, 420]) {
            const scale = Math.min(1, w / Math.max(img.width, img.height))
            canvas.width = Math.max(1, Math.round(img.width * scale));
            canvas.height = Math.max(1, Math.round(img.height * scale))
            canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height)
            const raw = canvas.toDataURL('image/jpeg', .84).split(',')[1]
            if (raw.length < 245000) return raw
        }
        throw Error('Use a smaller screenshot.')
    } finally {
        img.close()
    }
}
document.addEventListener('click', e => {
    const button = e.target.closest('[data-a="guided"]')
    if (button) openReview(button.dataset.id)
})
