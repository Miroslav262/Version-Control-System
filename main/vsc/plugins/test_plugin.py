class TestPlugin:
    name = "test_plugin"

    def on_event(self, event, data):
        print(f"[TestPlugin] Event fired: {event}")

plugin = TestPlugin()
