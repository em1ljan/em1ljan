"""Локальный помощник. Для запуска без интернета предварительно загрузите модель."""

import re
import asyncio, json, os, sys, threading, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from procurement import RULES

ROOT = Path(__file__).resolve().parent
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
PORT = int(os.getenv("DEMO_PORT", "3241"))
HOST = f"127.0.0.1:{PORT}"
lock = threading.Lock()


def load():
    global model, vectors
    from sentence_transformers import SentenceTransformer
    import torch

    torch.set_num_threads(2)
    model = SentenceTransformer(
        MODEL, device="cpu", local_files_only=os.getenv("HF_HUB_OFFLINE") == "1"
    )
    vectors = model.encode(
        [" ".join(rule) for rule in RULES], normalize_embeddings=True
    )


def request_slots(question):
    s = question.lower()
    numbers = re.findall(r"\d+", s)
    quantity = re.search(r"(?<![\d.,-])(\d+)\s*(?:шт|короб|упаков)", s)
    days = re.search(r"(?<![\d.,-])(\d+)\s*(?:дн|ден|сут)", s)
    if quantity and days and len(numbers) == 2:
        q, d = int(quantity[1]), int(days[1])
        if 1 <= q <= 10000 and 1 <= d <= 30:
            return q, d
    return None


def search(question):
    with lock:
        sims = vectors @ model.encode(question, normalize_embeddings=True)
    i = int(sims.argmax())
    if sims[i] < 0.36:
        return {
            "answer": "Не нашёл надёжного совпадения. Уточните вопрос о закупках или обратитесь к руководителю.",
            "source": None,
        }
    title, quote, _ = RULES[i]
    return {"answer": quote, "source": title}


async def quote(q, d):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=sys.executable, args=[str(ROOT / "procurement.py")]
    )
    async with stdio_client(params) as pipes:
        async with ClientSession(*pipes) as session:
            await session.initialize()
            reply = await session.call_tool("compare", {"quantity": q, "days": d})
            if reply.isError:
                raise ValueError("tool")
            return json.loads(reply.content[0].text)


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.send(403, {})
        path = urlsplit(self.path).path
        if path == "/":
            return self.send(200, (ROOT / "index.html").read_bytes(), "text/html")
        if path == "/rules":
            return self.send(200, [r[:2] for r in RULES])
        self.send(404, {})

    def do_POST(self):
        if (
            self.headers.get("Host") != HOST
            or self.headers.get("Origin") != "http://" + HOST
        ):
            return self.send(403, {})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2048:
                raise ValueError()
            body = json.loads(self.rfile.read(size))
            if self.path == "/search":
                query = body["question"].strip()
                if not 2 <= len(query) <= 300:
                    raise ValueError()
                slots = request_slots(query)
                if slots:
                    q, d = slots
                    rule = search("Кто согласует закупку?")
                    if not rule["source"] or not rule["source"].startswith("§ 2"):
                        raise ValueError()
                    comparison = asyncio.run(asyncio.wait_for(quote(q, d), timeout=25))
                    winner = comparison["best"]
                    if not winner:
                        raise ValueError()
                    data = {
                        "answer": f"Для {q} шт. за {d} дн. подходит «{winner['name']}». Согласует {comparison['approver']}. "
                        + rule["answer"],
                        "source": rule["source"],
                        "quantity": q,
                        "days": d,
                        "comparison": comparison,
                    }
                elif re.search(r"\d+\s*(?:шт|короб|упаков)", query.lower()):
                    data = {
                        "answer": "Укажите одно количество и срок. Например, «Нужно 100 коробок за 3 дня».",
                        "source": None,
                    }
                else:
                    data = search(query)
            elif self.path == "/compare":
                q, d = body["quantity"], body["days"]
                if (
                    type(q) != int
                    or type(d) != int
                    or not 1 <= q <= 10000
                    or not 1 <= d <= 30
                ):
                    raise ValueError()
                data = asyncio.run(asyncio.wait_for(quote(q, d), timeout=25))
            else:
                return self.send(404, {})
        except (KeyError, AttributeError, TypeError, ValueError):
            return self.send(400, {})
        except Exception as e:
            print(type(e).__name__, file=sys.stderr)
            return self.send(503, {})
        self.send(200, data)


if __name__ == "__main__":
    load()
    if "--test" in sys.argv:
        for q in [
            "Кто согласует закупку?",
            "Что приложить к заявке?",
            "Как сравнить цены с доставкой?",
            "Когда отпуск?",
        ]:
            print(q, search(q)["source"])
        print(asyncio.run(quote(100, 3)))
    else:
        with ThreadingHTTPServer(("127.0.0.1", PORT), Handler) as http:
            print("http://" + HOST, flush=True)
            if "--open" in sys.argv:
                webbrowser.open("http://" + HOST)
            http.serve_forever()
