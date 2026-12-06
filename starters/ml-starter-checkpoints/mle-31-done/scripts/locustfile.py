"""The load of lesson MLE31: every user asks for the score of one person, as fast as the answer comes back.

    API_TOKEN=change-me uv run --group load locust -f scripts/locustfile.py --headless -u 10 -r 10 -t 60s --host http://127.0.0.1:8080 --csv logs/load10

-u is the number of users, -r the users started each second, -t how long to run, --csv the prefix of the files with the numbers.
"""

import json
import os
from pathlib import Path

from locust import HttpUser, constant, task

PERSON = json.loads((Path(__file__).parent / "person.json").read_text())
HEADERS = {"Authorization": "Bearer " + os.environ["API_TOKEN"]}


class Asker(HttpUser):
    wait_time = constant(0)  # no pause: the run measures what the service can take, not what a crowd would send

    @task
    def predict(self):
        self.client.post("/predict", json=PERSON, headers=HEADERS)
