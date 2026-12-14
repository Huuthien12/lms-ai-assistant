# DeepTutor v0.2.0-beta.1

Isolated research prototype checkpoint for the existing Moodle-integrated DeepTutor architecture.

- Integrates 89 source-bound curated Quiz practice questions and 120 curated Flashcards across six ACTIVE publication bindings in INT1339 and INT2001.
- Keeps 17 reviewed INT1339 assessment questions separate from pending instructor review practice content.
- Uses deterministic bank-first selection; curated selection does not call an LLM.
- Preserves Moodle authorization, owner/course scoping, server-side grading, stable review persistence, and the Agent V1 evidence threshold. Practice content is not assessed mastery evidence.
- Relevant verified-learning regression slice: 294 passed; frontend TypeScript and diff checks passed in the acceptance workspace.

This beta is not production certification or evidence of educational effectiveness. Original institutional PDFs, SQL test data, runtime indexes, local models, and credentials must be provisioned separately and are intentionally excluded. Use the isolated demo setup documented in the repository; do not point this prototype at production services.
