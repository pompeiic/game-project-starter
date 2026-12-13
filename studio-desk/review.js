// A playable check is separate from the engineering acceptance record.
let reviewId = '',
    reviewProject = '',
    reviewToken = 0
const reviewStatus = t => {
    const event = [...(t.events || [])].reverse().find(e => ['implementation', 'review', 'testing', 'tested', 'reviewed'].includes(e.kind))
    if (t.playReview && event && event.date >= t.playReview.date && (event.kind === 'implementation' || event.revision !== t.playReview.revision)) return 'Check latest candidate'
    return ({
        accept: 'Playtest accepted',
        changes: 'Changes requested',
        defer: 'Deferred',
        save: 'In review'
    } [t.playReview?.action] || 'Start review')
}

function openReview(id) {
    if (modal.open) modal.close()
    reviewProject = p.id
    reviewId = id
    go(12)
}
async function reviews() {
    const token = ++reviewToken,
        current = p,
        view = run
    if (reviewProject !== p.id) {
        reviewProject = p.id;
        reviewId = sessionStorage.getItem('selected-review-' + p.id) || ''
    }
    const queue = p.tasks.filter(t => t.lane === 'Review' || t.playReview || p.previews?.includes(t.code || t.id) || t.id === reviewId)
    const t = queue.find(t => t.id === reviewId) || queue[0]
    if (!t) {
        page.innerHTML = head('Reviews', 'Move a task to Review or open a guided review from any saved task.', btn('go', 'Task board', '', 0));
        return
    }
    reviewId = t.id
    sessionStorage.setItem('selected-review-' + p.id, t.id)
    page.innerHTML = head('Reviews', 'Preparing your checklist…')
    const data = await api(url('/review/' + t.id))
    if (view !== run || token !== reviewToken || current !== p) return
    if (data.rev !== p.rev) {
        page.innerHTML = head('Board changed', 'Refresh to load the latest review.');
        return
    }
    const prior = t.playReview,
        saved = prior?.key === data.key ? prior : null
    const draftKey = 'review-' + p.id + '-' + t.id + '-' + data.key
    const draft = JSON.parse(sessionStorage.getItem(draftKey) || 'null')
    const value = draft?.date === (saved?.date || '') ? draft : saved
    const reviewLinks = [...new Set((t.attachments || []).concat(t.evidence || []))].filter(x => p.images.includes(x) || p.docs.includes(x))
    const feature=t.area || ""
    const captions = (saved?.shots || []).map(x => '<a target="_blank" rel="noopener" href="' + url('/captures/' + x.id) + '"><img alt="Review evidence" src="' + url('/captures/' + x.id) + '">' + esc(x.label || 'Capture') + '</a>').join('')
    const frames = data.captures.map(x => '<a target="_blank" rel="noopener" href="' + url('/captures/' + x.id) + '"><img loading="lazy" alt="' + esc(x.label) + '" src="' + url('/captures/' + x.id) + '"><span>' + esc(x.label) + '</span></a>').join('')
    const linkedEvents = (t.events || []).slice().reverse().map(e => line(e.kind, esc([e.date, e.revision, e.note, e.report?.name, e.build?.name].filter(Boolean).join(' · ')) + (e.report ? '<br>' + reportText(e.report) : ''), e.link ? '<a target="_blank" rel="noopener" href="' + esc(e.link) + '">Thread ↗</a>' : '')).join('')
    const past = [...(t.pastReviews || []), ...(!saved && prior ? [prior] : [])].reverse().map(x => '<details><summary>' + esc(x.date + ' · ' + x.action + ' · ' + (x.revision || x.build || '')) + '</summary><p>' + esc(x.note) + '</p>' + x.steps.map((s, i) => line(x.checks[i], esc(s))).join('') + (x.shots || []).map(s => '<a target="_blank" rel="noopener" href="' + url('/captures/' + s.id) + '">' + esc(s.label || 'Capture') + '</a>').join(' ') + '</details>').join('')
    page.innerHTML = head('Reviews', queue.filter(x => x.lane === 'Review').length + ' awaiting review · Your verdict stays separate from engineering approval.', btn('edit', 'Edit task', '', t.id)) +
        '<div class="reviewLayout"><select id="mobileQueue" aria-label="Review task">' + queue.map(x => '<option value="' + esc(x.id) + '" ' + (x.id === t.id ? 'selected' : '') + '>' + esc(x.title) + '</option>').join('') + '</select><div class="reviewQueue"><h3>Review queue</h3>' + queue.map(x => btn('guided', '<span>' + esc(x.title) + '</span><small>' + esc(reviewStatus(x)) + '</small>', x.id === t.id ? 'chosen' : '', x.id)).join('') + '</div><div class="reviewMain"><div id="teamActions" class="tools"></div><section class="reviewBlock"><div class="over">' + esc(t.area || 'Playtest') + ' · ' + esc(t.code || t.lane) + '</div><h2>' + esc(t.title) + '</h2><p>' + esc(data.title) + '</p>' +
        (prior && !saved ? '<p class="danger">The candidate or criteria changed. Start a fresh review. Earlier findings are below.</p>' : '') +
        '<div class="reviewBuild"><div><strong>' + (data.ready ? 'Playable preview available' : 'No matching preview registered') + '</strong><p>' + (data.ready ? (data.direct ? 'Opens a fresh three-start map in the Level Editor · Seed 77' : 'Separate game window · Uses local game assets') : 'Ask an agent to prepare a playable copy and return test evidence.') + '</p></div>' + (p.mobile ? 'Launch on your PC' : data.ready ? btn('playReview', 'Launch preview', 'primary') : btn('preparePreview', 'Prepare build…')) + '</div>' +
        (frames ? '<div class="reviewShots sceneStrip">' + frames + '</div>' : '') +
        (data.finding ? '<div class="reviewLimit"><strong>Known issue</strong><p>' + esc(data.finding) + '</p></div>' : '') + '<h3>Getting started</h3><p>' + esc(data.setup) + '</p>' + (data.limits ? '<div class="reviewLimit">' + esc(data.limits) + '</div>' : '') + '</section>' +
        '<section class="reviewBlock"><div class="row"><h3>What to check</h3><div class="spacer"></div><strong id="reviewCount"></strong></div>' +
        data.steps.map((s, i) => '<label class="reviewStep"><span>' + (i + 1) + '</span><span>' + esc(s) + '</span><select aria-label="Check ' + (i + 1) + '">' + opts(['Open', 'Pass', 'Fail', 'Blocked'], value?.checks?.[i]) + '</select></label>').join('') + '</section>' +
        '<section class="reviewBlock"><h3>Feedback</h3>' + (data.revision ? '<p>Reviewing ' + esc(data.revision.slice(0, 10)) + '</p>' : '<label>Build you tested<input id="playedBuild" maxlength="100" placeholder="Build name or number" value="' + esc(value?.build || '') + '"></label>') + '<textarea rows="4" id="reviewNote" maxlength="4000" placeholder="What happened? What would you like changed?">' + esc(value?.note || '') + '</textarea><div class="reviewShots">' + captions + '</div><label>Add a screenshot<input id="reviewPhoto" type="file" accept="image/png,image/jpeg,image/webp"></label><input id="photoCaption" maxlength="140" placeholder="What should the developer look at?"><p>Save to attach a reduced copy locally. Up to eight images per review.</p>' +
        '<div class="tools">' + btn('verdict', 'Save progress', '', 'save') + btn('verdict', 'Defer', '', 'defer') + btn('verdict', 'Request changes', '', 'changes') + btn('verdict', 'Accept playtest', 'primary', 'accept') + '</div><p id="dirtyReview">' + (value && value !== saved ? 'Unsaved draft restored.' : saved ? esc(reviewStatus(t) + ' · ' + saved.date) : 'Pass all checks and record a finding to accept a specific candidate.') + '</p>' +
        (saved?.note ? btn('sendReview', 'Preview agent handoff…') : '') + '</section>' +
        '<section class="reviewBlock"><h3>Engineering and evidence</h3><p>' + esc(data.revision ? 'Candidate ' + data.revision : 'No engineering revision assigned. Record the build name in Feedback.') + '</p>' + (data.report ? '<p>' + reportText(data.report) + ' · automated checks</p>' : '<p>No verified preview test report.</p>') +
        '<div class="tools">' + (data.pr && p.repository ? '<a target="_blank" rel="noopener" href="https://github.com/'+esc(p.repository)+'/pull/' + Number(data.pr) + '">PR #' + Number(data.pr) + ' ↗</a>' : '') + btn('engineering', 'Engineering handoff') + btn('go', 'Visual history', '', 10) + (feature ? btn('featureDocs', 'Related documents') + btn('featureShots', 'Related screenshots') : '') + (t.report ? btn('origin', 'Original report', '', t.report) : '') + '</div>' +
        reviewLinks.map(x => btn(isImage(x) ? 'image' : 'evidence', esc(x), '', x)).join('') + linkedEvents + (t.link && !t.events?.some(x => x.link === t.link) ? '<a target="_blank" rel="noopener" href="' + esc(t.link) + '">Open original thread ↗</a>' : '') + past + '</section></div></div>'
    teamControls(t, data, saved)
    $('#mobileQueue').onchange = e => openReview(e.target.value)
    const checks = () => Array.from(document.querySelectorAll('.reviewStep select'), el => el.value)

    function count() {
        $('#reviewCount').textContent = checks().filter(x => x === 'Pass').length + ' / ' + data.steps.length + ' passed'
    }
    count()
    const state = () => ({
        build: $('#playedBuild')?.value || '',
        date: saved?.date || '',
        checks: checks(),
        note: $('#reviewNote').value
    })
    const body = $('.reviewMain')
    body.oninput = () => {
        count();
        sessionStorage.setItem(draftKey, JSON.stringify(state()));
        $('#dirtyReview').textContent = 'Draft in this tab. Save to keep your progress and any screenshot.'
    }
    body.onclick = async e => {
        const b = e.target.closest('button')
        if (!b || b.disabled) return
        const {
            a,
            id
        } = b.dataset
        const rev = data.revision
        if (a === 'featureShots' || a === 'featureDocs') {
            const dest = a === 'featureShots' ? libraryState.shots : libraryState.docs
            dest.purpose = dest.q = dest.group = ''
            libraryState.topic = feature
            go(a === 'featureShots' ? 4 : 3)
            return
        }
        if (a === 'engineering') return taskDelivery(t)
        if (a === 'preparePreview' || a === 'sendReview') {
            if (a === 'sendReview' && sessionStorage.getItem(draftKey)) return warn('Save the current findings before handing off.')
            const text = a === 'preparePreview' ? 'Prepare an isolated playable preview, verify it, and return build location, exact revision, test evidence, screenshots and known limitations. Leave the main checkout intact.' : 'Address the following playtest findings.\n' + saved.note + '\n' + data.steps.map((s, i) => saved.checks[i] + ' · ' + s).join('\n') + '\n' + (saved.shots || []).map(x => 'PC-only capture ' + x.label + ' · ' + location.origin + url('/captures/' + x.id)).join('\n')
            return previewLaunch({
                ...t,
                notes: (data.finding ? 'Known issue · ' + data.finding + '\n' : '') + text + '\n\n' + t.notes
            }, 'implementation', rev, true)
        }
        if (!['playReview', 'verdict'].includes(a)) return
        const action = a === 'playReview' ? 'launch' : id
        if (action === 'changes' && !confirm('Move this task to In progress with your findings? No agent will start until you confirm a handoff.')) return
        if (action === 'accept' && checks().some(x => x !== 'Pass')) return warn('Pass all checks before accepting this playtest.')
        const payload = {
            ...state(),
            key: data.key,
            rev: data.rev,
            action
        }
        b.disabled = true
        try {
            const photo = $('#reviewPhoto').files[0]
            if (photo && action !== 'launch') {
                payload.label = $('#photoCaption').value
                payload.photo = await encodeReviewImage(photo)
            }
            if (current !== p || !body.isConnected) return
            const result = await api(url('/review/' + t.id), payload)
            if (action === 'launch') return warn(data.direct ? 'Opening a new map. Choose Scenario in the Map panel.' : 'Starting the preview in a separate window.')
            sessionStorage.removeItem(draftKey)
            if (current !== p) return
            Object.assign(p, result)
            if (body.isConnected) {
                const scroll = window.scrollY
                await reviews();
                window.scrollTo(0, scroll);
                warn(action === 'changes' ? 'Moved to In progress. Preview the handoff to send feedback.' : 'Review saved locally.')
            }
        } finally {
            b.disabled = false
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