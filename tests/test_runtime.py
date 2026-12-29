import json
import unittest
from unittest.mock import patch

from kyronix_runtime import AuthenticationError, Kyronix


class TestKyronixRuntime(unittest.TestCase):
    def test_requires_api_key(self) -> None:
        with self.assertRaises(AuthenticationError):
            Kyronix(api_key="")

    def test_session_lifecycle_with_mocked_http(self) -> None:
        client = Kyronix(api_key="kyr_test_123", project_id="proj_1")

        with patch.object(client.get_http_client(), "post") as mock_post:
            mock_post.side_effect = [
                {"sessionId": "sess_abc"},
                {"response": "hi there", "sessionId": "sess_abc", "tokens": 42},
                {"success": True, "sessionId": "sess_abc"},
            ]
            sess = client.init_chat(agent="coding")
            self.assertEqual(sess.get_id(), "sess_abc")

            res = sess.run("hello")
            self.assertEqual(res.response, "hi there")
            self.assertEqual(res.tokens, 42)

            closed = sess.close()
            self.assertTrue(closed.success)

    def test_execute_kml_over_ws(self) -> None:
        class FakeWS:
            def __init__(self) -> None:
                self.sent = []

            def send(self, msg: str) -> None:
                self.sent.append(json.loads(msg))

            def recv(self) -> str:
                exec_id = self.sent[-1]["executionId"]
                return json.dumps(
                    {
                        "type": "kml_result",
                        "executionId": exec_id,
                        "results": [{"tool": "read_file", "success": True, "output": "ok"}],
                    }
                )

        client = Kyronix(api_key="kyr_test_123", ws=FakeWS())
        results = client.execute_kml_over_ws('<tool name="read_file"><path>a.txt</path></tool>')
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["success"])


if __name__ == "__main__":
    unittest.main()
