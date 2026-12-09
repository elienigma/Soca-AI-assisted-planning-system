
import os
import requests


class FactoryClient:
    def __init__(self, base_url=None, timeout=10):
        self.base_url = (
            base_url
            or os.getenv("FACTORY_URL", "http://localhost:8090")
        ).rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self._master_cache = None

    def _request(self, method, endpoint, **kwargs):
        response = self.session.request(
            method,
            f"{self.base_url}{endpoint}",
            timeout=self.timeout,
            **kwargs,
        )
        response.raise_for_status()
        return response.json()

    def get_master(self, refresh=False):
        if self._master_cache is None or refresh:
            self._master_cache = self._request("GET", "/master")
        return self._master_cache

    def get_briefing(self):
        return self._request("GET", "/briefing")

    def get_report(self):
        return self._request("GET", "/report")

    def get_clock(self):
        return self._request("GET", "/clock")

    def validate_plan(self, plan):
        return self._request(
            "POST",
            "/plan",
            params={"dry_run": 1},
            json=plan,
        )

    def submit_plan(self, plan):
        return self._request("POST", "/plan", json=plan)

    def reset(self, scenario="practice1.json"):
        return self._request(
            "POST",
            "/reset",
            json={"scenario": scenario},
        )
