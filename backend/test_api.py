import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"


def http_get(path: str) -> tuple[int, dict | list]:
    req = urllib.request.Request(f"{BASE_URL}{path}", method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def http_post_multipart(
    path: str, shloka_id: str, filename: str, file_bytes: bytes, content_type: str
) -> tuple[int, dict]:
    boundary = f"----Boundary{uuid.uuid4().hex}"
    parts = [
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="shloka_id"\r\n\r\n'
        f"{shloka_id}\r\n".encode("utf-8"),
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="audio"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"),
        file_bytes,
        f"\r\n--{boundary}--\r\n".encode("utf-8"),
    ]
    body = b"".join(parts)
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def main() -> int:
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    try:
        # Wait for server startup + model load
        for _ in range(60):
            try:
                status, data = http_get("/health")
                if status == 200 and data.get("model_loaded"):
                    print("1. GET /health:", status, data)
                    break
            except Exception:
                time.sleep(1)
        else:
            print("Server failed to start within timeout")
            return 1

        # Shlokas (should now be 10)
        s_status, shlokas = http_get("/api/shlokas")
        print(f"2. GET /api/shlokas: {s_status}, count={len(shlokas)}")
        assert s_status == 200 and len(shlokas) == 10

        s_404, err_404 = http_get("/api/shlokas/999")
        print(f"3. GET /api/shlokas/999: {s_404} -> {err_404}")
        assert s_404 == 404

        # POST /api/analyze with real audio
        audio_bytes = Path("data/reference_audio/gayatri_mantra.wav").read_bytes()
        a_status, a_data = http_post_multipart(
            "/api/analyze", "1", "gayatri_mantra.wav", audio_bytes, "audio/wav"
        )
        print(f"4. POST /api/analyze (valid): {a_status}")
        print(json.dumps(a_data, ensure_ascii=False, indent=2)[:1200])
        assert a_status == 200
        attempt_id = a_data["attempt_id"]

        # Error handling tests
        bad_id_status, bad_id_data = http_post_multipart(
            "/api/analyze", "999", "gayatri_mantra.wav", audio_bytes, "audio/wav"
        )
        print(f"5. POST /api/analyze (invalid shloka_id): {bad_id_status} -> {bad_id_data}")
        assert bad_id_status == 404

        bad_ext_status, bad_ext_data = http_post_multipart(
            "/api/analyze", "1", "notes.txt", b"hello", "text/plain"
        )
        print(f"6. POST /api/analyze (unsupported ext): {bad_ext_status} -> {bad_ext_data}")
        assert bad_ext_status == 400

        empty_status, empty_data = http_post_multipart(
            "/api/analyze", "1", "empty.wav", b"", "audio/wav"
        )
        print(f"7. POST /api/analyze (empty audio): {empty_status} -> {empty_data}")
        assert empty_status == 400

        corrupt_status, corrupt_data = http_post_multipart(
            "/api/analyze", "1", "corrupt.wav", b"not-a-valid-wav-file", "audio/wav"
        )
        print(f"8. POST /api/analyze (corrupt audio): {corrupt_status} -> {corrupt_data}")
        assert corrupt_status == 400

        # GET /api/results
        r_status, r_list = http_get("/api/results")
        print(f"9. GET /api/results: {r_status}, count={len(r_list)}, latest_id={r_list[0]['attempt_id']}")
        assert r_status == 200 and r_list[0]["attempt_id"] == attempt_id

        # GET /api/results/{attempt_id}
        d_status, d_data = http_get(f"/api/results/{attempt_id}")
        print(
            f"10. GET /api/results/{attempt_id}: {d_status}, overall_score={d_data['overall_score']}, audio_path={d_data['audio_path']}"
        )
        assert d_status == 200 and d_data["attempt_id"] == attempt_id

        r404_status, r404_data = http_get("/api/results/999999")
        print(f"11. GET /api/results/999999: {r404_status} -> {r404_data}")
        assert r404_status == 404

        # GET /api/results/{attempt_id}/audio
        with urllib.request.urlopen(
            f"{BASE_URL}/api/results/{attempt_id}/audio", timeout=15
        ) as aresp:
            audio_ct = aresp.headers.get("Content-Type", "")
            audio_len = len(aresp.read())
            print(
                f"12. GET /api/results/{attempt_id}/audio: {aresp.status}, Content-Type={audio_ct}, bytes={audio_len}"
            )
            assert aresp.status == 200 and "audio/wav" in audio_ct and audio_len == len(audio_bytes)

        try:
            urllib.request.urlopen(f"{BASE_URL}/api/results/999999/audio", timeout=10)
            assert False, "Expected 404 for missing attempt audio"
        except urllib.error.HTTPError as err:
            print(f"13. GET /api/results/999999/audio: {err.code}")
            assert err.code == 404

        for ref_file in [
            "gayatri_mantra.wav",
            "asato_ma.wav",
            "vakratunda_mahakaya.wav",
            "bhagavad_gita_2_47.wav",
            "mahamrityunjaya_mantra.wav",
            "saraswati_vandana.wav",
            "guru_brahma.wav",
            "bhagavad_gita_2_48.wav",
            "ganesh_mantra.wav",
            "hanuman_chalisa_doha.wav",
        ]:
            with urllib.request.urlopen(
                f"{BASE_URL}/static/reference_audio/{ref_file}", timeout=10
            ) as rresp:
                print(f"14. GET /static/reference_audio/{ref_file}: {rresp.status}, bytes={len(rresp.read())}")
                assert rresp.status == 200

        print("ALL API TESTS PASSED!")
        return 0
    finally:
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == "__main__":
    raise SystemExit(main())
