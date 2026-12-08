resource "aws_sns_topic" "alerts" {
  name = "price-pipeline-alerts"
}

resource "aws_sqs_queue" "failed_records" {
  name                      = "price-pipeline-failed-records"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
}

resource "aws_sqs_queue" "failed_runs" {
  name                      = "price-pipeline-failed-runs"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
}
