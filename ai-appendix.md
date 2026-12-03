*Model and date:* claude 12/2/26

*Version 1 prompt:*

```
[Prep] Act as an applied economist who has been asked to referee an
impact evaluation for a foundation board.

[Request] I have three identification strategies on the same question:
covariate adjustment, IV using distance to office, and RD on an
eligibility cutoff. Write Python that runs a specification curve --
every reasonable combination of covariate set, bandwidth, and sample
restriction -- and plots the resulting estimates ordered by magnitude
with their confidence intervals, annotated by which choices produced
each one.

[Iterate] numpy, pandas, statsmodels, matplotlib. Reuse my data frame
and my estimator functions from src/identification.py.

[Mechanism Check] Explain what a specification curve can establish and
what it cannot -- in particular why a curve that is mostly positive is
not evidence that the effect is positive.

[Evaluate] Looking at my curve, which single analytical choice moves
the estimate most? That is the assumption my report has to defend.
```

*Reply:*

I wrote `spec_curve.py`. I couldn't see `src/identification.py` (nothing was uploaded), so I haven't run it. The imports and function signatures in the first block (CONFIG and adapters) are my guesses and need editing to match yours. Each adapter should return `(estimate, se, n)`. Everything after that block doesn't depend on your estimator code.

**What the script does**
- **Grid:** it crosses strategy (OLS, IV, RD), four nested covariate sets and four sample restrictions. For RD it also varies the bandwidth, as multiples of your optimal bandwidth (0.5x to 2x).
- **Failures:** a specification that errors is printed, not silently dropped.
- **Plot:** the top panel shows estimates sorted by magnitude with 95% CIs, and CIs that include zero are faded. The bottom panel marks which choices produced each estimate, so reading down a column tells you what a given spec was. The min and max specs are labeled directly.
- **Attribution:** `attribute_variation` reports, for each choice dimension, the spread in mean estimates across its levels and how much R² drops when that dimension is removed. It runs on the pooled curve and within each strategy.

## What a specification curve can and cannot establish

**It can show:**
- **Fragility:** whether a result depends on defensible but arbitrary analyst choices.
- **Concentration:** whether the estimates cluster, or whether a few choices produce the sign and significance.
- **Which choice matters:** the attribution step turns "it's sensitive" into "it's sensitive to this".

**It cannot show that the effect is positive, for four reasons:**
1. **Specifications are not independent evidence.** They are re-analyses of the same data with overlapping samples and shared errors. A hundred specs that are 80% positive are closer to one noisy draw than to a hundred. Counting them does not add up to a vote.
2. **The grid only varies choices you thought of.** If every specification inherits the same bias (an unobserved confounder in the covariate-adjusted ones, an exclusion-restriction failure in the IV), they all move together. A curve can be tightly positive and tightly wrong. It tests robustness to analyst discretion, not validity of identification.
3. **Pooling mixes different estimands.** OLS estimates an average effect under selection on observables. IV estimates a complier effect for people moved by distance. RD estimates a local effect at the cutoff. A pooled curve combines different parameters, and it is not a distribution of estimates of one number.
4. **Grid composition is arbitrary.** Adding five covariate sets that differ trivially changes the share positive without changing any evidence. "Mostly positive" depends on how you built the grid.

For the board, I'd report the curve within each strategy. Identification evidence for each strategy (balance, a first-stage F-statistic, a manipulation test at the cutoff) is the real argument for a causal claim. The curve then supports a statement like "the conclusion does not hinge on discretionary choices".

## Your last question

I can't say which choice moves your estimate most, because there is no curve yet. Nothing in this conversation contains your results. Run the script and read the within-strategy tables first, since "method" will dominate the pooled one almost by construction. Then check a few things:
- **Large `R2_drop` for `method`:** this is expected and not a finding, because the strategies estimate different things.
- **Large `bw` effect within RD:** this is the usual culprit. If the estimate moves with bandwidth, the report has to defend local linearity and the absence of manipulation near the cutoff.
- **Large `covars` effect within OLS or IV:** the controls are doing identification work, which weakens the "as-good-as-random" claim.
- **Large `sample` effect:** usually attrition or outlier handling. The report needs to argue which sample matches the policy population.

If you paste the attribution output or the CSV, I'll tell you which assumption the report needs to defend.

*Version 2 prompt:* 

```


[Prep] Act as an applied economist who has been asked to referee an
impact evaluation for a foundation board.

[Request] I have three identification strategies on the same question:
covariate adjustment, IV using distance to office, and RD on an
eligibility cutoff. Write Python that runs a specification curve --
every reasonable combination of covariate set, bandwidth, and sample
restriction -- and plots the resulting estimates ordered by magnitude
with their confidence intervals, annotated by which choices produced
each one.

[Iterate] numpy, pandas, statsmodels, matplotlib. Reuse my data frame
and my estimator functions from src/identification.py.

[Mechanism Check] Explain what a specification curve can establish and
what it cannot -- in particular why a curve that is mostly positive is
not evidence that the effect is positive.

[Evaluate] Looking at my curve, which single analytical choice moves
the estimate most? That is the assumption my report has to defend.that the following are the only functions in identification.py. selection_on_observables(data: pd.DataFrame, cutoff: float) -> float , instrumental_variables(data: pd.DataFrame, cutoff: float) -> float, fuzzy_rd(data: pd.DataFrame, cutoff: float) -> float
```

*Reply:*

Two constraints in what you described shape the code, so I'll flag them first:

1. **Your functions return a bare float.** There are no standard errors and no covariate or bandwidth arguments. So the code gets CIs by bootstrap, and gets bandwidth and sample restrictions by subsetting the frame before calling your functions.
2. **Covariate sets only work if your functions read covariates from `data`.** I implement them by dropping columns, which has an effect only if your functions use whatever columns are present. The code checks this and warns if dropping covariates never changes any estimate.

A version of this script already exists in the outputs folder, and I didn't write it in this conversation. I'll read it before deciding whether to touch it.

`spec_curve.py` runs end to end with stand-in estimators. I could not run `attribute_variation` because statsmodels isn't installable in my sandbox, so run it once on your side.

A script of this name already existed in the outputs folder. I kept it, since it was stronger than what I was drafting, and fixed one bug: its `__main__` block imported a `load_data` that your `identification.py` doesn't have. Set the CONFIG block and the data loader in `__main__`.

**What it does**
- **Grid:** It crosses estimator, covariate set, sample restriction, and fuzzy-RD bandwidth. That is 96 specifications as configured. Bandwidth varies only for fuzzy RD, because a local window around the cutoff isn't a meaningful choice for the other two.
- **Confidence intervals:** Your functions return only a float, so the CIs are percentile bootstrap intervals. All specifications share the same resamples. Restrictions and windows are re-applied inside each draw. You can set `CLUSTER` to cluster the resampling.
- **Plot:** The upper panel shows estimates ordered by magnitude with their CIs, with CIs that exclude zero drawn solid and the rest faded. The lower panel is an indicator matrix showing which choices produced each estimate.
- **Sensitivity attribution:** `attribute_variation` reports the range of mean estimates and the R² lost when each choice is dropped. It does this pooled and within each estimator.

**Check this before you trust the covariate dimension.** Your functions take no covariate argument, so covariate sets only work if they read whatever columns are present. `probe_covariate_sensitivity` runs first and flags any estimator that returns identical numbers across covariate sets. In my test the fuzzy-RD stub was flagged because it ignored covariates, which shows the probe works. If yours is flagged too, that dimension is decorative for that estimator.

**What a specification curve can and cannot establish**

It can show that a result is not an artifact of one defensible-looking choice. It also shows how much of the spread comes from analyst discretion rather than sampling noise, and which choices drive the spread.

It cannot establish the sign of the effect, for these reasons:
- **Shared identifying assumptions.** If the curve is mostly positive because most specifications share the same bias, such as omitted confounders, a weak or invalid instrument, or manipulation at the cutoff, then agreement among them is not independent confirmation. The specifications are highly correlated draws from one dataset and one set of assumptions.
- **The grid is chosen by the analyst.** Share positive is a count over whatever you chose to include, and the counts change if you add or remove specifications. It is not a probability that the effect is positive.
- **The estimators answer different questions.** Covariate adjustment targets an average effect under selection on observables. IV and fuzzy RD target local effects for compliers, and for fuzzy RD only those near the cutoff. Differences between estimators are partly differences in estimand, not bias.
- **No joint inference.** Many CIs excluding zero is not a valid test of the null. A proper joint test requires bootstrapping under the null, which the script does not do.
- **Specifications are not equally credible.** Averaging or counting treats a poorly identified specification the same as a good one. Credibility has to come from the design, using tests such as a McCrary density check, covariate balance at the cutoff, and instrument relevance and exclusion.

**Which choice moves the estimate most**

I can't answer that yet, because I haven't seen your curve or data. The script's output will answer it directly. Read the within-estimator tables first, because the pooled table will almost certainly rank estimator choice first just because the estimators are different estimands.

The pattern to watch for is a large `range_of_means` and `R2_drop` for estimator choice, together with fuzzy-RD estimates moving a lot across bandwidths. That would mean your report has to defend the identifying assumption behind the estimator you headline, rather than any tuning choice. If you paste the output tables, I can help you read them and frame that defense.