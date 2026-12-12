import argparse
import json
import random
import time

from paho.mqtt.client import Client

THE_BROKER = "127.0.0.1"
TOPIC_BASE = "planta1/celda1/robots"
n_mensajes = 0
n_alarmas = 0

def on_connect(client, userdata, flags, rc):
    print("Conexión con éxito")

def on_message(client, userdata, message):
    received_msg = message.payload.decode()
    received_msg = json.loads(received_msg)
    campos = [
        "topic", 
        "robot_id", 
        "seq", 
        "battery", 
        "temp_motor", 
        "status", 
        "server_status"
    ]

    global n_mensajes
    global n_alarmas
    
    for idx in range(len(campos)):
        valor = message.topic if campos[idx] == 'topic' else received_msg[campos[idx]]
        print(f"Campo: {campos[idx]}, Mensaje: {valor}")
        n_mensajes += 1
    
    alarm = False    
    campo_alarm = ""
    
    if received_msg["server_status"] == "ALARM_HIGH_TEMP":
        alarm = True
        campo_alarm = "temp_motor"
        
    if received_msg["server_status"] == "ALARM_LOW_BATTERY":
        alarm = True
        campo_alarm = "battery"

    if alarm:
        n_alarmas += 1
        print(
            f"[ALARMA] {received_msg['robot_id']} seq={received_msg['seq']}"
            f"{received_msg['server_status']}, {campo_alarm}={received_msg[campo_alarm]}"
        )
    
def run_mqtt_demo(port: int, mode: str, topic_base: str, num_iter: int) -> None:

    client = Client(client_id="susc_mqtt_pubsub")

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(THE_BROKER, port)
    client.loop_start()
    
    if mode in ("both", "sub"):
        client.subscribe(topic_base + "/+")
    
    if mode in ("both", "pub"):
        
        telemetria_prueba = {
            "robot_id": "ROBOT_AGV_01",
            "seq": random.randint(0, 100),
            "battery": random.uniform(0.0, 100.0),
            "temp_motor": random.uniform(40.0, 50.0),
            "status": "IDLE",
            "server_status": "ALARM_HIGH_TEMP"
        }
        for _ in range(num_iter):
            client.publish(
                topic_base + "/telemetria",
                json.dumps(telemetria_prueba),
            )
            time.sleep(1)
        
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        client.loop_stop()
        client.disconnect()
        print(f"Nº mensajes recibidos: {n_mensajes}")
        print(f"Nº alarmas recibidas: {n_alarmas}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="app_mqtt_pubsub")
    
    parser.add_argument(
        "--port", 
        type=int, 
        default=1883, 
        help="Puerto de conexión"
    )
    parser.add_argument(
        "--mode", 
        type=str, 
        choices=["sub", "pub", "both"],
        default="both", 
        help="Modo"
    )
    parser.add_argument(
        "--topic-base",
        type=str,
        default=TOPIC_BASE,
        help="Tópico base",
    )
    parser.add_argument(
        "--num-iter", 
        type=int, 
        default=360, 
        help="Num iteraciones"
    )

    args = parser.parse_args()
    run_mqtt_demo(args.port, args.mode, args.topic_base, args.num_iter)
