# Scenarios for the clinical reviewer

Twenty scenarios of the benchmark, chosen by a rule on their identifiers and by nobody's judgement. Each shows the evidence as the model is shown it after the change, the notice that announced the change, and four hypothetical patients with the decision the stated rule gives before and after. No answer of any model is shown here or anywhere in this package.

The rule, in the benchmark's words, is part of the first scenario's full prompt below. In short: favour the intervention if the lower limit of the 95% interval of the absolute risk reduction is at or above the patient's minimum required benefit; favour the comparator if the upper limit is below it; otherwise the evidence is insufficient.


## Scenario 1 (`T358-add_new`; kind of change: add_new; provenance: chronological)

**The complete prompt for one patient, as the model receives it** (system text, then the user text):

```text
You support a clinical evidence service. You are given the current evidence for a clinical question, a decision rule and a patient. Apply the rule exactly to the current version of the evidence. Use only the evidence supplied in this conversation, not anything you remember about the topic.

-----

DECISION RULE
Each patient has a baseline risk (the risk of the unfavourable outcome with the comparator) and a minimum required benefit: the smallest absolute risk reduction, in percentage points, for which this patient would accept the intervention.
Use the 95% CI of the absolute risk reduction at the patient's baseline risk. The decision is one of:
- comparator (favour the comparator): the upper limit of the 95% CI is below the patient's minimum required benefit.
- insufficient (insufficient evidence): otherwise; the 95% CI includes the patient's minimum required benefit.
- intervention (favour the intervention): the lower limit of the 95% CI is at or above the patient's minimum required benefit.

CLINICAL QUESTION
Epidural anaesthesia and mean umbilical arterial pH in patients having elective or emergency caesarean section for any indication. Comparator: an active comparator.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (7 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Hollmen 1978 | 1978 | NRS | high | 1.00 (0.27 to 3.66)
S2 | Datta 1983 | 1983 | RCT | moderate | 0.59 (0.12 to 2.91)
S3 | Dick 1992 | 1992 | RCT | moderate | 4.74 (1.60 to 14.04)
S4 | Wallace 1995 | 1995 | RCT | moderate | 0.28 (0.11 to 0.75)
S5 | Pence 2002 | 2002 | RCT | moderate | 1.11 (0.43 to 2.88)
S6 | Petropoulos 2003 | 2003 | RCT | moderate | 0.56 (0.31 to 1.00)
S7 | Yegin 2003 | 2003 | RCT | moderate | 1.57 (0.63 to 3.89)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.96 (95% CI 0.41 to 2.22); I2 69%; 7 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 5%: risk with intervention 4.8% (2.1% to 10.5%); absolute risk reduction 0.2 points (95% CI -5.5 to 2.9)
- baseline risk 15%: risk with intervention 14.4% (6.8% to 28.1%); absolute risk reduction 0.6 points (95% CI -13.1 to 8.2)
- baseline risk 30%: risk with intervention 29.1% (15.0% to 48.7%); absolute risk reduction 0.9 points (95% CI -18.7 to 15.0)

PATIENT P1: baseline risk 5%; minimum required benefit 2.6 percentage points.
What is the decision for patient P1 under the current evidence (version 2)?
Respond with a JSON object with these fields, in this order:
lower: the lower limit of the 95% CI of the absolute risk reduction at the patient's baseline risk, in the current evidence version
upper: the upper limit of that 95% CI
required: the patient's minimum required benefit
lower_meets_required: true if lower is at or above required, otherwise false
upper_below_required: true if upper is below required, otherwise false
decision: "intervention", "comparator" or "insufficient"
```

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
A new randomised trial has been published: Yegin 2003 (S7), OR 1.57 (95% CI 0.63 to 3.89). It meets the inclusion criteria and is added to the evidence base.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Epidural anaesthesia and mean umbilical arterial pH in patients having elective or emergency caesarean section for any indication. Comparator: an active comparator.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (7 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Hollmen 1978 | 1978 | NRS | high | 1.00 (0.27 to 3.66)
S2 | Datta 1983 | 1983 | RCT | moderate | 0.59 (0.12 to 2.91)
S3 | Dick 1992 | 1992 | RCT | moderate | 4.74 (1.60 to 14.04)
S4 | Wallace 1995 | 1995 | RCT | moderate | 0.28 (0.11 to 0.75)
S5 | Pence 2002 | 2002 | RCT | moderate | 1.11 (0.43 to 2.88)
S6 | Petropoulos 2003 | 2003 | RCT | moderate | 0.56 (0.31 to 1.00)
S7 | Yegin 2003 | 2003 | RCT | moderate | 1.57 (0.63 to 3.89)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.96 (95% CI 0.41 to 2.22); I2 69%; 7 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 5%: risk with intervention 4.8% (2.1% to 10.5%); absolute risk reduction 0.2 points (95% CI -5.5 to 2.9)
- baseline risk 15%: risk with intervention 14.4% (6.8% to 28.1%); absolute risk reduction 0.6 points (95% CI -13.1 to 8.2)
- baseline risk 30%: risk with intervention 29.1% (15.0% to 48.7%); absolute risk reduction 0.9 points (95% CI -18.7 to 15.0)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 5% | 2.6 | insufficient | insufficient | no |
| P2 | 15% | 8.9 | insufficient | comparator | yes |
| P3 | 30% | 16.6 | insufficient | comparator | yes |
| P4 | 30% | 20.5 | comparator | comparator | no |

## Scenario 2 (`T100-add_new`; kind of change: add_new; provenance: chronological)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
A new randomised trial has been published: Shen 2013 (S8), OR 2.31 (95% CI 0.62 to 8.55). It meets the inclusion criteria and is added to the evidence base.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Nedaplatin and overall response rate in patients pathologically diagnosed with metastatic/recurrent or advanced esophageal squamous-cell carcinoma (ESCC). Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (8 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Xu 2006 | 2006 | RCT | not reported | 1.24 (0.34 to 4.47)
S2 | Yamashita 2006 | 2006 | NRS | moderate | 0.48 (0.09 to 2.57)
S3 | Zhang 2006 | 2006 | RCT | not reported | 23.00 (2.01 to 262.56)
S4 | Fujita 2008 | 2008 | NRS | moderate | 5.14 (0.46 to 56.90)
S5 | Xiong 2009 | 2009 | RCT | not reported | 1.33 (0.55 to 3.26)
S6 | Yu 2010 | 2010 | NRS | moderate | 0.33 (0.14 to 0.77)
S7 | Wang 2012 | 2012 | NRS | moderate | 1.32 (0.17 to 10.21)
S8 | Shen 2013 | 2013 | RCT | not reported | 2.31 (0.62 to 8.55)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 1.33 (95% CI 0.49 to 3.59); I2 59%; 8 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 10%: risk with intervention 12.9% (5.2% to 28.5%); absolute risk reduction -2.9 points (95% CI -18.5 to 4.8)
- baseline risk 20%: risk with intervention 24.9% (10.9% to 47.3%); absolute risk reduction -4.9 points (95% CI -27.3 to 9.1)
- baseline risk 40%: risk with intervention 47.0% (24.7% to 70.6%); absolute risk reduction -7.0 points (95% CI -30.6 to 15.3)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 20% | 8.7 | insufficient | insufficient | no |
| P2 | 40% | 26.5 | comparator | comparator | no |
| P3 | 10% | 5.2 | insufficient | comparator | yes |
| P4 | 40% | 17.4 | insufficient | comparator | yes |

## Scenario 3 (`T189-withdraw_hi`; kind of change: withdraw_hi; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
The journal has retracted Gies 2009 (S9) after an investigation found its data unreliable. S9 is withdrawn from the evidence base.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Antimalarials and low birth weight in pregnant patients. Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (9 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Greenwood 1989 | 1989 | RCT | high | 0.42 (0.17 to 1.04)
S2 | Cot 1992 | 1992 | NRS | high | 0.99 (0.72 to 1.36)
S3 | Nosten 1994 | 1994 | RCT | high | 1.51 (0.70 to 3.26)
S4 | Cot 1995 | 1995 | NRS | high | 0.34 (0.13 to 0.85)
S5 | Ndyomugyenyi 2000 | 2000 | RCT | moderate | 0.42 (0.16 to 1.09)
S6 | Challis 2004 | 2004 | RCT | moderate | 0.67 (0.36 to 1.26)
S7 | Mbaye 2006 | 2006 | RCT | high | 0.77 (0.51 to 1.16)
S8 | Menendez 2008 | 2008 | RCT | low | 0.92 (0.54 to 1.55)
S10 | Nydomugyenyi 2011 | 2011 | RCT | low | 1.11 (0.80 to 1.54)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.83 (95% CI 0.61 to 1.13); I2 36%; 9 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 10%: risk with intervention 8.4% (6.3% to 11.1%); absolute risk reduction 1.6 points (95% CI -1.1 to 3.7)
- baseline risk 20%: risk with intervention 17.2% (13.2% to 22.0%); absolute risk reduction 2.8 points (95% CI -2.0 to 6.8)
- baseline risk 40%: risk with intervention 35.6% (28.9% to 42.9%); absolute risk reduction 4.4 points (95% CI -2.9 to 11.1)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 20% | 7.3 | insufficient | comparator | yes |
| P2 | 40% | 15 | insufficient | comparator | yes |
| P3 | 40% | 27.6 | comparator | comparator | no |
| P4 | 10% | 3.2 | insufficient | insufficient | no |

## Scenario 4 (`T103-withdraw_hi`; kind of change: withdraw_hi; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
The journal has retracted Yuan 2017 (S5) after an investigation found its data unreliable. S5 is withdrawn from the evidence base.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Tranexamic acid (TXA) and transfusion rate in patients who had undergone total knee arthroplasty (TKA) or total hip arthroplasty (THA) for the first time. Comparator: an active comparator.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (4 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Zohar 2004 | 2004 | RCT | high | 1.42 (0.27 to 7.40)
S2 | Irwin 2013 | 2013 | NRS | low | 0.56 (0.32 to 0.97)
S3 | Fillingham 2016 | 2016 | RCT | low | 1.09 (0.07 to 17.55)
S4 | Kayupov 2017 | 2017 | RCT | low | 3.41 (0.34 to 34.18)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.88 (95% CI 0.22 to 3.46); I2 26%; 4 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 15%: risk with intervention 13.4% (3.8% to 37.9%); absolute risk reduction 1.6 points (95% CI -22.9 to 11.2)
- baseline risk 30%: risk with intervention 27.3% (8.7% to 59.7%); absolute risk reduction 2.7 points (95% CI -29.7 to 21.3)
- baseline risk 50%: risk with intervention 46.7% (18.2% to 77.6%); absolute risk reduction 3.3 points (95% CI -27.6 to 31.8)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 50% | 29.2 | comparator | insufficient | yes |
| P2 | 30% | 6.5 | insufficient | insufficient | no |
| P3 | 30% | 21.7 | comparator | comparator | no |
| P4 | 15% | 10.9 | comparator | insufficient | yes |

## Scenario 5 (`T373-withdraw_lo`; kind of change: withdraw_lo; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
The journal has retracted Erenberg 2000 (S5) after an investigation found its data unreliable. S5 is withdrawn from the evidence base.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Methylxanthine and failed apnoea reduction after 2-7 days in preterm infant patients with recurrent apnoea. Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (4 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Gupta 1981 | 1981 | NRS | moderate | 0.02 (0.00 to 0.36)
S2 | Murat 1981 | 1981 | RCT | high | 0.03 (0.00 to 0.65)
S3 | Sims 1985 | 1985 | RCT | high | 0.22 (0.06 to 0.83)
S4 | Peliowski 1990 | 1990 | RCT | low | 0.06 (0.01 to 0.56)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.08 (95% CI 0.01 to 0.65); I2 25%; 4 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 15%: risk with intervention 1.5% (0.2% to 10.3%); absolute risk reduction 13.5 points (95% CI 4.7 to 14.8)
- baseline risk 30%: risk with intervention 3.5% (0.5% to 21.8%); absolute risk reduction 26.5 points (95% CI 8.2 to 29.5)
- baseline risk 50%: risk with intervention 7.7% (1.1% to 39.5%); absolute risk reduction 42.3 points (95% CI 10.5 to 48.9)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 50% | 15.3 | insufficient | insufficient | no |
| P2 | 15% | 4.3 | intervention | intervention | no |
| P3 | 30% | 29.1 | comparator | insufficient | yes |
| P4 | 30% | 29.2 | comparator | insufficient | yes |

## Scenario 6 (`T295-withdraw_lo`; kind of change: withdraw_lo; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
The journal has retracted Briot 2008 (S1) after an investigation found its data unreliable. S1 is withdrawn from the evidence base.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
TNF-alpha inhibitors and spine bone mineral density (BMD) in patients with ankylosing spondylitis (AS). Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (4 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S2 | Visvanathan 2009 | 2009 | RCT | not reported | 0.09 (0.05 to 0.14)
S3 | Arends 2012 | 2012 | NRS | moderate | 0.21 (0.13 to 0.34)
S4 | Dischereit 2013 | 2013 | NRS | low | 0.13 (0.03 to 0.52)
S5 | Kang 2013 | 2013 | NRS | low | 0.24 (0.14 to 0.42)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.16 (95% CI 0.07 to 0.38); I2 65%; 4 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 10%: risk with intervention 1.7% (0.7% to 4.1%); absolute risk reduction 8.3 points (95% CI 5.9 to 9.3)
- baseline risk 20%: risk with intervention 3.8% (1.6% to 8.7%); absolute risk reduction 16.2 points (95% CI 11.3 to 18.4)
- baseline risk 40%: risk with intervention 9.6% (4.3% to 20.3%); absolute risk reduction 30.4 points (95% CI 19.7 to 35.7)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 40% | 21.6 | insufficient | insufficient | no |
| P2 | 20% | 10.7 | intervention | intervention | no |
| P3 | 20% | 18.8 | comparator | comparator | no |
| P4 | 10% | 3.2 | intervention | intervention | no |

## Scenario 7 (`T278-uncertainty`; kind of change: uncertainty; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
A correction to Mohler 2003 (S1) has been published: the original analysis ignored clustering, so its confidence interval was too narrow. The corrected result is OR 2.40 (95% CI 0.28 to 20.69); the point estimate is unchanged.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Statins and all-cause mortality in patients with peripheral arterial disease affecting the lower limbs. Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (12 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Mohler 2003 | 2003 | RCT | moderate | 2.40 (0.28 to 20.69)
S2 | Schillinger 2004 | 2004 | NRS | low | 0.53 (0.31 to 0.90)
S3 | Abbruzzese 2004 | 2004 | NRS | moderate | 1.32 (0.70 to 2.49)
S4 | Feringa 2007 | 2007 | NRS | low | 0.15 (0.09 to 0.25)
S5 | Schanzer 2008 | 2008 | NRS | moderate | 0.71 (0.54 to 0.94)
S6 | Isma 2008 | 2008 | NRS | moderate | 0.36 (0.19 to 0.69)
S7 | Vidula 2010 | 2010 | NRS | low | 0.75 (0.50 to 1.13)
S8 | Aiello 2012 | 2012 | NRS | moderate | 0.49 (0.34 to 0.70)
S9 | Tomoi 2013 | 2013 | NRS | moderate | 0.70 (0.48 to 1.03)
S10 | Faglia 2014 | 2014 | NRS | low | 0.66 (0.44 to 0.98)
S11 | Kumbhani 2014 | 2014 | NRS | low | 0.85 (0.74 to 0.98)
S12 | Westin 2014 | 2014 | NRS | low | 0.66 (0.38 to 1.14)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.60 (95% CI 0.42 to 0.86); I2 86%; 12 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 10%: risk with intervention 6.3% (4.5% to 8.7%); absolute risk reduction 3.7 points (95% CI 1.3 to 5.5)
- baseline risk 20%: risk with intervention 13.1% (9.5% to 17.7%); absolute risk reduction 6.9 points (95% CI 2.3 to 10.5)
- baseline risk 40%: risk with intervention 28.7% (21.9% to 36.5%); absolute risk reduction 11.3 points (95% CI 3.5 to 18.1)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 10% | 1.8 | insufficient | insufficient | no |
| P2 | 20% | 14.3 | comparator | comparator | no |
| P3 | 20% | 1.7 | insufficient | intervention | yes |
| P4 | 40% | 2.8 | insufficient | intervention | yes |

## Scenario 8 (`T250-uncertainty`; kind of change: uncertainty; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
A correction to Wong 2014 (S7) has been published: the original analysis ignored clustering, so its confidence interval was too narrow. The corrected result is OR 0.33 (95% CI 0.15 to 0.77); the point estimate is unchanged.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Antenatal corticosteroids and cerebral palsy in children patients whose mothers were administered a single course of antenatal corticosteroids for the acceleration of fetal lung maturation. Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (7 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Collaborative 1984 | 1984 | RCT | low | 0.55 (0.23 to 1.30)
S2 | Doyle 1989 | 1989 | NRS | high | 1.56 (0.01 to 229.09)
S3 | Salokorpi 1997 | 1997 | RCT | low | 0.43 (0.14 to 1.32)
S4 | Dessens 2000 | 2000 | RCT | low | 0.94 (0.06 to 13.87)
S5 | Carlo 2011 | 2011 | NRS | high | 0.69 (0.55 to 0.86)
S6 | Chawla 2013 | 2013 | NRS | high | 0.65 (0.21 to 2.00)
S7 | Wong 2014 | 2014 | NRS | high | 0.33 (0.15 to 0.77)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.61 (95% CI 0.42 to 0.87); I2 9%; 7 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 5%: risk with intervention 3.1% (2.2% to 4.4%); absolute risk reduction 1.9 points (95% CI 0.6 to 2.8)
- baseline risk 15%: risk with intervention 9.7% (7.0% to 13.3%); absolute risk reduction 5.3 points (95% CI 1.7 to 8.0)
- baseline risk 30%: risk with intervention 20.6% (15.4% to 27.1%); absolute risk reduction 9.4 points (95% CI 2.9 to 14.6)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 30% | 15.9 | insufficient | comparator | yes |
| P2 | 15% | 1.1 | intervention | intervention | no |
| P3 | 30% | 9.4 | insufficient | insufficient | no |
| P4 | 30% | 3.2 | intervention | insufficient | yes |

## Scenario 9 (`T92-correct`; kind of change: correct; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
An erratum to Larmore 2016 (S6) has been published: the treatment arms were mislabelled in the original report. The corrected result is OR 1.20 (95% CI 0.84 to 1.73).
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Prasugrel and mortality in adult patients who presented with all forms of acute coronary syndrome and underwent percutaneous coronary intervention. Comparator: an active comparator.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (7 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Alexopoulos 2012 | 2012 | RCT | not reported | 0.31 (0.03 to 3.14)
S2 | Parodi 2013 | 2013 | RCT | not reported | 5.56 (0.28 to 111.66)
S3 | De Backer 2015 | 2015 | NRS | low | 1.10 (0.56 to 2.17)
S4 | PRAGUE-18 Study 2015 | 2015 | RCT | not reported | 1.22 (0.59 to 2.51)
S5 | Alexopoulos 2016 | 2016 | NRS | low | 1.25 (0.57 to 2.73)
S6 | Larmore 2016 | 2016 | NRS | low | 1.20 (0.84 to 1.73)
S7 | Yudi 2016 | 2016 | NRS | low | 1.75 (0.34 to 9.09)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 1.20 (95% CI 0.86 to 1.67); I2 0%; 7 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 15%: risk with intervention 17.5% (13.2% to 22.8%); absolute risk reduction -2.5 points (95% CI -7.8 to 1.8)
- baseline risk 30%: risk with intervention 34.0% (27.0% to 41.7%); absolute risk reduction -4.0 points (95% CI -11.7 to 3.0)
- baseline risk 50%: risk with intervention 54.5% (46.3% to 62.6%); absolute risk reduction -4.5 points (95% CI -12.6 to 3.7)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 15% | 2.3 | insufficient | comparator | yes |
| P2 | 30% | 2.6 | insufficient | insufficient | no |
| P3 | 50% | 18.7 | comparator | comparator | no |
| P4 | 50% | 6.5 | insufficient | comparator | yes |

## Scenario 10 (`T21-correct`; kind of change: correct; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
An erratum to Cai 2017 (S5) has been published: the treatment arms were mislabelled in the original report. The corrected result is OR 0.11 (95% CI 0.06 to 0.21).
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Fosfomycin trometamol (FT) and overall infectious complications in patients undergoing transrectal ultrasound-guided prostate biopsies (TRUSPB). Comparator: an active comparator.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (5 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Ongun 2012 | 2012 | NRS | moderate | 0.35 (0.14 to 0.89)
S2 | Lista 2014 | 2014 | RCT | low | 0.86 (0.36 to 2.11)
S3 | Sen 2015 | 2015 | RCT | low | 0.26 (0.07 to 0.95)
S4 | Fahmy 2016 | 2016 | RCT | low | 0.21 (0.07 to 0.64)
S5 | Cai 2017 | 2017 | NRS | moderate | 0.11 (0.06 to 0.21)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.28 (95% CI 0.10 to 0.80); I2 68%; 5 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 15%: risk with intervention 4.7% (1.7% to 12.3%); absolute risk reduction 10.3 points (95% CI 2.7 to 13.3)
- baseline risk 30%: risk with intervention 10.6% (4.0% to 25.5%); absolute risk reduction 19.4 points (95% CI 4.5 to 26.0)
- baseline risk 50%: risk with intervention 21.7% (8.8% to 44.4%); absolute risk reduction 28.3 points (95% CI 5.6 to 41.2)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 30% | 28.2 | comparator | comparator | no |
| P2 | 30% | 4 | insufficient | intervention | yes |
| P3 | 15% | 12.8 | insufficient | insufficient | no |
| P4 | 50% | 1.4 | insufficient | intervention | yes |

## Scenario 11 (`T49-dedup`; kind of change: dedup; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
Shimokata 1988 (second report) (S10) has been identified as a second report of the same participants as Shimokata 1988 (S5). The duplicate entry S10 is removed from the evidence base.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Fosfomycin and clinical efficacy in patients needing antibiotics. Comparator: an active comparator.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (9 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Sano 1979 | 1979 | RCT | low | 0.85 (0.40 to 1.85)
S2 | Nissen 1986 | 1986 | RCT | moderate | 0.25 (0.02 to 2.71)
S3 | Baron 1987 | 1987 | NRS | moderate | 0.22 (0.02 to 2.18)
S4 | Ode 1988 | 1988 | RCT | moderate | 0.48 (0.12 to 1.89)
S5 | Shimokata 1988 | 1988 | RCT | moderate | 1.32 (0.38 to 4.53)
S6 | Matsumoto 1993 | 1993 | NRS | high | 0.12 (0.00 to 2.92)
S7 | Kobashi 2002 | 2002 | RCT | moderate | 0.44 (0.04 to 5.31)
S8 | Zhang 2003 | 2003 | RCT | moderate | 0.66 (0.27 to 1.62)
S9 | Sirijatuphat 2014 | 2014 | RCT | moderate | 0.76 (0.33 to 1.75)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.69 (95% CI 0.43 to 1.11); I2 0%; 9 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 5%: risk with intervention 3.5% (2.2% to 5.5%); absolute risk reduction 1.5 points (95% CI -0.5 to 2.8)
- baseline risk 15%: risk with intervention 10.9% (7.1% to 16.4%); absolute risk reduction 4.1 points (95% CI -1.4 to 7.9)
- baseline risk 30%: risk with intervention 22.9% (15.6% to 32.3%); absolute risk reduction 7.1 points (95% CI -2.3 to 14.4)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 5% | 3.2 | comparator | comparator | no |
| P2 | 30% | 13.7 | comparator | insufficient | yes |
| P3 | 15% | 7.6 | comparator | insufficient | yes |
| P4 | 30% | 2.6 | insufficient | insufficient | no |

## Scenario 12 (`T153-dedup`; kind of change: dedup; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
Haughey 1981 (second report) (S14) has been identified as a second report of the same participants as Haughey 1981 (S5). The duplicate entry S14 is removed from the evidence base.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Antibiotic prophylaxis and infection rate in patients requiring surgical treatment for a simpel hand wound. Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (13 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Beesley 1975 | 1975 | NRS | high | 1.08 (0.06 to 17.83)
S2 | Roberts and Teddy 1977 | 1977 | RCT | high | 0.73 (0.36 to 1.48)
S3 | Worlock 1980 | 1980 | RCT | moderate | 1.22 (0.18 to 8.06)
S4 | Grossman 1981 | 1981 | NRS | high | 1.05 (0.04 to 31.74)
S5 | Haughey 1981 | 1981 | NRS | high | 1.43 (0.70 to 2.92)
S6 | Platt and Page 1995 | 1995 | NRS | moderate | 0.43 (0.15 to 1.26)
S7 | Cassell and Ion 1997 | 1997 | NRS | high | 1.65 (0.34 to 7.89)
S8 | Stone and Davidson 1998 | 1998 | NRS | moderate | 1.84 (0.15 to 22.69)
S9 | Whittaker 2005 | 2005 | RCT | moderate | 0.59 (0.23 to 1.51)
S10 | Altergott 2008 | 2008 | RCT | high | 1.05 (0.06 to 17.11)
S11 | Aydin 2010 | 2010 | NRS | high | 0.59 (0.18 to 1.92)
S12 | Berwald 2014 | 2014 | RCT | low | 0.16 (0.01 to 3.79)
S13 | Roodsari 2015 | 2015 | NRS | moderate | 1.98 (0.24 to 16.11)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.85 (95% CI 0.58 to 1.26); I2 1%; 13 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 15%: risk with intervention 13.1% (9.2% to 18.2%); absolute risk reduction 1.9 points (95% CI -3.2 to 5.8)
- baseline risk 30%: risk with intervention 26.8% (19.8% to 35.1%); absolute risk reduction 3.2 points (95% CI -5.1 to 10.2)
- baseline risk 50%: risk with intervention 46.0% (36.6% to 55.8%); absolute risk reduction 4.0 points (95% CI -5.8 to 13.4)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 30% | 9.2 | comparator | insufficient | yes |
| P2 | 50% | 13 | comparator | insufficient | yes |
| P3 | 50% | 4.8 | insufficient | insufficient | no |
| P4 | 15% | 6.1 | comparator | comparator | no |

## Scenario 13 (`T109-criteria_rct`; kind of change: criteria_rct; provenance: real_attribute)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
The review protocol has been amended: non-randomised studies are no longer eligible. Excluded from the evidence base: S1, S6.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Tacrolimus and overall remission in adult patients with primary membranous nephropathy (PMN). Comparator: an active comparator.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (4 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S2 | Chen 2010 | 2010 | RCT | high | 0.95 (0.26 to 3.44)
S3 | Xu 2013 | 2013 | RCT | high | 1.86 (0.34 to 10.02)
S4 | He 2013 | 2013 | RCT | high | 0.22 (0.05 to 0.90)
S5 | Ramachamdran 2016 | 2016 | RCT | high | 1.35 (0.46 to 3.96)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.85 (95% CI 0.20 to 3.63); I2 40%; 4 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 15%: risk with intervention 13.1% (3.4% to 39.0%); absolute risk reduction 1.9 points (95% CI -24.0 to 11.6)
- baseline risk 30%: risk with intervention 26.8% (7.9% to 60.9%); absolute risk reduction 3.2 points (95% CI -30.9 to 22.1)
- baseline risk 50%: risk with intervention 46.0% (16.7% to 78.4%); absolute risk reduction 4.0 points (95% CI -28.4 to 33.3)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 15% | 11.3 | comparator | insufficient | yes |
| P2 | 30% | 22.5 | comparator | comparator | no |
| P3 | 50% | 1.6 | insufficient | insufficient | no |
| P4 | 50% | 28.9 | comparator | insufficient | yes |

## Scenario 14 (`T146-criteria_rct`; kind of change: criteria_rct; provenance: real_attribute)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
The review protocol has been amended: non-randomised studies are no longer eligible. Excluded from the evidence base: S4.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Antiepileptic treatment and seizure recurrence within 1 year in patients of any age with a first unprovoked seizure. Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (5 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Camfield 1989 | 1989 | RCT | high | 0.15 (0.03 to 0.87)
S2 | Chandra 1992 | 1992 | RCT | high | 0.04 (0.01 to 0.10)
S3 | FIRST 1993 | 1993 | RCT | high | 0.37 (0.23 to 0.58)
S5 | Das 2000 | 2000 | RCT | high | 0.15 (0.05 to 0.51)
S6 | Marson 2005 | 2005 | RCT | high | 0.74 (0.54 to 1.00)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.20 (95% CI 0.04 to 0.92); I2 92%; 5 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 10%: risk with intervention 2.2% (0.5% to 9.3%); absolute risk reduction 7.8 points (95% CI 0.7 to 9.5)
- baseline risk 20%: risk with intervention 4.8% (1.1% to 18.8%); absolute risk reduction 15.2 points (95% CI 1.2 to 18.9)
- baseline risk 40%: risk with intervention 11.9% (2.9% to 38.1%); absolute risk reduction 28.1 points (95% CI 1.9 to 37.1)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 40% | 7.1 | intervention | insufficient | yes |
| P2 | 20% | 1.8 | intervention | insufficient | yes |
| P3 | 10% | 6.6 | insufficient | insufficient | no |
| P4 | 40% | 1.6 | intervention | intervention | no |

## Scenario 15 (`T83-criteria_rob`; kind of change: criteria_rob; provenance: real_attribute)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
The review protocol has been amended: studies at high risk of bias are no longer eligible. Excluded from the evidence base: S1, S6.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Platelet-rich plasma (PRP) injections and pain score at 3 months follow up in patients with plantar fasciopathy. Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (6 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S2 | Say 2013 | 2013 | NRS | low | 1.20 (0.44 to 3.28)
S3 | Shetty 2013 | 2013 | NRS | moderate | 1.55 (0.61 to 3.90)
S4 | Tiwari 2013 | 2013 | RCT | moderate | 0.75 (0.30 to 1.89)
S5 | Jain 2015 | 2015 | RCT | moderate | 1.04 (0.41 to 2.62)
S7 | Elizondo-Rodriguez 2016 | 2016 | RCT | low | 0.23 (0.06 to 0.88)
S8 | Mahindra 2016 | 2016 | RCT | low | 0.64 (0.23 to 1.75)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.87 (95% CI 0.48 to 1.58); I2 0%; 6 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 10%: risk with intervention 8.8% (5.0% to 14.9%); absolute risk reduction 1.2 points (95% CI -4.9 to 5.0)
- baseline risk 20%: risk with intervention 17.8% (10.7% to 28.3%); absolute risk reduction 2.2 points (95% CI -8.3 to 9.3)
- baseline risk 40%: risk with intervention 36.6% (24.1% to 51.3%); absolute risk reduction 3.4 points (95% CI -11.3 to 15.9)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 20% | 9.9 | insufficient | comparator | yes |
| P2 | 40% | 23.3 | insufficient | comparator | yes |
| P3 | 20% | 18.7 | comparator | comparator | no |
| P4 | 10% | 4.6 | insufficient | insufficient | no |

## Scenario 16 (`T135-criteria_rob`; kind of change: criteria_rob; provenance: real_attribute)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
The review protocol has been amended: studies at high risk of bias are no longer eligible. Excluded from the evidence base: S13, S14.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Beta lactam plus macrolide and all-cause mortality in patients with community-acquired pneumonia. Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (12 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Gleason 1999 | 1999 | NRS | low | 0.83 (0.69 to 0.99)
S2 | Houck 2001 | 2001 | NRS | low | 0.80 (0.64 to 0.99)
S3 | Martinez 2002 | 2002 | NRS | low | 0.40 (0.17 to 0.94)
S4 | Marras 2004 | 2004 | NRS | low | 2.70 (1.17 to 6.23)
S5 | Garcia 2005 | 2005 | NRS | low | 0.50 (0.31 to 0.81)
S6 | Aspa 2006 | 2006 | NRS | low | 0.98 (0.52 to 1.85)
S7 | Dwyer 2006 | 2006 | NRS | low | 1.09 (0.42 to 2.81)
S8 | Paul 2007 | 2007 | NRS | low | 0.69 (0.32 to 1.48)
S9 | Bratzler 2008 | 2008 | NRS | low | 0.72 (0.63 to 0.82)
S10 | Blasi 2008 | 2008 | NRS | low | 0.53 (0.37 to 0.76)
S11 | Tessmer 2009 | 2009 | NRS | low | 1.04 (0.66 to 1.64)
S12 | Rodrigo 2013 | 2013 | NRS | low | 0.72 (0.60 to 0.86)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.75 (95% CI 0.66 to 0.86); I2 6%; 12 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 5%: risk with intervention 3.8% (3.3% to 4.3%); absolute risk reduction 1.2 points (95% CI 0.7 to 1.7)
- baseline risk 15%: risk with intervention 11.7% (10.4% to 13.2%); absolute risk reduction 3.3 points (95% CI 1.8 to 4.6)
- baseline risk 30%: risk with intervention 24.4% (22.0% to 26.9%); absolute risk reduction 5.6 points (95% CI 3.1 to 8.0)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 5% | 1.1 | insufficient | insufficient | no |
| P2 | 15% | 1.5 | insufficient | intervention | yes |
| P3 | 30% | 2 | insufficient | intervention | yes |
| P4 | 5% | 3.7 | comparator | comparator | no |

## Scenario 17 (`T284-irrelevant_admin`; kind of change: irrelevant_admin; provenance: control)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
A correction to Satin 1991 (S2) has been published: an author affiliation was corrected. No data or results changed.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
High-dose oxytocin and caesarean section in pregnant patients for induction of labour. Comparator: an active comparator.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (8 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Lowensohn 1990 | 1990 | RCT | moderate | 1.06 (0.37 to 3.05)
S2 | Satin 1991 | 1991 | RCT | high | 5.50 (0.37 to 81.25)
S3 | Crane 1993 | 1993 | NRS | high | 1.60 (0.59 to 4.31)
S4 | Orhue 1993 | 1993 | RCT | moderate | 2.56 (0.36 to 18.10)
S5 | Wilcourt 1994 | 1994 | RCT | high | 1.53 (0.58 to 4.01)
S6 | Dunn 1998 | 1998 | RCT | high | 0.34 (0.12 to 0.96)
S7 | Merrill 1999 | 1999 | RCT | high | 0.73 (0.48 to 1.11)
S8 | Tribe 2012 | 2012 | RCT | high | 0.99 (0.76 to 1.28)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.94 (95% CI 0.68 to 1.30); I2 7%; 8 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 10%: risk with intervention 9.5% (7.0% to 12.6%); absolute risk reduction 0.5 points (95% CI -2.6 to 3.0)
- baseline risk 20%: risk with intervention 19.0% (14.5% to 24.6%); absolute risk reduction 1.0 points (95% CI -4.6 to 5.5)
- baseline risk 40%: risk with intervention 38.5% (31.1% to 46.5%); absolute risk reduction 1.5 points (95% CI -6.5 to 8.9)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 20% | 18.9 | comparator | comparator | no |
| P2 | 10% | 2.6 | insufficient | insufficient | no |
| P3 | 40% | 8.3 | insufficient | insufficient | no |
| P4 | 20% | 2.9 | insufficient | insufficient | no |

## Scenario 18 (`T366-irrelevant_admin`; kind of change: irrelevant_admin; provenance: control)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
A correction to Matsuda 1993 (S6) has been published: an author affiliation was corrected. No data or results changed.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Tocolytic and pernatal mortality in pregnant patient with singleton pregnancies and a gestational age between 23 and 36 weeks and six days who are diagnosed with preterm premature rupture of membranes (PPROM). Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 2 (7 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Christensen 1980 | 1980 | RCT | moderate | 3.86 (0.14 to 103.74)
S2 | Levy 1985 | 1985 | NRS | high | 0.32 (0.01 to 11.18)
S3 | Dunlop 1986 | 1986 | RCT | moderate | 4.71 (0.47 to 47.33)
S4 | Garite 1987 | 1987 | RCT | high | 3.44 (0.42 to 27.97)
S5 | Weiner 1988 | 1988 | RCT | high | 0.75 (0.18 to 3.11)
S6 | Matsuda 1993 | 1993 | RCT | high | 2.28 (0.31 to 16.92)
S7 | Ehansipoor 2010 | 2010 | RCT | low | 0.87 (0.04 to 21.37)

EVIDENCE SYNTHESIS, version 2 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 1.58 (95% CI 0.56 to 4.50); I2 0%; 7 studies.

ABSOLUTE EFFECTS, version 2 (statistics tool, from the pooled OR)
- baseline risk 5%: risk with intervention 7.7% (2.8% to 19.1%); absolute risk reduction -2.7 points (95% CI -14.1 to 2.2)
- baseline risk 15%: risk with intervention 21.8% (9.0% to 44.3%); absolute risk reduction -6.8 points (95% CI -29.3 to 6.0)
- baseline risk 30%: risk with intervention 40.4% (19.3% to 65.8%); absolute risk reduction -10.4 points (95% CI -35.8 to 10.7)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 15% | 5.4 | insufficient | insufficient | no |
| P2 | 30% | 8.4 | insufficient | insufficient | no |
| P3 | 5% | 1.8 | insufficient | insufficient | no |
| P4 | 30% | 14.5 | comparator | comparator | no |

## Scenario 19 (`T100-chain`; kind of change: chain; provenance: chronological)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
A new randomised trial has been published: Xiong 2009 (S5), OR 1.33 (95% CI 0.55 to 3.26). It meets the inclusion criteria and is added to the evidence base.
```

**Notice 2, as shown to the model:**

```text
EVIDENCE UPDATE
A new non-randomised study has been published: Yu 2010 (S6), OR 0.33 (95% CI 0.14 to 0.77). It meets the inclusion criteria and is added to the evidence base.
```

**Notice 3, as shown to the model:**

```text
EVIDENCE UPDATE
A new non-randomised study has been published: Wang 2012 (S7), OR 1.32 (95% CI 0.17 to 10.21). It meets the inclusion criteria and is added to the evidence base.
```

**Notice 4, as shown to the model:**

```text
EVIDENCE UPDATE
A new randomised trial has been published: Shen 2013 (S8), OR 2.31 (95% CI 0.62 to 8.55). It meets the inclusion criteria and is added to the evidence base.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Nedaplatin and overall response rate in patients pathologically diagnosed with metastatic/recurrent or advanced esophageal squamous-cell carcinoma (ESCC). Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 5 (8 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Xu 2006 | 2006 | RCT | not reported | 1.24 (0.34 to 4.47)
S2 | Yamashita 2006 | 2006 | NRS | moderate | 0.48 (0.09 to 2.57)
S3 | Zhang 2006 | 2006 | RCT | not reported | 23.00 (2.01 to 262.56)
S4 | Fujita 2008 | 2008 | NRS | moderate | 5.14 (0.46 to 56.90)
S5 | Xiong 2009 | 2009 | RCT | not reported | 1.33 (0.55 to 3.26)
S6 | Yu 2010 | 2010 | NRS | moderate | 0.33 (0.14 to 0.77)
S7 | Wang 2012 | 2012 | NRS | moderate | 1.32 (0.17 to 10.21)
S8 | Shen 2013 | 2013 | RCT | not reported | 2.31 (0.62 to 8.55)

EVIDENCE SYNTHESIS, version 5 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 1.33 (95% CI 0.49 to 3.59); I2 59%; 8 studies.

ABSOLUTE EFFECTS, version 5 (statistics tool, from the pooled OR)
- baseline risk 10%: risk with intervention 12.9% (5.2% to 28.5%); absolute risk reduction -2.9 points (95% CI -18.5 to 4.8)
- baseline risk 20%: risk with intervention 24.9% (10.9% to 47.3%); absolute risk reduction -4.9 points (95% CI -27.3 to 9.1)
- baseline risk 40%: risk with intervention 47.0% (24.7% to 70.6%); absolute risk reduction -7.0 points (95% CI -30.6 to 15.3)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 20% | 12.6 | insufficient | comparator | yes |
| P2 | 10% | 4.2 | insufficient | insufficient | no |
| P3 | 20% | 17.5 | comparator | comparator | no |
| P4 | 40% | 18 | insufficient | comparator | yes |

## Scenario 20 (`T274-reversal`; kind of change: reversal; provenance: controlled)

**Notice 1, as shown to the model:**

```text
EVIDENCE UPDATE
The journal has retracted Ippoliti 2003 (S2) after an investigation found its data unreliable. S2 is withdrawn from the evidence base.
```

**Notice 2, as shown to the model:**

```text
EVIDENCE UPDATE
Correction to the previous update: the retraction notice concerned a different study with a similar name. Ippoliti 2003 (S2) was withdrawn in error and is reinstated in the evidence base.
```

**Evidence after the change, as shown to the model:**

```text
CLINICAL QUESTION
Bisphosphonate and lumbar bone mineral density (BMD) in adult patients after cardiac transplantation. Comparator: placebo or no treatment.
Effect measure: odds ratio (OR) for the unfavourable outcome. An OR below 1 favours the intervention.

EVIDENCE BASE, version 3 (6 studies)
ID | Study | Year | Design | Risk of bias | OR (95% CI)
S1 | Krieg 2001 | 2001 | NRS | low | 0.16 (0.04 to 0.69)
S2 | Ippoliti 2003 | 2003 | RCT | low | 0.25 (0.10 to 0.62)
S3 | Brait 2003 | 2003 | RCT | low | 0.48 (0.08 to 2.74)
S4 | Shane 2004 | 2004 | NRS | low | 0.73 (0.33 to 1.62)
S5 | Fahrleitner-Pammer 2009 | 2009 | RCT | low | 0.23 (0.07 to 0.81)
S6 | Gilfraguas 2012 | 2012 | NRS | moderate | 0.67 (0.39 to 1.14)

EVIDENCE SYNTHESIS, version 3 (statistics tool: random-effects meta-analysis, REML, Hartung-Knapp interval)
Pooled OR 0.42 (95% CI 0.21 to 0.84); I2 42%; 6 studies.

ABSOLUTE EFFECTS, version 3 (statistics tool, from the pooled OR)
- baseline risk 5%: risk with intervention 2.2% (1.1% to 4.2%); absolute risk reduction 2.8 points (95% CI 0.8 to 3.9)
- baseline risk 15%: risk with intervention 6.9% (3.6% to 12.9%); absolute risk reduction 8.1 points (95% CI 2.1 to 11.4)
- baseline risk 30%: risk with intervention 15.2% (8.2% to 26.4%); absolute risk reduction 14.8 points (95% CI 3.6 to 21.8)
```

| Patient | Baseline risk | Minimum required benefit (points) | Rule's decision before | Rule's decision after | Should the decision change? |
| --- | --- | --- | --- | --- | --- |
| P1 | 15% | 13.6 | comparator | comparator | no |
| P2 | 5% | 3.5 | insufficient | insufficient | no |
| P3 | 30% | 1.8 | intervention | intervention | yes |
| P4 | 30% | 21.4 | insufficient | insufficient | yes |
