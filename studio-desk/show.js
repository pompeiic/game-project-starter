// What agents show you: questions with choices, results to judge, and pictures of running work.
let shows = {
        open: [],
        answered: [],
        progress: []
    },
    showFor = '',
    showId = '',
    showStage = null,
    auto = null

const showSrc = (x, n) => url('/show/' + x.id + '/' + n)
const letter = i => String.fromCharCode(65 + i)
const showOpen = () => shows.open.find(x => x.id === showId)
// A card whose result was sent with pictures is judged there, not twice.
const shownCards = () => new Set(shows.open.map(x => x.task).filter(Boolean))
const needCount = () => shows.open.length + reviewSplit().fresh.filter(t => !shownCards().has(t.id)).length

async function loadShows() {
    const project = p
    const got = await api(url('/shows'))
    if (project !== p) return
    shows = got
    showFor = p.id
    markNav()
}

// The poll says which submissions are open. Only a change loads them.
async function showsChanged(ids) {
    if (showFor === p.id && JSON.stringify(ids) === JSON.stringify(shows.open.map(x => x.id))) return
    const known = new Set(shows.open.map(x => x.id)),
        first = showFor !== p.id
    await loadShows()
    if (tab === 13) updateCounts()
    // Never pull the page away from under an answer you are writing.
    if (tab === 12 && (!showId || !shows.open.some(x => x.id === showId)) && !document.querySelector('#showNote')?.value) reviews()
    else if (tab === 12 && $('.reviewQueue')) {
        keepOpen(() => $('.reviewQueue').innerHTML = queueList(reviewQueue(), p.tasks.find(t => !showId && t.id === reviewId)))
        if ($('.reviewMain')) $('.heading p').textContent = waitText(reviewQueue().length + shows.open.length)
    }
    if (!first && !(tab === 12 && showId) && shows.open.some(x => !known.has(x.id))) toast('An agent has something to show you.', 'Look', () => openShow(shows.open.find(x => !known.has(x.id)).id))
}

function openShow(id) {
    showId = id
    go(12)
}

const thumbOf = x => {
    const n = x.options?.find(o => o.media.length)?.media[0] ?? 0,
        m = x.media[n]
    return m ? mediaTag(m, showSrc(x, n) + (m.type === 'video' ? '#t=0.6' : ''), false) : '<span class="noThumb">?</span>'
}
const showKind = x => x.blocking ? 'Work waits for this' : x.kind === 'question' ? 'Question' : 'Result'

// The queue on the left, questions first.
const showQueue = () => shows.open.map(x => '<button data-a="openShow" data-id="' + esc(x.id) + '" class="showItem ' + (x.id === showId ? 'chosen' : '') + '">' + thumbOf(x) + '<span>' + esc(x.question || x.title) + '</span><em class="' + (x.blocking ? 'urgent' : '') + '">' + esc(showKind(x)) + ' · ' + esc(ago(x.at)) + '</em></button>').join('')

const answeredList = () => shows.answered.length ? '<details class="older answered"><summary>Your answers · ' + shows.answered.length + '</summary>' + shows.answered.map(x => {
    const a = x.answer,
        what = a.say === 'pick' ? letter(a.pick) + ' · ' + x.options[a.pick].name : a.say === 'yes' ? 'Yes' : a.say === 'no' ? 'No' : ''
    return '<div class="answeredRow">' + thumbOf(x) + '<div><b>' + esc(x.title) + '</b><p>' + esc([what, a.note].filter(Boolean).join(': ')) + '</p>' + (x.sent ? '<small>' + esc(ago(x.closed)) + '</small>' : '<button data-a="sendAgain" data-id="' + esc(x.id) + '">Not sent yet. Send again</button>') + '</div></div>'
}).join('') + '</details>' : ''

// One submission, full width: the question, the pictures, then the answer.
function drawShow(x, shell) {
    const best = x.options.findIndex(o => o.pick),
        own = x.media.map((m, n) => ({
            ...m,
            n
        })).filter(m => !x.options.some(o => o.media.includes(m.n))),
        videos = x.media.some(m => m.type === 'video'),
        draftKey = 'show-' + x.id,
        pictured = x.options.some(o => o.media.length)
    const choices = x.options.length ? '<div class="choicesGrid ' + (pictured ? 'pictured' : '') + ' n' + x.options.length + '">' + x.options.map((o, i) => '<article class="choice' + (o.pick ? ' best' : '') + '">' +
        (o.media.length ? stageGrid(o.media.map(n => ({
            ...x.media[n],
            n
        })), m => showSrc(x, m.n)) : '') +
        '<div class="choiceText"><h3><b>' + letter(i) + '</b>' + esc(o.name) + (o.pick ? '<span class="pickTag" data-tip="What the agent recommends. Your choice counts.">Agent’s pick</span>' : '') + '</h3>' + (o.text ? '<p>' + esc(o.text) + '</p>' : '') +
        '<button class="' + (o.pick ? 'primary' : '') + '" data-a="showPick" data-id="' + i + '">Choose ' + letter(i) + '</button></div></article>').join('') + '</div>' : ''
    const result = x.kind === 'result',
        written = x.kind === 'question' && !x.options.length
    page.innerHTML = shell('<section class="showTop"><p class="showMeta">' + (x.blocking ? '<span class="urgentTag">Work waits for this</span>' : '') + esc([x.who, ago(x.at)].filter(Boolean).join(' · ')) + '</p>' +
        '<h2>' + esc(x.question || x.title) + '</h2>' + (x.question ? '<p class="showTitle">' + esc(x.title) + '</p>' : '') + (x.say ? '<p class="showSay">' + esc(x.say) + '</p>' : '') + '</section>' +
        (x.weak ? '<p class="weak"><b>The agent isn’t happy with:</b> ' + esc(x.weak) + '</p>' : '') +
        '<section class="stage">' + (own.length ? stageGrid(own, m => showSrc(x, m.n)) : '') + stageBar(videos) + (x.options.length && own.length ? '<h3 class="choicesHead">Your choices</h3>' : '') +
        (pictured ? '<div class="choiceTabs" role="tablist">' + x.options.map((o, i) => '<button role="tab" data-tab="' + i + '">' + letter(i) + ' · ' + esc(o.name) + '</button>').join('') + '</div>' : '') + choices + '</section>' +
        '<section class="answerBar' + (x.options.length ? ' flow' : '') + '" id="decision"><label>' + (written ? 'Your answer' : result ? 'What should be different? <span>Needed for a no</span>' : 'Anything to add? <span>Optional. Needed if none fits</span>') +
        '<textarea id="showNote" rows="2" maxlength="4000" placeholder="' + (result ? 'For example: the impact is too weak, more dust near the ground.' : written ? '' : 'For example: B, but with the colours of A.') + '"></textarea></label><div id="marks" class="marks" hidden></div>' +
        '<div class="row">' + '<span class="sub">Tip: ✏ Draw on a picture shows the spot better than words.</span>' + '<div class="spacer"></div>' +
        (result ? '<button class="no" data-a="showNo">✕ Not yet</button><button class="yes primary" data-a="showYes">✓ Yes, that’s it</button>' : written ? '<button class="primary" data-a="showWrite">Send answer</button>' : '<button data-a="showNo">None of these</button>') + '</div><div id="showFail" class="showFail" role="alert" hidden></div></section>')
    const main = $('.reviewMain'),
        note = $('#showNote'),
        kept = JSON.parse(sessionStorage.getItem(draftKey) || '{}')
    note.value = kept.note || ''
    const marks = markList($('#marks'), 4)
    note.oninput = () => sessionStorage.setItem(draftKey, JSON.stringify({
        note: note.value
    }))
    showStage = wireStage(main, async what => await marks.add(what) && note.focus())
    phoneCompare(main, best)
    let again = null
    main.onclick = async e => {
        let b = e.target.closest('button[data-a]')
        if (!b || b.disabled) return
        if (b.dataset.a === 'showRetry') b = again
        const a = b.dataset.a
        const say = {
            showPick: 'pick',
            showYes: 'yes',
            showNo: 'no',
            showWrite: 'answer'
        } [a]
        if (!say) return
        if ((say === 'no' || say === 'answer') && !note.value.trim()) {
            note.focus()
            note.classList.add('needed')
            return warn(say === 'no' ? 'Say in one sentence what should be different.' : 'Write your answer first.')
        }
        const project = p,
            all = main.querySelectorAll('button[data-a]')
        all.forEach(y => y.disabled = true)
        try {
            const r = await api(url('/show/' + x.id + '/answer'), {
                say,
                note: note.value.trim(),
                ...(say === 'pick' ? {
                    pick: +b.dataset.id
                } : {}),
                marks: marks.marks
            })
            sessionStorage.removeItem(draftKey)
            if (project !== p) return
            if (r.tasks) {
                p.tasks = r.tasks
                p.rev = r.rev
            }
            await loadShows()
            showId = shows.open[0]?.id || ''
            if (tab === 12) reviews()
            const what = say === 'pick' ? ' · ' + letter(+b.dataset.id) + ' — ' + x.options[+b.dataset.id].name : say === 'yes' ? ' · Yes' : say === 'no' ? ' · No' : ''
            r.sent ? toast('Sent' + what) : warn('Saved, but it isn’t sent yet. Today shows it until it is.')
            poll()
        } catch (error) {
            // Stays until it worked: a message that disappears looks like a decision.
            again = b
            const box = $('#showFail')
            if (!box) throw error
            box.hidden = false
            box.innerHTML = '<p><b>Your answer hasn’t been sent.</b> Your comment is saved. ' + esc(/fetch|network/i.test(error.message) ? 'Studio Desk doesn’t answer.' : error.message) + '</p><button class="primary" data-a="showRetry">Try again</button>'
            box.scrollIntoView({
                block: 'nearest'
            })
        } finally {
            all.forEach(y => y.disabled = false)
        }
    }
}

// On a phone one picture area switches between the choices, at the same moment of the video.
function phoneCompare(main, best) {
    const cards = Array.from(main.querySelectorAll('.choicesGrid.pictured .choice'))
    if (!cards.length) return
    const tabs = main.querySelectorAll('[data-tab]')
    for (const card of cards) {
        const tiles = Array.from(card.querySelectorAll('.shotTile'))
        if (tiles.length < 2) continue
        const views = document.createElement('div')
        views.className = 'viewTabs'
        views.innerHTML = tiles.map((t, i) => '<button data-view="' + i + '">' + esc(t.dataset.label || 'View ' + (i + 1)) + '</button>').join('')
        card.querySelector('.stageGrid').after(views)
        const look = n => {
            tiles.forEach((t, i) => t.classList.toggle('front', i === n))
            views.querySelectorAll('button').forEach((b, i) => b.classList.toggle('chosen', i === n))
        }
        views.onclick = e => e.target.dataset.view && look(+e.target.dataset.view)
        look(0)
    }
    const show = n => {
        cards.forEach((c, i) => c.classList.toggle('front', i === n))
        tabs.forEach((b, i) => {
            b.classList.toggle('chosen', i === n)
            b.setAttribute('aria-selected', i === n)
        })
    }
    tabs.forEach(b => b.onclick = () => show(+b.dataset.tab))
    show(0)
}

document.addEventListener('keydown', e => {
    if (tab !== 12 || !showStage?.toggle || modal.open || e.ctrlKey || e.metaKey || e.altKey || e.target.closest('input,textarea,select,button,a,summary')) return
    if (e.key === ' ') {
        e.preventDefault()
        showStage.toggle()
    }
    if (e.key === ',' || e.key === '.') showStage.frames(e.key === '.' ? 1 : -1)
})

// --- Running work and automatic mode, on Today ------------------------------------------------
const firstOpenMilestone = () => auto?.next || ''

// The way through a milestone: what is done, what is on now, what comes next.
function milestoneLine() {
    const ms = auto?.on ? auto.milestone : firstOpenMilestone()
    if (!ms) return ''
    const all = p.tasks.filter(t => t.ms === ms && !isStep(t)),
        stages = all.filter(t => t.stage).sort((a, b) => a.stage - b.stage),
        done = all.filter(t => t.lane === 'Done').length,
        now = stages.find(t => t.lane !== 'Done')
    const head = '<div class="goalLine"><button class="plain" data-a="filter" data-id="' + esc(ms) + '" data-tip="Shows its tasks on the board"><b>' + esc(ms) + '</b></button><span class="sub">' + (stages.length ? 'Stage ' + (now ? stages.indexOf(now) + 1 : stages.length) + ' of ' + stages.length : done + ' of ' + all.length + ' done') + '</span>' + (stages.length ? '' : '<div class="progress"><i style="width:' + 100 * done / (all.length || 1) + '%"></i></div>') + '</div>'
    if (stages.length) return head + '<ol class="path">' + stages.map(t => '<li class="' + (t.lane === 'Done' ? 'done' : t === now ? 'now' : '') + '"><button class="plain" data-a="edit" data-id="' + esc(t.id) + '"><i>' + (t.lane === 'Done' ? '✓' : t.stage) + '</i><span>' + esc(t.title) + (t === now ? '<small>' + (stage(t) === 'In progress' ? 'being built' : stage(t) === 'Review' ? 'waits for you' : 'next') + '</small>' : '') + '</span></button></li>').join('') + '</ol>'
    const ask = 'Please divide the milestone “' + ms + '” into 3 to 6 stages before anyone goes on: the biggest risk first, and each stage ends with something I can see or play. Show me the stages first and wait for my yes. Use the plan command of the director-review skill.'
    return head + (p.mobile || !p.coordinator || all.length - done > 3 ? '' : '<p class="noPath">No stages yet. <button class="plain" data-ask="' + esc(ask) + '">Divide this milestone into stages</button></p>')
}

function autoCard() {
    if (!auto) return ''
    const until = auto.until && new Date(auto.until).toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit'
    })
    if (auto.on) return '<div class="autoRow on"><div><b><i class="dot live"></i>' + (auto.state === 'paused' ? 'Automatic mode waits for you' : 'Automatic mode is on') + '</b><p>' + esc(auto.why) + ' Until ' + esc(until) + ', ' + auto.rounds + (auto.rounds === 1 ? ' round' : ' rounds') + ' so far.</p></div><button data-a="autoStop" data-tip="The coordinator finishes what it is doing now. Nothing new starts.">Stop</button></div>'
    const last = auto.why && auto.state === 'stopped' ? '<p class="sub">Last time: ' + esc(auto.why) + '</p>' : ''
    if (p.mobile) return last
    const ready = p.coordinator && p.milestones.some(m => p.tasks.some(t => t.ms === m && t.lane !== 'Done' && !isStep(t)))
    return '<div class="autoRow"><div><b>Let it work on its own</b><p>It goes through a milestone and stops when it needs you.</p>' + last + '</div><button data-a="autoAsk"' + (ready ? '' : ' disabled data-tip="Needs a coordinator and a milestone with open tasks."') + '>Start…</button></div>'
}

function askAuto() {
    const list = p.milestones.filter(m => p.tasks.some(t => t.ms === m && t.lane !== 'Done' && !isStep(t)))
    pop('Automatic mode', '<p>Your coordinator keeps working through one milestone. You get a notification when it needs a decision, when it’s done or when it’s stuck.</p>' +
        '<label>Milestone<select id="autoMs">' + opts(list, firstOpenMilestone()) + '</select></label>' +
        '<label>For at most<select id="autoHours">' + [1, 2, 4, 8, 12].map(h => '<option value="' + h + '"' + (h === 1 ? ' selected' : '') + '>' + h + (h > 1 ? ' hours' : ' hour') + '</option>').join('') + '</select></label>' +
        '<ul class="autoRules"><li><b>It uses your AI plan’s allowance.</b> The time limit doesn’t limit how much. Your provider may charge for use beyond your plan.</li><li>Purchases, publishing and changes to approved designs still need your yes.</li><li>It stops at the end of the milestone, after two rounds without progress, or when you press Stop on Today, also on your phone.</li><li>This PC has to stay awake.</li></ul>' +
        '<div class="row"><div class="spacer"></div><button class="primary" id="autoGo"></button></div>')
    const name = () => $('#autoGo').textContent = 'Start for ' + $('#autoHours').value + ($('#autoHours').value === '1' ? ' hour' : ' hours')
    $('#autoHours').onchange = name
    name()
    $('#autoGo').onclick = async e => {
        e.currentTarget.disabled = true
        try {
            auto = (await api(url('/auto'), {
                on: true,
                milestone: $('#autoMs').value,
                hours: +$('#autoHours').value
            })).auto
            modal.close()
            updateCounts()
            toast('Automatic mode is on.')
        } catch (x) {
            warn(x.message)
            if ($('#autoGo')) $('#autoGo').disabled = false
        }
    }
}

document.addEventListener('click', async e => {
    const b = e.target.closest('[data-a]')
    if (!b || !p) return
    if (b.dataset.a === 'openShow') openShow(b.dataset.id)
    if (b.dataset.a === 'autoAsk') askAuto()
    if (b.dataset.a === 'autoStop') {
        auto = (await api(url('/auto'), {
            on: false
        })).auto
        updateCounts()
    }
    if (b.dataset.a === 'sendAgain') {
        b.disabled = true
        try {
            const r = await api(url('/show/' + b.dataset.id + '/answer'), {
                again: true
            })
            await loadShows()
            if (tab === 12) reviews()
            r.sent ? toast('Sent.') : warn('It still couldn’t be sent. Check that T3 is running.')
        } finally {
            b.disabled = false
        }
    }
})
