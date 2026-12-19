
(() => {
  'use strict';

  if (window.__FROSTGRID_APP_INITIALIZED__) return;
  window.__FROSTGRID_APP_INITIALIZED__ = true;

  const API_BASE = (window.FROSTGRID_API_BASE || '').replace(/\/+$/, '');
  const DEMO_MODE = !API_BASE;
  const $ = (selector, root = document) => root.querySelector(selector);

  const pageContent = $('#page-content');
  const modal = $('#modal');
  const requestForm = $('#request-form');

  if (!pageContent) return;

  const overviewMarkup = pageContent.innerHTML;

  const state = {
    page: 'overview',
    inventory: [
      { resource_type: 'blankets', total_quantity: 500, reserved_quantity: 140, available_quantity: 360 },
      { resource_type: 'food_kits', total_quantity: 850, reserved_quantity: 306, available_quantity: 544 },
      { resource_type: 'water_cases', total_quantity: 1200, reserved_quantity: 204, available_quantity: 996 },
      { resource_type: 'medical_kits', total_quantity: 160, reserved_quantity: 70, available_quantity: 90 },
      { resource_type: 'hygiene_kits', total_quantity: 420, reserved_quantity: 110, available_quantity: 310 }
    ],
    requests: [
      { request_id: 'REQ-1048', centre_id: 'PUNE-01', centre_name: 'North Ridge Centre', resource_type: 'blankets', requested_quantity: 80, allocated_quantity: 80, status: 'fulfilled', priority: 'standard', created_at: new Date().toISOString() },
      { request_id: 'REQ-1047', centre_id: 'PUNE-02', centre_name: 'Valley Community Hub', resource_type: 'food_kits', requested_quantity: 120, allocated_quantity: 0, status: 'pending', priority: 'urgent', created_at: new Date().toISOString() },
      { request_id: 'REQ-1046', centre_id: 'PUNE-03', centre_name: 'East Point Shelter', resource_type: 'water_cases', requested_quantity: 100, allocated_quantity: 60, status: 'partially_fulfilled', priority: 'standard', created_at: new Date().toISOString() }
    ],
    centres: [
      { centre_id: 'PUNE-01', name: 'North Ridge Centre', location: 'North Zone', status: 'active' },
      { centre_id: 'PUNE-02', name: 'Valley Community Hub', location: 'West Zone', status: 'active' },
      { centre_id: 'PUNE-03', name: 'East Point Shelter', location: 'East Zone', status: 'active' }
    ],
    activity: [
      { title: 'Inventory initialized', description: 'Central inventory initialized.', time: new Date().toISOString() },
      { title: 'Request fulfilled', description: 'REQ-1048 received its allocation.', time: new Date().toISOString() }
    ]
  };

  const escapeHTML = value =>
    String(value ?? '').replace(/[&<>"']/g, character => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;'
    })[character]);

  const formatText = value =>
    String(value ?? '').replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

  const number = value => Number(value || 0).toLocaleString('en-IN');

  const formatDate = value => {
    if (!value) return '—';
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? '—' : date.toLocaleString('en-IN');
  };

  function toast(message) {
    const element = $('#toast');

    if (!element) {
      console.info(message);
      return;
    }

    element.textContent = message;
    element.classList.add('show');

    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => element.classList.remove('show'), 3000);
  }

  function showModal() {
    if (!modal) {
      toast('Request modal is unavailable.');
      return;
    }

    modal.classList.add('open');
    modal.setAttribute('aria-hidden', 'false');
  }

  function hideModal() {
    if (!modal) return;

    modal.classList.remove('open');
    modal.setAttribute('aria-hidden', 'true');
  }

  function summary() {
    return state.inventory.reduce((result, item) => {
      result.total += Number(item.total_quantity || 0);
      result.reserved += Number(item.reserved_quantity || 0);
      result.available += Number(item.available_quantity || 0);
      return result;
    }, { total: 0, reserved: 0, available: 0 });
  }

  function heading(title, description) {
    return `
      <div class="page-heading">
        <div>
          <div class="eyebrow"><span class="eyebrow-line"></span> FROSTGRID OPERATIONS</div>
          <h1>${escapeHTML(title)}</h1>
          <p class="subtitle">${escapeHTML(description)}</p>
        </div>
      </div>`;
  }

  function card(title, value, description) {
    return `
      <div class="fg-card">
        <h3>${escapeHTML(title)}</h3>
        <div class="fg-number">${escapeHTML(value)}</div>
        <p class="fg-muted">${escapeHTML(description)}</p>
      </div>`;
  }

  function table(headers, rows) {
    return `
      <div class="fg-table-wrap">
        <table class="fg-table">
          <thead><tr>${headers.map(h => `<th>${escapeHTML(h)}</th>`).join('')}</tr></thead>
          <tbody>
            ${rows.length ? rows.join('') : `<tr><td colspan="${headers.length}" class="fg-empty">No records available.</td></tr>`}
          </tbody>
        </table>
      </div>`;
  }

  function badge(status) {
    const value = String(status || '').toLowerCase();
    let cls = 'fg-neutral';

    if (value === 'fulfilled' || value === 'active') cls = 'fg-success';
    else if (value.includes('partial') || value === 'pending') cls = 'fg-warning';
    else if (value === 'rejected' || value === 'failed') cls = 'fg-danger';

    return `<span class="fg-badge ${cls}">${escapeHTML(formatText(status))}</span>`;
  }

  function updateOverview() {
    const totals = summary();

    if ($('#available-total')) $('#available-total').textContent = number(totals.available);
    if ($('#reserved-total')) $('#reserved-total').textContent = number(totals.reserved);

    if ($('#open-requests')) {
      $('#open-requests').textContent = number(
        state.requests.filter(r => !['fulfilled', 'rejected'].includes(r.status)).length
      );
    }

    const resourceList = $('#resource-list');

    if (resourceList) {
      const icons = {
        blankets: '▧',
        food_kits: '◇',
        water_cases: '◉',
        medical_kits: '✚',
        hygiene_kits: '✳'
      };

      const classes = {
        blankets: 'blanket',
        food_kits: 'food',
        water_cases: 'water',
        medical_kits: 'medical',
        hygiene_kits: 'hygiene'
      };

      resourceList.innerHTML = state.inventory.map(item => {
        const percentage = item.total_quantity
          ? Math.round(item.available_quantity / item.total_quantity * 100)
          : 0;

        return `
          <div class="resource-row">
            <div class="resource-symbol ${classes[item.resource_type] || 'cyan'}">${icons[item.resource_type] || '▤'}</div>
            <div class="resource-info">
              <b>${escapeHTML(formatText(item.resource_type))}</b>
              <small>${number(item.reserved_quantity)} reserved</small>
            </div>
            <div class="resource-bar">
              <div><span style="width:${Math.max(0, Math.min(100, percentage))}%"></span></div>
              <small>${percentage}% available</small>
            </div>
            <div class="resource-qty">
              <b>${number(item.available_quantity)}</b>
              <small>available</small>
            </div>
          </div>`;
      }).join('');
    }

    const activityList = $('#activity-list');

    if (activityList) {
      activityList.innerHTML = state.activity.slice(0, 5).map(item => `
        <div class="timeline-item">
          <div class="timeline-icon purple">◷</div>
          <div>
            <b>${escapeHTML(item.title)}</b>
            <p>${escapeHTML(item.description)}</p>
            <small>${escapeHTML(formatDate(item.time))}</small>
          </div>
        </div>`).join('');
    }

    const requestTable = $('#request-table');

    if (requestTable) {
      requestTable.innerHTML = state.requests.slice(0, 5).map(request => `
        <tr>
          <td><b class="req-id">${escapeHTML(request.request_id)}</b><small>${escapeHTML(formatDate(request.created_at))}</small></td>
          <td>${escapeHTML(request.centre_name || request.centre_id)}</td>
          <td>${escapeHTML(formatText(request.resource_type))}</td>
          <td>${number(request.requested_quantity)} units</td>
          <td>${number(request.allocated_quantity)} units</td>
          <td><span class="status ${request.status === 'fulfilled' ? 'complete' : request.status === 'partially_fulfilled' ? 'partial' : 'pending'}">● ${escapeHTML(formatText(request.status))}</span></td>
          <td>···</td>
        </tr>`).join('');
    }
  }

  function renderOverview() {
    pageContent.innerHTML = overviewMarkup;
    updateOverview();
  }

  function renderInventory() {
    const totals = summary();

    pageContent.innerHTML = `
      ${heading('Inventory', 'Monitor available and reserved relief resources.')}
      <div class="fg-grid">
        ${card('Total Resources', number(totals.total), 'Across all resource categories')}
        ${card('Available Resources', number(totals.available), 'Ready for allocation')}
        ${card('Reserved Resources', number(totals.reserved), 'Already allocated')}
        ${card('Resource Categories', state.inventory.length, 'Tracked categories')}
      </div>
      <div class="fg-section">
        <h3>Resource Inventory</h3>
        ${table(['Resource', 'Total Quantity', 'Reserved', 'Available'], state.inventory.map(item => `
          <tr>
            <td><b>${escapeHTML(formatText(item.resource_type))}</b></td>
            <td>${number(item.total_quantity)}</td>
            <td>${number(item.reserved_quantity)}</td>
            <td><b>${number(item.available_quantity)}</b></td>
          </tr>`))}
      </div>`;
  }

  function renderRequests(filteredRequests = state.requests) {
    pageContent.innerHTML = `
      ${heading('Allocation Requests', 'Review and track resource requests from relief centres.')}
      <div class="fg-grid">
        ${card('Total Requests', state.requests.length, 'All recorded requests')}
        ${card('Fulfilled', state.requests.filter(r => r.status === 'fulfilled').length, 'Completely allocated')}
        ${card('Partially Fulfilled', state.requests.filter(r => r.status === 'partially_fulfilled').length, 'Partially allocated')}
      </div>
      <div class="fg-section">
        <h3>Request Records</h3>
        <input class="fg-search" id="request-search" placeholder="Search requests..." type="search">
        <div id="request-table-container">
          ${table(['Request ID', 'Centre', 'Resource', 'Requested', 'Allocated', 'Status', 'Priority'], filteredRequests.map(request => `
            <tr>
              <td>${escapeHTML(request.request_id)}</td>
              <td>${escapeHTML(request.centre_name || request.centre_id)}</td>
              <td>${escapeHTML(formatText(request.resource_type))}</td>
              <td>${number(request.requested_quantity)}</td>
              <td>${number(request.allocated_quantity)}</td>
              <td>${badge(request.status)}</td>
              <td>${escapeHTML(formatText(request.priority || 'standard'))}</td>
            </tr>`))}
        </div>
      </div>`;
  }

  function renderActivity() {
    pageContent.innerHTML = `
      ${heading('Activity', 'Review recent inventory and allocation activity.')}
      <div class="fg-section fg-timeline">
        ${state.activity.length ? state.activity.map(item => `
          <div class="fg-timeline-item">
            <b>${escapeHTML(item.title)}</b>
            <p class="fg-muted">${escapeHTML(item.description)}</p>
            <small class="fg-muted">${escapeHTML(formatDate(item.time))}</small>
          </div>`).join('') : '<div class="fg-empty">No activity recorded.</div>'}
      </div>`;
  }

  function renderCentres() {
    pageContent.innerHTML = `
      ${heading('Relief Centres', 'View registered relief centres.')}
      <div class="fg-grid">
        ${card('Registered Centres', state.centres.length, 'Centres in the system')}
        ${card('Active Centres', state.centres.filter(c => c.status === 'active').length, 'Currently active')}
      </div>
      <div class="fg-section">
        <h3>Centre Directory</h3>
        ${table(['Centre ID', 'Centre Name', 'Location', 'Status'], state.centres.map(centre => `
          <tr>
            <td>${escapeHTML(centre.centre_id)}</td>
            <td>${escapeHTML(centre.name)}</td>
            <td>${escapeHTML(centre.location)}</td>
            <td>${badge(centre.status)}</td>
          </tr>`))}
      </div>`;
  }

  function renderReports() {
    const totals = summary();

    pageContent.innerHTML = `
      ${heading('Reports', 'Summary of inventory and allocation performance.')}
      <div class="fg-grid">
        ${card('Total Inventory', number(totals.total), 'Total resource quantity')}
        ${card('Available Inventory', number(totals.available), 'Resources available')}
        ${card('Reserved Inventory', number(totals.reserved), 'Resources allocated')}
        ${card('Total Requests', state.requests.length, 'Recorded requests')}
      </div>
      <div class="fg-section">
        <h3>Resource Distribution</h3>
        ${table(['Resource', 'Total', 'Reserved', 'Available'], state.inventory.map(item => `
          <tr>
            <td>${escapeHTML(formatText(item.resource_type))}</td>
            <td>${number(item.total_quantity)}</td>
            <td>${number(item.reserved_quantity)}</td>
            <td>${number(item.available_quantity)}</td>
          </tr>`))}
      </div>`;
  }

  const renderers = {
    overview: renderOverview,
    inventory: renderInventory,
    requests: renderRequests,
    activity: renderActivity,
    centres: renderCentres,
    reports: renderReports
  };

  function updateNavigation(page) {
    document.querySelectorAll('.nav-item[data-page]').forEach(item => {
      item.classList.toggle('active', item.dataset.page === page);
    });

    if ($('#crumb')) $('#crumb').textContent = formatText(page);
  }

  async function apiRequest(path, options = {}) {
    const response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {})
      }
    });

    if (!response.ok) {
      const message = await response.text();
      throw new Error(message || `API request failed: ${response.status}`);
    }

    if (response.status === 204) return {};

    return response.json();
  }

  function extractArray(payload, ...keys) {
    if (Array.isArray(payload)) return payload;

    for (const key of keys) {
      if (Array.isArray(payload?.[key])) return payload[key];
    }

    return [];
  }

  async function loadPageData(page) {
    if (DEMO_MODE) return;

    let payload;

    switch (page) {
      case 'overview':
        payload = await apiRequest('/dashboard');
        state.inventory = extractArray(payload, 'inventory', 'items');
        state.requests = extractArray(payload, 'recent_requests', 'requests');
        state.activity = extractArray(payload, 'activity', 'events');
        break;

      case 'inventory':
        payload = await apiRequest('/inventory');
        state.inventory = extractArray(payload, 'inventory', 'items');
        break;

      case 'requests':
        payload = await apiRequest('/requests');
        state.requests = extractArray(payload, 'requests', 'items');
        break;

      case 'activity':
        payload = await apiRequest('/activity');
        state.activity = extractArray(payload, 'activity', 'events', 'items');
        break;

      case 'centres':
        payload = await apiRequest('/centres');
        state.centres = extractArray(payload, 'centres', 'items');
        break;

      case 'reports':
        payload = await apiRequest('/reports');
        if (Array.isArray(payload.inventory)) state.inventory = payload.inventory;
        if (Array.isArray(payload.requests)) state.requests = payload.requests;
        break;
    }
  }

  async function navigate(page, updateHash = true) {
    if (!renderers[page]) page = 'overview';

    state.page = page;
    updateNavigation(page);

    if (updateHash && location.hash !== `#${page}`) {
      history.pushState({ page }, '', `#${page}`);
    }

    renderers[page]();

    try {
      await loadPageData(page);

      if (state.page === page) {
        renderers[page]();
      }
    } catch (error) {
      console.error('FrostGrid API error:', error);

      const errorBox = document.createElement('div');
      errorBox.className = 'fg-error';
      errorBox.textContent = `Unable to load ${page} data: ${error.message}`;
      pageContent.prepend(errorBox);
    }
  }

  function addActivity(title, description) {
    state.activity.unshift({
      title,
      description,
      time: new Date().toISOString()
    });
  }

  function addDemoRequest(payload) {
    const item = state.inventory.find(i => i.resource_type === payload.resource_type);

    if (!item) throw new Error('Selected resource type was not found.');

    const available = Number(item.available_quantity || 0);
    const allocated = Math.min(payload.requested_quantity, available);

    item.available_quantity -= allocated;
    item.reserved_quantity += allocated;

    let status = 'pending';

    if (allocated === payload.requested_quantity) {
      status = 'fulfilled';
    } else if (allocated > 0) {
      status = 'partially_fulfilled';
    }

    const centre = state.centres.find(c => c.centre_id === payload.centre_id);

    const request = {
      request_id: `REQ-${1049 + state.requests.length}`,
      centre_id: payload.centre_id,
      centre_name: centre?.name || payload.centre_id,
      resource_type: payload.resource_type,
      requested_quantity: payload.requested_quantity,
      allocated_quantity: allocated,
      priority: payload.priority,
      status,
      created_at: new Date().toISOString()
    };

    state.requests.unshift(request);

    addActivity(
      'Allocation request submitted',
      `${request.request_id}: ${allocated} of ${payload.requested_quantity} ${formatText(payload.resource_type)} allocated.`
    );

    return request;
  }

  async function submitRequest(event) {
    event.preventDefault();

    const formData = new FormData(requestForm);

    const payload = {
      centre_id: String(formData.get('centre_id') || '').trim(),
      resource_type: String(formData.get('resource_type') || ''),
      requested_quantity: Number(formData.get('requested_quantity')),
      priority: String(formData.get('priority') || 'standard')
    };

    const note = $('#form-note');

    if (!payload.centre_id || !payload.resource_type ||
        !Number.isInteger(payload.requested_quantity) ||
        payload.requested_quantity < 1) {
      if (note) note.textContent = 'Enter a valid centre, resource and whole-number quantity greater than zero.';
      return;
    }

    const submitButton = $('button[type="submit"], input[type="submit"]', requestForm);

    if (submitButton) {
      submitButton.disabled = true;
      if (submitButton.tagName === 'BUTTON') submitButton.textContent = 'Submitting...';
    }

    try {
      let request;

      if (DEMO_MODE) {
        request = addDemoRequest(payload);
      } else {
        const response = await apiRequest('/requests', {
          method: 'POST',
          headers: {
            'Idempotency-Key': crypto.randomUUID()
          },
          body: JSON.stringify(payload)
        });

        request = response.request || response;
      }

      hideModal();
      requestForm.reset();

      if (note) note.textContent = 'Allocation is calculated against the shared central inventory.';

      toast(`${formatText(request.status)} · ${number(request.allocated_quantity)} units allocated`);

      await navigate(state.page, false);
    } catch (error) {
      console.error('Request submission failed:', error);
      if (note) note.textContent = error.message || 'Unable to submit request.';
    } finally {
      if (submitButton) {
        submitButton.disabled = false;
        if (submitButton.tagName === 'BUTTON') {
          submitButton.innerHTML = 'Submit request <span>→</span>';
        }
      }
    }
  }

  document.addEventListener('click', event => {
    const target = event.target;

    if (!(target instanceof Element)) return;

    const newRequest = target.closest('#new-request-btn');

    if (newRequest) {
      event.preventDefault();
      showModal();
      return;
    }

    const closeButton = target.closest('#close-modal, #cancel-modal');

    if (closeButton) {
      event.preventDefault();
      hideModal();
      return;
    }

    if (target === modal) {
      hideModal();
      return;
    }

    const nav = target.closest('.nav-item[data-page]');

    if (nav) {
      event.preventDefault();
      navigate(nav.dataset.page);
      return;
    }

    const goto = target.closest('[data-goto]');

    if (goto) {
      event.preventDefault();
      navigate(goto.dataset.goto);
      return;
    }

    const refresh = target.closest('#refresh-btn');

    if (refresh) {
      event.preventDefault();
      navigate(state.page, false);
      toast('Refreshing data...');
    }
  });

  document.addEventListener('submit', event => {
    if (event.target === requestForm) {
      submitRequest(event);
    }
  });

  document.addEventListener('input', event => {
    if (event.target.id !== 'request-search') return;

    const query = event.target.value.toLowerCase();

    const filtered = state.requests.filter(request =>
      [
        request.request_id,
        request.centre_id,
        request.centre_name,
        request.resource_type,
        request.status,
        request.priority
      ].some(value => String(value || '').toLowerCase().includes(query))
    );

    const container = $('#request-table-container');

    if (container) {
      container.innerHTML = table(
        ['Request ID', 'Centre', 'Resource', 'Requested', 'Allocated', 'Status', 'Priority'],
        filtered.map(request => `
          <tr>
            <td>${escapeHTML(request.request_id)}</td>
            <td>${escapeHTML(request.centre_name || request.centre_id)}</td>
            <td>${escapeHTML(formatText(request.resource_type))}</td>
            <td>${number(request.requested_quantity)}</td>
            <td>${number(request.allocated_quantity)}</td>
            <td>${badge(request.status)}</td>
            <td>${escapeHTML(formatText(request.priority || 'standard'))}</td>
          </tr>`)
      );
    }
  });

  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') hideModal();
  });

  window.addEventListener('hashchange', () => {
    const page = location.hash.slice(1) || 'overview';
    if (page !== state.page) navigate(page, false);
  });

  window.addEventListener('popstate', () => {
    navigate(location.hash.slice(1) || 'overview', false);
  });

  function initialize() {
    navigate(location.hash.slice(1) || 'overview', false);

    setInterval(() => {
      if (document.visibilityState === 'visible') {
        navigate(state.page, false);
      }
    }, 30000);
  }

  initialize();
})();
