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
