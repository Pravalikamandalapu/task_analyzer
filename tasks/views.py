import json
from datetime import date
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from .scoring import analyze_tasks

# ---- analyze_view: handles POST (analysis) and friendly GET ----
@csrf_exempt
def analyze_view(request):
    # Friendly GET response so opening the URL in a browser doesn't show 405
    if request.method == 'GET':
        return JsonResponse(
            {
                'info': (
                    'This endpoint accepts POST requests with JSON payload:\n'
                    '{"tasks":[...], "strategy":"smart_balance"}'
                )
            },
            status=200
        )

    # Only POST allowed for processing
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required.'}, status=405)

    # Load JSON body
    try:
        payload = json.loads(request.body.decode('utf-8') or "{}")
    except json.JSONDecodeError:
        return HttpResponseBadRequest("Invalid JSON payload.")

    # If user posted a bare list, accept it
    if isinstance(payload, list):
        tasks = payload
        strategy = 'smart_balance'
    else:
        tasks = payload.get('tasks') or []
        strategy = payload.get('strategy') or 'smart_balance'

    if not isinstance(tasks, list):
        return HttpResponseBadRequest("`tasks` must be a list.")

    # Optional 'today' override for deterministic testing
    today = None
    try:
        if isinstance(payload, dict) and payload.get('today'):
            today = date.fromisoformat(payload['today'])
    except Exception:
        today = None

    # Uncomment for debugging payloads in terminal:
    # print("ANALYZE PAYLOAD:", tasks, "strategy=", strategy)

    analysis = analyze_tasks(tasks, strategy=strategy, today=today)
    return JsonResponse(analysis, safe=False)


# ---- suggest_view: returns top-3 suggestions for given tasks ----
def suggest_view(request):
    """
    GET /api/tasks/suggest/?tasks=[<json-array>] optionally &strategy=<strategy>
    Returns top 3 tasks with short explanations.
    """
    strategy = request.GET.get('strategy', 'smart_balance')
    tasks_param = request.GET.get('tasks')
    tasks = []

    if tasks_param:
        try:
            tasks = json.loads(tasks_param)
            if not isinstance(tasks, list):
                tasks = []
        except json.JSONDecodeError:
            tasks = []

    analysis = analyze_tasks(tasks, strategy=strategy, today=None)
    top3 = analysis.get('results', [])[:3]
    suggestions = []
    for item in top3:
        suggestions.append({
            'id': item.get('id'),
            'title': item.get('title'),
            'score': item.get('score'),
            'explanation': " | ".join(item.get('reasons', []))
        })

    return JsonResponse({'suggestions': suggestions, 'circular_ids': analysis.get('circular_ids', [])})
