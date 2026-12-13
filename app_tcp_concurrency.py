import argparse
import json
import socket
import threading
import time


def evaluate_status(trama) -> dict:
    if isinstance(trama, str):
        try:
            datos = json.loads(trama)
        except json.JSONDecodeError:
            return {
                "status": "NACK",
                "reason": "INVALID_JSON",
            }
    elif isinstance(trama, dict):
        datos = trama
    else:
        return {
            "status": "NACK",
            "reason": "INVALID_JSON",
        }

    try:
        temp = float(datos["temp_motor"])
        battery = float(datos["battery"])
        robot_id = datos["robot_id"]
        seq = datos["seq"]
    except Exception:
        return {
            "status": "NACK",
            "reason": "INVALID_JSON",
        }

    if temp > 40.0:
        status = "ALARM_HIGH_TEMP"
    elif battery < 20.0:
        status = "ALARM_LOW_BATTERY"
    else:
        status = "NORMAL"

    return {
        "status": "ACK",
        "robot_id": robot_id,
        "seq": seq,
        "server_status": status,
    }


class MultithreadedTCPApp:
    def __init__(
        self, port=5000, num_iter=360, self_test=False, clients=1, process_delay=0.0
    ):
        self.port_ = port
        self.num_iter_ = num_iter
        self.self_test_ = self_test
        self.clients_ = clients if clients > 0 else (1 if self_test else 0)
        self.process_delay_ = process_delay

    def run_application(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as tcp_socket:
            tcp_socket.bind(("127.0.0.1", self.port_))
            tcp_socket.listen()
            print(f"Servidor TCP escuchando en 127.0.0.1:{self.port_}")

            if self.self_test_:
                self.test_application(tcp_socket)
                return

            try:
                while True:
                    client_socket, addr = tcp_socket.accept()
                    client_thread = threading.Thread(
                        target=self.client_handler_thread,
                        args=(client_socket, addr),
                        daemon=True,
                    )
                    client_thread.start()
            except KeyboardInterrupt:
                print("\nCerrando servidor TCP")

    def client_handler_thread(self, client_socket, addr):
        print(f"Conexión establecida con {addr}")
        processed = 0

        try:
            with client_socket, client_socket.makefile("r", encoding="utf-8") as lector:
                for linea in lector:
                    if self.num_iter_ > 0 and processed >= self.num_iter_:
                        break
                    ack = self.evaluate_status(linea)
                    if self.process_delay_ > 0:
                        time.sleep(self.process_delay_)

                    try:
                        self.send_json(client_socket, ack)
                    except Exception as exc:
                        print(f"Error al responder a {addr}: {exc}")
                        break
                    processed += 1
        except Exception as exc:
            print(f"Error de conexión con {addr}: {exc}")
        finally:
            print(f"Conexión cerrada con {addr}")

    def test_application(self, tcp_socket):
        results = [None] * self.clients_
        clients = []
        for i in range(self.clients_):
            client = threading.Thread(target=self.self_test_client, args=(i, results))
            clients.append(client)
        handlers = []

        for client in clients:
            client.start()

        for _ in clients:
            conn, addr = tcp_socket.accept()
            handler = threading.Thread(
                target=self.client_handler_thread, args=(conn, addr)
            )
            handler.start()
            handlers.append(handler)

        for thread in clients + handlers:
            thread.join()

        print(f"Resultados self-test: {results}")
        return results

    def self_test_client(self, client_id, results):
        message = {
            "robot_id": f"SELF_TEST_{client_id + 1}",
            "seq": client_id + 1,
            "battery": 90.0,
            "temp_motor": 35.0,
        }
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as test_tcp:
                test_tcp.connect(("127.0.0.1", self.port_))
                with test_tcp.makefile("r", encoding="utf-8") as reader:
                    test_tcp.sendall((json.dumps(message) + "\n").encode("utf-8"))
                    response = reader.readline()
                    if response:
                        results[client_id] = json.loads(response)
                    else:
                        print(f"Cliente de prueba {client_id + 1}: conexión cerrada")
        except Exception as exc:
            print(f"Error en cliente de prueba {client_id + 1}: {exc}")

    def evaluate_status(self, linea) -> dict:
        res = evaluate_status(linea)
        if res["status"] == "NACK":
            print("Trama inválida, no está en formato JSON válido")
        return res

    def send_json(self, conn, ack):
        json_data = json.dumps(ack)
        conn.sendall((json_data + "\n").encode("utf-8"))
        print(f"Enviado {ack['status']}: {json_data}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Servidor TCP concurrente de control (EOII)"
    )
    parser.add_argument("--port", type=int, default=5000, help="Puerto TCP de escucha")
    parser.add_argument(
        "--num-iter", type=int, default=360, help="Tramas por cliente (0 = sin fin)"
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        default=False,
        help="Lanza clientes internos de prueba",
    )
    parser.add_argument(
        "--clients", type=int, default=1, help="Nº de clientes de prueba a la vez"
    )
    parser.add_argument(
        "--process-delay",
        type=float,
        default=0.0,
        help="Segundos de procesado simulado por trama",
    )

    args = parser.parse_args()

    app = MultithreadedTCPApp(
        port=args.port,
        num_iter=args.num_iter,
        self_test=args.self_test,
        clients=args.clients,
        process_delay=args.process_delay,
    )
    app.run_application()
