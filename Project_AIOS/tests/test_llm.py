"""Manual Qwen3 chat benchmark. Run with python -m tests.test_llm."""
import http.client
import json
import time


def chat(schema=None):
    instruction = "Introduce yourself to Michael in two short sentences."
    if schema:
        instruction += " Return JSON with a greeting and an introduction."
    payload = dict(model="qwen3:4b", stream=False, think=False,
                   messages=[{"role": "system", "content": "You are AAVA, the Adaptive Autonomous Virtual Agent."},
                             {"role": "user", "content": instruction}],
                   options={"temperature": 0, "num_predict": 256})
    if schema:
        payload["format"] = schema
    client = http.client.HTTPConnection("127.0.0.1", 11435, timeout=120)
    start = time.perf_counter()
    try:
        client.request("POST", "/api/chat", json.dumps(payload), {"Content-Type": "application/json"})
        response = client.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Ollama returned HTTP {response.status}")
        result = json.load(response)
    finally:
        client.close()
    print(f"Total time: {time.perf_counter()-start:.2f} seconds")
    tokens = result.get("eval_count", 0)
    seconds = result.get("eval_duration", 0) / 1e9
    print("Generated tokens:", tokens)
    if seconds:
        print(f"Speed: {tokens/seconds:.2f} tokens/sec")
    if result.get("done_reason") != "stop":
        raise RuntimeError("Incomplete reply: " + str(result.get("done_reason")))
    return result["message"]["content"].strip()


if __name__ == "__main__":
    print(chat())
