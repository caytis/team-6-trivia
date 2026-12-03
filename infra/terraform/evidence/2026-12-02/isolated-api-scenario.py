import http.cookiejar
import json
import sys
import urllib.request
base = sys.argv[1].rstrip('/')
assert base == 'https://t6finalreview1202b535.northcentralus.cloudapp.azure.com', 'Only the disposable test hostname is permitted'
client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def call(path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(base + path, data=data, headers={'Content-Type': 'application/json', 'Origin': base})
    with client.open(request, timeout=30) as response:
        return json.load(response)
quiz = call('/api/quizzes/build/', {'title': 'Cloud final deployment check', 'description': 'Synthetic disposable review data', 'new_category_name': 'Cloud Computing', 'questions': [{'text': 'Terraform can provision cloud infrastructure.', 'question_type': 'TRUE_FALSE', 'difficulty': 'EASY', 'points': 1, 'correct_answer': True}]})
play = call('/api/quizzes/%s/play/' % quiz['id'])
attempt = call('/api/quiz-attempts/', {'quiz': quiz['id'], 'player_name': 'Disposable review'})
answer = call('/api/quiz-responses/', {'attempt': attempt['id'], 'question': play['questions'][0]['id'], 'answer_text': 'true'})
assert answer['is_correct'] is True, answer
result = call('/api/quiz-attempts/%s/complete/' % attempt['id'], {})
assert result['is_complete'] and result['score'] == 1, result
print(json.dumps({'quiz_id': quiz['id'], 'attempt_id': attempt['id'], 'score': result['score'], 'is_complete': result['is_complete'], 'status': 'cloud API create/play/answer/results passed'}, indent=2))