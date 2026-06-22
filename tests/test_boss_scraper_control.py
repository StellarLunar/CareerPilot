import inspect

from boss import scraper


def test_human_wait_uses_task_control(monkeypatch):
    calls = []

    class Control:
        def sleep(self, seconds):
            calls.append(seconds)

    monkeypatch.setattr(scraper.random, "uniform", lambda low, high: 2.5)
    scraper.wait_like_human(2, 5, control=Control())

    assert calls == [2.5]


def test_crawl_accepts_control_cookies_and_progress_callbacks():
    parameters = inspect.signature(scraper.crawl_boss_jobs).parameters

    assert {"cookies", "control", "on_job", "on_log"}.issubset(parameters)
