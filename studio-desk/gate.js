// What has to be ready first: T3 Code and an AI account. Then updates and the phone.
let gateTimer = 0,
    gateSkip = false

const ACCOUNT_NOTE = 'One is enough. With both, one can check the other’s work.'

// T3 names its services after the programs. People know the accounts.
const accountOf = name => /codex|gpt|openai/i.test(name) ? 'ChatGPT' : /claude|anthropic/i.test(name) ? 'Claude' : name
const accountRow = a => '<div class="gateRow"><div><b>' + esc(a.name) + '</b><p>' + esc(a.works ? 'Ready. Your agents can use it.' : a.signedIn ? 'Signed in, but T3 can’t use it yet.' : a.installed ? a.needs + '. The sign-in opens in your browser.' : a.needs + '. Its program is installed first.') + '</p></div>' +
    (a.works ? '<span class="gateOk">✓</span>' : a.signedIn ? '<button class="plain" data-gate="login" data-id="' + esc(a.id) + '" data-tip="If T3 says it can’t use this account">Sign in again</button>' : '<button data-gate="' + (a.installed ? 'login' : 'install') + '" data-id="' + esc(a.id) + '">' + (a.installed ? 'Sign in' : 'Install') + '</button>') + '</div>'

function gatePage(s) {
    const t3 = s.t3
    document.body.classList.add('gated')
    page.innerHTML = '<div class="gate"><h1>' + (t3.running ? 'One more step' : 'Studio Desk needs T3 Code') + '</h1>' +
        '<p>' + (t3.running ? 'Your agents work with your own Claude or ChatGPT subscription. Studio Desk never sees your password.' : 'T3 Code is the free app your AI agents run in. Studio Desk shows you their work and passes on what you say.') + '</p>' +
        '<section class="gateBox"><div class="gateRow"><div><b>T3 Code</b><p>' + (t3.running ? 'Running' : t3.installed ? 'Installed, but not open yet. The first start can take a minute.' : 'Not installed yet') + '</p></div>' +
        (t3.running ? '<span class="gateOk">✓</span>' : '<button class="primary" data-gate="' + (t3.installed ? 'open-t3' : 'install-t3') + '">' + (t3.installed ? 'Open T3 Code' : 'Install T3 Code') + '</button>') + '</div>' +
        (t3.running ? s.accounts.map(accountRow).join('') : '') + '</section>' +
        '<p class="sub">' + (t3.running ? ACCOUNT_NOTE + ' ' : '') + 'This page goes on by itself as soon as it’s ready.</p>' +
        (t3.running ? '<button class="plain" data-gate="skip">Go on without an account</button>' : '') + '<p class="danger" id="gateError"></p></div>'
}

// Before anything else. On the phone the PC decides, so the pages open anyway.
async function start(id) {
    clearTimeout(gateTimer)
    let s
    try {
        s = await api('/api/setup' + (document.body.classList.contains('gated') ? '?fresh=1' : ''))
    } catch {
        s = null
    }
    if (!s || s.ready || gateSkip || location.port === '8443') {
        document.body.classList.remove('gated')
        await init(id)
        lookForUpdate()
        return
    }
    const seen = JSON.stringify(s)
    if (start.seen !== seen) {
        start.seen = seen
        gatePage(s)
    }
    gateTimer = setTimeout(() => start(id), 3000)
}

// T3 was closed while you work.
async function t3Closed() {
    if ($('#t3Note') || document.body.classList.contains('gated')) return
    const s = await api('/api/setup').catch(() => null)
    if (!s || s.t3.running || $('#t3Note')) return
    $('#guide').insertAdjacentHTML('beforebegin', '<div class="deskNote warnNote" id="t3Note"><p><b>T3 Code is closed.</b> Your agents can’t work and answers can’t be sent.</p>' + (p?.mobile ? '' : '<button data-gate="open-t3">Open T3 Code</button>') + '</div>')
}
const t3Back = () => $('#t3Note')?.remove()

// --- Updates ---------------------------------------------------------------------------------
async function lookForUpdate() {
    const u = await api('/api/update').catch(() => null)
    if (!u) return
    if (u.result) {
        u.result.ok ? toast('Studio Desk was updated.') : warn(u.result.text)
        api('/api/update', {
            seen: true
        }).catch(() => {})
    }
    if (!u.available || $('#updateNote') || sessionStorage.updateLater === (u.latest || 'yes')) return
    $('#guide').insertAdjacentHTML('beforebegin', '<div class="deskNote" id="updateNote"><div><b>There is a new Studio Desk.</b>' + (u.notes.length ? '<ul>' + u.notes.slice(0, 5).map(x => '<li>' + esc(x) + '</li>').join('') + '</ul>' : '') + (u.blocked ? '<p>' + esc(u.blocked) + ' Ask your coordinator to look at it.</p>' : '') + '</div>' +
        (u.blocked || p?.mobile ? '' : '<button class="primary" data-gate="update" data-tip="Studio Desk closes for about a minute. Agents in T3 keep working. If the new version doesn’t start, the old one comes back.">Update now</button>') + '<button class="plain" data-gate="later" data-id="' + esc(u.latest || 'yes') + '">Later</button></div>')
}

async function runUpdate(b) {
    b.disabled = true
    try {
        await api('/api/update', {})
    } catch (e) {
        b.disabled = false
        return warn(e.message)
    }
    document.body.classList.add('gated')
    ++run
    clearTimeout(pollTimer)
    page.innerHTML = '<div class="gate"><h1>Updating…</h1><p>This takes about a minute. The page comes back by itself, and your agents keep working.</p><div class="progress busyBar"><i></i></div></div>'
    const begun = Date.now()
    const wait = async () => {
        // The helper leaves its result once the new version answers.
        const u = await fetch('/api/update').then(r => r.json()).catch(() => null)
        if (u?.result) return location.replace('/')
        if (Date.now() - begun > 6e5) return page.innerHTML = '<div class="gate"><h1>That took too long</h1><p>Close this window and open Studio Desk again with its icon. Your projects are safe.</p></div>'
        if (Date.now() - begun > 75000 && !$('#slow')) page.querySelector('.gate').insertAdjacentHTML('beforeend', '<p id="slow" class="sub">This takes longer than usual. If the new version doesn’t start, the old one comes back within five minutes.</p>')
        setTimeout(wait, 2000)
    }
    setTimeout(wait, 5000)
}

// --- Notifications on this phone -------------------------------------------------------------
const pushAble = () => 'serviceWorker' in navigator && 'PushManager' in window && isSecureContext
const keyBytes = t => Uint8Array.from(atob(t.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0))

function pushRow() {
    if (!p.mobile) return ''
    const install = installRow()
    if (install) return install
    if (!pushAble()) return '<div class="autoRow"><div><b>Notifications</b><p>On an iPhone, add this page to your home screen first and open it from there.</p></div></div>'
    if (Notification.permission === 'granted' && localStorage.push) return ''
    if (Notification.permission === 'denied') return '<div class="autoRow"><div><b>Notifications are blocked</b><p>Allow them for this page in your browser’s site settings.</p></div></div>'
    return '<div class="autoRow"><div><b>Get a message when an agent needs you</b><p>Encrypted on your PC. Opening it needs Tailscale, like this page.</p></div><button class="primary" data-gate="push">Turn on</button></div>'
}

async function turnOnPush() {
    if (await Notification.requestPermission() !== 'granted') return updateCounts()
    const worker = await navigator.serviceWorker.register('/sw.js')
    await navigator.serviceWorker.ready
    const {
        key
    } = await api('/api/push')
    const sub = await worker.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: keyBytes(key)
    })
    const {
        endpoint,
        keys
    } = sub.toJSON()
    const r = await api('/api/push', {
        endpoint,
        ...keys
    })
    localStorage.push = '1'
    updateCounts()
    r.sent ? toast('On. A test message is on its way.') : warn('Saved, but the test message didn’t go out. Check the PC’s internet connection.')
}

document.addEventListener('click', async e => {
    const b = e.target.closest('[data-gate]')
    if (!b) return
    const step = b.dataset.gate
    if (step === 'skip') {
        gateSkip = true
        return start()
    }
    if (step === 'later') {
        sessionStorage.updateLater = b.dataset.id
        return $('#updateNote').remove()
    }
    if (step === 'update') return runUpdate(b)
    b.disabled = true
    try {
        if (step === 'push') return await turnOnPush()
        await api('/api/setup', {
            step,
            id: b.dataset.id || ''
        })
        b.textContent = step === 'open-t3' ? 'Opening…' : 'Go on in the new window'
        setTimeout(() => b.disabled = false, 15000)
    } catch (x) {
        b.disabled = false
        $('#gateError') ? $('#gateError').textContent = x.message : warn(x.message)
    }
})

async function showAccounts() {
    pop('AI accounts', '<p>' + ACCOUNT_NOTE + '</p><div id="accountRows"><p>Checking…</p></div>')
    const s = await api('/api/setup?fresh=1')
    if ($('#accountRows')) $('#accountRows').innerHTML = s.accounts.map(a => accountRow({
        ...a,
        works: s.providers.some(x => accountOf(x) === a.name)
    })).join('') + (s.providers.some(x => !s.accounts.some(a => a.name === accountOf(x))) ? '<p class="sub">Also ready in T3: ' + esc([...new Set(s.providers.map(accountOf))].filter(x => !s.accounts.some(a => a.name === x)).join(', ')) + '</p>' : '')
}

// Phone: search, refresh and adding a project sit behind one button.
document.querySelector('#phoneMenu').onclick = () => document.body.classList.toggle('menuOpen')
