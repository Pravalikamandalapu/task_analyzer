const analyzeBtn = document.getElementById('analyzeBtn');
const tasksInput = document.getElementById('tasksInput');
const results = document.getElementById('results');
const errorDiv = document.getElementById('error');
const strategySel = document.getElementById('strategy');

function renderResults(data) {
  results.innerHTML = '';
  if (!data.results || data.results.length === 0) {
    results.innerHTML = '<div>No tasks returned.</div>';
    return;
  }
  data.results.forEach(item => {
    const score = item.score;
    let cls = 'priority-low';
    if (score >= 120) cls = 'priority-high';
    else if (score >= 60) cls = 'priority-medium';

    const div = document.createElement('div');
    div.className = `task-card ${cls}`;
    div.innerHTML = `
      <div><span class="badge">Score: ${score}</span><strong>${item.title || item.id}</strong></div>
      <div class="task-meta">${item.raw.due_date ? 'Due: '+item.raw.due_date : ''} • Est: ${item.raw.estimated_hours||'n/a'}h • Importance: ${item.raw.importance||'n/a'}</div>
      <div style="margin-top:8px;font-size:0.95em;color:#333">${item.reasons.join(' • ')}</div>
    `;
    results.appendChild(div);
  });
  if (data.circular_ids && data.circular_ids.length) {
    const warn = document.createElement('div');
    warn.style.marginTop = '10px';
    warn.style.color = '#b91c1c';
    warn.innerText = 'Circular dependencies detected for IDs: ' + data.circular_ids.join(', ');
    results.appendChild(warn);
  }
}

analyzeBtn.addEventListener('click', async () => {
  errorDiv.innerText = '';
  results.innerHTML = 'Analyzing...';
  let raw = tasksInput.value.trim();
  let tasks;
  try {
    tasks = JSON.parse(raw);
    if (!Array.isArray(tasks)) throw new Error('Root JSON must be an array of tasks.');
  } catch (e) {
    errorDiv.innerText = 'Invalid JSON: ' + e.message;
    results.innerHTML = '';
    return;
  }

  const payload = { tasks, strategy: strategySel.value };
  try {
    // <-- updated to point at your Django backend
    const resp = await fetch('http://127.0.0.1:8000/api/tasks/analyze/', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify(payload)
    });
    if (!resp.ok) {
      const text = await resp.text();
      throw new Error('Server error: ' + text);
    }
    const data = await resp.json();
    renderResults(data);
  } catch (err) {
    errorDiv.innerText = err.message;
    results.innerHTML = '';
  }
});
