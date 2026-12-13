(() => {
    const box = document.createElement('dialog')
    box.id = 'zoom'
    box.setAttribute('aria-label', 'Image viewer')
    box.innerHTML = '<div><button aria-label="Zoom out">−</button><button>Fit</button><button>100%</button><button aria-label="Zoom in">+</button><button>Close</button></div><section><img alt=""></section>'
    const css = document.createElement('style')
    css.textContent = `#zoom{padding:0;background:#10151b;border:1px solid #536173;width:96vw;height:94dvh;max-width:96vw;max-height:94dvh;margin:auto;overflow:hidden;border-radius:12px;color:#eff4ff}#zoom::backdrop{background:#05090de6}#zoom div{display:flex;justify-content:center;gap:6px;padding:8px}#zoom button{font:15px system-ui;padding:8px;border-radius:7px;color:inherit;background:#263444;border:1px solid #556273;min-width:40px;height:42px;cursor:pointer}#zoom section{display:flex;overflow:auto;height:calc(100% - 58px);touch-action:none;overscroll-behavior:contain}#zoom img{flex:none;margin:auto;max-height:none;max-width:none;height:auto;cursor:grab;user-select:none}a img,.fb img{cursor:zoom-in}body:has(#zoom[open]){overflow:hidden}`
    document.head.append(css)
    const stage = box.querySelector('section'),
        im = stage.querySelector('img'),
        points = new Map()
    let scale = 1

    function fit() {
        return Math.min(stage.clientWidth / im.naturalWidth, stage.clientHeight / im.naturalHeight, 1)
    }

    function zoom(v, x = stage.clientWidth / 2, y = stage.clientHeight / 2) {
        if (!im.naturalWidth) return
        const old = im.getBoundingClientRect(),
            r = stage.getBoundingClientRect()
        scale = Math.max(fit(), Math.min(v, 8))
        im.style.width = scale * im.naturalWidth + 'px'
        stage.scrollLeft = (x + r.left - old.left) * im.offsetWidth / old.width - x
        stage.scrollTop = (y + r.top - old.top) * im.offsetHeight / old.height - y
    }
    box.querySelectorAll('button').forEach((b, i) => b.onclick = () => [() => zoom(scale / 1.35), () => zoom(fit()), () => zoom(1), () => zoom(scale * 1.35), () => box.close()][i]())
    box.onclick = e => {
        if (e.target === box || e.target === stage) box.close()
    }
    box.onclose = () => {
        box.remove()
        points.clear();
        im.removeAttribute('src')
    }
    window.addEventListener('keydown', e => {
        if (!box.open) return;
        e.stopImmediatePropagation();
        if (e.key === '+') zoom(scale * 1.35);
        if (e.key === '-') zoom(scale / 1.35)
    }, true)
    document.addEventListener('click', e => {
        if (box.open) return
        const a = e.target.closest('a'),
            img = a?.querySelector('img') || e.target.closest('img')
        if (!img || img.closest('button,[data-a]') && !a) return
        e.preventDefault()
        e.stopImmediatePropagation()
        document.body.append(box)
        box.showModal()
        im.onload = () => zoom(fit())
        im.alt = img.alt || 'Screenshot'
        im.src = a?.href || img.currentSrc || img.src
    }, true)
    stage.onwheel = e => {
        e.preventDefault();
        const r = stage.getBoundingClientRect();
        zoom(scale * (e.deltaY < 0 ? 1.2 : 1 / 1.2), e.clientX - r.left, e.clientY - r.top)
    }
    window.addEventListener("resize", () => {
        if (box.open && im.naturalWidth) zoom(fit())
    })
    im.draggable = false
    im.onpointerdown = e => {
        im.setPointerCapture(e.pointerId);
        points.set(e.pointerId, e)
    }
    im.onlostpointercapture = e => points.delete(e.pointerId)
    const distance = ([a, b]) => Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY)
    im.onpointermove = e => {
        const old = points.get(e.pointerId)
        if (!old) return
        const before = [...points.values()]
        points.set(e.pointerId, e)
        if (points.size === 1) stage.scrollBy(old.clientX - e.clientX, old.clientY - e.clientY)
        else if (points.size === 2) zoom(scale * distance([...points.values()]) / Math.max(distance(before), 1))
    }
})()