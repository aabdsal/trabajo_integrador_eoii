import argparse
import json
import random
import time
from datetime import datetime
from socket import AF_INET, SOCK_DGRAM, socket

LOCALHOST = "127.0.0.1"
MIN_COORD = -10.0
MAX_COORD = 10.0


class Robot:
    def __init__(self):
        self.pos_x_ = round(random.uniform(MIN_COORD, MAX_COORD), 2)
        self.pos_y_ = round(random.uniform(MIN_COORD, MAX_COORD), 2)
        self.battery_ = 100.0
        self.temp_motor_ = 35.0
        self.status_ = "MOVING"

    def actualizar_estado(self):
        if self.status_ == "CHARGING":
            self.battery_ = min(100.0, self.battery_ + 2.0)
            self.temp_motor_ = max(
                25.0, self.temp_motor_ - 0.5 + random.uniform(-0.3, 0.3)
            )
            if self.battery_ >= 95.0:
                self.status_ = "MOVING"
            return

        if self.battery_ < 15.0:
            self.status_ = "CHARGING"
            return

        # Alterna ocasionalmente entre MOVING e IDLE
        if random.random() < 0.15:
            self.status_ = "IDLE"
        else:
            self.status_ = "MOVING"

        if self.status_ == "MOVING":
            move_x = random.uniform(-0.8, 0.8)
            move_y = random.uniform(-0.8, 0.8)
            self.pos_x_ = clamp(self.pos_x_ + move_x)
            self.pos_y_ = clamp(self.pos_y_ + move_y)
            self.battery_ = max(0.0, self.battery_ - 0.5)
            self.temp_motor_ = min(
                50.0, max(30.0, self.temp_motor_ + random.uniform(-1.5, 2.0))
            )
        else:
            self.battery_ = max(0.0, self.battery_ - 0.1)
            self.temp_motor_ = max(28.0, self.temp_motor_ + random.uniform(-1.0, 0.5))


def clamp(coord: float) -> float:
    if coord < MIN_COORD:
        return MIN_COORD
    if coord > MAX_COORD:
        return MAX_COORD
    return coord


def generar_mensaje(rob: Robot, seq: int) -> dict:
    rob.actualizar_estado()

    message = {
        "robot_id": "ROBOT_AGV_01",
        "seq": seq,
        "timestamp": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "pos_x": round(rob.pos_x_, 2),
        "pos_y": round(rob.pos_y_, 2),
        "battery": round(rob.battery_, 2),
        "temp_motor": round(rob.temp_motor_, 2),
        "status": rob.status_,
    }
    return message


def run_udp_sensor(
    port: int = 3000, iterations: int = 360, scada_port: int = 0, period: float = 0.5
) -> None:
    server_address = (LOCALHOST, port)
    rob = Robot()
    seq = 1

    with socket(AF_INET, SOCK_DGRAM) as udp_socket:
        try:
            while True:
                message = generar_mensaje(rob, seq)
                payload = json.dumps(message).encode("utf-8")
                udp_socket.sendto(payload, server_address)

                if scada_port != 0:
                    udp_socket.sendto(payload, (LOCALHOST, scada_port))

                print(f"[UDP seq={seq}] Enviado: {message}")

                if iterations > 0 and seq >= iterations:
                    break

                seq += 1
                time.sleep(period)
        except KeyboardInterrupt:
            print("\nEmisor UDP detenido.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Sensor UDP simulado del robot AGV (EOII)"
    )
    parser.add_argument("--port", type=int, default=3000, help="Puerto UDP destino")
    parser.add_argument(
        "--scada-port",
        type=int,
        default=0,
        help="Copia opcional para SCADA (0 = no enviar)",
    )
    parser.add_argument(
        "--num-iter", type=int, default=360, help="Número de iteraciones (0 = sin fin)"
    )
    parser.add_argument(
        "--period", type=float, default=0.5, help="Segundos entre envíos"
    )

    args = parser.parse_args()
    run_udp_sensor(
        port=args.port,
        iterations=args.num_iter,
        scada_port=args.scada_port,
        period=args.period,
    )
