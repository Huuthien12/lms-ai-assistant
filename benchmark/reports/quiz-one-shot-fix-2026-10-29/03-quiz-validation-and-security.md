# Quiz validation and security

The grounded Quiz contract requires a non-empty `questions` list; each question is an `mcq` with four distinct options `A`, `B`, `C`, `D`, a valid `correct_option_id`, an explanation, and the exact `evidence_id`/`answer_span_id` selected by the service. The correct option text must exactly match the verified span.

The fixture now provides that contract. The service still rejects malformed options, invalid answer keys, mismatched evidence/span bindings, non-A-D evidence-first questions, and ungrounded answers.

The public Quiz projection remains responsible for excluding `correct_option_id`, explanations, and other trusted grading material. Server-side grading, owner/course authorization, ACTIVE chapter validation, and invalid-chapter HTTP 422 behavior were not modified.

An in-process `QuizService.validate_and_parse_quiz` smoke test accepted a valid A-D payload with matching source/evidence/span bindings.
