let tourTab = -1

function steps() {
    return [
        [13, 'Start your day here', 'Play the newest version with one click and see what changed since last time. Tell your coordinator what should happen next in your own words. Everything that needs an answer from you is under Needs you.'],
        [2, 'Read the game design', 'Locate the feature in Game design. Look for its win condition and failure state. Use project search for the feature name if it is missing. Check whether the document belongs to a design preview.'],
        [7, 'Write notes while you play', p.playtest ? 'Notes from this PC and from playtesters are in one list, each with its screenshot. On Today, Have them fixed hands the new ones to your coordinator.' : 'Notes you write in the game show up here with their screenshot. On Today, Have them fixed hands the new ones to your coordinator.'],
        [12, 'Say yes or no', 'Open a result under Reviews and look at the pictures or play the build. Yes finishes it. With No you write what should change, and the same agent continues. Old results fold away, and you can close them together.'],
        [0, 'See the whole plan', 'The board shows what is planned, what agents work on, what waits for you and what is done. You rarely need to touch it: your coordinator keeps it current. Bigger cards show how many of their steps are done.']
    ]
}

function stopTour() {
    $('#guide').replaceChildren()
    tourTab = -1
}

function tour(index) {
    const list = steps(),
        key = 'walk-' + p.id
    if (index >= list.length) {
        localStorage.removeItem(key)
        stopTour()
        go(13)
        warn('Walkthrough complete. Reopen it anytime.')
        return
    }
    const [screen, title, body] = list[index]
    localStorage.setItem(key, index)
    tourTab = screen
    go(screen)
    $('#guide').innerHTML = '<section class="lesson"><small>WORKFLOW · ' + (index + 1) + ' / ' + list.length + '</small><h2>' + esc(title) + '</h2><p>' + esc(body) + '</p><div class="tools">' + (index ? '<button id="restart">Restart</button><button id="prev">Back</button>' : '') + '<button id="next" class="primary">' + (index === list.length - 1 ? 'Finish' : 'Next · ' + tabs[list[index + 1][0]]) + '</button><button id="pause">Pause</button></div></section>'
    $('#next').onclick = () => tour(index + 1)
    $('#pause').onclick = stopTour
    if (index) {
        $('#restart').onclick = () => tour(0)
        $('#prev').onclick = () => tour(index - 1)
    }
    $('#guide').scrollIntoView({
        block: 'nearest'
    })
}
$('#tour').onclick = () => {
    if (p) tour(Math.min(Number(localStorage.getItem('walk-' + p.id)) || 0, steps().length - 1))
}
