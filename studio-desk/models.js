// Which AI models may work on this project. The director ticks them, Studio Desk assigns the work.
const JOBS = [
    ['coordinator', 'Planning and design'],
    ['opus', 'Code'],
    ['standard', 'Everyday work'],
    ['small', 'Small checked jobs']
]
const PRESETS = [
    ['recommended', 'Recommended mix', 'Strong models where it counts, cheaper ones for simple work.'],
    ['best', 'Only the best', 'Everything goes to the strongest models. Uses your plans up fastest.'],
    ['low', 'Low cost', 'For small plans. Expect more corrections on hard work.']
]
const sameKeys = (a, b) => [...a].sort().join() === [...b].sort().join()

const presetOf = d => {
    const on = d.list.filter(x => x.on && x.pair).map(x => x.key)
    return PRESETS.find(([k]) => sameKeys(d.presets[k] || [], on))?.[1] || 'Your own choice'
}

// Next to the message box: what your next message is worked on with.
async function modelLine() {
    const box = $('#modelLine'),
        project = p
    if (!box) return
    const d = await api(url('/models')).catch(() => null)
    if (project !== p || !$('#modelLine') || !d?.online) return
    $('#modelLine').innerHTML = 'AI models: <button class="plain" id="aiModels">' + esc(presetOf(d)) + '</button>'
    $('#aiModels').onclick = () => showModels()
}

async function showModels() {
    const project = p
    pop('AI models for ' + p.name, '<div id="modelBox"><p>Asking T3…</p></div>', true)
    let d
    try {
        d = await api(url('/models'))
    } catch (e) {
        d = {
            online: false
        }
    }
    const box = $('#modelBox')
    if (!box || project !== p) return
    if (!d.online) return box.innerHTML = '<p>T3 can’t be reached right now. Open T3 Code and try again.</p>'
    const on = new Set(d.list.filter(x => x.on && x.pair).map(x => x.key))
    // The server's order, so you see the result before you save.
    const fit = d.order
    const name = k => d.list.find(x => x.key === k)?.name
    const ready = d.list.filter(x => x.pair),
        missing = d.list.filter(x => !x.pair)
    const draw = () => {
        const preset = PRESETS.find(([k]) => sameKeys(d.presets[k] || [], on))
        box.innerHTML = '<div class="presets" role="group" aria-label="Quick choice">' + PRESETS.map(([k, title, text]) => '<button data-preset="' + k + '" aria-pressed="' + (preset?.[0] === k) + '"><b>' + (preset?.[0] === k ? '✓ ' : '') + title + '</b><span>' + text + '</span></button>').join('') + '</div>' +
            '<h3>Or choose yourself</h3><div class="modelList">' + ready.map(x => '<label class="modelRow"><input type="checkbox" data-model="' + x.key + '"' + (on.has(x.key) ? ' checked' : '') + '><span><b>' + esc(x.name + ' ' + x.version) + '</b>' + x.tags.map(t => '<i class="modelTag">' + esc(t) + '</i>').join('') + '<small>' + esc(x.text) + '</small></span><em>' + esc(x.account) + '<small>Cost: ' + esc(x.cost.toLowerCase()) + '</small></em></label>').join('') + '</div>' +
            (missing.length ? '<p class="sub">Not ready in T3: ' + esc(missing.map(x => x.name).join(', ')) + '</p>' : '') +
            '<h3>Who does what</h3><dl class="jobs">' + JOBS.map(([k, text]) => '<div><dt>' + text + '</dt><dd>' + esc(name(fit[k].find(x => on.has(x))) || '–') + '</dd></div>').join('') + '</dl>' +
            (on.size && !on.has('astra') && !on.has('opus') ? '<p class="note">No strong model is chosen. Planning, design and difficult code will need more corrections from you.</p>' : '') +
            '<p class="sub">Agents that already work keep their model.' + (p.coordinator ? ' Saving sends your coordinator a short message, which uses your AI account.' : '') + ' “Fastest” comes from our own test with six small jobs; the biggest models weren’t timed.</p>' +
            '<div class="row"><div class="spacer"></div><button class="primary" id="saveModels"' + (on.size ? '' : ' disabled') + '>Save</button></div>'
        $('#saveModels').onclick = async e => {
            e.currentTarget.disabled = true
            try {
                const r = await api(url('/models'), {
                    keys: [...on]
                })
                if (project !== p) return
                modal.close()
                r.coordinator && !r.told ? warn('Saved, but your coordinator couldn’t be told. Save again when T3 runs.') : toast('Saved. New agents use these models.')
                modelLine()
            } catch (x) {
                warn(x.message)
                if ($('#saveModels')) $('#saveModels').disabled = false
            }
        }
    }
    box.onclick = e => {
        const b = e.target.closest('[data-preset]')
        if (!b) return
        on.clear()
        d.presets[b.dataset.preset].forEach(k => on.add(k))
        draw()
        box.querySelector('[data-preset="' + b.dataset.preset + '"]').focus()
    }
    box.onchange = e => {
        const k = e.target.dataset.model
        if (!k) return
        e.target.checked ? on.add(k) : on.delete(k)
        draw()
        box.querySelector('[data-model="' + k + '"]').focus()
    }
    draw()
}