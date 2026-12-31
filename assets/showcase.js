// The HTML contains the complete catalog and direct MP4 links without JavaScript.
document.querySelectorAll('.showcase').forEach(catalog => {
  const controls = catalog.querySelector('.switches');
  const buttons = [...controls.querySelectorAll('button')];
  const groups = buttons.map(button => document.getElementById(button.getAttribute('aria-controls')));
  function select(index) {
    groups.forEach((group, i) => {
      group.hidden = i !== index;
      buttons[i].setAttribute('aria-pressed', i === index);
    });
  }
  function revealTarget() {
    const target = document.getElementById(location.hash.slice(1));
    const index = groups.findIndex(group => group.contains(target));
    if (index !== -1) {
      select(index);
      target.scrollIntoView();
    }
  }
  buttons.forEach((button, i) => button.addEventListener('click', () => select(i)));
  controls.hidden = false;
  select(0);
  revealTarget();
  window.addEventListener('hashchange', revealTarget);
});

document.querySelectorAll('.studio').forEach(demo => {
  const choices = [...demo.querySelectorAll('.chooser button, .filters button')];
  const rows = [...demo.querySelectorAll('.person')];
  const identity = demo.querySelector('.identity');
  function show(row) {
    rows.forEach(item => item.setAttribute('aria-pressed', item === row));
    identity.replaceChildren(...['svg', 'b', 'em'].map(selector => row.querySelector(selector).cloneNode(true)));
    demo.querySelector('.sticky').textContent = row.dataset.note;
    demo.querySelector('.due b').textContent = row.dataset.task;
  }
  rows.forEach(row => row.addEventListener('click', () => show(row)));
  choices.forEach(choice => choice.addEventListener('click', () => {
    const filter = choice.textContent.trim();
    choices.forEach(button => button.setAttribute('aria-pressed', button === choice));
    rows.forEach((row, index) => {
      row.hidden = !(filter === 'All' || row.dataset.folder === filter ||
        (filter === 'Unread' && [0, 1].includes(index)) ||
        (filter === 'Needs reply' && [0, 2].includes(index)));
    });
    show(rows.find(row => !row.hidden));
  }));
});

document.querySelectorAll('.player').forEach(player => {
  const video = player.querySelector('video');
  const playlist = player.querySelectorAll('[data-video-slot]');
  playlist.forEach(link => link.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    playlist.forEach(item => item.setAttribute('aria-current', item === link));
    const base = link.href.slice(0, -4);
    video.replaceChildren();
    video.poster = base + '-poster.jpg';
    video.src = link.href;
    const feature = base.includes('/features/');
    if (feature) {
      const track = document.createElement('track');
      Object.assign(track, {kind: 'captions', label: 'English', srclang: 'en', src: base + '.vtt', default: true});
      video.append(track);
    }
    const name = link.textContent.trim();
    video.setAttribute('aria-label', name);
    player.querySelector('figcaption').textContent = name + (feature || base.includes('promo') ? ' · Recorded on WA Folders 2.4.1' : ' · Animated walkthrough');
    video.play().catch(() => { /* Native controls remain available. */ });
  }));
});
