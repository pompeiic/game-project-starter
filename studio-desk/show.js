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
// A link can also lead to running work or to something you already answered.
const findShow = id => [...shows.open, ...shows.progress, ...shows.answered].find(x => x.id === id)
const showOpen = () => findShow(showId)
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
    if (tab === 12 && (!showId || !showOpen()) && !document.querySelector('#showNote')?.value) reviews()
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

// One line in the queue: a small picture, the name and what it is.
const queueRow = (attrs, chosen, thumb, name, small, urgent = false) => '<button ' + attrs + ' class="queueRow' + (chosen ? ' chosen' : '') + '"' + (chosen ? ' aria-current="true"' : '') + '><i class="mini">' + thumb + '</i><span>' + esc(name) + '<em class="' + (urgent ? 'urgent' : '') + '">' + esc(small) + '</em></span></button>'
// Questions first.
const showQueue = () => shows.open.map(x => queueRow('data-a="openShow" data-id="' + esc(x.id) + '"', x.id === showId, thumbOf(x), x.title || x.question, x.blocking ? 'Question · work is waiting' : showKind(x) + ' · ' + ago(x.at), x.blocking)).join('')

const answeredList = () => shows.answered.length ? '<details class="older answered"><summary>Your answers · ' + shows.answered.length + '</summary>' + shows.answered.map(x => {
    const a = x.answer,
        what = a.say === 'pick' ? letter(a.pick) + ' · ' + x.options[a.pick].name : a.say === 'yes' ? 'Yes' : a.say === 'no' ? 'No' : ''
    return '<div class="answeredRow">' + thumbOf(x) + '<div><b>' + esc(x.title) + '</b><p>' + esc([what, a.note].filter(Boolean).join(': ')) + '</p>' + (x.sent ? '<small>' + (x.sent === 'agent' ? 'Sent to the agent' : 'Sent to your coordinator') + ' · ' + esc(ago(x.closed)) + '</small>' : '<button data-a="sendAgain" data-id="' + esc(x.id) + '">Not sent yet. Send again</button>') + '</div></div>'
}).join('') + '</details>' : ''

// One submission: the question, the pictures, then one row to answer.
function drawShow(x, shell) {
    const best = x.options.findIndex(o => o.pick),
        view = n => ({
            m: x.media[n],
            src: showSrc(x, n)
        }),
        own = x.media.map((m, n) => n).filter(n => !x.options.some(o => o.media.includes(n))),
        pictured = x.options.some(o => o.media.length),
        draftKey = 'show-' + x.id,
        result = x.kind === 'result',
        written = x.kind === 'question' && !x.options.length
    const panes = [
        ...own.map(n => ({
            title: x.media[n].label || '',
            views: [view(n)]
        })),
        ...(pictured ? x.options.map((o, i) => ({
            letter: letter(i),
            title: o.name,
            text: o.text,
            views: o.media.map(view)
        })) : [])
    ]
    const advice = [
        best >= 0 && 'The agent recommends <b>' + letter(best) + ' · ' + esc(x.options[best].name) + '</b>.',
        x.weak && (best >= 0 ? 'Weak spot: ' : '<b>Weak spot:</b> ') + esc(x.weak)
    ].filter(Boolean).join(' ')
    const ask = result ? 'What should be different?' : 'What would fit better?'
    if (x.kind === 'progress' || x.answer) {
        const a = x.answer,
            said = a && (a.say === 'pick' ? 'You chose ' + letter(a.pick) + ' · ' + x.options[a.pick].name + '.' : a.say === 'yes' ? 'You approved this.' : a.say === 'no' ? 'You asked for changes.' : 'You answered this.')
        page.innerHTML = shell('<div class="rvTop"><p class="rvMeta"><span>' + esc([x.who, ago(x.at)].filter(Boolean).join(' · ')) + '</span></p><h2>' + esc(x.question || x.title) + '</h2>' + (x.say ? '<p class="rvIntro">' + esc(x.say) + '</p>' : '') + '</div>' +
            (panes.length ? stageView(panes) : '') +
            '<section class="rvDecision" id="decision"><div class="rvRow"><p class="sub">' + esc(a ? [said, a.note].filter(Boolean).join(' ') : 'Work in progress. Nothing to decide yet.') + '</p><div class="rvChoices"><button data-ask="' + esc('About “' + x.title + '”: ') + '">' + sign('note') + 'Say something about it</button></div></div></section>')
        const look = $('.reviewMain .stage')
        if (look) {
            look.querySelectorAll('[data-stage=mark]').forEach(b => b.remove())
            showStage = wireStage(look, () => {})
        }
        return
    }
    page.innerHTML = shell('<div class="rvTop"><p class="rvMeta">' + (x.blocking ? '<span class="waitTag">' + sign('clock') + 'Work is waiting</span>' : '') + '<span>' + esc([x.question && x.title, x.who, ago(x.at)].filter(Boolean).join(' · ')) + '</span></p>' +
        '<h2>' + esc(x.question || x.title) + '</h2>' + (x.say ? '<p class="rvIntro">' + esc(x.say) + '</p>' : '') + '</div>' +
        (panes.length ? stageView(panes) : '') + (advice ? '<p class="advice">' + advice + '</p>' : '') +
        (x.options.length && !pictured ? '<div class="textChoices">' + x.options.map((o, i) => '<div><b class="letter">' + letter(i) + '</b><span><strong>' + esc(o.name) + '</strong>' + (o.text ? '<br>' + esc(o.text) : '') + '</span></div>').join('') + '</div>' : '') +
        '<section class="rvDecision' + (written ? ' open' : '') + '" id="decision"><div class="notePanel"' + (written ? '' : ' hidden') + '><label><span id="noteName">' + (written ? 'Your answer' : 'Your note') + '</span><textarea id="showNote" rows="2" maxlength="4000"></textarea></label><div id="marks" class="marks" hidden></div></div>' +
        '<div id="showFail" class="showFail" role="alert" hidden></div>' +
        '<div class="rvRow">' + (written ? '' : '<button class="quiet extra" data-a="noteOpen">' + sign('note') + 'Add note</button>') + '<div class="rvChoices">' +
        (result ? '<button class="no" data-a="showNo">' + sign('no') + 'No, needs changes</button><button class="yes primary" data-a="showYes">' + sign('yes') + 'Yes, approve</button>' :
            written ? '<button class="primary" data-a="showWrite">Send answer</button>' :
            '<button class="no quiet" data-a="showNo">' + (x.options.length > 2 ? 'None of these' : 'Neither') + '</button>' + x.options.map((o, i) => '<button class="primary" data-a="showPick" data-id="' + i + '" data-tip="' + esc(o.name) + '">Choose ' + letter(i) + '</button>').join('')) +
        (written ? '' : '<button class="quiet inAsk" data-a="askCancel">Cancel</button><button class="primary inAsk" data-a="showNo">Send feedback</button>') + '</div></div></section>')
    const main = $('.reviewMain'),
        note = $('#showNote'),
        box = $('#decision'),
        panel = $('.notePanel'),
        extra = box.querySelector('.extra'),
        kept = JSON.parse(sessionStorage.getItem(draftKey) || '{}')
    note.value = kept.note || ''
    const marks = markList($('#marks'), 4)
    const openNote = (asking = false) => {
        panel.hidden = false
        box.classList.add('open')
        box.classList.toggle('asking', asking)
        if (!written) $('#noteName').textContent = asking ? ask : 'Your note'
        if (extra) extra.hidden = true
        note.focus()
        box.scrollIntoView({
            block: 'nearest'
        })
    }
    const closeNote = () => {
        box.classList.remove('asking')
        if (note.value.trim() || marks.marks.length) return $('#noteName').textContent = 'Your note'
        panel.hidden = true
        box.classList.remove('open')
        if (extra) extra.hidden = false
    }
    if (note.value && !written) {
        panel.hidden = false
        box.classList.add('open')
        extra.hidden = true
    }
    note.oninput = () => sessionStorage.setItem(draftKey, JSON.stringify({
        note: note.value
    }))
    const screen = main.querySelector('.stage')
    if (screen) showStage = wireStage(screen, async what => await marks.add(what) && openNote(box.classList.contains('asking')))
    let again = null
    main.onclick = async e => {
        let b = e.target.closest('button[data-a]')
        if (!b || b.disabled) return
        if (b.dataset.a === 'showRetry') b = again
        const a = b.dataset.a
        if (a === 'noteOpen') return openNote()
        if (a === 'askCancel') return closeNote()
        // The first No opens the field, the button next to it sends.
        if (a === 'showNo' && !b.classList.contains('inAsk')) return openNote(true)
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

document.addEventListener('keydown', e => {
    if (tab !== 12 || !showStage?.toggle || document.querySelector('dialog[open]') || e.ctrlKey || e.metaKey || e.altKey || e.target.closest('input:not([type=range]),textarea,select')) return
    const key = e.key.toLowerCase()
    // Space on a button presses that button.
    if (key === ' ' && e.target.closest('button,a,summary')) return
    if (key === ' ' || key === 'k') {
        e.preventDefault()
        showStage.toggle()
    }
    if (key === ',' || key === '.') showStage.frames(key === '.' ? 1 : -1)
    if (key === 'r') showStage.replay()
    if (key === 'f') showStage.full()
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
    return head + (!p.coordinator || all.length - done > 3 ? '' : '<p class="noPath">No stages yet. <button class="plain" data-ask="' + esc(ask) + '">Divide this milestone into stages</button></p>')
}

function autoCard() {
    if (!auto) return ''
    const until = auto.until && new Date(auto.until).toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit'
    })
    if (auto.on) return '<div class="autoRow on"><div><b><i class="dot live"></i>' + (auto.state === 'paused' ? 'Automatic mode waits for you' : 'Automatic mode is on') + '</b><p>' + esc(auto.why) + ' Until ' + esc(until) + ', ' + auto.rounds + (auto.rounds === 1 ? ' round' : ' rounds') + ' so far.</p></div><button data-a="autoStop" data-tip="The coordinator finishes what it is doing now. Nothing new starts.">Stop</button></div>'
    const last = auto.why && auto.state === 'stopped' ? '<p class="sub">Last time: ' + esc(auto.why) + '</p>' : ''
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
