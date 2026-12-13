async function teamControls(t, data, saved) {
    const box = $('#teamActions'),
        project = p
    if (!box) return
    const dest = await api(url('/team'))
    if (project !== p || !box.isConnected) return
    if (!dest.repo) {
        box.innerHTML = '<a href="https://github.com/pompeiic/game-project-starter/blob/main/TEAM.md" target="_blank" rel="noopener">Set up team sharing ↗</a>'
        return
    }
    const repo = dest.repo
    const path = url('/team/' + t.id)
    const shots = [...data.captures, ...(saved?.shots || [])]
    box.innerHTML = '<a href="https://github.com/' + esc(repo) + '" target="_blank" rel="noopener">Team portal ↗</a> <button id="shareReview">Share review…</button>'
    const draft = {
        title: t.title.slice(0, 120),
        summary: '',
        status: 'For review',
        images: []
    }

    function formShare() {
        pop('Share review', '<div class="dispatchBody"><p>Private GitHub repository · <strong>' + esc(repo) + '</strong>. Everyone with repository access can read the snapshot, including organization members with inherited access. History is retained.</p><label>Title<input id="teamTitle" maxlength="120" value="' + esc(draft.title) + '"></label><label>Team status<select id="teamState">' + opts(['For review', 'Changes requested', 'Retest', 'Accepted', 'Deferred'], draft.status) + '</select></label><label>Summary<textarea rows="4" id="teamSummary" maxlength="3000" placeholder="Write only what the team should see.">' + esc(draft.summary) + '</textarea></label>' + (saved?.note ? '<button id="useNote">Copy saved feedback into draft</button>' : '') + (shots.length ? '<h3>Optional screenshots · choose up to four</h3><div class="reviewShots">' + shots.map((x, i) => '<label><img alt="Screenshot ' + (i + 1) + '" src="' + url('/captures/' + x.id) + '"><input type="checkbox" class="teamPick" value="' + x.id + '" ' + (draft.images.includes(x.id) ? 'checked' : '') + '> ' + esc(x.label || 'Capture ' + (i + 1)) + '</label>').join('') + '</div>' : '') + '<p>Inspect every selected image for personal or confidential details. Captions, local paths and raw reports are excluded.</p><button id="teamPreview" class="primary">Preview locally</button></div>')
        if ($('#useNote')) $('#useNote').onclick = () => $('#teamSummary').value = saved.note.slice(0, 3000)
        $('#teamPreview').onclick = async () => {
            Object.assign(draft, {
                title: $('#teamTitle').value.trim(),
                summary: $('#teamSummary').value.trim(),
                status: $('#teamState').value,
                images: [...modal.querySelectorAll('.teamPick:checked')].map(x => x.value)
            })
            const old = $('#teamPreview')
            const result = await api(path, {
                ...draft,
                repo,
                rev: data.rev,
                key: data.key,
                action: 'preview'
            })
            if (!modal.open || !old.isConnected || project !== p) return
            pop('Confirm private snapshot', '<div class="dispatchBody"><p>Check this Markdown and the selected images. GitHub retains published history.</p><pre>' + esc(result.markdown) + '</pre><div class="reviewShots">' + draft.images.map(k => '<a target="_blank" rel="noopener" href="' + url('/captures/' + k) + '"><img alt="Selected screenshot" src="' + url('/captures/' + k) + '"></a>').join('') + '</div><label>Type <strong>' + esc(repo) + '</strong> to confirm the audience<input id="teamConfirm" autocomplete="off"></label><div class="tools"><button id="teamBack">Edit selection</button><button id="teamPublish" class="primary" disabled>Publish to GitHub</button></div></div>')
            $('#teamBack').onclick = formShare
            const publish = $('#teamPublish'),
                confirm = $('#teamConfirm')
            confirm.oninput = () => publish.disabled = confirm.value !== repo
            publish.onclick = async () => {
                if (publish.disabled || confirm.value !== repo) return
                publish.disabled = true;
                confirm.disabled = true;
                $('#teamBack').disabled = true
                const response = await api(path, {
                    repo,
                    rev: data.rev,
                    action: 'publish',
                    confirm: confirm.value,
                    token: result.token
                })
                if (project !== p) return
                if (publish.isConnected && modal.open) pop('Snapshot shared', '<a class="btn" target="_blank" rel="noopener" href="' + esc(response.link) + '">Open private review ↗</a>')
                else warn('Published to ' + repo)
            }
        }
    }
    $('#shareReview').onclick = formShare
}