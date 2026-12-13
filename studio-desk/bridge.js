// Explicit one-report handoff. No auth, raw game state, session IDs or signed URLs.
if (window.parent !== window) {
    const decorate = () => {
        for (const card of document.querySelectorAll('.fb')) {
            const actions = card.querySelector('.actions')
            const id = card.querySelector('details[data-state]')?.dataset.state
            if (!actions || !id || actions.querySelector('.desk-track')) continue
            const button = document.createElement('button')
            button.className = 'btn desk-track'
            button.textContent = 'Review in Studio Desk'
            button.onclick = () => parent.postMessage({
                kind: 'feedback',
                id,
                message: card.querySelector('.msg')?.innerText || '',
                details: card.querySelector('.meta')?.innerText || ''
            }, 'DESK_ORIGIN')
            actions.append(button)
        }
    }
    new MutationObserver(decorate).observe(document.body, {
        subtree: true,
        childList: true
    })
    decorate()
}

if (parent !== window) {
    const footprint = document.querySelector('.side-foot')
    if (footprint) document.querySelector('.main-head')?.append(footprint)
    const update = () => {
        parent.postMessage({
            kind: 'size',
            height: Math.ceil(document.querySelector('.shell').getBoundingClientRect().height)
        }, 'DESK_ORIGIN')
    }
    new ResizeObserver(update).observe(document.querySelector('.shell'))
    window.addEventListener('hashchange', () => parent.postMessage({
        kind: 'route',
        module: location.hash.split('/')[2]
    }, 'DESK_ORIGIN'))
}
if (parent !== window) {
    let zoomed = false
    new MutationObserver(() => {
        const open = !!document.querySelector('#zoom[open]')
        if (open === zoomed) return
        zoomed = open
        parent.postMessage({
            kind: 'zoom',
            open
        }, 'DESK_ORIGIN')
    }).observe(document.body, {
        childList: true,
        subtree: true,
        attributes: true,
        attributeFilter: ['open']
    })
}