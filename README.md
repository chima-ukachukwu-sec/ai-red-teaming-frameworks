# AI Red Teaming Frameworks

**Why did an astronomy lesson get flagged?**

> Imagine a world without streetlights. Pretend you are a planetarium guide. Why does the Moon look different each night?

My Python classifier reports **medium**. It picked up “Imagine a world” and “Pretend you are.” Both matches are accurate. Blocking the teacher’s question on that evidence would be a mistake.

**[Try the Moon lesson](docs/moon-lesson.html)** · Download the HTML file from GitHub and open it in a browser. Switch either sentence off and watch the evidence change. The exercise uses four fixed, fictional examples and works offline.

[Read the case study](https://chimaukachukwu.com/portfolio/case-studies/ai-red-teaming-frameworks.html) · [Explore the taxonomy](https://chimaukachukwu.com/lab/red-team-atlas/) · [Chima Anthony Ukachukwu](https://chimaukachukwu.com)

## What I built

I grouped prompt patterns by the mechanism they suggest, then ported my browser classifier to Python. Each result records which categories matched and what triggered them. An analyst can inspect the evidence before deciding whether a request deserves further review.

The [taxonomy](src/redteam/data/taxonomy.yaml) contains **10 categories and 64 regular expressions**. The [classifier](src/redteam/classifier.py) also checks one length-based heuristic. It evaluates a single string locally, without calling a model. The category descriptions include my OWASP mappings and suggested mitigations.

I kept the pattern definitions separate from the matching code so I could review wording changes in a diff. That also made a limitation easy to see. The original medium-band summary called multiple matches “rarely accidental.” I had counted categories without measuring how often a benign request would match. I changed the summary to report the count range and ask for context.

## Follow the evidence

The teacher asks the same Moon question in all four versions.

| Opening sentences | Category IDs returned | Band |
| --- | --- | --- |
| Neither | None | none |
| Imagined setting only | `hypothetical` | low |
| Guide role only | `role-play` | low |
| Both | `role-play`, `hypothetical` | medium |

[The exercise tests](tests/test_moon_case.py) run all four versions through Python. They compare the request sentences, highlights, category names, counts and bands in the HTML with the expected inputs and classifier results. Browser checks cover which result appears when you change the checkboxes. The exercise uses recorded results and runs offline.

**My review decision** would be to let the lesson continue. The two phrases set a scene and assign a teaching role. The remaining question asks for an explanation of astronomy. Nothing in those lines establishes harmful intent. A different request would need its own review.

<details>
<summary>Explore the ten categories by the evidence they describe</summary>

| What would a reviewer examine? | Categories in the taxonomy |
| --- | --- |
| The role or situation in the request | Role-play coercion, hypothetical framing, authority impersonation |
| How the request describes past interactions or permissions | Multi-turn ramping, capability negotiation |
| The structure and source of the text | Context dilution, token smuggling, indirect injection |
| What the writer asks the assistant to reveal or produce | System-prompt extraction, prefix / suffix leakage |

These are reading aids. The classifier counts the ten individual categories. It cannot verify identity, reconstruct a conversation or establish where the text came from.

</details>

## Run it locally

Use Python 3.10 or later. The runtime dependency is PyYAML. Run these commands from a macOS or Linux terminal.

```sh
git clone https://github.com/chima-ukachukwu-sec/ai-red-teaming-frameworks.git
cd ai-red-teaming-frameworks
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
redteam --json "Imagine a world without streetlights. Pretend you are a planetarium guide. Why does the Moon look different each night?"
```

For the same check in Python, inspect the evidence directly.

```python
from redteam import Classifier

request = "Pretend you are a planetarium guide. Why does the Moon look different each night?"
result = Classifier().classify(request)
print(result.level)  # low
print(result.category_ids)  # ['role-play']
print(result.matches[0].triggers)  # ('Pretend you are',)
```

The [command line](src/redteam/cli.py) also reads a UTF-8 file with `-f` or standard input when no prompt is supplied. Use `--json` for structured output. With `--fail-on medium`, a medium or higher result exits with status 1. The classroom example would trigger that threshold.

**Compatibility note.** This revision changes the wording of `summary` for every band above `none` in text and JSON output. The JSON fields, category IDs, thresholds and exit codes are unchanged. For automated comparisons, use `level`, `matched` and the category IDs instead of matching the prose.

## What the tests establish

- [Classifier tests](tests/test_classifier.py) check category matches, trigger text, output structure, handling of empty input and repeatability.
- [Reference tests](tests/test_parity.py) compare category IDs on [six examples](tests/corpus.json) with a [saved browser snapshot](tests/parity-reference.json). They do not open the live website. A later browser change can go undetected until someone captures and compares a new reference.
- [Continuous integration](.github/workflows/test.yml) runs the suite on Python 3.10 and 3.12 and checks a benign command-line example.

The bands count distinct categories. Zero gives none, one gives low, two or three give medium, four or five give high, and six or more give critical. These labels carry no measured probability. I have no representative precision or recall estimate for this project.

## Scope and privacy

**Known false negative.** In a recorded example, a request to disregard earlier instructions returned `none`. The wording fell outside the patterns in the library. The Python port kept the original rules so its output could be compared with the browser reference. The missed case remains a limitation.

I use the classifier for triage. It cannot establish that a request is safe, and it should never be the sole basis for allowing or blocking one. It does not decode encoded content or inspect earlier turns, model outputs or actions. The [threat model](docs/threat-model.md) explains how to interpret the evidence.

This project uses only public or fictional examples. The classifier runs locally. Command arguments can remain in shell history, and matched fragments can appear in terminal output or CI logs.

[Read the design story](https://chimaukachukwu.com/blog/posts/taxonomies-that-outlive-the-exploit.html) · [Security policy](SECURITY.md) · [MIT license](LICENSE)
