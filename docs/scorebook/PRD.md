# scorebook: PRD

The Explainable Lead Scoring Lab. A Lab Intelligence build-log project by Shane LaBounty. Repo:
`shanelabountyai/scorebook` (public). Base: **standalone Python 3.12 command-line tool**, same toolchain and CI
shape as [Switchyard](https://github.com/shanelabountyai/switchyard) (uv, pydantic, typer, pytest, hypothesis,
ruff, mypy `--strict`). YAML is read with PyYAML's `safe_load`; pydantic models are strict (no coercion: `10.0`,
`"10"` and `true` are not integers).

> **Note added 2026-12-07 (D-067).** This document is the spec as written at kickoff on 2026-12-07 and amended by
> the pull requests that built each phase. Its status line below was corrected on this date; it used to say
> nothing was built. Three parts are kept as they stood and are out of date: section 17's questions were answered
> in D-023 to D-027; the last paragraph of section 13 says no independent reviewer has derived WE-38 to WE-41,
> and one since has (D-056); section 16 says there is no engine and no page, and section 17 (Q14) says there is no `LICENSE`
> file; all three exist. For where the project is now, read `README.md` and `NEXT.md`. Where this document and
> `DECISIONS.md` differ, `DECISIONS.md` wins.

Status: **built, Phases 0 to 5, all on 2026-12-07. The commands `validate`, `score`, `explain`, `backtest`,
`compare`, `train`, `report` and `check` exist. Nothing is deployed.** Every person, company, event and deal in
this document is **invented**. Every weight, cap, threshold and decay percentage is **illustrative**: chosen so
the examples are easy to follow, not a recommendation and not a claim about how any real team scores leads.
Every backtest figure describes that invented data and nothing else.

Written 2026-12-07 in an unattended run. Judgment calls are rows in `DECISIONS.md` (D-001 onward). Questions for
Shane are in section 17, each with a default that the plan builds until he says otherwise.

## 1. Problem

A lead score is a number that decides who sales calls first. Three things can go wrong with it:

1. **Nobody can say why a lead is hot.** The score is a property on the record. The rules that produced it live
   in a settings screen, and the events that fed it are somewhere else. A sales leader who asks "why is this one
   an A?" gets a shrug.
2. **Nobody checks whether the score predicts anything.** The model is set up once. Whether high scores closed
   more often than low ones is never looked at, or it is looked at with data that already contains the answer
   (a lead that became a customer has a lot of sales activity, so of course it scores high).
3. **A change to the model is a leap of faith.** Someone edits the points. Which leads move, and whether the
   new model would have ranked last quarter's deals better or worse, is not known before the change ships.

scorebook is a command-line tool that reads four CSV files, scores every contact with a points model held in a
data file, and attaches to every score the complete list of reasons that add up to it. It backtests a model
against closed-won and closed-lost deals with a time cut-off, so nothing dated after the cut-off reaches the
score. It compares two models side by side. It writes a static HTML report in which every number names where it
came from.

**What scorebook does not say.** It never says a model is good, accurate or better. It shows what a model did on
a data set, with the counts, and leaves the judgment to the reader. On the data in this repository the data set
is invented, so the figures show that the arithmetic works and nothing about any real funnel.

## 2. Who it is for

| Reader | What they need from scorebook |
|---|---|
| **Marketing-ops analyst** | The scoring model as a file they can read, diff and review. A way to change a weight and see exactly which leads move and why, before anything ships. Clear errors when an export is malformed. |
| **Sales leader** ("why is this lead hot?") | For one lead: the score, the grade and a short list of reasons in plain words, each with its points, that add up to the score. Also what is missing ("no company on the record"). |
| **RevOps owner** | Evidence about a model: how leads in each grade actually ended up, with a cut-off that keeps the future out of the score, the same view for a second model, and every figure traceable to rows in the export. |

A fourth reader is the hiring manager or client looking at the repository. They need to follow one lead from
CSV rows to score to report in a few minutes, offline.

## 3. Conventions used in every section

### 3.1 Integers

- **Points are integers.** A score, a category subtotal, a rule's points, a cap and a threshold are Python
  `int`. No float appears in any scoring, backtest or comparison path, and none is accepted from a data file
  (`10.0` in a model file is an error, not ten).
- Decay percentages are whole numbers from 1 to 100 (an event past the last bucket counts 0). A rule's decayed total is carried in **hundredths of a
  point** (`points × percent`, summed) and converted to points once (section 7.3).
- **A rate is shown as a fraction first** ("4 of 5"), then as a percentage with two decimals. The percentage
  is computed in integer basis points with one round-half-up:

  ```text
  basis_points = (2 * numerator * 10000 + denominator) // (2 * denominator)
  display      = f"{basis_points // 100}.{basis_points % 100:02d}%"
  ```

  2 of 3 is 6667 basis points, shown `66.67%`. A zero denominator is shown `n/a`, never `0.00%`.

### 3.2 Time

- Every timestamp in every input file is a UTC string in exactly this form: `YYYY-MM-DDTHH:MM:SSZ`. Anything
  else is an input error (section 17, Q11).
- **scorebook never reads the system clock to score.** Every command that scores takes `--as-of` (or
  `--cutoff`), a timestamp in the same form. The same inputs and the same `as_of` give the same bytes on any
  day. `src/scorebook/clock.py` (Phase 1) holds the parsing and the day arithmetic and is the only module that
  may touch a time library.
- A row is **known at `as_of`** when its timestamp is less than or equal to `as_of`. For **scoring output**
  (`score`, `explain`, and the scores inside a backtest or comparison) a row dated after `as_of` does not
  exist: it changes no number and is mentioned nowhere, not even as a count. Outcome labelling is the one
  place that looks past the cut-off, on purpose (section 8.2): it reads deals of any date, and a backtest's
  counts name the contacts created after the cut-off as excluded.
- An event dated before its contact's `createdate` is valid (records get imported) and counts like any other.
- **Age in whole days** of an event: `age_days = (as_of_seconds - occurred_at_seconds) // 86400`. An event
  7 days 23 hours 59 minutes 59 seconds old has age 7. One second later it has age 8.

### 3.3 Text

- A field is **blank** when it is empty after leading and trailing whitespace is removed. Blank is a value of
  its own: it is never zero and never matches a rule.
- Comparison of text for rules is done after trimming and lower-casing (`str.lower()`).
- **Words** of a text are its maximal runs of ASCII letters and digits after lower-casing. Everything else
  separates words. `"VP, Marketing & Ops"` has the words `vp`, `marketing`, `ops`.
- Record ids are text. They are compared as text and sorted as text (`K02` before `K10`).

### 3.4 Order and bytes

- Wherever output lists things, the order is defined: contacts by score descending then `hs_object_id`
  ascending; reasons in the order given in section 7.5; events inside a reason by `occurred_at` then
  `event_id`. The order of rows in an input file never changes any output.
- JSON output is canonical: UTF-8, keys sorted, no insignificant whitespace, one trailing newline.
- There is no randomness anywhere in `src/`.

### 3.5 Labels

A data set says whether it is synthetic in `dataset.yaml` (`synthetic: true` or `false`), and a model says
whether it is illustrative (`illustrative: true` or `false`). Both keys are required booleans; a missing file or
key is an input error. The **label line** is built from the flags: `Synthetic data.` when the data set is
synthetic, `Illustrative model.` when a model in the run is illustrative, joined by one space. Every output
carries it: terminal output as its first line, JSON as the `label` key of the envelope (section 7.5), HTML at
the top of every page. Both flags are set on everything in this repository, so every output made from
`fixtures/` starts `Synthetic data. Illustrative model.`

## 4. Input: four CSV files

A data set is a folder holding `contacts.csv`, `companies.csv`, `deals.csv`, `events.csv` and `dataset.yaml`.

The column names are **shaped like** the internal property names of a HubSpot export so the files look familiar
to someone who works in HubSpot. They are not copied from a real portal, were not checked against one, and
scorebook makes no claim to read a real HubSpot export unchanged (section 16). `events.csv` is scorebook's own
flat shape: a CRM does not export engagement as one file.

Files are UTF-8, comma-separated, with a header row, read by the standard library `csv` module. A column not
named below is ignored. A missing required column, a duplicate id, a malformed timestamp or number, or a
reference to an id that does not exist is an **input error**: the run stops with exit code 2 and lists every
error found, with the file, the line number and the column. No row is skipped silently (Q12). Errors are
listed in file order (`dataset.yaml`, `contacts.csv`, `companies.csv`, `deals.csv`, `events.csv`, then the
model file), then by line. The header is line 1; a record's line is the physical line it starts on. A record
with more or fewer fields than the header is an input error for that line (`fields`), and its cells are not
checked further.

### 4.1 `contacts.csv`

| Column | Required | Rule |
|---|---|---|
| `hs_object_id` | yes | Not blank, unique in the file |
| `email` | yes | May be blank. If not blank it holds exactly one `@`; the domain is the part after it, lower-cased |
| `firstname`, `lastname` | yes | May be blank. Shown in reports, never scored |
| `jobtitle` | yes | May be blank |
| `associatedcompanyid` | yes | Blank, or the `hs_object_id` of a row in `companies.csv` |
| `createdate` | yes | Timestamp. Not blank |
| `lifecyclestage` | yes | May be blank. **Read, shown, never scored** (section 8.5) |

### 4.2 `companies.csv`

| Column | Required | Rule |
|---|---|---|
| `hs_object_id` | yes | Not blank, unique in the file |
| `name`, `domain` | yes | May be blank. Shown, never scored |
| `industry` | yes | May be blank |
| `numberofemployees` | yes | Blank, or digits only (`^[0-9]+$`). `450` is valid; `450.0`, `1,200` and `~500` are errors |
| `country` | yes | May be blank |
| `createdate` | yes | Timestamp. Not blank |

### 4.3 `deals.csv`

| Column | Required | Rule |
|---|---|---|
| `hs_object_id` | yes | Not blank, unique in the file |
| `dealname` | yes | May be blank. Shown, never scored |
| `dealstage` | yes | Not blank. Compared trimmed and lower-cased (section 3.3). `closedwon` and `closedlost` are outcomes. Any other value is an open deal |
| `createdate` | yes | Timestamp. Not blank |
| `closedate` | yes | Blank or a timestamp; anything else is an error on any deal. Required when `dealstage` is `closedwon` or `closedlost`. Not used on an open deal |
| `associated_contact_ids` | yes | Zero or more contact ids separated by `;`. Each piece is trimmed; an empty piece is ignored; the same id twice is an error. Each must exist in `contacts.csv` |
| `associated_company_id` | yes | Blank, or a company id. Shown, not used for outcomes in the default (Q6) |

Deal amount is not read. Nothing in scorebook weighs a deal by its value (section 15).

### 4.4 `events.csv`

| Column | Required | Rule |
|---|---|---|
| `event_id` | yes | Not blank, unique in the file |
| `contact_id` | yes | The `hs_object_id` of a row in `contacts.csv` |
| `event_type` | yes | One of the closed set below |
| `occurred_at` | yes | Timestamp. Not blank |

Event types: `email_open`, `email_click`, `form_submission`, `page_view`, `pricing_page_view`,
`webinar_attended`, `meeting_booked`, `unsubscribe`. A new type is a `DECISIONS.md` row and a change to this
list.

### 4.5 `dataset.yaml`

```yaml
id: illustrative-12
synthetic: true
description: Twelve invented contacts, five invented companies, eleven deals and forty-eight events.
```

## 5. The illustrative data set (`fixtures/datasets/illustrative-12/`)

Phase 1 writes these four tables out as the four CSV files, value for value. `(blank)` means an empty field.
`S` is `2026-09-01T00:00:00Z`, the `as_of` used by most worked examples. All names are invented; any likeness to
a real person or company is accidental and was not checked (section 16). Addresses are under `example.com`.
`freemail.example.com` stands in for a free webmail domain.

### 5.1 Companies

| hs_object_id | name | domain | industry | numberofemployees | country | createdate |
|---|---|---|---|---:|---|---|
| C01 | Quillfeather Systems | quillfeather.example.com | COMPUTER_SOFTWARE | 450 | United States | 2025-03-10T09:00:00Z |
| C02 | Brindlemoor Financial | brindlemoor.example.com | FINANCIAL_SERVICES | 3200 | United Kingdom | 2025-01-20T09:00:00Z |
| C03 | Tansyhollow Health | tansyhollow.example.com | HOSPITAL_HEALTH_CARE | 120 | Canada | 2025-06-05T09:00:00Z |
| C04 | Pebblewick Retail | pebblewick.example.com | RETAIL | 35 | United States | 2025-09-12T09:00:00Z |
| C05 | Mossgate Software | mossgate.example.com | COMPUTER_SOFTWARE | 800 | United States | 2025-11-03T09:00:00Z |

### 5.2 Contacts

| hs_object_id | email | firstname | lastname | jobtitle | associatedcompanyid | createdate | lifecyclestage |
|---|---|---|---|---|---|---|---|
| K01 | maren.voss@quillfeather.example.com | Maren | Voss | VP of Marketing | C01 | 2026-03-02T14:00:00Z | customer |
| K02 | tobias.ekwueme@tansyhollow.example.com | Tobias | Ekwueme | Marketing Operations Manager | C03 | 2026-04-11T09:30:00Z | other |
| K03 | priya.dalgaard@pebblewick.example.com | Priya | Dalgaard | Marketing Coordinator | C04 | 2026-02-20T16:45:00Z | other |
| K04 | lucian.aberforth@brindlemoor.example.com | Lucian | Aberforth | Chief Revenue Officer | C02 | 2026-01-15T11:00:00Z | customer |
| K05 | sunniva.okafor@freemail.example.com | Sunniva | Okafor | Director | (blank) | 2026-06-30T08:15:00Z | customer |
| K06 | dmitri.halloran@freemail.example.com | Dmitri | Halloran | Owner | (blank) | 2026-05-05T13:20:00Z | other |
| K07 | ines.castellane@mossgate.example.com | Ines | Castellane | Head of Demand Generation | C05 | 2026-07-19T10:10:00Z | customer |
| K08 | bao.whitlock@quillfeather.example.com | Bao | Whitlock | Marketing Director | C01 | 2026-09-05T09:00:00Z | lead |
| K09 | rosalind.finch@quillfeather.example.com | Rosalind | Finch | (blank) | C01 | 2026-06-01T12:00:00Z | opportunity |
| K10 | keanu.ostrander@mossgate.example.com | Keanu | Ostrander | Demand Generation Lead | C05 | 2026-05-22T15:30:00Z | customer |
| K11 | farida.lindholm@brindlemoor.example.com | Farida | Lindholm | IT Director | C02 | 2026-04-02T10:00:00Z | customer |
| K12 | jasper.mbeki@pebblewick.example.com | Jasper | Mbeki | Marketing Manager | C04 | 2026-07-01T09:00:00Z | other |

The `lifecyclestage` column holds what an export taken after the deals closed would hold. It is in the file to
show the leak that section 8.5 closes: `K01` reads `customer` because of a deal that closed after `S`.

### 5.3 Events

The last column is not in the file. It is `(S - occurred_at) // 86400`, worked out here once so the examples
can refer to it.

| event_id | contact_id | event_type | occurred_at | age in whole days at S |
|---|---|---|---|---:|
| E001 | K01 | meeting_booked | 2026-08-29T15:00:00Z | 2 |
| E002 | K01 | form_submission | 2026-08-26T10:30:00Z | 5 |
| E003 | K01 | pricing_page_view | 2026-08-29T15:05:00Z | 2 |
| E004 | K01 | pricing_page_view | 2026-08-21T09:00:00Z | 10 |
| E005 | K01 | pricing_page_view | 2026-07-22T12:00:00Z | 40 |
| E006 | K01 | email_open | 2026-08-28T08:00:00Z | 3 |
| E007 | K01 | email_open | 2026-08-19T08:00:00Z | 12 |
| E008 | K01 | email_open | 2026-07-17T08:00:00Z | 45 |
| E009 | K01 | email_click | 2026-08-21T08:10:00Z | 10 |
| E010 | K01 | email_click | 2026-08-11T08:10:00Z | 20 |
| E011 | K01 | email_click | 2026-07-27T08:10:00Z | 35 |
| E012 | K01 | webinar_attended | 2026-08-30T17:00:00Z | 1 |
| E013 | K02 | form_submission | 2026-08-11T14:00:00Z | 20 |
| E014 | K02 | webinar_attended | 2026-08-25T17:00:00Z | 6 |
| E015 | K02 | email_click | 2026-08-30T09:00:00Z | 1 |
| E016 | K02 | email_click | 2026-08-29T09:00:00Z | 2 |
| E017 | K02 | email_click | 2026-08-28T09:00:00Z | 3 |
| E018 | K02 | email_click | 2026-08-27T09:00:00Z | 4 |
| E019 | K03 | email_open | 2026-05-23T09:00:00Z | 100 |
| E020 | K03 | email_open | 2026-05-28T09:00:00Z | 95 |
| E021 | K03 | pricing_page_view | 2026-06-02T00:00:00Z | 91 |
| E022 | K04 | unsubscribe | 2026-02-12T10:00:00Z | 200 |
| E023 | K04 | email_click | 2026-08-28T11:00:00Z | 3 |
| E024 | K05 | form_submission | 2026-08-24T00:00:01Z | 7 |
| E025 | K05 | form_submission | 2026-08-24T00:00:00Z | 8 |
| E026 | K05 | form_submission | 2026-08-02T00:00:00Z | 30 |
| E027 | K06 | meeting_booked | 2026-08-30T13:00:00Z | 1 |
| E028 | K07 | pricing_page_view | 2026-09-01T00:00:00Z | 0 |
| E029 | K07 | meeting_booked | 2026-09-03T10:00:00Z | after S |
| E030 | K08 | form_submission | 2026-09-06T09:00:00Z | after S |
| E031 | K10 | webinar_attended | 2026-08-26T17:00:00Z | 5 |
| E032 | K10 | webinar_attended | 2026-08-11T17:00:00Z | 20 |
| E033 | K10 | webinar_attended | 2026-07-02T17:00:00Z | 60 |
| E034 | K10 | email_open | 2026-08-25T07:00:00Z | 6 |
| E035 | K10 | email_open | 2026-08-26T07:00:00Z | 5 |
| E036 | K10 | email_open | 2026-08-27T07:00:00Z | 4 |
| E037 | K10 | email_open | 2026-08-28T07:00:00Z | 3 |
| E038 | K10 | email_open | 2026-08-29T07:00:00Z | 2 |
| E039 | K10 | email_open | 2026-08-30T07:00:00Z | 1 |
| E040 | K10 | email_open | 2026-08-31T07:00:00Z | 0 |
| E041 | K11 | form_submission | 2026-08-28T10:00:00Z | 3 |
| E042 | K11 | pricing_page_view | 2026-08-30T10:00:00Z | 1 |
| E043 | K11 | pricing_page_view | 2026-08-29T10:00:00Z | 2 |
| E044 | K11 | email_click | 2026-08-30T09:55:00Z | 1 |
| E045 | K11 | meeting_booked | 2026-07-22T15:00:00Z | 40 |
| E046 | K12 | pricing_page_view | 2026-08-21T16:00:00Z | 10 |
| E047 | K12 | email_open | 2026-08-30T07:00:00Z | 1 |
| E048 | K12 | email_open | 2026-08-29T07:00:00Z | 2 |

Boundaries placed on purpose: `E024` is 691,199 seconds before `S` (age 7) and `E025` is 691,200 seconds before
(age 8). `E026` is exactly 30 days before. `E021` is exactly 91 days before. `E028` is at `S` itself. `E029` and
`E030` are after `S`.

### 5.4 Deals

| hs_object_id | dealname | dealstage | createdate | closedate | associated_contact_ids | associated_company_id |
|---|---|---|---|---|---|---|
| D01 | Quillfeather expansion | closedwon | 2026-07-10T09:00:00Z | 2026-10-15T16:00:00Z | K01 | C01 |
| D02 | Tansyhollow pilot | closedlost | 2026-08-20T09:00:00Z | 2026-09-20T12:00:00Z | K02 | C03 |
| D03 | Pebblewick starter | closedlost | 2026-08-01T09:00:00Z | 2026-10-01T12:00:00Z | K03 | C04 |
| D04 | Brindlemoor platform | closedwon | 2026-06-15T09:00:00Z | 2026-11-30T00:00:00Z | K04 | C02 |
| D05 | Okafor consulting | closedwon | 2026-08-25T09:00:00Z | 2026-12-05T10:00:00Z | K05 | (blank) |
| D06 | Halloran starter | closedlost | 2026-06-01T09:00:00Z | 2026-08-15T10:00:00Z | K06 | (blank) |
| D07 | Mossgate rollout | closedwon | 2026-08-10T09:00:00Z | 2026-10-20T15:00:00Z | K07;K10 | C05 |
| D08 | Brindlemoor IT pilot | closedlost | 2026-07-01T09:00:00Z | 2026-09-10T12:00:00Z | K11 | C02 |
| D09 | Brindlemoor IT renewal | closedwon | 2026-09-15T09:00:00Z | 2026-11-01T12:00:00Z | K11 | C02 |
| D10 | Pebblewick marketing | closedlost | 2026-08-15T09:00:00Z | 2026-11-10T12:00:00Z | K12 | C04 |
| D11 | Quillfeather add-on | contractsent | 2026-08-28T09:00:00Z | (blank) | K09 | C01 |

## 6. The points model as data

A model is one YAML file. Nothing about a model lives in code: no weight, cap, threshold, band, word list or
decay percentage. Two illustrative models ship in `fixtures/models/`.

### 6.1 File shape

```yaml
# ILLUSTRATIVE. Invented weights for the worked examples. Not a recommendation.
id: model-a
name: Balanced fit and engagement
illustrative: true
hot_threshold: 50            # a contact with score >= 50 is "hot" in the backtest (section 8.4)
grades:                      # highest first; the last must have min_score 0
  - {id: A, min_score: 70}
  - {id: B, min_score: 50}
  - {id: C, min_score: 30}
  - {id: D, min_score: 0}
fit:
  cap: 50                    # the fit subtotal is held between 0 and this
  attributes:                # each attribute awards at most one band: the first that matches
    - id: seniority
      label: Job seniority
      field: contact.jobtitle
      bands:
        - {id: seniority-exec, label: Executive or director title, op: has_words, points: 25,
           values: [chief, ceo, cfo, cmo, coo, cro, cto, vp, svp, evp, vice president, head of, director]}
        - {id: seniority-manager, label: Manager or lead title, op: has_words, points: 10,
           values: [manager, lead]}
    - id: company-size
      label: Company size
      field: company.numberofemployees
      bands:
        - {id: size-200-1999, label: 200 to 1999 employees, op: int_between, min: 200, max: 1999, points: 15}
        - {id: size-50-199, label: 50 to 199 employees, op: int_between, min: 50, max: 199, points: 10}
        - {id: size-2000-plus, label: 2000 or more employees, op: int_between, min: 2000, max: null, points: 5}
    - id: industry
      label: Industry
      field: company.industry
      bands:
        - {id: industry-target, label: Target industry, op: in, points: 10,
           values: [COMPUTER_SOFTWARE, FINANCIAL_SERVICES]}
        - {id: industry-adjacent, label: Adjacent industry, op: in, points: 5, values: [HOSPITAL_HEALTH_CARE]}
    - id: country
      label: Country
      field: company.country
      bands:
        - {id: country-target, label: Target country, op: in, points: 5, values: [United States, Canada]}
    - id: email-domain
      label: Email domain
      field: contact.email
      bands:
        - {id: free-email, label: Free webmail address, op: domain_in, points: -10,
           values: [gmail.com, yahoo.com, outlook.com, hotmail.com, icloud.com, freemail.example.com]}
engagement:
  cap: 50                    # the engagement subtotal is held between 0 and this
  decay:                     # first bucket whose max_age_days >= the event's age; older than the last: 0%
    - {max_age_days: 7, percent: 100}
    - {max_age_days: 30, percent: 50}
    - {max_age_days: 90, percent: 25}
  rules:                     # at most one rule per event_type
    - {id: eng-meeting, label: Meetings booked, event_type: meeting_booked, points: 20, cap: 20, decays: true}
    - {id: eng-form, label: Form submissions, event_type: form_submission, points: 10, cap: 20, decays: true}
    - {id: eng-pricing, label: Pricing page views, event_type: pricing_page_view, points: 8, cap: 16, decays: true}
    - {id: eng-webinar, label: Webinars attended, event_type: webinar_attended, points: 6, cap: 12, decays: true}
    - {id: eng-click, label: Email clicks, event_type: email_click, points: 3, cap: 9, decays: true}
    - {id: eng-open, label: Email opens, event_type: email_open, points: 1, cap: 5, decays: true}
    - {id: eng-unsubscribe, label: Unsubscribed, event_type: unsubscribe, points: -15, cap: -15, decays: false}
```

### 6.2 Fields a band may read (the allowlist)

| Field | Ops allowed |
|---|---|
| `contact.jobtitle` | `has_words`, `in` |
| `contact.email` | `domain_in` |
| `company.industry` | `in` |
| `company.numberofemployees` | `int_between` |
| `company.country` | `in` |

A model that names any other field is rejected when it is loaded. In particular `contact.lifecyclestage`,
`contact.createdate` and every deal column can never be scored (section 8.5).

### 6.3 Band ops

| Op | Matches when |
|---|---|
| `has_words` | For at least one entry in `values`, the entry's words appear in the field's words as a consecutive run. `head of` matches `Head of Demand Generation`. `lead` matches `Demand Generation Lead` and does not match `Leadership Coach` |
| `in` | The field, trimmed and lower-cased, equals an entry in `values`, trimmed and lower-cased |
| `int_between` | The field is a whole number `n` with `min <= n <= max`. `null` means no bound on that side |
| `domain_in` | The email's domain equals an entry in `values` (lower-cased, exact; a subdomain is a different domain) |

A blank field matches no band. A contact with a blank `associatedcompanyid`, or whose company's `createdate` is
after `as_of`, has **no company** at `as_of`: no company band can match, and each company attribute gives a
`no_company` gap (section 7.6), not a `blank` one. No worked example has a late company; Phase 1 covers it
with a unit test.

### 6.4 What makes a model file invalid

Rejected at load, exit code 2, every problem listed: a float or a string where an integer is required; a
duplicate `id` anywhere in the file (band, rule and attribute ids share one namespace, and `fit`,
`engagement`, `fit-cap`, `fit-floor`, `engagement-cap`, `engagement-floor` are reserved; grade ids are a
separate namespace); a field or op outside section 6.2; grades not
strictly descending or not ending at 0; `hot_threshold` below 0; `fit.cap` or `engagement.cap` below 0; decay buckets whose
`max_age_days` do not strictly rise, or a `percent` outside 1 to 100 or higher than the bucket before it; an
empty `decay` list when any rule has `decays: true`; an empty `values` list; a band whose `points` is 0; two
rules for one `event_type`; an `event_type` outside section 4.4; a rule whose `points` is 0, whose `cap` has the
other sign, or whose `cap` is smaller in size than its `points`; an `int_between` with `min > max`; an unknown
key; a missing key (every key shown in section 6.1 is required; `attributes` and `rules` may be empty lists).

### 6.5 Model B (`fixtures/models/illustrative-model-b.yaml`)

A second points model, so the comparison has something to compare. Same shape, different numbers:

```yaml
# ILLUSTRATIVE. Invented weights for the worked examples. Not a recommendation.
id: model-b
name: Engagement first, short memory
illustrative: true
hot_threshold: 50
grades:
  - {id: A, min_score: 70}
  - {id: B, min_score: 50}
  - {id: C, min_score: 30}
  - {id: D, min_score: 0}
fit:
  cap: 30
  attributes:
    - id: seniority
      label: Job seniority
      field: contact.jobtitle
      bands:
        - {id: seniority-exec, label: Executive or director title, op: has_words, points: 15,
           values: [chief, ceo, cfo, cmo, coo, cro, cto, vp, svp, evp, vice president, head of, director]}
        - {id: seniority-manager, label: Manager or lead title, op: has_words, points: 10,
           values: [manager, lead]}
    - id: company-size
      label: Company size
      field: company.numberofemployees
      bands:
        - {id: size-50-1999, label: 50 to 1999 employees, op: int_between, min: 50, max: 1999, points: 10}
    - id: industry
      label: Industry
      field: company.industry
      bands:
        - {id: industry-target, label: Target industry, op: in, points: 5,
           values: [COMPUTER_SOFTWARE, FINANCIAL_SERVICES]}
engagement:
  cap: 70
  decay:
    - {max_age_days: 14, percent: 100}
    - {max_age_days: 45, percent: 50}
  rules:
    - {id: eng-meeting, label: Meetings booked, event_type: meeting_booked, points: 30, cap: 30, decays: true}
    - {id: eng-form, label: Form submissions, event_type: form_submission, points: 15, cap: 30, decays: true}
    - {id: eng-pricing, label: Pricing page views, event_type: pricing_page_view, points: 10, cap: 20, decays: true}
    - {id: eng-webinar, label: Webinars attended, event_type: webinar_attended, points: 5, cap: 10, decays: true}
    - {id: eng-click, label: Email clicks, event_type: email_click, points: 2, cap: 6, decays: true}
    - {id: eng-unsubscribe, label: Unsubscribed, event_type: unsubscribe, points: -30, cap: -30, decays: false}
```

Model B has no rule for `email_open`, no country attribute and no free-webmail penalty. The highest possible
score is `fit.cap + engagement.cap`: 100 in both models.

### 6.6 The logistic model (D-024, D-041, D-050)

A logistic model is trained from a **spec file** into an ordinary points model, so scoring, reasons, gaps,
`explain`, `backtest` and `compare` treat it exactly as they treat models A and B. Training writes the weights;
the spec holds none.

**Spec file.** The keys of a points model (`id`, `name`, `illustrative`, `hot_threshold`, `grades`, `fit`,
`engagement`), with two differences, and a `training` block:

- a band has no `points`; a rule has no `points` and no `cap` but a `cap_events` of 1 or more: the most
  events the rule counts (a points model's `cap` is `points × cap_events`);
- `training`: `iterations` (1 or more), `learning_rate` and `l2` (millionths; 1 or more, and 0 or more),
  `scale` (points per whole coefficient, 1 or more) and `sigmoid`, a list of two or more `{z, p}` breakpoints
  in millionths, `z` strictly rising, `p` from 0 to 1,000,000 and never falling.

The spec is checked by every rule of section 6.4 that does not read points.

**Rows.** `scorebook train --cutoff T --window-days W` sets the feature time `F = T - W days`. The rows are the
contacts labelled `won` or `lost` by section 8.2 with cut-off `F` and window end `T`; `no_outcome` and both
exclusions are left out. `y` is 1,000,000 for `won` and 0 for `lost`; `n` is the number of rows. Training
refuses a run with no rows, and refuses the data set `illustrative-12`, which stays the golden set (D-043).

**Features**, measured at `F` by sections 7.1 to 7.3 with every band and rule worth 1 point. All are in
hundredths: the intercept is 100 on every row; a band is 100 when it is the band its attribute awards the
contact, else 0; a rule is the sum of its events' percents, held at `100 × cap_events`.

**Arithmetic** (integers only, SB-03). Every division truncates toward zero, as in section 7.3. Coefficients
are in millionths and start at 0. Each iteration computes, from the previous iteration's coefficients:

```text
z(i)  = (sum over features j of w(j) × x(i, j)) / 100
p(i)  = sigmoid(z(i))
e(i)  = p(i) - y(i)
g(j)  = (sum over rows i of e(i) × x(i, j)) / (100 × n)  +  l2 × w(j) / 1,000,000   (no l2 term for the intercept)
w(j) <- w(j) - learning_rate × g(j) / 1,000,000
```

`sigmoid(z)` is the first breakpoint's `p` at or below the first `z`, the last breakpoint's `p` at or above the
last `z`, and otherwise, on the segment with `z(k) <= z < z(k+1)`:
`p(k) + (p(k+1) - p(k)) × (z - z(k)) / (z(k+1) - z(k))`. Sums are exact before any division, so the order of
the rows cannot change a coefficient.

**The trained model** is the spec with each band's and each rule's `points` set to `w × scale / 1,000,000`, each
rule's `cap` set to `points × cap_events`, and a `trained` block in place of `training` (the model keeps the spec's `id`): the data
set id, `cutoff` (`T`), `window_days`, `features_as_of` (`F`), the row counts, `scale`, the `intercept` and
every coefficient in millionths. A trained band or rule may hold 0 points (it then gives a reason worth 0); a
points model may not. The intercept moves every contact by the same amount, so it is recorded and not scored.

**Where a trained model may be used.** Only on the data set it was trained on, and in a `backtest` or a
`compare --cutoff` only at a cut-off at or after its `cutoff`, so no outcome it was trained on falls inside the
window it is graded on (L-7). Anything else exits 2. Both refusals go by the data set's `id` in `dataset.yaml`: a
copy with a new id, or edited rows under the old one, is not detected.

## 7. Scoring one contact

Inputs: the data set, one model, `as_of`. Output: one result per contact whose `createdate <= as_of`. A contact
created after `as_of` gets no result and is not mentioned.

### 7.1 Fit

For each attribute, in file order: read the field; take the **first** band, in file order, that matches; add a
`fit` reason with that band's points. An attribute with no matching band adds no reason and, unless all its bands are penalties, adds one
**gap** (section 7.6).

```text
fit_raw = sum of the fit reasons' points
fit     = min(max(fit_raw, 0), fit.cap)
```

If `fit != fit_raw`, one `adjustment` reason is added with points `fit - fit_raw`: id `fit-cap` when the cap
cut it down, `fit-floor` when the floor lifted it.

### 7.2 Which events count

For a contact, the events that count are the rows of `events.csv` with that `contact_id` and
`occurred_at <= as_of`. Each is given to the one rule for its `event_type`. An event whose type has no rule in
this model counts for nothing and is reported as a gap.

### 7.3 Decay and a rule's points

For a rule with `decays: true`, each event gets the percent of the first decay bucket whose `max_age_days` is
greater than or equal to its `age_days` (section 3.2). An event older than the last bucket gets 0 and is called
**expired**. For a rule with `decays: false`, every event gets 100, at any age.

```text
hundredths = sum over the rule's events of (rule.points * percent)
uncapped   = hundredths // 100              when hundredths >= 0
             -((-hundredths) // 100)        when hundredths < 0     (truncate toward zero, once per rule)
points     = min(uncapped, rule.cap)        when rule.points > 0
             max(uncapped, rule.cap)        when rule.points < 0
```

A rule with at least one counted event adds one `engagement` reason, even when its points come to 0 (so "three
old opens, all expired" is visible). A rule with no counted event adds nothing.

### 7.4 Engagement and the score

```text
engagement_raw = sum of the engagement reasons' points
engagement     = min(max(engagement_raw, 0), engagement.cap)
score          = fit + engagement
grade          = the first grade, highest first, with min_score <= score
```

If `engagement != engagement_raw`, one `adjustment` reason is added: `engagement-cap` or `engagement-floor`.

**The reasons always add up.** The sum of `points` over all of a result's reasons equals its `score`. This is
invariant SB-02 and is checked on every result scorebook produces.

### 7.5 The reasons format

`scorebook score --json` writes one **envelope**:

```json
{"as_of": "2026-09-01T00:00:00Z", "dataset": "illustrative-12", "label": "Synthetic data. Illustrative model.",
 "model": "model-a", "results": [ ... ]}
```

`results` holds one result object per scored contact, ordered by score descending then `contact_id`. The
`backtest` and `compare` envelopes carry the same `label` key and embed the same result objects; their other
keys are settled in `PHASE-2-PLAN.md`.

One result object (shown indented and in reading order; the bytes written are canonical, keys sorted), for
`K04` under model A at `S`, worked example WE-04:

```json
{
  "contact_id": "K04",
  "engagement": 0,
  "fit": 40,
  "gaps": [
    {"attribute": "country", "field": "company.country", "why": "no_band_matched"}
  ],
  "grade": "C",
  "reasons": [
    {"id": "seniority-exec", "kind": "fit", "label": "Executive or director title", "points": 25,
     "detail": {"attribute": "seniority", "field": "contact.jobtitle", "value": "Chief Revenue Officer"},
     "sources": ["contacts.csv#K04.jobtitle", "model-a#seniority-exec"]},
    {"id": "size-2000-plus", "kind": "fit", "label": "2000 or more employees", "points": 5,
     "detail": {"attribute": "company-size", "field": "company.numberofemployees", "value": "3200"},
     "sources": ["companies.csv#C02.numberofemployees", "model-a#size-2000-plus"]},
    {"id": "industry-target", "kind": "fit", "label": "Target industry", "points": 10,
     "detail": {"attribute": "industry", "field": "company.industry", "value": "FINANCIAL_SERVICES"},
     "sources": ["companies.csv#C02.industry", "model-a#industry-target"]},
    {"id": "eng-click", "kind": "engagement", "label": "Email clicks", "points": 3,
     "detail": {"event_type": "email_click", "point_value": 3, "cap": 9, "hundredths": 300, "uncapped": 3,
                "expired": 0, "events": [{"id": "E023", "age_days": 3, "percent": 100}]},
     "sources": ["events.csv#E023", "model-a#eng-click"]},
    {"id": "eng-unsubscribe", "kind": "engagement", "label": "Unsubscribed", "points": -15,
     "detail": {"event_type": "unsubscribe", "point_value": -15, "cap": -15, "hundredths": -1500,
                "uncapped": -15, "expired": 0, "events": [{"id": "E022", "age_days": 200, "percent": 100}]},
     "sources": ["events.csv#E022", "model-a#eng-unsubscribe"]},
    {"id": "engagement-floor", "kind": "adjustment", "label": "Engagement cannot go below 0", "points": 12,
     "detail": {"raw": -12, "held_at": 0},
     "sources": ["model-a#engagement"]}
  ],
  "score": 40
}
```

Rules for the list:

- **Fit `detail.value`** is the field's value as text, trimmed, exactly as the file holds it otherwise
  (`"3200"`, `"Chief Revenue Officer"`). For `domain_in` it is the lower-cased domain, not the whole address,
  and the source is still the `email` cell.
- **Adjustments.** Each has `detail` `{"raw": <subtotal before>, "held_at": <subtotal after>}`:

  | id | label | points | source |
  |---|---|---|---|
  | `fit-cap` | Fit cannot go above its cap | `fit.cap - fit_raw` (negative) | `<model>#fit` |
  | `fit-floor` | Fit cannot go below 0 | `-fit_raw` (positive) | `<model>#fit` |
  | `engagement-cap` | Engagement cannot go above its cap | `engagement.cap - engagement_raw` (negative) | `<model>#engagement` |
  | `engagement-floor` | Engagement cannot go below 0 | `-engagement_raw` (positive) | `<model>#engagement` |

- **Order.** Fit reasons in the model's attribute order; then the fit adjustment if there is one; then
  engagement reasons in the model's rule order; then the engagement adjustment if there is one.
- **Kinds.** `fit`, `engagement`, `adjustment`. Nothing else.
- **Sources.** Each reason lists the cells and rows it read and the model entry it applied, in the reference
  grammar of section 10.2. A fit reason names one cell. An engagement reason names every counted event,
  expired ones included. An adjustment names the model block that holds the cap.
- **Events inside a reason** are ordered by `occurred_at` then `event_id`, each with its `age_days` and
  `percent`. `expired` is the number of them older than the last bucket (percent 0).

The same result as text (`scorebook explain K04`):

```text
Synthetic data. Illustrative model.
K04  Lucian Aberforth  score 40  grade C  (fit 40 + engagement 0)  model-a as of 2026-09-01T00:00:00Z
  +25  Executive or director title      jobtitle "Chief Revenue Officer"             [contacts.csv#K04.jobtitle]
   +5  2000 or more employees           numberofemployees 3200                       [companies.csv#C02.numberofemployees]
  +10  Target industry                  industry FINANCIAL_SERVICES                  [companies.csv#C02.industry]
   +3  Email clicks                     1 event: E023 3 days old at 100%             [events.csv#E023]
  -15  Unsubscribed                     1 event: E022 200 days old, does not decay   [events.csv#E022]
  +12  Engagement cannot go below 0     raw -12, held at 0                           [model-a#engagement]
  ---
   40
  Not scored: country (no band matched)
```

The content of the line types shown above is fixed here. The column widths, and the wording of the line types
not shown (several events in one rule, a rule cap, expired events, `fit-cap`, a `no_rule_for_event_type` gap),
are settled in Phase 1 and frozen by golden files (`PHASE-1-PLAN.md`, P1-Q5).

### 7.6 Gaps

A gap says why points were *not* awarded. It never carries points. Kinds:

| `why` | Meaning |
|---|---|
| `blank` | The field is blank on the record |
| `no_company` | The attribute reads a company field and the contact has no company known at `as_of` |
| `no_band_matched` | The field has a value and no band matches it |
| `no_rule_for_event_type` | The contact has counted events of a type this model has no rule for. Carries `event_type` and `events` (a count) |

Gaps are listed in attribute order, then event types in alphabetical order. An attribute whose bands are all
penalties (every band has negative points, like `email-domain` in model A) never adds a gap: a penalty that did
not apply is not something missing.

## 8. Backtest

A backtest answers one question: **if this model had scored these contacts at the cut-off, how did the contacts
in each grade end up afterwards?**

Inputs: the data set, one model, `--cutoff` (a timestamp), `--window-days` (a whole number, default 90).

### 8.1 Scores

Every score in a backtest is exactly `score(contact, model, as_of = cutoff)` from section 7. There is no
separate backtest scoring path. Invariant SB-04 checks that each population contact's result object in a backtest is identical to that
contact's result object from `scorebook score --as-of <cutoff>`.

### 8.2 Outcomes

```text
window_end = cutoff + window_days * 86400 seconds
```

A deal is **closed** when its `dealstage` is `closedwon` or `closedlost`. For one contact, look at the closed
deals that list the contact in `associated_contact_ids`:

| Label | Rule, first that applies |
|---|---|
| `decided_before_cutoff` | Any closed deal with `closedate <= cutoff` |
| `won` | Any `closedwon` deal with `cutoff < closedate <= window_end` |
| `lost` | Any `closedlost` deal with `cutoff < closedate <= window_end` |
| `no_outcome` | None of the above |

The deals "behind" a label are all the deals that satisfy that label's rule, sorted by id as text (for `K11`
in WE-21 that is D09 alone; D08 is behind nothing). A contact created after the cut-off is excluded as
`created_after_cutoff` whatever its deals say.

So a contact with one lost and one won deal inside the window is `won`. A deal that closes one second after
`window_end` does not count. An open deal never counts.

### 8.3 Population

The **population** is every contact with `createdate <= cutoff` whose label is not `decided_before_cutoff`. A
contact whose outcome was already known at the cut-off is left out and counted under "excluded", with the deal
that excluded it (Q5). The **decided** set is the population's `won` and `lost` contacts. `no_outcome` contacts
stay in the population and in every count, and are left out of every rate (Q7).

### 8.4 What is reported

All of these are integers or fractions of integers. Each is shown with its numerator and denominator.

- **Counts.** Contacts in the file; in the population; excluded, by reason (`created_after_cutoff`,
  `decided_before_cutoff`); `won`, `lost`, `no_outcome`.
- **By grade.** For each grade, highest first: contacts, won, lost, no outcome, and the win rate
  `won / (won + lost)`.
- **Overall win rate.** `won / (won + lost)` over the decided set.
- **At the hot threshold** (`score >= model.hot_threshold`), over the decided set: hot and won, hot and lost,
  not hot and won, not hot and lost; then "of the hot contacts, how many won" (hot and won over all hot) and
  "of the won contacts, how many were hot" (hot and won over all won).
- **Pair ordering.** Take every pair of one `won` and one `lost` contact. The pair is *in order* when the won
  contact has the higher score, *out of order* when it has the lower, *tied* when equal. Reported as three
  counts out of `won × lost` pairs, and as one percentage `(2 × in_order + tied) / (2 × pairs)`.
- **The ranked list.** Every population contact: rank, id, score, grade, label, and the deal ids behind the
  label.

Every output that shows a backtest figure (`backtest`, `compare --cutoff`, `backtest.html`, `compare.html`)
starts with the label line and, when the data set is synthetic, the sentence `These figures describe invented
records and say nothing about any real funnel.` It also carries the two limits stated at the end of section
8.5.

### 8.5 Leakage rules

A backtest is only worth reading if the score could have been computed at the cut-off. These rules are checked
by tests, not by care.

| # | Rule | How it is enforced |
|---|---|---|
| L-1 | An event dated after the cut-off never reaches a score, a reason, a gap or a count | Section 7.2. SB-04: adding rows dated after `as_of` to any file (events, contacts, companies, deals) leaves the scoring output byte-identical |
| L-2 | A contact created after the cut-off is not scored. A company created after the cut-off is treated as absent | Sections 6.3 and 7 |
| L-3 | Deals never feed a score. They are read only to label outcomes | The scoring function is not given the deals. SB-07: changing or deleting any deal row changes no score |
| L-4 | Fields that record the outcome are never scored: `lifecyclestage`, every deal column | The allowlist in section 6.2. A model naming one is rejected at load |
| L-5 | A contact whose outcome was already known at the cut-off is not in the population | Section 8.3 |
| L-6 | The outcome window is closed on the right: a deal closing after `window_end` is not an outcome | Section 8.2 |
| L-7 | Training sees nothing after its cut-off `T`: no deal closing after `T`, and no event, contact or company dated after `F = T - W`, reaches a coefficient. A trained model is graded only at a cut-off at or after `T` | Section 6.6. A named test adds such rows and shows the coefficients do not change |

**What these rules cannot fix: property snapshots.** A CSV export holds each property's value on the day of
the export, not on the cut-off day. If a contact's `jobtitle` or a company's `numberofemployees` was edited
after the cut-off, the backtest scores the edited value. scorebook cannot see this from the files, says so on
every backtest output, and does not claim the backtest is leak-free. Property history is a non-goal (Q10).

A second limit: a contact with an **open deal** at the cut-off is in the population. Its engagement may partly
be the sales process itself (a booked meeting), which flatters any engagement rule. The stricter option is Q5.

## 9. Comparing two models

Inputs: the data set, model A, model B, and either `--as-of` (scores only) or `--cutoff` and `--window-days`
(scores and outcomes). Both models see exactly the same rows. With `--as-of` every list covers all scored contacts (11 at `S`). With
`--cutoff` every list covers the backtest population of section 8.3 (10 at `S`: `K06` is scored, 20 under A and
30 under B, and left out because its outcome was already known).

Reported:

- **Per contact:** score and grade under each model, `delta = score_b - score_a`, and the outcome label when a
  cut-off was given. Ordered by the absolute value of `delta` descending, then `hs_object_id`.
- **Grade movement:** a count for each (grade under A, grade under B) pair that occurs, ordered by A's grade
  then B's grade, highest first.
- **Hot under one model only:** the contacts with `score_a >= a.hot_threshold` and `score_b < b.hot_threshold`,
  and the reverse, each with its outcome label, in `hs_object_id` order.
- **Reason difference for one contact** (`scorebook compare ... --contact K10`): reasons matched by `id`. For
  each id in either result: points under A, points under B, difference. An id missing on one side counts as 0
  there. Order: A's reasons in A's order, then the ids only B has, in B's order. The differences add up to
  `delta`.
- **Backtest side by side** (when a cut-off was given): the section 8.4 figures for each model in adjacent
  columns.

scorebook does not name a winner and prints no "better" or "worse". Two models that disagree are shown
disagreeing.

## 10. The static HTML report

`scorebook report --data <folder> --model <a> [--model-b <b>] --cutoff <ts> --window-days <n> --out <folder>`
writes a folder of HTML files that open from disk.

### 10.1 Rules

- **No JavaScript.** No `<script>`, no event handler attributes. No external request of any kind: no CDN, no
  web font, no remote image. One inline `<style>` block per page.
- Readable with styles off: headings in order, real tables with header cells, a `lang` attribute, link text
  that says where it goes.
- **Every number carries its source.** Each number on a page sits in an element with a `data-source`
  attribute, and each table row has a visible Source cell listing the same references. A test walks every
  generated page and fails on any run of digits outside a sourced element (dates in the page header and ids
  are sourced like everything else).
- Every page shows the synthetic-data line at the top, the model id, the cut-off and the window.
- The same inputs give byte-identical files. `--out` must be a folder that does not exist or is empty.

### 10.2 Source references

| Reference | Points at |
|---|---|
| `contacts.csv#K04.jobtitle` | One cell: file, record id, column |
| `events.csv#E023` | One row |
| `deals.csv#D04.closedate` | One cell |
| `model-a#eng-click` | One band, rule or block of a model, by id (`fit` and `engagement` name the blocks) |
| `run#cutoff`, `run#window_days` | A value given on the command line |
| `result#K04.score`, `result#K04.reasons` | A value scorebook computed, on that contact's page, where its own sources are listed |
| `count:<rule>` | A count of rows. The page states the rule and links to the list that was counted |

Extended by D-057: `<file>.csv#<id>` (a whole row), `run#<key>` (any value of the run, including input file
hashes), `rule#<id>` (a leakage rule or a limit), `result#backtest.<path>` and `result#compare.<path>` (a value
in that command's JSON), the model entries
`id`, `name`, `grades`, `grade.<id>`, `hot_threshold`, `decay`, `trained` and attribute ids, `count:backtest.<path>`, `count:compare.<path>` and `count:rows.<file>`.

### 10.3 Pages

| Page | Contents |
|---|---|
| `index.html` | What was run: data set id, model ids, cut-off, window, the SHA-256 of each input file, counts of rows read. Links to every other page |
| `leads.html` | The ranked list: rank, contact, company, score, grade, fit, engagement, the three largest reasons by absolute points (ties in reason order; adjustments count). Lists every contact scored at the cut-off, with a mark on those outside the backtest population |
| `leads/<id>.html` | One contact: the full reason list in section 7.5 order with a running total that ends at the score, the gaps, and the cells read |
| `backtest.html` | Section 8.4, with the leakage rules of section 8.5 and the two limits stated in full |
| `compare.html` | Section 9, when a second model was given |
| `model-<id>.html` | The model file rendered as tables, so a reader never needs the YAML |

## 11. Command line

```text
scorebook version
scorebook validate --data <folder> [--model <file>]
scorebook score    --data <folder> --model <file> --as-of <ts> [--json <file>]
scorebook explain  <contact_id> --data <folder> --model <file> --as-of <ts>
scorebook backtest --data <folder> --model <file> --cutoff <ts> [--window-days 90] [--json <file>]
scorebook train    --data <folder> --spec <file> --cutoff <ts> [--window-days 90] --out <file>
scorebook compare  --data <folder> --model <a> --model-b <b> (--as-of <ts> | --cutoff <ts> [--window-days 90])
                   [--contact <id>] [--json <file>]
scorebook report   --data <folder> --model <a> [--model-b <b>] --cutoff <ts> [--window-days 90] --out <folder>
scorebook check    <case file>
```

Exit codes: 0 done; 1 a golden case did not match (`check` only); 2 bad input or bad usage. `version` is the
only command that exists after Phase 0. Without `--json`, `score`, `backtest` and `compare` print their
lists as plain text tables after the label line. `explain` or `--contact` with an id that has no result at
`as_of` (unknown, or created later) exits 2 with `no result for <id> at <as_of>` and nothing else.

## 12. Invariants (`tests/invariants/`, from Phase 1)

| ID | Invariant | Test style |
|---|---|---|
| SB-01 | **Deterministic.** The same files, model and `as_of` give byte-identical output, and shuffling the rows of any input file changes nothing | Hypothesis: shuffle, run twice, compare bytes |
| SB-02 | **Reasons add up.** For every result, the sum of the reasons' points equals the score, the fit reasons and fit adjustment add up to `fit`, and the same for engagement | Hypothesis over generated contacts, events and models |
| SB-03 | **Integers only.** No float is produced or accepted in a score, a reason, a rate or a model value | Type checks on outputs, a source scan of `src/`, loader tests |
| SB-04 | **No leakage from the future.** Adding rows dated after `as_of` to any file changes no byte of the scoring output. Each population contact's result object in a backtest equals the one from `score --as-of <cutoff>` | Hypothesis: add arbitrary later rows, compare |
| SB-05 | **Bounds.** `0 <= fit <= fit.cap`, `0 <= engagement <= engagement.cap`, `0 <= score <= fit.cap + engagement.cap`, and each rule's points are between 0 and its cap | Hypothesis |
| SB-06 | **One more good event never hurts.** Adding an event of a positive rule's type at or before `as_of` never lowers the score. Adding one of a negative rule's type never raises it | Hypothesis |
| SB-07 | **Outcomes never score.** Changing or deleting any deal row, or any `lifecyclestage` value, changes no score and no reason. A model naming a field outside the allowlist is rejected | Hypothesis, loader tests |
| SB-08 | **Offline.** `src/scorebook/` imports no network, randomness or subprocess module, reads no environment variable, and only `clock.py` imports a time library | Source scan (a first version ships in Phase 0) |
| SB-09 | **Every number is sourced.** No digit on a generated page sits outside an element with `data-source` | HTML walk (Phase 3) |
| SB-10 | **Labelled.** Every output made from a synthetic data set or an illustrative model carries the label line | Golden and CLI tests |

## 13. Worked examples that the tests must reproduce

All of this is invented data under illustrative models. Unless a row says otherwise the data set is
`illustrative-12` and `as_of` (or the cut-off) is `S = 2026-09-01T00:00:00Z`. "h" is hundredths of a point.
Ages are from section 5.3. Each scoring row gives the contact's **complete** list of reasons and gaps: a row that
names no gap has none. Rows name a rule's events in id order for reading; in the output they are ordered by
`occurred_at` (section 7.5), which for `K01`'s pricing views is E005, E004, E003. Each example was derived by hand from sections 5 to 9, and is asserted by a golden
test from Phase 1 (scoring) or Phase 2 (backtest and comparison).

### 13.1 Scoring under model A

| ID | Contact | Fit | Engagement | Result |
|---|---|---|---|---|
| WE-01 | `K01` VP of Marketing at `C01` (450, COMPUTER_SOFTWARE, United States) | `seniority-exec` 25 + `size-200-1999` 15 + `industry-target` 10 + `country-target` 5 = 55; over the cap of 50: `fit-cap` −5; **fit 50** | `eng-meeting` E001 age 2: 20×100 = 2000 h → 20. `eng-form` E002 age 5: 1000 h → 10. `eng-pricing` E003 age 2, E004 age 10, E005 age 40: 800 + 400 + 200 = 1400 h → 14. `eng-webinar` E012 age 1: 600 h → 6. `eng-click` E009 age 10, E010 age 20, E011 age 35: 150 + 150 + 75 = 375 h → 3. `eng-open` E006 age 3, E007 age 12, E008 age 45: 100 + 50 + 25 = 175 h → 1. Sum 54; over the cap of 50: `engagement-cap` −4; **engagement 50** | **score 100, grade A.** Twelve reasons: 25, 15, 10, 5, −5, 20, 10, 14, 6, 3, 1, −4. No gaps |
| WE-02 | `K02` Marketing Operations Manager at `C03` (120, HOSPITAL_HEALTH_CARE, Canada) | `seniority-manager` 10 + `size-50-199` 10 + `industry-adjacent` 5 + `country-target` 5 = **30** | `eng-form` E013 age 20: 10×50 = 500 h → 5. `eng-webinar` E014 age 6: 600 h → 6. `eng-click` E015 to E018 ages 1, 2, 3, 4: 1200 h → uncapped 12, rule cap 9 → 9. **20** | **score 50, grade B** (50 is the lowest B). The click reason shows `uncapped 12, cap 9` |
| WE-03 | `K03` Marketing Coordinator at `C04` (35, RETAIL, United States) | `country-target` 5. **5**. Gaps: seniority, company-size and industry no band matched | `eng-pricing` E021 age 91: past the last bucket (90), 0 h → 0, expired 1. `eng-open` E019 age 100, E020 age 95: 0 h → 0, expired 2. **0** | **score 5, grade D.** Two engagement reasons with 0 points are listed |
| WE-04 | `K04` Chief Revenue Officer at `C02` (3200, FINANCIAL_SERVICES, United Kingdom) | 25 + `size-2000-plus` 5 + 10 = **40**. Gap: country no band matched | `eng-click` E023 age 3: 300 h → 3. `eng-unsubscribe` E022 age 200, does not decay: −1500 h → −15. Raw −12; below 0: `engagement-floor` +12; **0** | **score 40, grade C.** Section 7.5 shows the full result |
| WE-05 | `K05` Director, no company, `freemail.example.com` | `seniority-exec` 25 + `free-email` −10 = **15**. Gaps: company-size, industry, country `no_company` | `eng-form` E024 age 7 (691,199 s): 10×100 = 1000. E025 age 8 (691,200 s): 10×50 = 500. E026 age 30: 500. 2000 h → 20, equal to the rule cap. **20** | **score 35, grade C** |
| WE-06 | `K06` Owner, no company, `freemail.example.com` | `free-email` −10; raw −10; below 0: `fit-floor` +10; **0**. Gaps: seniority no band matched; three `no_company` | `eng-meeting` E027 age 1: 20. **20** | **score 20, grade D** |
| WE-07 | `K07` Head of Demand Generation at `C05` (800, COMPUTER_SOFTWARE, United States) | 25 + 15 + 10 + 5 = 55; `fit-cap` −5; **50** | `eng-pricing` E028 at `S` exactly, age 0: 800 h → 8. **E029 is after `S`: it does not count and is not mentioned.** **8** | **score 58, grade B** |
| WE-08 | `K07` again, `as_of = 2026-09-10T12:00:00Z` | **50** as WE-07 | `eng-meeting` E029 is 7 days 2 hours old, age 7: 2000 h → 20. `eng-pricing` E028 is 9 days 12 hours old, age 9: 8×50 = 400 h → 4. **24** | **score 74, grade A.** Same contact, same files, nine and a half days later |
| WE-09 | `K08`, `createdate` 2026-09-05 | | | **No result at `S`.** `K08` and `E030` appear nowhere in the output. The result set at `S` has 11 contacts |
| WE-10 | `K09`, blank `jobtitle`, at `C01` | 15 + 10 + 5 = **30**. Gap: seniority `blank` | No events. **0**, no engagement reason | **score 30, grade C** (30 is the lowest C) |
| WE-11 | `K10` Demand Generation Lead at `C05` | `seniority-manager` 10 + 15 + 10 + 5 = **40** | `eng-webinar` E031 age 5, E032 age 20, E033 age 60: 600 + 300 + 150 = 1050 h → 10 (the 50 h are dropped, once). `eng-open` E034 to E040, ages 6 down to 0: 700 h → uncapped 7, rule cap 5 → 5. **15** | **score 55, grade B** |
| WE-12 | `K11` IT Director at `C02` | 25 + 5 + 10 = **40**. Gap: country no band matched | `eng-meeting` E045 age 40: 20×25 = 500 h → 5. `eng-form` E041 age 3: 10. `eng-pricing` E042 age 1, E043 age 2: 1600 h → 16, equal to the rule cap. `eng-click` E044 age 1: 3. **34** | **score 74, grade A** |
| WE-13 | `K12` Marketing Manager at `C04` | `seniority-manager` 10 + `country-target` 5 = **15**. Gaps: company-size and industry no band matched | `eng-pricing` E046 age 10: 400 h → 4. `eng-open` E047 age 1, E048 age 2: 200 h → 2. **6** | **score 21, grade D** |

### 13.2 Scoring under model B

| ID | Contact | Fit | Engagement | Result |
|---|---|---|---|---|
| WE-14 | `K01` | `seniority-exec` 15 + `size-50-1999` 10 + `industry-target` 5 = **30** (equal to the cap, no adjustment) | `eng-meeting` 3000 h → 30. `eng-form` 1500 h → 15. `eng-pricing` ages 2, 10, 40: 1000 + 1000 + 500 = 2500 h → uncapped 25, rule cap 20 → 20. `eng-webinar` 500 h → 5. `eng-click` ages 10, 20, 35: 200 + 100 + 100 = 400 h → 4. Sum 74; `engagement-cap` −4; **70** | **score 100, grade A.** Gap: `no_rule_for_event_type` `email_open`, 3 events |
| WE-15 | `K05` | `seniority-exec` **15**. Gaps: company-size and industry `no_company` | `eng-form` ages 7, 8, 30: 1500 + 1500 + 750 = 3750 h → uncapped 37, rule cap 30 → 30. **30** | **score 45, grade C** |
| WE-16 | `K04` | 15 + `industry-target` 5 = **20**. Gap: company-size no band matched (3200 is outside 50 to 1999) | `eng-click` 200 h → 2. `eng-unsubscribe` −3000 h → −30. Raw −28; `engagement-floor` +28; **0** | **score 20, grade D** |
| WE-17 | `K12` | `seniority-manager` **10**. Gaps: company-size and industry no band matched | `eng-pricing` E046 age 10, inside the 14-day bucket: 1000 h → 10. **10**. Gap: `no_rule_for_event_type` `email_open`, 2 events | **score 20, grade D** |
| WE-18 | The other contacts at `S` | | | `K02` 20 + 18 = **38 C** (manager 10, size 10; form age 20: 750 h → 7; webinar 5; clicks 800 h → uncapped 8, cap 6; gap: industry no band matched). `K03` 0 + 0 = **0 D** (one reason: `eng-pricing` 0 points, E021 expired; gaps: seniority, company-size, industry no band matched, and `email_open` 2 events). `K06` 0 + 30 = **30 C** (meeting 30; gaps: seniority no band matched, company-size and industry `no_company`). `K07` 30 + 10 = **40 C** (15 + 10 + 5; pricing age 0: 10; no gaps). `K09` 15 + 0 = **15 D** (size 10, industry 5; gap: seniority `blank`). `K10` 25 + 7 = **32 C** (10 + 10 + 5; webinars 500 + 250 + 0 = 750 h → 7, E033 expired; gap: `email_open` 7 events). `K11` 20 + 52 = **72 A** (15 + 5; meeting age 40: 1500 h → 15; form 15; pricing 2000 h → 20; click 2; gap: company-size no band matched) |

### 13.3 Backtest, cut-off `S`, window 90 days

Invented records, illustrative models: these figures say nothing about any real funnel.

`window_end = 2026-11-30T00:00:00Z` (September has 30 days and October 31: 29 + 31 + 30 = 90 days after
September 1).

| ID | What | Expected |
|---|---|---|
| WE-19 | Population and labels | 12 contacts in the file. Excluded: `K08` `created_after_cutoff`; `K06` `decided_before_cutoff` (D06 closed 2026-08-15). **Population 10.** `won`: `K01` (D01), `K04` (D04), `K07` (D07), `K10` (D07), `K11` (D09). `lost`: `K02` (D02), `K03` (D03), `K12` (D10). `no_outcome`: `K05`, `K09`. Decided 8 |
| WE-20 | Window edges | D04 closes at `2026-11-30T00:00:00Z`, exactly `window_end`: it counts, `K04` is `won`. D05 closes 2026-12-05, after `window_end`: `K05` is `no_outcome` although D05 is `closedwon`. D11 is open: `K09` is `no_outcome` |
| WE-21 | Lost then won | `K11` has D08 `closedlost` 2026-09-10 and D09 `closedwon` 2026-11-01, both inside the window: `won` |
| WE-22 | Model A ranked list | 1 `K01` 100 A won; 2 `K11` 74 A won; 3 `K07` 58 B won; 4 `K10` 55 B won; 5 `K02` 50 B lost; 6 `K04` 40 C won; 7 `K05` 35 C no_outcome; 8 `K09` 30 C no_outcome; 9 `K12` 21 D lost; 10 `K03` 5 D lost |
| WE-23 | Model A by grade | A: 2 contacts, 2 won, 0 lost, 2 of 2, `100.00%`. B: 3 contacts, 2 won, 1 lost, 2 of 3, `66.67%`. C: 3 contacts, 1 won, 0 lost, 2 no outcome, 1 of 1, `100.00%`. D: 2 contacts, 0 won, 2 lost, 0 of 2, `0.00%`. Overall 5 of 8, `62.50%` |
| WE-24 | Model A at the hot threshold (score ≥ 50), decided set | Hot and won 4 (`K01`, `K11`, `K07`, `K10`); hot and lost 1 (`K02`); not hot and won 1 (`K04`); not hot and lost 2 (`K12`, `K03`). Of the hot, 4 of 5 won, `80.00%`. Of the won, 4 of 5 were hot, `80.00%` |
| WE-25 | Model A pair ordering | 5 won × 3 lost = 15 pairs. Won scores 100, 74, 58, 55, 40; lost scores 50, 21, 5. Only (`K04` 40, `K02` 50) is out of order. In order 14, out of order 1, tied 0. (2×14 + 0) of 30, `93.33%` |
| WE-26 | Model B ranked list, with a tie | 1 `K01` 100 A won; 2 `K11` 72 A won; 3 `K05` 45 C no_outcome; 4 `K07` 40 C won; 5 `K02` 38 C lost; 6 `K10` 32 C won; 7 `K04` 20 D won; 8 `K12` 20 D lost (tie on 20, `K04` sorts before `K12`); 9 `K09` 15 D no_outcome; 10 `K03` 0 D lost |
| WE-27 | Model B by grade | A: 2 contacts, 2 of 2, `100.00%`. **B: 0 contacts, 0 of 0, `n/a`.** C: 4 contacts, 2 won, 1 lost, 1 no outcome, 2 of 3, `66.67%`. D: 4 contacts, 1 won, 2 lost, 1 no outcome, 1 of 3, `33.33%`. Overall 5 of 8, `62.50%` |
| WE-28 | Model B at the hot threshold | Hot and won 2 (`K01`, `K11`); hot and lost 0; not hot and won 3 (`K07`, `K10`, `K04`); not hot and lost 3. Of the hot, 2 of 2 won, `100.00%`. Of the won, 2 of 5 were hot, `40.00%` |
| WE-29 | Model B pair ordering | Won scores 100, 72, 40, 32, 20; lost scores 38, 20, 0. Out of order: (`K10` 32, `K02` 38) and (`K04` 20, `K02` 38). Tied: (`K04` 20, `K12` 20). In order 12, out of order 2, tied 1. (2×12 + 1) of 30, `83.33%` |
| WE-30 | The future stays out | The backtest's score for `K07` is 58 (WE-07), not 74 (WE-08), although E029 is in `events.csv`. Deleting E029, E030, `K08` and every deal from the files and re-running `score --as-of S` gives byte-identical output |

### 13.4 Comparison, cut-off `S`, window 90 days

Invented records, illustrative models: these figures say nothing about any real funnel.

| ID | What | Expected |
|---|---|---|
| WE-31 | Per-contact delta (`score_b − score_a`) over the population of 10, largest absolute value first, then id | `K10` −23 (55 → 32); `K04` −20 (40 → 20); `K07` −18 (58 → 40); `K09` −15 (30 → 15); `K02` −12 (50 → 38); `K05` +10 (35 → 45); `K03` −5 (5 → 0); `K11` −2 (74 → 72); `K12` −1 (21 → 20); `K01` 0 (100 → 100) |
| WE-32 | Grade movement (A's grade → B's grade: count) | A → A: 2 (`K01`, `K11`). B → C: 3 (`K02`, `K07`, `K10`). C → C: 1 (`K05`). C → D: 2 (`K04`, `K09`). D → D: 2 (`K03`, `K12`). Total 10 |
| WE-33 | Hot under one model only | Hot under A only: `K02` (lost), `K07` (won), `K10` (won). Hot under B only: none |
| WE-34 | Reason difference for `K10` | In output order: `seniority-manager` 10, 10, 0. `size-200-1999` 15, absent, −15. `industry-target` 10, 5, −5. `country-target` 5, absent, −5. `eng-webinar` 10, 7, −3. `eng-open` 5, absent, −5. Then B only: `size-50-1999` absent, 10, +10. Sum of differences −23 = the delta in WE-31 |

### 13.5 Inputs that must be refused

| ID | Input | Expected |
|---|---|---|
| WE-35 | Model A with one more attribute: `field: contact.lifecyclestage`, a band `in [customer]` worth 30 | Rejected at load, exit 2. The message names the field and says it is not on the allowlist. Nothing is scored |
| WE-36 | Model A with `points: 2.5` on `eng-click` | Rejected at load, exit 2: an integer is required. Not rounded, not truncated |
| WE-37 | `companies.csv` with `numberofemployees` `"1,200"` (quoted in the file, so it is one field) on `C01`; and `events.csv` with `occurred_at` `2026-08-29 15:00` on `E001` | Exit 2. Both errors are listed in one run, each with file, line and column. No score is written |

### 13.6 Training the logistic model (data set `logistic-worked`)

Invented records, an illustrative spec. Six training rows are far too few to mean anything; they exist so every
step can be followed by hand. Spec `fixtures/models/worked-logistic-spec.yaml`: one band, `seniority-exec`
(`contact.jobtitle` `has_words [vp, director]`); one rule, `eng-form` (`form_submission`, decays,
`cap_events: 2`); decay 7 days 100%, 30 days 50%; fit cap 50, engagement cap 100; grades A 80, B 50, C 20,
D 0; `iterations: 3`, `learning_rate: 1000000`, `l2: 100000`, `scale: 100`; sigmoid breakpoints `z` −4,000,000,
−2,000,000, 0, 2,000,000, 4,000,000 with `p` 17,986, 119,203, 500,000, 880,797, 982,014.

Run: `train --cutoff T --window-days 30` with `T = 2026-06-01T00:00:00Z`, so `F = 2026-05-02T00:00:00Z`. No
companies. Contacts `L01` to `L06` were created 2026-03-01, `L07` on 2026-05-10.

| Contact | Job title | Form submissions (age at `F`) | Deals |
|---|---|---|---|
| L01 | VP of Sales | E01 2026-04-29 (3 days, 100%), E02 2026-04-12 (20 days, 50%) | M01 closedwon 2026-05-20 |
| L02 | Director of Operations | E03 2026-04-22 (10 days, 50%) | M02 closedwon 2026-05-25 |
| L03 | Sales Analyst | E04 2026-04-30 (2 days, 100%) | M03 closedwon 2026-05-15 |
| L04 | VP Finance | none | M04 closedlost 2026-05-18; M05 closedwon **2026-06-15**, after `T` |
| L05 | Analyst | E05 **2026-05-07**, after `F` | M06 closedlost 2026-05-28 |
| L06 | Office Coordinator | E06 2026-03-23 (40 days, expired) | M07 closedlost 2026-05-12 |
| L07 | VP Marketing, created **2026-05-10**, after `F` | none | M08 closedwon 2026-05-30 |

All times are 00:00:00Z. Every closed deal lists one contact.

| ID | What | Expected |
|---|---|---|
| WE-38 | Rows and features (L-7) | Six rows. Won: `L01`, `L02`, `L03`. Lost: `L04` (M04; M05 closes after `T` and is not read), `L05`, `L06`. Excluded: `L07`, `created_after_cutoff`. Features (intercept, `seniority-exec`, `eng-form`) in hundredths: `L01` 100, 100, 150. `L02` 100, 100, 50. `L03` 100, 0, 100. `L04` 100, 100, 0. `L05` 100, 0, 0 (E05 is after `F`). `L06` 100, 0, 0 (E06 has expired) |
| WE-39 | The three iterations | **1.** Every `z` is 0, so every `p` is 500,000; `e` is −500,000 for the won rows and +500,000 for the lost. Sums of `e × x`: intercept 0; band −50,000,000; rule −150,000,000. Divided by 600: `g` = 0, −83,333 (−83,333.3 truncated), −250,000. New `w`: 0, 83,333, 250,000. **2.** `z`: `L01` 458,333; `L02` 208,333; `L03` 250,000; `L04` 83,333; `L05` and `L06` 0. On the segment 0 to 2,000,000, `p = 500,000 + 380,797 × z / 2,000,000`: 587,265; 539,666; 547,599; 515,866; 500,000; 500,000. `e`: −412,735; −460,334; −452,401; 515,866; 500,000; 500,000. Sums of `e × x`: 19,039,600; −35,720,300; −130,167,050. `g`: 31,732; −59,533 + 8,333 (l2 × 83,333) = −51,200; −216,945 + 25,000 = −191,945. New `w`: −31,732; 134,533; 441,945. **3.** `z`: 765,718; 323,773; 410,213; 102,801; −31,732; −31,732. `p`: 645,791; 561,645; 578,103; 519,573; and on the segment −2,000,000 to 0, `119,203 + 380,797 × 1,968,268 / 2,000,000` = 493,958 twice. Sums of `e × x`: 29,302,800; −27,299,100; −117,238,800. `g`: 48,838; −45,498 + 13,453 = −32,045; −195,398 + 44,194 = −151,204. **Final `w`: intercept −80,570; `seniority-exec` 166,578; `eng-form` 593,149** |
| WE-40 | Points | `w × 100 / 1,000,000`, truncated: `seniority-exec` 16; `eng-form` 59, cap `59 × 2` = 118. The intercept would be −8 and is not scored |
| WE-41 | `L01` under the trained model, `as_of` `F` | Score 104, grade A (fit 16 + engagement 88). `seniority-exec` +16. `eng-form` 88: E02 20 days at 50%, E01 3 days at 100%, 5,900 + 2,950 = 8,850h, uncapped 88, cap 118. No gaps |

Forty-one worked examples: 13 scoring under model A, 5 under model B, 12 backtest, 4 comparison, 3 refusals, 4 training.

**How they were checked.** Each was derived by hand while the data set was being designed. A throwaway script
in the run's sandbox then recomputed WE-01 to WE-34 and agreed on every value; it is not committed, because it
would be a second, unreviewed engine (D-011). An independent reviewer, given this document alone, then wrote its own
implementation and reproduced WE-01 to WE-34 exactly (34 of 34); it also found 31 gaps and contradictions in
the prose, none a wrong value, which were fixed in this document afterwards and not re-reviewed (D-017). WE-38 to WE-41 were added in Phase 2's second pull request, written here before any training code, and checked with a throwaway calculator that is not committed (D-011); no independent reviewer has derived them yet. The golden tests in Phases 1 and 2 are the real check. If the engine and a worked example
disagree, the rule in `CLAUDE.md` applies: stop, work out which is wrong, never edit an expected value to pass.

## 14. Acceptance criteria

**Input (Phase 1)**

- AC-I1. A valid data set loads. Each rule in section 4 has a test with a file that breaks it, and the run
  exits 2 naming file, line and column.
- AC-I2. All errors in a run are reported together, in file order then line order.
- AC-I3. Shuffling the rows of any file gives the same loaded data set.

**Model (Phase 1)**

- AC-M1. Models A and B load. Each rule in section 6.4 has a test with a file that breaks it.
- AC-M2. No weight, cap, word list, band or percentage appears in `src/`. A test loads a model with every
  number changed and checks the results change accordingly.

**Scoring and reasons (Phase 1)**

- AC-S1. WE-01 to WE-18 are reproduced by golden tests: score, grade, fit, engagement, every reason's id, kind
  and points, every engagement detail (`hundredths`, `uncapped`, `cap`, `expired`, each event's age and
  percent), and the gaps.
- AC-S2. SB-01 to SB-08 pass (SB-04 and SB-07 in their scoring form).
- AC-S3. `scorebook explain` prints the text form of section 7.5; `scorebook score --json` writes canonical
  JSON. WE-35 to WE-37 exit 2.

**Backtest and comparison (Phase 2)**

- AC-B1. WE-19 to WE-30 are reproduced by golden tests, every count and every percentage string.
- AC-B2. Each leakage rule L-1 to L-6 has a named test. SB-04 holds for the backtest.
- AC-B3. Both limits of section 8.5 are printed on every backtest output.
- AC-C1. WE-31 to WE-34 are reproduced. For every contact, the reason differences add up to the delta.
- AC-C2. No output of `compare` contains "better", "worse", "winner" or "best".
- AC-T1. WE-38 to WE-41 are reproduced: the rows, every coefficient, every point value and `L01`'s reasons.
- AC-T2. L-7 has a named test. Shuffling the rows of any file, or training twice, gives a byte-identical
  trained model. A trained model is refused on another data set and at an earlier cut-off.

**Report (Phase 3)**

- AC-R1. The report renders from the illustrative data set with the network unavailable. No page contains
  `<script`, an `on*=` attribute, or a URL with a scheme.
- AC-R2. SB-09: no digit outside a sourced element. Every `data-source` reference resolves to a cell, row,
  model entry, run value or computed result that exists.
- AC-R3. Every number on `backtest.html` and `compare.html` equals the JSON of the matching command.
- AC-R4. Two runs give byte-identical folders. Accessibility basics are tested: one `h1`, heading levels in
  order, `th` with `scope`, `lang`, text contrast of the palette computed from its values.
- AC-R5. At a 390px viewport no page scrolls sideways; a wide table scrolls inside its own focusable wrapper.
- AC-R6. Every page has one `header`, one `nav`, one `main`, a skip link that is the first focusable element,
  and a `title` no other page shares.

**Demo and closeout (Phase 4)**

- AC-D1. From a fresh clone with only uv installed, the commands in the README score the data set, explain one
  lead, run the backtest, compare the two models and write the report, offline after `uv sync`.
- AC-D2. Every command and output quoted in the README or demo was produced by a run and is committed as a
  transcript that a test regenerates and compares.

## 15. Non-goals

- Reading Shane's or anyone's real HubSpot portal, or any API. No connector, no key, no network, in any phase.
- Any claim that a model predicts wins, or about conversion rates, lift or accuracy in the real world.
- A live model call or machine-learning library. A statistical second model is a decision for Shane (Q1) and,
  if chosen, is written in the standard library.
- Property history, and so a leak-free backtest on edited properties (section 8.5).
- Writing scores back to a CRM, workflows, routing, alerts, or anything that acts on a score.
- Deal value, revenue weighting, pipeline forecasting, attribution.
- Company-level or account-level scoring; buying groups. The unit is the contact.
- Converting date formats, time zones or column names from a real export (Q11).
- Negative scores, or a fit-by-engagement grid (Q4).
- Deployment, hosting, accounts, a web app, a database. Files in, files out.
- Performance claims. No timing or scale figure is stated anywhere.

## 16. Not verified

- **Yardstick was not readable in this run.** The scheduled task's session was not given access to
  `shanelabountyai/yardstick`. The Python pins, ruff and mypy settings and the CI workflow were copied from
  Switchyard, whose `PHASE-1-PLAN.md` says its pins were copied from Yardstick at commit `710c604`. Whether
  Yardstick `main` (`49756c3` at Shane's preflight) still has the same pins is not known (D-002).
- **The HubSpot-shaped column names were written from general knowledge**, not checked against a HubSpot
  export or its documentation. No connector was called. Treat them as look-alikes.
- **The invented names were not searched.** No network lookup was made to check that no real person or company
  shares a name with `Quillfeather Systems`, `Brindlemoor Financial`, `Tansyhollow Health`, `Pebblewick Retail`,
  `Mossgate Software` or the twelve contacts.
- **The worked examples have not been run through the engine**, because there is no engine. See the end of
  section 13 for what was done instead.
- **The text layout of `scorebook explain`** in section 7.5 is a sketch. Phase 1 fixes the widths.
- **The HTML report rules** (section 10) are untested design. Whether "no digit outside a sourced element" is
  practical for every page is a Phase 3 risk; Switchyard met the same rule, which is why it is here.
- Nothing about accessibility has been checked, since no page exists.

## 17. Decisions for Shane

Each has a default that the plan builds. Changing one is a `DECISIONS.md` row and a test change. The matching
default rows are D-005 to D-010, D-012 to D-016 and D-018.

| # | Question | Options | Recommended default |
|---|---|---|---|
| Q1 | Is there a second, statistical model? | (a) None: the comparison is between two points models. (b) A logistic regression written in the standard library, trained only on rows known at the cut-off, with coefficients scaled to integers so its score still breaks down into reasons. (c) A machine-learning library | **(a)** until you choose. (b) is specified at the Phase 2 gate if you want it; it adds a training step, a second kind of leakage (training on the outcome window) and an honest "twelve contacts cannot train anything" problem that needs a larger synthetic set (Q15). (c) is not recommended: it breaks integer-only and byte-identical output |
| Q2 | Shape of decay | (a) A bucket table in the model file (age up to N days counts P percent). (b) A half-life. (c) A straight line to zero | **(a)**. A reader can check any event against the table by eye |
| Q3 | Rounding when decay leaves part of a point | (a) Truncate toward zero, once per rule. (b) Round half up, once per rule. (c) Keep hundredths in the score | **(a)**. One rule, never rounds a positive rule up, and the dropped part is visible as `hundredths` in the reason |
| Q4 | Score scale | (a) One number, 0 to `fit.cap + engagement.cap` (100 in both models), with letter grades. (b) A fit grade and an engagement grade shown as a grid (A1 to D4). (c) Allow negative scores | **(a)**. The subtotals are already on every result, so (b) can be added as a view later without changing the engine |
| Q5 | Who is in a backtest | (a) Every contact created by the cut-off, except those whose deal had already closed. (b) Also leave out anyone with a deal *created* by the cut-off, so only pre-opportunity leads are scored. (c) Everyone | **(a)**. It keeps the population large and states the open-deal limit on the output. (b) is the stricter reading and worth a look once the data set is larger |
| Q6 | How a deal's outcome reaches a contact | (a) Only contacts listed on the deal. (b) Every contact at the deal's company | **(a)**. (b) labels people who never spoke to sales |
| Q7 | Contacts with no closed deal in the window | (a) Counted, shown, left out of rates. (b) Treated as lost | **(a)**. "No deal yet" is not "lost", and (b) makes every rate depend on the window length |
| Q8 | Default outcome window | 60, 90 or 180 days, or no limit | **90**, always overridable with `--window-days` |
| Q9 | What "hot" means | (a) `score >= hot_threshold`, held in the model file, 50 in both models. (b) The top N contacts. (c) Grade A only | **(a)** |
| Q10 | Property values edited after the cut-off | (a) Accept, and say so on every backtest. (b) Require a property-history file | **(a)**. (b) is a real feature with its own contract; not in any phase |
| Q11 | Timestamp format | (a) Only `YYYY-MM-DDTHH:MM:SSZ`. (b) Also the formats a HubSpot export produces, with a portal time zone | **(a)**. (b) needs time-zone data, and a wrong guess silently moves events across a decay boundary |
| Q12 | A bad row in a file | (a) The run fails and lists every bad row. (b) Skip bad rows and report them | **(a)**. A score computed on a silently smaller file is worse than no score |
| Q13 | Reading seniority from a job title | (a) A whole-word list in the model file. (b) A separate seniority column in `contacts.csv`. (c) Substring match | **(a)**. It needs no extra column, and the word list is reviewable data. It will miss titles; the gap line shows which |
| Q14 | License and build-log number | Yardstick is MIT, copyright Lab Intelligence, LLC (per Switchyard D-022); Switchyard has none | **None stated, no `LICENSE` file**, until you say. No build-log number is used anywhere |
| Q15 | A larger synthetic data set for the demo | (a) Only the 12-contact set. (b) Also a few hundred contacts written by a seeded generator under `tools/`, checked in as files, with the generator outside `src/` | **(b), in Phase 4**, specified at the Phase 3 gate. The 12-contact set stays the golden set. A larger set makes the backtest page look like a backtest; its figures are still invented and labelled |
| Q16 | Stand-in for a free webmail domain | (a) `freemail.example.com`. (b) Real provider domains in the model file | **(a)**. Everything stays under `example.com`. A real model would list real domains |
| Q17 | Merge policy | Your prompt for this run says the repository is non-production and merge-if-green | Recorded as D-018 with Switchyard's D-076 conditions. This run merges nothing. Say if scorebook should differ |

## 18. Phase plan

| Phase | Scope | Exit gate |
|---|---|---|
| **0. Scaffold** (this run) | `pyproject.toml`, `uv.lock`, CI, an empty package with `scorebook version`, `fixtures/README.md` | The five gate commands green locally and in CI |
| **1. Pure scoring engine** | CSV and model loading with strict validation, the clock, fit, decay, engagement, reasons, gaps, canonical JSON, `validate`, `score`, `explain`, `check`. The data set and both models as files. Golden cases for WE-01 to WE-18 and WE-35 to WE-37 | CI green; SB-01 to SB-08 green; those 21 worked examples reproduced with no expected value edited |
| **2. Backtest and comparison** | Outcomes, population, the section 8.4 figures, `backtest`, `compare`. Golden cases for WE-19 to WE-34 | CI green; L-1 to L-6 each tested; those 16 worked examples reproduced |
| **3. Static HTML report** | `report`, the pages of section 10.3, source references, SB-09 | Report renders offline from the golden data; every number sourced and resolved; byte-identical twice |
| **4. Demo and closeout** | README quick start, a demo walk-through, the larger seeded data set if Q15 is (b), release notes, an independent review | A clean clone runs the demo offline; every quoted output is a committed transcript |

Detail: `IMPLEMENTATION_PLAN.md`. Not in any phase: deployment, a real portal, a live model call.
