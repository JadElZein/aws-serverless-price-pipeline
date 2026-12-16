# AWS Serverless Price Pipeline

A small pipeline on AWS that checks game prices across Steam, Epic, GOG, and two key resellers (Fanatical and GreenManGaming) once a day through the IsThereAnyDeal (ITAD) API. It sends one email when a game's price at any of those stores is close to that store's own lowest recorded price.

It runs on Lambda (Python), started by EventBridge Scheduler. Prices and state are kept in DynamoDB and raw API responses in S3. Alert emails go out through SNS, and failed runs and bad records go to SQS queues watched by CloudWatch alarms. The API key lives in SSM Parameter Store. Everything is defined in Terraform, and GitHub Actions checks every pull request using an AWS role that can plan but not apply. It was built to practice serverless design the way a team would, with a failure alarm and DynamoDB backups that were tested instead of only configured, and a cost that was measured.

**Status:** deployed and running once a day. Tests, Checkov, and a Terraform plan run on every pull request.

## Results at a glance

Everything below was measured on the deployed stack in us-east-1, in single runs, so the numbers are indicative.

- **Schedule:** one run a day at 06:00 UTC, started by EventBridge Scheduler.
- **Tests:** 81 unit tests pass, and Checkov reports 138 passed checks and 0 failed on the Terraform, with 14 checks turned off in `.checkov.yaml`. Both run in CI.
- **Failure drill:** a wrong API key was stored on purpose. The function failed, retried once, and left a record in the failed-runs queue. An alarm on that queue fired, and an alarm email arrived about 4 minutes after the run started. After the right key was restored, a normal run finished with no alerts and no problems. Details are in [docs/failure-drill.md](docs/failure-drill.md).
- **Restore test:** the table was restored to an earlier point in time as a new table, and it was ready after around 2 minutes. The restored copy held 32 items and the live table held 37. The 5 extra items in the live table were exactly the ones written after the chosen restore time, so the restore brought back the right data.
- **Alert path:** to test the email, the margin was set far above normal for one run, so every game counted as a good price. That run sent one email covering 8 games. Later, a real 80 percent sale on one store sent a real alert.

```mermaid
flowchart LR
  sched["EventBridge Scheduler, daily"] --> fn["Lambda, Python 3.12, arm64"]
  ssm["SSM Parameter Store: API key"] --> fn
  fn --> itad["ITAD API"]
  fn --> ddb["DynamoDB: latest state and price log"]
  fn --> s3["S3: raw responses, 30 days"]
  fn -->|"alert email"| sns["SNS"]
  fn -->|"bad records"| q1["SQS: failed records"]
  fn -.->|"failed run after retry"| q2["SQS: failed runs"]
  q1 --> alarm["CloudWatch alarms"]
  q2 --> alarm
  alarm --> sns
  pr["Pull request"] --> ci["GitHub Actions: tests, Checkov, plan with a read-only role"]
```

## Architecture

1. EventBridge Scheduler starts the Lambda function once a day at 06:00 UTC.
2. The function reads the ITAD API key from SSM Parameter Store and the list of games from a file packaged with the code. It asks ITAD for the current prices of those games at five stores, in CAD.
3. For each game at each store, it compares the price with that store's lowest recorded price. A pair of game and store is in the zone when its price is within the margin of that low (currently 40 percent).
4. The state of each pair is kept in DynamoDB. An alert is sent only when a pair moves from outside the zone to inside it, so the same sale does not cause an email every day.
5. All alerts from one run go out as a single email through SNS. If the email fails to send, the saved state is rolled back, so the next attempt still sends it.
6. Each run saves the raw ITAD response to S3, where it is deleted after 30 days. A row is added to a price log in DynamoDB when ITAD's data for a price changes. Problems with single records, such as a bad response or a game that cannot be found, go to an SQS queue.
7. If a whole run fails, Lambda retries once. If it still fails, a record goes to a second SQS queue. CloudWatch alarms send an email when either queue is not empty, and when the function has not run for 36 hours.

## CI

Every pull request runs three checks in GitHub Actions:

- **Tests:** the unit tests run on Python 3.12 with pinned dependencies.
- **Checkov:** a security scan of the Terraform code. It flags risky settings, such as a public bucket, missing encryption, or logs that are never deleted. The checks that are skipped are listed in `.checkov.yaml`, each with a reason.
- **Plan:** `terraform fmt`, `init`, and `plan` run for both Terraform stacks, the bootstrap stack and the app stack.

The plan job uses no stored AWS keys. It signs in through GitHub's OIDC to a read-only role, described under Security. The role's ARN and ID are kept as repository secrets only so that they stay out of the logs, and the account ID is masked there.

CI plans and scans. Applying is a manual step by design, for the reason given under Security. The workflow's default permission is read-only, and only the plan job gets the extra permission it needs to sign in.

## Design decisions

- **Each store is judged against its own history.** A price counts as good when it is close to the lowest price that same store has ever had, not the lowest price across all stores. This way, each alert tells you how good the price is at that store. The downside is that a store whose past low was unusually deep alerts less often.
- **One alert per sale.** An email is sent when a price first becomes a good price, not every day while the sale lasts.
- **A failed email is retried.** For each price, the pipeline keeps a note that it has already alerted. If the email fails to send, those notes are removed, so the next run tries again.
- **The margin is a tuned guess.** "Close to the low" means within 40 percent of it, and the number is set in one place in Terraform. After a few days of watching real prices, it was raised to 40 so that a real 80 percent sale would no longer sit just outside the zone.
- **The API key is stored in Parameter Store, not Secrets Manager.** Secrets Manager's main benefit is automatic key rotation, which ITAD keys do not support, and it has a monthly fee. The function reads the key when it runs, so the key never ends up in Terraform state or in the code.
- **The Lambda function is small and uses plain Python.** It needs nothing beyond the standard library and the AWS library that Lambda already provides, so the deployment is only the project's own files. It runs on arm64, which costs less per unit of run time, and it has 256 MB of memory because the first run at 128 MB came close to the limit.
- **The scheduler starts the function in the background.** This lets Lambda retry a failed run once and put a record in a queue if it still fails. A function that is started directly and waited for gets neither.
- **DynamoDB is billed per use,** and it has point-in-time recovery and deletion protection. The traffic is one small run a day, so there is nothing to size in advance. Recovery lets the table be restored to an earlier moment, and protection blocks accidental deletion.
- **Two Terraform stacks.** The first, small stack creates the state bucket and the CI role. The second stack holds the rest. Terraform's state uses S3's own locking, so no separate lock table is needed.

## Data quality

ITAD is the only source of prices, so its behavior shapes the project.

- **Unsupported countries return US prices with no error.** In tests, asking for prices in Lebanon, the UAE, Saudi Arabia, Egypt, Jordan, and South Africa returned US prices, still labelled with a currency. Nothing in the response says so, so a currency in the data does not prove the prices are local. The project asks for Canada, which returned prices in CAD.
- **ITAD's DRM field is inconsistent.** DRM is the copy protection that decides where a game can be played, such as only in the Steam app. ITAD lists it for every deal, but each store fills it in differently: Steam leaves it empty, Epic writes "Epic", and GOG writes "Drm Free". That makes it unreliable for finding out which deals are Steam keys. The code uses a fixed list instead: Fanatical and GreenManGaming are the two key resellers, so only their alerts get the "(Steam key)" note.
- **The lowest-ever price comes from ITAD.** The pipeline does not recompute it. If ITAD's history is wrong or incomplete, the alert zone moves with it.

## Security

- **Each role can only do what its job needs.** The Lambda function can write logs, read and write the one DynamoDB table, save files under `raw/` in the one S3 bucket, send to the one SNS topic and the two failure queues, and read the one API key. It cannot delete or list anything. The scheduler can only start this one function.
- **CI holds no AWS keys and cannot change anything.** GitHub Actions logs in with OIDC, which gives short-lived credentials instead of stored keys. Its role can read the account and write only the Terraform lock file, so it can plan but not apply. Its trust policy accepts only pull request runs from this repository, matched by its numeric IDs. A role that could apply would need to write IAM, and it could use that to give itself more access. Actions are pinned to exact commit SHAs, so a changed tag upstream cannot alter what runs.
- **The API key stays out of the repo and Terraform state.** It lives in Parameter Store as an encrypted SecureString, created by hand, so Terraform never sees its value.
- **The data bucket is private and encrypted.** Public access is fully blocked, requests that do not use HTTPS are denied, and files are encrypted at rest. Raw responses are deleted after 30 days.
- **The alert topic is not encrypted.** Encrypting it would need a customer-managed KMS key, because CloudWatch alarms cannot publish to a topic that uses the AWS-managed key ([AWS guide](https://repost.aws/knowledge-center/cloudwatch-configure-alarm-sns)). Alarms are how failures get reported, so the topic stays unencrypted. Alert emails hold only game names and prices. Checkov flags this, so it is one of the skips in `.checkov.yaml`, with the reason noted.
- **Lambda concurrency is not capped.** Capping it (reserved concurrency) was not possible because the account's limit is 10. The function runs once a day, so overlap is unlikely, and the budget alert would warn about runaway cost.
- **A pre-commit hook checks for leaks.** On the local machine, it blocks commits that contain 12-digit numbers (like AWS account IDs), AWS access key patterns, or any value from the local `.env` file. It runs only locally, so it does not replace review.

## Cost

From December 1 to 15, 2026, this project cost about $0.0015 or less. That is DynamoDB and S3 together, and those lines cover every table and bucket in the account. Lambda, SNS, SQS, and CloudWatch showed $0.00. The month was still open, so the figure is an estimate.

- **A run is small.** In the four runs checked, the function took about 3.5 seconds and used about 106 MB of its 256 MB.
- **A budget guards against surprises.** A monthly budget of 20 USD is set up in AWS Budgets, part of Billing and Cost Management, with alerts for actual and forecast spending.

## Known limits

- **One user, one country.** Alerts go to one email address, and prices are for Canada only. Supporting more people would need a watchlist and a subscription for each person.
- **Daily checks miss short sales.** A sale that starts and ends between two runs is never seen. Checking more often would catch more of them.
- **The 40 percent margin is a guess.** One percentage may not suit cheap and expensive games equally, so checking it against ITAD's price history would give a better setting.
- **Some failure paths were not tested.** The alarms for the failed-records queue and for a missing run were never forced to fire. If an email fails and undoing the saved mark also fails, that alert is missed, and fixing it would need a change in the Python code.

## Deploy it yourself

These steps have not been tested in a new AWS account.

You need Terraform 1.10 or newer, AWS credentials, your own ITAD API key, and a GitHub OIDC provider.

1. Edit `config/watchlist.json` to list the games to watch.
2. In `terraform/bootstrap/github-oidc.tf`, set your GitHub owner, repository name, and their numeric IDs.
3. Create the state bucket. The bootstrap stack creates it, but its own `backend.tf` already points at it, so the first run needs local state.
   - In `terraform/bootstrap`, rename `backend.tf` to `backend.tf.off`, then run `terraform init` and `terraform apply`.
   - Copy the `state_bucket` output into the `bucket` line of both `backend.tf` files, and rename the bootstrap one back.
   - Run `terraform init -migrate-state` in `terraform/bootstrap` to move the state into the bucket.
4. Store the API key by hand, so it never enters Terraform state: `aws ssm put-parameter --name /price-pipeline/itad-api-key --type SecureString --value YOUR_KEY`.
5. Run `scripts/build.sh`, then `terraform init` and `terraform apply` in `terraform/app`.
6. Subscribe an email address to the `price-pipeline-alerts` topic and confirm the message AWS sends. The subscription is made by hand, so no alerts arrive until it exists.
7. Optionally, create a monthly budget in AWS Budgets.
8. Run the function once with `aws lambda invoke --function-name price-pipeline out.json`. If any game is already near its lowest price, an alert email arrives.

To remove the project, turn off deletion protection on the DynamoDB table and apply, then run `terraform destroy` in `terraform/app`. The bootstrap stack and its state bucket can be removed last, after emptying the bucket.

## Credits

Prices come from [IsThereAnyDeal](https://isthereanydeal.com/), used with their permission for a portfolio project. This project is not affiliated with or endorsed by IsThereAnyDeal.
