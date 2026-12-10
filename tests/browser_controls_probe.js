async function probe(frame) {
  const win = frame.contentWindow;
  const doc = frame.contentDocument;
  for (const elem of doc.querySelectorAll('[data-role-message]')) {
    elem.id = 'role-probe-' + elem.dataset.roleMessage;
  }
  const check = (condition, name) => { if (!condition) throw new Error(name); };
  const node = id => doc.getElementById(id);
  const text = id => node(id).textContent;
  const change = (field, value, event = 'change') => {
    field.value = value;
    field.dispatchEvent(new win.Event(event, {bubbles: true}));
  };
  const controls = new Set();
  const select = (id, event, output) => {
    const field = node(id);
    const previous = text(output);
    const option = [...field.options].find(entry => entry.value !== field.value);
    change(field, option.value, event);
    check(text(output) !== previous, id);
    controls.add(field);
  };

  for (const lang of ['ar', 'en']) {
    change(node('language-select'), lang);
    check(doc.documentElement.dir === (lang === 'ar' ? 'rtl' : 'ltr'), 'language direction');
    select('laserstone-role-' + lang, 'change', 'role-probe-' + lang);
  }
  controls.add(node('language-select'));

  const links = [...doc.querySelectorAll('a[href^="#"]')];
  for (const link of links) {
    const target = link.getAttribute('href');
    check(doc.getElementById(target.slice(1)), 'Missing local target ' + target);
    link.click();
    check(win.location.hash === target, 'Local link activation ' + target);
  }
  for (const button of doc.querySelectorAll('.cockpit-switch,.learning-step')) {
    button.click();
    check(button.getAttribute('aria-pressed') === 'true', button.className);
    controls.add(button);
  }
  node('learning-prev').click();
  check(text('learning-count').startsWith('4 '), 'learning previous');
  node('learning-next').click();
  check(text('learning-count').startsWith('5 '), 'learning next');
  node('roadmap-alert-button').click();
  check(!node('roadmap-alert-details').hidden, 'roadmap alert details');
  ['learning-prev','learning-next','roadmap-alert-button'].forEach(id => controls.add(node(id)));

  select('explorer-wavelength', 'change', 'explorer-energy');
  select('lab-wavelength', 'change', 'lab-ratio');
  select('library-category', 'change', 'library-count');
  change(node('library-search'), 'unmatchable-probe', 'input');
  check(text('library-count').endsWith('0'), 'library search');
  controls.add(node('library-search'));

  for (const [id, value, output] of [
    ['lab-incident','17','lab-absolute'], ['lab-alpha','1.65','lab-ratio'],
    ['lab-depth','7','lab-ratio'], ['flight-alpha','1.4','flight-transmitted'],
    ['flight-depth','7','flight-transmitted'], ['flight-intensity','17','flight-transmitted']
  ]) {
    const previous = text(output);
    change(node(id), value, 'input');
    check(text(output) !== previous, id);
    controls.add(node(id));
  }

  const exported = [];
  win.URL.createObjectURL = blob => { exported.push(blob); return 'blob:local-probe'; };
  win.URL.revokeObjectURL = () => {};
  const click = win.HTMLAnchorElement.prototype.click;
  win.HTMLAnchorElement.prototype.click = function () { if (!this.download) click.call(this); };
  node('flight-curve').setAttribute('points', '');
  node('flight-run').click();
  check(node('flight-curve').getAttribute('points').length > 10, 'flight run');
  node('flight-export').click();
  const importFile = (id, blob, name) => {
    const file = new win.File([blob], name, {type: 'text/csv'});
    const transfer = new win.DataTransfer();
    transfer.items.add(file);
    node(id).files = transfer.files;
    node(id).dispatchEvent(new win.Event('change', {bubbles: true}));
    controls.add(node(id));
  };
  check(exported.length === 1, 'flight export');
  importFile('flight-import', exported[0], 'local-derived.csv');
  for (let attempt = 0; attempt < 10 && !text('flight-import-status').startsWith('PASS'); attempt++) {
    await new Promise(resolve => win.setTimeout(resolve, 20));
  }
  check(text('flight-import-status').startsWith('PASS'), 'flight export/import round trip');
  importFile('iv-file', 'voltage_V,current_A\n0,0.3\n0.3,0.2\n0.6,0\n', 'synthetic.csv');
  for (let attempt = 0; attempt < 10 && node('iv-export').disabled; attempt++) {
    await new Promise(resolve => win.setTimeout(resolve, 20));
  }
  check(!node('iv-export').disabled, 'I–V local input');
  node('iv-demo').click();
  check(text('iv-provenance').includes('SYNTHETIC_DEMONSTRATION'), 'I–V demo');
  node('iv-export').click();
  check(exported.length === 2 && (await exported[1].text()).includes('SYNTHETIC_DEMONSTRATION'), 'I–V export');
  ['flight-run','flight-export','iv-demo','iv-export'].forEach(id => controls.add(node(id)));
  check([...doc.querySelectorAll('button,input,select')].every(control =>
    controls.has(control) || control.closest('#local-council,[data-optical-calculator]')), 'untested input or button');
  change(node('language-select'), 'ar');
  check(doc.documentElement.scrollWidth <= win.innerWidth, 'RTL document overflow');
  return {width: win.innerWidth, activated_links: links.length, exercised_controls: controls.size};
}

for (const frame of document.querySelectorAll('iframe')) {
  frame.onload = async () => {
    try {
      frame.dataset.report = JSON.stringify(await probe(frame));
    } catch (error) {
      frame.dataset.report = JSON.stringify({error: error.message});
    }
  };
  frame.src = 'index.html';
}
