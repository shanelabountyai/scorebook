$ uv run scorebook version
scorebook 0.1.0
Synthetic data only. Illustrative models. Not deployed. No network, no model call.
$ uv run scorebook validate --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml
Synthetic data. Illustrative model.
ok: data set illustrative-12: 12 contacts, 5 companies, 11 deals, 48 events
ok: model model-a
note: 2 contacts have no company: K05, K06
note: job titles matched no band of seniority on 2 contacts: K03, K06
$ uv run scorebook score    --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --as-of 2026-09-01T00:00:00Z
Synthetic data. Illustrative model.
model-a over illustrative-12 as of 2026-09-01T00:00:00Z: 11 contacts scored
rank  contact  score  grade  fit  engagement
   1  K01        100  A       50          50
   2  K11         74  A       40          34
   3  K07         58  B       50           8
   4  K10         55  B       40          15
   5  K02         50  B       30          20
   6  K04         40  C       40           0
   7  K05         35  C       15          20
   8  K09         30  C       30           0
   9  K12         21  D       15           6
  10  K06         20  D        0          20
  11  K03          5  D        5           0
$ uv run scorebook explain K04 --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --as-of 2026-09-01T00:00:00Z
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
$ uv run scorebook backtest --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --cutoff 2026-09-01T00:00:00Z
Synthetic data. Illustrative model.
These figures describe invented records and say nothing about any real funnel.
Backtest of model-a over illustrative-12: cut-off 2026-09-01T00:00:00Z, window 90 days, window end 2026-11-30T00:00:00Z
Contacts in the file 12; excluded 2:
  K06 decided_before_cutoff (D06)
  K08 created_after_cutoff
Population 10: won 5, lost 3, no outcome 2
grade  contacts  won  lost  no outcome  win rate
A             2    2     0           0  2 of 2, 100.00%
B             3    2     1           0  2 of 3, 66.67%
C             3    1     0           2  1 of 1, 100.00%
D             2    0     2           0  0 of 2, 0.00%
Overall win rate: 5 of 8, 62.50%
At the hot threshold (score >= 50), decided contacts only:
  hot and won 4, hot and lost 1, not hot and won 1, not hot and lost 2
  of the hot contacts, won: 4 of 5, 80.00%
  of the won contacts, hot: 4 of 5, 80.00%
Pair ordering, 15 won-lost pairs: in order 14, out of order 1, tied 0; 28 of 30, 93.33%
rank  contact  score  grade  outcome     deals
   1  K01        100  A      won         D01
   2  K11         74  A      won         D09
   3  K07         58  B      won         D07
   4  K10         55  B      won         D07
   5  K02         50  B      lost        D02
   6  K04         40  C      won         D04
   7  K05         35  C      no_outcome  -
   8  K09         30  C      no_outcome  -
   9  K12         21  D      lost        D10
  10  K03          5  D      lost        D03
Limit 1, property snapshots: the CSV files hold each property's value on the day of the export, not on the cut-off day. If a job title or a company's size was edited after the cut-off, this backtest scored the edited value. scorebook cannot see that from the files and does not claim the backtest is free of leakage.
Limit 2, open deals: a contact with an open deal at the cut-off is in the population. Its engagement may partly be the sales process itself (a booked meeting), which flatters any engagement rule.
$ uv run scorebook compare  --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --model-b fixtures/models/illustrative-model-b.yaml --cutoff 2026-09-01T00:00:00Z --contact K10
Synthetic data. Illustrative model.
These figures describe invented records and say nothing about any real funnel.
model-a (A) and model-b (B) over illustrative-12, cut-off 2026-09-01T00:00:00Z, window 90 days, window end 2026-11-30T00:00:00Z
contact  A score  A grade  B score  B grade  delta  outcome
K10           55  B             32  C          -23  won
K04           40  C             20  D          -20  won
K07           58  B             40  C          -18  won
K09           30  C             15  D          -15  no_outcome
K02           50  B             38  C          -12  lost
K05           35  C             45  C          +10  no_outcome
K03            5  D              0  D           -5  lost
K11           74  A             72  A           -2  won
K12           21  D             20  D           -1  lost
K01          100  A            100  A           +0  won
Grade movement (A to B):
  A to A: 2 (K01, K11)
  B to C: 3 (K02, K07, K10)
  C to C: 1 (K05)
  C to D: 2 (K04, K09)
  D to D: 2 (K03, K12)
Hot under A only: K02 (lost), K07 (won), K10 (won)
Hot under B only: none
Backtest figures, model-a (A):
  Population 10: won 5, lost 3, no outcome 2
  grade  contacts  won  lost  no outcome  win rate
  A             2    2     0           0  2 of 2, 100.00%
  B             3    2     1           0  2 of 3, 66.67%
  C             3    1     0           2  1 of 1, 100.00%
  D             2    0     2           0  0 of 2, 0.00%
  Overall win rate: 5 of 8, 62.50%
  At the hot threshold (score >= 50), decided contacts only:
    hot and won 4, hot and lost 1, not hot and won 1, not hot and lost 2
    of the hot contacts, won: 4 of 5, 80.00%
    of the won contacts, hot: 4 of 5, 80.00%
  Pair ordering, 15 won-lost pairs: in order 14, out of order 1, tied 0; 28 of 30, 93.33%
Backtest figures, model-b (B):
  Population 10: won 5, lost 3, no outcome 2
  grade  contacts  won  lost  no outcome  win rate
  A             2    2     0           0  2 of 2, 100.00%
  B             0    0     0           0  0 of 0, n/a
  C             4    2     1           1  2 of 3, 66.67%
  D             4    1     2           1  1 of 3, 33.33%
  Overall win rate: 5 of 8, 62.50%
  At the hot threshold (score >= 50), decided contacts only:
    hot and won 2, hot and lost 0, not hot and won 3, not hot and lost 3
    of the hot contacts, won: 2 of 2, 100.00%
    of the won contacts, hot: 2 of 5, 40.00%
  Pair ordering, 15 won-lost pairs: in order 12, out of order 2, tied 1; 25 of 30, 83.33%
Reason difference for K10 (B minus A):
reason                             A       B  difference
seniority-manager                 10      10          +0
size-200-1999                     15  absent         -15
industry-target                   10       5          -5
country-target                     5  absent          -5
eng-webinar                       10       7          -3
eng-open                           5  absent          -5
size-50-1999                  absent      10         +10
total                                                -23
Limit 1, property snapshots: the CSV files hold each property's value on the day of the export, not on the cut-off day. If a job title or a company's size was edited after the cut-off, this backtest scored the edited value. scorebook cannot see that from the files and does not claim the backtest is free of leakage.
Limit 2, open deals: a contact with an open deal at the cut-off is in the population. Its engagement may partly be the sales process itself (a booked meeting), which flatters any engagement rule.
$ uv run scorebook check fixtures/cases/s01-model-a-at-s.yaml
Synthetic data. Illustrative model.
ok s01-model-a-at-s (WE-01, WE-02, WE-03, WE-04, WE-05, WE-06, WE-07, WE-09, WE-10, WE-11, WE-12, WE-13)
$ mkdir -p out
$ uv run scorebook report   --data fixtures/datasets/illustrative-12 --model fixtures/models/illustrative-model-a.yaml --model-b fixtures/models/illustrative-model-b.yaml --cutoff 2026-09-01T00:00:00Z --out out/report
Synthetic data. Illustrative model.
These figures describe invented records and say nothing about any real funnel.
wrote 17 pages to out/report; open out/report/index.html
$ uv run scorebook train    --data fixtures/datasets/synthetic-300 --spec fixtures/models/illustrative-logistic-spec.yaml --cutoff 2026-09-01T00:00:00Z --out out/trained-logistic-a.yaml
Synthetic data. Illustrative model.
These figures describe invented records and say nothing about any real funnel.
Trained logistic-a on synthetic-300: features as of 2026-06-03T00:00:00Z, outcomes from deals closing after it up to 2026-09-01T00:00:00Z
Rows 39: won 16, lost 23; excluded 153
feature            coefficient  points
seniority-exec         2306970      46
seniority-manager     -1056598     -21
size-200-1999          -188960      -3
size-50-199            1209293      24
size-2000-plus         -158186      -3
industry-target         -29612       0
industry-adjacent     -1113001     -22
country-target         -683297     -13
free-email             -354912      -7
eng-meeting             797885      15
eng-form                260797       5
eng-pricing             863460      17
eng-webinar            -474217      -9
eng-click              -847446     -16
eng-open               1248798      24
eng-unsubscribe          49181       0
intercept             -1268908  not scored
Coefficients are in millionths. Points are coefficient x scale / 1000000, truncated (scale 20).
wrote out/trained-logistic-a.yaml
$ uv run scorebook compare  --data fixtures/datasets/synthetic-300 --model fixtures/models/illustrative-model-a.yaml --model-b fixtures/models/trained-logistic-a.yaml --cutoff 2026-09-01T00:00:00Z
Synthetic data. Illustrative model.
These figures describe invented records and say nothing about any real funnel.
model-a (A) and logistic-a (B) over synthetic-300, cut-off 2026-09-01T00:00:00Z, window 90 days, window end 2026-11-30T00:00:00Z
contact  A score  A grade  B score  B grade  delta  outcome
K163          31  C             92  A          +61  lost
K142          43  C             94  A          +51  no_outcome
K247          11  D             62  B          +51  no_outcome
K116          39  C              0  D          -39  no_outcome
K297          21  D             60  B          +39  no_outcome
K043          26  D             63  B          +37  won
K114          30  C             67  B          +37  no_outcome
K124          44  C             81  A          +37  no_outcome
K012          35  C              0  D          -35  no_outcome
K159          35  C              0  D          -35  no_outcome
K278          51  B             86  A          +35  won
K293          35  C              0  D          -35  no_outcome
K294          35  C              0  D          -35  no_outcome
K250          35  C              2  D          -33  no_outcome
K147          12  D             44  C          +32  no_outcome
K271          32  C              0  D          -32  lost
K032          31  C              0  D          -31  lost
K082          19  D             50  B          +31  no_outcome
K036          30  C              0  D          -30  no_outcome
K008          35  C             64  B          +29  no_outcome
K089           1  D             30  C          +29  no_outcome
K104           0  D             29  D          +29  no_outcome
K055           2  D             30  C          +28  no_outcome
K210          46  C             74  A          +28  no_outcome
K098          30  C              3  D          -27  no_outcome
K015          41  C             67  B          +26  no_outcome
K058          26  D              0  D          -26  no_outcome
K229          54  B             80  A          +26  no_outcome
K289          26  D              0  D          -26  lost
K010          25  D              0  D          -25  lost
K061          10  D             35  C          +25  no_outcome
K080          25  D              0  D          -25  won
K153          25  D              0  D          -25  no_outcome
K184          25  D             50  B          +25  no_outcome
K260          25  D             50  B          +25  no_outcome
K272          11  D             36  C          +25  no_outcome
K300          25  D              0  D          -25  no_outcome
K019          24  D              0  D          -24  no_outcome
K198          50  B             74  A          +24  no_outcome
K270          30  C              6  D          -24  no_outcome
K013           0  D             23  D          +23  no_outcome
K076          37  C             14  D          -23  won
K093           0  D             23  D          +23  lost
K131          36  C             59  B          +23  won
K267          25  D              2  D          -23  no_outcome
K107          20  D             42  C          +22  no_outcome
K154          28  D             50  B          +22  no_outcome
K253          22  D              0  D          -22  no_outcome
K001          40  C             61  B          +21  no_outcome
K081          21  D              0  D          -21  no_outcome
K094          35  C             56  B          +21  won
K133          25  D             46  C          +21  no_outcome
K140          30  C              9  D          -21  no_outcome
K166          29  D              8  D          -21  lost
K243          51  B             30  C          -21  no_outcome
K048          36  C             56  B          +20  no_outcome
K070          20  D              0  D          -20  no_outcome
K074          20  D              0  D          -20  no_outcome
K083          20  D              0  D          -20  no_outcome
K084          20  D              0  D          -20  lost
K190          10  D             30  C          +20  no_outcome
K203          20  D              0  D          -20  won
K222          20  D              0  D          -20  no_outcome
K245          43  C             63  B          +20  no_outcome
K285          20  D              0  D          -20  no_outcome
K290          20  D              0  D          -20  no_outcome
K291          20  D              0  D          -20  no_outcome
K039          25  D              6  D          -19  no_outcome
K047          11  D             30  C          +19  no_outcome
K102          41  C             60  B          +19  lost
K227          30  C             49  C          +19  won
K248          45  C             64  B          +19  won
K258          19  D              0  D          -19  won
K038          21  D              3  D          -18  no_outcome
K065          20  D              2  D          -18  no_outcome
K156          30  C             48  C          +18  no_outcome
K192          18  D              0  D          -18  lost
K269          30  C             48  C          +18  no_outcome
K283          30  C             12  D          -18  no_outcome
K060          20  D              3  D          -17  lost
K085          17  D              0  D          -17  no_outcome
K144          20  D              3  D          -17  no_outcome
K169          21  D              4  D          -17  won
K170          14  D             31  C          +17  no_outcome
K201          30  C             47  C          +17  no_outcome
K226          50  B             67  B          +17  won
K236           0  D             17  D          +17  lost
K292          32  C             48  C          +16  lost
K005          45  C             30  C          -15  no_outcome
K031          15  D              0  D          -15  no_outcome
K064          15  D              0  D          -15  no_outcome
K105          40  C             55  B          +15  no_outcome
K109          15  D              0  D          -15  no_outcome
K119          34  C             49  C          +15  no_outcome
K122          15  D              0  D          -15  no_outcome
K177          45  C             30  C          -15  no_outcome
K181          15  D              0  D          -15  lost
K195          25  D             10  D          -15  no_outcome
K241          15  D              0  D          -15  lost
K249          15  D              0  D          -15  no_outcome
K255          35  C             50  B          +15  won
K261          15  D              0  D          -15  no_outcome
K284          15  D              0  D          -15  no_outcome
K025          28  D             14  D          -14  no_outcome
K092          10  D             24  D          +14  no_outcome
K100          20  D              6  D          -14  no_outcome
K117          10  D             24  D          +14  lost
K141          29  D             15  D          -14  no_outcome
K194          10  D             24  D          +14  no_outcome
K204          10  D             24  D          +14  no_outcome
K262          20  D              6  D          -14  won
K263          25  D             39  C          +14  no_outcome
K004          30  C             43  C          +13  no_outcome
K014          30  C             43  C          +13  no_outcome
K028          30  C             43  C          +13  no_outcome
K037          25  D             12  D          -13  no_outcome
K044          15  D              2  D          -13  won
K056          30  C             43  C          +13  no_outcome
K160           5  D             18  D          +13  no_outcome
K191          30  C             43  C          +13  no_outcome
K021           0  D             12  D          +12  no_outcome
K071          35  C             23  D          -12  no_outcome
K103          36  C             24  D          -12  no_outcome
K187           0  D             12  D          +12  no_outcome
K216          35  C             23  D          -12  no_outcome
K240          21  D             33  C          +12  no_outcome
K296          35  C             23  D          -12  no_outcome
K006          41  C             30  C          -11  no_outcome
K078           5  D             16  D          +11  lost
K097          31  C             20  D          -11  won
K118          35  C             46  C          +11  lost
K189          35  C             46  C          +11  no_outcome
K205          45  C             56  B          +11  lost
K206          11  D              0  D          -11  no_outcome
K244          21  D             10  D          -11  no_outcome
K033          53  B             43  C          -10  won
K050          10  D              0  D          -10  no_outcome
K063          10  D              0  D          -10  no_outcome
K086          10  D              0  D          -10  no_outcome
K164          10  D              0  D          -10  no_outcome
K178          10  D              0  D          -10  no_outcome
K202          10  D              0  D          -10  no_outcome
K209          40  C             50  B          +10  no_outcome
K218          10  D              0  D          -10  no_outcome
K239          10  D              0  D          -10  no_outcome
K251          10  D              0  D          -10  no_outcome
K273          10  D              0  D          -10  lost
K275          10  D              0  D          -10  no_outcome
K057           9  D              0  D           -9  no_outcome
K134          15  D              6  D           -9  no_outcome
K041          25  D             17  D           -8  no_outcome
K108          20  D             12  D           -8  no_outcome
K264          16  D             24  D           +8  no_outcome
K007          50  B             43  C           -7  lost
K017          51  B             44  C           -7  no_outcome
K155          15  D              8  D           -7  lost
K281          25  D             18  D           -7  lost
K023          30  C             24  D           -6  no_outcome
K067           0  D              6  D           +6  no_outcome
K115          30  C             36  C           +6  no_outcome
K219          22  D             16  D           -6  no_outcome
K225          17  D             11  D           -6  no_outcome
K256          12  D             18  D           +6  no_outcome
K034          35  C             30  C           -5  no_outcome
K049          35  C             30  C           -5  no_outcome
K059          65  B             70  A           +5  no_outcome
K075          45  C             50  B           +5  no_outcome
K101           5  D              0  D           -5  no_outcome
K183          35  C             30  C           -5  no_outcome
K232          45  C             50  B           +5  no_outcome
K274           5  D              0  D           -5  no_outcome
K276           5  D              0  D           -5  no_outcome
K279          45  C             50  B           +5  no_outcome
K162          20  D             24  D           +4  no_outcome
K165          36  C             32  C           -4  no_outcome
K196          15  D             11  D           -4  no_outcome
K016          15  D             12  D           -3  lost
K040          15  D             12  D           -3  no_outcome
K128           1  D              4  D           +3  no_outcome
K132          40  C             43  C           +3  no_outcome
K145          15  D             12  D           -3  lost
K149          21  D             24  D           +3  no_outcome
K152          15  D             18  D           +3  no_outcome
K167          35  C             38  C           +3  lost
K168          15  D             18  D           +3  no_outcome
K176           3  D              0  D           -3  no_outcome
K199          15  D             12  D           -3  no_outcome
K233          40  C             43  C           +3  won
K277          15  D             12  D           -3  lost
K051          10  D             12  D           +2  no_outcome
K120          10  D             12  D           +2  won
K175          15  D             17  D           +2  no_outcome
K215          10  D             12  D           +2  no_outcome
K287          26  D             24  D           -2  no_outcome
K096           5  D              6  D           +1  no_outcome
K110          23  D             24  D           +1  no_outcome
K151           5  D              4  D           -1  lost
K221          15  D             14  D           -1  no_outcome
K295          26  D             25  D           -1  lost
K073           0  D              0  D           +0  no_outcome
K126          26  D             26  D           +0  no_outcome
K148           0  D              0  D           +0  no_outcome
K157          50  B             50  B           +0  no_outcome
K242          30  C             30  C           +0  won
K299           0  D              0  D           +0  lost
Grade movement (A to B):
  B to A: 4 (K059, K198, K229, K278)
  B to B: 2 (K157, K226)
  B to C: 4 (K007, K017, K033, K243)
  C to A: 4 (K124, K142, K163, K210)
  C to B: 17 (K001, K008, K015, K048, K075, K094, K102, K105, K114, K131, K205, K209, K232, K245, K248, K255, K279)
  C to C: 25 (K004, K005, K006, K014, K028, K034, K049, K056, K115, K118, K119, K132, K156, K165, K167, K177, K183, K189, K191, K201, K227, K233, K242, K269, K292)
  C to D: 20 (K012, K023, K032, K036, K071, K076, K097, K098, K103, K116, K140, K159, K216, K250, K270, K271, K283, K293, K294, K296)
  D to B: 7 (K043, K082, K154, K184, K247, K260, K297)
  D to C: 12 (K047, K055, K061, K089, K107, K133, K147, K170, K190, K240, K263, K272)
  D to D: 110 (K010, K013, K016, K019, K021, K025, K031, K037, K038, K039, K040, K041, K044, K050, K051, K057, K058, K060, K063, K064, K065, K067, K070, K073, K074, K078, K080, K081, K083, K084, K085, K086, K092, K093, K096, K100, K101, K104, K108, K109, K110, K117, K120, K122, K126, K128, K134, K141, K144, K145, K148, K149, K151, K152, K153, K155, K160, K162, K164, K166, K168, K169, K175, K176, K178, K181, K187, K192, K194, K195, K196, K199, K202, K203, K204, K206, K215, K218, K219, K221, K222, K225, K236, K239, K241, K244, K249, K251, K253, K256, K258, K261, K262, K264, K267, K273, K274, K275, K276, K277, K281, K284, K285, K287, K289, K290, K291, K295, K299, K300)
Hot under A only: K007 (lost), K017 (no_outcome), K033 (won), K243 (no_outcome)
Hot under B only: K001 (no_outcome), K008 (no_outcome), K015 (no_outcome), K043 (won), K048 (no_outcome), K075 (no_outcome), K082 (no_outcome), K094 (won), K102 (lost), K105 (no_outcome), K114 (no_outcome), K124 (no_outcome), K131 (won), K142 (no_outcome), K154 (no_outcome), K163 (lost), K184 (no_outcome), K205 (lost), K209 (no_outcome), K210 (no_outcome), K232 (no_outcome), K245 (no_outcome), K247 (no_outcome), K248 (won), K255 (won), K260 (no_outcome), K279 (no_outcome), K297 (no_outcome)
Backtest figures, model-a (A):
  Population 205: won 20, lost 30, no outcome 155
  grade  contacts  won  lost  no outcome  win rate
  A             0    0     0           0  0 of 0, n/a
  B            10    3     1           6  3 of 4, 75.00%
  C            66    9     8          49  9 of 17, 52.94%
  D           129    8    21         100  8 of 29, 27.59%
  Overall win rate: 20 of 50, 40.00%
  At the hot threshold (score >= 50), decided contacts only:
    hot and won 3, hot and lost 1, not hot and won 17, not hot and lost 29
    of the hot contacts, won: 3 of 4, 75.00%
    of the won contacts, hot: 3 of 20, 15.00%
  Pair ordering, 600 won-lost pairs: in order 415, out of order 161, tied 24; 854 of 1200, 71.17%
Backtest figures, logistic-a (B):
  Population 205: won 20, lost 30, no outcome 155
  grade  contacts  won  lost  no outcome  win rate
  A             8    1     1           6  1 of 2, 50.00%
  B            26    6     2          18  6 of 8, 75.00%
  C            41    4     4          33  4 of 8, 50.00%
  D           130    9    23          98  9 of 32, 28.13%
  Overall win rate: 20 of 50, 40.00%
  At the hot threshold (score >= 50), decided contacts only:
    hot and won 7, hot and lost 3, not hot and won 13, not hot and lost 27
    of the hot contacts, won: 7 of 10, 70.00%
    of the won contacts, hot: 7 of 20, 35.00%
  Pair ordering, 600 won-lost pairs: in order 380, out of order 183, tied 37; 797 of 1200, 66.42%
Limit 1, property snapshots: the CSV files hold each property's value on the day of the export, not on the cut-off day. If a job title or a company's size was edited after the cut-off, this backtest scored the edited value. scorebook cannot see that from the files and does not claim the backtest is free of leakage.
Limit 2, open deals: a contact with an open deal at the cut-off is in the population. Its engagement may partly be the sales process itself (a booked meeting), which flatters any engagement rule.
