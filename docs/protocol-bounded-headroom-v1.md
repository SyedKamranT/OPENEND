# Prospective deterministic bounded headroom test

Use synthetic development blocks 0 and 1, master 2026121606, with 12 streams per
family in each train and development partition. No model calls, random mutations,
native code, or tuning after scores. Serialize and hash the full canonical registry,
protocol and source snapshot before generating either training suite.

The score family is `-gap + c * term`, with terms in this order: normalized bin index,
item/residual fraction, exact-fit flag, and normalized gap × normalized item size.
For each term use coefficients in order -10, -4, -2, -1, -0.5, -0.25, 0.25, 0.5, 1,
2, 4, 10. This is 48 canonical candidates, plus First Fit, Best Fit and Worst Fit
as reference controls, not 48 distinct behaviors. Use the existing bounded JSON
interpreter and its usual feasible-bin and tie rules.

Select the strict training winner over Best Fit, breaking ties by earliest registry
entry; otherwise keep Best Fit. Evaluate all three controls on each split. Freeze
and hash both blocks' selections and training evidence before loading either
development partition; evaluate only the selected policy and controls there.
Report bins overall and by family. Screen against the reference with most favorable
aggregate bins (reference order breaks ties): at least 1% fewer bins and at most 5%
more bins in each family, on each partition separately.

Training headroom is not generalization. A zero result limits only this specific score
family and budget; development cannot establish superiority or novelty.
