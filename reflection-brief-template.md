# Reflection Brief — Harness Engineering Capstone

**Name:**
**Date:**

Replace each `→` with your answer. **Every answer cites at least one artifact from your own runs** — a run ID, file path, token count, claim outcome, or test count. Uncited answers do not pass. 3–6 sentences each unless noted. Paste short artifact snippets where they help.

**Environment**

- Model(s):
- OS / Python:
- Approx. API spend:

---

## Part 1 — Per-system

### System 1 — Agentic loop

1. **Loop control.** Quote the `stop_reason` sequence from one trace. Name the file and function that decides continue-vs-stop, and how.

### 1. Loop control

In `claim_02_stolen_bike.jsonl`, the observed `stop_reason` sequence is:
`"tool_use" → "tool_use" → "tool_use" → "tool_use" → "end_turn"`
Loop control is handled by the agent harness in `loop.py`, specifically by the `run()` function.
The harness uses `stop_reason` as the control signal for the model/tool loop:
- On `"tool_use"`, it executes the tool calls requested by the model, appends the corresponding tool results to the conversation, and invokes the model again.
- As long as subsequent turns continue to return `"tool_use"`, the loop continues.
- On `"end_turn"`, there are no further tool calls to execute, so the harness terminates the loop and returns the model's final response.
In this trace, turn 1 performs policy lookup, turn 2 claim-fact recording, turn 3 performs claim classification and severity assessment, turn 4 routes the claim to the adjuster queue, and turn 5 returns `"end_turn"`, terminating the loop.

2. **Anti-pattern.** Name one anti-pattern `test_antipatterns.py` checks for. What would break in your run if the loop used it?

### 2. Anti-pattern

One anti-pattern checked by `test_antipatterns.py`, specifically by `test_stop_reason_is_loop_control()`, is allowing something other than the model's `stop_reason` to control termination of the agent loop.
The loop must use `stop_reason` as its authoritative control signal: `"tool_use"` means that the harness executes the requested tools, appends the tool results, and continues with another model turn; `"end_turn"` means that the loop terminates.
If the run ignored `stop_reason` and instead stopped based on another signal, such as whether the current response contained tool calls or text, multi-turn claims could terminate prematurely or continue after the model had explicitly finished. For example, `claim_02_stolen_bike.jsonl` requires the sequence `"tool_use" → "tool_use" → "tool_use" → "tool_use" → "end_turn"` to complete policy lookup/fact collection, classification and severity assessment, and finally routing before the loop stops.

3. **Tool design.** Pick two tools with overlapping inputs. How do the descriptions prevent misrouting? What did a structured tool error let the agent do that a generic string would not?

### 3. Tool design

A strong example of tools with overlapping intent is `route_to_adjuster` and `escalate_to_human`. Both are terminal handoff tools: from the model's perspective, either one can appear to be a valid way to stop automated claim processing and transfer the case to a human. Their descriptions therefore need to define not only when each tool should be used, but also when it should **not** be used.

`route_to_adjuster` represents the normal processing path: the claim has enough facts, has been classified, its severity has been assessed, and it can be routed to the appropriate adjuster queue. `escalate_to_human` represents the exception path, for example when the model cannot reach the confidence required for normal routing. This explicit scope prevents semantic overlap from becoming tool misrouting: normal, sufficiently supported claims are routed, while cases that cannot safely satisfy the normal routing conditions are escalated.

Structured tool errors provide the agent with machine-actionable recovery information. Fields such as `error_category: "transient" | "permanent"` and `is_retryable: bool` allow the agent to distinguish a failure that can reasonably be retried from one that requires a different action. A generic error string such as `"tool failed"` would not provide a stable contract for choosing between retrying, selecting another action, escalating, or stopping.

The harness still owns deterministic tool execution and loop control through `stop_reason`; the structured error gives the model reliable state on which to base its next action. Without that structure, an error could be interpreted inconsistently, leading to an inappropriate retry or escalation, or to the loop reaching `end_turn` without the failure having been properly resolved.

4. **Your numbers.** Quote the turn count and cost for one claim. How does it differ from the README sample, and why?

### 4. Your numbers
For claim_02_stolen_bike, my run completed successfully with the following measurements:
Metric	Observed value
Outcome	routed
Claim type	theft
Severity	low
Model turns	5
Clarifications	0
Input tokens	27,275
Output tokens	727
Estimated cost	$0.0309 USD

The README's ≈ $0.05 appears to refer to the full eight-fixture run, not to a single claim. My behaviorally equivalent run cost $0.3006, roughly six times more. Since the model and fixtures are the same, likely contributing factors include differences in dynamic turn decomposition, accumulated context processed across turns, and prompt/tool-schema overhead. However, the README provides only an approximate estimate and no per-turn reference telemetry, so the exact source of the 6× difference cannot be determined from the supplied artifacts alone.


### System 2 — Context strategy

5. **The reduction.** From `budget.json`: baseline tokens, assembled tokens, reduction %. Which section dominates the assembled context, and why keep it verbatim?

### 5. The reduction
The original conversation baseline was 38,708 tokens. After context engineering, the assembled context was reduced to 16,800 tokens, representing a 56.6% reduction.
The assembled context is divided into different fidelity levels: 204 tokens for the persistent Case Facts block, 424 tokens for the resolved refund summary, 383 tokens for the resolved subscription summary, and 15,789 tokens for the active issue. These sections reconcile exactly to the assembled total: 204 + 424 + 383 + 15,789 = 16,800.
The active issue overwhelmingly dominates the assembled context, accounting for approximately 93.98% of the remaining tokens. This is intentional: resolved issues have already reached a terminal state, so their turn-by-turn history is no longer load-bearing and can be compressed after decision-critical facts have been preserved separately. The active issue is different because the investigation is still ongoing, so any individual turn may contain evidence or conversational detail that affects the model's next decision.
The resulting layout therefore spends most of the context budget where information has the greatest current decision value: persistent facts are kept compact at the top, resolved history is compressed in the middle, and the live working context is preserved verbatim at the bottom.

6. **Summarize vs preserve.** State the rule for what gets summarized vs kept byte-exact, citing your per-section token numbers.

### 6. Summarize vs preserve
The rule is based on the lifecycle and remaining decision value of each issue.
Resolved issues are summarized. Once an issue reaches a terminal state, its full turn-by-turn history is no longer load-bearing for the next decision. Decision-critical values are preserved separately in the 204-token Case Facts block, while the narrative history is compressed into bounded summaries. In this run, the resolved refund occupies 424 tokens and the resolved subscription 383 tokens.
The active issue is preserved byte-exact. Because the issue is still being investigated, any turn may contain evidence, clarification, or conversational detail that changes the model's next action. Applying lossy summarization at this stage could remove information that remains decision-relevant, so the complete active thread is retained unchanged. In this run, the active section accounts for 15,789 tokens, approximately 93.98% of the 16,800-token assembled context.
The resulting policy is therefore: compress information whose detailed history is no longer needed for future decisions; preserve information losslessly while its details can still affect the next decision


7. **Facts block.** Compare `eval.jsonl` to `eval_control.jsonl`. Which question regressed, and what does that prove?

### 7. Facts block
The regression occurs on **Q6**, which asks for the exact structured status of the active payment-method update issue.
With the Case Facts block present (`eval.jsonl`), the model answers correctly with **`in_progress`**, and Q6 passes. In the control evaluation (`eval_control.jsonl`), the model instead states that no structured status token is available and answers **`unknown`**, so Q6 fails.
This demonstrates that the Case Facts block is not merely a shorter restatement of the conversation. It preserves decision-critical structured state that may be missing, implicit, or difficult to recover reliably from conversational history alone. In this case, the active transcript was sufficient to understand that the payment-method update was still ongoing, but it was not sufficient to reconstruct the exact authoritative status token `in_progress`.
The comparison therefore shows why persistent facts should be extracted before compression and retained separately from narrative context: summaries and conversation history preserve meaning, while the Case Facts block preserves exact structured values that future turns may need to retrieve verbatim.

### System 3 — Claude Code config

8. **Path-scoped rules.** Quote the glob frontmatter from one rule file. Why is it better than a directory-level CLAUDE.md for cross-cutting conventions?

### 8. Path-scoped rules

The rule `.claude/rules/tests.md` uses the following YAML frontmatter:

```yaml
---
description: Testing conventions for co-located TypeScript and React test files
paths:
  - "**/*.test.ts"
  - "**/*.test.tsx"
---
```

Path-scoped rules are more flexible than directory-level `CLAUDE.md` files for cross-cutting conventions because **glob patterns can match files across multiple directories**, regardless of their location in the repository.
For example, the same testing rule applies to both `src/components/Cart.test.tsx` and `src/api/orders.test.ts`, without duplicating instructions in separate directory-level configuration files.
Additionally, multiple rules can apply to the same file. An API test under `src/api/` can match both the API-specific rule and the testing rule, allowing Claude Code to combine relevant instructions automatically.

9. **Forked skill.** Quote the `context: fork` and `allowed-tools` lines. What does running forked + read-only buy you? What breaks without it?

### 9. Forked skill
The skill uses `context: fork` to execute in a separate context, with `allowed-tools` restricting which tools the forked agent can access.
**Forked execution** provides context isolation: the investigation runs independently without adding unnecessary intermediate reasoning, tool results, or exploration history to the main conversation.
**Read-only execution** restricts the agent to inspecting and analyzing information without modifying project files or application state.
Together, these mechanisms provide a controlled environment for investigation, reducing context contamination and preventing unintended side effects.
Without context isolation, exploratory work could pollute the main conversation with irrelevant information. Without read-only restrictions, the investigation could accidentally modify files or state that should remain unchanged.


10. **Scope.** From the validator output: project-level vs user-level scope. Give one example of each from this config.

### 10. Scope
The validator distinguishes two configuration scopes:
- **Project-level:** `./CLAUDE.md`, `.claude/standards/`, and `.claude/rules/`. For example, `.claude/rules/tests.md` defines testing conventions that are shared with teammates through version control and applied to matching files across the repository.
- **User-level:** `~/.claude/CLAUDE.md`, `~/.claude/commands/`, and `~/.claude/skills/`. For example, `~/.claude/CLAUDE.md` can define personal preferences, such as a developer's preferred commit-message style.
The key distinction is that **project-level configuration is shared through the repository**, ensuring consistent team conventions, while **user-level configuration is personal and is not distributed to teammates through version control**.


### System 4 — Orchestration

11. **Push work down.** Defects the SQL query returned vs warm-tier total. Name the indexed query. Why does the model never see the full history?

### 11. Push work down
The WarmStore contains **40 defects**, but the SQL query returned only **17**, selecting records newer than the specified timestamp.
The query is:
`SELECT * FROM defects WHERE ts > ? ORDER BY ts DESC LIMIT ?`
This pushes filtering, ordering, and result limiting down to the SQL layer instead of performing these operations in Python or asking the model to process the entire dataset.
The model never sees the full defect history because the application retrieves only the relevant delta since the previous shift and combines it with the compact `HotState`.
This reduces unnecessary context, token consumption, and processing overhead while keeping the complete historical dataset available in the WarmStore.

12. **Crash recovery.** The resume-vs-fresh decision and its staleness threshold (`recovery.py`). Why is a fresh start with an injected summary sometimes more reliable than resuming?

### 12. Crash recovery
The resume-vs-fresh decision is implemented in `recovery.py`, using a **30-minute staleness threshold**.
If the manifest is empty or the previous execution is complete, the workflow starts fresh. If the manifest contains an incomplete execution, the system compares the current time with the timestamp of the last recorded step:

- **≤ 30 minutes:** Resume the previous execution.
- **> 30 minutes:** Start fresh.

A fresh start with an injected summary can be more reliable because the operational environment may have changed since the last checkpoint. Resuming an outdated execution risks continuing with stale assumptions, while starting fresh allows the agent to reassess the current state and incorporate new evidence.
Injecting a compact summary preserves useful previous findings without carrying forward the entire execution history or an obsolete plan.
The 30-minute threshold is a simplified freshness heuristic, not proof that the state is still valid. In a production environment, additional checks comparing the previous and current operational states would provide stronger guarantees.

13. **Small state.** Byte size of your `hot_state.json`. Why does the budget matter for a system run once per shift, indefinitely?

### 13. Small state
The `hot_state.json` file occupies **965 bytes**, within the configured **5,120-byte limit**.
The HotState is deliberately kept small because it is loaded into the model's context at every shift. It preserves only the decision-critical information needed to answer: **“What does the model need to know to process the next shift?”**
This prevents unbounded context growth as the system continues running across successive shifts, while keeping token consumption, latency, and operational costs under control.
Historical information is stored separately: the Scratchpad preserves functional findings and conclusions, while the Manifest records execution progress and checkpoints. These durable records can be consulted when needed without being included in every model invocation.
The key principle is to maintain a **bounded working state independently of the system's total execution history**, allowing the application to operate indefinitely without accumulating unnecessary context.


## Part 2 — Synthesis

*Graded on connecting two or more systems. Cite a named file/artifact from each.*

14. **Three layers.** Point to a file/artifact for each layer and justify.
### 14. Three layers
The three layers have distinct responsibilities across the exercises:

- **Model:** `claims_intake/system_prompt.py` defines the instructions guiding Claude's semantic decisions, including claim classification, severity assessment, clarification requests, and terminal tool selection. The model is responsible for interpreting evidence and choosing appropriate actions.
- **Harness:** `claims_intake/loop.py` implements the `stop_reason`-driven agent loop. It manages model invocations, tool execution, tool results, budget enforcement, and termination conditions, ensuring that model decisions are executed within deterministic boundaries.
- **Orchestration:** `shift_monitor/pipeline.py`, particularly `run_shift()`, coordinates the end-to-end operational workflow: restoring HotState, retrieving new defects from the WarmStore, constructing the rich invocation, calling Claude, processing the response, and persisting the updated HotState and Scratchpad.
Together, these layers separate **semantic judgment (model)**, **controlled execution (harness)**, and **workflow coordination (orchestration)**. This separation improves maintainability, auditability, and reliability by assigning each responsibility to the appropriate layer.    

15. **Deterministic vs prompt.** Cite one behavior guaranteed in code (terminal tool, read-only allowlist, atomic write, byte budget) and one guided by prompt. When is each right?

### 15. Deterministic vs prompt
A clear example of deterministic enforcement is `HotState.write_atomic()` in `shift_monitor/hot_state.py`. The method checks that the serialized state does not exceed the **5,120-byte budget** and raises a `ValueError` if the limit is violated. This invariant is enforced in code because it must hold regardless of the model's behavior.
An example of prompt-guided behavior is `claims_intake/system_prompt.py`, where Claude is instructed to gather sufficient facts, request clarification when necessary, classify the claim, assess its severity, and select the appropriate terminal tool.
Prompt guidance is appropriate when the task requires **semantic interpretation, reasoning, or judgment**. Deterministic enforcement is appropriate for **hard constraints, validation, safety boundaries, and invariants** that must never depend solely on the model following instructions.
The key principle is: **use the model for judgment and the harness for guarantees.**


16. **Context, two faces.** Compare context management in System 2 (intra-session) and System 4 (cross-session) with cited numbers from both. Same principle, different mechanism — how?

### 16. Context, two faces
Both systems apply the same context-engineering principle: give the model the minimum sufficient context for the next decision, while keeping fuller history durable and recoverable outside the active context. They differ primarily in the lifecycle over which that principle is applied.
System 2 — Intra-session context management (budget.json / context.md)
System 2 manages context growth inside a long, multi-turn retail-support conversation. According to budget.json, the original transcript contains 38,708 tokens, while the engineered context contains 16,800 tokens, a 56.6% reduction.
The resulting context applies different fidelity policies to different information:

- Case Facts: 204 tokens, preserving structured, decision-critical values.
- Resolved refund: 424 tokens, compressed because the issue has reached a terminal state.
- Resolved subscription: 383 tokens, compressed for the same reason.
- Active issue: 15,789 tokens, preserved byte-exact because its details may still affect the next decision.

The per-section counts sum exactly to the assembled total: 16,800 tokens. The mechanism is therefore selective compression within a single continuing conversation: durable facts are extracted, resolved narrative is compressed, and active conversational evidence remains lossless.
System 4 — Cross-session context management (hot_state.json / WarmStore)
System 4 applies the same principle across repeated quality-monitoring shifts. Instead of carrying the complete historical execution into every new session, the application persists a compact HotState with a hard ceiling of 5,120 bytes; the observed hot_state.json occupies only 965 bytes.
Historical defects remain in the WarmStore rather than being copied wholesale into the model context. In the observed run, the WarmStore contains 40 defects, while the SQL retrieval returns only 17 relevant defects after the supplied timestamp. The model therefore receives a bounded current-state snapshot plus the new data delta, rather than the complete historical dataset.
The invocation shape further adapts context to the task:

- thin — prompt only;
- rich — current HotState + new defects;
- resumed — prior partial findings + summary + defects since the previous partial step + latest instruction.

Historical information remains durable outside the active model context: the Scratchpad records analytical findings and conclusions, while the Manifest records technical execution progress and checkpoints. These histories can be consulted when needed without being injected into every shift.
The common principle is therefore bounded active context with durable external memory. System 2 applies it within a session by changing the fidelity of conversational history; System 4 applies it across sessions by carrying forward a bounded working-state snapshot and retrieving only new information. In both systems, the model receives what remains relevant to the next decision rather than everything the application has ever observed.


17. **Reliability you can't see in one run.** Name one behavior a test guarantees that a single successful run would not reveal. Why does it matter before shipping?

### 17. Reliability you can't see in one run

One behavior guaranteed by the test suite, but invisible in a normal successful run, is the handling of unexpected tool-handler failures. The test `test_handler_exception_is_caught_as_transient_error` verifies that a handler exception does not escape and crash the agent loop; instead, the dispatcher converts it into the structured tool-error contract with `error_category: "transient"` and an appropriate `is_retryable` value.

A successful claim trace such as `claim_02_stolen_bike.jsonl` cannot demonstrate this property because none of its successful tool calls exercises that failure path. The test deliberately forces the exceptional condition and verifies the harness behavior deterministically.

This matters before shipping because production reliability depends not only on the happy path, but also on predictable behavior when dependencies or tool handlers fail. Structured, tested failure handling lets the agent distinguish recoverable failures from permanent ones and choose an appropriate next action instead of crashing, retrying blindly, or silently terminating the loop.


18. **Blast radius.** Pick one system. What's the blast radius if it misbehaves, and what's the kill switch? Ground it in that system's tools, enforcement points, and state.

### 18. Blast radius

I would use the **Multi-Shift Quality Monitoring System** as the example. Its blast radius is intentionally constrained because each shift operates on a bounded `HotState`, a SQL-selected defect delta, and a single Claude invocation rather than the complete historical dataset. A bad model response could still produce an incorrect shift summary, active alert, or threshold proposal, which could then influence the next shift if persisted.

The harness limits that blast radius at several deterministic enforcement points. `HotState` is validated through its Pydantic schema, `_trim_to_budget()` attempts to keep the working state bounded, and `HotState.write_atomic()` refuses to persist a serialized state larger than the **5,120-byte** `HOT_STATE_BYTE_BUDGET` by raising a `ValueError`. The write is atomic, so the previous valid `hot_state.json` is not replaced by a partially written successor.

The system also uses bounded data access: the WarmStore contains **40 defects**, while the shift query provided only **17** relevant records to the model. Historical analytical findings remain in the Scratchpad and execution progress in the Manifest rather than being automatically injected into every invocation.

The effective kill switch is therefore **fail-closed at the persistence and execution boundaries**: if the application cannot produce state satisfying the enforced schema and byte-budget invariants, it raises rather than silently persisting an invalid next-state checkpoint. This matters because the persisted `hot_state.json` becomes input to later shifts; allowing a malformed or uncontrolled state through that boundary could propagate one bad turn into subsequent executions.

---

## Part 3 — Honest assessment

19. **What broke.** One thing that failed first try in your environment, and how you fixed it. (If nothing, what you checked to be sure.)

### 19. What broke

One issue that failed in my environment was the model's behavior on claims requiring clarification before classification. In several traces, the model gathered initial facts and then returned `end_turn` without calling `request_clarification` or reaching either terminal tool, so the model turn had technically ended while the business workflow was still incomplete.

I improved `claims_intake/system_prompt.py` by making the expected workflow, clarification conditions, and terminal requirements more explicit and by adding examples of the intended clarification path. This stabilized the observed behavior enough for the end-to-end run to reach the expected **7 routed / 1 escalated** outcome with the full **30-test suite green**.

However, prompt guidance does not eliminate the underlying architectural weakness: `end_turn` represents model-turn completion, not necessarily business-workflow completion. A stronger production design would maintain an explicit harness state machine such as `COLLECTING_FACTS → WAITING_FOR_CLARIFICATION → READY_TO_CLASSIFY → CLASSIFIED → SEVERITY_ASSESSED → ROUTED | ESCALATED`, allowing the harness to validate transitions and reject premature termination deterministically.

This preserves the correct responsibility split: the model decides semantic questions such as whether clarification is required and which claim type fits the evidence, while the harness guarantees that only valid workflow transitions and terminal states are accepted.

20. **What you'd change.** One architectural decision you'd make differently, grounded in what you observed.

### 20. What I'd change

Based on the premature `end_turn` behavior I observed in the claims-intake runs, I would add an explicit workflow state machine to the harness rather than relying on prompt guidance alone to ensure that the claim progresses through a valid lifecycle.

A possible state model would be:

`COLLECTING_FACTS → WAITING_FOR_CLARIFICATION → READY_TO_CLASSIFY → CLASSIFIED → SEVERITY_ASSESSED → ROUTED | ESCALATED`

The model would still own the semantic decisions: whether the available facts are ambiguous, which claim type fits the evidence, how severe the claim is, and whether normal routing or human escalation is appropriate. The harness would instead own the validity of the transitions, ensuring, for example, that `assess_severity` cannot complete before classification and that the workflow cannot be considered functionally complete until it reaches `ROUTED` or `ESCALATED`.

This would address the weakness I observed in the traces, where `stop_reason == "end_turn"` could correctly terminate the model loop even though the business workflow had not reached a terminal tool. The system prompt improvements made this behavior more reliable, eventually producing the expected **7 routed / 1 escalated** outcome, but prompt guidance remains probabilistic. A harness-level state machine would turn workflow lifecycle requirements into deterministic invariants while preserving model autonomy for the decisions that genuinely require semantic judgment.
