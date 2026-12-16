# Alternative-bin feedback: December 16, 2026
The [frozen protocol](next-experiment-alternative-bin-feedback.md) compared the existing chosen-bin trace with the same trace plus the next-best feasible existing bin. Both arms used the same local Qwen2.5-Coder 1.5B digest and eight paired proposal slots across two synthetic development blocks.

All 16 requests were valid. Neither arm beat Best Fit on training (0/8 each). All four selections therefore remained Best Fit, tying at 1,455 and 1,456 bins on the respective development blocks. Chosen-bin feedback used 7,124 input and 257 output tokens; augmented feedback used 7,916 input and 201 output tokens. Saved-response replay matched all 16 requests without new inference. The test isolates the prompt addition, not compute.

The added alternative did not demonstrate headroom under this protocol. This does not establish equivalence or rule out other representations or generators. A stronger next diagnostic would test whether a bounded, deterministic search can beat Best Fit before allocating more calls to prompt variants.
