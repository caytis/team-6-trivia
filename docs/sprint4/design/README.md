# Sprint 4 project diagrams and design

Updated 2026-12-05 against source revision `4196be80500312da27571f426f1254e812ff11a1` on branch `doc-updates`. These diagrams now describe the inspected implementation and configuration. Historical/proposed designs are explicitly separated. Source reconciliation does not establish final acceptance, test results or hosted release identity.

## Current diagrams

| Diagram | View and editable source | Scope |
| --- | --- | --- |
| Application class diagram | [PNG](../diagrams/class-diagram.png), [SVG](../diagrams/class-diagram.svg), [complete Mermaid](../diagrams/class-diagram.mmd) | Active quiz, auth/profile, attempt/response and QA participants. See the model reference for all members. |
| Compatibility classes | [PNG](../diagrams/legacy-class-diagram.png), [SVG](../diagrams/legacy-class-diagram.svg), [Mermaid](../diagrams/legacy-class-diagram.mmd) | Seven retained session/leaderboard models; presence is not a complete multiplayer/leaderboard feature. |
| Database UML | [PNG](../diagrams/database-uml.png), [SVG](../diagrams/database-uml.svg), [complete Mermaid ER](../diagrams/database-uml.mmd) | Relationship overview with selected fields, nullable auth/history links and subtype tables. Complete fields/deletion rules and compatibility tables are in the model reference and Mermaid ER. |
| Use cases | [PNG](../diagrams/use-case-diagram.png), [SVG](../diagrams/use-case-diagram.svg), [Mermaid](../diagrams/use-case-diagram.mmd) | Implemented guest/player, owner and authorized QA staff workflows; missing end-user flows labeled separately. |
| Construction and grading | [PNG](../diagrams/factory-and-question-subtypes.png), [SVG](../diagrams/factory-and-question-subtypes.svg), [Mermaid](../diagrams/factory-and-question-subtypes.mmd) | Factory construction and current attempt-service submission, validation, subtype grading and persistence. |
| Three-tier architecture | [PNG](../diagrams/three-tier-architecture.png), [SVG](../diagrams/three-tier-architecture.svg), [Mermaid](../diagrams/three-tier-architecture.mmd) | Browser, Caddy/Gunicorn/Django application boundary and production MySQL. |
| Whole-system architecture | [PNG](../diagrams/whole-system-architecture.png), [SVG](../diagrams/whole-system-architecture.svg), [Mermaid](../diagrams/whole-system-architecture.mmd) | Current feature responsibilities, persistence, QA and explicitly absent features. |
| Hosting and deployment | [PNG](../diagrams/hosting-and-deployment.png), [SVG](../diagrams/hosting-and-deployment.svg), [Mermaid](../diagrams/hosting-and-deployment.mmd) | Azure Compose runtime, CI/GHCR/OIDC/Run Command, deployment gates and backup/recovery. |

PNG files are rendered from the matching SVGs. The class, database and compatibility SVG layouts are generated from their adjacent Graphviz `.dot` files; other SVGs can be edited directly. Mermaid provides a semantic editable companion and may use a different layout. The class/ER Mermaid files and [model reference](model-reference.md) include the complete project-owned model inventory; overview graphics deliberately show selected relationships or members for readability. Framework auth/session/permission infrastructure is not exhaustively drawn.

## Design documentation

- [Current architecture](architecture-guide.md): tiers, feature boundaries, lifecycle, ownership, timer/scoring semantics, QA and hosting.
- [Model reference](model-reference.md): all 18 persistent classes, fields, methods, nullability and deletion rules.
- [Class design](class-design-and-original-patterns.md): current class-size findings and limitations of the historical decomposition.
- [Pattern review](design-patterns-correction.md): implemented Simple Factory, Strategy and Facade; historical proposals are separate.
- [Accounts](accounts.md), [history/profile](history-and-profile.md), [catalog](catalog.md), [CI/CD hosting](ci-cd-and-hosting-design.md) and [QA dashboard](../qa-dashboard.md).
- [Combined Sprint 4 submission](../Trivia_Game_Document_Sprint%204.docx): design and architecture figures synchronized with this collection.

## Retained proposals and history

[Class decomposition PNG](../diagrams/class-decomposition-proposed.png) and [Mermaid](../diagrams/class-decomposition-proposed.mmd) remain historical proposals. They are not implemented and do not cover all current fields. [Strategy and Facade Mermaid](../diagrams/design-patterns-proposed.mmd) is retained as a historical proposal, superseded for current implementation by the [implemented pattern class diagram](../diagrams/design-patterns-implemented.mmd). Earlier submitted diagrams and dated records remain in their original sprint/source documents. Sprint burndown stays in [burndown](../burndown/README.md).

No separate local Figma export, wireframe source, sequence, activity or state diagram was found in the repository inventory. User-manual screenshots document the product rather than a UI design source.

## Verification boundary

The source/configuration hashes used for this review are in [source snapshot](source-snapshot.json). Documentation checks verify model membership, relationship inventories, image generation, links and synchronized Word images. No application code, database, hosted data, Jira status, or historical test results are changed by this update.

The `source-snapshot.json` remains the December 5 historical baseline. December 6 implementation changes and verification status are described in the updated pattern/profile records; no new commit hash is claimed.
