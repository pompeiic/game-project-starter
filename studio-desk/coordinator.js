// Talk to the project's coordinator without leaving Studio Desk: a side panel on every page.
let coordOpen = false,
    coordTimer = 0,
    coordFor = '',
    coordSign = ''

const coordButton = document.createElement('button')
coordButton.id = 'coordButton'
coordButton.type = 'button'
coordButton.dataset.tip = 'Talk to your coordinator. It plans the work and starts the agents.'
coordButton.innerHTML = '<i class="dot" hidden></i>Coordinator'
const coordPanel = document.createElement('div')
coordPanel.id = 'coord'
coordPanel.hidden = true
coordPanel.setAttribute('role', 'complementary')
coordPanel.setAttribute('aria-label', 'Coordinator')
$('#ask').before(coordButton)
document.body.append(coordPanel)
coordButton.onclick = () => coordOpen ? closeCoord() : openCoord()
document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && coordOpen && !modal.open && !e.target.closest?.('#coord textarea')) closeCoord()
})

const seenKey = () => 'coord-seen-' + p.id

function openCoord() {
    if (!p) return
    coordOpen = true
    coordPanel.hidden = false
    coordButton.classList.add('chosen')
    coordFor = ''
    drawCoord()
}

function closeCoord() {
    coordOpen = false
    coordPanel.hidden = true
    coordButton.classList.remove('chosen')
    clearTimeout(coordTimer)
}

// The button shows a live dot while the coordinator works and a mint dot for a new reply.
function markCoord() {
    const dot = coordButton.querySelector('.dot'),
        row = p && agents.find(x => x.link === p.coordinator)
    let seen = ''
    try {
        seen = localStorage.getItem(seenKey()) || ''
    } catch {}
    const busy = row && ['working', 'waiting'].includes(row.state),
        fresh = row && !coordOpen && row.updatedAt && row.updatedAt > seen
    dot.hidden = !(busy || fresh)
    dot.className = 'dot' + (busy ? ' live' : '')
    coordButton.dataset.tip = busy ? 'Your coordinator is working: ' + (row.activity || 'busy') : fresh ? 'Your coordinator replied.' : 'Talk to your coordinator. It plans the work and starts the agents.'
}

const coordStatus = d => d.state === 'working' ? '<i class="dot live"></i><span>' + esc(d.activity || 'Working…') + '</span>' : d.state === 'waiting' ? '<span>It asks you something. Answer below.</span>' : d.state === 'stopped' ? '<span>It stopped early. Send a message to continue.</span>' : '<span>Waiting for your message.</span>'

function coordMessages(d) {
    return (d.messages || []).map(m => m.role === 'user' ? '<div class="msg me">' + esc(m.text) + '</div>' : '<div class="msg agent reportBody">' + m.html + '</div>').join('') || '<p class="sub">No messages yet. Say what you want to work on.</p>'
}

async function drawCoord() {
    clearTimeout(coordTimer)
    if (!coordOpen || !p) return
    const project = p
    let d
    try {
        d = await api(url('/coordinator'))
    } catch (e) {
        d = {
            link: p.coordinator || '',
            problem: e.message
        }
    }
    if (!coordOpen || project !== p) return
    const mode = d.link ? 'chat' : 'choose'
    if (coordFor !== p.id + mode) {
        coordFor = p.id + mode
        coordSign = ''
        coordPanel.innerHTML = '<div class="coordHead"><div><h2>Coordinator</h2><p class="sub" id="coordTitle"></p></div><a id="coordT3" target="_blank" rel="noopener" data-tip="Opens this conversation in T3." hidden>T3 ↗</a><button class="plain" data-c="close" aria-label="Close" data-tip="Close (Esc)">✕</button></div>' +
            (mode === 'chat' ? '<div class="coordList" aria-live="polite"></div><p class="coordStatus"></p><form class="coordForm"><textarea id="coordText" rows="3" maxlength="20000" aria-label="Message to the coordinator" placeholder="Message your coordinator…"></textarea><div class="row"><span class="sub">' + (p.mobile ? 'Send messages from your PC.' : 'Ctrl+Enter sends · uses your AI account') + '</span><div class="spacer"></div>' + (p.mobile ? '' : '<button class="primary" id="coordSend">Send</button>') + '</div>' + (p.mobile ? '' : '<button type="button" class="plain coordSwitch" data-c="switch">Use another conversation</button>') + '</form>' :
                // The list refreshes by itself; the start box below it keeps what you type.
                '<div class="coordChoose"><div id="coordChoices"></div>' + (p.mobile ? '' : '<h3>Or start a new coordinator</h3><textarea id="coordFirst" rows="3" maxlength="20000" aria-label="First message" placeholder="What should it work on first?"></textarea><div class="tools"><button class="primary" data-c="start">Start a coordinator</button></div><p class="sub">It works in the project folder and follows the project’s rules. Starting uses your AI account.</p>') + '</div>')
        const text = $('#coordText')
        if (text) {
            try {
                text.value = sessionStorage.getItem('coord-draft-' + p.id) || ''
            } catch {}
            text.disabled = p.mobile
            text.oninput = () => {
                try {
                    sessionStorage.setItem('coord-draft-' + p.id, text.value)
                } catch {}
            }
            text.onkeydown = e => {
                if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                    e.preventDefault()
                    coordPanel.querySelector('.coordForm').requestSubmit()
                }
            }
            coordPanel.querySelector('.coordForm').onsubmit = sendCoord
        }
    }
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
        const sign = JSON.stringify(d.messages || [])
        if (sign !== coordSign) {
            const atEnd = !coordSign || list.scrollHeight - list.scrollTop - list.clientHeight < 60
            coordSign = sign
            list.innerHTML = coordMessages(d)
            safeLinks(list)
            if (atEnd) list.scrollTop = list.scrollHeight
        }
        coordPanel.querySelector('.coordStatus').innerHTML = d.problem ? '<span class="note">' + esc(d.problem) + '</span>' : coordStatus(d)
        try {
            if (d.updatedAt) localStorage.setItem(seenKey(), d.updatedAt)
        } catch {}
        markCoord()
    }
    coordTimer = setTimeout(drawCoord, ['working', 'waiting'].includes(d.state) ? 4000 : 15000)
}

async function sendCoord(e) {
    e.preventDefault()
    const text = $('#coordText'),
        button = $('#coordSend'),
        message = text.value.trim()
    // Ctrl+Enter during a send must not send the same message twice.
    if (!message || !button || button.disabled) return
    button.disabled = true
    try {
        await api(url('/coordinator/send'), {
            message
        })
        text.value = ''
        try {
            sessionStorage.removeItem('coord-draft-' + p.id)
        } catch {}
        const list = coordPanel.querySelector('.coordList')
        list.insertAdjacentHTML('beforeend', '<div class="msg me">' + esc(message) + '</div>')
        list.scrollTop = list.scrollHeight
        coordPanel.querySelector('.coordStatus').innerHTML = '<i class="dot live"></i><span>Sent. The coordinator reads it next.</span>'
        clearTimeout(coordTimer)
        coordTimer = setTimeout(drawCoord, 2500)
    } catch (err) {
        coordPanel.querySelector('.coordStatus').innerHTML = '<span class="danger">' + esc(err.message) + '</span>'
    } finally {
        button.disabled = false
    }
}

// "Chat" buttons elsewhere open the panel.
document.addEventListener('click', e => {
    if (e.target.closest?.('[data-a="openCoord"]')) openCoord()
})

coordPanel.addEventListener('click', async e => {
    const b = e.target.closest('[data-c]')
    if (!b) return
    const action = b.dataset.c
    if (action === 'close') return closeCoord()
    if (b.disabled) return
    try {
        if (action === 'pick' || action === 'switch') {
            const res = await api(url('/coordinator'), {
                link: action === 'pick' ? b.dataset.id : ''
            })
            p.coordinator = res.coordinator
        }
        if (action === 'start') {
            const first = $('#coordFirst').value.trim()
            if (!first) return $('#coordFirst').focus()
            b.disabled = true
            b.textContent = 'Starting…'
            const res = await api(url('/coordinator/start'), {
                message: first
            })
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
