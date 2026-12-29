from locust import HttpUser, task
from gevent.event import Event
from gevent import spawn_later
from auth import token
import uuid

gate = Event()


class Creator(HttpUser):
    count = 0

    @task
    def create(self):
        Creator.count += 1
        i = Creator.count
        if i == 50:
            gate.set()
        gate.wait()
        self.client.post(
            "/api/generate",
            headers={
                "Authorization": "Bearer " + token(i),
                "Idempotency-Key": uuid.uuid4().hex,
            },
        )
        if self.environment.runner.user_count == 50 and not getattr(
            Creator, "scheduled", False
        ):
            Creator.scheduled = True
            spawn_later(5, self.environment.runner.quit)
        Event().wait()
