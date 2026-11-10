# 06. Data storage và security audit

## Storage inventory

| Store | Dữ liệu | Active reader/writer | Durability/privacy |
|---|---|---|---|
| Moodle MariaDB + filedir | users/courses/enrollment/resources/files | Moodle only | Docker named volumes; app uses REST |
| SQL Server | verified artifacts, Quiz definitions/attempts/answers, Flashcards/reviews/events/mastery | FastAPI repositories | port 1433 listening; schema source verified |
| JSON ledger + locks | publication/version/status/manifest metadata | VerifiedPublicationService | atomic write + OS lock |
| Versioned Markdown | normalized Moodle documents | publication/DeepTutor adapter | private runtime data |
| DeepTutor KB dirs | persisted index/docstore/vector data | CLI + worker | physical per version; 2 non-active dirs |
| DPAPI blobs | demo account tokens | trusted local Streamlit | current-user encryption + restricted DACL |
| Benchmark/private evaluation | records, mappings, evidence snapshots | offline tooling | Git-ignore/ACL; historical locked |

## Conceptual data model

```mermaid
erDiagram
  MOODLE_USER ||--o{ ENROLLMENT : has
  COURSE ||--o{ ENROLLMENT : grants
  COURSE ||--o{ DOCUMENT : contains
  DOCUMENT ||--o{ DOCUMENT_VERSION : versions
  DOCUMENT_VERSION ||--|| PHYSICAL_KB : indexed_as
  DOCUMENT_VERSION ||--o{ CHUNK_MANIFEST : verifies
  USER ||--o{ VERIFIED_ARTIFACT : owns
  USER ||--o{ QUIZ_ATTEMPT : makes
  QUIZ_DEFINITION ||--o{ QUIZ_ATTEMPT : instantiated
  QUIZ_ATTEMPT ||--o{ QUIZ_ANSWER : contains
  USER ||--o{ FLASHCARD_REVIEW : performs
  FLASHCARD ||--o{ FLASHCARD_REVIEW : reviewed
```

## Read/write matrix

| Actor | Moodle | Publication/KB | Quiz/Flashcard | History/results |
|---|---|---|---|---|
| Student | read enrolled course/resources | retrieve ACTIVE authorized scope | create/attempt/review own scope | own records only |
| Lecturer | Moodle upload/update/delete; capability sync | authorized sync/publish | same verified generation; teaching role policy limited | live role matrix unknown |
| Service token | capability/discovery only | no end-user identity substitution | none | none |
| Backend | via token, no direct DB | ledger/index read/write | SQL transaction | owner/course enforcement |

## Security controls

- **Authentication:** Moodle site info using personal bearer token; `/auth/me` verifies identity.
- **Authorization:** live enrollment/course recheck and document binding at backend; UI/CORS are not security controls [E-010](15-evidence-index.md#e-010--personal-token-trust-boundary).
- **Cross-course/version isolation:** canonical scope + ACTIVE ledger + manifest/source/hash checks [E-013](15-evidence-index.md#e-013--publication-lifecycleprovenance).
- **Download:** same origin, no redirects, streaming size/MIME/PDF checks; reduces SSRF/credential leakage.
- **Secrets:** env/secret loader; no token/prompt/evidence in routine telemetry; DPAPI protected local profiles [E-031](15-evidence-index.md#e-031--cors-secrets-và-quick-login).
- **CORS:** explicit localhost origins with credentials; not wildcard.
- **Session switch:** verified UI clears session/history/cache and rechecks identity.
- **Cloud disclosure:** user supplied authority to send reviewed Moodle-derived content; this is not independent legal certification.

## Quick-login boundary

Quick-login is off by default and intended only for trusted local demo host. DPAPI prevents plaintext storage but does not make an untrusted Streamlit endpoint safe: anyone who can operate the server-side profile selector could cause the server to use that identity. Therefore bind UI/API to trusted loopback/network and keep feature disabled outside controlled demo.

## Consistency/loss risks

1. Physical KB created but ledger activation fails → orphan storage (observed metadata).
2. SQL and provider operation are not a distributed transaction; generation only persists after validation, limiting partial writes.
3. Moodle resource update/delete requires resync; no event-driven automatic convergence.
4. Ledger lock scope may create contention; not data corruption proof.
5. Dirty working tree weakens recovery/reproducibility.
6. Legacy routes/schema enlarge maintenance/attack surface even if verified UI does not call them.

## Security verification status

| Control | Source | Current tests | Live acceptance |
|---|---|---|---|
| identity/token parsing | IMPLEMENTED | Moodle trust PASS | NOT TESTED 3 profiles |
| course/document auth | IMPLEMENTED | tests exist; broad group BLOCKED | cross-account 403 NOT TESTED |
| cross-course KB isolation | IMPLEMENTED | offline regression evidence | live NOT TESTED |
| DPAPI/DACL | IMPLEMENTED | historical mock provisioning | profiles MISSING CONFIG |
| CORS | IMPLEMENTED | regression exists | browser live NOT TESTED |
| no secret/raw evidence logs | source policy | sampled source/report | exhaustive log audit NOT DONE |

## Findings

- **SEC-01 P1:** live role/cross-course matrix absent; acceptance requires Student A/B/Teacher L `/auth/me`, allow-list, 403 and switch clearing.
- **SEC-02 P1:** trusted-local quick-login deployment assumption must appear in runbook/demo.
- **SEC-03 P2:** reconcile orphan KB and retain rollback metadata; never delete ad hoc.
- **SEC-04 P2:** document legacy routes and disable/remove only in a separately tested release.
- **SEC-05 P2:** add bounded concurrency/idempotency tests for flashcard and publication locks.

