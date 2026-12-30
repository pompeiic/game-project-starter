// The panel follows the project. Polling updates messages without replacing drafts or answers.
let coordOpen = false,
    coordTimer = 0,
    coordFor = '',
    coordSign = '',
    coordRead = 0,
    coordPending = { link: '', count: null, checked: 0 },
    coordFiles = []

const coordButton = document.createElement('button')
coordButton.id = 'coordButton'
coordButton.type = 'button'
coordButton.dataset.tip = 'Talk to your coordinator. It plans the work and starts the agents.'
coordButton.innerHTML = '<i class="dot" hidden></i>Coordinator<span class="coordBadge" hidden>Reply</span>'
const coordPanel = document.createElement('div')
coordPanel.id = 'coord'
coordPanel.hidden = true
coordPanel.setAttribute('role', 'complementary')
coordPanel.setAttribute('aria-label', 'Coordinator')
$('#ask').before(coordButton)
document.body.append(coordPanel)
coordButton.onclick = () => coordOpen ? closeCoord() : openCoord()
document.addEventListener('keydown', e => {
    if (e.key !== 'Escape' || !coordOpen || modal.open) return
    const menu = $('#coordCommands')
    if (menu && !menu.hidden) {
        menu.hidden = true
        $('#coordText').focus()
    } else if (!e.target.closest?.('#coord textarea')) closeCoord()
})

const seenKey = () => 'coord-seen-' + p.id

function openCoord() {
    if (!p) return
    coordOpen = true
    coordPanel.hidden = false
    coordButton.classList.add('chosen')
    if (!coordFor.startsWith(p.id + '|')) coordPanel.replaceChildren()
    drawCoord()
}

function closeCoord() {
    coordOpen = false
    coordRead++
    coordPanel.hidden = true
    coordButton.classList.remove('chosen')
    clearTimeout(coordTimer)
    markCoord()
}

// The thread list can say "finished" while an asynchronous question is still open.
function markCoord() {
    if (!p) return
    const dot = coordButton.querySelector('.dot'),
        row = agents.find(x => x.link === p.coordinator)
    if (coordPending.link !== p.coordinator) coordPending = { link: p.coordinator, count: null, checked: 0 }
    const now = Date.now()
    if (!coordOpen && !p.mobile && p.coordinator && now - coordPending.checked > 10000) {
        const previous = coordPending
        previous.checked = now
        api(url('/coordinator/pending')).then(d => {
            if (previous !== coordPending || coordOpen || p?.coordinator !== d.link) return
            coordPending = { link: d.link, count: d.pending, checked: Date.now() }
            markCoord()
        }).catch(() => {})
    }
    let seen = ''
    try {
        seen = localStorage.getItem(seenKey()) || ''
    } catch {}
    const waiting = coordPending.count === null ? row?.state === 'waiting' : coordPending.count > 0,
        busy = row && ['working', 'waiting'].includes(row.state),
        fresh = row && !coordOpen && row.updatedAt && row.updatedAt > seen
    coordButton.querySelector('.coordBadge').hidden = !waiting
    dot.hidden = waiting || !(busy || fresh)
    dot.className = 'dot' + (busy ? ' live' : '')
    coordButton.dataset.tip = waiting ? 'Your coordinator needs an answer.' : busy ? 'Your coordinator is working. ' + (row.activity || '') : fresh ? 'Your coordinator replied.' : 'Talk to your coordinator. It plans the work and starts the agents.'
}

function coordStatus(d) {
    if (d.problem) return '<span class="note">' + esc(d.problem) + '</span>'
    if (d.needsT3 || (d.state === 'waiting' && !d.questions?.length)) return '<span>Open T3 above to review a pending request.</span>'
    if (d.questions?.length) return '<span>' + (p.mobile ? 'Answer from your PC.' : 'Use the reply above to answer the question.') + '</span>'
    if (d.native === false) return '<span>Text chat only. Open T3 to check for questions.</span>'
    if (d.state === 'working') return '<i class="dot live"></i><span>' + esc(d.activity || 'Working…') + '</span>'
    return '<span>' + (d.state === 'stopped' ? 'It stopped early. Send a message to continue.' : 'Waiting for your message.') + '</span>'
}

function coordMessages(d) {
    return (d.messages || []).map(m => m.role === 'user' ? '<div class="msg me">' + esc(m.text) + '</div>' : '<div class="msg agent reportBody">' + m.html + '</div>').join('') || '<p class="sub">No messages yet. Say what you want to work on.</p>'
}

function coordQuestions(d) {
    const box = $('#coordQuestions'), requests = d.questions || []
    if (d.problem || d.native === false) return
    box.hidden = !requests.length
    const cards = requests.map(({ id, questions }) => {
        const old = Array.from(box.children).find(form => form.requestId === id)
        if (old) return old
        const form = document.createElement('form')
        form.requestId = id
        form.innerHTML = '<strong>Needs your answer</strong>' + questions.map((q, i) => {
            const type = q.multi ? 'checkbox' : 'radio'
            return '<fieldset' + (p.mobile ? ' disabled' : '') + '><legend>' + esc(q.question) +
                (q.required ? '' : ' (optional)') + '</legend>' +
                (q.multi ? '<small>Choose ' + (q.minimum > 1 ? 'at least ' + q.minimum : 'all that apply') + '.</small>' : '') +
                q.options.map((o, j) => '<label><input type="' + type + '" name="option' + i + '" value="' + j + '"><span>' + esc(o.label) +
                    (o.description && o.description !== o.label ? '<small>' + esc(o.description) + '</small>' : '') +
                    '</span></label>').join('') +
                (q.custom ? '<textarea rows="2" maxlength="20000" aria-label="Your answer ' + (i + 1) + '" placeholder="' + (q.options.length ? 'Or write your own answer' : 'Write your answer') + '"></textarea>' : '') +
                '</fieldset>'
        }).join('') + '<div class="coordError" role="alert"></div>' +
            (p.mobile ? '' : '<button class="primary">Send answer</button>')
        const groups = Array.from(form.querySelectorAll('fieldset'))
        groups.forEach((g, i) => {
            const text = g.querySelector('textarea')
            if (!text) return
            text.value = questions[i].initial || ''
            if (!questions[i].multi) {
                text.oninput = () => {
                    if (text.value.trim()) g.querySelectorAll('input').forEach(el => el.checked = false)
                }
                g.onchange = e => { if (e.target.checked) text.value = '' }
            }
        })
        form.onsubmit = async e => {
            e.preventDefault()
            const button = form.querySelector('button'), error = form.querySelector('.coordError')
            if (!button || button.disabled) return
            const answers = Object.create(null)
            for (const [i, q] of questions.entries()) {
                const group = groups[i], text = group.querySelector('textarea')?.value.trim()
                const values = Array.from(group.querySelectorAll('input:checked'), el => q.options[Number(el.value)].value)
                if (text) values.push(text)
                if (!values.length && !q.required) continue
                if (values.length < q.minimum) {
                    error.textContent = 'Answer question ' + (i + 1) + ' before sending.'
                    group.scrollIntoView({ block: 'nearest' })
                    return
                }
                answers[q.id] = q.multi ? values : values[0]
            }
            button.disabled = true
            error.textContent = ''
            try {
                await api(url('/coordinator/answer'), {link: d.link, requestId: id, answers})
                if (!form.isConnected) return
                form.remove()
                box.hidden = !box.childElementCount
                toast('Answer sent.')
                drawCoord()
            } catch (e) {
                error.textContent = e.message
                button.disabled = false
            }
        }
        return form
    })
    // Avoid losing focus or moving the cursor when the transcript refreshes.
    for (const child of Array.from(box.children)) if (!cards.includes(child)) child.remove()
    for (const card of cards) if (!card.isConnected) box.append(card)
}

const coordAgent = '<label class="coordAgent">Agent<select id="coordModel" aria-label="Coordinator agent"><option value="">Project default</option></select></label>'
function coordModels(d) {
    const select = $('#coordModel')
    if (!select || d.problem) return
    const agents = d.agents || []
    const name = pair => {
        const agent = agents.find(a => a.id === pair[0])
        const model = agent?.models.find(([id]) => id === pair[1])
        return model ? agent.name + ' · ' + model[1] + (agent.name.toLowerCase() === pair[0] ? '' : ' (' + pair[0] + ')') : pair.join(' · ')
    }
    const current = d.model ? name(d.model) : d.link ? 'Current agent' : 'Project default'
    const choices = agents.length ? [] : (d.models || []).filter(pair => !d.model || name(pair) !== current)
    const key = JSON.stringify([current, choices, agents])
    if (select.dataset.key === key) return
    const previous = select.value
    select.dataset.key = key
    select.replaceChildren(new Option(current, ''))
    for (const agent of agents) {
        const group = document.createElement('optgroup')
        group.label = agent.name + ' · ' + agent.id
        for (const [id] of agent.models) {
            const pair = [agent.id, id]
            if (JSON.stringify(pair) !== JSON.stringify(d.model)) group.append(new Option(name(pair), JSON.stringify(pair)))
        }
        if (group.childElementCount) select.append(group)
    }
    for (const pair of choices) select.add(new Option(name(pair), JSON.stringify(pair)))
    if (previous && Array.from(select.options).some(option => option.value === previous)) select.value = previous
    select.title = 'Choose the agent and model for your next message.'
    select.commands = () => {
        const pair = select.value ? JSON.parse(select.value) : d.model
        const agent = agents.find(a => a.id === pair?.[0])
        if (!agent) return coordCommands
        return agent.commands.flatMap(([command, description]) => command === 'goal'
            ? coordCommands.slice(0, 4)
            : [['/' + command, description]])
    }
    select.onchange = () => { if ($('#coordCommands')) suggestCommands() }
}

const coordCommands = [
    ['/goal ', 'Set a goal or show the current one'],
    ['/goal pause', 'Pause the current goal'],
    ['/goal resume', 'Continue the goal'],
    ['/goal clear', 'Clear the current goal'],
    ['/compact', 'Compact this conversation']
]
function suggestCommands(force = false) {
    const menu = $('#coordCommands'), text = $('#coordText').value.trimStart()
    const commands = $('#coordModel').commands?.() || coordCommands
    const matches = commands.filter(([cmd]) => force || (text.startsWith('/') && cmd.startsWith(text) && cmd !== text))
    menu.hidden = !matches.length
    menu.innerHTML = matches.map(([cmd, hint]) => '<button type="button" data-c="command" data-command="' + esc(cmd) + '"><b>' + esc(cmd) + '</b><span>' + esc(hint) + '</span></button>').join('')
}

function drawFiles() {
    const box = $('#coordFiles')
    box.innerHTML = coordFiles.map((file, i) => '<button type="button" data-c="remove" data-index="' + i + '" aria-label="Remove ' + esc(file.name) + '" title="' + esc(file.name) + '"><span>' + esc(file.name) + '</span> ×</button>').join('')
    box.hidden = !coordFiles.length
}

function addFiles(files) {
    if ($('#coordSend')?.disabled || !files.length) return
    const next = coordFiles.concat(Array.from(files))
    if (next.length > 16 || next.reduce((n, f) => n + f.size, 0) > 50 * 1048576 || next.some(f => !f.size || (f.type.startsWith('image/') && f.size > 10 * 1048576))) {
        $('#coordIssue').textContent = 'Attach up to 16 non-empty files, 10 MB per image and 50 MB total.'
        return
    }
    $('#coordIssue').textContent = ''
    coordFiles = next
    drawFiles()
}

function coordCompose(d) {
    if (p.mobile) return
    const text = $('#coordText'), form = coordPanel.querySelector('.coordForm')
    const key = 'coord-draft-' + p.id + '-' + d.link
    try {
        text.value = sessionStorage.getItem(key) || ''
    } catch {}
    text.oninput = () => {
        suggestCommands()
        try {
            sessionStorage.setItem(key, text.value)
        } catch {}
    }
    text.onkeydown = e => {
        if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
            e.preventDefault()
            form.requestSubmit()
        } else if (['Tab', 'ArrowDown'].includes(e.key) && !$('#coordCommands').hidden) {
            e.preventDefault()
            $('#coordCommands button')?.focus()
        }
    }
    $('#coordPicker').onchange = e => {
        addFiles(e.target.files)
        e.target.value = ''
    }
    form.onpaste = e => {
        if (e.clipboardData.files.length) {
            e.preventDefault()
            addFiles(e.clipboardData.files)
        }
    }
    form.onsubmit = async e => {
        e.preventDefault()
        const button = $('#coordSend'), select = $('#coordModel'), error = $('#coordIssue'),
            message = text.value.trim(), files = coordFiles
        if ((!message && !files.length) || !button || button.disabled) return
        const data = {message, link: d.link}
        if (select.value) data.model = JSON.parse(select.value)
        const controls = form.querySelectorAll('button,textarea,select,input')
        controls.forEach(el => el.disabled = true)
        button.textContent = 'Sending…'
        error.textContent = ''
        $('#coordCommands').hidden = true
        try {
            if (files.length) {
                const body = new FormData()
                body.set('message', data.message)
                body.set('link', data.link)
                if (data.model) body.set('model', select.value)
                for (const file of files) body.append('files', file)
                await api(url('/coordinator/send'), body)
            } else await api(url('/coordinator/send'), data)
            try {
                sessionStorage.removeItem(key)
            } catch {}
            if (!form.isConnected) return
            text.value = ''
            select.value = ''
            coordFiles = []
            drawFiles()
            const list = coordPanel.querySelector('.coordList')
            list.insertAdjacentHTML('beforeend', '<div class="msg me">' + esc([message, ...files.map(f => f.name)].filter(Boolean).join('\n')) + '</div>')
            list.scrollTop = list.scrollHeight
            coordPanel.querySelector('.coordStatus').textContent = 'Sent to T3.'
            coordRead++
            clearTimeout(coordTimer)
            if (coordOpen) coordTimer = setTimeout(drawCoord, 1200)
        } catch (err) {
            error.textContent = err.message
        } finally {
            controls.forEach(el => el.disabled = false)
            button.textContent = 'Send'
            if (coordOpen && text.isConnected) text.focus()
        }
    }
}

const coordForm = '<form class="coordForm">' + coordAgent +
    '<div id="coordFiles" hidden></div><div class="coordInput"><div id="coordCommands" hidden></div>' +
    '<textarea id="coordText" rows="3" maxlength="20000" aria-label="Message to the coordinator" placeholder="Message your coordinator or type / for commands"></textarea></div>' +
    '<div id="coordIssue" class="coordError" role="alert"></div><div class="row"><input type="file" id="coordPicker" multiple hidden>' +
    '<button type="button" data-c="attach" title="Select, drop or paste files">+ Files</button>' +
    '<button type="button" data-c="commands" aria-label="Commands" title="Commands">/</button>' +
    '<div class="spacer"></div><span class="sub">Ctrl+Enter</span><button class="primary" id="coordSend">Send</button></div>' +
    '<div class="coordFoot"><button type="button" class="plain coordSwitch" data-c="switch">Use another conversation</button><small>Uses your AI account</small></div></form>'

async function drawCoord() {
    clearTimeout(coordTimer)
    if (!coordOpen || !p) return
    const project = p, epoch = ++coordRead
    let d
    try {
        d = await api(url('/coordinator'))
    } catch (e) {
        d = {link: project.coordinator || '', problem: e.message}
    }
    if (!coordOpen || project !== p || epoch !== coordRead) return
    const mode = d.link ? 'chat' : 'choose'
    if (d.online) p.coordinator = d.link
    const key = p.id + '|' + (d.link || mode)
    if (coordFor !== key) {
        coordFor = key
        coordSign = ''
        coordFiles = []
        coordPanel.innerHTML = '<div class="coordHead"><div><h2>' + esc(p.name) + ' · Coordinator</h2><p class="sub" id="coordTitle"></p></div><a id="coordT3" target="_blank" rel="noopener" data-tip="Opens this conversation in T3." hidden>T3 ↗</a><button class="plain" data-c="close" aria-label="Close" data-tip="Close (Esc)">✕</button></div>' +
            (mode === 'chat' ? '<details id="coordGoal" hidden><summary></summary><p></p></details><div class="coordList" aria-live="polite"></div><div id="coordQuestions" aria-live="polite" hidden></div><p class="coordStatus"></p>' + (p.mobile ? '<p class="sub">Send messages from your PC.</p>' : coordForm) :
                '<div class="coordChoose"><div id="coordChoices"></div>' + (p.mobile ? '' : '<h3>Or start a new coordinator</h3>' + coordAgent + '<textarea id="coordFirst" rows="3" maxlength="20000" aria-label="First message" placeholder="What should it work on first?"></textarea><div class="tools"><button class="primary" data-c="start">Start a coordinator</button></div><p class="sub">It works in the project folder and follows the project’s rules. Starting uses your AI account.</p>') + '</div>')
        if (mode === 'chat') coordCompose(d)
    }
    coordModels(d)
    $('#coordTitle').textContent = d.problem || (d.title ? d.title + (d.found === 'board' ? ' · found from the board' : '') : 'Plans the work, starts the agents and merges approved work.')
    const t3 = $('#coordT3')
    t3.hidden = !d.link
    if (d.link) t3.href = d.link
    if (mode === 'choose') {
        const box = $('#coordChoices')
        const sign = JSON.stringify([d.online, d.choices || []])
        if (sign !== coordSign) {
            coordSign = sign
            box.innerHTML = !d.online ? '<p class="note">T3 isn’t reachable for this folder, so Studio Desk can’t see its conversations.</p>' : p.mobile ? '<p>Choose your coordinator on your PC. Then you can read its messages here.</p>' :
                '<p>Which conversation is your coordinator? It’s the agent you talk to about the whole project.</p><div class="list">' + (d.choices || []).map(c => '<button class="item" data-c="pick" data-id="' + esc(c.link) + '"><div><h3>' + esc(c.title) + '</h3><p>' + esc([agentBadges[c.state]?.[0], c.updatedAt && 'last active ' + ago(c.updatedAt)].filter(Boolean).join(' · ')) + '</p></div></button>').join('') + '</div>'
        }
    } else {
        const list = coordPanel.querySelector('.coordList')
        const goal = $('#coordGoal')
        goal.hidden = !d.goal
        if (d.goal) {
            goal.querySelector('summary').textContent = 'Goal · ' + d.goal.status.replaceAll('_', ' ')
            goal.querySelector('p').textContent = d.goal.objective
        }
        const sign = JSON.stringify(d.messages || [])
        const atEnd = !coordSign || list.scrollHeight - list.scrollTop - list.clientHeight < 60
        if (sign !== coordSign) {
            coordSign = sign
            list.innerHTML = coordMessages(d)
            safeLinks(list)
        }
        coordQuestions(d)
        if (atEnd) list.scrollTop = list.scrollHeight
        coordPanel.querySelector('.coordStatus').innerHTML = coordStatus(d)
        if (d.online) coordPending = {link: d.link, count: d.state === 'waiting' ? 1 : 0, checked: Date.now()}
        try {
            if (d.updatedAt) localStorage.setItem(seenKey(), d.updatedAt)
        } catch {}
        markCoord()
    }
    coordTimer = setTimeout(drawCoord, ['working', 'waiting'].includes(d.state) ? 4000 : 15000)
}

coordPanel.addEventListener('dragover', e => {
    if ($('#coordPicker') && e.dataTransfer.types.includes('Files')) {
        e.preventDefault()
        coordPanel.classList.add('coordDrop')
    }
})
coordPanel.addEventListener('dragleave', e => {
    if (!coordPanel.contains(e.relatedTarget)) coordPanel.classList.remove('coordDrop')
})
coordPanel.addEventListener('drop', e => {
    e.preventDefault()
    coordPanel.classList.remove('coordDrop')
    if ($('#coordPicker')) addFiles(e.dataTransfer.files)
})

document.addEventListener('click', e => {
    if (e.target.closest?.('[data-a="openCoord"]')) openCoord()
    if (!e.target.closest?.('#coordCommands, #coordText, [data-c=commands]') && $('#coordCommands')) $('#coordCommands').hidden = true
})

coordPanel.addEventListener('click', async e => {
    const b = e.target.closest('[data-c]')
    if (!b) return
    const action = b.dataset.c
    if (action === 'close') return closeCoord()
    if (b.disabled) return
    if (action === 'attach') return $('#coordPicker').click()
    if (action === 'commands') {
        if ($('#coordCommands').hidden) suggestCommands(true)
        else $('#coordCommands').hidden = true
        return
    }
    if (action === 'command') {
        const text = $('#coordText')
        const rest = text.value.startsWith('/') && b.dataset.command.startsWith(text.value) ? '' : text.value.replace(/^\/\S*\s*/, '')
        text.value = b.dataset.command + (rest ? (b.dataset.command.endsWith(' ') ? '' : ' ') + rest : '')
        text.oninput()
        $('#coordCommands').hidden = true
        text.focus()
        return
    }
    if (action === 'remove') {
        coordFiles.splice(Number(b.dataset.index), 1)
        return drawFiles()
    }
    const project = p
    try {
        if (action === 'pick' || action === 'switch') {
            const res = await api(url('/coordinator'), {
                link: action === 'pick' ? b.dataset.id : ''
            })
            if (p !== project) return
            p.coordinator = res.coordinator
        }
        if (action === 'start') {
            const message = $('#coordFirst').value.trim(), selection = $('#coordModel').value
            if (!message) return $('#coordFirst').focus()
            b.disabled = true
            b.textContent = 'Starting…'
            const res = await api(url('/coordinator/start'), {message, model: selection ? JSON.parse(selection) : null})
            if (p !== project) return
            p.coordinator = res.coordinator
            toast('Coordinator started.')
        }
        coordFor = ''
        drawCoord()
    } catch (err) {
        warn(err.message)
        b.disabled = false
        if (action === 'start') b.textContent = 'Start a coordinator'
    }
})
