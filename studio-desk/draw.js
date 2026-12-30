// Draw on a picture or a video frame, with a mouse, a pen or a finger.
const INK = ['#ffe14d', '#4fd8ff', '#ffffff'],
    INK_NAMES = ['Yellow', 'Blue', 'White']

// source: an image, a video or a canvas. Resolves to a JPEG as base64, or null when cancelled.
function drawOn(source, limit = 390000) {
    const w0 = source.videoWidth || source.naturalWidth || source.width,
        h0 = source.videoHeight || source.naturalHeight || source.height,
        scale = Math.min(1, 1600 / Math.max(w0, h0)),
        w = Math.round(w0 * scale),
        h = Math.round(h0 * scale)
    const base = document.createElement('canvas')
    base.width = w
    base.height = h
    base.getContext('2d').drawImage(source, 0, 0, w, h)
    const box = document.createElement('dialog')
    box.id = 'drawBox'
    box.setAttribute('aria-label', 'Draw on the picture')
    box.innerHTML = '<div class="drawTools"><span>Circle it or draw what you mean</span>' + INK.map((c, i) => '<button data-ink="' + i + '" class="ink' + (i ? '' : ' chosen') + '" style="--ink:' + c + '" aria-label="' + INK_NAMES[i] + '"></button>').join('') +
        '<button data-draw="undo">↶ Undo</button><div class="spacer"></div><button data-draw="cancel">Cancel</button><button data-draw="done" class="primary">Use this picture</button></div><div class="drawArea"><canvas width="' + w + '" height="' + h + '"></canvas></div>'
    document.body.append(box)
    const canvas = box.querySelector('canvas'),
        g = canvas.getContext('2d'),
        lines = []
    let ink = INK[0],
        line = null

    function paint() {
        g.drawImage(base, 0, 0)
        g.lineCap = g.lineJoin = 'round'
        for (const l of lines) {
            // A dark edge keeps every colour visible on every background.
            for (const [colour, width] of [
                    ['#000a', 11],
                    [l.ink, 6]
                ]) {
                g.strokeStyle = colour
                g.lineWidth = width * Math.max(1, w / 1000)
                g.beginPath()
                l.points.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y))
                if (l.points.length === 1) g.lineTo(l.points[0][0] + .1, l.points[0][1])
                g.stroke()
            }
        }
    }
    const at = e => {
        const r = canvas.getBoundingClientRect()
        return [(e.clientX - r.left) * w / r.width, (e.clientY - r.top) * h / r.height]
    }
    canvas.onpointerdown = e => {
        if (line) return
        e.preventDefault()
        canvas.setPointerCapture(e.pointerId)
        line = {
            ink,
            id: e.pointerId,
            points: [at(e)]
        }
        lines.push(line)
        paint()
    }
    canvas.onpointermove = e => {
        if (!line || e.pointerId !== line.id) return
        line.points.push(at(e))
        paint()
    }
    canvas.onpointerup = canvas.onpointercancel = e => {
        if (line?.id === e.pointerId) line = null
    }
    paint()
    return new Promise(resolve => {
        let result = null
        box.onclick = e => {
            const b = e.target.closest('button')
            if (!b) return
            if (b.dataset.ink) {
                ink = INK[+b.dataset.ink]
                box.querySelectorAll('.ink').forEach(x => x.classList.toggle('chosen', x === b))
            }
            if (b.dataset.draw === 'undo') {
                lines.pop()
                paint()
            }
            if (b.dataset.draw === 'cancel') box.close()
            if (b.dataset.draw === 'done') {
                for (const size of [1, .8, .6, .45]) {
                    const out = document.createElement('canvas')
                    out.width = Math.round(w * size)
                    out.height = Math.round(h * size)
                    out.getContext('2d').drawImage(canvas, 0, 0, out.width, out.height)
                    result = out.toDataURL('image/jpeg', .85).split(',')[1]
                    if (result.length < limit) break
                }
                box.close()
            }
        }
        box.onclose = () => {
            box.remove()
            resolve(result)
        }
        box.showModal()
    })
}

// The pictures you marked, above the buttons. onChange runs after one is added or removed.
function markList(box, max, onChange = () => {}) {
    const marks = []
    const draw = () => {
        box.hidden = !marks.length
        box.innerHTML = marks.map((m, i) => '<figure><img alt="Marked picture" src="data:image/jpeg;base64,' + m.photo + '"><figcaption>' + esc(m.text || 'Marked') + '</figcaption><button data-unmark="' + i + '" aria-label="Remove this picture">✕</button></figure>').join('')
        onChange(marks)
    }
    box.onclick = e => {
        const b = e.target.closest('[data-unmark]')
        if (!b) return
        e.stopPropagation()
        marks.splice(+b.dataset.unmark, 1)
        draw()
    }
    draw()
    return {
        marks,
        async add({
            source,
            text
        }, limit) {
            const photo = await drawOn(source, limit)
            if (!photo) return false
            if (marks.length >= max) marks.shift()
            marks.push({
                text,
                photo
            })
            draw()
            return true
        }
    }
}
