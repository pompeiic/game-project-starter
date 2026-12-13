let tourTab = -1

function steps() {
    return [
        [13, 'Choose a question', 'Start with one decision, such as “Can another player understand this scenario?” Check the active work and pending reviews. Switch projects from the sidebar. On desktop, Add project can outline a new game from an idea and references.'],
        [2, 'Find the intended behaviour', 'Locate the feature in Game design. Look for its win condition and failure state. Use project search for the feature name if it is missing. Check whether the document belongs to a design preview.'],
        [1, 'Define the finish line', 'Choose a milestone and look for the smallest observable result. A good goal is “Both co-op players see the hold timer reset.” A task count alone cannot tell you whether it works.'],
        [0, 'Make a reproducible task', 'Open a card. Check the owner, milestone and evidence. Record the build, seed, actions, expected result and actual result. Close with Escape or tap outside. Save only intentional edits.'],
        [7, 'Trace an observation', 'Open a report and compare its screenshot with the log and match clock. Search existing tasks before creating another one. Keep separate causes in separate tasks.'],
        ...(p.dashboard ? [
            [15, 'Triage a live report', 'Sign in to the dashboard. Open a report and choose Review in Studio Desk. Check the draft, remove personal details and assign an owner before saving. Use Sessions and Replays to reconstruct the match.']
        ] : []),
        [4, 'Inspect the evidence', 'Filter by feature and open a screenshot. Tap the image again to inspect the pixels. Close the enlargement to return to the same selection. Compare the same camera and resolution across builds.'],
        [10, 'Spot visual regressions', p.mobile ? 'Open an existing comparison and check both images at the same scale. Add tracking on your PC.' : 'Use Compare for a before and after pair. To follow future changes, open a screenshot and choose Track scene. Opening this page on desktop archives changed tracked files.'],
        [5, 'Hand off one outcome', p.mobile ? 'Monitor active work here. Use the T3 link on Overview to continue with your authenticated account. Keep launch and build actions on the desktop.' : 'Check for work already running. From a saved task, prepare a handoff with scope, files to avoid and acceptance tests. Review the brief and destination before launching. Use Specialists for a focused question.'],
        [12, 'Test the candidate', 'Select a task and verify its build. Reproduce the original failure, test a nearby edge case and record the outcome. Request changes with concrete steps or defer if blocked.'],
        [9, 'Check independent evidence', 'Match the test report to the candidate revision. Check the number of tests and the failures. A scripted win does not prove that the match is fun or that a real network session works.'],
        [11, 'Decide whether to ship', 'Check the packaged revision and smoke results. Record remaining risks and separate your playtest verdict from approval to release. Sharing evidence and publishing a build are separate decisions.']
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

function updateCounts() {
    if ($('#running')) $('#running').textContent = online === null ? '…' : online ? agents.filter(a => a.status === 'running').length : 'Offline'
}

function candidate(t) {
    const d = p.previewInfo[t.id],
        result = d.report
    const flag = !d.ready ? 'Build unavailable' : result && !result.passed ? 'Checks incomplete' : d.direct ? 'Level Editor' : 'Game preview'
    const name = t.title
    const proof = result ? (result.passed ? result.success + ' automated checks passed' : result.failed + ' failed · ' + result.pending + ' pending') : 'No verified test report'
    return '<article class="build"><div class="buildmeta">' + esc(flag) + '<code>' + esc(d.revision.slice(0, 8) || 'No revision') + '</code></div><h3>' + esc(name) + '</h3><p>' + esc(proof) + '</p>' + (d.finding ? '<p class="attention">' + esc(d.finding) + '</p>' : '') + btn('guided', d.ready ? 'Open review →' : 'Check candidate', '', t.id) + '</article>'
}

function nextItems() {
    const rank = t => t.playReview?.action === 'changes' || p.previewInfo[t.id]?.report?.passed === false ? 0 : t.lane === 'Review' ? 1 : !t.owner ? 2 : 3
    const items = p.tasks.filter(t => ['In progress', 'Review'].includes(t.lane)).sort((a, b) => rank(a) - rank(b))
    return items.slice(0, 6).map(t => '<div class="workRow"><div>' + esc(t.title) + '<p>' + esc([t.code, t.owner || 'Unassigned'].filter(Boolean).join(' · ')) + '</p></div>' + btn(rank(t) === 1 ? 'guided' : 'edit', rank(t) === 0 ? 'Follow up' : rank(t) === 1 ? 'Review' : rank(t) === 2 ? 'Assign' : 'Open', '', t.id) + '</div>').join('') || '<p>Choose the next playable outcome and give it an owner.</p>' + btn('go', 'Plan a milestone', '', 1)
}
async function home() {
    const token = run
    const stat = (id, label, value, key) => btn('go', '<strong id="' + key + '">' + value + '</strong>' + label, 'metric', id)
    const previews = p.tasks.filter(t => p.previewInfo[t.id])
    const lane = name => p.tasks.filter(t => t.lane === name).length
    const guideLabel = localStorage.getItem('walk-' + p.id) ? 'Resume walkthrough' : 'Start walkthrough'
    page.innerHTML = '<div class="overview">' + head(p.name, 'Production overview · ' + lane('Done') + ' of ' + p.tasks.length + ' tasks done', '<div class="tools">' + (p.mobile ? '' : '<button id="unrealSetup">Unreal setup</button>') + '<button id="startGuide">' + guideLabel + '</button></div>') +
        '<div class="pulse">' + stat(0, 'In progress', lane('In progress'), 'busy') + stat(12, 'In review', lane('Review'), 'pending') + stat(5, 'Agents running', '…', 'running') + stat(7, 'New reports', '…', 'reportsCount') + '</div>' +
        '<div class="homeGrid"><div><section id="latest" aria-live="polite">Checking local playtests…</section><div class="sectionLabel"><h2>Action queue</h2>' + btn('go', 'Task board →', 'plain', 0) + '</div><div class="queue">' + nextItems() + '</div></div>' +
        '<div><div class="sectionLabel"><h2>Playtest builds</h2>' + btn('go', 'Reviews →', 'plain', 12) + '</div><div class="tiles">' + (previews.map(candidate).join('') || '<article class="build"><h3>Plan a first playtest</h3><p>Choose a task, write down the expected result and add one edge case. You can review it without a registered executable.</p>' + btn('go', 'Choose a task', '', 0) + '</article>') + '</div><div class="tools">' + btn('go', 'Milestones', '', 1) + btn('go', 'Changes', '', 8) + btn('go', 'Verification', '', 9) + '</div></div></div>' +
        '<details class="lesson"><summary>Install Studio Desk on desktop or phone</summary><p>Use Install app in Edge or Chrome. Keep the desktop server running. ' + (p.deviceUrl ? 'On your phone, connect Tailscale with the PC owner account. Open <a href="' + esc(p.deviceUrl) + '">' + esc(p.deviceUrl) + '</a> and choose Add to Home Screen in Safari or Install app in Chrome.' : '') + '</p></details>' + (p.mobile ? '<a href="https://' + new URL(p.deviceUrl).hostname + '/">Open T3 with your account ↗</a>' : '') + '</div>'
    if ($('#unrealSetup')) $('#unrealSetup').onclick = openUnrealSetup
    $('#startGuide').onclick = $('#tour').onclick
    updateCounts()
    try {
        const res = await api(url('/feedback?refresh=1'))
        if (token !== run || !$('#latest')) return
        reports = res.rows
        const fresh = reports.filter(r => reportStatus(r) === 'New' && !p.tasks.some(t => t.report === r.id))
        $('#reportsCount').textContent = fresh.length
        const r = fresh[0] || reports[0]
        const actions = btn('go', 'Local reports', '', 7) + (p.dashboard ? btn('go', 'Live feedback', '', 15) : '')
        $('#latest').innerHTML = (r ? '<div class="feature"><div><small>' + (fresh.length ? 'NEXT TO TRIAGE' : 'LATEST REPORT') + ' · ' + esc(r.source) + '</small><h2>' + esc(r.message.slice(0, 142) || r.category) + '</h2><p>' + esc([r.category, r.date.replace('T', ' ') + ' UTC', r.build, r.seed && 'Seed ' + r.seed].filter(Boolean).join(' · ')) + '</p>' + btn('report', fresh.length ? 'Triage report →' : 'Read report →', 'primary', r.id) + '</div>' + (r.shot ? '<a href="' + reportUrl(r.id, true) + '"><img alt="Enlarge report screenshot" src="' + reportUrl(r.id) + '"></a>' : '') + '</div>' : '<h2>Start with a playtest question</h2><p>What should a player understand in the first minute? Add a task with one observable outcome, then capture evidence during play.</p>' + btn('go', 'Open task board', 'primary', 0)) + '<div class="tools">' + actions + '</div>' + (res.skipped ? '<p>' + res.skipped + ' unreadable files</p>' : '')
    } catch {
        if (token === run && $('#latest')) {
            $('#reportsCount').textContent = '—';
            $('#latest').innerHTML = 'Local reports unavailable. ' + btn('go', 'Retry', '', 13)
        }
    }
}