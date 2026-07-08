from __future__ import annotations

import shutil
import textwrap
import zipfile
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    Image as PdfImage,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
APK_SOURCE = ROOT / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
OUT_DIR = ROOT / "release_demo_v2"
PDF_DIR = ROOT / "output" / "pdf"
PACKAGE_DIR = OUT_DIR / "VisuAll_V2_Demo"
APK_NAME = "VisuAll_V2_Demo.apk"
PDF_NAME = "VisuAll_V2_Guia_Demo.pdf"
VIDEO_NAME = "VisuAll_V2_Demo_Rapido.mp4"
ZIP_NAME = "VisuAll_V2_Demo_Pacote.zip"

GOLD = colors.HexColor("#E6A817")
DARK_GOLD = colors.HexColor("#A66F05")
BLACK = colors.HexColor("#050505")
SOFT_BLACK = colors.HexColor("#111111")
MID = colors.HexColor("#343434")
LIGHT = colors.HexColor("#F5F5F5")
DIM = colors.HexColor("#9A9A9A")


def font_path() -> str | None:
    candidates = [
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibri.ttf"),
    ]
    for candidate in candidates:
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


def paragraph(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text.replace("\n", "<br/>"), style)


def feature_table(styles):
    header_style = ParagraphStyle(
        "TableHeader",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=9.5,
        textColor=BLACK,
        alignment=TA_LEFT,
    )
    cell_style = ParagraphStyle(
        "TableCell",
        fontName="Helvetica",
        fontSize=7.7,
        leading=9.4,
        textColor=LIGHT,
        alignment=TA_LEFT,
    )
    rows_raw = [
        ["Funcao", "O que mostrar", "Valor para a demo"],
        ["Camera inicial", "Foto, video, galeria, inverter camera, flash e zoom vertical.", "Mostra que o app tambem funciona como camera utilitaria."],
        ["Botao Libras", "Entra no modo de traducao com visual preto/dourado.", "Abre a experiencia principal da VisuAll."],
        ["Alfabeto", "Reconhece letras estaticas e dinamicas pela camera.", "Transforma Libras em texto na tela."],
        ["Corpo", "Modo experimental para sinais corporais.", "Base para evoluir para palavras/frases completas."],
        ["Responder", "Permite digitar ou falar uma resposta e reproduzir em voz alta.", "Cria comunicacao nos dois sentidos."],
        ["Historico", "Guarda, copia, compartilha e limpa conversa.", "Ajuda em atendimento, estudo e apresentacao."],
        ["Calibrar", "Coleta amostras da mao do usuario e exporta dados de treino.", "Permite melhorar a IA com dados reais do celular."],
        ["Repeticao inteligente", "Evita repetir letras iguais sem necessidade.", "Reduz erro como escrever 'jovvi' sem querer."],
    ]
    rows = []
    for row_index, row in enumerate(rows_raw):
        style = header_style if row_index == 0 else cell_style
        rows.append([paragraph(cell, style) for cell in row])
    table = Table(rows, colWidths=[3.1 * cm, 7.1 * cm, 6.4 * cm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GOLD),
        ("TEXTCOLOR", (0, 0), (-1, 0), BLACK),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, 1), (-1, -1), LIGHT),
        ("BACKGROUND", (0, 1), (-1, -1), SOFT_BLACK),
        ("GRID", (0, 0), (-1, -1), 0.3, MID),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def screenshot_flowable(path: Path, caption: str, max_width: float, max_height: float):
    if not path.exists():
        return []
    img = Image.open(path)
    width, height = img.size
    scale = min(max_width / width, max_height / height)
    pdf_img = PdfImage(str(path), width=width * scale, height=height * scale)
    caption_style = ParagraphStyle(
        "Caption",
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        alignment=TA_CENTER,
        textColor=DIM,
        spaceAfter=4,
    )
    return [pdf_img, Spacer(1, 2 * mm), paragraph(caption, caption_style)]


def create_pdf(pdf_path: Path):
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=1.4 * cm,
        leftMargin=1.4 * cm,
        topMargin=1.2 * cm,
        bottomMargin=1.2 * cm,
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        "TitleGold",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=27,
        leading=31,
        alignment=TA_CENTER,
        textColor=GOLD,
        spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        "Sub",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=11,
        leading=15,
        alignment=TA_CENTER,
        textColor=LIGHT,
        spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        "H1",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=21,
        textColor=GOLD,
        spaceBefore=8,
        spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        "H2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=GOLD,
        spaceBefore=6,
        spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        "BodyWhite",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.8,
        leading=13,
        textColor=LIGHT,
        spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        "Small",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=10,
        textColor=DIM,
        spaceAfter=4,
    ))

    def bullet(items):
        return ListFlowable(
            [ListItem(paragraph(item, styles["BodyWhite"]), leftIndent=8) for item in items],
            bulletType="bullet",
            start="circle",
            bulletColor=GOLD,
            leftIndent=14,
        )

    story = []
    logo = ROOT / "app" / "src" / "main" / "res" / "mipmap-xxxhdpi" / "ic_launcher.png"
    if logo.exists():
        story.append(PdfImage(str(logo), width=28 * mm, height=28 * mm))
        story[-1].hAlign = "CENTER"
        story.append(Spacer(1, 4 * mm))

    story.append(paragraph("VisuAll V2", styles["TitleGold"]))
    story.append(paragraph("Guia rapido para demonstracao do prototipo Android", styles["Sub"]))
    story.append(paragraph(
        f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')} - APK de demo: {APK_NAME}",
        styles["Small"],
    ))
    story.append(Spacer(1, 6 * mm))
    story.append(paragraph("Resumo do projeto", styles["H1"]))
    story.append(paragraph(
        "A VisuAll e um app Android que usa a camera do celular para reconhecer sinais de Libras e transformar em texto. "
        "A versao V2 tambem possui uma area de resposta, historico de conversa, calibracao de letras, exportacao de dados de treino e modo corporal experimental.",
        styles["BodyWhite"],
    ))
    story.append(bullet([
        "Tema visual atual: preto e dourado, inspirado no prototipo enviado.",
        "Reconhecimento atual: alfabeto de Libras com letras estaticas e letras dinamicas como H, J, K, X e Z.",
        "Resposta para pessoa ouvinte: texto digitado ou voz reconhecida, com reproducao em voz alta.",
        "Treino local: o app consegue coletar amostras reais do celular para melhorar a IA depois.",
    ]))
    story.append(Spacer(1, 5 * mm))
    story.append(feature_table(styles))
    story.append(PageBreak())

    story.append(paragraph("Como demonstrar", styles["H1"]))
    story.append(paragraph(
        "A melhor apresentacao e mostrar primeiro o fluxo normal, depois o fluxo de Libras, e por ultimo explicar o treino da IA. "
        "Para reuniao, use o video curto como abertura e o app instalado no celular para perguntas ao vivo.",
        styles["BodyWhite"],
    ))
    steps = [
        "1. Abra o app e mostre a camera inicial com o visual preto/dourado.",
        "2. Mostre o zoom vertical no lado direito, alternancia foto/video, galeria e inverter camera.",
        "3. Toque no botao de Libras para entrar na traducao.",
        "4. Faca letras faceis primeiro, como A e L, para mostrar resposta rapida.",
        "5. Teste uma letra dinamica, como J ou Z, explicando que movimento depende de angulo e iluminacao.",
        "6. Toque em Responder, digite ou fale uma frase, aperte OK/Falar e mostre a voz alta.",
        "7. Abra Historico e mostre copiar, compartilhar e limpar conversa.",
        "8. Abra Calibrar e explique que isso coleta exemplos reais para deixar a IA melhor no aparelho.",
        "9. Mostre Corpo como modulo experimental: base pronta, mas precisa de mais videos reais para ficar robusto.",
    ]
    story.append(bullet(steps))

    story.append(paragraph("Instalacao para os amigos", styles["H1"]))
    story.append(bullet([
        "Enviar o arquivo VisuAll_V2_Demo.apk pelo Google Drive, OneDrive, cabo USB ou WhatsApp como Documento.",
        "No celular Android, permitir instalar apps de fontes desconhecidas quando o sistema pedir.",
        "Abrir o app e conceder permissao de camera.",
        "Se o Play Protect avisar que e app desconhecido, explicar que e um APK de desenvolvimento/debug, ainda fora da Play Store.",
        "Nao funciona em iPhone neste formato; para iOS seria outro projeto/app.",
    ]))

    story.append(paragraph("Pontos para falar com honestidade", styles["H1"]))
    story.append(bullet([
        "A V2 e um prototipo funcional, nao produto final de loja.",
        "Letras paradas estao mais estaveis; letras de movimento ainda dependem muito de luz, enquadramento e treino real.",
        "A letra X ainda precisa de mais videos/amostras reais porque nao veio no pacote de videos do Drive.",
        "O modo Corpo esta preparado, mas precisa de base maior de videos corporais para reconhecer bem.",
        "A proposta forte da VisuAll e evoluir com dados reais dos usuarios e da equipe.",
    ]))
    story.append(PageBreak())

    story.append(paragraph("Mapa das telas", styles["H1"]))
    screenshots = [
        ("visuall_camera_resume_final.png", "Camera inicial: foto, video, zoom, galeria e entrada no modo Libras."),
        ("visuall_current_check_2.png", "Modo Libras: leitura pela camera, frase reconhecida e controles principais."),
        ("visuall_v2_calibration.png", "Calibracao: coleta exemplos da mao do usuario para melhorar a IA."),
        ("visuall_training_dashboard_check.png", "Painel de treino: progresso, letras fracas e exportacao de dados."),
        ("visuall_body_ready.png", "Modo Corpo: modulo experimental para sinais corporais."),
    ]
    for name, caption in screenshots:
        path = ROOT / name
        flow = screenshot_flowable(path, caption, 12.6 * cm, 15.0 * cm)
        if flow:
            story.extend(flow)
            story.append(Spacer(1, 6 * mm))

    story.append(PageBreak())
    story.append(paragraph("Detalhamento dos botoes", styles["H1"]))
    button_sections = [
        ("Camera inicial", [
            "Botao do personagem/Libras: abre a tela de traducao.",
            "Foto: tira foto e salva/mostra na galeria do aparelho.",
            "Video: grava video quando o modo VIDEO esta selecionado.",
            "Galeria: abre a foto/video mais recente.",
            "Inverter camera: alterna camera traseira e frontal.",
            "Flash: alterna modo de flash quando suportado.",
            "Zoom vertical: arraste para cima para aproximar e para baixo para afastar.",
        ]),
        ("Modo Libras", [
            "Seta dourada '<': volta para a camera normal.",
            "Alfabeto: reconhece letras de Libras pela mao.",
            "Corpo: entra no modo de sinais corporais experimentais.",
            "Linhas ON/OFF: liga ou desliga o quadro guia de leitura.",
            "Apagar: remove a ultima letra/palavra da frase reconhecida.",
            "Repetir letra: aparece quando o app bloqueia uma repeticao automatica e o usuario realmente quer repetir.",
            "Responder: abre a area para digitar ou falar uma resposta.",
            "Historico: abre a conversa para copiar, compartilhar ou limpar.",
            "Calibrar: abre coleta de amostras por letra.",
        ]),
        ("Responder", [
            "Audio: usa reconhecimento de fala do Android para preencher a resposta.",
            "Texto: permite digitar/editar a resposta.",
            "Falar: reproduz a resposta em voz alta.",
            "X/fechar: sai do painel de resposta sem travar o modo Libras.",
            "Limpar resposta: apaga a resposta atual para escrever de novo.",
        ]),
        ("Calibracao e treino", [
            "Anterior/Proxima: escolhe a letra a calibrar.",
            "Gravar: coleta frames da mao ou do movimento dinamico.",
            "Salvar: grava as amostras no celular.",
            "Exportar: compartilha CSVs de treino para retreinar a IA no computador.",
            "Proxima fraca: pula para letras que ainda precisam de mais amostras.",
            "Zerar treino: apaga calibracoes e amostras salvas no aparelho.",
        ]),
    ]
    for title, items in button_sections:
        story.append(paragraph(title, styles["H2"]))
        story.append(bullet(items))

    story.append(PageBreak())
    story.append(paragraph("Proximos passos recomendados", styles["H1"]))
    story.append(bullet([
        "Gravar amostras reais de X, J, K, Z em varios celulares, luzes e distancias.",
        "Baixar ou produzir videos corporais para sinais como AJUDAR, CONVERSAR, SURDO, PESSOA e COMPUTADOR.",
        "Criar um fluxo de onboarding para ensinar o usuario a posicionar a mao.",
        "Adicionar tela de resultados/metricas para mostrar evolucao da IA.",
        "Preparar versao release menor e assinada para distribuicao mais facil.",
    ]))

    def background(canvas, doc_obj):
        canvas.saveState()
        canvas.setFillColor(BLACK)
        canvas.rect(0, 0, A4[0], A4[1], fill=True, stroke=False)
        canvas.setStrokeColor(DARK_GOLD)
        canvas.setLineWidth(1)
        canvas.rect(8 * mm, 8 * mm, A4[0] - 16 * mm, A4[1] - 16 * mm, fill=False, stroke=True)
        canvas.setFillColor(DIM)
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(A4[0] / 2, 5 * mm, f"VisuAll V2 - Pagina {doc_obj.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=background, onLaterPages=background)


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


def create_demo_video(video_path: Path):
    try:
        import cv2
        import numpy as np
    except Exception:
        return False

    slides = [
        ("VisuAll V2", "Prototipo Android de traducao Libras -> texto, com resposta por voz/texto.", "app/src/main/res/mipmap-xxxhdpi/ic_launcher.png"),
        ("Camera inicial", "Foto, video, galeria, zoom vertical, flash, inverter camera e entrada no modo Libras.", "visuall_camera_resume_final.png"),
        ("Modo Libras", "Reconhecimento de letras pela camera, frase em tempo real e controles no tema preto/dourado.", "visuall_current_check_2.png"),
        ("Responder", "A pessoa pode digitar ou falar uma resposta, editar e reproduzir em voz alta.", "visuall_bubbles_vibration.png"),
        ("Calibracao", "Coleta exemplos reais do celular para melhorar a IA letra por letra.", "visuall_v2_calibration.png"),
        ("Treino", "Exporta dados e mostra progresso das letras fortes/fracas.", "visuall_training_dashboard_check.png"),
        ("Modo Corpo", "Base experimental para sinais corporais; precisa de mais videos reais para evoluir.", "visuall_body_ready.png"),
        ("Como apresentar", "Mostre A/L primeiro, depois J/Z, responder, historico e calibracao. X e corpo ainda sao pontos de evolucao.", "app/src/main/res/mipmap-xxxhdpi/ic_launcher.png"),
    ]

    width, height = 1080, 1920
    fps = 30
    seconds_per_slide = 4
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(video_path), fourcc, fps, (width, height))
    if not writer.isOpened():
        return False

    title_font = load_font(64, bold=True)
    body_font = load_font(36)
    small_font = load_font(28)
    gold_rgb = (230, 168, 23)
    white_rgb = (245, 245, 245)
    dim_rgb = (150, 150, 150)

    for title, body, image_rel in slides:
        frame = Image.new("RGB", (width, height), (0, 0, 0))
        draw = ImageDraw.Draw(frame)
        draw.rounded_rectangle((42, 42, width - 42, height - 42), radius=42, outline=gold_rgb, width=5)
        draw.text((80, 82), "VisuAll V2", font=small_font, fill=dim_rgb)
        draw.text((80, 146), title, font=title_font, fill=gold_rgb)
        draw_wrapped(draw, body, (80, 250, width - 160, 48), body_font, white_rgb, align="left")

        image_path = ROOT / image_rel
        if image_path.exists():
            img = Image.open(image_path)
            img = fit_image(img, width - 180, 1120)
            x = (width - img.width) // 2
            y = 520 if img.height < 900 else 450
            shadow = Image.new("RGB", (img.width + 24, img.height + 24), (18, 18, 18))
            frame.paste(shadow, (x - 12, y - 12))
            frame.paste(img, (x, y))

        draw.text((80, height - 145), "APK + guia prontos para demonstracao da equipe.", font=small_font, fill=dim_rgb)
        bgr = cv2.cvtColor(np.array(frame), cv2.COLOR_RGB2BGR)
        for _ in range(fps * seconds_per_slide):
            writer.write(bgr)

    writer.release()
    return True


def write_readme(path: Path):
    text = """VisuAll V2 - pacote de demonstracao

Arquivos:
- VisuAll_V2_Demo.apk: app Android instalavel para teste.
- VisuAll_V2_Guia_Demo.pdf: guia com funcoes, roteiro de apresentacao e limitacoes honestas.
- VisuAll_V2_Demo_Rapido.mp4: video vertical curto para abrir a reuniao ou mandar no grupo.

Como instalar:
1. Envie o APK como arquivo/documento, de preferencia por Drive/OneDrive.
2. No Android, abra o APK e permita instalar app de fonte desconhecida.
3. Abra o app VisuAll e permita acesso a camera.

Melhor demo:
1. Mostrar camera inicial.
2. Entrar no modo Libras.
3. Demonstrar A e L.
4. Demonstrar J ou Z com movimento.
5. Mostrar Responder com texto/voz.
6. Mostrar Historico.
7. Mostrar Calibrar e explicar que melhora a IA com dados reais.

Observacao:
Esta V2 e um prototipo funcional. Letras de movimento e modo corpo ainda precisam de mais videos/amostras reais para ficar no nivel de produto final.
"""
    path.write_text(text, encoding="utf-8")


def main():
    if not APK_SOURCE.exists():
        raise SystemExit(f"APK nao encontrado: {APK_SOURCE}")

    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)

    apk_dest = PACKAGE_DIR / APK_NAME
    pdf_dest = PACKAGE_DIR / PDF_NAME
    video_dest = PACKAGE_DIR / VIDEO_NAME
    readme_dest = PACKAGE_DIR / "LEIA_ME_DEMO.txt"
    zip_dest = OUT_DIR / ZIP_NAME

    shutil.copy2(APK_SOURCE, apk_dest)
    create_pdf(PDF_DIR / PDF_NAME)
    shutil.copy2(PDF_DIR / PDF_NAME, pdf_dest)
    video_created = create_demo_video(video_dest)
    write_readme(readme_dest)

    if zip_dest.exists():
        zip_dest.unlink()
    with zipfile.ZipFile(zip_dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file in sorted(PACKAGE_DIR.iterdir()):
            zf.write(file, arcname=f"VisuAll_V2_Demo/{file.name}")

    print(f"PACKAGE_DIR={PACKAGE_DIR}")
    print(f"ZIP={zip_dest}")
    print(f"APK={apk_dest}")
    print(f"PDF={pdf_dest}")
    print(f"VIDEO={video_dest if video_created else 'NAO_GERADO'}")


if __name__ == "__main__":
    main()
