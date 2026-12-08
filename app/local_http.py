import http.client
import json
import socket
import sys

HOST = "127.0.0.1"


def base_url(port: int) -> str:
    return f"http://{HOST}:{port}"


def connection(port: int, timeout: float) -> http.client.HTTPConnection:
    return http.client.HTTPConnection(HOST, port, timeout=timeout)


def healthy(port: int) -> bool:
    client = connection(port, timeout=2)
    try:
        client.request("GET", "/health")
        with client.getresponse() as response:
            return response.status == 200 and json.load(response).get("status") == "ok"
    except OSError, ValueError, http.client.HTTPException, AttributeError:
        return False
    finally:
        client.close()


def port_free(port: int) -> bool:
    with socket.socket() as sock:
        if sys.platform == "win32":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)

        try:
            sock.bind((HOST, port))
            return True
        except OSError:
            return False
