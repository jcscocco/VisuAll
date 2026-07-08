import cv2
import mediapipe as mp
import json
import asyncio
import websockets
import base64
import time
import pickle
import os
from threading import Thread

# ============================================================================
# MODELO
# ============================================================================
MODEL_PATH = "modelo_novo.pkl"

try:
    with open(MODEL_PATH, "rb") as f:
        modelo = pickle.load(f)
    print(f"✅ Modelo carregado: {MODEL_PATH}")
except FileNotFoundError:
    modelo = None
    print(f"❌ Modelo não encontrado: {MODEL_PATH}")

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


def normalize_landmarks(hand):
    if not hand or len(hand) == 0:
        return None
    base_x, base_y = hand[0]
    normalized = []
    for x, y in hand:
        normalized.append(x - base_x)
        normalized.append(y - base_y)
    max_value = max(abs(v) for v in normalized) if normalized else 1.0
    if max_value == 0:
        max_value = 1.0
    return [v / max_value for v in normalized]


def detectar_mao_aberta(hand_lms):
    """
    MUITO RESTRITIVO: dedos precisam estar RETOS (esticados), não curvados.
    Evita confundir com letras C, B e outras que têm dedos estendidos mas curvos.
    """
    lms = hand_lms.landmark

    # Polegar bem afastado
    dist_polegar = math.sqrt(
        (lms[4].x - lms[5].x) ** 2 + (lms[4].y - lms[5].y) ** 2
    )
    dist_ponta_pulso = math.sqrt(
        (lms[4].x - lms[0].x) ** 2 + (lms[4].y - lms[0].y) ** 2
    )
    dist_base_pulso = math.sqrt(
        (lms[2].x - lms[0].x) ** 2 + (lms[2].y - lms[0].y) ** 2
    )
    polegar_ok = dist_polegar > 0.12 and dist_ponta_pulso > dist_base_pulso * 1.1

    def dedo_reto(ponta, meio, base, raiz):
        """Verifica se o dedo está RETO (não curvado) E estendido."""
        # 1. Ponta acima da base (estendido)
        estendido = lms[ponta].y < lms[base].y - 0.04
        # 2. Ponta, meio, base em linha reta (não curvado)
        # Distância da ponta até a raiz do dedo tem que ser ~ soma dos segmentos
        d_ponta_base = math.sqrt(
            (lms[ponta].x - lms[base].x)**2 + (lms[ponta].y - lms[base].y)**2
        )
        d_ponta_raiz = math.sqrt(
            (lms[ponta].x - lms[raiz].x)**2 + (lms[ponta].y - lms[raiz].y)**2
        )
        # Ponta bem distante da raiz = dedo reto
        reto = d_ponta_raiz > d_ponta_base * 1.3
        return estendido and reto

    indicador = dedo_reto(8, 7, 6, 5)
    medio     = dedo_reto(12, 11, 10, 9)
    anelar    = dedo_reto(16, 15, 14, 13)
    mindinho  = dedo_reto(20, 19, 18, 17)

    return polegar_ok and indicador and medio and anelar and mindinho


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
}

ultima_predicao = ""
contador_estabilidade = 0
ultima_letra_adicionada = ""
ultimo_tempo_adicao = 0
contador_mao_aberta = 0
tempo_ultimo_limpar = 0

# 5 segundos a ~20fps = 100 frames
FRAMES_PRA_LIMPAR = 100

# Confiança mínima pra aceitar letra: 70%
CONFIANCA_MINIMA = 0.70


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
            camera_data["status"] = "❌ Erro ao capturar frame"
            break

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        camera_data["frame_width"] = w
        camera_data["frame_height"] = h

        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands_detector.process(img_rgb)

        letra_atual = "-"
        confianca = 0.0
        camera_data["hands_detected"] = 0

        if results.multi_hand_landmarks:
            camera_data["hands_detected"] = 1
            hand_lms = results.multi_hand_landmarks[0]
            mp_drawing.draw_landmarks(frame, hand_lms, mp_hands.HAND_CONNECTIONS)

            mao_aberta = detectar_mao_aberta(hand_lms)

            # GESTO DE LIMPAR (só com TODOS os 5 dedos)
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
                    print("✋ Frase limpa por gesto!")
            else:
                contador_mao_aberta = 0
                camera_data["gesto_limpar_progress"] = 0.0

            # PREDIÇÃO DE LETRA (só se não for mão aberta)
            if modelo is not None and not mao_aberta:
                pontos = [[lm.x, lm.y] for lm in hand_lms.landmark]
                dados = normalize_landmarks(pontos)

                if dados:
                    letra_atual = str(modelo.predict([dados])[0])
                    try:
                        probs = modelo.predict_proba([dados])[0]
                        confianca = float(max(probs))
                    except:
                        confianca = 1.0

                    # Confiança mínima 70%
                    if confianca < CONFIANCA_MINIMA:
                        letra_atual = "-"

                    # Estabilidade — reduzida pra ser mais ágil
                    if letra_atual != "-" and letra_atual == ultima_predicao:
                        contador_estabilidade += 1
                    else:
                        contador_estabilidade = 0

                    ultima_predicao = letra_atual

                    tempo_agora = time.time()
                    # Reduzi pra 6 frames de estabilidade + 0.6s entre letras
                    if (contador_estabilidade >= 6 and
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

        camera_data["letra_atual"] = letra_atual
        camera_data["confianca"] = round(confianca, 2)

        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
        camera_data["frame"] = base64.b64encode(buffer).decode('utf-8')
        camera_data["timestamp"] = time.time()

    cap.release()


# ============================================================================
# WEBSOCKET
# ============================================================================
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
    print("🚀 Servidor WebSocket na porta 8000...")
    async with websockets.serve(send_data, "localhost", 8000):
        print("✅ Rodando! Abra o app_frontend.html no navegador")
        print("🤟 Libras: 21 letras | ✋ Mão totalmente aberta por 5s = limpar")
        await asyncio.Future()


if __name__ == "__main__":
    camera_thread = Thread(target=capture_camera, daemon=True)
    camera_thread.start()
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n❌ Servidor encerrado")
