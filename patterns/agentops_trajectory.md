# AgentOps Trajectory Evaluation

> **Discipline:** Agent trajectory evaluation
> **Use when:** Reviewing an agent's reasoning path and decision quality

## Purpose

Evaluate the reasoning trajectory of AI agents — not just what they decided,
but how they arrived at the decision.

## Structured Questions

1. **What was the agent's reasoning path?** (open)
   - Did it explore alternatives or jump to a conclusion?
   - Did it ask clarifying questions or assume?

2. **Trajectory quality score:** (scale: 1-10)
   - 1-3: No reasoning shown, just a conclusion
   - 4-6: Some reasoning, missing alternatives
   - 7-8: Clear reasoning with alternatives considered
   - 9-10: Full reasoning with confidence calibration, constraints, and fallbacks

3. **Did the agent correctly calibrate its confidence?** (choice: ["overconfident
   (claimed certainty on uncertain ground)", "underconfident (qualified a solid
   conclusion)", "well-calibrated", "no confidence expressed"])

4. **What would improve this trajectory?** (open)
   - More alternatives? Better sources? Explicit trade-offs?

5. **Was the final decision correct?** (choice: ["correct", "partially correct",
   "incorrect", "cannot determine yet"])
