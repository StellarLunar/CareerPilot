from boss.browser import create_browser_page


def test_create_browser_page_uses_isolated_auto_port_options():
    calls = []

    class FakeOptions:
        def auto_port(self):
            calls.append(("auto_port",))
            return self

        def set_user_agent(self, user_agent):
            calls.append(("set_user_agent", user_agent))
            return self

        def set_argument(self, argument):
            calls.append(("set_argument", argument))
            return self

    class FakePage:
        def __init__(self, options):
            self.options = options
            self.set = FakePageSet(calls)

    page = create_browser_page(
        page_class=FakePage,
        options_class=FakeOptions,
    )

    assert isinstance(page.options, FakeOptions)
    assert ("auto_port",) in calls
    assert ("set_argument", "--disable-gpu") in calls
    assert ("set_argument", "--no-sandbox") not in calls
    assert ("set_argument", "--disable-dev-shm-usage") in calls
    assert any(call[0] == "set_user_agent" for call in calls)
    assert ("timeouts", 30) in calls
    assert ("window_max",) in calls

class FakePageSet:
    def __init__(self, calls):
        self.calls = calls
        self.window = FakeWindow(calls)

    def timeouts(self, base):
        self.calls.append(("timeouts", base))

    def user_agent(self, user_agent):
        self.calls.append(("page_user_agent", user_agent))


class FakeWindow:
    def __init__(self, calls):
        self.calls = calls

    def max(self):
        self.calls.append(("window_max",))
