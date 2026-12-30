// The stage: pictures and videos big enough to judge. Videos next to each other run in step.
const mediaTag = (m, src, big = true) => m.type === 'video' ?
    '<video ' + (big ? '' : 'class="still" ') + 'muted loop playsinline preload="' + (big ? 'auto' : 'metadata') + '" src="' + esc(src) + '"></video>' :
    '<img alt="' + esc(m.label || 'Picture') + '" loading="lazy" src="' + esc(src) + '">'

// One tile: the picture or video, its label and a button for the full screen.
const stageTile = (m, src) => '<figure class="shotTile" data-label="' + esc(m.label) + '">' + mediaTag(m, src) +
    (m.type === 'video' ? '<button class="tileFull" data-stage="full" aria-label="Full screen" data-tip="Full screen">⛶</button>' : '') +
    (m.label ? '<figcaption>' + esc(m.label) + '</figcaption>' : '') + '</figure>'

const stageGrid = (media, src) => '<div class="stageGrid n' + Math.min(media.length, 4) + '">' + media.map((m, i) => stageTile(m, src(m, i))).join('') + '</div>'

const stageBar = some => some ? '<div class="stageBar" role="group" aria-label="Playback">' +
    '<button data-stage="play" aria-label="Play or pause" data-tip="Space">❚❚</button>' +
    '<button data-stage="back" aria-label="One frame back" data-tip="One frame back · ,">◂</button>' +
    '<button data-stage="next" aria-label="One frame on" data-tip="One frame on · .">▸</button>' +
    '<input type="range" min="0" max="1000" value="0" aria-label="Position"><output>0:00.0</output>' +
    '<span class="speeds">' + [1, .5, .25].map(x => '<button data-stage="speed" data-speed="' + x + '" class="' + (x === 1 ? 'chosen' : '') + '">' + (x === 1 ? 'Normal' : x === .5 ? '½ speed' : '¼ speed') + '</button>').join('') + '</span>' +
    '<button data-stage="sound" aria-label="Sound" data-tip="Sound of the first video">🔇</button></div>' : ''

const clock = s => Math.floor(s / 60) + ':' + (s % 60).toFixed(1).padStart(4, '0')

// Connects the bar with every video on the stage. Returns what a note needs: the moment and its frame.
function wireStage(root) {
    const videos = Array.from(root.querySelectorAll('.shotTile video')),
        bar = root.querySelector('.stageBar'),
        still = matchMedia('(prefers-reduced-motion: reduce)').matches
    for (const v of videos) v.onerror = () => {
        const p = document.createElement('p')
        p.className = 'noPlay'
        p.textContent = 'This browser can’t play the file. Ask the agent for an H.264 mp4.'
        v.replaceWith(p)
    }
    if (!bar || !videos.length) return {
        moment: () => null
    }
    const slider = bar.querySelector('input'),
        out = bar.querySelector('output'),
        play = bar.querySelector('[data-stage=play]')
    // The longest one sets the clock. Shorter ones wait on their last frame, then all start again.
    const lead = () => videos.reduce((a, b) => (b.duration || 0) > (a.duration || 0) ? b : a)
    let running = !still,
        last = videos[0]
    for (const v of videos) {
        v.loop = videos.length === 1
        v.onclick = () => {
            last = v
            toggle()
        }
        v.onpointerenter = () => last = v
    }

    function show() {
        const l = lead()
        if (!l.duration) return
        slider.value = Math.round(1000 * l.currentTime / l.duration)
        out.textContent = clock(l.currentTime)
        play.textContent = running ? '❚❚' : '▶'
    }

    function seek(t) {
        for (const v of videos) v.currentTime = Math.min(Math.max(0, t), Math.max(0, (v.duration || 0) - .01))
        setTimeout(show, 60)
    }

    function toggle(on = !running) {
        running = on
        const t = lead().currentTime
        for (const v of videos) {
            if (!on) v.pause()
            else if (t < (v.duration || Infinity) - .05) v.play().catch(() => {})
        }
        if (!on) seek(t)
        show()
    }
    let frame = 0
    const step = () => {
        if (!root.isConnected) return cancelAnimationFrame(frame)
        const l = lead()
        if (running && videos.length > 1) {
            if (l.ended) {
                seek(0)
                for (const v of videos) v.play().catch(() => {})
            } else
                for (const v of videos)
                    if (v !== l && !v.ended && Math.abs(v.currentTime - l.currentTime) > .12) v.currentTime = l.currentTime
        }
        if (running) show()
        frame = requestAnimationFrame(step)
    }
    slider.oninput = () => {
        toggle(false)
        seek(slider.value / 1000 * (lead().duration || 0))
    }
    root.addEventListener('click', e => {
        const b = e.target.closest('[data-stage]')
        if (!b) return
        e.stopPropagation()
        const what = b.dataset.stage
        if (what === 'play') toggle()
        if (what === 'back' || what === 'next') {
            const t = lead().currentTime
            toggle(false)
            seek(t + (what === 'next' ? 1 : -1) / 30)
        }
        if (what === 'speed') {
            for (const v of videos) v.playbackRate = +b.dataset.speed
            for (const x of bar.querySelectorAll('[data-speed]')) x.classList.toggle('chosen', x === b)
        }
        if (what === 'sound') {
            videos[0].muted = !videos[0].muted
            b.textContent = videos[0].muted ? '🔇' : '🔊'
        }
        if (what === 'full') b.closest('.shotTile').requestFullscreen?.().catch(() => {})
    })
    const ready = videos.map(v => v.readyState >= 1 ? 1 : new Promise(r => v.addEventListener('loadedmetadata', r, {
        once: true
    })))
    Promise.race([Promise.all(ready), new Promise(r => setTimeout(r, 4000))]).then(() => {
        if (!root.isConnected) return
        toggle(running)
        step()
    })
    return {
        toggle,
        frames: n => {
            const t = lead().currentTime
            toggle(false)
            seek(t + n / 30)
        },
        // Stops there and hands over the time in words and the picture.
        moment() {
            toggle(false)
            const v = last.isConnected ? last : videos[0],
                label = v.closest('.shotTile').dataset.label
            let photo = null
            if (v.videoWidth) {
                const canvas = document.createElement('canvas')
                for (const w of [1280, 960, 640]) {
                    canvas.width = Math.min(w, v.videoWidth)
                    canvas.height = Math.round(canvas.width * v.videoHeight / v.videoWidth)
                    canvas.getContext('2d').drawImage(v, 0, 0, canvas.width, canvas.height)
                    photo = canvas.toDataURL('image/jpeg', .82).split(',')[1]
                    if (photo.length < 240000) break
                    photo = null
                }
            }
            return {
                text: clock(v.currentTime) + (label ? ' in “' + label + '”' : ''),
                photo
            }
        }
    }
}
