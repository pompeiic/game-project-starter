// Project-scoped file browsing and handoff to the task board.
const folderOf = file => file.split('/').slice(0, -1).join('/') || 'Project root'
const reviewFile = name => p.reviewFiles?.includes(name)
const fileTag = name => reviewFile(name) ? '<span class="tag reviewTag">Review copy</span>' : ''
const isImage = name => /\.(webp|png|jpe?g)$/i.test(name)
let imageSet = [],
    compareLeft = '',
    viewerFile = '',
    libraryState = {}

const featureRules = [
    ['Scenario & level editor', /scenario|map[-_ ]?editor|conquest|custommap/i],
    ['Playtests & QA', /playtest|feedback|testreport|qa[-_/]|regression/i],
    ['Multiplayer', /network|multiplayer|co[-_ ]?op|replication|lobby|steam/i],
    ['Units & combat', /horse|rider|cavalry|battle|combat|squad|unit|soldier|charge|spear|archer|knight|crossbow|infantry|formation/i],
    ['Economy & buildings', /econom|building|workshop|barracks|mine|resource|castle|smith|serf|market|mill|construction|forester|farm|tavern|workshall/i],
    ['World & terrain', /map|world|terrain|landscape|water|biome|weather|wildlife|river|tree|forest|season|grass|lake|rock|cliff/i],
    ['Interface', /(^|[\/_.-])ui([\/_.-]|$)|hud|menu|tooltip|banner|inspector|icon|cursor|panel/i],
    ['Design & planning', /gdd|design|decisions|plans|milestone|production|roadmap|devlog/i],
    ['Art & concepts', /concept|artsource|generated|render|model|asset|material|texture/i],
    ['Engineering', /script|build|performance|architecture|debug|profil|tools|technical/i]
]

function topicsFor(file) {
    const topics = featureRules.filter(([, pattern]) => pattern.test(file)).map(([name]) => name)
    return topics.length ? topics : ['Other']
}

function resetLibrary() {
    libraryState = {
        topic: '',
        docs: {
            group: '',
            q: ''
        },
        shots: {
            group: '',
            q: ''
        }
    }
    compareLeft = viewerFile = ''
    imageSet = []
}

function groupOf(file, shots) {
    if (reviewFile(file)) return 'Review copies'
    if (file.startsWith('Saved/')) return 'Editor captures'
    if (file.startsWith('Content/')) return 'Game assets'
    if (file.startsWith('ArtSource/')) return 'Art source'
    if (file.startsWith('docs/')) {
        const path = file.split('/')
        if (path.length === 2) return 'Project guides'
        return 'docs / ' + path[1]
    }
    return file.includes('/') ? file.split('/')[0] : 'Project root'
}

function favorites() {
    return JSON.parse(localStorage.getItem('saved-files-' + p.id) || '[]')
}

function favoriteButton(name) {
    return btn('star', favorites().includes(name) ? '★ Saved' : '☆ Save', '', name)
}

function star(name, b) {
    const files = favorites()
    const kept = files.includes(name) ? files.filter(x => x !== name) : [name, ...files]
    localStorage.setItem('saved-files-' + p.id, JSON.stringify(kept))
    b.textContent = kept.includes(name) ? '★ Saved' : '☆ Save'
}

function filePurpose(file, shots) {
    if (shots) {
        if (/(^|[/_.-])(before|after)([/_.-]|$)/i.test(file)) return 'Before and after'
        if (/concept|reference|mockup|artsource/i.test(file)) return 'Concepts and references'
        if (/^Content\//i.test(file) || /icons?\//i.test(file)) return 'Game assets'
        if (/playtest|feedback/i.test(file)) return 'Playtest evidence'
        if (/^Saved\//i.test(file)) return 'Editor captures'
        return 'Gallery and screenshots'
    }
    if (/playtest|reports|postmortem|log\.md/i.test(file)) return 'Logs and reports'
    if (/plans|design|gdd|decisions|production|roadmap/i.test(file)) return 'Design and plans'
    if (/research|reference|inspiration/i.test(file)) return 'Research'
    if (/tools|scripts|skill\.md|setup|build|testing/i.test(file)) return 'Tools and setup'
    return 'Guides and systems'
}

function library(shots) {
    const files = shots ? p.images : p.docs,
        state = shots ? libraryState.shots : libraryState.docs
    const groups = {},
        saved = new Set(favorites())
    for (const name of files) {
        const key = groupOf(name, shots)
        groups[key] = (groups[key] || 0) + 1
    }
    const types = new Map(files.map(f => [f, filePurpose(f, shots)]))
    const topics = new Map(files.map(f => [f, topicsFor(f)]))
    const counts = new Map()
    for (const keys of topics.values())
        for (const key of keys) counts.set(key, (counts.get(key) || 0) + 1)
    const other = shots ? p.docs : p.images
    const cross = other.filter(f => !libraryState.topic || topicsFor(f).includes(libraryState.topic)).length
    page.innerHTML = head(shots ? 'Screenshots' : 'Documents', files.length.toLocaleString() + (shots ? ' images · filter by folder or filename' : ' documents · Ctrl K searches contents across the project'), btn('relatedFiles', (shots ? 'Documents' : 'Screenshots') + ' · ' + cross)) +
        '<div class="triageBar topics">' + ['', ...new Set([...counts.keys()].sort().concat(libraryState.topic ? [libraryState.topic] : []))].map(x => btn('topic', esc(x || 'All features') + ' <b>' + (x ? (counts.get(x) || 0) : files.length) + '</b>', libraryState.topic === x ? 'chosen' : '', x)).join('') + '</div>' +
        '<div class="tools libraryTools"><input id="fileQuery" type="search" aria-label="Filter files" placeholder="Filter by filename or folder" value="' + esc(state.q) + '"><select id="purpose" aria-label="File type"><option value="">All types</option>' + opts([...new Set(types.values())].sort(), state.purpose) + '</select><select id="group" aria-label="Collection"><option value="">All collections</option>' +
        '<option value="saved" ' + (state.group === 'saved' ? 'selected' : '') + '>★ Saved</option>' + Object.keys(groups).sort().map(key => '<option value="' + esc(key) + '" ' + (state.group === key ? 'selected' : '') + '>' + esc(key) + ' (' + groups[key] + ')</option>').join('') +
        '</select><span id="matches" class="sub"></span></div><div id="comparison"></div><div id="files"></div>'

    function draw() {
        const terms = state.q.toLowerCase().trim().split(/\s+/)
        const rows = files.filter(name => (!state.purpose || types.get(name) === state.purpose) && (!libraryState.topic || topics.get(name).includes(libraryState.topic)) && (!state.group || groupOf(name, shots) === state.group || (state.group === 'saved' && saved.has(name))) && terms.every(t => name.toLowerCase().includes(t)))
        $('#matches').textContent = rows.length + ' matches'
        const out = $('#files')
        if (shots) {
            imageSet = rows
            out.innerHTML = thumbs(rows)
        } else {
            const priority = ['docs/gdd.md', 'docs/production.md', 'docs/design.md', 'docs/decisions.md', 'docs/devlog.md']
            rows.sort((a, b) => (priority.includes(a) ? priority.indexOf(a) : 10) - (priority.includes(b) ? priority.indexOf(b) : 10))
            out.innerHTML = '<div class="list">' + rows.map(name => btn('doc', icon(3) + '<div><h3>' + esc(name.split('/').pop()) + '</h3><p>' + esc(folderOf(name)) + '</p></div>' + fileTag(name), 'item', JSON.stringify([name]))).join('') + '</div>'
        }
        if (!rows.length) out.innerHTML = '<p>No matching files. Clear the query or change collection.</p>'
        showPinned()
    }
    for (const el of document.querySelectorAll('.topics button')) el.onclick = () => {
        libraryState.topic = el.dataset.id
        visible = 36
        library(shots)
    }
    $('[data-a=relatedFiles]').onclick = () => {
        const dest = shots ? libraryState.docs : libraryState.shots
        dest.purpose = dest.group = dest.q = ''
        go(shots ? 3 : 4)
    }
    $('#fileQuery').oninput = e => {
        state.q = e.target.value;
        visible = 36;
        draw()
    }
    $('#purpose').onchange = e => {
        state.purpose = e.target.value;
        visible = 36;
        draw()
    }
    $('#group').onchange = e => {
        state.group = e.target.value;
        visible = 36;
        draw()
    }
    draw()
}

function showPinned() {
    if ($('#comparison')) $('#comparison').innerHTML = compareLeft ? '<div class="tools"><span class="sub">Compare with ' + esc(compareLeft) + '</span>' + btn('unpin', 'Clear') + '</div>' : ''
}

function viewShot(name) {
    viewerFile = name
    if (!imageSet.includes(name)) imageSet = p.images.filter(x => folderOf(x) === folderOf(name))
    const pos = imageSet.indexOf(name)
    const pair = compareLeft && compareLeft !== name ? [compareLeft, name] : [name]
    const bodies = pair.map(x => '<figure><a href="' + pic(x, true) + '" target="_blank" rel="noopener"><img src="' + pic(x, true) + '" alt="' + esc(x) + '"></a><figcaption>' + esc(x) + ' ' + fileTag(x) + '</figcaption></figure>').join('')
    pop(pair.length === 2 ? 'Compare images' : name.split('/').pop(),
        '<div class="viewer">' + bodies + '</div><div class="tools">' +
        (imageSet.length > 1 ? btn('step', '← Previous', '', '-1') + '<span class="sub">' + (pos + 1) + ' / ' + imageSet.length + '</span>' + btn('step', 'Next →', '', '1') : '') +
        '<div class="spacer"></div>' + btn(compareLeft ? 'unpin' : 'pin', compareLeft ? 'Clear comparison' : 'Compare with…') +
        favoriteButton(name) + btn('watchScene', 'Track scene', '', name) + btn('copyFile', 'Copy path', '', name) + btn('fromFile', '＋ Task', 'primary', name) + '</div>', true)
    modal.classList.add('viewerDialog')
}

function stepShot(dir) {
    if (imageSet.length) viewShot(imageSet[(imageSet.indexOf(viewerFile) + dir + imageSet.length) % imageSet.length])
}
document.addEventListener('keydown', e => {
    if (!modal.open || !modal.classList.contains('viewerDialog')) return
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        stepShot(e.key === 'ArrowRight' ? 1 : -1)
    }
})

function fromFile(name) {
    const files = isImage(name) && compareLeft && compareLeft !== name ? [compareLeft, name] : [name]
    const selection = window.getSelection()?.toString().trim().slice(0, 2000)
    edit('', 0, {
        title: ('Review ' + name.split('/').pop()).slice(0, 170),
        attachments: files,
        notes: (selection && !isImage(name) ? selection + '\n\n' : '') + 'What needs to change?\n\nHow to verify it\n'
    })
}

function attachmentControls(form, files, draft) {
    const holder = document.createElement('div')
    holder.className = 'attachments'
    form.querySelector('.context').before(holder)
    holder.innerHTML = '<div id="attached"></div><details><summary>＋ Attach a document or image</summary><input type="search" id="attachSearch" placeholder="Find a filename or folder" aria-label="Find attachment"><div id="attachResults"></div></details>'

    function render() {
        $('#attached').innerHTML = files.map((name, i) => '<div class="row">' + (isImage(name) ? '<a href="' + pic(name, true) + '" target="_blank" rel="noopener"><img src="' + pic(name) + '" width="56" alt="View"></a>' : '') + '<span>' + esc(name) + ' ' + fileTag(name) + '</span><button type="button" aria-label="Remove attachment" data-remove="' + i + '">×</button></div>').join('')
        const q = $('#attachSearch').value.toLowerCase().trim()
        $('#attachResults').innerHTML = q ? [...p.docs, ...p.images].filter(x => x.toLowerCase().includes(q) && !files.includes(x)).slice(0, 7).map(x => '<button type="button" data-attach="' + esc(x) + '">' + esc(x) + '</button>').join('') : ''
    }
    holder.oninput = e => {
        e.stopPropagation();
        render()
    }
    holder.onkeydown = e => {
        if (e.key === 'Enter' && e.target.id === 'attachSearch') e.preventDefault()
    }
    holder.onclick = e => {
        const el = e.target.closest('button')
        if (!el) return
        if (el.dataset.attach) {
            if (files.length >= 12) return warn('Maximum of 12 attachments.')
            files.push(el.dataset.attach)
        } else files.splice(Number(el.dataset.remove), 1)
        render();
        draft()
    }
    render()
}

function enhanceDoc(name) {
    const folder = folderOf(name)
    const shots = p.images.filter(x => folderOf(x) === folder)
    const strip = document.createElement('div')
    strip.className = 'tools fileStrip'
    strip.innerHTML = btn('go', 'Library', '', 20) + btn('go', 'All documents', '', 3) + favoriteButton(name) + btn('copyFile', 'Copy path', '', name) + btn('fromFile', '＋ Task', '', name) +
        (shots.length ? btn('folderShots', 'View ' + shots.length + ' images', '', folder) : '') + fileTag(name)
    $('.reader').before(strip)
    for (const b of document.querySelectorAll('article .inlineShot')) {
        b.prepend(Object.assign(document.createElement('img'), {
            loading: 'lazy',
            alt: '',
            src: pic(b.dataset.id)
        }))
    }
}
// Library home: shelves for the key documents, the development story, collections and new files.
paths.push('M4 4h4v16H4z M10 4h4v16h-4z M15.5 5.2l3.6-1 3.4 15.6-3.6 1z')
navIcons[20] = paths.length - 1
const keyDocs = [
    ['docs/gdd.md', 'Game design', 'The game we are making'],
    ['docs/design.md', 'How it works now', 'What the game does today'],
    ['docs/production.md', 'Production plan', 'Milestones and tasks'],
    ['docs/decisions.md', 'Decisions', 'Choices we settled and why'],
    ['docs/journal/README.md', 'Development story', 'From first idea to release'],
    ['docs/devlog.md', 'Devlog', 'Every change, by date']
]

function shelfHead(title, sub, more = '') {
    return '<div class="shelfHead"><div><h2>' + esc(title) + '</h2>' + (sub ? '<p class="sub">' + esc(sub) + '</p>' : '') + '</div>' + more + '</div>'
}

function storyCard(e) {
    return btn('doc', (e.cover ? '<img loading="lazy" alt="" src="' + pic(e.cover) + '">' : '<span class="storyBlank">' + icon(3) + '</span>') +
        '<span class="storyMeta">' + esc([e.date, e.kind].filter(Boolean).join(' · ')) + '</span><h3>' + esc(e.title) + '</h3>' +
        (e.summary ? '<p>' + esc(e.summary) + '</p>' : ''), 'card storyCard', JSON.stringify([e.file]))
}

function collections() {
    const all = new Map()
    const add = (file, kind) => {
        for (const topic of topicsFor(file)) {
            if (topic === 'Other') continue
            const c = all.get(topic) || all.set(topic, { docs: 0, shots: 0, cover: '' }).get(topic)
            c[kind]++
            if (kind === 'shots' && !c.cover && !file.startsWith('Content/')) c.cover = file
        }
    }
    p.docs.forEach(f => add(f, 'docs'))
    p.images.forEach(f => add(f, 'shots'))
    return [...all].sort((a, b) => (b[1].docs + b[1].shots) - (a[1].docs + a[1].shots))
}

function libraryHome() {
    const story = p.journal || []
    const saved = favorites().filter(x => p.docs.includes(x) || p.images.includes(x))
    const books = keyDocs.filter(([f]) => p.docs.includes(f))
    const recentShots = p.images.filter(x => !x.startsWith('Content/')).slice(0, 8)
    const chapters = [...new Set(story.map(e => e.chapter || 'Entries'))]
    page.innerHTML = head('Library', p.docs.length.toLocaleString() + ' documents · ' + p.images.length.toLocaleString() + ' images' + (story.length ? ' · ' + story.length + ' story entries' : ''), '<div class="tools">' + btn('go', 'All documents', '', 3) + btn('go', 'All screenshots', '', 4) + '</div>') +
        '<div class="tools libraryTools"><input id="shelfQuery" type="search" aria-label="Search the library" placeholder="Search titles and folders · Enter searches inside documents"></div><div id="shelfResults"></div><div id="shelves">' +
        (books.length ? '<section class="shelf">' + shelfHead('Start here', 'The documents everything else builds on') + '<div class="books">' +
            books.map(([f, t, s], i) => btn('doc', '<i style="--c:' + ['#e9bf78', '#8fbaff', '#8bd7a7', '#d9a6f2', '#f2a38f', '#a3afbf'][i % 6] + '"></i><h3>' + esc(t) + '</h3><p>' + esc(s) + '</p>', 'book', JSON.stringify([f]))).join('') + '</div></section>' : '') +
        '<section class="shelf">' + shelfHead('Development story', story.length ? 'How the game came to be, newest first' : '', story.length && p.docs.includes('docs/journal/README.md') ? btn('doc', 'Read from the start', '', JSON.stringify(['docs/journal/README.md'])) : '') +
        (story.length ? chapters.map(ch => '<h3 class="chapter">' + esc(ch) + '</h3><div class="storyRow">' + story.filter(e => (e.chapter || 'Entries') === ch).map(storyCard).join('') + '</div>').join('') :
            '<div class="box emptyShelf"><p>No story yet. The dev-journal skill writes an illustrated entry for each milestone, playtest, decision and release into docs/journal, and it appears here.</p>' + btn('startJournal', 'Ask for the journal', 'primary') + '</div>') + '</section>' +
        '<section class="shelf">' + shelfHead('Collections', 'Documents and images grouped by part of the game') + '<div class="collections">' +
        collections().map(([name, c]) => btn('collection', (c.cover ? '<img loading="lazy" alt="" src="' + pic(c.cover) + '">' : '<span class="storyBlank">' + icon(4) + '</span>') + '<h3>' + esc(name) + '</h3><p>' + c.docs + ' documents · ' + c.shots + ' images</p>', 'card', name)).join('') + '</div></section>' +
        (recentShots.length || p.recentDocs?.length ? '<section class="shelf">' + shelfHead('Recently added') + (recentShots.length ? '<div class="recentShots">' + recentShots.map(x => btn('image', '<img loading="lazy" alt="' + esc(x.split('/').pop()) + '" src="' + pic(x) + '">', 'thumb', x)).join('') + '</div>' : '') +
            (p.recentDocs?.length ? '<div class="recentDocs">' + p.recentDocs.slice(0, 6).map(name => btn('doc', icon(3) + '<div><h3>' + esc(name.split('/').pop()) + '</h3><p>' + esc(folderOf(name)) + '</p></div>', 'item', JSON.stringify([name]))).join('') + '</div>' : '') + '</section>' : '') +
        (saved.length ? '<section class="shelf">' + shelfHead('★ Saved', 'Files you saved') + '<div class="list">' + saved.slice(0, 12).map(name => btn(isImage(name) ? 'image' : 'doc', icon(isImage(name) ? 4 : 3) + '<div><h3>' + esc(name.split('/').pop()) + '</h3><p>' + esc(folderOf(name)) + '</p></div>', 'item', isImage(name) ? name : JSON.stringify([name]))).join('') + '</div></section>' : '') +
        '</div>'
    imageSet = recentShots
    const q = $('#shelfQuery')
    q.oninput = () => {
        const terms = q.value.toLowerCase().trim().split(/\s+/).filter(Boolean)
        $('#shelves').hidden = !!terms.length
        if (!terms.length) return $('#shelfResults').innerHTML = ''
        const hit = x => terms.every(t => x.toLowerCase().includes(t))
        const docs = p.docs.filter(hit),
            shots = p.images.filter(hit)
        imageSet = shots
        $('#shelfResults').innerHTML = '<p class="sub">' + docs.length + ' documents · ' + shots.length + ' images · press Enter to search inside documents</p>' +
            (docs.length ? '<div class="list">' + docs.slice(0, 12).map(name => btn('doc', icon(3) + '<div><h3>' + esc(name.split('/').pop()) + '</h3><p>' + esc(folderOf(name)) + '</p></div>', 'item', JSON.stringify([name]))).join('') + '</div>' : '') +
            (shots.length ? '<h2>Images</h2>' + thumbs(shots) : '')
    }
    q.onkeydown = e => {
        if (e.key !== 'Enter' || !q.value.trim()) return
        search.value = q.value
        find()
    }
}

function openCollection(name) {
    libraryState.topic = name
    libraryState.docs = { group: '', q: '' }
    libraryState.shots = { group: '', q: '' }
    go(3)
}
