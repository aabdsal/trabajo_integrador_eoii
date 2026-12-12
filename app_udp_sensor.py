import argparse
from array import array
import json
import random
import time
from datetime import datetime
from socket import AF_INET, SOCK_DGRAM, socket

LOCALHOST = "127.0.0.1"
MIN = -10.0
MAX = 10.0

class Robot:
    def __init__(self):
        self.pos_x_ = random.uniform(MIN, MAX)
        self.pos_y_ = random.uniform(MIN, MAX)
        self.battery_ = 100.0
        self.temp_motor_ = 0

    def cargar(self):
        while self.battery_ < 95.0:
            self.battery_ += 1.0

    def descargar(self):
        self.battery_ -= 1.0


def clamp(coord: float) -> float:

    if coord < MIN:
        coord = MAX
    elif coord > MAX:
        coord = MIN
    return coord


def generar_mensaje(rob: Robot, seq: int) -> dict:

    move_x = random.uniform(-1.0, 1.0)
    move_y = random.uniform(-1.0, 1.0)
    rob.pos_x_ += clamp(move_x)
    rob.pos_y_ += clamp(move_y)
    rob.temp_motor_ = random.uniform(30.0, 50.0)
    
    rob.descargar()
    new_battery = rob.battery_
    status = "MOVING" if move_x != 0.0 and move_y != 0.0 else "IDLE"
    if rob.battery_ < 15.0:
        status = "CHARGING"
        rob.cargar()

    message = {
        "robot_id": "ROBOT_AGV_01",
        "seq": seq,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M;%S"),
        "pos_x": str(rob.pos_x_),
        "pos_y": str(rob.pos_y_),
        "battery": str(new_battery),
        "temp_motor": rob.temp_motor_,
        "status": status,
    }
    return message


def run_udp_sensor(port, scada_port, num_iter, period) -> None:
    udp_socket = socket(AF_INET, SOCK_DGRAM)
    server_address = (LOCALHOST, port)
        
    rob = Robot()

    seq = 0
    while True:
        
        message = generar_mensaje(rob, seq)
        udp_socket.sendto(json.dumps(message).encode(), server_address)

        if scada_port != 0:
            scada_address = (LOCALHOST, scada_port)
            udp_socket.sendto(json.dumps(message).encode(), scada_address)
        
        print("Enviando a gateway bridge")

        if num_iter > 0:
            num_iter -= 1

            if num_iter == 0:
                break
        seq += 1
        time.sleep(period)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Servidor TCP concurrente de control (EOII)"
    )
    parser.add_argument("--port", type=int, default=3000, help="Puerto TCP de escucha")
    parser.add_argument("--scada-port", type=int, default=0, help="Copia opcional, 0 = no enviar")
    parser.add_argument("--num-iter", type=int, default=360, help="Num iteraciones")
    parser.add_argument("--period", type=int, default=0.5, help="Segundos entre envíos")
    # los valores quedan en args.port y args.num_iter
    args = parser.parse_args()
    run_udp_sensor(
        port=args.port,
        scada_port=args.scada_port,
        num_iter=args.num_iter,
        period=args.period,
    )
