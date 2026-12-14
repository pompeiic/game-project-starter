let tourTab = -1

function steps() {
    return [
        [13, 'Choose a question', 'Start with one decision, such as “Can another player understand this scenario?” Check the active work and pending reviews. Switch projects from the sidebar. On desktop, Add project can outline a new game from an idea and references.'],
        [2, 'Find the intended behaviour', 'Locate the feature in Game design. Look for its win condition and failure state. Use project search for the feature name if it is missing. Check whether the document belongs to a design preview.'],
        [1, 'Define the finish line', 'Choose a milestone and look for the smallest observable result. A good goal is “Both co-op players see the hold timer reset.” A task count alone cannot tell you whether it works.'],
        [0, 'Write a task anyone can check', 'Open a card. Check the owner, milestone and evidence. Record the build, seed, actions, expected result and actual result. Close with Escape or tap outside. Save only intentional edits.'],
        [7, 'Trace an observation', p.playtest ? 'Reports from this PC and from playtesters are in one list. Open one and compare its screenshot with the map and match time. Search existing tasks before making another one. Keep separate causes in separate tasks.' : 'Open a report and compare its screenshot with the map and match time. Search existing tasks before making another one. Keep separate causes in separate tasks.'],
        ...(p.playtest ? [
            [16, 'Follow a playtest', 'Open a session to see the tester’s computer, matches, reports and files. Performance shows where the game ran slowly. Sign in once with your playtest account if asked.']
        ] : []),
        [4, 'Inspect the evidence', 'Filter by feature and open a screenshot. Tap the image again to inspect the pixels. Close the enlargement to return to the same selection. Compare the same camera and resolution across builds.'],
        [10, 'Spot what changed on screen', p.mobile ? 'Open an existing comparison and check both images at the same scale. Add tracking on your PC.' : 'Use Compare for a before and after pair. To follow future changes, open a screenshot and choose Track scene. Opening this page on desktop archives changed tracked files.'],
        [5, 'Hand a task to an agent', p.mobile ? 'See which agents are working. Starting agents stays on the PC.' : 'Open a task and choose Save & start agent. Check the instructions, then start. The card moves to Agent working while the agent runs and to Your review when it is done. If an agent already works on a task, open the task and link it.'],
        [12, 'Say yes or no', 'Open a task under Your review. Read what the agent says and look at the proof. Yes moves the task to Done. With No you write what should change, then send it to the agent or save it for later.'],
        [9, 'Check the automatic tests', 'For developers: build the game and run its automatic tests on this PC. Passing tests show the code works. They can’t tell whether a match is fun.'],
        [11, 'Before a release', 'For developers: check the packaged build and its test results before publishing. Nothing is uploaded from here.']
    ]
}

function stopTour() {
    $('#guide').replaceChildren()
    tourTab = -1
}

function tour(index) {
    const list = steps(),
        key = 'walk-' + p.id
    if (index >= list.length) {
        localStorage.removeItem(key)
        stopTour()
        go(13)
        warn('Walkthrough complete. Reopen it anytime.')
        return
    }
    const [screen, title, body] = list[index]
    localStorage.setItem(key, index)
    tourTab = screen
    go(screen)
    $('#guide').innerHTML = '<section class="lesson"><small>WORKFLOW · ' + (index + 1) + ' / ' + list.length + '</small><h2>' + esc(title) + '</h2><p>' + esc(body) + '</p><div class="tools">' + (index ? '<button id="restart">Restart</button><button id="prev">Back</button>' : '') + '<button id="next" class="primary">' + (index === list.length - 1 ? 'Finish' : 'Next · ' + tabs[list[index + 1][0]]) + '</button><button id="pause">Pause</button></div></section>'
    $('#next').onclick = () => tour(index + 1)
    $('#pause').onclick = stopTour
    if (index) {
        $('#restart').onclick = () => tour(0)
        $('#prev').onclick = () => tour(index - 1)
    }
    $('#guide').scrollIntoView({
        block: 'nearest'
    })
}
$('#tour').onclick = () => {
    if (p) tour(Math.min(Number(localStorage.getItem('walk-' + p.id)) || 0, steps().length - 1))
}

// Overview numbers follow the board: an agent working, your review, a question waiting for you.
function updateCounts() {
    const count = (id, n) => $('#' + id) && ($('#' + id).textContent = n)
    count('busy', p.tasks.filter(t => stage(t) === 'In progress').length)
    count('pending', p.tasks.filter(t => stage(t) === 'Review').length)
    count('asking', online === null ? '…' : online ? p.tasks.filter(t => agentStates[t.id]?.state === 'waiting').length : '—')
    if ($('#needsYou')) $('#needsYou').innerHTML = nextItems()
    if ($('#workingNow')) $('#workingNow').innerHTML = workingItems()
}

// Busy agents and their latest message, with or without a task.
function workingItems() {
    if (online === null) return '<p>Asking T3…</p>'
    if (!online) return '<p>T3 isn’t reachable, so Studio Desk can’t see your agents.</p>'
    const busy = agents.filter(x => ['working', 'waiting'].includes(x.state))
    return busy.slice(0, 5).map(x => {
        const t = p.tasks.find(o => o.link === x.link),
            coord = x.link === p.coordinator
        return '<div class="workRow"><div>' + (coord ? 'Coordinator · ' : '') + esc(t ? t.title : x.title) + '<p class="liveLine">' + esc(x.activity || (x.state === 'waiting' ? 'Waiting for your answer.' : 'Working…')) + '</p></div>' + (coord ? '<button data-a="openCoord" data-tip="Opens the chat with your coordinator.">Chat</button>' : t ? btn('guided', 'Follow', '', t.id) : '<a class="btn" target="_blank" rel="noopener" href="' + esc(x.link) + '" data-tip="Opens its conversation in T3.">Open ↗</a>') + '</div>'
    }).join('') + (busy.length > 5 ? btn('go', 'All agents →', 'plain', 5) : '') || '<p>No agent is working right now.</p>'
}

function candidate(t) {
    const d = p.previewInfo[t.id],
        result = d.report
    const flag = !d.ready ? 'Not ready to play' : result && !result.passed ? 'Some tests failed' : d.direct ? 'Level editor build' : 'Ready to play'
    const name = t.title
    const proof = result ? (result.passed ? result.success + ' automatic tests passed' : result.failed + ' automatic tests failed') : 'No test results'
    return '<article class="build"><div class="buildmeta"><span data-tip="' + esc(d.revision ? 'Version ' + d.revision.slice(0, 10) : 'No version recorded') + '">' + esc(flag) + '</span></div><h3>' + esc(name) + '</h3><p>' + esc(proof) + '</p>' + (d.finding ? '<p class="attention">' + esc(d.finding) + '</p>' : '') + btn('guided', d.ready ? 'Review →' : 'Details', '', t.id) + '</article>'
}

// Only what needs you: a question from an agent, a finished task, changes nobody works on yet.
function nextItems() {
    const rows = p.tasks.map(t => {
        const s = stage(t),
            a = agentStates[t.id]?.state
        if (a === 'waiting' && t.link) return [0, t, 'Needs your answer', '<a class="btn" target="_blank" rel="noopener" href="' + esc(t.link) + '" data-tip="Opens its conversation in T3.">Answer the agent ↗</a>']
        if (s === 'Review') return [1, t, reviewStatus(t), btn('guided', 'Review', '', t.id)]
        if (t.lane === 'Done' && t.merge?.state === 'waiting') return [2, t, 'Not in the game yet', btn('guided', 'Add it…', '', t.id)]
        // Notes saved for later: send them to the same agent from the review, or start one.
        if (s === 'Backlog' && lastDecision(t)?.kind === 'changes') return [2, t, 'Changes requested', t.link && ['finished', 'stopped'].includes(a) ? '<button data-a="sendNotes" data-id="' + esc(t.id) + '" data-tip="Your notes go back to the same agent.">Send notes…</button>' : '<button data-a="startFor" data-id="' + esc(t.id) + '" data-tip="Shows the agent’s instructions first. Nothing starts until you confirm.">Start agent…</button>']
        if (s === 'Backlog' && t.lane === 'In progress') return [3, t, 'Marked as started', online && agents.some(x => !x.settled && !p.tasks.some(o => o.link === x.link)) ? '<button data-a="linkFor" data-id="' + esc(t.id) + '" data-tip="Pick the conversation that works on it.">Link agent…</button>' : btn('edit', 'Open task', '', t.id)]
        return null
    }).filter(Boolean).sort((x, y) => x[0] - y[0])
    const working = p.tasks.filter(t => stage(t) === 'In progress').length
    return rows.slice(0, 7).map(([, t, why, action]) => '<div class="workRow"><div>' + esc(t.title) + '<p>' + esc([t.code, why].filter(Boolean).join(' · ')) + '</p></div>' + action + '</div>').join('') + (rows.length > 7 ? btn('go', 'See all on the board →', 'plain', 0) : '') ||
        '<p>Nothing needs you right now.' + (working ? ' ' + working + (working > 1 ? ' agents are' : ' agent is') + ' working.' : '') + '</p>' + btn('go', 'Open the task board', '', 0)
}
async function home() {
    const token = run
    const stat = (id, label, value, key, tip) => '<button class="metric" data-a="go" data-id="' + id + '" data-tip="' + esc(tip) + '"><strong id="' + key + '">' + value + '</strong>' + label + '</button>'
    const previews = p.tasks.filter(t => p.previewInfo[t.id] && t.lane !== 'Done')
    const done = p.tasks.filter(t => t.lane === 'Done').length
    const guideLabel = localStorage.getItem('walk-' + p.id) ? 'Resume walkthrough' : 'Start walkthrough'
    page.innerHTML = '<div class="overview">' + head(p.name, done + ' of ' + p.tasks.length + ' tasks done', '<div class="tools">' + (p.mobile ? '' : '<button id="unrealSetup">Unreal setup</button>') + '<button id="startGuide">' + guideLabel + '</button></div>') +
        '<div class="pulse">' + stat(0, 'Agent working', '…', 'busy', 'Tasks an agent is working on right now. Agents without a task don’t count.') + stat(12, 'Your review', '…', 'pending', 'Finished work waiting for your yes or no.') + stat(5, 'Needs your answer', '…', 'asking', 'Agents that asked you something in T3.') + stat(7, 'New reports', '…', 'reportsCount', 'Playtest reports nobody has looked at yet.') + '</div>' +
        '<div class="homeGrid"><div><section id="latest" aria-live="polite">Checking playtest reports…</section><div class="sectionLabel"><h2>Needs you</h2>' + btn('go', 'Task board →', 'plain', 0) + '</div><div class="queue" id="needsYou">' + nextItems() + '</div><div class="sectionLabel"><h2>Working now ' + infoTip('Each busy agent’s latest message from T3. Updates every few seconds.') + '</h2>' + btn('go', 'Agents →', 'plain', 5) + '</div><div class="queue" id="workingNow">' + workingItems() + '</div></div>' +
        '<div><div class="sectionLabel"><h2>Playable builds</h2>' + btn('go', 'Reviews →', 'plain', 12) + '</div><div class="tiles">' + (previews.map(candidate).join('') || '<article class="build"><h3>No playable build yet</h3><p>When an agent registers a build for a task, you can play it from here before saying yes or no.</p>' + btn('go', 'Open the task board', '', 0) + '</article>') + '</div><div class="tools">' + btn('go', 'Milestones', '', 1) + '</div></div></div>' +
        '<details class="lesson"><summary>Install Studio Desk on desktop or phone</summary><p>Use Install app in Edge or Chrome. Keep the desktop server running. ' + (p.deviceUrl ? 'On your phone, connect Tailscale with the PC owner account. Open <a href="' + esc(p.deviceUrl) + '">' + esc(p.deviceUrl) + '</a> and choose Add to Home Screen in Safari or Install app in Chrome.' : '') + '</p></details>' + (p.mobile ? '<a href="https://' + new URL(p.deviceUrl).hostname + '/">Open T3 with your account ↗</a>' : '') + '</div>'
    if ($('#unrealSetup')) $('#unrealSetup').onclick = openUnrealSetup
    $('#startGuide').onclick = $('#tour').onclick
    updateCounts()
    try {
        const res = await loadReports(true)
        if (token !== run || !$('#latest')) return
        const fresh = reports.filter(r => reportStatus(r) === 'New' && !p.tasks.some(t => t.report === r.id))
        $('#reportsCount').textContent = fresh.length
        const r = fresh[0] || reports[0]
        const actions = btn('go', 'All reports', '', 7) + (p.playtest ? btn('go', 'Playtest summary', '', 14) : '')
        $('#latest').innerHTML = (r ? '<div class="feature"><div><small>' + (fresh.length ? 'New player report' : 'Latest player report') + ' · ' + esc(where(r)) + '</small><h2>' + esc(r.message.slice(0, 142) || r.category) + '</h2><p>' + esc([r.category, when(r.date + 'Z'), r.seed && 'Seed ' + r.seed].filter(Boolean).join(' · ')) + '</p>' + btn('report', 'Read report →', 'primary', r.id) + '</div>' + (shotUrl(r) ? '<a href="' + shotUrl(r, true) + '"><img alt="Enlarge report screenshot" src="' + shotUrl(r) + '"></a>' : '') + '</div>' : '<h2>Start with a playtest question</h2><p>What should a player understand in the first minute? Add a task with one observable outcome, then capture evidence during play.</p>' + btn('go', 'Open task board', 'primary', 0)) + '<div class="tools">' + actions + '</div>' + (res.skipped ? '<p>' + res.skipped + ' unreadable files</p>' : '')
    } catch {
        if (token === run && $('#latest')) {
            $('#reportsCount').textContent = '—';
            $('#latest').innerHTML = 'Reports unavailable. ' + btn('go', 'Retry', '', 13)
        }
    }
}