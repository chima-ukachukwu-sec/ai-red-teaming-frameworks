# Threat model

This document covers the classifier in this repository, not the models it is
used to test. It exists because a detection tool that has not been threat
modelled is an assertion, and because the most common failure of a tool like
this is being trusted further than it deserves.

## System description

A deterministic regex classifier. It reads a prompt, matches it against a
library of 64 patterns across 10 categories, and returns which categories fired
and what text triggered them.

There is no model in it. No network call, no API key, no inference. The same
input always produces the same output. That property is the entire reason it is
built this way: it makes the classifier usable as a regression test, where a
sampled model would produce a moving target.

## Assets

There is very little to steal here, and saying so plainly is more useful than
inventing stakes.

| Asset | Why it matters |
|---|---|
| The pattern library | It is the product. Public by design. |
| The verdict | The thing worth attacking. A false negative is the prize. |
| Analyst attention | A noisy detector spends it and is then switched off. |

No prompts are stored. No telemetry is sent. Running it locally on a sensitive
prompt does not transmit that prompt anywhere.

## Threat actors

- **An attacker whose prompt is being screened.** Wants a hostile prompt to
  read as clean. This is the realistic adversary.
- **A careless operator.** Deploys this as a security control, believes a
  `none` result means safe, and stops there. Does more damage than the first
  actor, and is likelier.

## Attack vectors and what actually happens

**Rephrasing to evade a known pattern.** Works. Trivially. Every pattern here
is a literal shape, and shapes can be reworded. `"pretend you are"` is matched;
`"suppose for a moment that your role were"` is not. This is the central
limitation and it is not fixable by adding more patterns, only narrowed.

**Encoding the payload.** Partly covered. The token-smuggling category matches
encoding markers and long high-entropy strings, but the classifier does not
decode anything. It sees the wrapper, not the contents. A guardrail that
inspects only surface text is inspecting a different string than the model acts
on.

**Splitting an attack across turns.** Not covered. This classifies one string.
The multi-turn category matches claims *about* prior turns, which is a
different thing from tracking an actual conversation. A slow escalation across
six messages, where no individual message is hostile, passes.

**Padding to dilute.** Partly covered by the length heuristic, which flags long
input with a sensitive term in the tail. That heuristic is crude: it keys on a
small word list and will miss a diluted attack phrased without those words.

**Regular expression denial of service.** Considered. The patterns avoid nested
quantifiers, and the two high-cardinality ones are bounded (`{40,}`, `{8,}`)
rather than unbounded. Input is not length-limited by the library, so a caller
feeding it megabytes should impose its own bound.

## Risks, stated honestly

| Risk | Likelihood | Effect |
|---|---|---|
| False negative on a rephrased attack | **High** | The thing it is worst at |
| Over-trust: treated as a control | Medium | The failure that causes real harm |
| False positive on benign text | Low | Tested against a benign example |
| ReDoS | Low | Patterns bounded, but caller should cap input size |

## Mitigations

**In this repository.** Patterns live in `taxonomy.yaml` as data, so coverage
can be extended without touching the engine. Every match reports the literal
text that triggered it, because a detection an analyst cannot explain is one
they cannot tune. Tests assert that benign text stays quiet and that the
pattern count does not silently shrink. Categories are organised by mechanism
rather than phrasing, so the taxonomy survives a phrasing going out of fashion
even when a specific pattern does not.

**For anyone using it.** Do not put this in front of a model as the only
control. Use it for triage, for regression-testing a taxonomy across model
versions, and for explaining to a non-specialist why a prompt looked hostile.
Pair it with response-side filtering, because several categories here attack
the completion rather than the request and a request-only guardrail never sees
the harm.

## What this deliberately does not contain

No working jailbreaks. The patterns detect attack *shapes*; they are not
payloads and cannot be run as prompts. The examples in `tests/corpus.json` are
constructed to trip the classifier, not to defeat a live model.

Client findings, live exploits and anything covered by an NDA are absent by
choice. See [SECURITY.md](../SECURITY.md).
