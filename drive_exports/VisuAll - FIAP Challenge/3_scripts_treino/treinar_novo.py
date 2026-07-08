"""
Script de treino do modelo de Libras usando o dataset de imagens.

Uso:
    python treinar_novo.py

O que faz:
1. Lê todas as imagens de archive/train/<LETRA>/
2. Extrai landmarks das mãos com MediaPipe
3. Normaliza os pontos
4. Treina um Random Forest
5. Avalia com archive/test/
6. Salva em modelo_novo.pkl
"""

import os
import cv2
import pickle
import numpy as np
import mediapipe as mp
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report

# ============================================================================
# CONFIGURAÇÃO
# ============================================================================
DATASET_DIR = "archive"
TRAIN_DIR = os.path.join(DATASET_DIR, "train")
TEST_DIR = os.path.join(DATASET_DIR, "test")
MODEL_OUT = "modelo_novo.pkl"

# ============================================================================
# MEDIAPIPE
# ============================================================================
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=True,        # modo imagem estática (não vídeo)
    max_num_hands=1,
    min_detection_confidence=0.5
)


def normalize_landmarks(hand):
    """Mesmo normalize do utils.py do repositório original."""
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


def extract_landmarks(image_path):
    """Lê uma imagem e devolve os landmarks normalizados (42 valores)."""
    img = cv2.imread(image_path)
    if img is None:
        return None

    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)

    if not results.multi_hand_landmarks:
        return None

    hand_lms = results.multi_hand_landmarks[0]
    pontos = [[lm.x, lm.y] for lm in hand_lms.landmark]
    return normalize_landmarks(pontos)


# ============================================================================
# PROCESSA UMA PASTA INTEIRA
# ============================================================================
def processar_pasta(pasta_dir, nome):
    X = []
    y = []

    letras = sorted(os.listdir(pasta_dir))
    print(f"\n📂 Processando pasta '{nome}' — {len(letras)} letras")

    total_ok = 0
    total_fail = 0

    for letra in letras:
        letra_dir = os.path.join(pasta_dir, letra)
        if not os.path.isdir(letra_dir):
            continue

        imagens = os.listdir(letra_dir)
        ok = 0
        fail = 0

        for i, img_name in enumerate(imagens):
            img_path = os.path.join(letra_dir, img_name)
            landmarks = extract_landmarks(img_path)

            if landmarks is not None:
                X.append(landmarks)
                y.append(letra)
                ok += 1
            else:
                fail += 1

            # Progresso a cada 100 imagens
            if (i + 1) % 200 == 0:
                print(f"  {letra}: {i+1}/{len(imagens)}")

        total_ok += ok
        total_fail += fail
        print(f"  ✅ {letra}: {ok} processadas, {fail} falharam")

    print(f"\n📊 Total '{nome}': {total_ok} ok, {total_fail} sem mão detectada")
    return np.array(X), np.array(y)


# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    print("🚀 Iniciando treino com dataset de imagens...")
    print(f"📁 Dataset: {DATASET_DIR}")

    # 1) Processa TRAIN
    X_train, y_train = processar_pasta(TRAIN_DIR, "train")

    # 2) Processa TEST
    X_test, y_test = processar_pasta(TEST_DIR, "test")

    if len(X_train) == 0:
        print("❌ Nenhuma imagem processada. Verifique a pasta archive/train")
        exit()

    print(f"\n🧠 Treinando Random Forest com {len(X_train)} amostras...")
    modelo = RandomForestClassifier(
        n_estimators=300,       # mais árvores = mais preciso
        max_depth=None,
        min_samples_split=2,
        n_jobs=-1,              # usa todos os núcleos do CPU
        random_state=42,
        verbose=1
    )
    modelo.fit(X_train, y_train)

    # 3) Avalia
    print("\n🧪 Avaliando modelo no conjunto de teste...")
    y_pred = modelo.predict(X_test)
    acc = accuracy_score(y_test, y_pred)

    print(f"\n✅ Acurácia no test: {acc * 100:.2f}%")
    print("\n📈 Relatório por letra:")
    print(classification_report(y_test, y_pred))

    # 4) Salva
    with open(MODEL_OUT, "wb") as f:
        pickle.dump(modelo, f)

    print(f"\n💾 Modelo salvo em: {MODEL_OUT}")
    print("Agora atualiza o app_backend.py pra usar esse novo modelo.")
