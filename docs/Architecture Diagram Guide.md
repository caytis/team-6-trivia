# Architecture Documentation — Trivia Web App (Team 6)

## 1. Overview

This document describes the software architecture of the **Team 6 Trivia Web Application**, a quiz creation and quiz-playing platform built with the Django web framework. The architecture follows a **3-Tier Layered** design pattern, consistent with the Shaw & Garlan categorization of software architectures, and incorporates a **Repository (Database-Centric)** pattern due to the central role of a shared relational database.

**Technology Stack**

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend Framework | Django (Python) |
| Data Access | Django ORM |
| Database (Development) | SQLite |
| Database (Production) | MySQL 8.4 |
| Testing | Django TestCase (unittest) |
| Version Control | GitHub |

---

## 2. Architecture Pattern

The application follows a **3-Tier Layered Architecture**, organized into three distinct tiers:

1. **Presentation Tier** — The browser-rendered frontend responsible for all user interaction.
2. **Application Tier** — The Django backend responsible for business logic, request routing, data validation, and ORM-based data access.
3. **Data Tier** — The relational database that persists all application data.

This pattern maps directly to Django's MTV (Model–Template–View) structure:

| Django Concept | Architectural Tier |
|---|---|
| Templates | Presentation Tier |
| Views & URL Router | Application Tier |
| Models (ORM) | Application Tier / Data Tier boundary |
| Relational Database | Data Tier |

A **Repository pattern** is also present: all application-tier components access a single shared database through the Django ORM, making the database a centralized data store for all read and write operations.

---

## 3. Tier Definitions

### 3.1 Presentation Tier (Browser — HTML/CSS/JS)

The Presentation Tier encompasses all browser-rendered pages served to the user. In Sprint 1, this includes three primary views:

| Page | Responsibility |
|---|---|
| **Quiz Creator Page** | Allows a guest user to create a quiz with questions and answer choices. |
| **Quiz Player Page** | Renders quiz questions one at a time; manages the countdown timer and progress bar in client-side JavaScript. |
| **Results / Score Page** | Displays the user's final score and a per-question summary after quiz completion. |

All user interactions in this tier generate HTTP requests (GET or POST) directed to the Application Tier.

---

### 3.2 Application Tier (Django — Python)

The Application Tier contains all server-side business logic. It is composed of the following components:

#### URL Router
The URL Router (`urls.py`) maps incoming HTTP requests to the appropriate view handler. It is the single entry point for all requests arriving from the Presentation Tier.

#### Views
Each view handles a specific user story or interaction:

| View | HTTP Method(s) | Responsibility |
|---|---|---|
| `QuizCreateView` | POST | Receives quiz form data; validates and persists a new quiz with associated questions and choices. |
| `QuizListView` | GET | Returns a list of available quizzes, filterable by category. |
| `QuizPlayView` | GET | Retrieves and serves quiz questions for active gameplay; initializes a `GameSession`. |
| `AnswerSubmitView` | POST | Receives a submitted answer; evaluates correctness; records a `PlayerAnswer`; returns the correct choice. |
| `ScoreView` | GET | Aggregates `PlayerAnswer` records for a session; computes and returns the final score and summary. |

#### Forms & Validators
Django form classes (`forms.py`) handle input validation for all data submitted from the Presentation Tier before it reaches the ORM layer. This layer enforces data integrity at the application level prior to any database interaction.

#### Django ORM Models
The ORM Models layer translates between Python objects and relational database records. All database reads and writes pass through this layer.

---

### 3.3 Data Tier (Relational Database via Django ORM)

The Data Tier consists of the relational database managed through Django's ORM. The following tables constitute the data model for Sprint 1:

| Table | Description |
|---|---|
| `Quiz` | Stores quiz metadata including title, description, and publish status. |
| `Category` | Stores quiz category labels used for browsing and filtering. |
| `Question` | Stores individual questions associated with a `Quiz`. |
| `Choice` | Stores answer choices for each `Question`, including the correct answer flag. |
| `GameSession` | Records a single guest play-through of a quiz, including timestamps and final score. |
| `PlayerAnswer` | Records each answer submitted by a player during a `GameSession`. |

---

## 4. Architecture Diagram

The following diagram depicts the complete 3-tier architecture, including component relationships and inter-tier communication flows.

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

## 5. Manual Diagram Construction (draw.io / Figma)

When producing the architecture diagram in a visual design tool, use the following layout specifications:

1. **Create three horizontal swimlane boxes**, stacked top to bottom, labeled: `Presentation Tier`, `Application Tier`, and `Data Tier`.
2. **Presentation Tier** — Place three rectangles for `Quiz Creator Page`, `Quiz Player Page`, and `Results / Score Page`.
3. **Application Tier** — Place one box for `URL Router`, individual boxes for each of the five Views, and separate boxes for `Django Forms & Validators` and `Django ORM Models`.
4. **Data Tier** — Use database cylinder symbols for each of the six database tables.
5. **Arrows (Presentation → Application)** — Draw labeled arrows from each page to the URL Router indicating the HTTP method(s) used (`HTTP GET`, `HTTP POST`).
6. **Arrows (Application internal)** — Draw arrows from the URL Router to each View; draw arrows from each View through Forms/Validators to ORM Models where applicable.
7. **Arrows (Application → Data)** — Draw arrows from the ORM Models component to each database table, labeled `SQL via ORM`.

---

## 6. Component-to-User-Story Mapping

The table below traces each Sprint 1 user story to the architectural components responsible for fulfilling it.

| User Story | Responsible Components |
|---|---|
| Create a quiz | `QuizCreateView`, `Django Forms & Validators`, `Quiz`, `Question`, `Choice` tables |
| Organize quizzes by category | `QuizListView`, `Category` table |
| Publish quiz and share by link | `QuizCreateView` (generates slug/link), `URL Router` |
| Play a quiz without an account (guest) | `QuizPlayView`, `GameSession` table (no authentication required) |
| Countdown timer and progress bar | Presentation Tier — client-side JavaScript |
| Display correct answer after submission | `AnswerSubmitView` returns the correct `Choice` record |
| Show final score and per-question summary | `ScoreView`, `PlayerAnswer` table |
| Compare score to quiz average | `ScoreView` aggregates across `GameSession` records |

---

## 7. Future Architecture Considerations

The following planned features (currently in the product backlog) will extend the existing architecture without altering the core 3-tier structure:

| Planned Feature | Architectural Impact |
|---|---|
| User accounts and authentication | Addition of an **Auth service** (Django `allauth` or equivalent) within the Application Tier; a `User` table in the Data Tier. |
| Multiplayer / real-time gameplay | Addition of a **WebSocket layer** (Django Channels) alongside the existing HTTP request cycle in the Application Tier. |
| Leaderboards | New aggregation views and queries against existing `GameSession` and `PlayerAnswer` tables. |

These additions extend the architecture horizontally and vertically within the existing tiers and do not require a fundamental change in architectural pattern.
