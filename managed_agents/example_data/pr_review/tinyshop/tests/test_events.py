from tinyshop.events import EventBus


def test_a_failing_handler_does_not_stop_the_rest():
    bus, heard = EventBus(), []

    def broken(payload):
        raise RuntimeError("boom")

    bus.subscribe("ping", broken)
    bus.subscribe("ping", heard.append)
    bus.publish("ping", {"n": 1})
    assert heard == [{"n": 1}]
    assert len(bus.failures) == 1


def test_once_hears_one_event():
    bus, heard = EventBus(), []
    bus.once("ping", heard.append)
    bus.publish("ping", {"n": 1})
    bus.publish("ping", {"n": 2})
    assert heard == [{"n": 1}]
