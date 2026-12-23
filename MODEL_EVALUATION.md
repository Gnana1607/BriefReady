# BriefReady — model and evidence evaluation note

## What the baseline is for

The included TF-IDF + Linear SVM pipeline is an advisory ambiguity-warning baseline. It is not the requirements extraction engine, it does not approve requirements, and it has not been validated as a production classifier for informal client messages. In the application, its prediction is shown only as a manual-review signal; it does not override source-stated status.

## Formal requirements / user-story experiment

Dataset sizes used in the recorded experiment:

| Dataset | Records |
|---|---:|
| PURE | 6,725 |
| User Stories | 1,680 |
| Total | 8,405 |

Five-fold source-document grouped cross-validation results:

| Dataset | Model | Accuracy | Ambiguous-class F1 |
|---|---|---:|---:|
| PURE | Linear SVM | 89.00% | 88.72% |
| User Stories | Linear SVM | 87.08% | 88.54% |

Grouped splitting was selected to reduce leakage between requirements originating from the same source document. Random-split results were higher (ambiguous F1 0.907 on PURE and 0.891 on User Stories) but are not the primary reported results because grouped evaluation is more conservative.

## Informal-request annotation pilot

A pilot workbook contains 30 synthetic informal project requests and 186 candidate annotation rows. The annotations were AI-generated drafts and were not independently human-reviewed as a gold-standard dataset. Therefore, no accuracy, precision, recall or F1 claim should be made from this pilot.

## External evaluation context

Requirements quality research repeatedly discusses ambiguity, completeness, consistency and correctness. Recent work on automated requirements elicitation also identifies a gap between extracting/structuring information and reliably consolidating and validating it with stakeholders. These findings motivate BriefReady's human-review and evidence-traceability workflow; they do not establish that BriefReady itself improves project outcomes.

## Limitations and next evaluation steps

1. Build an independently human-annotated dataset of real or carefully anonymised informal client requests, with annotator guidelines and adjudication.
2. Measure extraction coverage, evidence-quote validity, ambiguity-warning precision/recall, missing-question usefulness and reviewer agreement separately.
3. Use source-grouped train/validation/test splits and report class balance, confidence intervals and per-domain performance.
4. Run a blinded user study with freelancers or small teams; measure time to produce an approved brief, clarification quality and omitted/unsupported requirements.
5. Keep stakeholder approval as an explicit human decision. Do not treat model confidence or lexical overlap as proof of intent.

## Interpretation

The reported SVM results support a narrow baseline experiment on formal requirements and user stories. They do not prove performance on informal client messages, semantic understanding, complete elicitation or real-world project success.
