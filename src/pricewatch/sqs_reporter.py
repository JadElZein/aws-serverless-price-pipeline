class SqsReporter:
    def __init__(self, client, queue_url):
        self.client = client
        self.queue_url = queue_url

    def __call__(self, problems):
        for problem in problems:
            self.client.send_message(QueueUrl=self.queue_url, MessageBody=problem)
