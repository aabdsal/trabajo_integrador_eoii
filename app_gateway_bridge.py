import argparse
import json
import socket

from asyncua.sync import Client as opcua_client
from paho.mqtt.client import Client as mqtt_client

MQTT_TOPIC = "planta1/celda1/robots/telemetria"
NAMESPACE_URI = "urn:freeopcua:python:server"
THE_BROKER = "127.0.0.1"


class DataGatewayBridge:
    def __init__(self, udp_port, tcp_port, num_iter, mqtt_port, opcua_port):
        super().__init__()
        self.udp_port_ = udp_port
        self.tcp_port_ = tcp_port
        self.num_iter_ = num_iter
        self.mqtt_port_ = mqtt_port
        self.opcua_port_ = opcua_port

    def start_bridge(self):
        udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        server_address = ("localhost", self.udp_port_)
        udp_socket.bind(server_address)

        tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tcp_socket.connect(("localhost", self.tcp_port_))

        clientMqtt = mqtt_client(client_id="susc_gateway_bridge")
        clientMqtt.connect(THE_BROKER, self.mqtt_port_)
        clientMqtt.loop_start()

        clientOpcua = opcua_client(
            f"opc.tcp://localhost:{self.opcua_port_}/freeopcua/server/"
        )
        clientOpcua.connect()
        objects = clientOpcua.nodes.objects
        namespace_idx = clientOpcua.get_namespace_index(NAMESPACE_URI)
        robot = objects.get_child([f"{namespace_idx}:Robot1"])

        with tcp_socket.makefile("r", encoding="utf-8") as lector:
            while True:
                try:
                    udp_data, _ = udp_socket.recvfrom(4096)  # apleguen bytes
                except Exception as exc:
                    print(f"Error al recibir por UDP: {exc}")
                    udp_data = b"ERROR"

                server_status = "SIN_EVALUAR"
                try:
                    tcp_socket.sendall(udp_data.strip() + b"\n")  # se envien bytes
                    ack = lector.readline()
                    if not ack:
                        raise ValueError("No se recibio ack")
                    ack_json = json.loads(ack)
                    if ack_json["status"] == "NACK":
                        raise ValueError("Error en el servidor")
                    else:
                        server_status = ack_json["server_status"]
                except Exception as exc:
                    print(f"Error en el ack: {exc}")

                trama = json.loads(udp_data.decode("utf-8"))
                trama["server_status"] = server_status

                try:
                    clientMqtt.publish(MQTT_TOPIC, json.dumps(trama))
                except Exception as exc:
                    print(f"Error al publicar por MQTT: {exc}")

                try:
                    variables_robot = {
                        nombre: robot.get_child([f"{namespace_idx}:{nombre}"])
                        for nombre in (
                            "R1Pos_x",
                            "R1Pos_y",
                            "Bateria",
                            "TempMotor",
                            "Estado",
                        )
                    }
                    variables_robot["R1Pos_x"].write_value(float(trama["pos_x"]))
                    variables_robot["R1Pos_y"].write_value(float(trama["pos_y"]))
                    variables_robot["Bateria"].write_value(float(trama["battery"]))
                    variables_robot["TempMotor"].write_value(float(trama["temp_motor"]))
                    variables_robot["Estado"].write_value(str(trama["server_status"]))

                except Exception as exc:
                    print(f"Error al actualizar OPC UA: {exc}")
                
                if self.num_iter_ > 0:
                    self.num_iter_ -= 1
                    if self.num_iter_ == 0:
                        break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="app_gateway_bridge")
    parser.add_argument(
        "--udp-port", type=int, default=3000, help="Puerto UDP de escucha"
    )
    parser.add_argument(
        "--tcp-port", type=int, default=5000, help="Puerto UDP de escucha"
    )
    parser.add_argument(
        "--num-iter", type=int, default=360, help="Tramas por cliente (0 = sin fin)"
    )
    parser.add_argument(
        "--mqtt-port", type=int, default=1883, help="Puerto UDP de escucha"
    )
    parser.add_argument(
        "--opcua-port", type=int, default=4840, help="Puerto UDP de escucha"
    )

    args = parser.parse_args()

    app = DataGatewayBridge(
        args.udp_port, args.tcp_port, args.num_iter, args.mqtt_port, args.opcua_port
    )
    app.start_bridge()
