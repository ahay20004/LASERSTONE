(() => {
  const panel = document.getElementById('local-council');
  if (!panel) return;
  const output = document.getElementById('council-output');
  const state = document.getElementById('council-state');
  const roles = [...panel.querySelectorAll('[data-role]')];
  const review = panel.querySelector('[data-action="review"]');
  const project = panel.querySelector('#council-project');
  const sessionFiles = panel.querySelector('#council-session-file');
  const receipts = panel.querySelector('#council-memory-receipt');
  const storageKey = 'laserstone-council-session';
  let session;
  let record;
  let pending = false;
  let connecting;
  try { session = sessionStorage.getItem(storageKey); } catch {}

  function renderRecord(next) {
    record = next;
    state.textContent = next
      ? next.task_id + ' · ' + next.review_status + ' · ' + next.human_decision
      : 'جلسة بلا مهمة / No active task';
    const previous = review.elements.reviewer.value;
    const assigned = next ? [...next.specialties, ...next.guest_advisers] : [];
    review.elements.reviewer.replaceChildren(...assigned.map(role => new Option(role, role)));
    if (assigned.includes(previous)) review.elements.reviewer.value = previous;
  }

  async function send(action, data) {
    const response = await fetch('./council', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({session: session || null, action, data})
    });
    if (response.status === 403) {
      throw Object.assign(new Error('رفضت الحوكمة الطلب / Request denied by governance.'), {status: 403});
    }
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || 'تعذر إتمام الطلب / Request failed.');
    return payload;
  }

  function connect() {
    connecting ??= send('connect', {}).then(payload => {
      session = payload.session;
      try { sessionStorage.setItem(storageKey, session); } catch {}
      renderRecord(payload.record);
    }).finally(() => { connecting = null; });
    return connecting;
  }

  function setFiles(files) {
    sessionFiles.replaceChildren(...files.map(name => new Option(name, name)));
  }

  async function perform(action, prepare) {
    if (pending) return;
    pending = true;
    output.removeAttribute('data-state');
    output.textContent = 'جارٍ العمل… / Working…';
    try {
      await connect();
      const data = await prepare();
      const payload = await send(action, data);
      renderRecord(payload.record);
      if (action === 'open_project') {
        setFiles(payload.result.sessions);
        receipts.replaceChildren(...payload.result.memory.receipts.map(item =>
          new Option(item.kind + ' · ' + item.reference, item.reference)));
        document.getElementById('council-projects').open = true;
      }
      if (action === 'save_project') {
        sessionFiles.add(new Option(payload.result.saved, payload.result.saved, true, true));
      }
      output.textContent = action === 'document'
        ? payload.result.path + '\nSHA-256 ' + payload.result.sha256 + '\n\n' + payload.result.text
        : JSON.stringify(payload.result ?? payload.record ?? {status: 'READY'}, null, 2);
      output.dataset.state = 'success';
    } catch (error) {
      output.textContent = error.message;
      output.dataset.state = 'error';
    } finally {
      pending = false;
    }
  }

  function reviewData() {
    const data = Object.fromEntries(new FormData(review));
    data.evidence = data.evidence.split(/\r?\n|;/).map(value => value.trim()).filter(Boolean);
    return data;
  }

  function confirmReplacement() {
    return !record || window.confirm('استبدال الجلسة المفتوحة؟ احفظها أولًا عند الحاجة. / Replace the open session? Save it first if needed.');
  }

  for (const button of roles) {
    button.addEventListener('click', () => {
      const role = button.dataset.role;
      if (record?.specialties.includes(role)) {
        review.elements.reviewer.value = role;
        document.getElementById('council-review').open = true;
      } else {
        button.setAttribute('aria-pressed', String(button.getAttribute('aria-pressed') !== 'true'));
        document.getElementById('council-task').open = true;
      }
    });
  }
  for (const form of panel.querySelectorAll('form[data-action]')) {
    form.addEventListener('submit', event => {
      event.preventDefault();
      const action = form.dataset.action;
      if (action === 'restore' && !confirmReplacement()) return;
      perform(action, async () => {
        const data = Object.fromEntries(new FormData(form));
        if (action === 'convene') {
          data.specialties = roles.filter(button => button.getAttribute('aria-pressed') === 'true')
            .map(button => button.dataset.role);
        }
        if (action === 'review') return reviewData();
        if (action === 'receipt') {
          return {receipt: {...reviewData(), task_id: record?.task_id, run_id: data.run}};
        }
        if (action === 'repair') return {repair: JSON.parse(data.repair)};
        if (action === 'restore') {
          if (data.file.size > 1048576) throw new Error('ملف الجلسة يتجاوز الحد / Session is too large.');
          return {record: JSON.parse(await data.file.text())};
        }
        return data;
      });
    });
  }
  for (const button of panel.querySelectorAll('[data-command]')) {
    button.addEventListener('click', () => {
      const action = button.dataset.command;
      if (action === 'export') {
        if (!record) {
          output.textContent = 'سجّل مهمة أولًا / Convene a task first.';
          return;
        }
        const href = URL.createObjectURL(new Blob([JSON.stringify(record, null, 2)], {type: 'application/json'}));
        const link = document.createElement('a');
        link.href = href;
        link.download = 'laserstone-council-session.json';
        link.click();
        setTimeout(() => URL.revokeObjectURL(href), 1000);
        return;
      }
      if (action === 'attach') {
        if (receipts.value) {
          const field = review.elements.evidence;
          field.value = [...new Set([field.value.trim(), receipts.value].filter(Boolean))].join('\n');
          document.getElementById('council-review').open = true;
        }
        return;
      }
      if ((action === 'reset' || action === 'resume') && !confirmReplacement()) return;
      const data = action === 'reset' ? {} : {project: project.value};
      if (action === 'resume') data.file = sessionFiles.value;
      perform(action, () => data);
    });
  }
  project?.addEventListener('change', () => { setFiles([]); receipts.replaceChildren(); });
  for (const link of document.querySelectorAll('a[href="#council-projects"]')) {
    link.addEventListener('click', () => { document.getElementById('council-projects').open = true; });
  }
  if (panel.dataset.synthetic === 'true') {
    state.textContent = 'وضع القبول الاصطناعي / Synthetic acceptance mode';
  }
  if (session) connect().catch(() => { session = null; });

  const research = panel.querySelector('#owner-research');
  if (research) {
    const researchActions = research.querySelector('#research-actions');
    const selection = research.querySelector('#research-project');
    const status = research.querySelector('#research-status');
    const result = research.querySelector('#research-result');
    let remembered;
    try { remembered = sessionStorage.getItem('laserstone-research-project'); } catch {}

    async function refreshProjects(id) {
      const {result: listing} = await send('research_list', {});
      selection.replaceChildren(...listing.projects.map(p => new Option(p.title, p.id)));
      if (listing.projects.some(p => p.id === id)) selection.value = id;
    }

    function showSensory(memory) {
      if (!memory && !research.querySelector('#research-ssi-jobs').childElementCount) return;
      const jobs = Object.entries(memory?.jobs || {});
      const panel = research.querySelector('#research-ssi-jobs');
      panel.replaceChildren(...jobs.map(([name, job]) => {
        const line = document.createElement('li');
        line.textContent = name + ' ? ' + job.status + ' ? ' + job.reason;
        return line;
      }));
      for (const select of research.querySelectorAll('[data-ssi-jobs]')) {
        const statuses = select.dataset.ssiJobs === 'retry' ? ['FAILED', 'INTERRUPTED'] :
          ['PROPOSED', 'AUTHORIZED', 'RUNNING'];
        select.replaceChildren(...jobs.filter(([,job]) => statuses.includes(job.status))
          .map(([name]) => new Option(name, name)));
      }
      research.querySelector('#research-ssi-events').textContent = (memory?.events || [])
        .slice(-18).map(event => event.sequence + ' ? ' + event.origin + ' ? ' +
          event.kind + (event.task ? ' ? ' + event.task : '')).join('\\n');
    }

    function showForesight(memory) {
      const items = Object.values(memory?.signals || {}).sort((a,b) => a.kind.localeCompare(b.kind));
      const list = research.querySelector('#research-sfi-signals');
      list.replaceChildren(...items.map(signal => {
        const item = document.createElement('li');
        const summary = document.createElement('strong');
        summary.textContent = signal.title + ' ? ' + signal.status + ' ? ' + signal.review_status;
        item.append(summary);
        const reason = document.createElement('p');
        reason.textContent = signal.reason + ' ' + signal.action;
        item.append(reason);
        const limits = document.createElement('small');
        limits.textContent = signal.applicability + ' ? ' + signal.uncertainty +
          ' ? Review by ' + signal.review_due;
        item.append(limits);
        for (const conflict of signal.counterevidence) {
          const detail = document.createElement('p');
          detail.textContent = conflict.observation + ' ' + conflict.resolution;
          item.append(detail);
        }
        return item;
      }));
      const select = research.querySelector('#research-sfi-review-signal');
      select.replaceChildren(...items.filter(signal =>
        ['ISSUED', 'ABSTAINED'].includes(signal.status)).map(s => new Option(s.title,s.signal_id)));
      research.querySelector('#research-sfi-metrics').textContent = memory ?
        JSON.stringify({baseline:memory.baseline,current:memory.current_metrics},null,2) : '';
    }

    function showDiscovery(discovery) {
      const status = research.querySelector('#research-sdp-status');
      const trace = research.querySelector('#research-sdp-trace');
      const metrics = research.querySelector('#research-sdp-metrics');
      status.textContent = discovery ?
        '????? ??????? ???????? / Local master for owner review: ' +
          discovery.deliverable.master_path : '';
      trace.replaceChildren(...(discovery?.traceability_nodes || []).map(row => {
        const item = document.createElement('li');
        item.textContent = row.id + ' ? ' + row.kind + ' ? ' + row.statement +
          (row.links.length ? ' (' + row.links.join(', ') + ')' : '');
        return item;
      }));
      metrics.textContent = discovery ? JSON.stringify(discovery.metrics,null,2) : '';
    }

    async function researchAction(action, values = {}) {
      if (pending) return;
      pending = true;
      delete status.dataset.state;
      status.textContent = '???? ????? / Working';
      try {
        await connect();
        const payload = await send('research_' + action, {...values, project: selection.value});
        if (action === 'lock') {
          researchActions.hidden = true;
          if (authStatus) {
            clearManagedDialogue();
            showAuth('locked', 'تم قفل سجل المالك / Owner dialogue locked.');
          }
          selection.replaceChildren();
          result.textContent = '';
          showSensory(null);
          showForesight(null);
          showDiscovery(null);
        } else if (action === 'auth') {
          await refreshProjects(remembered);
          researchActions.hidden = false;
        } else if (action === 'create') {
          await refreshProjects(payload.result.id);
        }
        if (payload.result.id) {
          showSensory(payload.result.ssi);
          showForesight(payload.result.sfi);
          showDiscovery(payload.result.sdp);
          remembered = payload.result.id;
          try { sessionStorage.setItem('laserstone-research-project', remembered); } catch {}
        }
        if (action !== 'lock') result.textContent = JSON.stringify(payload.result, null, 2);
        status.textContent = '?? / Saved or verified';
        status.dataset.state = 'success';
      } catch (error) {
        status.textContent = error.message;
        status.dataset.state = 'error';
        if (action === 'auth') {
          researchActions.hidden = true;
          selection.replaceChildren();
          result.textContent = '';
          showSensory(null);
          showForesight(null);
          showDiscovery(null);
        }
      } finally {
        pending = false;
      }
    }

    selection.addEventListener('change', () => { result.textContent = ''; showSensory(null); showForesight(null); showDiscovery(null); });
    for (const form of research.querySelectorAll('form[data-research]')) {
      form.addEventListener('submit', event => {
        event.preventDefault();
        const values = Object.fromEntries(new FormData(form));
        if ('consent' in values) values.consent = form.elements.consent.checked;
        if (form.dataset.research === 'auth') form.elements.token.value = '';
        researchAction(form.dataset.research, values);
      });
    }
    for (const button of research.querySelectorAll('[data-research-command]')) {
      button.addEventListener('click', () => researchAction(button.dataset.researchCommand));
    }
  }

  const intelligence = document.getElementById('council-intelligence');
  if (!intelligence) return;
  if (location.hash === '#council-intelligence') intelligence.open = true;
  const intelligenceProject = intelligence.querySelector('#intelligence-project');
  const intelligenceHistory = intelligence.querySelector('#intelligence-history');
  const intelligenceAnswer = intelligence.querySelector('#intelligence-answer');
  const intelligenceStatus = intelligence.querySelector('#intelligence-status');
  const authStatus = intelligence.querySelector('#intelligence-auth-status');
  const approval = intelligence.querySelector('[data-intelligence-form="approve"] select[name="job"]');
  const runner = intelligence.querySelector('[data-intelligence-form="run"] select[name="job"]');
  const cancellation = intelligence.querySelector('[data-intelligence-form="cancel"] select[name="job"]');
  const operations = intelligence.querySelector('[data-intelligence-form="request"] select[name="operation"]');
  const providerPreview = intelligence.querySelector('#intelligence-provider-preview');

  function showAnswer(answer) {
    intelligenceAnswer.hidden = !answer;
    intelligenceAnswer.textContent = answer ? JSON.stringify(answer, null, 2) : '';
  }

  function showWorkspace(record) {
    intelligenceHistory.textContent = record.events.map(event =>
      '[' + event.time + '] ' + event.kind + '\n' + JSON.stringify(event.data, null, 2)).join('\n\n');
    showAnswer(record.events.findLast(event => event.kind === 'COUNCIL_ANSWER')?.data.answer);
    const jobs = Object.entries(record.jobs);
    const jobOption = ([id, job]) => new Option(job.operation + ' · ' + job.purpose, id);
    intelligence.querySelector('#intelligence-jobs').replaceChildren(...jobs.map(([, job]) => {
      const item = document.createElement('li');
      item.textContent = job.operation + ' · ' + job.status + ' · ' + job.purpose;
      return item;
    }));
    approval.replaceChildren(...jobs.filter(([, job]) => job.status === 'AWAITING_APPROVAL').map(jobOption));
    runner.replaceChildren(...jobs.filter(([, job]) => job.status === 'APPROVED').map(jobOption));
    cancellation.replaceChildren(...jobs.filter(([, job]) => ['AWAITING_APPROVAL', 'APPROVED'].includes(job.status)).map(jobOption));
    intelligence.querySelector('#intelligence-providers').textContent =
      'External provider: ' + record.provider_status + ' · Local executor: ' + record.execution_adapter
      + ' · Provider streaming: ' + (record.streaming_available ? 'available' : 'unavailable')
      + ' · Gate: ' + record.provider_policy.gate + ' · USD 0.00';
    const build = intelligence.querySelector('#intelligence-build');
    build.textContent = record.build_sha256 ? 'Build SHA-256 ' + record.build_sha256 : '';
    build.dataset.sha256 = record.build_sha256 || '';
  }

  function showAuth(state, message) {
    authStatus.dataset.state = state;
    authStatus.textContent = message;
  }

  function clearManagedDialogue() {
    if (intelligenceProject.selectedOptions[0]?.hasAttribute('data-managed')) {
      intelligenceHistory.textContent = '';
      showAnswer(null);
      intelligence.querySelector('#intelligence-jobs').replaceChildren();
      for (const select of [approval, runner, cancellation]) select.replaceChildren();
    }
    for (const option of intelligenceProject.querySelectorAll('[data-managed]')) option.remove();
  }

  async function updateWorkspace(action, prepare = () => ({}), control) {
    if (control) control.after(intelligenceStatus);
    if (pending) {
      intelligenceStatus.textContent = 'انتظر انتهاء الطلب الجاري / Wait for the current request.';
      return;
    }
    pending = true;
    const project = intelligenceProject.value;
    intelligenceProject.disabled = true;
    intelligenceStatus.removeAttribute('data-state');
    intelligenceStatus.textContent = 'جارٍ العمل… / Working…';
    const authentication = action === 'auth';
    let authenticated = false;
    try {
      await connect();
      let issueUnavailable = false;
      if (action !== 'read') {
        const result = await send('intelligence_' + action, {...await prepare(), project});
        if (action === 'ask') {
          showAnswer(result.result.answer);
          intelligenceAnswer.scrollIntoView({block: 'nearest'});
        }
        if (action === 'provider_preview') providerPreview.textContent = JSON.stringify(result.result);
        if (action === 'issue') issueUnavailable = result.result.status !== 'VERIFIED';
        if (authentication) {
          authenticated = true;
          showAuth('success', 'تم فتح سجل المالك / Owner dialogue unlocked.');
          for (const option of intelligenceProject.querySelectorAll('[data-managed]')) option.remove();
          for (const managed of result.result.projects) {
            const option = new Option(managed.title, managed.id);
            option.dataset.managed = '';
            intelligenceProject.append(option);
          }
        }
      }
      const response = await send('intelligence_read', {project});
      if (project === intelligenceProject.value) showWorkspace(response.result);
      if (issueUnavailable) throw new Error('تعذرت قراءة GitHub. راجع الحالة المحفوظة. / GitHub read unavailable. See the recorded status.');
      const completed = {
        ask: 'تم حفظ الإجابة في السجل / Answer saved to history.',
        note: 'تم تسجيل الرسالة / Message recorded.',
        request: 'تم تسجيل طلب الموافقة / Approval requested.',
        chat_task: 'تم تسجيل التكليف وطلب الموافقة / Task recorded and approval requested.',
        approve: 'تم تسجيل القرار / Decision recorded.',
        run: 'تم التنفيذ وحفظ الدليل / Operation completed and evidence saved.',
        cancel: 'تم إلغاء العملية / Operation cancelled.',
      };
      intelligenceStatus.textContent = authentication ? authStatus.textContent
        : completed[action] || 'تم تحديث السجل / History updated';
      intelligenceStatus.dataset.state = 'success';
    } catch (error) {
      if (action === 'run') {
        try {
          const response = await send('intelligence_read', {project});
          showWorkspace(response.result);
        } catch {}
      }
      if (authentication) {
        if (authenticated) {
          showAuth('success', 'تم فتح سجل المالك، وتعذّر تحميل السجل / Owner dialogue unlocked. History could not load.');
        } else if (error.status === 403) {
          clearManagedDialogue();
          showAuth('error', 'لم يُقبل رمز المالك. تحقق من الرمز وعنوان جلسة المالك / Owner token rejected. Check the token and owner service URL.');
        } else {
          showAuth('error', 'تعذّر التحقق من الدخول. أعد المحاولة / Could not verify sign-in. Try again.');
        }
      }
      if (!authentication && error.status === 403 && intelligenceProject.selectedOptions[0]?.hasAttribute('data-managed')) {
        clearManagedDialogue();
        showAuth('locked', 'أعد فتح سجل المالك لاستئناف المشروع / Unlock owner dialogue to resume the project.');
      }
      intelligenceStatus.textContent = authentication ? authStatus.textContent : error.message;
      intelligenceStatus.dataset.state = 'error';
    } finally {
      intelligenceProject.disabled = false;
      pending = false;
    }
  }

  for (const form of intelligence.querySelectorAll('[data-intelligence-form]')) {
    form.addEventListener('invalid', () => {
      form.after(intelligenceStatus);
      intelligenceStatus.dataset.state = 'error';
      intelligenceStatus.textContent = 'أكمل الحقول المطلوبة أو اختر مهمة متاحة / Complete the required fields or select an available task.';
    }, true);
    form.addEventListener('submit', event => {
      event.preventDefault();
      const action = event.submitter?.value === 'chat_task' ? 'chat_task' : form.dataset.intelligenceForm;
      if (action === 'auth') {
        const field = form.elements.token;
        const token = field.value;
        if (pending) {
          showAuth('working', 'انتظر انتهاء الطلب الجاري / Wait for the current request.');
        } else if (token.length < 32 || token.length > 256) {
          showAuth('error', token ? 'يجب أن يحتوي الرمز على 32–256 حرفًا / Enter a token of 32–256 characters.'
                                  : 'أدخل رمز المالك / Enter the owner token.');
          field.focus();
        } else {
          field.value = '';
          showAuth('working', 'جارٍ التحقق من رمز المالك… / Checking owner token…');
          updateWorkspace(action, () => ({token}), form);
        }
        return;
      }
      updateWorkspace(action, async () => {
        const data = Object.fromEntries(new FormData(form));
        if (action === 'issue') return {consent: form.elements.consent.checked};
        if (action === 'import') {
          if (data.file.size > 512 * 1024) throw new Error('السياق كبير جدًا / Context is too large.');
          return {context: JSON.parse(await data.file.text()), consent: form.elements.consent.checked};
        }
        if (action === 'provider_preview') {
          providerPreview.textContent = '';
          return {request: JSON.parse(data.request), consent: form.elements.consent.checked};
        }
        return data;
      }, form);
    });
  }
  for (const button of intelligence.querySelectorAll('[data-intelligence]')) {
    button.addEventListener('click', () => updateWorkspace(button.dataset.intelligence, undefined, button));
  }
  for (const link of document.querySelectorAll('a[href="#council-intelligence"]')) {
    link.addEventListener('click', () => { intelligence.open = true; });
  }
  intelligenceProject.addEventListener('change', () => {
    if (providerPreview) providerPreview.textContent = '';
    for (const option of operations.querySelectorAll('[data-project]')) {
      option.disabled = option.dataset.project !== intelligenceProject.value;
    }
    if (operations.selectedOptions[0]?.disabled) operations.selectedIndex = 0;
    intelligenceHistory.textContent = '';
    showAnswer(null);
    intelligence.querySelector('#intelligence-jobs').replaceChildren();
    approval.replaceChildren();
    runner.replaceChildren();
    cancellation.replaceChildren();
    updateWorkspace('read');
  });
})();
