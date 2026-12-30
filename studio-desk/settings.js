// Settings in one place, the Windows app, and Studio Desk on the phone.
const SETTINGS = [
    ['models', 'AI models', 'Which model does planning, code and small jobs', () => showModels()],
    ['accounts', 'AI accounts', 'Claude and ChatGPT', () => showAccounts()],
    ['phone', 'Phone and other computers', 'Scan a code or open the address, then work from anywhere', () => showPhone()],
    ['app', 'Desktop app', 'Icon, start with Windows, quit', () => showApp()],
    ['unreal', 'Unreal setup', 'Engine, plugins and assets of this project', () => openUnrealSetup()]
]

function showSettings() {
    pop('Settings', '<div class="settingList">' + SETTINGS.filter(([k]) => p || ['accounts', 'phone', 'app'].includes(k)).map(([k, title, text]) => '<button data-setting="' + k + '"><span><b>' + title + '</b><small>' + text + '</small></span><i aria-hidden="true">›</i></button>').join('') + '</div>')
}
document.addEventListener('click', e => {
    const b = e.target.closest('[data-setting]')
    if (b) SETTINGS.find(x => x[0] === b.dataset.setting)[3]()
})
$('#settings').onclick = showSettings

// --- The Windows app -------------------------------------------------------------------------
async function showApp() {
    pop('Desktop app', '<div id="appBox"><p>Checking…</p></div>')
    const draw = d => {
        const box = $('#appBox')
        if (!box) return
        if (!d.windows) return box.innerHTML = '<p>Windows doesn’t answer. Try again in a moment.</p>'
        box.innerHTML = '<section class="gateBox"><div class="gateRow"><div><b>Icon on the desktop and in the Start menu</b><p>' + (d.icon ? 'Opens Studio Desk in its own window.' : 'Not there yet.') + '</p></div>' + (d.icon ? '<span class="gateOk">✓</span>' : '<button class="primary" data-app="icon">Add icon</button>') + '</div>' +
            '<div class="gateRow"><div><b>Start with Windows</b><p>Runs quietly in the background, so your phone and notifications work right away. T3 Code opens too.</p></div><button data-app="' + (d.autostart ? 'no-autostart' : 'autostart') + '">' + (d.autostart ? 'Turn off' : 'Turn on') + '</button></div>' +
            '<div class="gateRow"><div><b>Quit Studio Desk</b><p>Closing the window keeps it running for your phone and notifications. This really stops it. Agents in T3 keep working.</p></div><button data-app="quit">Quit</button></div></section>'
    }
    $('#appBox').onclick = async e => {
        const b = e.target.closest('[data-app]')
        if (!b) return
        b.disabled = true
        try {
            const d = await api('/api/app', {
                do: b.dataset.app
            })
            if (b.dataset.app !== 'quit') return draw(d)
            clearTimeout(pollTimer)
            ++run
            modal.close()
            document.body.classList.add('gated')
            page.innerHTML = '<div class="gate"><h1>Studio Desk is closed</h1><p>Open it again with its icon. You can close this window.</p></div>'
            setTimeout(() => window.close(), 1200)
        } catch (x) {
            b.disabled = false
            warn(x.message)
        }
    }
    draw(await api('/api/app').catch(() => ({
        windows: false
    })))
}

// --- The phone -------------------------------------------------------------------------------
async function showPhone() {
    pop('Studio Desk on your phone and other computers', '<div id="phoneBox"><p>Checking…</p></div>', true)
    let timer = 0,
        seen = ''
    const picked = () => Array.from(document.querySelectorAll('[data-phone-project]:checked'), x => x.dataset.phoneProject)
    const choice = d => '<fieldset class="phoneProjects"><legend>Projects on the phone</legend>' + d.projects.map(x => '<label><input type="checkbox" data-phone-project="' + esc(x.id) + '"' + (x.on || !d.ready ? ' checked' : '') + '>' + esc(x.name) + '</label>').join('') + '</fieldset>'
    const code = (svg, title) => '<div class="qr" role="img" aria-label="' + esc(title) + '">' + svg + '</div>'
    const draw = d => {
        const box = $('#phoneBox')
        if (!box) return
        const t = d.tailscale
        if (!t.installed || !t.running) return box.innerHTML = '<p>Your phone reaches this PC through Tailscale, a free app that connects only your own devices. Nothing is open to the internet.</p><section class="gateBox"><div class="gateRow"><div><b>Tailscale on this PC</b><p>' + (t.installed ? 'Installed, but not signed in or not running.' : 'Not installed yet.') + ' This page goes on by itself.</p></div><button class="primary" data-phone="tailscale">' + (t.installed ? 'Open Tailscale' : 'Install') + '</button></div></section>'
        if (!d.projects.length) return box.innerHTML = '<p>Add a project first. Then you can take it to your phone.</p>'
        if (d.consent) return box.innerHTML = '<p>Tailscale asks you once to allow private web addresses for your devices.</p><div class="tools"><a class="btn primary" target="_blank" rel="noopener" href="' + esc(d.consent) + '">Allow it at Tailscale ↗</a><button data-phone="setup">I allowed it, go on</button></div>' + choice(d)
        if (!d.ready) return box.innerHTML = '<p>One click opens a private address for your own devices. Only ' + esc(t.owner) + ' can use it. Nothing is open to the internet.</p>' + choice(d) + '<div class="row"><div class="spacer"></div><button class="primary" data-phone="setup">Set up my phone</button></div>'
        box.innerHTML = '<div class="phoneSteps"><section><h3><b class="letter">1</b>Get Tailscale</h3>' + code(d.getQr, 'QR code for the Tailscale download') + '<p>Scan it with your phone’s camera. Install the app and sign in as <b>' + esc(t.owner) + '</b>.</p><p class="sub">Already there? Go on with 2.</p></section>' +
            '<section><h3><b class="letter">2</b>Get Studio Desk</h3>' + code(d.qr, 'QR code for Studio Desk') + '<p>Scan it while Tailscale is on.</p><p class="sub"><b>Android:</b> tap Install app.<br><b>iPhone:</b> open it in Safari, tap Share, then Add to Home Screen.</p></section></div>' +
            '<p class="sub phoneLink"><b>Another computer:</b> sign in to Tailscale there with the same account and open this address: <a target="_blank" rel="noopener" href="' + esc(d.url) + '">' + esc(d.url) + '</a></p>' + choice(d) +
            '<div class="row"><p class="sub">This PC has to be awake. Your other devices can write to the coordinator, send feedback and start automatic mode, so keep them locked. Starting the game and the settings stay on this PC.</p><div class="spacer"></div><button data-phone="setup" id="phoneSave" hidden>Save projects</button></div>'
    }
    const show = d => {
        const now = JSON.stringify(d)
        if (now !== seen) draw(d)
        seen = now
        clearTimeout(timer)
        // While Tailscale is being installed or signed in, look again.
        if (!d.tailscale.running) timer = setTimeout(() => $('#phoneBox') && modal.open && look(), 4000)
    }
    const look = () => api('/api/phone').then(show).catch(e => $('#phoneBox') && ($('#phoneBox').innerHTML = '<p class="danger">' + esc(e.message) + '</p>'))
    $('#phoneBox').onchange = () => $('#phoneSave') && ($('#phoneSave').hidden = false)
    $('#phoneBox').onclick = async e => {
        const b = e.target.closest('[data-phone]')
        if (!b) return
        const projects = picked()
        if (b.dataset.phone === 'setup' && !projects.length) return warn('Choose at least one project.')
        b.disabled = true
        try {
            const old = seen
            show(await api('/api/phone', {
                do: b.dataset.phone,
                projects
            }))
            if (b.id === 'phoneSave') toast('Saved.')
            if (seen === old && $('#phoneBox')) draw(JSON.parse(seen))
        } catch (x) {
            b.disabled = false
            warn(x.message)
        }
    }
    look()
}

// On the phone itself: install it like an app.
let installNow = null
const asApp = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true
addEventListener('beforeinstallprompt', e => {
    e.preventDefault()
    installNow = e
    if (p?.mobile && tab === 13) updateCounts()
})
addEventListener('appinstalled', () => {
    installNow = null
    if (p?.mobile && tab === 13) updateCounts()
})

function installRow() {
    if (!p.mobile || asApp()) return ''
    if (installNow) return '<div class="autoRow"><div><b>Install Studio Desk</b><p>It gets its own icon and opens without the browser.</p></div><button class="primary" id="installDesk">Install</button></div>'
    return /iPhone|iPad/.test(navigator.userAgent) ? '<div class="autoRow"><div><b>Put Studio Desk on your home screen</b><p>In Safari tap Share, then Add to Home Screen. Notifications only work from there.</p></div></div>' : ''
}
document.addEventListener('click', async e => {
    if (!e.target.closest('#installDesk') || !installNow) return
    const ask = installNow
    installNow = null
    await ask.prompt()
    updateCounts()
})