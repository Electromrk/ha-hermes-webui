"""The baked-in homeassistant plugin keeps the fixes our HA_PLUGIN_COMMIT brought in 0.1.1.

The pin was ahead of the agent catalog's, so a re-pin that follows the catalog back would drop them
unnoticed. HERMES_TEST_IMAGE=local/hermes_webui:<version>-amd64 runs the checks inside the image, with
Docker and no internet. Nothing reaches Home Assistant: the plugin's one HTTP function is replaced by a
recorder.
"""

import json
import os
import subprocess
import unittest

PYTHON = "/opt/hermes/.venv/bin/python"

# Runs inside the image. It registers the plugin's tools in the agent's real registry, so the agent's own
# argument check for tool_call sees the plugin's real schema.
PROBE = r"""
import importlib.util, json, os
for name in ("HASS_ENTITY_ALLOWLIST", "HASS_ENTITY_DENYLIST"):
    os.environ.pop(name, None)
from tools.registry import registry
from tools.tool_search_validation import validate_deferred_call_args

spec = importlib.util.spec_from_file_location("ha_tools", "/opt/hermes/plugins/platforms/homeassistant/tools.py")
ha = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ha)


class Context:
    def register_tool(self, **kwargs):
        registry.register(**kwargs)


ha.register_tools(Context())
requests = []


async def record(method, path, timeout, payload=None):
    requests.append([method, path, payload])
    return [{"entity_id": "light.kitchen", "state": "on"}]


ha._api_json = record


def call(**arguments):
    requests.clear()
    answer = json.loads(ha._handle_call_service(arguments))
    return {"error": answer.get("error"), "requests": list(requests)}


def bridge(**arguments):
    return validate_deferred_call_args("ha_call_service", arguments)


light = {"domain": "light", "service": "turn_on", "entity_id": "light.kitchen"}
report = {
    "registered": registry.get_schema("ha_call_service") is not None,
    "bridge_object": bridge(**light, data={"brightness_pct": 30}),
    "bridge_string": bridge(**light, data='{"brightness_pct": 30}'),
    "bridge_missing_service": bridge(domain="light"),
    "bridge_wrong_type": bridge(domain="light", service="turn_on", data=[["x"]]),
    "call_object": call(**light, data={"brightness_pct": 30}),
    "call_blocked": call(domain="shell_command", service="reboot"),
    "call_domain_newline": call(domain="shell_command\n", service="reboot"),
    "call_service_newline": call(domain="light", service="turn_on\n", entity_id="light.kitchen"),
    "call_entity_newline": call(domain="light", service="turn_on", entity_id="light.kitchen\n"),
}
ha._HASS_ENTITY_DENYLIST = "script.unlock_door"
report["call_denied_script"] = call(domain="script", service="unlock_door", entity_id="light.kitchen")
report["call_allowed_light"] = call(**light)
print("PROBE " + json.dumps(report))
"""


@unittest.skipUnless(os.environ.get("HERMES_TEST_IMAGE"), "opt-in: set HERMES_TEST_IMAGE to an app image")
class PinnedPluginKeepsItsFixes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        result = subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", "--entrypoint", PYTHON,
                                 os.environ["HERMES_TEST_IMAGE"], "-I", "-"],
                                input=PROBE, text=True, capture_output=True, check=False, timeout=180)
        lines = [line for line in result.stdout.splitlines() if line.startswith("PROBE ")]
        if result.returncode or len(lines) != 1:
            raise AssertionError(f"The probe failed ({result.returncode}): {result.stdout}{result.stderr}")
        cls.report = json.loads(lines[0].removeprefix("PROBE "))

    def assert_calls(self, name, *calls):
        """The service calls that went out. Reading a state before the call, as the plugin may, is fine."""
        self.assertEqual([request for request in self.report[name]["requests"] if request[0] != "GET"], list(calls))

    def assert_refused_without_a_request(self, name):
        self.assertTrue(self.report[name]["error"], name)
        self.assertEqual(self.report[name]["requests"], [], name)

    def test_the_probe_can_tell_accepted_from_refused(self):
        # The agent's check lets everything through when it doesn't know the tool, so prove that it does.
        self.assertTrue(self.report["registered"])
        self.assertIn("missing required argument", self.report["bridge_missing_service"] or "")
        self.assertIn("data", self.report["bridge_wrong_type"] or "")
        # A refusal means something only if an allowed call gets through.
        self.assert_calls("call_allowed_light", ["POST", "/api/services/light/turn_on", {"entity_id": "light.kitchen"}])
        self.assert_refused_without_a_request("call_blocked")

    def test_service_data_is_accepted_as_an_object_and_as_a_string(self):
        self.assertIsNone(self.report["bridge_object"])
        self.assertIsNone(self.report["bridge_string"])
        self.assertIsNone(self.report["call_object"]["error"])
        self.assert_calls("call_object", ["POST", "/api/services/light/turn_on",
                                          {"brightness_pct": 30, "entity_id": "light.kitchen"}])

    def test_names_with_a_trailing_line_break_are_refused(self):
        for name in ("call_domain_newline", "call_service_newline", "call_entity_newline"):
            with self.subTest(name):
                self.assert_refused_without_a_request(name)

    def test_a_denied_script_is_refused_when_an_allowed_entity_is_named_too(self):
        self.assert_refused_without_a_request("call_denied_script")


if __name__ == "__main__":
    unittest.main()
