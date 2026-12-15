import os
import socket
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
hostname = socket.gethostname()


@app.route("/api/message")
def message():
    return jsonify(message="Hello from Python v2!", application="Kubernetes homework")


@app.route("/api/info")
def info():
    return jsonify(hostname=hostname, version="2.0")


@app.route("/api/compute")
def compute():
    seconds = min(float(request.args.get("seconds", 1)), 15)
    start = time.time()
    primes = 0
    n = 2
    while time.time() - start < seconds:
        if all(n % i for i in range(2, int(n ** 0.5) + 1)):
            primes += 1
        n += 1
    return jsonify(
        hostname=hostname,
        execution_time=round(time.time() - start, 2),
        calculation="prime numbers",
        result=primes,
    )


@app.route("/health")
def health():
    return "ok"


def send(url, seconds):
    try:
        r = requests.get(f"{url}/api/compute", params={"seconds": seconds}, timeout=30)
        print(r.status_code, r.text.strip(), flush=True)
    except requests.RequestException as e:
        print("error:", e, flush=True)


def load_generator():
    url = os.environ["BACKEND_URL"]
    interval = float(os.environ["REQUEST_INTERVAL"])
    duration = os.environ["COMPUTE_DURATION"]
    concurrent = int(os.environ["CONCURRENT_REQUESTS"])
    with ThreadPoolExecutor(concurrent) as pool:
        while True:
            list(pool.map(lambda _: send(url, duration), range(concurrent)))
            time.sleep(interval)


if __name__ == "__main__":
    mode = os.environ["APP_MODE"]
    if mode == "server":
        app.run(host="0.0.0.0", port=5000)
    elif mode == "load-generator":
        load_generator()
    else:
        raise SystemExit(f"unknown APP_MODE: {mode}")
