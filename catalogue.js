'use strict';

async function startCatalogue() {
  const el = id => document.getElementById(id);
  const skills = window.starterSkills || await (await fetch('./skills.json')).json();
  if (!Array.isArray(skills) || !skills.length) return;
  const mobile = matchMedia('(max-width:760px)');
  const query = el('query'), category = el('category');
  const storageKey = 'game-project-starter.field-guide.v1';
  const choices = new Map(), tasks = new Map();
  let selected = skills[0], inGuide = false, claude = false;
  let previous, marked = new Set();
  const localMessage = 'Progress stays in this tab until you close or reload it.';
  try {
    const saved = new Set(JSON.parse(localStorage.getItem(storageKey) || '[]'));
    marked = new Set(skills.map(s => s.name).filter(name => saved.has(name)));
    el('storage').textContent = 'Progress is saved in this browser. The total includes hidden checks.';
  } catch {
    el('storage').textContent = localMessage;
  }

  function progress() {
    el('progress').max = skills.length;
    el('progress').value = marked.size;
    el('total').textContent = marked.size + ' of ' + skills.length + ' reviewed';
    el('reset').textContent = previous ? 'Undo clear' : 'Clear all checks';
    el('reset').disabled = !marked.size && !previous;
    try {
      localStorage.setItem(storageKey, JSON.stringify([...marked]));
    } catch {
      el('storage').textContent = localMessage;
    }
  }

  el('reset').onclick = () => {
    if (previous) {
      marked = previous;
      previous = null;
    } else {
      previous = marked;
      marked = new Set();
    }
    for (const [s, row] of tasks) row.querySelector('input').checked = marked.has(s.name);
    progress();
  };

  function updateHost(useClaude) {
    claude = useClaude;
    el('codex').setAttribute('aria-pressed', !claude);
    el('claude').setAttribute('aria-pressed', claude);
    const dir = claude ? '.claude' : '.agents';
    el('install').textContent = ".\\start.ps1 -SkillsOnly -Skill " + selected.name +
      " -Destination 'D:\\Projects\\Example\\" + dir + "\\skills'";
    el('prompt').textContent = (claude ? '/' : '$') + selected.name + ' ' + selected.prompt;
    el('feedback').textContent = '';
  }
  el('codex').onclick = () => updateHost(false);
  el('claude').onclick = () => updateHost(true);

  function showSkill(skill) {
    selected = skill;
    for (const [s, button] of choices) button.setAttribute('aria-pressed', s === selected);
    el('kind').textContent = skill.category;
    el('name').textContent = skill.title;
    el('description').textContent = skill.description;
    el('source').href = 'https://github.com/pompeiic/game-project-starter/blob/main/template/.agents/skills/' +
      skill.name + '/SKILL.md';
    el('checkLink').href = '#field-guide/' + skill.name;
    updateHost(claude);
  }

  function focusDetails() {
    el('details').focus({preventScroll:true});
    el('details').scrollIntoView({block:'start'});
  }

  function choose(s, keyboard) {
    showSkill(s);
    history.replaceState(null, '', '#' + s.name);
    if (mobile.matches || keyboard) focusDetails();
    else if (el('details').getBoundingClientRect().top < 0) el('details').scrollIntoView();
  }

  for (const group of [...new Set(skills.map(s => s.category))].sort()) {
    category.add(new Option(group, group));
  }
  for (const s of skills) {
    const button = document.createElement('button');
    const label = document.createElement('span');
    label.textContent = s.category;
    button.append(label, s.title);
    button.onclick = event => choose(s, event.detail === 0);
    button.onkeydown = event => {
      if (!['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) return;
      const visible = [...choices.values()].filter(b => !b.hidden);
      let index = visible.indexOf(button) + (event.key === 'ArrowUp' ? -1 : 1);
      if (event.key === 'Home') index = 0;
      if (event.key === 'End') index = visible.length - 1;
      event.preventDefault();
      visible[Math.min(Math.max(0, index), visible.length - 1)].focus();
    };
    choices.set(s, button);
    el('choices').append(button);

    const row = document.createElement('div'), check = document.createElement('input');
    const caption = document.createElement('label'), task = document.createElement('span');
    const title = document.createElement('b'), link = document.createElement('a');
    title.textContent = s.title;
    task.append(title, s.check);
    check.type = 'checkbox';
    check.checked = marked.has(s.name);
    check.onchange = () => {
      previous = null;
      if (check.checked) marked.add(s.name);
      else marked.delete(s.name);
      progress();
    };
    caption.append(check, task);
    link.href = '#' + s.name;
    link.textContent = 'View skill →';
    link.setAttribute('aria-label', 'View skill for ' + s.title);
    row.append(caption, link);
    el('tasks').append(row);
    tasks.set(s, row);
  }

  // Keep the search and checklist in sync, including no-result states.
  function filter() {
    const words = query.value.toLowerCase().trim().split(/\s+/);
    const found = skills.filter(s => {
      const keywords = [s.title, s.name, s.category, s.description, s.prompt, s.check].join(' ').toLowerCase();
      return (!category.value || category.value === s.category) && words.every(w => keywords.includes(w));
    });
    for (const [s, button] of choices) {
      tasks.get(s).hidden = button.hidden = !found.includes(s);
    }
    el('results').textContent = found.length + (found.length === 1 ? ' skill' : ' skills');
    el('checks').hidden = !found.length || !inGuide;
    el('library').hidden = !found.length || inGuide;
    el('empty').hidden = found.length > 0;
    if (found.length) showSkill(found.includes(selected) ? selected : found[0]);
  }

  function clearSearch() {
    query.value = category.value = '';
    filter();
  }
  el('clear').onclick = () => {
    clearSearch();
    query.focus();
  };
  function search() {
    filter();
    el('choices').scrollTop = 0;
    history.replaceState(null, '', inGuide ? '#field-guide' : '#skills');
  }
  query.oninput = category.onchange = search;
  query.onkeydown = event => {
    if (event.key === 'Enter' && !inGuide && !el('library').hidden) choose(selected, true);
  };
  el('back').onclick = () => {
    choices.get(selected).focus({preventScroll:true});
    el('skills').scrollIntoView();
  };

  function navigate() {
    const anchor = location.hash.slice(1);
    const skill = skills.find(s => s.name === anchor || anchor === 'field-guide/' + s.name);
    if (anchor && !skill && anchor !== 'skills' && anchor !== 'field-guide') return;
    inGuide = anchor.startsWith('field-guide');
    el('browse').removeAttribute('aria-current');
    el('guide').removeAttribute('aria-current');
    el(inGuide ? 'guide' : 'browse').setAttribute('aria-current', 'page');
    if (skill) {
      selected = skill;
      if (choices.get(skill).hidden) clearSearch();
    }
    filter();
    if (!anchor) return;
    if (skill && inGuide) {
      const box = tasks.get(skill).querySelector('input');
      box.focus({preventScroll:true});
      box.scrollIntoView({block:'center'});
    } else if (skill && mobile.matches) {
      focusDetails();
    } else {
      if (!inGuide && !el('library').hidden) {
        const button = choices.get(selected);
        button.scrollIntoView({block:'nearest'});
      }
      el('skills').scrollIntoView();
      if (skill) choices.get(skill).focus({preventScroll:true});
    }
  }
  addEventListener('hashchange', navigate);
  // Reopen the current section after scrolling away from the controls.
  for (const link of document.querySelectorAll('a[href^="#"]')) {
    link.addEventListener('click', event => {
      if (link.hash === location.hash && !['#setup', '#resources', '#start', '#help'].includes(link.hash)) {
        event.preventDefault();
        navigate();
      }
    });
  }
  for (const button of document.querySelectorAll('[data-copy]')) {
    const label = button.textContent;
    let timer;
    function confirm(message) {
      button.textContent = message;
      clearTimeout(timer);
      timer = setTimeout(() => { button.textContent = label; }, 1600);
    }
    button.onclick = async () => {
      const target = el(button.dataset.copy);
      const text = target.textContent;
      try {
        await navigator.clipboard.writeText(text);
        if (target.textContent !== text) return;
        confirm('Copied ✓');
        el('feedback').textContent = button.dataset.copy === 'install' ? 'Command copied.' : 'Prompt copied.';
      } catch {
        if (target.textContent !== text) return;
        confirm('Selected');
        const range = document.createRange();
        range.selectNodeContents(target);
        window.getSelection().removeAllRanges();
        window.getSelection().addRange(range);
        el('feedback').textContent = 'Text selected. Use your device’s copy command.';
      }
    };
  }
  progress();
  el('browse').setAttribute('aria-current', 'page');
  filter();
  el('catalogue').hidden = false;
  el('fallback').hidden = true;
  navigate();
  if (['#setup', '#resources', '#start', '#help'].includes(location.hash)) el(location.hash.slice(1)).scrollIntoView();
}

startCatalogue().catch(() => {
  document.getElementById('fallback').hidden = false;
});


function startResources() {
  const box = document.getElementById('resource-query');
  const groups = document.querySelectorAll('.resource-group');
  const count = document.getElementById('resource-count');
  function filterResources() {
    const words = box.value.toLowerCase().trim().split(/\s+/);
    let matches = 0;
    for (const group of groups) {
      const title = group.querySelector('h3').textContent;
      const before = matches;
      for (const item of group.querySelectorAll('li')) {
        const text = (title + ' ' + item.textContent).toLowerCase();
        item.hidden = !words.every(word => text.includes(word));
        if (!item.hidden) matches++;
      }
      group.hidden = matches === before;
    }
    count.textContent = matches === 1 ? '1 resource' : matches + ' resources';
  }
  box.addEventListener('input', filterResources);
  filterResources();
  document.getElementById('resource-search').hidden = false;
}
startResources();
