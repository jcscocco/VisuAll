"""
Coletor de novas amostras pelo webcam.

Uso:
    python coletar_novo.py

Como funciona:
- Abre a webcam
- Aperte uma letra (A-Z) e ele tira ~100 fotos seguidas DAQUELA letra
- As fotos são salvas em archive/train/<LETRA>/
- Depois roda treinar_novo.py de novo pra atualizar o modelo

Teclas:
    A-Z (exceto H, J, K, X, Z) → captura 100 frames daquela letra
    ESC → sair
"""
import cv2
import os
import time

DATASET_DIR = "archive/train"
LETRAS_VALIDAS = "ABCDEFGILMNOPQRSTUVWY"  # mesmas do dataset original
FRAMES_POR_CAPTURA = 100

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

if not cap.isOpened():
    print("❌ Câmera não detectada")
    exit()

print("📷 Câmera aberta")
print(f"Letras disponíveis: {LETRAS_VALIDAS}")
print("Aperte uma letra para começar a capturar 100 frames")
print("ESC para sair\n")

capturando = False
letra_atual = ""
contador = 0
contador_arquivo = 0

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape

    # Caixa central onde a mão deve ficar
    box_size = 300
    x1 = (w - box_size) // 2
    y1 = (h - box_size) // 2
    x2 = x1 + box_size
    y2 = y1 + box_size

    # Texto e caixa
    if capturando:
        cor = (0, 0, 255)  # vermelho enquanto captura
        texto = f"Capturando {letra_atual}: {contador}/{FRAMES_POR_CAPTURA}"
    else:
        cor = (0, 255, 0)  # verde quando ocioso
        texto = "Aperte uma letra (A-Z) para capturar"

    cv2.rectangle(frame, (x1, y1), (x2, y2), cor, 3)
    cv2.putText(frame, texto, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, cor, 2)

    if letra_atual:
        cv2.putText(frame, letra_atual, (x1 + 20, y1 + 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 3, cor, 6)

    cv2.imshow("Coletor de amostras", frame)

    # Se está capturando, salva o frame da caixa central
    if capturando:
        roi = frame[y1:y2, x1:x2]
        pasta = os.path.join(DATASET_DIR, letra_atual)
        os.makedirs(pasta, exist_ok=True)

        # Nome único pra não sobrescrever
        nome_arquivo = f"custom_{int(time.time())}_{contador}.jpg"
        cv2.imwrite(os.path.join(pasta, nome_arquivo), roi)

        contador += 1
        if contador >= FRAMES_POR_CAPTURA:
            print(f"✅ {FRAMES_POR_CAPTURA} frames de '{letra_atual}' salvos!")
            capturando = False
            contador = 0

    # Tecla
    key = cv2.waitKey(1) & 0xFF

    if key == 27:  # ESC
        break

    # Se apertou uma letra válida e não está capturando
    if not capturando and 65 <= key <= 90:  # A-Z em ASCII
        letra = chr(key)
        if letra in LETRAS_VALIDAS:
            print(f"\n📸 Iniciando captura de '{letra}' em 2 segundos...")
            print("   Posicione a mão dentro da caixa!")
            time.sleep(2)
            letra_atual = letra
            capturando = True
            contador = 0
        else:
            print(f"⚠ Letra '{letra}' não suportada (faltam: H, J, K, X, Z)")

cap.release()
cv2.destroyAllWindows()
print("\nPronto! Agora rode: python treinar_novo.py")
