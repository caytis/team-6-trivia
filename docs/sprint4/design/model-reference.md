# Current model and schema reference

Reviewed 2026-12-06 against the Sprint 4 source in `src/backend/trivia/models.py` and migrations through `0014_merge_category_snapshot`. This inventory describes declared source structure, not an executed database inspection. Framework auth/session/permission tables are outside the project-owned class inventory.

## Counting convention

Declared fields include explicit IDs, foreign keys, nullable fields and timestamps. A foreign key counts once. Methods include every declared function, including properties, static methods and `__str__`; this is a conservative upper bound before excluding pure getters/setters. Question subtypes inherit seven project-owned base fields and add one declared field; their implicit parent link is shown in the schema but excluded from declared-field totals. These counts do not claim compliance with the five-field course limit.

| Model | Declared fields | Declared methods | Scope |
| --- | ---: | ---: | --- |
| User | 8 | 7 | Current application |
| Category | 3 | 3 | Current application |
| Quiz | 11 | 4 | Current application |
| Question | 7 | 5 | Current application |
| MultipleChoiceQuestion | 1 | 2 | Current application |
| TrueFalseQuestion | 1 | 1 | Current application |
| FillInTheBlankQuestion | 1 | 3 | Current application |
| Choice | 4 | 1 | Current application |
| GameSession | 12 | 7 | Retained compatibility |
| Player | 6 | 4 | Retained compatibility |
| Answer | 6 | 2 | Retained compatibility |
| Leaderboard | 4 | 3 | Retained compatibility |
| LeaderboardEntry | 5 | 3 | Retained compatibility |
| GameResult | 5 | 2 | Retained compatibility |
| UserAnswer | 5 | 1 | Retained compatibility |
| QuizAttempt | 16 | 3 | Current application |
| QuizResponse | 13 | 1 | Current application |
| QaImport | 11 | 1 | Current application |
| PasswordRecoveryLimit | 4 | 0 | Current application |

## User

Base: `django.db.models.Model`. Methods: `register`, `login`, `update_profile`, `shown_name`, `get_stats`, `change_password`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `username` | CharField | unique; max_length=150 |
| `email` | EmailField | unique |
| `password_hash` | CharField | max_length=255; default='' |
| `display_name` | CharField | max_length=40; default='' |
| `created_at` | DateTimeField | auto_now_add=True |
| `is_active` | BooleanField | default=True |
| `auth_user` | OneToOneField | AuthUser; SET_NULL; nullable |

## Category

Base: `django.db.models.Model`. Methods: `get_quizzes`, `get_questions`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `name` | CharField | max_length=255 |
| `description` | TextField |  |

## Quiz

Base: `django.db.models.Model`. Methods: `get_questions`, `version_key`, `regenerate_share_token`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `category` | ForeignKey | Category; SET_NULL; nullable |
| `title` | CharField | max_length=255 |
| `description` | TextField |  |
| `time_limit_seconds` | PositiveIntegerField |  |
| `owner` | ForeignKey | User; SET_NULL; nullable |
| `creator_token` | CharField | max_length=64; blank=True; default=''; editable=False; guest creator session capability |
| `visibility` | CharField | max_length=10; default=Visibility.PUBLIC |
| `share_token` | CharField | unique; max_length=32; default=new_share_token |
| `created_at` | DateTimeField | auto_now_add=True |
| `updated_at` | DateTimeField | auto_now=True |

## Question

Base: `django.db.models.Model`. Methods: `choices`, `get_formatted_text`, `as_subclass`, `is_correct`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `quiz` | ForeignKey | Quiz; CASCADE; required |
| `text` | TextField |  |
| `question_type` | CharField | max_length=20; default=QuestionType.MULTIPLE_CHOICE |
| `difficulty` | CharField | max_length=10; default=Difficulty.EASY |
| `points` | IntegerField | default=1 |
| `media_url` | URLField |  |

## MultipleChoiceQuestion

Base: `Question`. Methods: `get_options`, `is_correct`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `correct_option` | ForeignKey | Choice; SET_NULL; nullable |

Django multi-table inheritance creates a parent-link primary-key/foreign-key column `question_ptr_id` to Question.

## TrueFalseQuestion

Base: `Question`. Methods: `is_correct`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `correct_answer` | BooleanField |  |

Django multi-table inheritance creates a parent-link primary-key/foreign-key column `question_ptr_id` to Question.

## FillInTheBlankQuestion

Base: `Question`. Methods: `normalize`, `get_accepted_answers`, `is_correct`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `accepted_answers` | TextField |  |

Django multi-table inheritance creates a parent-link primary-key/foreign-key column `question_ptr_id` to Question.

## Choice

Base: `django.db.models.Model`. Methods: `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `question` | ForeignKey | Question; CASCADE; required |
| `text` | CharField | max_length=255 |
| `is_correct` | BooleanField | default=False |

## GameSession

Base: `django.db.models.Model`. Methods: `start`, `end`, `add_player`, `remove_player`, `get_current_question`, `get_leaderboard`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `host` | ForeignKey | User; SET_NULL; nullable |
| `quiz` | ForeignKey | Quiz; SET_NULL; nullable |
| `player_name` | CharField | max_length=150; default='Guest' |
| `score` | IntegerField | default=0 |
| `game_mode` | CharField | max_length=100; default='CLASSIC' |
| `status` | CharField | max_length=20; default=GameStatus.WAITING |
| `current_question_index` | IntegerField | default=0 |
| `max_players` | IntegerField | default=10 |
| `created_at` | DateTimeField | auto_now_add=True |
| `started_at` | DateTimeField |  |
| `ended_at` | DateTimeField |  |

## Player

Base: `django.db.models.Model`. Methods: `add_score`, `set_ready`, `leave_session`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `session` | ForeignKey | GameSession; CASCADE; required |
| `user` | ForeignKey | User; CASCADE; required |
| `score` | IntegerField | default=0 |
| `is_ready` | BooleanField | default=False |
| `joined_at` | DateTimeField | auto_now_add=True |

## Answer

Base: `django.db.models.Model`. Methods: `check_answer`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `question` | ForeignKey | Question; CASCADE; required |
| `player` | ForeignKey | Player; CASCADE; required |
| `answer_text` | TextField |  |
| `is_correct` | BooleanField | default=False |
| `answered_at` | DateTimeField | auto_now_add=True |

## Leaderboard

Base: `django.db.models.Model`. Methods: `get_top_players`, `update`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `session` | ForeignKey | GameSession; CASCADE; nullable |
| `type` | CharField | max_length=10 |
| `created_at` | DateTimeField | auto_now_add=True |

## LeaderboardEntry

Base: `django.db.models.Model`. Methods: `update_score`, `update_rank`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `leaderboard` | ForeignKey | Leaderboard; CASCADE; required |
| `user` | ForeignKey | User; CASCADE; required |
| `score` | IntegerField | default=0 |
| `rank` | IntegerField | default=0 |

## GameResult

Base: `django.db.models.Model`. Methods: `save_result`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `session` | ForeignKey | GameSession; CASCADE; required |
| `user` | ForeignKey | User; CASCADE; required |
| `score` | IntegerField | default=0 |
| `completed_at` | DateTimeField | auto_now_add=True |

## UserAnswer

Base: `django.db.models.Model`. Methods: `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `game_session` | ForeignKey | GameSession; CASCADE; required |
| `question` | ForeignKey | Question; CASCADE; required |
| `selected_choice` | ForeignKey | Choice; SET_NULL; nullable |
| `answered_at` | DateTimeField | auto_now_add=True |

## QuizAttempt

Base: `django.db.models.Model`. Methods: `is_complete`, `complete`, `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `quiz` | ForeignKey | Quiz; SET_NULL; nullable |
| `user` | ForeignKey | User; SET_NULL; nullable |
| `quiz_title` | CharField | max_length=255; default='' |
| `quiz_version` | CharField | max_length=16; default=''; db_index=True |
| `category_snapshot` | JSONField | nullable; saved category ID/name; default=None |
| `player_name` | CharField | max_length=150; default='Guest' |
| `score` | IntegerField | default=0 |
| `started_at` | DateTimeField | auto_now_add=True |
| `completed_at` | DateTimeField |  |
| `owner_token` | CharField | max_length=64; default=''; db_index=True |
| `question_order` | JSONField | default=list |
| `current_position` | PositiveIntegerField | default=0 |
| `question_started_at` | DateTimeField |  |
| `question_deadline` | DateTimeField |  |
| `attempt_deadline` | DateTimeField |  |

## QuizResponse

Base: `django.db.models.Model`. Methods: `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `attempt` | ForeignKey | QuizAttempt; CASCADE; required |
| `question` | ForeignKey | Question; SET_NULL; nullable |
| `question_text` | TextField | default='' |
| `question_type` | CharField | max_length=20; default='' |
| `correct_answer_text` | TextField | default='' |
| `answer_text` | TextField |  |
| `selected_choice` | ForeignKey | Choice; SET_NULL; nullable |
| `is_correct` | BooleanField | default=False |
| `points_awarded` | IntegerField | default=0 |
| `timed_out` | BooleanField | default=False |
| `status` | CharField | max_length=12; default=Status.SUBMITTED |
| `answered_at` | DateTimeField | auto_now_add=True |

## QaImport

Base: `django.db.models.Model`. Methods: `__str__`.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | AutoField | primary_key=True |
| `kind` | CharField | max_length=5 |
| `source_name` | CharField | max_length=255 |
| `imported_at` | DateTimeField | auto_now_add=True |
| `imported_by` | ForeignKey | AuthUser; SET_NULL; nullable |
| `ok` | BooleanField | default=False |
| `error` | TextField |  |
| `data` | JSONField |  |
| `run_commit` | CharField | max_length=64 |
| `run_branch` | CharField | max_length=255 |
| `run_started_at` | DateTimeField |  |

## PasswordRecoveryLimit

Base: `django.db.models.Model`. No declared methods.

| Declared field | Type | Relationship and constraints |
| --- | --- | --- |
| `id` | BigAutoField | primary_key=True |
| `key` | CharField | max_length=64; HMAC-derived scope key |
| `window` | PositiveBigIntegerField | db_index=True; fixed UTC hour |
| `count` | PositiveSmallIntegerField | default=0 |

The named unique constraint `recovery_key_window_unique` covers `(key, window)`. `password_views.py` uses these buckets to enforce recovery request limits across workers (10 per IP and 3 per normalized email per UTC hour). There is no foreign key to a profile and no raw email or reset token stored in this table. Django's linked auth user stores the password hash; reset tokens are generated and checked by Django, not persisted in this model.

## Cross-record invariants

- Player has a unique constraint on `(session, user)`.
- QuizResponse has a unique constraint on `(attempt, question)`; a nullable question link permits retained history after deletion.
- Quiz.share_token, User.username and User.email are unique. User.auth_user is nullable one-to-one.
- QuizAttempt.quiz and user use SET_NULL; QuizResponse.question and selected_choice use SET_NULL. QuizResponse.attempt uses CASCADE. Saved prompt/answer/title fields keep history readable after content changes.
- `Quiz.creator_token` is a non-public session capability for guest ownership checks. The API excludes it from serialization; it is separate from the share token.
- `QuizAttempt.category_snapshot` stores category identity and label at attempt start; profile statistics use this saved data, not the quiz's current category. Missing snapshots are excluded from category rankings.
- `PasswordRecoveryLimit` enforces uniqueness on `(key, window)` independently of user records.
- QA imports reference the Django auth user, not the trivia profile. Failed imports are retained.
- Session, player and leaderboard structures are retained compatibility models; no complete live multiplayer UI is established by their presence. The current per-quiz leaderboard is calculated from completed account-linked `QuizAttempt` records, rather than these legacy leaderboard tables.
