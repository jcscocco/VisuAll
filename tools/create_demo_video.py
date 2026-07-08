from __future__ import annotations

import textwrap
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
VIDEO_PATH = ROOT / "release_demo_v2" / "VisuAll_V2_Demo" / "VisuAll_V2_Demo_Rapido.mp4"


def font_path() -> str | None:
    for candidate in [
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibri.ttf"),
    ]:
        if candidate.exists():
            return str(candidate)
    return None


FONT_PATH = font_path()


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if FONT_PATH:
        bold_candidate = Path("C:/Windows/Fonts/segoeuib.ttf")
        path = str(bold_candidate) if bold and bold_candidate.exists() else FONT_PATH
        return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def fit_image(img: Image.Image, max_w: int, max_h: int) -> Image.Image:
    img = img.convert("RGB")
    img.thumbnail((max_w, max_h), Image.LANCZOS)
    return img


def draw_wrapped(draw: ImageDraw.ImageDraw, text: str, box, font, fill, align="center"):
    x, y, w, line_h = box
    max_chars = max(16, int(w / max(font.size * 0.52, 1)))
    lines = []
    for paragraph_text in text.split("\n"):
        lines.extend(textwrap.wrap(paragraph_text, width=max_chars) or [""])
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        tx = x + (w - (bbox[2] - bbox[0])) / 2 if align == "center" else x
        draw.text((tx, y), line, font=font, fill=fill)
        y += line_h
    return y


def main():
    VIDEO_PATH.parent.mkdir(parents=True, exist_ok=True)
    slides = [
        ("VisuAll V2", "Prototipo Android de traducao Libras para texto, com resposta por voz e texto.", "app/src/main/res/mipmap-xxxhdpi/ic_launcher.png"),
        ("Camera inicial", "Foto, video, galeria, zoom vertical, flash, inverter camera e entrada no modo Libras.", "visuall_camera_resume_final.png"),
        ("Modo Libras", "Reconhecimento de letras pela camera, frase em tempo real e controles no tema preto/dourado.", "visuall_current_check_2.png"),
        ("Responder", "A pessoa pode digitar ou falar uma resposta, editar e reproduzir em voz alta.", "visuall_bubbles_vibration.png"),
        ("Calibracao", "Coleta exemplos reais do celular para melhorar a IA letra por letra.", "visuall_v2_calibration.png"),
        ("Treino", "Exporta dados e mostra progresso das letras fortes e fracas.", "visuall_training_dashboard_check.png"),
        ("Modo Corpo", "Base experimental para sinais corporais; precisa de mais videos reais para evoluir.", "visuall_body_ready.png"),
        ("Demo sugerida", "Mostre A/L primeiro, depois J/Z, responder, historico e calibracao. X e corpo sao pontos de evolucao.", "app/src/main/res/mipmap-xxxhdpi/ic_launcher.png"),
    ]

    width, height = 1080, 1920
    fps = 30
    seconds_per_slide = 4
    writer = cv2.VideoWriter(str(VIDEO_PATH), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    if not writer.isOpened():
        raise SystemExit("Nao consegui abrir o gravador de video MP4.")

    title_font = load_font(64, bold=True)
    body_font = load_font(36)
    small_font = load_font(28)
    gold = (230, 168, 23)
    white = (245, 245, 245)
    dim = (150, 150, 150)

    for title, body, image_rel in slides:
        frame = Image.new("RGB", (width, height), (0, 0, 0))
        draw = ImageDraw.Draw(frame)
        draw.rounded_rectangle((42, 42, width - 42, height - 42), radius=42, outline=gold, width=5)
        draw.text((80, 82), "VisuAll V2", font=small_font, fill=dim)
        draw.text((80, 146), title, font=title_font, fill=gold)
        draw_wrapped(draw, body, (80, 250, width - 160, 48), body_font, white, align="left")

        image_path = ROOT / image_rel
        if image_path.exists():
            img = fit_image(Image.open(image_path), width - 180, 1120)
            x = (width - img.width) // 2
            y = 520 if img.height < 900 else 450
            draw.rounded_rectangle((x - 16, y - 16, x + img.width + 16, y + img.height + 16), radius=30, fill=(18, 18, 18), outline=(80, 60, 18), width=3)
            frame.paste(img, (x, y))

        draw.text((80, height - 145), "APK + PDF prontos para demonstracao da equipe.", font=small_font, fill=dim)
        bgr = cv2.cvtColor(np.array(frame), cv2.COLOR_RGB2BGR)
        for _ in range(fps * seconds_per_slide):
            writer.write(bgr)

    writer.release()
    print(VIDEO_PATH)


if __name__ == "__main__":
    main()
