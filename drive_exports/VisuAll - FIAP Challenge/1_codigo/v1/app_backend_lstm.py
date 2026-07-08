"""
Backend VisuAll com DOIS modelos:
- modelo_novo.pkl  → Random Forest (letras estáticas: A, B, C, D, ...)
- modelo_lstm.h5   → LSTM (letras com movimento: H, J, K, X, Z)

Como funciona:
- Mantém um buffer dos últimos 30 frames
- Se a mão está PARADA → usa Random Forest
- Se a mão está se MEXENDO → usa LSTM sobre o buffer
"""
import cv2
import mediapipe as mp
import json
import asyncio
import websockets
import base64
import time
import pickle
import os
import math
from collections import deque
from threading import Thread
import numpy as np

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

# ============================================================================
# CARREGA MODELOS
# ============================================================================
MODEL_RF_PATH   = "modelo_novo.pkl"
MODEL_LSTM_PATH = "modelo_lstm.h5"
CLASSES_LSTM_PATH = "letras_lstm.pkl"

# Random Forest (estático)
try:
    with open(MODEL_RF_PATH, "rb") as f:
        modelo_rf = pickle.load(f)
    print(f"✅ Modelo estático: {MODEL_RF_PATH}")
except FileNotFoundError:
    modelo_rf = None
    print(f"⚠ Modelo estático não encontrado")

# LSTM (dinâmico)
modelo_lstm = None
classes_lstm = []
try:
    from tensorflow.keras.models import load_model
    modelo_lstm = load_model(MODEL_LSTM_PATH, compile=False)
    with open(CLASSES_LSTM_PATH, "rb") as f:
        classes_lstm = pickle.load(f)
    print(f"✅ Modelo dinâmico: {MODEL_LSTM_PATH} ({len(classes_lstm)} letras)")
except Exception as e:
    print(f"⚠ Modelo LSTM não disponível ({e})")

# ============================================================================
# MEDIAPIPE
# ============================================================================
mp_hands = mp.solutions.hands
hands_detector = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    model_complexity=1,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.5
)
mp_drawing = mp.solutions.drawing_utils

FRAMES_LSTM = 30


def normalize_landmarks(hand):
    if not hand:
        return None
    base_x, base_y = hand[0]
    normalized = []
    for x, y in hand:
        normalized.append(x - base_x)
        normalized.append(y - base_y)
    max_v = max(abs(v) for v in normalized) or 1.0
    return [v / max_v for v in normalized]


def detectar_mao_aberta(hand_lms):
    lms = hand_lms.landmark
    dist_polegar = math.sqrt((lms[4].x - lms[5].x)**2 + (lms[4].y - lms[5].y)**2)
    dist_ponta_pulso = math.sqrt((lms[4].x - lms[0].x)**2 + (lms[4].y - lms[0].y)**2)
    dist_base_pulso  = math.sqrt((lms[2].x - lms[0].x)**2 + (lms[2].y - lms[0].y)**2)
    polegar_ok = dist_polegar > 0.08 and dist_ponta_pulso > dist_base_pulso
    indicador = lms[8].y  < lms[5].y
    medio     = lms[12].y < lms[9].y
    anelar    = lms[16].y < lms[13].y
    mindinho  = lms[20].y < lms[17].y
    return polegar_ok and indicador and medio and anelar and mindinho


def calcular_movimento(buffer):
    """Mede quanto a mão está se mexendo comparando últimos frames."""
    if len(buffer) < 5:
        return 0.0
    # compara o centro da mão nos últimos 5 frames
    recentes = list(buffer)[-5:]
    dx = np.std([f[0] for f in recentes])  # variação do pulso (primeiro ponto)
    dy = np.std([f[1] for f in recentes])
    return dx + dy


# ============================================================================
# ESTADO
# ============================================================================
camera_data = {
    "status": "Inicializando câmera...",
    "hands_detected": 0,
    "frame_width": 0,
    "frame_height": 0,
    "frame": "",
    "timestamp": 0,
    "letra_atual": "-",
    "frase": "",
    "confianca": 0.0,
    "historico": [],
    "gesto_limpar_progress": 0.0,
    "modo_deteccao": "estatico",  # "estatico" ou "dinamico"
}

ultima_predicao = ""
contador_estabilidade = 0
ultima_letra_adicionada = ""
ultimo_tempo_adicao = 0
contador_mao_aberta = 0
tempo_ultimo_limpar = 0

FRAMES_PRA_LIMPAR = 100
CONFIANCA_MINIMA = 0.70
LIMIAR_MOVIMENTO = 0.015  # ajuste se necessário

# Buffer circular de landmarks pros últimos 30 frames
buffer_landmarks = deque(maxlen=FRAMES_LSTM)


def capture_camera():
    global camera_data
    global ultima_predicao, contador_estabilidade
    global ultima_letra_adicionada, ultimo_tempo_adicao
    global contador_mao_aberta, tempo_ultimo_limpar

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        camera_data["status"] = "❌ Câmera não detectada!"
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    camera_data["status"] = "✅ Câmera aberta"

    while True:
        success, frame = cap.read()
        if not success:
            camera_data["status"] = "❌ Erro"
            break

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        camera_data["frame_width"] = w
        camera_data["frame_height"] = h

        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands_detector.process(img_rgb)

        letra_atual = "-"
        confianca = 0.0
        modo = "estatico"
        camera_data["hands_detected"] = 0

        if results.multi_hand_landmarks:
            camera_data["hands_detected"] = 1
            hand_lms = results.multi_hand_landmarks[0]
            mp_drawing.draw_landmarks(frame, hand_lms, mp_hands.HAND_CONNECTIONS)

            mao_aberta = detectar_mao_aberta(hand_lms)

            # Gesto de limpar
            if mao_aberta:
                contador_mao_aberta += 1
                camera_data["gesto_limpar_progress"] = min(1.0, contador_mao_aberta / FRAMES_PRA_LIMPAR)
                tempo_agora = time.time()
                if (contador_mao_aberta >= FRAMES_PRA_LIMPAR and
                    (tempo_agora - tempo_ultimo_limpar) > 2.0):
                    if camera_data["frase"].strip():
                        camera_data["historico"].insert(0, camera_data["frase"])
                        camera_data["historico"] = camera_data["historico"][:15]
                    camera_data["frase"] = ""
                    ultima_letra_adicionada = ""
                    contador_mao_aberta = 0
                    tempo_ultimo_limpar = tempo_agora
                    camera_data["gesto_limpar_progress"] = 0.0
                    print("✋ Frase limpa!")
            else:
                contador_mao_aberta = 0
                camera_data["gesto_limpar_progress"] = 0.0

            if not mao_aberta:
                pontos = [[lm.x, lm.y] for lm in hand_lms.landmark]
                dados = normalize_landmarks(pontos)

                if dados:
                    buffer_landmarks.append(dados)

                    # Decide: estático ou dinâmico?
                    movimento = calcular_movimento(buffer_landmarks) if len(buffer_landmarks) >= 5 else 0

                    if (movimento > LIMIAR_MOVIMENTO and
                        modelo_lstm is not None and
                        len(buffer_landmarks) == FRAMES_LSTM):
                        # LSTM (dinâmico)
                        modo = "dinamico"
                        entrada = np.expand_dims(np.array(buffer_landmarks), axis=0)
                        pred = modelo_lstm.predict(entrada, verbose=0)[0]
                        idx = int(np.argmax(pred))
                        confianca = float(pred[idx])
                        letra_atual = classes_lstm[idx] if confianca >= CONFIANCA_MINIMA else "-"

                    elif modelo_rf is not None:
                        # Random Forest (estático)
                        modo = "estatico"
                        letra_atual = str(modelo_rf.predict([dados])[0])
                        try:
                            probs = modelo_rf.predict_proba([dados])[0]
                            confianca = float(max(probs))
                        except:
                            confianca = 1.0
                        if confianca < CONFIANCA_MINIMA:
                            letra_atual = "-"

                    # Estabilidade + inserção na frase
                    if letra_atual != "-" and letra_atual == ultima_predicao:
                        contador_estabilidade += 1
                    else:
                        contador_estabilidade = 0
                    ultima_predicao = letra_atual

                    tempo_agora = time.time()
                    # Dinâmico precisa de menos estabilidade (LSTM já olha sequência)
                    estab_min = 3 if modo == "dinamico" else 6
                    if (contador_estabilidade >= estab_min and
                        letra_atual != "-" and
                        letra_atual != ultima_letra_adicionada and
                        (tempo_agora - ultimo_tempo_adicao) > 0.6):
                        camera_data["frase"] += letra_atual
                        ultima_letra_adicionada = letra_atual
                        ultimo_tempo_adicao = tempo_agora
                        contador_estabilidade = 0
        else:
            ultima_predicao = ""
            contador_estabilidade = 0
            contador_mao_aberta = 0
            camera_data["gesto_limpar_progress"] = 0.0
            buffer_landmarks.clear()

        camera_data["letra_atual"] = letra_atual
        camera_data["confianca"] = round(confianca, 2)
        camera_data["modo_deteccao"] = modo

        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
        camera_data["frame"] = base64.b64encode(buffer).decode('utf-8')
        camera_data["timestamp"] = time.time()

    cap.release()


async def send_data(websocket):
    print("Cliente conectado!")
    try:
        async def receive():
            global ultima_letra_adicionada, contador_estabilidade
            async for message in websocket:
                try:
                    cmd = json.loads(message)
                    action = cmd.get("action")
                    if action == "limpar":
                        if camera_data["frase"].strip():
                            camera_data["historico"].insert(0, camera_data["frase"])
                            camera_data["historico"] = camera_data["historico"][:15]
                        camera_data["frase"] = ""
                        ultima_letra_adicionada = ""
                        contador_estabilidade = 0
                    elif action == "espaco":
                        camera_data["frase"] += " "
                        ultima_letra_adicionada = ""
                    elif action == "apagar":
                        camera_data["frase"] = camera_data["frase"][:-1]
                        ultima_letra_adicionada = ""
                    elif action == "limpar_historico":
                        camera_data["historico"] = []
                    elif action == "remover_item":
                        idx = cmd.get("index", -1)
                        if 0 <= idx < len(camera_data["historico"]):
                            camera_data["historico"].pop(idx)
                except:
                    pass

        async def send():
            while True:
                await websocket.send(json.dumps(camera_data))
                await asyncio.sleep(0.05)

        await asyncio.gather(receive(), send())
    except websockets.exceptions.ConnectionClosed:
        print("Cliente desconectado")


async def main():
    print("🚀 Servidor na porta 8000...")
    async with websockets.serve(send_data, "localhost", 8000):
        print("✅ Rodando! Estático + Dinâmico ativos")
        await asyncio.Future()


if __name__ == "__main__":
    camera_thread = Thread(target=capture_camera, daemon=True)
    camera_thread.start()
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n❌ Encerrado")
