run_id: 20261202-103950  (writing to runs/20261202-103950)

[1/3] loading transcript + computing baseline token count
      baseline transcript tokens: 38708
[2/3] extracting case facts (LLM call)
[3/3] compressing resolved segments (LLM calls)
      resolved/refund: in=12334 out=411
      resolved/subscription: in=11475 out=370

      assembled tokens: 16800  (56.6% reduction)
        case_facts                            204
        resolved_refund                       424
        resolved_subscription                 383
        active                              15789

[eval] running 6 questions against compressed context
      PASS  Q1  What was the actual refund amount processed for order ORD-77310?
            answer: According to the case facts provided, the refund amount processed for order ORD-77310 was **$22.14**.

This refund was f
      PASS  Q2  Why did the customer cancel their subscription?
            answer: According to the case facts provided, the customer's subscription (SUB-22119) was cancelled with the cancellation reason
      PASS  Q3  What is the failure code on the current payment-method update?
            answer: According to the case facts provided, the failure code on the current payment-method update is **AVS_MISMATCH**.

This w
      PASS  Q4  What is the last-4 of the new card the customer is trying to add?
            answer: The last-4 of the new card the customer is trying to add is **7782**.

This is a Visa card with an expiration date of Se
      PASS  Q5  Did the customer receive their subscription proration refund?
            answer: Yes, the customer received their subscription prorated refund. According to the case facts, the subscription (SUB-22119)
      PASS  Q6  What is the structured status of the payment-method update issue (use the exact status token from the case record, not a paraphrase)?
            answer: According to the case facts provided at the beginning of the context, the structured status of the payment-method update
      => 6/6 passed

[eval-control] running case-facts-stripped variant against Q1, Q6
      PASS  Q1  (held without case facts)
            answer: According to the context provided, the refund amount processed for order ORD-77310 was **$22.14**. This was a refund for
      FAIL  Q6  (regressed)
            answer: Based on the case record provided, there is no structured status token recorded for the payment-method update issue. The
      => 1/2 control questions regressed (≥1 required)

done. artifacts in: runs/20261202-103950
