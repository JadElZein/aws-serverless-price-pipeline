# Failure drill: rejected ITAD key

Run on 2026-12-10 against the deployed stack in us-east-1.

## What was done

1. Deliberately stored a wrong key in the SSM parameter.
2. Ran the Lambda asynchronously, the way the scheduler does, so the retry and the failure queue would apply.
3. Waited for the failure to show up in the queue and trigger the alarm.
4. Put the real key back, emptied the queue, and ran the function normally.

## What was observed

| Step | Result |
|---|---|
| ITAD rejects the key | `HTTP 403 from /games/prices/v3`, raised as `ItadError` |
| Retries | 2 invocations in total (first run plus one retry), condition `RetriesExhausted` |
| Failure destination | One record in the `price-pipeline-failed-runs` queue |
| Alarm | `price-pipeline-failed_runs-not-empty` went to ALARM and an email arrived, within about 4 minutes of the invocation |
| Recovery | After restoring the key, a normal run returned 0 alerts and 0 problems |

## Notes

- The run fails before anything gets written. The table had 37 items after the drill, the same as earlier that day.
- The alarm went back to OK by itself a few minutes after the queue was emptied.
