"""Generate a reviewed function-to-case inventory, not runtime function coverage.

Run from repository root after reviewing mappings when implementation changes.
"""
import ast
from collections import Counter
import csv
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
RF = 'TC-S2-RF-001'
UI = lambda *ids: '; '.join(f'TC-S2-UI-{n:03}' for n in ids)
backend = {
    'Question.as_subclass': (RF+'; TC-S2-RF-003', 'Subtype dispatch'),
    'MultipleChoiceQuestion.is_correct': (RF+'; '+UI(15,16), 'MC grading'),
    'TrueFalseQuestion.is_correct': (RF+'; '+UI(15), 'True/false grading'),
    'FillInTheBlankQuestion.normalize': (RF+'; '+UI(15), 'Typed-answer normalization'),
    'FillInTheBlankQuestion.get_accepted_answers': (RF+'; '+UI(15), 'Accepted-answer grading/reveal'),
    'FillInTheBlankQuestion.is_correct': (RF+'; '+UI(15), 'Free-response grading'),
    'PlayQuestionSerializer.to_representation': ('TC-S2-RF-003; '+UI(7,15), 'Playable payload without answers'),
    'NewQuestionSerializer.validate': (RF+'; TC-S2-BVA-I1..I5; '+UI(7), 'Subtype payload validation'),
    'QuizBuilderSerializer.validate': (RF+'; TC-S2-RF-003; TC-S2-BVA-T1..T6', 'Quiz build validation'),
    'QuizBuilderSerializer.create': ('TC-S2-RF-001..003; '+UI(7), 'Transactional quiz persistence'),
    'QuestionFactory.create': ('TC-S2-RF-001..003; '+UI(7), 'Three subtype construction branches/rollback'),
    'QuizViewSet.play': ('TC-S2-RF-003; '+UI(1,7,15,17,19), 'Quiz play API'),
    'QuizViewSet.build': ('TC-S2-RF-003; '+UI(7,13,24), 'Quiz creation API'),
    'QuestionViewSet.check': ('TC-S2-RF-003; '+UI(15,16,20), 'Answer grading API'),
}
frontend = {
    'api.js': {'apiRequest':UI(1,5,7,13,15,16,24), 'api.getQuizzes':UI(1,2,4,5),
               'api.getCategories':UI(2,3,7,14), 'api.getQuizForPlay':UI(1,15,17,18),
               'api.checkAnswer':UI(15,16,20), 'api.createQuiz':UI(7,13,24)},
    'main.js': {'escapeHtml':UI(6,7,15), 'pluralize':UI(1,2,7,15),
                'renderQuizCard':UI(1,2,6), 'renderMessage':UI(2,4,5)},
    'home.js': {'loadFeaturedQuizzes':UI(1,4,5)},
    'browse.js': {name:UI(2,3,4,5) for name in ['filteredQuizzes','render','populateCategories','init']},
    'create.js': {
        'newQuestion':UI(7,10,12,23), 'countBlanks':UI(12), 'renderAcceptedAnswers':UI(7,23),
        'renderOptions':UI(7,9,11,23), 'renderQuestion':UI(7,10), 'render':UI(7,10,11,23),
        'updateSummary':UI(7), 'addQuestion':UI(7,10,12,23), 'handleClick':UI(7,10,11,23),
        'handleFieldChange':UI(7,9,22), 'handleCategoryChange':UI(7,14), 'validate':UI(8,9,12,22),
        'buildPayload':UI(7), 'flattenServerErrors':UI(13), 'showErrors':UI(8,9,12,13,22,24),
        'handleSubmit':UI(7,8,13,24), 'loadCategories':UI(7,14)},
    'quiz.js': {
        'showView':UI(15,17,18), 'showError':UI(17,18), 'totalPoints':UI(1,15),
        'formatDifficulty':UI(15), 'renderIntro':UI(1,19), 'startQuiz':UI(15),
        'renderQuestion':UI(15,20), 'isFillInTheBlank':UI(15), 'currentAnswer':UI(15,20),
        'handleAnswerInput':UI(15,20), 'setOptionState':UI(15), 'showFeedback':UI(15),
        'submitAnswer':UI(15,16), 'nextQuestion':UI(15), 'renderResults':UI(15),
        'renderReview':UI(15), 'init':UI(1,17,18,19)},
}

def inventory():
    rows=[]
    for filename in ['models.py','serializers.py','views.py','question_factory.py','scoreCalc.py']:
        path=ROOT/'src/backend/trivia'/filename
        tree=ast.parse(path.read_text(encoding='utf-8'))
        for node in tree.body:
            candidates=[(f'{node.name}.{n.name}',n) for n in node.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))] if isinstance(node,ast.ClassDef) else [(node.name,node)] if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) else []
            for name,fn in candidates:
                cases,requirement=backend.get(name,('', 'No selected current test mapped'))
                reason='Reviewed test association; not proof of complete function/branch coverage.' if cases else 'Coverage gap: no current documented case. Legacy score/utility methods or future account/session/leaderboard methods require baseline repair or explicit team scope decision.'
                rows.append([str(path.relative_to(ROOT)).replace('\\','/'),name,fn.lineno,'Backend',requirement,cases,'Mapped' if cases else 'Gap',reason])
    for path in sorted((ROOT/'src/frontend/js').glob('*.js')):
        source=path.read_text(encoding='utf-8')
        functions=[(m.group(1),source[:m.start()].count('\n')+1) for m in re.finditer(r'^(?:async )?function (\w+)\(',source,re.M)]
        if path.name=='api.js':
            functions += [('api.'+m.group(1),source[:m.start()].count('\n')+1) for m in re.finditer(r'^    (\w+): ',source,re.M)]
        for name,line in functions:
            cases=frontend.get(path.name,{}).get(name,'')
            rows.append([str(path.relative_to(ROOT)).replace('\\','/'),name,line,'Frontend','Current guest quiz UI',cases,'Indirect workflow mapping' if cases else 'Gap','Browser workflow association only; no JavaScript statement/function coverage measured. Not all branches/DOM styles are asserted.'])
    return rows

if __name__=='__main__':
    rows=inventory()
    target=ROOT/'docs/sprint2/function-test-map.csv'
    with target.open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f)
        writer.writerow(['source','function','line','layer','requirement_or_scope','test_cases','status','limits_or_follow_up'])
        writer.writerows(rows)
    print(Counter(row[6] for row in rows))
    print(f'{len(rows)} declared functions/methods inventoried; inherited framework methods and anonymous callbacks excluded.')
