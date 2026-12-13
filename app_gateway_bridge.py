import argparse
import json
import socket

from asyncua.sync import Client as opcua_client
from paho.mqtt.client import Client as mqtt_client

MQTT_TOPIC = "planta1/celda1/robots/telemetria"
NAMESPACE_URI = "urn:freeopcua:python:server"
THE_BROKER = "127.0.0.1"


class DataGatewayBridge:
    def __init__(
        self,
        udp_port=3000,
        tcp_port=5000,
        num_iter=360,
        mqtt_port=1883,
        opcua_port=4840,
    ):
        super().__init__()
        self.udp_port_ = udp_port
        self.tcp_port_ = tcp_port
        self.num_iter_ = num_iter
        self.mqtt_port_ = mqtt_port
        self.opcua_port_ = opcua_port

    def start_bridge(self):
        udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp_socket.bind(("127.0.0.1", self.udp_port_))
        print(f"Bridge escuchando UDP en 127.0.0.1:{self.udp_port_}")

        tcp_socket = None
        lector_tcp = None
        try:
            tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            tcp_socket.connect(("127.0.0.1", self.tcp_port_))
            lector_tcp = tcp_socket.makefile("r", encoding="utf-8")
            print(f"Bridge conectado a servidor TCP 127.0.0.1:{self.tcp_port_}")
        except Exception as exc:
            print(f"Aviso: no se pudo conectar al servidor TCP: {exc}")
            tcp_socket = None

        clientMqtt = None
        try:
            clientMqtt = mqtt_client(client_id="susc_gateway_bridge")
            clientMqtt.connect(THE_BROKER, self.mqtt_port_)
            clientMqtt.loop_start()
            print(f"Bridge conectado a bróker MQTT {THE_BROKER}:{self.mqtt_port_}")
        except Exception as exc:
            print(f"Aviso: no se pudo conectar al bróker MQTT: {exc}")
            clientMqtt = None

        clientOpcua = None
        variables_robot = {}
        try:
            clientOpcua = opcua_client(
                f"opc.tcp://127.0.0.1:{self.opcua_port_}/freeopcua/server/"
            )
            clientOpcua.connect()
            objects = clientOpcua.nodes.objects
            namespace_idx = clientOpcua.get_namespace_index(NAMESPACE_URI)
            robot = objects.get_child([f"{namespace_idx}:Robot1"])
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
            print(f"Bridge conectado a servidor OPC UA 127.0.0.1:{self.opcua_port_}")
        except Exception as exc:
            print(f"Aviso: no se pudo conectar al servidor OPC UA: {exc}")
            clientOpcua = None

        procesadas = 0
        try:
            while self.num_iter_ == 0 or procesadas < self.num_iter_:
                try:
                    udp_data, _ = udp_socket.recvfrom(4096)
                except Exception as exc:
                    print(f"Error al recibir por UDP: {exc}")
                    continue

                try:
                    trama = json.loads(udp_data.decode("utf-8"))
                except Exception as exc:
                    print(f"Datagrama UDP no válido como JSON: {exc}")
                    continue

                server_status = "SIN_EVALUAR"
                if tcp_socket is not None and lector_tcp is not None:
                    try:
                        tcp_socket.sendall(udp_data.strip() + b"\n")
                        ack = lector_tcp.readline()
                        if not ack:
                            raise ValueError("Conexión cerrada por el servidor TCP")
                        ack_json = json.loads(ack)
                        if ack_json.get("status") == "ACK":
                            server_status = ack_json.get("server_status", "SIN_EVALUAR")
                        else:
                            print(f"Servidor TCP devolvió NACK: {ack_json}")
                    except Exception as exc:
                        print(
                            f"Error en comunicación TCP (se usará SIN_EVALUAR): {exc}"
                        )

                trama["server_status"] = server_status
                print(f"[Bridge seq={trama.get('seq')}] server_status={server_status}")

                if clientMqtt is not None:
                    try:
                        clientMqtt.publish(MQTT_TOPIC, json.dumps(trama), qos=1)
                    except Exception as exc:
                        print(f"Error al publicar por MQTT: {exc}")

                if clientOpcua is not None and variables_robot:
                    try:
                        variables_robot["R1Pos_x"].write_value(float(trama["pos_x"]))
                        variables_robot["R1Pos_y"].write_value(float(trama["pos_y"]))
                        variables_robot["Bateria"].write_value(float(trama["battery"]))
                        variables_robot["TempMotor"].write_value(
                            float(trama["temp_motor"])
                        )
                        variables_robot["Estado"].write_value(str(server_status))
                    except Exception as exc:
                        print(f"Error al actualizar OPC UA: {exc}")

                procesadas += 1
        except KeyboardInterrupt:
            print("\nPasarela detenida por el usuario.")
        finally:
            udp_socket.close()
            if lector_tcp is not None:
                lector_tcp.close()
            if tcp_socket is not None:
                tcp_socket.close()
            if clientMqtt is not None:
                clientMqtt.loop_stop()
                clientMqtt.disconnect()
            if clientOpcua is not None:
                clientOpcua.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Pasarela de integración multiprotocolo (EOII)"
    )
    parser.add_argument(
        "--udp-port", type=int, default=3000, help="Puerto UDP de escucha"
    )
    parser.add_argument(
        "--tcp-port", type=int, default=5000, help="Puerto TCP del servidor de control"
    )
    parser.add_argument(
        "--num-iter", type=int, default=360, help="Tramas a procesar (0 = sin fin)"
    )
    parser.add_argument(
        "--mqtt-port", type=int, default=1883, help="Puerto del bróker MQTT"
    )
    parser.add_argument(
        "--opcua-port", type=int, default=4840, help="Puerto del servidor OPC UA"
    )

    args = parser.parse_args()

    app = DataGatewayBridge(
        udp_port=args.udp_port,
        tcp_port=args.tcp_port,
        num_iter=args.num_iter,
        mqtt_port=args.mqtt_port,
        opcua_port=args.opcua_port,
    )
    app.start_bridge()
