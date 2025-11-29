from datetime import datetime, date
from collections import defaultdict

# Configurable weights
WEIGHTS = {
    'urgency_overdue': 120,
    'urgency_soon': 60,     # due within 3 days
    'importance': 6,        # multiply importance by this
    'quick_task_bonus': 12, # tasks under 2 hours get bonus
    'dependency_blocker': 20, # tasks that block others
    'missing_field_penalty': -5
}

def parse_date(d):
    if isinstance(d, (date,)):
        return d
    try:
        return datetime.strptime(d, "%Y-%m-%d").date()
    except Exception:
        return None

def detect_circular_dependencies(tasks):
    graph = defaultdict(list)
    for t in tasks:
        tid = t.get('id')
        for dep in t.get('dependencies', []) or []:
            graph[tid].append(dep)

    visited = set()
    onstack = set()
    circular = set()

    def dfs(node):
        if node in onstack:
            circular.add(node)
            return
        if node in visited:
            return
        visited.add(node)
        onstack.add(node)
        for nei in graph.get(node, []):
            if nei is None:
                continue
            dfs(nei)
        onstack.remove(node)

    for node in graph:
        if node not in visited:
            dfs(node)
    # expand circular set to include connected nodes in cycles
    # Simple pass: ensure nodes that are in cycles are returned
    return circular

def calculate_task_score(task_data, today=None, weights=None, blockers_count=0):
    if weights is None:
        weights = WEIGHTS
    if today is None:
        today = date.today()

    score = 0
    reasons = []

    title = task_data.get('title') or "<untitled>"
    due_raw = task_data.get('due_date')
    due = parse_date(due_raw)
    if due is None:
        score += weights['missing_field_penalty']
        reasons.append("Missing/invalid due_date (treated as low urgency).")
    else:
        days_until = (due - today).days
        if days_until < 0:
            score += weights['urgency_overdue']
            reasons.append(f"Overdue by {-days_until} days (urgent).")
        elif days_until <= 3:
            score += weights['urgency_soon']
            reasons.append(f"Due in {days_until} day(s).")

    importance = task_data.get('importance')
    if isinstance(importance, int):
        score += importance * weights['importance']
        reasons.append(f"Importance {importance}.")
    else:
        score += 5 * weights['importance']
        reasons.append("Missing importance, assumed 5.")

    est = task_data.get('estimated_hours')
    if isinstance(est, int):
        if est <= 0:
            est = 1
        if est < 2:
            score += weights['quick_task_bonus']
            reasons.append(f"Quick task ({est}h).")
    else:
        reasons.append("Missing estimated_hours, assumed 2h.")

    if blockers_count > 0:
        bonus = blockers_count * weights['dependency_blocker']
        score += bonus
        reasons.append(f"Blocks {blockers_count} task(s).")

    return int(score), reasons

def analyze_tasks(tasks, strategy='smart_balance', today=None):
    if today is None:
        today = date.today()

    for i, t in enumerate(tasks):
        if 'id' not in t:
            t['id'] = f"tmp-{i}"

    dependent_counts = {t['id']: 0 for t in tasks}
    for t in tasks:
        for dep in t.get('dependencies') or []:
            if dep in dependent_counts:
                dependent_counts[dep] += 1

    circular = detect_circular_dependencies(tasks)

    scored = []
    for t in tasks:
        blockers = dependent_counts.get(t['id'], 0)
        score, reasons = calculate_task_score(t, today, weights=WEIGHTS, blockers_count=blockers)
        if t['id'] in circular:
            score -= 30
            reasons.append("Part of a circular dependency (penalized).")
        if strategy == 'fastest_wins':
            if isinstance(t.get('estimated_hours'), int) and t['estimated_hours'] < 3:
                score += 30
                reasons.append("Strategy bonus: Fastest Wins.")
        elif strategy == 'high_impact':
            if isinstance(t.get('importance'), int):
                score += t['importance'] * 10
                reasons.append("Strategy bonus: High Impact.")
        elif strategy == 'deadline_driven':
            due = parse_date(t.get('due_date'))
            if due:
                days_until = (due - today).days
                score += max(0, 20 - days_until)
                reasons.append("Strategy bonus: Deadline Driven.")

        scored.append({
            'id': t['id'],
            'title': t.get('title'),
            'score': score,
            'reasons': reasons,
            'raw': t
        })

    scored_sorted = sorted(scored, key=lambda x: x['score'], reverse=True)
    return {
        'results': scored_sorted,
        'circular_ids': list(circular)
    }
