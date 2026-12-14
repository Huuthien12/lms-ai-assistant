# Agent V2 decision policy

## Evidence classes

- `reliable` assessment evidence is admitted only by `assess_question` after the existing reviewed item, canonical topic, verified source ID/version/hash/page, and fingerprint checks. Distinct coverage is deduplicated by assessment item. Assessed topic mastery remains unknown until the existing five-distinct-item policy is met.
- `unverified` quiz results and Flashcard ratings form practice evidence. They can influence recommendations but do not enter assessed mastery. Invalid item records are excluded from mistake inference.
- Activity timestamps are reported only when stored. Missing activity recency remains `null`; no study duration or behavior is imputed.

## Mistake and profile rules

A single wrong response is reported as insufficient evidence. A repeated same-question error is a pattern observation, not a psychological diagnosis. Topic/stem keyword categories are provisional labels; source evidence is returned with the analysis. Practice accuracy is reported separately and only used as a low-practice signal after at least two distinct practice questions and below 60% observed accuracy.

## Priority heuristics

The planner annotates existing tasks with transparent provisional priorities: repeated same-item mistakes 90, reliable low assessed mastery 85, a related-concept Quiz support task ranks ten points below its triggering need, low practice performance 70, one observed wrong response 60, insufficient assessment evidence 50, and introductory curriculum progression 30. These ranks are deterministic engineering heuristics, not empirically validated weights. They do not alter assessment eligibility or task lifecycle.

## Source and activity selection

Quiz tasks are added only when exact-course curated questions match the topic through the existing canonical resolver and their document/version/hash bindings match current ACTIVE publications. A missing match leaves the existing Tutor/material alternative in place. Flashcard tasks retain stable curated IDs and prioritize a matching AGAIN/HARD card when its persisted review receipt identifies that card. No due-date scheduling is inferred because the current schema has no due date policy. Catalog parent links are related-concept navigation links, not official prerequisites.
