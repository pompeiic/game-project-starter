// Which AI model does which work on this project. The director chooses per kind of work.
const JOBS = [
    ['coordinator', 'Planning and design', 'Your coordinator, big decisions and how things look'],
    ['opus', 'Code', 'New features and difficult fixes, with their tests'],
    ['standard', 'Everyday work', 'Research, texts and everything in between'],
    ['small', 'Small jobs', 'Clear little tasks that a test can check']
]
const PRESETS = [
    ['recommended', 'Recommended', 'Strong models where it counts, cheaper ones for simple work.'],
    ['best', 'Only the best', 'The strongest model for everything. Uses your plans up fastest.'],
    ['low', 'Low cost', 'For small plans. Expect more corrections on hard work.']
]
const HINTS = [
    ['recommended', 'recommended'],
    ['best', 'best'],
    ['cheapest', 'cheapest'],
    ['fastest', 'fastest']
]
const sameJobs = (a, b) => !!a && JOBS.every(([k]) => a[k] === b[k])
const presetOf = d => PRESETS.find(([k]) => sameJobs(d.presets[k], d.jobs))?.[1] || 'Your own choice'

// Next to the message box: what your next message is worked on with.
async function modelLine() {
    const project = p
    if (!$('#modelLine')) return
    const d = await api(url('/models')).catch(() => null)
    if (project !== p || !$('#modelLine') || !d?.online) return
    $('#modelLine').innerHTML = 'AI models: <button class="plain" id="aiModels">' + esc(presetOf(d)) + '</button>'
    $('#aiModels').onclick = () => showModels()
}

async function showModels() {
    const project = p
    pop('AI models for ' + p.name, '<div id="modelBox"><p>Asking T3…</p></div>', true)
    const d = await api(url('/models')).catch(() => ({
        online: false
    }))
    const box = $('#modelBox')
    if (!box || project !== p) return
    if (!d.online) return box.innerHTML = '<p>T3 can’t be reached right now. Open T3 Code and try again.</p>'
    let jobs = {
        ...d.jobs
    }
    const ready = d.list.filter(x => x.ready),
        missing = d.list.filter(x => !x.ready),
        family = k => k.split('@')[0],
        model = k => d.list.find(x => x.key === family(k)),
        older = k => k.includes('@') && k.split('@')[1] !== model(k).versions[0]
    const hints = (job, k) => HINTS.filter(([h]) => d.hints[job][h] === k).map(x => x[1])
    const option = (job, key, text) => '<option value="' + key + '"' + (jobs[job] === key ? ' selected' : '') + '>' + esc(text) + '</option>'
    // First the models, always in their newest version. Below, every version to stay on.
    const options = job => '<optgroup label="Always the newest version">' + ready.map(x => option(job, x.key, [x.name + ' ' + x.versions[0], ...hints(job, x.key)].join(' · '))).join('') + '</optgroup>' +
        '<optgroup label="Stay on one version">' + ready.flatMap(x => x.versions.map(v => option(job, x.key + '@' + v, x.name + ' ' + v + ' only'))).join('') + '</optgroup>'
    const draw = () => {
        const preset = PRESETS.find(([k]) => sameJobs(d.presets[k], jobs))
        box.innerHTML = '<div class="presets" role="group" aria-label="Quick choice">' + PRESETS.map(([k, title, text]) => '<button data-preset="' + k + '" aria-pressed="' + (preset?.[0] === k) + '"><b>' + (preset?.[0] === k ? '✓ ' : '') + title + '</b><span>' + text + '</span></button>').join('') + '</div>' +
            '<h3>Or choose for each kind of work</h3><div class="modelList">' + JOBS.map(([k, title, text]) => '<label class="modelRow"><span><b>' + title + '</b><small>' + text + '</small></span><span class="pick"><select data-job="' + k + '">' + options(k) + '</select><small>' + (older(jobs[k]) ? 'Older version. There is ' + esc(model(jobs[k]).versions[0]) + '.' : 'Cost: ' + esc(model(jobs[k]).cost.toLowerCase())) + '</small></span></label>').join('') + '</div>' +
            (d.weak.includes(family(jobs.coordinator)) || d.weak.includes(family(jobs.opus)) ? '<p class="note">' + esc((d.weak.includes(family(jobs.coordinator)) ? model(jobs.coordinator).name : model(jobs.opus).name)) + ' is made for small jobs. ' + (d.weak.includes(family(jobs.coordinator)) ? 'Planning and design' : 'Difficult code') + ' will need more corrections from you.</p>' : '') +
            '<details class="modelGuide"><summary>Compare the models</summary><table><tr><th>Model</th><th>Good for</th><th>Cost</th><th>Needs</th></tr>' + ready.map(x => '<tr><td><b>' + esc(x.name + ' ' + x.versions[0]) + '</b></td><td>' + esc(x.text) + '</td><td>' + esc(x.cost) + '</td><td>' + esc(x.account) + '</td></tr>').join('') + '</table>' +
            (missing.length ? '<p class="sub">Not ready in T3: ' + esc(missing.map(x => x.name).join(', ')) + '</p>' : '') + '<p class="sub">“Fastest” comes from our own test with six small jobs. The biggest models weren’t timed.</p></details>' +
            '<p class="sub">Agents that already work keep their model.' + (p.coordinator ? ' Saving sends your coordinator a short message, which uses your AI account.' : '') + '</p>' +
            '<div class="row"><div class="spacer"></div><button class="primary" id="saveModels">Save</button></div>'
        $('#saveModels').onclick = async e => {
            e.currentTarget.disabled = true
            try {
                const r = await api(url('/models'), {
                    jobs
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
    const redraw = focus => {
        const open = box.querySelector('.modelGuide').open
        draw()
        box.querySelector('.modelGuide').open = open
        box.querySelector(focus).focus()
    }
    box.onclick = e => {
        const b = e.target.closest('[data-preset]')
        if (!b) return
        jobs = {
            ...d.presets[b.dataset.preset]
        }
        redraw('[data-preset="' + b.dataset.preset + '"]')
    }
    box.onchange = e => {
        const k = e.target.dataset.job
        if (!k) return
        jobs[k] = e.target.value
        redraw('[data-job="' + k + '"]')
    }
    draw()
}