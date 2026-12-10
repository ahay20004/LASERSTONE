async function verifyCouncil() {
  const panel = document.getElementById('local-council');
  const output = document.getElementById('council-output');
  const synthetic = panel.dataset.synthetic === 'true';
  const form = action => panel.querySelector('[data-action="' + action + '"]');
  const command = action => panel.querySelector('[data-command="' + action + '"]');
  const assert = (condition, message) => { if (!condition) throw new Error(message); };
  const checked = [];

  async function run(control, expected = 'success') {
    control.closest('details')?.setAttribute('open', '');
    await new Promise((resolve, reject) => {
      const timeout = setTimeout(() => { observer.disconnect(); reject(new Error('Council did not respond')); }, 4500);
      const observer = new MutationObserver(() => {
        if (!output.dataset.state) return;
        observer.disconnect();
        clearTimeout(timeout);
        resolve();
      });
      observer.observe(output, {attributes: true});
      control.click();
    });
    assert(output.dataset.state === expected, 'Unexpected Council state at ' + control.textContent.trim());
    if (expected === 'success' && output.textContent.startsWith('{')) return JSON.parse(output.textContent);
  }
  const submit = (action, expected) => run(form(action).querySelector('button'), expected);
  const councilLink = document.querySelector('header a[href="#advisory-council"]');
  assert(councilLink && document.querySelector('aside a[href="#advisory-council"]'), 'Council menu links missing');
  councilLink.click();
  assert(location.hash === '#advisory-council', 'Council navigation did not open');
  const answer = await submit('ask');
  assert(answer.source === 'LOCAL_DETERMINISTIC' && answer.external_agent_run === false, 'Dialogue origin invalid');
  assert(synthetic ? answer.result.input_kind === 'SYNTHETIC_DEMONSTRATION' : answer.result.analyzed_count > 0,
    'Engine result missing');
  checked.push('engine_dialogue');

  const roles = [...panel.querySelectorAll('[data-role]')];
  assert(roles.length === 6, 'Expected six interactive specialties');
  for (const role of roles) {
    role.click();
    assert(role.getAttribute('aria-pressed') === 'true', 'Specialty did not select');
    if (role.dataset.role !== 'physics') role.click();
  }
  form('convene').elements.id.value = 'BROWSER-SYNTHETIC-COUNCIL';
  form('convene').elements.summary.value = 'Synthetic acceptance task';
  const task = await submit('convene');
  assert(task.specialties.join() === 'physics', 'Selected specialty did not reach the Council');
  form('decide').elements.rationale.value = 'Wait for review';
  await submit('decide', 'error');
  roles.find(role => role.dataset.role === 'physics').click();
  assert(document.getElementById('council-review').open, 'Assigned role did not open the review');
  form('review').elements.reason.value = 'Synthetic human-entered review';
  form('review').elements.evidence.value = 'synthetic:fixture';
  const review = await submit('review');
  assert(review.review_status === 'READY_FOR_HUMAN_DECISION', 'Review gate stayed closed');
  form('consultation').elements.recipient.value = 'Synthetic guest';
  await submit('consultation', 'error');
  assert(output.textContent.includes('governance'), 'Disclosure denial missing');
  form('receipt').elements.run.value = 'UNVERIFIED-SYNTHETIC-RUN';
  const receipt = await submit('receipt');
  assert(receipt.status === 'UNVERIFIED', 'Review provenance was misrepresented');
  form('repair').elements.repair.value = JSON.stringify({
    task_id: task.task_id, change_ref: 'synthetic', tests: [{name: 'fixture', result: 'PASS', evidence_ref: 'synthetic'}],
    human_approval: true, trusted_runner_verified: true
  });
  const repair = await submit('repair');
  assert(repair.status === 'EVIDENCE_UNVERIFIED' && repair.execution_authorized === false,
    'Repair authorization was misrepresented');
  const decision = await submit('decide');
  assert(decision.human_decision === 'REVISE' && decision.execution_authorized === false,
    'Human decision or execution gate invalid');
  checked.push('six_roles', 'task', 'review', 'decision', 'disclosure_denial', 'provenance', 'repair_gate');
  await submit('document');
  assert(output.textContent.includes('SHA-256') && output.textContent.length > 250, 'Original document missing');
  checked.push('documents');

  if (synthetic) {
    assert(!document.getElementById('council-projects'), 'Private project visible in synthetic mode');
    const response = await fetch('./council', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({session: sessionStorage.getItem('laserstone-council-session'),
        action: 'open_project', data: {project: 'LS-RAMAN-01'}})
    });
    assert(response.status === 403, 'Private project endpoint not denied');
    checked.push('private_project_denied');
  } else {
    const opened = await run(command('open_project'));
    assert(opened.case.project_id === 'LS-RAMAN-01' && opened.memory.project_id === 'LS-RAMAN-01',
      'Registered project or memory missing');
    const saved = await run(command('save_project'));
    assert(saved.saved.startsWith('council-browser-'), 'Project save missing');
    const confirm = window.confirm;
    try {
      window.confirm = () => true;
      await run(command('reset'));
      document.getElementById('council-session-file').value = saved.saved;
      const restored = await run(command('resume'));
      assert(restored.task_id === task.task_id && restored.human_decision === 'REVISE',
        'Validated project session did not resume');
    } finally {
      window.confirm = confirm;
    }
    checked.push('project', 'memory', 'session_save', 'session_resume');
  }
  assert(document.documentElement.scrollWidth <= innerWidth, 'Council causes viewport overflow');
  return checked;
}

async function verifyIntelligence() {
  const panel = document.getElementById('council-intelligence');
  const status = panel.querySelector('#intelligence-status');
  const form = name => panel.querySelector('[data-intelligence-form="' + name + '"]');
  const history = panel.querySelector('#intelligence-history');
  const checked = [];
  const assert = (condition, message) => { if (!condition) throw new Error(message); };
  async function click(control, activate = () => control.click()) {
    const targetForm = control.form;
    let submitted = false;
    targetForm?.addEventListener('submit', () => { submitted = true; }, {once: true});
    await new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        watcher.disconnect();
        reject(new Error('Workspace did not respond at ' + control.textContent.trim() +
          ' · valid=' + targetForm?.checkValidity() + ' · submitted=' + submitted + ' · ' + status.textContent));
      }, 10000);
      const watcher = new MutationObserver(() => {
        if (!status.dataset.state) return;
        watcher.disconnect();
        clearTimeout(timeout);
        if (status.dataset.state === 'success') resolve();
        else reject(new Error(status.textContent));
      });
      watcher.observe(status, {attributes: true});
      activate();
    });
  }
  const send = name => click(form(name).querySelector('button'));
  document.querySelector('a[href="#council-intelligence"]').click();
  assert(panel.open && location.hash === '#council-intelligence', 'Intelligence workspace did not open');
  await click(panel.querySelector('[data-intelligence="read"]'));
  assert(panel.querySelector('#intelligence-providers').textContent.includes('Approval required'), 'Provider gate missing');
  form('note').elements.text.value = 'Synthetic persistent workspace note';
  await send('note');
  await send('ask');
  assert(history.textContent.includes('OWNER_NOTE') && history.textContent.includes('LOCAL_DETERMINISTIC'),
    'Note or verified local dialogue missing');
  checked.push('dialogue');
  form('request').elements.operation.value = 'optical_fixture';
  form('request').elements.purpose.value = 'Synthetic acceptance';
  await send('request');
  assert(form('run').elements.job.options.length === 0, 'Unapproved task can be run');
  form('approve').elements.rationale.value = 'Authorized synthetic optical fixture';
  await send('approve');
  assert(form('run').elements.job.options.length === 1, 'Approved job missing');
  await send('run');
  assert(history.textContent.includes('LOCAL_RUN_EVIDENCE') && history.textContent.includes('result_sha256')
    && panel.querySelector('#intelligence-jobs').textContent.includes('VERIFIED'), 'Verified evidence missing');
  assert(form('run').elements.job.options.length === 0, 'Used approval can be replayed');
  checked.push('approval', 'execution', 'verification', 'evidence');
  if (form('import')) {
    const input = form('import').elements.file;
    const data = new DataTransfer();
    data.items.add(new File([JSON.stringify({schema: 1, items: [{role: 'user', text: 'Synthetic prior dialogue'}]})],
      'context.json', {type: 'application/json'}));
    input.files = data.files;
    form('import').elements.consent.checked = true;
    await send('import');
    assert(history.textContent.includes('OWNER_SELECTED_UNVERIFIED'), 'Imported provenance missing');
    await click(panel.querySelector('[data-intelligence="decision"]'));
    assert(history.textContent.includes('COUNCIL_DECISION'), 'Decision did not link to workspace');
    checked.push('consented_context', 'linked_council_decision');
    const preview = form('provider_preview');
    preview.elements.request.value = JSON.stringify({
      method: 'item/fileChange/requestApproval', id: 1,
      params: {threadId: 'fixture-thread', turnId: 'fixture-turn', itemId: 'fixture-item'}
    });
    preview.elements.consent.checked = true;
    await send('provider_preview');
    const outcome = JSON.parse(panel.querySelector('#intelligence-provider-preview').textContent);
    assert(outcome.forwarded === false && outcome.external_provider_connected === false,
      'Offline approval was presented as a live provider event');
    checked.push('offline_protocol_preview');
    const project = panel.querySelector('#intelligence-project');
    project.value = 'LS-RAMAN-01';
    await click(project, () => project.dispatchEvent(new Event('change', {bubbles: true})));
    form('request').elements.operation.value = 'raman_evidence';
    form('request').elements.purpose.value = 'Check the synthetic manuscript fixture';
    await send('request');
    form('approve').elements.rationale.value = 'Authorize fixture audit';
    await send('approve');
    await send('run');
    assert(history.textContent.includes('LOCAL_FIGURE_AND_SCORE_AUDIT') && history.textContent.includes('HOLD'),
      'Project audit or scientific gate missing');
    checked.push('raman_evidence_audit');
  } else {
    assert(panel.querySelector('#intelligence-project').options.length === 1, 'Private project options leaked');
    assert(!form('provider_preview'), 'Provider approval intake is exposed in phone mode');
    checked.push('private_controls_excluded');
  }
  return checked;
}
