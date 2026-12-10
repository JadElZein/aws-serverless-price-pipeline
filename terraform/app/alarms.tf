locals {
  queue_alarms = {
    failed_records = aws_sqs_queue.failed_records.name
    failed_runs    = aws_sqs_queue.failed_runs.name
  }
}

resource "aws_cloudwatch_metric_alarm" "queue_not_empty" {
  for_each = local.queue_alarms

  alarm_name          = "price-pipeline-${each.key}-not-empty"
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  dimensions          = { QueueName = each.value }
  statistic           = "Maximum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}

resource "aws_cloudwatch_metric_alarm" "no_recent_run" {
  alarm_name          = "price-pipeline-no-run-in-36h"
  namespace           = "AWS/Lambda"
  metric_name         = "Invocations"
  dimensions          = { FunctionName = aws_lambda_function.pipeline.function_name }
  statistic           = "Sum"
  period              = 3600
  evaluation_periods  = 36
  datapoints_to_alarm = 36
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}
