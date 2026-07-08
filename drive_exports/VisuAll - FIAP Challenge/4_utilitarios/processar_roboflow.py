"""
Processa os ZIPs do Roboflow (formato YOLO) e adiciona as imagens
ao dataset principal em archive/train/<LETRA>/

Uso:
    python processar_roboflow.py

O que faz:
1. Descompacta cada ZIP em uma pasta temporária
2. Lê os arquivos .txt do YOLO pra saber qual letra é cada imagem
3. Copia a imagem pra archive/train/<LETRA>/
4. Limpa as pastas temporárias

Como rodar depois:
    python treinar_novo.py
"""
import os
import zipfile
import shutil
import time
import yaml

# ============================================================================
# CONFIGURAÇÃO
# ============================================================================
DOWNLOADS_DIR = r"C:\Users\juand\Downloads"
DATASET_DIR = "archive/train"
TEMP_DIR = "_temp_roboflow"

# ZIPs a processar
ZIPS = [
    "Alfabeto de Libras.v1i.yolo26.zip",
    "Alfabeto em libras.v6i.yolo26.zip",
    "projeto libras.v21i.yolo26.zip"
]

# Extensões de imagem aceitas
EXTS_IMAGEM = ('.jpg', '.jpeg', '.png', '.bmp')


def descompactar(zip_path, destino):
    """Descompacta um ZIP."""
    print(f"  📦 Descompactando...")
    with zipfile.ZipFile(zip_path, 'r') as zf:
        zf.extractall(destino)


def ler_classes(pasta_zip):
    """Lê o data.yaml pra pegar a lista de classes (letras)."""
    yaml_path = os.path.join(pasta_zip, "data.yaml")
    if not os.path.exists(yaml_path):
        # tenta caminhos alternativos
        for root, dirs, files in os.walk(pasta_zip):
            if "data.yaml" in files:
                yaml_path = os.path.join(root, "data.yaml")
                break

    if not os.path.exists(yaml_path):
        return None

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    classes = data.get('names', [])
    print(f"  📋 Classes encontradas: {classes}")
    return classes


def processar_pasta_yolo(pasta_imgs, pasta_labels, classes, contador):
    """Processa uma pasta YOLO (images/ + labels/)."""
    if not os.path.exists(pasta_imgs):
        return contador

    imgs = [f for f in os.listdir(pasta_imgs) if f.lower().endswith(EXTS_IMAGEM)]

    for img_nome in imgs:
        img_base = os.path.splitext(img_nome)[0]
        label_path = os.path.join(pasta_labels, img_base + ".txt")

        # Se não tem label, pula
        if not os.path.exists(label_path):
            continue

        # Lê primeira linha do label pra pegar a classe
        with open(label_path, 'r') as f:
            linha = f.readline().strip()

        if not linha:
            continue

        # Formato YOLO: class_id x y w h
        try:
            class_id = int(linha.split()[0])
        except (ValueError, IndexError):
            continue

        if class_id < 0 or class_id >= len(classes):
            continue

        # Pega o nome da classe (letra)
        letra = classes[class_id].upper()

        # Normaliza nomes especiais (D1, D2, etc.)
        if letra.startswith("D") and len(letra) > 1:
            letra = "D"

        # Ignora letras que não estão no nosso alfabeto
        letras_validas = "ABCDEFGILMNOPQRSTUVWY"
        if letra not in letras_validas:
            continue

        # Copia imagem pra archive/train/<LETRA>/
        pasta_destino = os.path.join(DATASET_DIR, letra)
        os.makedirs(pasta_destino, exist_ok=True)

        # Nome único pra não sobrescrever
        nome_unico = f"roboflow_{int(time.time())}_{contador:06d}.jpg"
        destino = os.path.join(pasta_destino, nome_unico)

        try:
            shutil.copy2(os.path.join(pasta_imgs, img_nome), destino)
            contador += 1
        except Exception as e:
            print(f"    ⚠ Erro ao copiar {img_nome}: {e}")

    return contador


def processar_zip(zip_nome):
    """Processa um ZIP completo."""
    zip_path = os.path.join(DOWNLOADS_DIR, zip_nome)

    if not os.path.exists(zip_path):
        print(f"❌ ZIP não encontrado: {zip_path}")
        return 0

    print(f"\n🎯 {zip_nome}")

    # Cria pasta temp
    pasta_temp = os.path.join(TEMP_DIR, os.path.splitext(zip_nome)[0])
    if os.path.exists(pasta_temp):
        shutil.rmtree(pasta_temp)
    os.makedirs(pasta_temp)

    # Descompacta
    try:
        descompactar(zip_path, pasta_temp)
    except Exception as e:
        print(f"  ❌ Erro ao descompactar: {e}")
        return 0

    # Lê classes
    classes = ler_classes(pasta_temp)
    if not classes:
        print(f"  ❌ data.yaml não encontrado")
        return 0

    # Processa pastas train, valid, test
    total = 0
    for split in ["train", "valid", "test"]:
        pasta_imgs = os.path.join(pasta_temp, split, "images")
        pasta_labels = os.path.join(pasta_temp, split, "labels")

        if os.path.exists(pasta_imgs):
            print(f"  🔍 Processando {split}/...")
            antes = total
            total = processar_pasta_yolo(pasta_imgs, pasta_labels, classes, total)
            print(f"     +{total - antes} imagens")

    print(f"  ✅ {total} imagens adicionadas ao dataset")
    return total


def main():
    print("🚀 Processando datasets do Roboflow...")
    print(f"📁 Origem: {DOWNLOADS_DIR}")
    print(f"📁 Destino: {DATASET_DIR}\n")

    # Verifica yaml
    try:
        import yaml
    except ImportError:
        print("❌ Falta a biblioteca pyyaml. Rode:")
        print("   pip install pyyaml")
        return

    # Cria pasta temp
    os.makedirs(TEMP_DIR, exist_ok=True)

    total_geral = 0
    for zip_nome in ZIPS:
        total_geral += processar_zip(zip_nome)

    # Limpa pastas temporárias
    print("\n🧹 Limpando arquivos temporários...")
    if os.path.exists(TEMP_DIR):
        shutil.rmtree(TEMP_DIR)

    print("=" * 50)
    print(f"🎉 TOTAL: {total_geral} novas imagens adicionadas!")
    print("=" * 50)
    print("\nAgora rode: python treinar_novo.py")


if __name__ == "__main__":
    main()
