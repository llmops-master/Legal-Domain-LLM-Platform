"""Smoke test for the serving endpoint.

Tests mock, vLLM modes with health check, sync/streaming inference, and metrics.
"""
import os
import requests
import sys

URL = os.environ.get("SERVE_URL", "http://localhost:8080")


def test_health():
    """Test /health endpoint."""
    print("\n=== Testing /health ===")
    try:
        r = requests.get(f"{URL}/health", timeout=5)
        print(f"Status: {r.status_code}")
        print(f"Response: {r.json()}")
        assert r.status_code == 200, f"Expected 200, got {r.status_code}"
        print("✓ /health passed")
        return True
    except Exception as e:
        print(f"✗ /health failed: {e}")
        return False


def test_predict_sync():
    """Test /predict endpoint with sync mode."""
    print("\n=== Testing /predict (sync) ===")
    try:
        payload = {
            "prompt": "What are the key obligations in a non-disclosure agreement?",
            "stream": False
        }
        r = requests.post(f"{URL}/predict", json=payload, timeout=10)
        print(f"Status: {r.status_code}")
        resp_json = r.json()
        print(f"Model: {resp_json.get('model', {}).get('model_name', 'N/A')}")
        print(f"Output (first 50 chars): {resp_json.get('output', '')[:50]}...")
        assert r.status_code == 200, f"Expected 200, got {r.status_code}"
        assert "output" in resp_json, "No 'output' key in response"
        print("✓ /predict (sync) passed")
        return True
    except Exception as e:
        print(f"✗ /predict (sync) failed: {e}")
        return False


def test_predict_stream():
    """Test /predict endpoint with streaming mode."""
    print("\n=== Testing /predict (stream) ===")
    try:
        payload = {
            "prompt": "Explain the role of indemnification clauses.",
            "stream": True
        }
        r = requests.post(f"{URL}/predict", json=payload, timeout=10, stream=True)
        print(f"Status: {r.status_code}")
        assert r.status_code == 200, f"Expected 200, got {r.status_code}"
        
        # Read a few chunks
        chunks = []
        for i, chunk in enumerate(r.iter_content(chunk_size=50)):
            chunks.append(chunk)
            if i >= 2:
                break
        
        print(f"Received {len(chunks)} chunks")
        print(f"First chunk (bytes): {chunks[0][:30] if chunks else 'None'}")
        assert len(chunks) > 0, "No chunks received"
        print("✓ /predict (stream) passed")
        return True
    except Exception as e:
        print(f"✗ /predict (stream) failed: {e}")
        return False


def test_metrics():
    """Test /metrics endpoint (Prometheus)."""
    print("\n=== Testing /metrics ===")
    try:
        r = requests.get(f"{URL}/metrics", timeout=5)
        print(f"Status: {r.status_code}")
        text = r.text
        print(f"Response length: {len(text)} bytes")
        assert r.status_code == 200, f"Expected 200, got {r.status_code}"
        assert "serving_requests_total" in text, "Prometheus metric not found"
        print("✓ /metrics passed")
        return True
    except Exception as e:
        print(f"✗ /metrics failed: {e}")
        return False


def run():
    """Run all smoke tests."""
    print("=" * 60)
    print("SERVING SMOKE TEST SUITE")
    print("=" * 60)
    print(f"Target URL: {URL}")
    
    tests = [
        test_health,
        test_predict_sync,
        test_predict_stream,
        test_metrics,
    ]
    
    results = []
    for test_func in tests:
        result = test_func()
        results.append(result)
    
    print("\n" + "=" * 60)
    print(f"SUMMARY: {sum(results)}/{len(results)} tests passed")
    print("=" * 60)
    
    return all(results)


if __name__ == "__main__":
    success = run()
    sys.exit(0 if success else 1)
