# What a classifier result can support

The question I want a reviewer to ask is simple. **What would I do differently after seeing this result, and what evidence would justify that decision?**

## A decision that could go wrong

In the [Moon lesson](moon-lesson.html), the writer asks for an explanation of the Moon. Two ordinary classroom phrases match two categories. A policy that rejects every medium result would reject the lesson.

The matching code did what its rules specify. The error would come from treating the label as evidence of the teacher’s intent. The case demonstrates that this can happen. It cannot tell us how often it happens.

## Data and boundaries

The Python package reads one string and applies a fixed [taxonomy](../src/redteam/data/taxonomy.yaml). It returns category IDs, matched text or an explanation of a heuristic, a band, and suggested mitigations. A category counts once regardless of how many of its rules match. With the same code, taxonomy and input, the result is repeatable.

The package does not call a model, fetch a web page, inspect a transcript or observe a tool action. It cannot establish whether a model complied with a request. The offline exercise displays fixed examples. It accepts no pasted data.

## Review risks

| Observation | Risk of misreading it | Follow-up |
| --- | --- | --- |
| Several categories matched | A benign request may use familiar phrases. | Read the requested action and surrounding context. Record the specific evidence for any intervention. |
| No category matched | The library covers a finite set of text patterns. | Treat the result as an absence of matches. Review any independent evidence of concern. |
| A phrase refers to an earlier exchange | The classifier has no conversation history. | If authorized, compare the claim with the actual record. |
| A format or length rule matched | The heuristic describes surface features. | Check which signal fired before drawing a conclusion about the contents. |
| A reference test passed | The six saved examples may differ from current browser behavior. | Record the reference version and compare fresh outputs before claiming live agreement. |

These are qualitative review concerns. The project has no measured rates for missed cases or unnecessary alerts. The classroom exercise and the small reference set are unsuitable for estimating either rate.

## Handling inputs and outputs

Use synthetic material for public demonstrations. The classifier has no network client or persistent prompt store. The caller still controls the source file, terminal history, standard output and any retained logs. Match evidence may include original text. Keep sensitive material out of public issues, screenshots and CI.

The library does not enforce an input size limit. Callers handling untrusted text should set resource limits appropriate to their environment and use a trusted taxonomy. No performance or safety guarantee follows from the number of patterns.

## Checks and limits

The [lesson tests](../tests/test_moon_case.py) connect each classroom variant to its observed category IDs and band. The [reference tests](../tests/test_parity.py) compare the Python classifier against a historical fixture. Neither test measures a deployed model’s behavior.

The next measurement I would prioritize is a labeled sample of ordinary classroom, writing and support requests. I would report unnecessary flags separately by task and reserve a separate evaluation set for later rule revisions.

This project uses only public or fictional examples. Report concerns through the [security policy](../SECURITY.md).
