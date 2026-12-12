import argparse
import random
import time

from asyncua.sync import Client

NAMESPACE_URI = "urn:freeopcua:python:server"
PERIODO_SEC = 0.5


def run_opcua_client(port=4840, num_iter=360) -> list:
    client = Client(f"opc.tcp://localhost:{port}/freeopcua/server/")
    estados = []

    client.connect()
    try:
        namespace_idx = client.get_namespace_index(NAMESPACE_URI)
        objects = client.nodes.objects
        robot = objects.get_child([f"{namespace_idx}:Robot1"])
        temperatura = objects.get_child(
            [f"{namespace_idx}:PlantaIndustrial", f"{namespace_idx}:Temperatura"]
        )
        variables_robot = {
            nombre: robot.get_child([f"{namespace_idx}:{nombre}"])
            for nombre in ("R1Pos_x", "R1Pos_y", "Bateria", "TempMotor", "Estado")
        }
        
        estado_anterior = None
        for _ in range(num_iter):
            temperatura.write_value(random.uniform(15.0, 30.0))
            valores = {
                nombre: var.read_value() for nombre, var in variables_robot.items()
            }
            estado = valores["Estado"]
            estados.append(estado)

            marca_alarma = " [ALARMA]" if str(estado).startswith("ALARM_") else ""
            if estado_anterior is not None and estado != estado_anterior:
                print(
                    f"Cambio de estado en Robot1: {estado_anterior} -> {estado}{marca_alarma}"
                )
                
            estado_anterior = estado
            time.sleep(PERIODO_SEC)
    finally:
        client.disconnect()

    return estados


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Cliente OPC UA de Robot1"
    )
    parser.add_argument(
        "--port", 
        type=int, 
        default=4840, 
        help="Puerto OPC UA"
    )
    parser.add_argument(
        "--num-iter", 
        type=int, 
        default=360, 
        help="Número de ciclos de lectura"
    )
    
    args = parser.parse_args()
    
    estados = run_opcua_client(port=args.port, num_iter=args.num_iter)
    print(f"Estados: {estados}")
