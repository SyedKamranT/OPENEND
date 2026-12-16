# Best Fit feedback diagnostic, December 16, 2026

The [prospective plan](next-experiment-best-fit-feedback.md) used 16 local Qwen2.5-Coder 1.5B requests at a fixed model digest, across two new synthetic training/development blocks. Each block used four matched seeds per arm: original prompt versus original prompt plus one bounded training-only trace with chosen-bin residuals. No request included development streams.

All 16 proposals were valid. Neither arm beat Best Fit on training (0/8 each), so all four arm/block selections fell back to Best Fit. Both arms used 1,475 and 1,463 bins on the respective development blocks. Control consumed 3,944 input and 179 output tokens; feedback consumed 7,124 input and 220 output tokens. The compact trace does not show the complete alternative-bin state. This comparison matches calls, not token compute. Replay matched the recorded requests, training selections, and development scores without new inference.

This feedback did not demonstrate proposal headroom under the tested protocol. It does not establish equivalence or rule out other feedback designs. The development ties follow from selecting identical policies.
