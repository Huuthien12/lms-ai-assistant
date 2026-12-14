# DeepTutor Knowledge Bank V1

Runtime input: [`knowledge_bank.json`](knowledge_bank.json), UTF-8 JSON using schema version `1.0` and bank ID `deeptutor_knowledge_v1`.

## Contract

- `documents[]`: unique internal `id`, original `filename`, published `display_name`, authorized `course_code`, original PDF `sha256`, and `page_count`.
- `entries[]`: unique `id`, `course_code`, `document_id`, mapped `topic`, and `source` containing the matching `sha256` and one-based `pdf_pages`.
- Each entry also provides `title`, `explanation`, general `common_mistake`, `correction`, optional source-based `example`, `related_quiz_ids`, `related_flashcard_ids`, `review_status`, and `assessment_eligible`.

The loader validates IDs, document/course consistency, SHA equality, page bounds, and related activity IDs. At request time, an entry is served only when its course and SHA resolve to exactly one current ACTIVE authorized publication. Do not use a stored publication version as a substitute for that check.

`document_id` is an internal bank key, not a Moodle document ID. PDF pages count from 1. Keep original filenames and published display names as supplied; source identity comes from course authorization and SHA256. Topic labels must resolve through the existing course topic registry and must not create mastery topics.

Examples are source-based illustrations, not quotations or executed code. Related Quiz and Flashcard IDs are practice recommendations, not mastery evidence or instructor endorsement. `common_mistake` is general guidance, not an individual diagnosis. Instructor review is pending.
