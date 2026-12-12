# Evaluation: how accurate is the NDA reviewer?

## What I tested
I tested how accurately my NDA reviewer reads non-disclosure agreements. The reviewer uses Claude to read an NDA and decide, for five statements that match positions in my NDA playbook (such as whether the NDA has a non-solicit or requires return of information on termination), whether the NDA supports the statement, contradicts it, or does not mention it. I compared its answers with a published answer key to get a score, then used the mistakes to improve the instructions.

## Test set
- 20 real NDAs from ContractNLI (Koreeda and Manning, 2021; CC BY 4.0), with answers by the dataset's annotators (a researcher and two crowd workers, not lawyers).
- 15 used for development; 5 held out and not examined until the final test.
- The 5 statements:
    1. Return of confidential information: "Receiving Party shall destroy or return some Confidential Information upon the termination of Agreement." (Return or destroy: carve-out for automatic backups and legal-hold copies.)
    2. Permissible development of similar information: "Receiving Party may independently develop information similar to Confidential Information." (Exclusions: independently developed information.)
    3. Permissible post-agreement possession: "Receiving Party may retain some Confidential Information even after the return or destruction of Confidential Information." (Return or destroy.)
    4. Inclusion of verbally conveyed information: "Confidential Information may include verbally conveyed information." (Definition of confidential information: no written confirmation of oral disclosures.)
    5. "No solicitation": "Receiving Party shall not solicit some of Disclosing Party's representatives." (Non-solicit: strike; fallback 12 months, limited to employees met through the deal.)

## Results
| Run | Model | Prompt | NDAs | Accuracy |
|---|---|---|---|---|
| Baseline | Haiku | v1 | 15 development | 72% |
| Repeat of baseline | Haiku | v1 | 15 development | 74.7% |
| Improved instructions | Haiku | v2 | 15 development | 86.7% |
| Held-out check | Haiku | v1 | 5 held out | 68% |
| Held-out check | Haiku | v2 | 5 held out | 88% |
| Larger model | Sonnet | v2 | 15 development | 92% |

## Consistency
I ran the baseline twice with nothing changed (Haiku, prompt version 1, the same 15 NDAs). The overall score moved from 72% to 75%, and 6 of 75 individual answers changed. I will treat about 6 answers as the noise level, so a later difference smaller than that could be chance. By that standard, prompy version 2's gain (11 answers) is real, while Sonnet's lead over Haiku (4 answers) is not clearly meaningful.

## What the mistakes taught me
I studied four of the reviewer's mistakes and sorted each into one of three kinds: (A) Claude was wrong, (B)the answer key was wrong or arguable, or (C) my instructions were unclear. Two were kind C, one was kind B, and one was kind A.

- **Kind C, NDA 4 (Return of confidential information):** the NDA requires return on request, not upon termination. The annotators answered NotMentioned; Claude answered Entailment. My instructions never said how strictly to read the statement's conditions.
- **Kind C, NDA 18 (Permissible post-agreement possession):** the NDA is silent on keeping copies. The annotators answered NotMentioned; Claude answered Contradiction, wrongly inferring from the duty to return that keeping copies was prohibited.
- **Kind B, NDA 21 (Permissible development):** the NDA has no exclusions or development language at all. The answer key said Entailment, which is wrong; Claude said NotMentioned, which is correct. On this NDA, the key looked wrong or questionable on 3 of its 5 statements.
- **Kind A, NDA 21 (Verbally conveyed information):** the NDA defines confidential information as information disclosed "in writing, orally or by any other means." The key correctly said Entailment; Claude missed it and said NotMentioned.

**What I changed in version 2:** only the kind C mistakes can be fixed with better instructions. I tightened Entailment to mean the NDA clearly supports the statement as worded, including its conditions, so a related but different point is not enough. I also made clear that silence means NotMentioned, and that the reviewer should not infer the opposite from other clauses.

**Result and trade-off:** the two return statements went from 8 to 15 of 15. But permissible development fell from 14 to 9 of 15. Most NDAs do not say a party "may independently develop" similar information; instead, they exclude independently developed information from confidentiality. The annotators count that exclusion as support, while my stricter wording led Claude to treat it as a related but different point. The same rule that stopped Claude over-reading return clauses made it under-read development exclusions. A future version should state that such an exclusion counts as support, tested on NDAs I have not examined.

## Choosing a model
I ran the same test (prompt version 2, the same 15 NDAs) with a larger model, Claude Sonnet, and compared it with Haiku.

| | Haiku | Sonnet |
|---|---|---|
| Accuracy | 87% (65 of 75) | 92% (69 of 75) |
| Cost of this run | about $0.012 | about $0.146 |
| Estimated cost per 1,000 NDAs | about $0.81 | about $9.72 |
| Weakest statement | Permissible development (9 of 15) | Verbally conveyed information (12 of 15) |

The accuracy difference (4 answers) is below my noise level of about 6, and Sonnet costs about 12 times as much. The kind of error matters too: Haiku's misses mostly cause over-flagging (reporting the independent development exclusion as missing), which a lawyer quickly catches, while Sonnet missed a non-solicit on one NDA. With human review built in, I would use Haiku, rerun this test whenever a new model is released, and revisit the choice if the permissible development errors become a burden.

## Limits
- **Small sample.** The test uses 20 NDAs: 15 for development and 5 held out. The held-out check rests on only 25 answers, so it is supporting evidence, not proof.
- **The answer key was made by trained annotators, not lawyers.** The ContractNLI paper does not report how often its annotators agreed with each other, and on one NDA I found the key wrong or questionable on 3 of 5 statements. Part of any score reflects errors in the key, not only in Claude.
- **One dataset.** All 20 NDAs come from ContractNLI. Results may differ on other kinds of NDAs, such as Fernway's own paper.
- **Reading accuracy, not playbook judgment.** The five statements test whether the reviewer reads what an NDA says. They do not test whether it applies my playbook correctly (severity, escalation, or whether a lawyer is needed), which is what my full NDA review does.
- **Results vary between runs.** With nothing changed, 6 of 75 answers changed between two runs. Differences smaller than that may be chance.
- **One improvement cycle.** Version 2 was written after studying only four mistakes, and it made one statement worse (permissible development), which I have not yet fixed.

## What I would do next
- **Fix the trade-off in version 3.** Add a rule that an exclusion for independently developed information counts as support, then test it on NDAs I have not examined, to confirm it restores permissible development without undoing the gains on the return statements.
- **Test on more NDAs, more than once.** Expand to 50 or more NDAs and run each version several times, so the noise level and the held-out results are more reliable.
- **Test my full playbook review.** Build a small answer key of my own, a set of NDAs reviewed by a lawyer against my Fernway playbook, and use it to evaluate `review_nda.py`: issues found, severity, and whether a lawyer is needed.
- **Rerun on every new model.** Keep this test as a check to run before switching models, so any change in accuracy or cost is measured rather than assumed.
