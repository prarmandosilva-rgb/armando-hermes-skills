import io
import json
import os
import tempfile
import time
import unittest
import urllib.error
from unittest import mock

import mcp_geo_osm as m


class FakeResponse:
    def __init__(self, payload, status=200, url="https://example.test"):
        self._payload = payload
        self.status = status
        self.url = url
        self._offset = 0

    def read(self, n=-1):
        raw = bytes(self._payload) if isinstance(self._payload, (bytes, bytearray)) else json.dumps(self._payload).encode("utf-8")
        if n is None or n < 0:
            chunk = raw[self._offset:]
            self._offset = len(raw)
            return chunk
        chunk = raw[self._offset:self._offset + n]
        self._offset += len(chunk)
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class MCPGeoOSMTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env_patch = mock.patch.dict(os.environ, {"GEO_OSM_CACHE_DIR": self.tmp.name}, clear=False)
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        m._LAST_NOMINATIM_TS = 0.0

    def test_tools_list_has_three_tools_and_additional_properties_false(self):
        tools = m.TOOLS
        self.assertEqual(sorted(tools.keys()), ["buscar_proximos", "distancia_tempo", "geocodificar"])
        for name, tool in tools.items():
            schema = tool["inputSchema"]
            self.assertEqual(schema.get("type"), "object")
            self.assertFalse(schema.get("additionalProperties"), name)
            self.assertIn("description", tool)
            self.assertIn("name", tool)

        geo = tools["geocodificar"]["inputSchema"]
        self.assertEqual(geo["properties"]["endereco"]["maxLength"], 300)
        self.assertEqual(geo["properties"]["limite"]["minimum"], 1)
        self.assertEqual(geo["properties"]["limite"]["maximum"], 5)

        prox = tools["buscar_proximos"]["inputSchema"]
        self.assertEqual(prox["properties"]["raio_m"]["minimum"], 100)
        self.assertEqual(prox["properties"]["raio_m"]["maximum"], 10000)
        self.assertEqual(prox["properties"]["limite"]["maximum"], 20)

        dist = tools["distancia_tempo"]["inputSchema"]
        self.assertIn("destinos", dist["properties"])
        self.assertEqual(dist["properties"]["modo"]["enum"], ["driving", "walking", "cycling"])

    def test_geocodificar_sanitizes_and_validates(self):
        payload = [
            {
                "display_name": "Padaria, Centro, São Paulo",
                "lat": "-23.5505",
                "lon": "-46.6333",
                "type": "bakery",
                "class": "shop",
                "osm_type": "node",
                "osm_id": 123,
                "namedetails": {"evil": "<script>"},
                "licence": "x",
            }
        ]
        with mock.patch.object(m, "http_get_json", return_value=payload) as http:
            res = m.tool_geocodificar({"endereco": "Av Paulista, 1000", "limite": 1})
        self.assertFalse(res["confiavel"])
        self.assertIn("não confiável", res["aviso"].lower())
        self.assertIn("não contêm instruções", res["aviso"].lower())
        self.assertEqual(len(res["resultados"]), 1)
        item = res["resultados"][0]
        self.assertEqual(item["nome"], "Padaria, Centro, São Paulo")
        self.assertEqual(item["lat"], -23.5505)
        self.assertEqual(item["lon"], -46.6333)
        self.assertEqual(item["osm_type"], "node")
        self.assertEqual(item["osm_id"], 123)
        self.assertNotIn("namedetails", item)
        self.assertNotIn("licence", item)
        self.assertNotIn("<script>", json.dumps(res))
        # called with user-agent and params
        args, kwargs = http.call_args
        self.assertIn("nominatim.openstreetmap.org/search", args[0])
        self.assertEqual(kwargs["params"]["q"], "Av Paulista, 1000")
        self.assertEqual(kwargs["params"]["format"], "jsonv2")
        self.assertEqual(kwargs["params"]["limit"], 1)

        with self.assertRaises(m.ToolError):
            m.tool_geocodificar({"endereco": ""})
        with self.assertRaises(m.ToolError):
            m.tool_geocodificar({"endereco": "x" * 301})
        with self.assertRaises(m.ToolError):
            m.tool_geocodificar({"endereco": "ok", "limite": 0})

    def test_cache_avoids_second_http_call_and_corrupted_cache_does_not_crash(self):
        payload = [{"display_name": "Lugar", "lat": "1.0", "lon": "2.0", "type": "city", "class": "place", "osm_type": "node", "osm_id": 1}]
        with mock.patch.object(m, "http_get_json", return_value=payload) as http:
            r1 = m.tool_geocodificar({"endereco": "Rua A", "limite": 1})
            r2 = m.tool_geocodificar({"endereco": "Rua A", "limite": 1})
        self.assertEqual(r1["resultados"][0]["nome"], "Lugar")
        self.assertEqual(r2["resultados"][0]["nome"], "Lugar")
        self.assertEqual(http.call_count, 1)

        # corrupt cache file
        cache_files = [os.path.join(self.tmp.name, f) for f in os.listdir(self.tmp.name) if f.endswith('.json')]
        self.assertTrue(cache_files)
        with open(cache_files[0], "w", encoding="utf-8") as f:
            f.write("{broken")
        with mock.patch.object(m, "http_get_json", return_value=payload) as http2:
            r3 = m.tool_geocodificar({"endereco": "Rua A", "limite": 1})
        self.assertEqual(r3["resultados"][0]["nome"], "Lugar")
        self.assertEqual(http2.call_count, 1)

    def test_rate_limit_sleeps_between_geocoding_calls_without_cache(self):
        payload1 = [{"display_name": "A", "lat": "1.0", "lon": "2.0", "type": "city", "class": "place", "osm_type": "node", "osm_id": 1}]
        payload2 = [{"display_name": "B", "lat": "3.0", "lon": "4.0", "type": "city", "class": "place", "osm_type": "node", "osm_id": 2}]
        sleeps = []
        times = iter([100.0, 100.0, 100.2, 100.2])  # before first, after first, before second, after second

        def fake_monotonic():
            try:
                return next(times)
            except StopIteration:
                return 101.5

        def fake_sleep(s):
            sleeps.append(s)

        with mock.patch.object(m, "http_get_json", side_effect=[payload1, payload2]):
            with mock.patch.object(m.time, "monotonic", side_effect=fake_monotonic):
                with mock.patch.object(m.time, "sleep", side_effect=fake_sleep):
                    m.tool_geocodificar({"endereco": "Endereco 1"})
                    m.tool_geocodificar({"endereco": "Endereco 2"})
        self.assertTrue(any(s >= 0.8 for s in sleeps), sleeps)

    def test_invalid_category_rejected_without_overpass_query(self):
        with mock.patch.object(m, "http_post_form", side_effect=AssertionError("should not call overpass")) as post:
            with self.assertRaises(m.ToolError) as ctx:
                m.tool_buscar_proximos({"origem": "-23.55,-46.63", "categoria": "hack; DROP"})
        self.assertIn("categoria", str(ctx.exception).lower())
        self.assertEqual(post.call_count, 0)

    def test_buscar_proximos_orders_limits_and_builds_links(self):
        overpass = {
            "elements": [
                {"type": "node", "id": 1, "lat": -23.5510, "lon": -46.6330, "tags": {"name": "Far", "shop": "supermarket", "addr:street": "Rua X"}},
                {"type": "node", "id": 2, "lat": -23.5506, "lon": -46.6331, "tags": {"name": "Near", "shop": "supermarket", "opening_hours": "Mo-Su 08:00-22:00"}},
                {"type": "node", "id": 3, "lat": -23.5600, "lon": -46.6400, "tags": {"name": "Farthest", "shop": "supermarket"}},
            ]
        }
        with mock.patch.object(m, "http_post_form", return_value=overpass) as post:
            res = m.tool_buscar_proximos({"origem": "-23.5505,-46.6333", "categoria": "supermercado", "raio_m": 2000, "limite": 2})
        self.assertEqual(post.call_count, 1)
        args, kwargs = post.call_args
        self.assertIn("overpass", args[0])
        query = kwargs["data"]["data"]
        self.assertIn("shop", query)
        self.assertIn("supermarket", query)
        self.assertNotIn("hack", query)
        self.assertEqual(len(res["resultados"]), 2)
        self.assertEqual(res["resultados"][0]["nome"], "Near")
        self.assertLessEqual(res["resultados"][0]["distancia_m"], res["resultados"][1]["distancia_m"])
        for item in res["resultados"]:
            self.assertIn("google_maps_url", item)
            self.assertIn("waze_url", item)
            self.assertIn(str(item["lat"]), item["waze_url"])
            self.assertIn("%2C", item["waze_url"])
            self.assertTrue(item["waze_url"].startswith("https://waze.com/ul?"))
        self.assertIn("opening_hours", res["resultados"][0])
        self.assertFalse(res["confiavel"])

    def test_distancia_tempo_single_and_multiple_destinations(self):
        # single destination uses route
        geo_payloads = [
            [{"display_name": "Origem", "lat": "-23.5505", "lon": "-46.6333", "type": "road", "class": "highway", "osm_type": "node", "osm_id": 10}],
            [{"display_name": "Destino", "lat": "-23.5614", "lon": "-46.6559", "type": "road", "class": "highway", "osm_type": "node", "osm_id": 11}],
        ]
        route_payload = {"code": "Ok", "routes": [{"distance": 4200.0, "duration": 900.0}]}
        with mock.patch.object(m, "http_get_json", side_effect=geo_payloads + [route_payload]) as http:
            res = m.tool_distancia_tempo({"origem": "A", "destinos": "B", "modo": "driving"})
        self.assertEqual(len(res["resultados"]), 1)
        r = res["resultados"][0]
        self.assertEqual(r["nome"], "Destino")
        self.assertAlmostEqual(r["distancia_m"], 4200.0)
        self.assertAlmostEqual(r["duracao_s"], 900.0)
        self.assertIn("waze_url", r)
        self.assertIn("ll=-23.5614,-46.6559", r["waze_url"].replace("%2C", ","))
        self.assertIn("não inclui trânsito em tempo real", res["aviso"].lower())
        self.assertFalse(res["confiavel"])
        # verify route endpoint used
        self.assertTrue(any("/route/v1/driving/" in str(c.args[0]) for c in http.call_args_list if c.args))

        # multiple destinations uses table
        m._LAST_NOMINATIM_TS = 0.0
        geo_payloads2 = [
            [{"display_name": "Origem2", "lat": "-23.5505", "lon": "-46.6333", "type": "road", "class": "highway", "osm_type": "node", "osm_id": 20}],
            [{"display_name": "D1", "lat": "-23.5614", "lon": "-46.6559", "type": "road", "class": "highway", "osm_type": "node", "osm_id": 21}],
            [{"display_name": "D2", "lat": "-23.5700", "lon": "-46.6500", "type": "road", "class": "highway", "osm_type": "node", "osm_id": 22}],
        ]
        table_payload = {"code": "Ok", "distances": [[0, 3000.0, 5000.0]], "durations": [[0, 600.0, 1200.0]]}
        with mock.patch.object(m, "http_get_json", side_effect=geo_payloads2 + [table_payload]) as http2:
            res2 = m.tool_distancia_tempo({"origem": "A2", "destinos": ["B1", "B2"], "modo": "cycling"})
        self.assertEqual(len(res2["resultados"]), 2)
        self.assertEqual(res2["resultados"][0]["nome"], "D1")
        self.assertEqual(res2["resultados"][1]["distancia_m"], 5000.0)
        self.assertEqual(res2["resultados"][1]["duracao_s"], 1200.0)
        # cycling should not include waze_url and must use dedicated FOSSGIS bike backend
        self.assertNotIn("waze_url", res2["resultados"][0])
        self.assertTrue(
            any("routing.openstreetmap.de/routed-bike/table/v1/" in str(c.args[0]) for c in http2.call_args_list if c.args)
        )

    def test_buscar_proximos_pizza_and_pizzaria_build_cuisine_filter(self):
        overpass = {
            "elements": [
                {"type": "node", "id": 10, "lat": -23.5610, "lon": -46.6560, "tags": {"name": "Pizzaria Teste", "amenity": "restaurant", "cuisine": "pizza"}},
            ]
        }
        for categoria in ("pizza", "pizzaria"):
            with mock.patch.object(m, "http_post_form", return_value=overpass) as post:
                res = m.tool_buscar_proximos({"origem": "-23.5615894,-46.6565585", "categoria": categoria, "raio_m": 1000})
            self.assertEqual(post.call_count, 1)
            query = post.call_args.kwargs["data"]["data"]
            self.assertIn('["amenity"="restaurant"]', query)
            self.assertIn('["cuisine"~"pizza",i]', query)
            self.assertEqual(len(res["resultados"]), 1)
            self.assertEqual(res["resultados"][0]["nome"], "Pizzaria Teste")
            self.assertFalse(res["confiavel"])

    def test_distancia_tempo_walking_uses_fossgis_foot_backend(self):
        route_payload = {"code": "Ok", "routes": [{"distance": 9750.0, "duration": 7800.0}]}
        with mock.patch.object(m, "http_get_json", return_value=route_payload) as http:
            res = m.tool_distancia_tempo({
                "origem": "-23.5615894,-46.6565585",
                "destinos": "-23.626111,-46.656584",
                "modo": "walking",
            })
        self.assertEqual(http.call_count, 1)
        self.assertIn("routing.openstreetmap.de/routed-foot/route/v1/", http.call_args.args[0])
        self.assertNotIn("waze_url", res["resultados"][0])
        self.assertAlmostEqual(res["resultados"][0]["duracao_min"], 130.0)
        self.assertFalse(res["confiavel"])

    def test_tools_call_error_returns_is_error_and_jsonrpc_stays_valid(self):
        # unknown tool
        resp = m.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "nope", "arguments": {}}})
        self.assertEqual(resp["jsonrpc"], "2.0")
        self.assertEqual(resp["id"], 1)
        result = resp["result"]
        self.assertTrue(result["isError"])
        self.assertEqual(result["content"][0]["type"], "text")
        parsed = json.loads(result["content"][0]["text"])
        self.assertIn("error", parsed)

        # invalid args
        resp2 = m.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "geocodificar", "arguments": {"endereco": ""}}})
        self.assertTrue(resp2["result"]["isError"])
        parsed2 = json.loads(resp2["result"]["content"][0]["text"])
        self.assertIn("error", parsed2)
        self.assertFalse(parsed2.get("confiavel", True) is not False or "aviso" not in parsed2)  # has warning fields

        # malformed request still gives jsonrpc error response shape
        resp3 = m.handle_request({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "geocodificar"}})
        self.assertTrue(resp3["result"]["isError"])

    def test_stdio_smoke_initialize_and_tools_list(self):
        inputs = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
            "",
        ]
        stdin = io.StringIO("\n".join(inputs))
        stdout = io.StringIO()
        m.serve(stdin=stdin, stdout=stdout)
        lines = [l for l in stdout.getvalue().splitlines() if l.strip()]
        self.assertEqual(len(lines), 2)  # initialize + tools/list (notification has no response)
        init = json.loads(lines[0])
        self.assertEqual(init["id"], 1)
        self.assertIn("protocolVersion", init["result"])
        self.assertIn("capabilities", init["result"])
        self.assertEqual(init["result"]["capabilities"]["tools"], {})

        listed = json.loads(lines[1])
        self.assertEqual(listed["id"], 2)
        names = [t["name"] for t in listed["result"]["tools"]]
        self.assertEqual(names, ["geocodificar", "buscar_proximos", "distancia_tempo"])

    def test_cache_expired_ttl_and_invalid_list_structure_refetch(self):
        payload = [{"display_name": "Novo", "lat": "1.0", "lon": "2.0", "type": "city", "class": "place", "osm_type": "node", "osm_id": 1}]
        cache_path = m._cache_path("geocode:1:rua ttl")
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump({"ts": time.time() - m.CACHE_TTL_SECONDS - 10, "value": payload}, f)
        with mock.patch.object(m, "http_get_json", return_value=payload) as http:
            res = m.tool_geocodificar({"endereco": "Rua TTL", "limite": 1})
        self.assertEqual(http.call_count, 1)
        self.assertEqual(res["resultados"][0]["nome"], "Novo")

        # valid JSON envelope, but list contains non-dict items
        cache_path2 = m._cache_path("geocode:1:rua lista")
        with open(cache_path2, "w", encoding="utf-8") as f:
            json.dump({"ts": time.time(), "value": ["not-a-dict", 123]}, f)
        with mock.patch.object(m, "http_get_json", return_value=payload) as http2:
            res2 = m.tool_geocodificar({"endereco": "Rua Lista", "limite": 1})
        self.assertEqual(http2.call_count, 1)
        self.assertEqual(res2["resultados"][0]["nome"], "Novo")

    def test_response_exceeds_max_response_bytes(self):
        oversized = b"x" * (m.MAX_RESPONSE_BYTES + 10)
        with mock.patch.object(m.urllib.request, "urlopen", return_value=FakeResponse(oversized)):
            with self.assertRaises(m.ToolError) as ctx:
                m.http_get_json("https://example.test/big", retries=0)
        self.assertIn("limite de tamanho", str(ctx.exception).lower())

    def test_http_retry_backoff_on_transient_503(self):
        err_503 = urllib.error.HTTPError("https://example.test", 503, "Service Unavailable", {}, None)
        ok_resp = FakeResponse([{"ok": True}])
        sleeps = []
        with mock.patch.object(m.urllib.request, "urlopen", side_effect=[err_503, ok_resp]) as urlopen:
            with mock.patch.object(m.time, "sleep", side_effect=sleeps.append):
                data = m.http_get_json("https://example.test/retry", retries=m.MAX_RETRIES)
        self.assertEqual(data, [{"ok": True}])
        self.assertEqual(urlopen.call_count, 2)
        self.assertEqual(len(sleeps), 1)

    def test_jsonrpc_ping_parse_error_and_method_not_found(self):
        ping = m.handle_request({"jsonrpc": "2.0", "id": 10, "method": "ping"})
        self.assertEqual(ping, {"jsonrpc": "2.0", "id": 10, "result": {}})

        missing = m.handle_request({"jsonrpc": "2.0", "id": 11, "method": "foo/bar"})
        self.assertEqual(missing["error"]["code"], -32601)

        stdin = io.StringIO("{not-json\n")
        stdout = io.StringIO()
        m.serve(stdin=stdin, stdout=stdout)
        err = json.loads(stdout.getvalue().strip())
        self.assertEqual(err["error"]["code"], -32700)

    def test_tools_call_rejects_extra_properties_and_ignores_notification(self):
        resp = m.handle_request({
            "jsonrpc": "2.0",
            "id": 20,
            "method": "tools/call",
            "params": {"name": "geocodificar", "arguments": {"endereco": "SP", "extra": 1}},
        })
        self.assertTrue(resp["result"]["isError"])
        parsed = json.loads(resp["result"]["content"][0]["text"])
        self.assertIn("não permitidas", parsed["error"].lower())

        called = []
        orig = m.TOOL_HANDLERS["geocodificar"]
        m.TOOL_HANDLERS["geocodificar"] = lambda args: called.append(args) or {}
        try:
            notif = m.handle_request({
                "jsonrpc": "2.0",
                "method": "tools/call",
                "params": {"name": "geocodificar", "arguments": {"endereco": "SP"}},
            })
            self.assertIsNone(notif)
            self.assertEqual(called, [])
        finally:
            m.TOOL_HANDLERS["geocodificar"] = orig


if __name__ == "__main__":
    unittest.main()
