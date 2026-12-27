import io
import json
import unittest

from demo import transcript
from scanner import Scanner
from server import MAX_LINE, Session, serve


def request(method, **params):
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}


def init_request():
    return request("initialize", protocolVersion="2025-06-18", capabilities={},
                   clientInfo={"name": "test", "version": "1"})


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        scanner = Scanner()
        self.addCleanup(scanner.close)
        self.session = Session(scanner)

    def initialize(self):
        result = self.session.handle(init_request())
        self.assertEqual(result["result"]["protocolVersion"], "2025-06-18")
        self.assertIsNone(self.session.handle({
            "jsonrpc": "2.0", "method": "notifications/initialized",
        }))

    def test_requires_initialization(self):
        self.assertEqual(self.session.handle(request("tools/list"))["error"]["code"], -32000)

    def test_list_tools(self):
        self.initialize()
        tools = self.session.handle(request("tools/list"))["result"]["tools"]
        self.assertEqual(len(tools), 3)

    def test_ping(self):
        self.assertEqual(self.session.handle(request("ping"))["result"], {})

    def test_unknown_method(self):
        self.initialize()
        self.assertEqual(self.session.handle(request("unknown"))["error"]["code"], -32601)

    def test_no_sql_tool(self):
        self.initialize()
        reply = self.session.handle(request("tools/call", name="execute_sql"))
        self.assertEqual(reply["error"]["code"], -32602)

    def test_invalid_arguments(self):
        self.initialize()
        reply = self.session.handle(request("tools/call", name="list_tables",
                                            arguments={"query": "SELECT * FROM books"}))
        self.assertEqual(reply["error"]["code"], -32602)

    def test_unknown_table_is_a_tool_error(self):
        self.initialize()
        reply = self.session.handle(request("tools/call", name="describe_table",
                                            arguments={"table": "missing"}))
        self.assertTrue(reply["result"]["isError"])

    def test_malformed_and_oversize_frames(self):
        source = io.BytesIO(b"{invalid}\n" + b"x" * (MAX_LINE + 5) +
                            b"\n" + json.dumps(request("ping")).encode() + b"\n")
        output = io.BytesIO()
        serve(source, output)
        replies = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([r["error"]["code"] for r in replies[:2]], [-32700, -32700])
        self.assertEqual(replies[2]["result"], {})

    def test_nonfinite_json_is_rejected(self):
        output = io.BytesIO()
        serve(io.BytesIO(b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"n":NaN}}\n'), output)
        self.assertEqual(json.loads(output.getvalue())["error"]["code"], -32700)

    def test_real_stdio_subprocess(self):
        replies = transcript()
        self.assertEqual([r["id"] for r in replies], [1, 2, 3, 4])
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2025-06-18")
        data = json.loads(replies[3]["result"]["content"][0]["text"])
        self.assertEqual(data["table"], "books")
        self.assertNotIn("Invented Example Book", str(replies))
