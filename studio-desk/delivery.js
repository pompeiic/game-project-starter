let deliveryProject = '',
    focusTask = '',
    comparisonRows = []

function resetDelivery() {
    deliveryProject = p.id;
    focusTask = '';
    comparisonRows = []
}
const taskBy = id => p.tasks.find(t => t.id === id)
const stamp = x => esc((x.sha || 'Unknown').slice(0, 10) + (x.dirty ? ' · local changes' : ''))
const line = (name, detail = '', actions = '') => '<div class="dispatch"><div><strong>' + esc(name) + '</strong><div class="sub">' + detail + '</div></div>' + actions + '</div>'

function taskPicker() {
    if (!taskBy(focusTask)) focusTask = (p.tasks.find(t => t.lane === 'In progress') || p.tasks[0])?.id || ''
    return '<div class="tools"><label>Attach evidence to <select id="targetTask">' + p.tasks.map(t => '<option value="' + esc(t.id) + '" ' + (t.id === focusTask ? 'selected' : '') + '>' + esc(t.title) + '</option>').join('') + '</select></label>' + btn('deliveryOpen', 'Task history') + '</div>'
}

function reportText(r) {
    return r.error ? esc(r.error) : esc((r.passed ? 'Passed' : 'Check results') + ' · ' + r.success + ' succeeded · ' + r.failed + ' failed · ' + r.pending + ' pending · ' + r.warnings + ' with warnings') + (r.failures.length ? '<p class="danger">' + esc(r.failures.join(' · ')) + '</p>' : '')
}

function jobRows(rows) {
    return rows.map(j => line(j.title + ' · ' + j.status, esc(j.date + ' · ' + j.filter) + ' · ' + stamp(j) + (j.report ? '<br>' + reportText(j.report) : '') + (j.criteria ? '<details><summary>Criteria at launch</summary>' + esc(j.criteria) + '</details>' : ''), btn('deliveryOpen', 'History', '', j.task))).join('')
}
async function taskDelivery(t) {
    if (!t) return warn('Choose a task first.')
    focusTask = t.id
    if (t.launch) return pendingLaunch(t)
    const history = t.events || []
    const events = [...history].reverse().map(e => line(e.kind === 'issue' ? (e.blocking ? 'Release blocked' : 'Blocker cleared') : e.kind, esc([e.date, e.machine, e.revision, e.note, e.build?.name, e.report?.name].filter(Boolean).join(' · ')) + (e.report ? '<br>' + reportText(e.report) : ''), e.link ? '<a target="_blank" rel="noopener" href="' + esc(e.link) + '">Thread ↗</a>' : '')).join('')
    pop('Task delivery', '<div class="dispatchBody"><h3>' + esc(t.title) + '</h3><p>' + esc(t.notes) + '</p><div class="tools">' + btn('toChecks', 'Verification') + btn('toRelease', 'Releases') + btn('issue', t.blocking ? 'Clear release blocker' : 'Block release') + '</div><h3>Agent handoff</h3><label>Candidate commit<input id="candidate" placeholder="Required for review and testing" value="' + esc([...history].reverse().find(e => /^[a-f0-9]{7,40}$/.test(e.revision))?.revision || '') + '"></label><div class="tools">' + ['implementation', 'review', 'testing'].map((s, i) => btn('handoff', ['Implement…', 'Independent review…', 'Test…'][i], '', s)).join('') + '</div><h3>Record a decision</h3><textarea rows="3" maxlength="2000" id="finding" placeholder="Findings, evidence or acceptance rationale"></textarea><div class="tools">' + btn('record', 'Request changes', '', 'changes') + btn('record', 'Review passed', '', 'reviewed') + btn('record', 'Tests passed', '', 'tested') + btn('record', 'Approve', 'primary', 'approve') + '</div><p>Approval closes this task after review and testing on the same commit. It never merges or uploads.</p><h3>Evidence and activity</h3><div id="taskRuns"></div>' + events + (t.attachments || []).map(x => btn(p.images.includes(x) ? 'image' : 'evidence', esc(x), '', x)).join('') + '</div>')
    const el = $('#taskRuns'),
        d = await api(url('/delivery'))
    el.innerHTML = jobRows(d.jobs.filter(j => j.task === t.id))
}
async function postDelivery(action, extra = {}) {
    const current = p,
        t = taskBy(focusTask)
    if (!t) return warn('Choose a task first.')
    const d = await api(url('/delivery'), {
        id: t.id,
        rev: p.rev,
        action,
        ...extra
    })
    if (p !== current) return
    if (d.tasks) {
        p.tasks = d.tasks;
        p.rev = d.rev
    }
    const opened = modal.open
    go(tab)
    if (opened) taskDelivery(taskBy(t.id))
    else warn(d.job ? 'Verification queued.' : 'Evidence attached to ' + t.title)
}
async function verification() {
    const token = run
    page.innerHTML = head('Verification', 'Reading Unreal reports…')
    const d = await api(url('/delivery'))
    if (token !== run) return
    page.innerHTML = head('Verification', 'Build and run automation in the current PC checkout. Existing reports have no verified commit.', btn('go', 'Refresh', '', 9)) + '<div class="dispatchBody">' + taskPicker() + '<section class="box"><h3>Local checkout · ' + stamp(d) + '</h3>' + (d.allowed ? '<div class="tools"><input id="suite" aria-label="Test filter" placeholder="Project.UI">' + btn('runSuite', 'Build and test…', 'primary') + '</div>' : '<p>Build scripts are disabled for this project.</p>') + '<div id="jobList">' + jobRows(d.jobs) + '</div></section><h3>Automation reports · ' + d.reports.length + '</h3><input id="reportsQuery" placeholder="Filter by report or failure"><div id="reportList"></div></div>'
    const q = $('#reportsQuery')
    q.oninput = () => $('#reportList').innerHTML = d.reports.filter(r => JSON.stringify(r).toLowerCase().includes(q.value.toLowerCase())).map(r => line(r.name, esc(r.date) + ' · ' + reportText(r), r.hash ? btn('bindReport', 'Attach', '', r.hash) : '')).join('') || '<p>No matching reports.</p>'
    q.oninput()

    function refresh(data) {
        if (token !== run) return
        $('#jobList').innerHTML = jobRows(data.jobs)
        if (data.jobs.some(j => ['Queued', 'Building', 'Testing'].includes(j.status))) timer = setTimeout(async () => {
            if (token === run) refresh(await api(url('/delivery')))
        }, 5000)
    }
    refresh(d)
}
async function releases() {
    const token = run
    page.innerHTML = head('Releases', 'Checking packages…')
    const d = await api(url('/delivery'))
    if (token !== run) return
    const blockers = d.tasks.filter(t => t.blocking),
        open = d.tasks.filter(t => t.lane !== 'Done' && !t.blocking)
    const issues = rows => rows.map(t => line(t.title, esc(laneNames[stage(t)] || t.lane), btn('deliveryOpen', 'Details', '', t.id))).join('')
    page.innerHTML = head('Releases', 'Local evidence only. Confirm live branches in Steamworks.', btn('go', 'Refresh', '', 11)) + '<div class="dispatchBody">' + taskPicker() + '<h3>' + blockers.length + ' release blockers</h3>' + issues(blockers) + '<details><summary>' + open.length + ' other open tasks</summary>' + issues(open) + '</details><h3>Windows packages</h3>' + (d.builds.map(x => {
        const job = d.jobs.find(j => j.sha === x.sha && !j.dirty && x.checks['Clean source'])
        const missing = Object.values(x.checks).includes(false) || blockers.length || job?.status !== 'Passed'
        return '<section class="box"><h3>' + esc(x.name) + ' · ' + (missing ? 'Review required' : 'Check smoke evidence') + '</h3><p>' + esc(x.source) + ' · ' + esc(x.date) + '</p><div class="tools">' + Object.entries(x.checks).map(([k, v]) => '<span class="' + (v ? 'good' : 'danger') + '">' + (v ? '✓ ' : '✕ ') + esc(k) + '</span>').join('') + '</div><p>' + esc(job ? job.filter + ' · ' + job.status : 'No matching clean test run') + ' · ' + x.smoke.length + ' smoke logs, results unverified · ' + esc(x.receipt ? 'Uploaded as ' + x.receipt : 'No matching upload receipt') + '</p>' + btn('bindPackage', 'Attach package', '', x.name) + '</section>'
    }).join('') || '<p>No configured packages found.</p>') + '<h3>Steam receipts</h3>' + (d.receipts.map(x => line(x.mode + ' · ' + (x.ok ? 'OK' : 'Failed') + ' · ' + x.build, esc([x.date, x.config, x.sha, x.branch ? 'Requested branch ' + x.branch : 'No live branch requested'].join(' · ')))).join('') || '<p>No receipts.</p>') + '</div>'
}

function compareUrl(row) {
    const [left, right, a, b] = row
    return url('/compare?' + new URLSearchParams({
        left,
        right,
        ...(a ? {
            a: a.hash,
            b: b.hash
        } : {})
    }))
}
async function visualHistory() {
    const token = run
    page.innerHTML = head('Visual history', 'Updating tracked scenes…')
    const [data, refreshed] = await Promise.all([api(url('/scenes')), p.mobile || tourTab === 10 ? null : api(url('/scenes'), {})])
    if (token !== run) return
    comparisonRows = []

    function pair(row, title, detail) {
        const i = comparisonRows.push(row) - 1
        return line(title, detail, btn('diff', 'Compare', '', i))
    }
    const scan = refreshed || {
        history: data.history,
        missing: []
    }
    const tracked = Object.entries(scan.history).map(([name, h]) => {
        const last = h.at(-1)
        return line(name, h.length + ' captures · ' + stamp(last) + ' · ' + esc(last.date) + (scan.missing.includes(name) ? ' · Source missing' : ''), btn('unwatch', 'Stop tracking', '', name)) + h.slice(1).reverse().map((b, j) => {
            const a = h[h.length - j - 2]
            return pair([name, name, a, b], a.date + ' → ' + b.date, stamp(a) + ' → ' + stamp(b))
        }).join('')
    }).join('')
    const offset = comparisonRows.length
    const choices = [...new Set(data.pairs.flatMap(row => topicsFor(row[1])))].sort()
    page.innerHTML = head('Visual history', p.mobile || tourTab === 10 ? 'Showing comparisons saved on the desktop.' : 'Opening or refreshing this page archives changed files. Revisions identify the checkout at capture time.', btn('go', 'Rescan', '', 10)) + '<div class="dispatchBody"><div class="tools">' + btn('go', 'Browse screenshots', 'primary', 4) + '<span>Open a screenshot and choose Track scene.</span></div><h3>Tracked scenes · ' + Object.keys(scan.history).length + '</h3>' + (tracked || '<p>No tracked screenshots yet.</p>') + '<h3>Before and after · ' + data.pairs.length + '</h3><div class="tools"><input type="search" id="pairQuery" placeholder="Find a scene or folder"><select id="pairTopic" aria-label="Comparison feature"><option value="">All features</option>' + opts(choices) + '</select></div><div id="pairList"></div></div>'
    let limit = 24

    function filterPairs() {
        const topic = $('#pairTopic').value,
            q = $('#pairQuery').value.toLowerCase().trim()
        const rows = data.pairs.filter(row => (!topic || topicsFor(row[1]).includes(topic)) && row.join(' ').toLowerCase().includes(q))
        comparisonRows.length = offset
        $('#pairList').innerHTML = '<p>' + rows.length + ' pairs</p>' + rows.slice(0, limit).map(row => {
            const i = comparisonRows.push(row) - 1
            return btn('diff', '<img loading="lazy" src="' + pic(row[0]) + '" alt="Before"><img loading="lazy" src="' + pic(row[1]) + '" alt="After"><span>' + esc(row[1]) + '</span><b>Compare →</b>', 'compareRow', i)
        }).join('') + (rows.length > limit ? '<button id="morePairs">Show more</button>' : '')
        if ($('#morePairs')) $('#morePairs').onclick = () => {
            limit += 24;
            filterPairs()
        }
    }
    $('#pairQuery').oninput = $('#pairTopic').onchange = () => {
        limit = 24;
        filterPairs()
    }
    filterPairs()
}
async function showDiff(row) {
    const route = compareUrl(row)
    pop('Visual comparison', '<p id="diffPending">Comparing…</p>', true)
    const pending = $('#diffPending'),
        d = await api(route)
    if (!pending.isConnected || !modal.open) return
    const result = d.size + ' · ' + (d.changed == null ? 'Different dimensions. Pixel comparison skipped.' : d.changed + '% changed · ' + d.pixels + ' pixels')
    const labels = ['Before', 'After', 'Changed pixels']
    pop('Visual comparison', '<div class="dispatchBody"><p>' + esc(row[1]) + '</p><h3>' + esc(result) + '</h3><div class="diffGrid">' + ['left', 'right', 'delta'].slice(0, d.changed == null ? 2 : 3).map((v, i) => '<div>' + labels[i] + '<a target="_blank" rel="noopener" href="' + esc(route + '&view=' + v) + '"><img alt="' + labels[i] + '" src="' + esc(route + '&view=' + v) + '"></a></div>').join('') + '</div><p>Red marks channel differences above 15 out of 255. Inspect lighting and camera changes before filing a defect.</p><button class="primary" id="visualTask">Create review task</button></div>', true)
    $('#visualTask').onclick = () => edit('', 0, {
        title: ('Review ' + row[1].split('/').pop()).slice(0, 200),
        notes: [result, ...row.slice(0, 2), ...row.slice(2).map(x => x.date + ' · ' + x.sha + ' · ' + x.hash), location.origin + route].join('\n'),
        attachments: [...new Set(row.slice(0, 2))].filter(x => p.images.includes(x))
    })
}
document.addEventListener('change', e => {
    if (e.target.id === 'targetTask') focusTask = e.target.value
})
document.addEventListener('click', async e => {
    const button = e.target.closest('[data-a]')
    if (!button) return
    const {
        a,
        id
    } = button.dataset
    switch (a) {
        case 'watchScene': {
            const d = await api(url('/scenes'), {
                name: id
            })
            button.textContent = d.missing.length ? 'Unavailable' : 'Tracking ✓'
            break
        }
        case 'unwatch':
            if (confirm('Stop tracking this scene and remove its history from the list?')) {
                await api(url('/scenes'), {
                    name: id,
                    stop: true
                });
                go(10)
            }
            break
        case 'diff':
            return showDiff(comparisonRows[Number(id)])
        case 'deliveryOpen':
            return taskDelivery(taskBy(id || focusTask))
        case 'toChecks':
        case 'toRelease':
            modal.close();
            return go(a === 'toChecks' ? 9 : 11)
        case 'issue':
            return postDelivery('issue', {
                blocking: !taskBy(focusTask).blocking
            })
        case 'record':
            return postDelivery(id, {
                revision: $('#candidate').value.trim().toLowerCase(),
                note: $('#finding').value.trim()
            })
        case 'handoff': {
            const candidate = $('#candidate').value.trim().toLowerCase()
            if ((candidate || id !== 'implementation') && !/^[a-f0-9]{7,40}$/.test(candidate)) return warn('Enter a candidate commit first.')
            return previewLaunch(taskBy(focusTask), id, candidate, true)
        }
        case 'bindReport':
            return postDelivery('report', {
                hash: id
            })
        case 'bindPackage':
            return postDelivery('package', {
                name: id
            })
        case 'runSuite': {
            const filter = $('#suite').value.trim()
            if (confirm('Run the build and ' + filter + ' tests in ' + p.path + ' on this PC? This writes local build and test outputs.')) return postDelivery('verify', {
                filter
            })
        }
    }
})