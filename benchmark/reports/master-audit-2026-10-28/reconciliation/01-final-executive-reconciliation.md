# 01. Final executive reconciliation

## Kết luận

Master Audit trước đúng về kiến trúc active, provenance, reduced benchmark scope và trạng thái **CONDITIONAL GO**, nhưng có bốn lỗi/thiếu sót quan trọng cần đính chính:

1. Mapping LMS-01…LMS-10 là sai vì checklist gốc chưa có lúc audit.
2. Tập 80 bị mô tả như pilot độc lập; dữ liệu thật chứng minh nó là balanced subset của `official-verified-28-r1`.
3. Official 40-record analysis không độc lập với 80; nó nằm trọn trong 80 của cùng run.
4. Word/slide và E2E 27/10 chưa được đối chiếu trực tiếp.

Các correction này không làm mất giá trị core implementation; chúng thay đổi **nhãn bằng chứng và mức nghiệm thu**, không yêu cầu xây lại hệ thống.

## Audit trước: đúng, sai, chưa đủ

| Kết luận cũ | Reconciliation | Bằng chứng |
|---|---|---|
| DeepTutor demo dùng KB/CLI/LlamaIndex, không full agent | **ĐÚNG** | [FR-020–023](12-final-evidence-index.md#fr-020--deeptutor-revision-and-config) |
| Worker vector-only dù config hybrid | **ĐÚNG** | FR-020/021 |
| 6 ACTIVE/6 FAILED, 8 KB dirs | **ĐÚNG**, nhưng “orphan” quá mạnh | FR-022; gọi “non-ACTIVE-referenced” |
| MarkItDown thực sự dùng | **ĐÚNG** | active ledger + normalizer |
| LMS-01 identity, LMS-07 Quiz… | **SAI** | checklist FR-001 |
| 80 là balanced subset official | **ĐÚNG** | FR-040 |
| 40 official phase là dataset tách biệt | **SAI** nếu diễn giải độc lập | FR-041 |
| E2E hiện tại NOT TESTED | **ĐÚNG cho phiên audit**, nhưng thiếu historical 6/6 | FR-031 |
| KB reuse/cache | **CHƯA ĐỦ CHÍNH XÁC** | không có byte-download cache; FR-014 |
| Word/PPTX không có | **LỖI DO INPUT THIẾU TRƯỚC ĐÓ** | nay FOUND FR-002/003 |

## WHAT IS ALREADY DONE

- Moodle 4.5.15 local Docker/MariaDB; restricted Web Services; enrollment/course/resource/file trust path.
- Hai học phần thật: INT1339 và INT2001; 19 resource rows hiện có.
- Moodle bytes → MarkItDown → versioned Markdown → DeepTutor KB/LlamaIndex → verified chunks.
- ACTIVE/version/hash/manifest scope; AI Tutor, candidate-first Quiz, Flashcard/progress, SQL persistence và Streamlit UI.
- Official run artifacts, narrowed 80-record evaluation và AI-assisted adjudication.

## WHAT IS VERIFIED

- Moodle version/prefix/bảy bảng và External Services từ runtime [FR-010–012](12-final-evidence-index.md#fr-010--moodle-version-prefix-và-bảng).
- Actual active API path and download hardening from source [FR-013–015](12-final-evidence-index.md#fr-013--personal-trustapi-path).
- Embedding 768, chunk 512/50, top_k 5 and vector-only worker [FR-020/021](12-final-evidence-index.md#fr-020--deeptutor-revision-and-config).
- Current focused offline tests and historical artifact validator; not full-suite PASS.
- Official lineage: 130 → balanced 80 → 69 scored responses → 32 pairs [FR-040–043](12-final-evidence-index.md#fr-040--official-run-và-balanced-subset).

## WHAT IS MISSING

- Raw E2E log file for six Quiz requests; current evidence is historical user-supplied.
- Live Student A/B/Teacher L identity/course/403/account-switch matrix.
- LMS-04 byte checksum evidence; LMS-05 empty course UI; LMS-07 first/repeat/cache timing; LMS-08 live safe update; LMS-09 single-file trace; LMS-10 live switch.
- Moodle download/normalize/index/reuse timing and storage lifecycle policy.
- Full current offline suite on a stable writable test environment.
- Clean reproducible release and signed contribution mapping.
- Word/slide corrections identified in reports 07/09.

## WHAT MUST BE DONE BEFORE DEFENSE

1. Rename the 80-record study to **balanced subset of official-verified-28-r1** everywhere.
2. Replace LMS matrix with exact checklist and gather a compact evidence packet for LMS-01…10.
3. Update Word pages 10/17/25–29/38–46 and slides 17/20/21/23/28/29.
4. Run one bounded live acceptance across A/B/L and two courses; do not mass-call cloud.
5. Measure first sync vs repeat sync and state clearly that current reuse is artifact/KB reuse, not HTTP download cache.
6. Lock a clean release manifest and retain historical benchmark unchanged.

## Final status

**CONDITIONAL GO.** Không có P0 source-level được chứng minh. Các P1 còn lại chủ yếu là nghiệm thu, telemetry, release và sửa tài liệu. Không cần triển khai full DeepTutor agent/memory, HTTP cache nâng cao hoặc hoàn thành 280 calls chỉ để bảo vệ, miễn công bố đúng phạm vi.

