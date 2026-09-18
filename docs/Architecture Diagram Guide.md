# Architecture Diagram Guide — Trivia Web App (Team 6)

## What Your Project Is

A **trivia quiz web application** where users create and play quizzes. Sprint 1 covers guest quiz creation and guest play.

**Tech stack:** Django (Python) · HTML/CSS/JS frontend · Relational DB via Django ORM · Pytest · GitHub

---

## What Architecture Type to Use

Based on **Slide 3 (Shaw & Garlan Categorization)** and your tech stack, the best fit is a **3-Tier (Layered) Architecture** — possibly combined with a **Repository/Database-Centric** element.

| Architecture Type | Why it fits (or doesn't) |
|---|---|
| ✅ **3-Tier / Layered** | You have a clear Presentation tier (HTML/JS), Middle tier (Django views/logic), and Data tier (DB). The professor explicitly uses a video store app as the textbook 3-tier example (Slides 24–26). |
| ✅ **Repository / Database-centric** | Your data (quizzes, questions, scores) is central; all processes read/write the same DB. |
| ❌ Pipes & Filters | No streaming data transformation pipeline. |
| ❌ Parallel/Client-Server | No concurrent processes or separate server nodes in Sprint 1. |

> [!IMPORTANT]
> The professor's slide 24 shows exactly this 3-tier model: **Presentation → Middle → Data**. Using this pattern directly maps to what was taught and is easiest to defend.

---

## What to Include in the Diagram

Based on the deliverables list in the Project Description and the IEEE 1016 SDD outline shown in Slide 27:

### Three Tiers / Layers

#### Tier 1 — Presentation (Frontend)
- Browser (HTML/CSS/JS)
- Quiz Creator Page
- Quiz Player Page
- Results Page

#### Tier 2 — Middle / Application (Django Backend)
- **Views** (request handlers for each user story)
  - `QuizCreateView` — create quiz with questions
  - `QuizListView` — browse by category
  - `QuizPlayView` — serve questions with timer state
  - `AnswerSubmitView` — evaluate answer, return correct answer
  - `ScoreView` — compute final score & summary
- **URLs** (routing layer)
- **Forms** (data validation)
- **Models** (business logic layer — the Django ORM classes)

#### Tier 3 — Data (Database)
- Relational DB (SQLite for dev / PostgreSQL for prod via Django ORM)
- Tables: `Quiz`, `Category`, `Question`, `Choice`, `GameSession`, `PlayerAnswer`

---

## The Diagram (Mermaid — paste into Mermaid Live or your docs)

```mermaid
graph TD
    subgraph Presentation["Presentation Tier (Browser — HTML/CSS/JS)"]
        A[Quiz Creator Page]
        B[Quiz Player Page]
        C[Results / Score Page]
    end

    subgraph Application["Application Tier (Django — Python)"]
        D[URL Router]
        E[QuizCreateView]
        F[QuizListView]
        G[QuizPlayView]
        H[AnswerSubmitView]
        I[ScoreView]
        J[Django Forms & Validators]
        K[Django ORM Models]
    end

    subgraph Data["Data Tier (Relational DB via Django ORM)"]
        L[(Quiz)]
        M[(Category)]
        N[(Question)]
        O[(Choice)]
        P[(GameSession)]
        Q[(PlayerAnswer)]
    end

    A -->|HTTP POST| D
    B -->|HTTP GET/POST| D
    C -->|HTTP GET| D

    D --> E
    D --> F
    D --> G
    D --> H
    D --> I

    E --> J --> K
    G --> K
    H --> K
    I --> K

    K --> L
    K --> M
    K --> N
    K --> O
    K --> P
    K --> Q
```

---

## How to Draw It Manually (if using a tool like draw.io or Figma)

1. **Draw three horizontal swimlane boxes** (top to bottom): Presentation, Application, Data.
2. **Presentation box** — three rectangles for the three main pages.
3. **Application box** — one small box for URL Router, then boxes for each View, plus Forms and ORM Models.
4. **Data box** — database cylinder symbols for each DB table.
5. **Arrows** — HTTP arrows from pages → URL Router; method-call arrows from Views → Models; ORM arrows from Models → DB tables.
6. Label arrows with the type of interaction (HTTP GET, HTTP POST, SQL via ORM).

---

## Connecting It to User Stories (to justify your diagram)

| User Story | Which component handles it |
|---|---|
| Create a quiz | QuizCreateView + Quiz/Question/Choice tables |
| Organize by category | Category table + QuizListView |
| Publish quiz / share by link | QuizCreateView generates a slug/link → URL Router |
| Play without account (guest) | QuizPlayView + GameSession (no auth required) |
| Countdown timer & progress bar | Frontend JS (Presentation tier) |
| Show correct answer after submit | AnswerSubmitView returns correct choice |
| Final score + summary | ScoreView reads PlayerAnswer table |
| Average quiz score comparison | ScoreView aggregates GameSession scores |

---

## Tips for the Writeup

- State your chosen architecture type upfront: **"We use a 3-tier layered architecture."**
- Cite the Shaw & Garlan categorization from class (Slide 3).
- Mention how Django's MTV (Model–Template–View) pattern maps cleanly to the three tiers.
- Note that the **Repository pattern** is also present since all tiers access a shared central DB.
- For backlog items (multiplayer, accounts), note these would add a **WebSocket/event layer** and an **Auth service** without changing the core 3-tier structure.
