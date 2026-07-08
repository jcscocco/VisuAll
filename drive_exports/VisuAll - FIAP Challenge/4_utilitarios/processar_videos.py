"""
Processa vídeos do grupo e extrai frames para o dataset.

Estrutura esperada:
    videos_grupo/
        A/
            video1.mp4
            video2.mp4
        B/
            video1.mp4
        ...

Os frames extraídos vão para:
    archive/train/<LETRA>/
"""
import os
import cv2
import time

VIDEOS_DIR = "videos_grupo"
DATASET_DIR = "archive/train"
FRAMES_POR_SEGUNDO = 10  # quantos frames extrair por segundo de vídeo


def processar_video(video_path, letra):
    """Extrai frames de um vídeo e salva na pasta da letra."""
    pasta_destino = os.path.join(DATASET_DIR, letra)
    os.makedirs(pasta_destino, exist_ok=True)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"  ❌ Erro ao abrir: {video_path}")
        return 0

    fps_video = cap.get(cv2.CAP_PROP_FPS)
    if fps_video == 0:
        fps_video = 30  # fallback

    intervalo = max(1, int(fps_video / FRAMES_POR_SEGUNDO))

    contador = 0
    frame_idx = 0
    nome_base = os.path.splitext(os.path.basename(video_path))[0]
    timestamp = int(time.time())

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % intervalo == 0:
            nome_arquivo = f"{nome_base}_{timestamp}_{contador:04d}.jpg"
            caminho = os.path.join(pasta_destino, nome_arquivo)
            cv2.imwrite(caminho, frame)
            contador += 1

        frame_idx += 1

    cap.release()
    return contador


def main():
    if not os.path.exists(VIDEOS_DIR):
        print(f"❌ Pasta '{VIDEOS_DIR}' não encontrada.")
        print(f"   Crie a pasta e organize:")
        print(f"   {VIDEOS_DIR}/A/seu_video.mp4")
        return

    letras = sorted(os.listdir(VIDEOS_DIR))
    total_geral = 0

    print(f"🎬 Processando vídeos de '{VIDEOS_DIR}'...\n")

    for letra in letras:
        letra_dir = os.path.join(VIDEOS_DIR, letra)
        if not os.path.isdir(letra_dir):
            continue

        videos = [f for f in os.listdir(letra_dir)
                  if f.lower().endswith(('.mp4', '.mov', '.avi', '.mkv'))]

        if not videos:
            continue

        print(f"📁 Letra '{letra}' ({len(videos)} vídeos)")
        total_letra = 0

        for video_nome in videos:
            video_path = os.path.join(letra_dir, video_nome)
            print(f"  🎞 {video_nome}...", end=" ")
            n_frames = processar_video(video_path, letra)
            print(f"{n_frames} frames extraídos")
            total_letra += n_frames

        print(f"  ✅ Total da letra '{letra}': {total_letra} frames\n")
        total_geral += total_letra

    print(f"=" * 50)
    print(f"🎉 TOTAL: {total_geral} frames adicionados ao dataset")
    print(f"=" * 50)
    print(f"\nAgora rode: python treinar_novo.py")


if __name__ == "__main__":
    main()
