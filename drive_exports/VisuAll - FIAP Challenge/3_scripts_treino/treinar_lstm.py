"""
Treino LSTM para letras DINÂMICAS de Libras (H, J, K, X, Z).

Estrutura esperada:
    videos_lstm/
        H/
            video1.mp4
            video2.mp4
            ...
        J/
            ...

Uso:
    python treinar_lstm.py

Resultado:
    - modelo_lstm.h5 (modelo treinado)
    - letras_lstm.pkl (mapa de classes)
"""
import os
import cv2
import pickle
import numpy as np
import mediapipe as mp
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.callbacks import EarlyStopping
from sklearn.model_selection import train_test_split

# ============================================================================
# CONFIG
# ============================================================================
VIDEOS_DIR      = "videos_lstm"
MODEL_OUT       = "modelo_lstm.h5"
CLASSES_OUT     = "letras_lstm.pkl"

FRAMES_POR_AMOSTRA = 30     # quantos frames em sequência vira 1 amostra
FEATURES_POR_FRAME = 42     # 21 landmarks × 2 (x, y)

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)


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


def extrair_sequencia_de_video(caminho):
    """Extrai exatamente FRAMES_POR_AMOSTRA frames do vídeo (espaçados).
    Retorna array (FRAMES_POR_AMOSTRA, 42) ou None se não achar mão em tudo."""
    cap = cv2.VideoCapture(caminho)
    if not cap.isOpened():
        return None

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames < FRAMES_POR_AMOSTRA:
        cap.release()
        return None

    # Seleciona FRAMES_POR_AMOSTRA frames igualmente espaçados
    indices = np.linspace(0, total_frames - 1, FRAMES_POR_AMOSTRA, dtype=int)

    sequencia = []
    ultimo_valido = None
    frame_idx = 0
    indices_set = set(indices)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx in indices_set:
            img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(img_rgb)

            if results.multi_hand_landmarks:
                pts = [[lm.x, lm.y] for lm in results.multi_hand_landmarks[0].landmark]
                vec = normalize_landmarks(pts)
                ultimo_valido = vec
                sequencia.append(vec)
            elif ultimo_valido is not None:
                # se não detectou mão, reaproveita o último válido
                sequencia.append(ultimo_valido)
            else:
                sequencia.append([0.0] * FEATURES_POR_FRAME)

        frame_idx += 1

    cap.release()

    # Se ficou menor que o esperado (raro), descarta
    if len(sequencia) < FRAMES_POR_AMOSTRA:
        return None

    return np.array(sequencia[:FRAMES_POR_AMOSTRA])


def processar_dataset():
    X = []
    y = []

    letras = sorted(os.listdir(VIDEOS_DIR))
    print(f"\n📂 Processando {len(letras)} letras: {letras}\n")

    for letra in letras:
        letra_dir = os.path.join(VIDEOS_DIR, letra)
        if not os.path.isdir(letra_dir):
            continue

        videos = [f for f in os.listdir(letra_dir)
                  if f.lower().endswith(('.mp4', '.avi', '.mov', '.mkv'))]
        if not videos:
            continue

        print(f"🔤 {letra}: {len(videos)} vídeos")
        ok = 0
        for v in videos:
            caminho = os.path.join(letra_dir, v)
            seq = extrair_sequencia_de_video(caminho)
            if seq is not None:
                X.append(seq)
                y.append(letra)
                ok += 1
        print(f"   ✅ {ok} sequências válidas")

    return np.array(X), np.array(y)


def main():
    if not os.path.exists(VIDEOS_DIR):
        print(f"❌ Pasta '{VIDEOS_DIR}' não encontrada.")
        print(f"   Crie e organize assim:")
        print(f"   {VIDEOS_DIR}/H/video1.mp4, H/video2.mp4, etc.")
        return

    print("🚀 Treino LSTM para letras dinâmicas de Libras\n")

    X, y = processar_dataset()
    if len(X) < 10:
        print(f"❌ Só {len(X)} amostras. Precisa de pelo menos 10.")
        return

    print(f"\n📊 Total: {len(X)} amostras")

    # Converte letras pra números
    classes = sorted(set(y))
    classe_para_idx = {c: i for i, c in enumerate(classes)}
    y_num = np.array([classe_para_idx[c] for c in y])
    y_cat = to_categorical(y_num, num_classes=len(classes))

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_cat, test_size=0.2, random_state=42,
        stratify=y_num if len(classes) >= 2 else None
    )

    # Modelo LSTM
    print(f"\n🧠 Montando LSTM com {len(classes)} classes...")
    model = Sequential([
        LSTM(64, return_sequences=True,
             input_shape=(FRAMES_POR_AMOSTRA, FEATURES_POR_FRAME)),
        Dropout(0.3),
        LSTM(64),
        Dropout(0.3),
        Dense(32, activation='relu'),
        Dense(len(classes), activation='softmax')
    ])
    model.compile(optimizer='adam',
                  loss='categorical_crossentropy',
                  metrics=['accuracy'])
    model.summary()

    # Treino
    print("\n🏋 Treinando...")
    es = EarlyStopping(patience=10, restore_best_weights=True)
    model.fit(X_train, y_train,
              epochs=100,
              batch_size=8,
              validation_split=0.2,
              callbacks=[es],
              verbose=2)

    # Avalia
    loss, acc = model.evaluate(X_test, y_test, verbose=0)
    print(f"\n✅ Acurácia no teste: {acc * 100:.2f}%")

    # Salva
    model.save(MODEL_OUT)
    with open(CLASSES_OUT, 'wb') as f:
        pickle.dump(classes, f)

    print(f"\n💾 Modelo: {MODEL_OUT}")
    print(f"💾 Classes: {CLASSES_OUT}")
    print(f"\nAgora atualize o app_backend.py para carregar os 2 modelos.")


if __name__ == "__main__":
    main()
