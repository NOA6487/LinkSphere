import os
import socket
import threading

# Configuration
HOST = "127.0.0.1"
PORT = 8080
STATIC_ROOT = os.path.abspath("static")

# Allowed subdirectories according to the assignment requirements
ALLOWED_SUBDIRS = {"images", "css", "html", "js", ""}


def get_mime_type(file_path):
  """Determine MIME type based on file extension."""
  if file_path.endswith(".html") or file_path.endswith(".htm"):
    return "text/html"
  elif file_path.endswith(".css"):
    return "text/css"
  elif file_path.endswith(".png"):
    return "image/png"
  elif file_path.endswith(".jpg") or file_path.endswith(".jpeg"):
    return "image/jpeg"
  elif file_path.endswith(".js"):
    return "application/javascript"
  else:
    return "application/octet-stream"


def handle_client(client_socket):
  """Handles an individual client connection concurrently using threads."""
  try:
    request_data = b""
    while b"\r\n\r\n" not in request_data:
      chunk = client_socket.recv(1024)
      if not chunk:
        break
      request_data += chunk

    if not request_data:
      client_socket.close()
      return

    try:
      header_part = request_data.split(b"\r\n\r\n")[0].decode("utf-8")
    except UnicodeDecodeError:
      send_error_response(client_socket, 400, "Bad Request")
      client_socket.close()
      return

    lines = header_part.split("\r\n")
    request_line = lines[0]
    parts = request_line.split()

    if len(parts) != 3:
      send_error_response(client_socket, 400, "Bad Request")
      client_socket.close()
      return

    method, path, _ = parts

    if method != "GET":
      send_error_response(client_socket, 400, "Bad Request")
      client_socket.close()
      return

    if path == "/":
      path = "/index.html"

    # Security: Directory Traversal Prevention
    if ".." in path:
      send_error_response(client_socket, 403, "Forbidden")
      client_socket.close()
      return

    relative_path = path.lstrip("/")
    path_tokens = relative_path.split("/")

    if len(path_tokens) > 1:
      top_dir = path_tokens[0]
      if top_dir not in ALLOWED_SUBDIRS:
        send_error_response(client_socket, 403, "Forbidden")
        client_socket.close()
        return

    file_path = os.path.abspath(os.path.join(STATIC_ROOT, relative_path))

    if not file_path.startswith(STATIC_ROOT):
      send_error_response(client_socket, 403, "Forbidden")
      client_socket.close()
      return

    if not os.path.exists(file_path) or not os.path.isfile(file_path):
      send_error_response(client_socket, 404, "Not Found")
      client_socket.close()
      return

    mime_type = get_mime_type(file_path)
    file_size = os.path.getsize(file_path)

    with open(file_path, "rb") as f:
      body_content = f.read()

    response_headers = (
        f"HTTP/1.0 200 OK\r\n"
        f"Content-Type: {mime_type}\r\n"
        f"Content-Length: {file_size}\r\n"
        f"\r\n"
    )

    client_socket.sendall(response_headers.encode("utf-8") + body_content)

  except Exception as e:
    print(f"Error handling request: {e}")
  finally:
    client_socket.close()


def send_error_response(client_socket, status_code, reason_phrase):
  body = (
      f"<html><body><h1>{status_code} {reason_phrase}</h1></body></html>"
  ).encode("utf-8")
  response = (
      f"HTTP/1.0 {status_code} {reason_phrase}\r\n"
      f"Content-Type: text/html\r\n"
      f"Content-Length: {len(body)}\r\n"
      f"\r\n"
  ).encode("utf-8") + body
  client_socket.sendall(response)


def run_server():
  server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
  server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
  server_socket.bind((HOST, PORT))
  server_socket.listen(128)
  print(f"[*] LinkSphere Server running on http://{HOST}:{PORT}")
  print(f"[*] Serving files from root: {STATIC_ROOT}")

  try:
    while True:
      client_socket, client_address = server_socket.accept()
      client_thread = threading.Thread(
          target=handle_client, args=(client_socket,)
      )
      client_thread.daemon = True
      client_thread.start()
  except KeyboardInterrupt:
    print("\n[*] Shutting down LinkSphere server...")
  finally:
    server_socket.close()


if __name__ == "__main__":
  run_server()