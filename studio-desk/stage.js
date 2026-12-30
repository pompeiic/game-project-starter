// The stage: pictures and videos big enough to judge. Everything of one submission plays in step.
const mediaTag = (m, src, big = true) => m.type === 'video' ?
    '<video ' + (big ? '' : 'class="still" ') + 'muted loop playsinline preload="' + (big ? 'auto' : 'metadata') + '" src="' + esc(src) + '"></video>' :
    '<img alt="' + esc(m.label || 'Picture') + '" loading="lazy" src="' + esc(src) + '">'

// A small tile for Today, without controls.
const stageTile = (m, src) => '<figure class="shotTile">' + mediaTag(m, src) + (m.label ? '<figcaption>' + esc(m.label) + '</figcaption>' : '') + '</figure>'

const SIGNS = {
    play: 'M7 4v16l13-8z',
    pause: 'M6 4h4v16H6zM14 4h4v16h-4z',
    replay: 'M3 4v6h6M3.5 10a9 9 0 1 1 1 7',
    previous: 'M5 5v14M19 5 9 12l10 7z',
    next: 'M19 5v14M5 5l10 7-10 7z',
    full: 'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5',
    exit: 'M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5',
    draw: 'm15 5 4 4M4 16 17 3q1-1 2 0l2 2q1 1 0 2L8 20l-5 1z',
    note: 'M20 11V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v15l5-4h3m6-4v9m-4.5-4.5h9',
    yes: 'm4 12 5 5L20 6',
    no: 'M6 6l12 12M6 18 18 6',
    tools: 'M3 7h3m5 0h10M3 17h10m5 0h3M11 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M18 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
    clock: 'M12 7v5l3 2M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0',
    game: 'M8 6h8c3 0 4 3 5 10s-4 3-6 0H9c-2 3-7 7-6 0S5 6 8 6ZM6 11h4m-2-2v4m7-1h.1m2-2h.1',
    sound: 'M3 9h4l5-4v14l-5-4H3zM16 9q3 3 0 6M19 6q6 6 0 12',
    mute: 'M3 9h4l5-4v14l-5-4H3zM16 10l5 5m0-5-5 5'
}
const sign = name => '<svg class="sign" aria-hidden="true" viewBox="0 0 24 24" fill="' + (['play', 'pause'].includes(name) ? 'currentColor' : 'none') + '" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="' + SIGNS[name] + '"/></svg>'

const clock = s => {
    const n = Math.round(s * 100)
    return Math.floor(n / 6000) + ':' + String(Math.floor(n / 100) % 60).padStart(2, '0') + '.' + String(n % 100).padStart(2, '0')
}

// panes: [{letter, title, text, views: [{m, src}]}]. One pane per choice or picture, one view per camera.
function stageView(panes) {
    const video = panes.some(x => x.views.some(v => v.m.type === 'video')),
        many = panes.length > 1,
        name = x => x.letter ? x.letter + ' · ' + x.title : x.title || 'Picture'
    const tool = (what, label, text = '') => '<button class="tool" data-stage="' + what + '" aria-label="' + label + '" data-tip="' + label + '">' + sign(what) + text + '</button>'
    const pane = (x, i) => {
        const cams = x.views.length > 1 ? '<div class="angles" role="group" aria-label="Camera">' + x.views.map((v, n) => '<button data-view="' + n + '" aria-pressed="' + !n + '">' + esc(v.m.label || 'View ' + (n + 1)) + '</button>').join('') + '</div>' :
            x.letter && x.views[0].m.label ? '<span class="angle">' + esc(x.views[0].m.label) + '</span>' : ''
        return '<div class="pane' + (x.letter ? ' choice' : '') + (i ? '' : ' front') + '" data-name="' + esc(name(x)) + '">' +
            (x.letter || x.title || cams ? '<div class="paneHead"><div>' + (x.letter || x.title ? '<h3>' + (x.letter ? '<b class="letter">' + x.letter + '</b>' : '') + esc(x.title) + '</h3>' : '') + (x.text ? '<p>' + esc(x.text) + '</p>' : '') + '</div>' + cams + '</div>' : '') +
            '<div class="frame">' + x.views.map((v, n) => '<div class="view" data-label="' + esc(v.m.label || '') + '"' + (n ? ' hidden' : '') + '>' + mediaTag(v.m, v.src) + '</div>').join('') +
            '<button class="drawIt" data-stage="mark" data-tip="Draw on it to show what you mean">' + sign('draw') + 'Draw</button>' +
            (x.views.some(v => v.m.type === 'video') ? '<button class="bigPlay" data-stage="play" aria-label="Play">' + sign('play') + '</button>' : '') + '</div></div>'
    }
    return '<section class="stage' + (many ? ' many' : '') + '">' +
        (many ? '<div class="paneTabs" role="group" aria-label="Compare">' + panes.map((x, i) => '<button data-tab="' + i + '" aria-pressed="' + !i + '">' + esc(name(x)) + '</button>').join('') + '</div>' : '') +
        '<div class="panes n' + Math.min(panes.length, 4) + '">' + panes.map(pane).join('') + '</div>' +
        (video ? '<div class="playBar" role="group" aria-label="Playback"><input type="range" min="0" max="1" step="any" value="0" aria-label="Position"><div class="transport">' +
            '<button class="tool playWord" data-stage="play">' + sign('play') + '<span>Play</span></button>' + tool('replay', 'From the start') + '<output>0:00.00</output>' +
            '<div class="frames">' + tool('previous', 'One frame back') + '<span>Frame</span>' + tool('next', 'One frame on') + '</div>' +
            '<label class="speed"><span>Speed</span><select aria-label="Speed"><option value="1">1×</option><option value="0.5">0.5×</option><option value="0.25">0.25×</option></select></label>' +
            '<button class="tool" data-stage="sound" aria-label="Sound on" data-tip="Sound on" hidden>' + sign('mute') + '</button>' + tool('full', 'Full screen') + '</div></div>' : '') + '</section>'
}

// Connects one stage. onMark gets the picture or frame to draw on.
function wireStage(root, onMark) {
    const all = (q, at = root) => Array.from(at.querySelectorAll(q)),
        clips = all('video'),
        bar = root.querySelector('.playBar'),
        FPS = 30
    let lead = clips[0],
        duration = 0,
        running = false,
        frame = 0,
        audible = null,
        phase = ''
    const at = () => lead?.currentTime || 0,
        ended = () => duration > 0 && at() >= duration - .001,
        both = clips.length && root.classList.contains('many')

    // The frame gets the height that is left between the title and the buttons for the answer.
    const fit = () => {
        const box = all('.pane.front .frame')[0]
        if (!box || root.matches(':fullscreen,.wide')) return
        const answer = document.querySelector('.reviewMain #decision')
        // While you write, the picture keeps its size, so the fields don't move away.
        if (answer?.matches('.open') && root.style.getPropertyValue('--room')) return
        const under = (bar?.offsetHeight || 0) + (root.nextElementSibling?.matches('.advice') ? root.nextElementSibling.offsetHeight + 12 : 0) + (answer?.matches('.open') ? 0 : answer?.offsetHeight || 0) + (innerWidth > 730 ? 40 : 14),
            top = box.getBoundingClientRect().top + scrollY,
            rows = innerWidth > 730 && all('.pane').length > 3 ? 2 : 1
        root.style.setProperty('--room', Math.round(Math.max(innerWidth > 730 ? 250 : 190, Math.min(760, (innerHeight - top - under) / rows))) + 'px')
    }
    const sizes = new ResizeObserver(fit)
    sizes.observe(root)
    const answerBox = document.querySelector('.reviewMain #decision')
    if (answerBox) sizes.observe(answerBox)

    function paint() {
        if (!bar) return
        const slider = bar.querySelector('input'),
            t = at()
        slider.value = t
        slider.style.setProperty('--fill', (duration ? 100 * t / duration : 0) + '%')
        bar.querySelector('output').textContent = clock(t) + ' / ' + clock(duration)
        slider.setAttribute('aria-valuetext', clock(t))
        const next = running ? 'pause' : ended() ? 'replay' : 'play',
            state = next + (t > 0)
        if (state === phase) return
        phase = state
        const word = (next === 'pause' ? 'Pause' : next === 'replay' ? 'Play again' : 'Play') + (both && next !== 'replay' ? ' all' : '')
        for (const b of all('[data-stage=play]')) {
            const big = b.classList.contains('bigPlay')
            b.innerHTML = sign(next) + (big ? '' : '<span>' + word + '</span>')
            b.setAttribute('aria-label', word)
            // Gone while it plays and on a paused frame, so nothing covers what you look at.
            if (big) b.hidden = running || t > 0 && !ended()
        }
        bar.querySelector('[data-stage=replay]').disabled = !t
    }

    function seek(t) {
        t = Math.max(0, Math.min(t, duration))
        for (const v of clips) v.currentTime = Math.min(v.duration || 0, t)
        paint()
    }

    function stop() {
        running = false
        cancelAnimationFrame(frame)
        for (const v of clips) v.pause()
        // Shorter clips wait on their last frame, the others stand on the same moment.
        for (const v of clips)
            if (v !== lead && duration) v.currentTime = Math.min(v.duration || 0, at())
        paint()
    }

    function tick() {
        if (!running) return
        if (!root.isConnected) return clips.forEach(v => v.pause())
        if (lead.ended || ended()) return stop()
        for (const v of clips)
            if (v !== lead && !v.ended && !v.seeking && Math.abs(v.currentTime - Math.min(at(), v.duration)) > .06) v.currentTime = Math.min(at(), v.duration)
        paint()
        frame = requestAnimationFrame(tick)
    }

    function play(start = false) {
        if (!duration) return
        if (start || ended()) seek(0)
        running = true
        for (const v of clips)
            if (at() < v.duration) v.play().catch(e => {
                if (e.name !== 'AbortError' && running) stop()
            })
        cancelAnimationFrame(frame)
        tick()
    }
    const toggle = () => running ? stop() : play()
    const frames = n => {
        const now = ended() ? Math.ceil(duration * FPS - .001) - 1 : Math.floor(at() * FPS + .01)
        stop()
        seek((now + n) / FPS + .001)
    }

    function ready() {
        const good = clips.filter(v => Number.isFinite(v.duration))
        if (!good.length || good.length < clips.length) return
        lead = good.reduce((a, b) => b.duration > a.duration ? b : a)
        duration = lead.duration
        bar.querySelector('input').max = duration
        listen()
        paint()
        fit()
    }

    function listen() {
        audible ||= clips.find(v => v.mozHasAudio || v.webkitAudioDecodedByteCount > 0 || v.audioTracks?.length)
        if (audible) bar.querySelector('[data-stage=sound]').hidden = false
    }

    async function full() {
        if (document.fullscreenElement) return document.exitFullscreen()
        if (root.classList.contains('wide')) root.classList.remove('wide')
        else await (root.requestFullscreen ? root.requestFullscreen().catch(() => root.classList.add('wide')) : root.classList.add('wide'))
        screenChanged()
    }

    function screenChanged() {
        const b = bar?.querySelector('[data-stage=full]'),
            on = root.matches(':fullscreen,.wide')
        if (!b) return
        b.innerHTML = sign(on ? 'exit' : 'full')
        b.setAttribute('aria-label', on ? 'Leave full screen' : 'Full screen')
        b.dataset.tip = b.getAttribute('aria-label')
        fit()
    }
    root.onfullscreenchange = screenChanged

    for (const v of clips) {
        v.loop = false
        v.onloadedmetadata = ready
        v.ontimeupdate = listen
        v.onclick = toggle
        v.onerror = () => {
            const note = document.createElement('p')
            note.className = 'noPlay'
            note.textContent = 'This browser can’t play the file. Ask the agent for an H.264 mp4.'
            v.replaceWith(note)
            clips.splice(clips.indexOf(v), 1)
            if (clips.length) {
                lead = clips[0]
                ready()
            } else bar.hidden = true
        }
    }
    root.addEventListener('click', e => {
        const b = e.target.closest('button')
        if (!b) return
        const {
            stage: what,
            view,
            tab
        } = b.dataset
        if (what === undefined && view === undefined && tab === undefined) return
        e.preventDefault()
        e.stopPropagation()
        const front = (list, n) => list.forEach((x, i) => x.setAttribute('aria-pressed', i === n))
        if (tab !== undefined) {
            all('.pane').forEach((x, i) => x.classList.toggle('front', i === +tab))
            return front(all('[data-tab]'), +tab)
        }
        const pane = b.closest('.pane')
        if (view !== undefined) {
            all('.view', pane).forEach((x, i) => x.hidden = i !== +view)
            return front(all('[data-view]', pane), +view)
        }
        if (what === 'play') toggle()
        if (what === 'replay') play(true)
        if (what === 'previous' || what === 'next') frames(what === 'next' ? 1 : -1)
        if (what === 'full') full()
        if (what === 'sound') {
            audible.muted = !audible.muted
            b.innerHTML = sign(audible.muted ? 'mute' : 'sound')
            b.setAttribute('aria-label', audible.muted ? 'Sound on' : 'Sound off')
            b.dataset.tip = b.getAttribute('aria-label')
        }
        if (what === 'mark') {
            if (clips.length) stop()
            const shown = all('.view', pane).find(x => !x.hidden),
                source = shown.querySelector('video,img'),
                label = [pane.dataset.name, shown.dataset.label].filter((x, i, a) => x && a.indexOf(x) === i).join(', ')
            if (!source || !(source.videoWidth || source.naturalWidth)) return warn('Wait until the picture is loaded.')
            onMark?.({
                source,
                text: [source.videoWidth && clock(source.currentTime), label && '“' + label + '”'].filter(Boolean).join(' in ')
            })
        }
    })
    if (bar) {
        const slider = bar.querySelector('input')
        let resume = false
        slider.onpointerdown = () => {
            resume = running
            stop()
        }
        slider.oninput = () => {
            const t = +slider.value
            if (running) stop()
            seek(t)
        }
        slider.onpointerup = () => {
            if (resume) play()
            resume = false
        }
        slider.onpointercancel = () => resume = false
        slider.onkeydown = e => {
            const step = {
                ArrowLeft: -1,
                ArrowRight: 1,
                Home: -duration,
                End: duration
            } [e.key]
            if (!step) return
            e.preventDefault()
            const t = at()
            stop()
            seek(t + step)
        }
        bar.querySelector('select').onchange = e => clips.forEach(v => v.playbackRate = +e.target.value)
        if (clips.length) ready()
    }
    fit()
    return {
        toggle: clips.length ? toggle : null,
        frames,
        replay: () => play(true),
        full,
        stop
    }
}